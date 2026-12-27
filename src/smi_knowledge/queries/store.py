"""Search committed publications; retain exact IDs without copying source facts."""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import nullcontext
from datetime import datetime, timezone
from typing import Any, Literal

from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence, SupportReference

from ..publications import KnowledgePublications
from ..store import KnowledgeStore


from .scope import LIMIT_DIAGNOSTICS, QueryScope, timestamp as _timestamp


def _freshness(member, max_age_seconds, now):
    if member['availability'] != 'available':
        return {'state': 'unknown', 'reason': 'source_support_unavailable'}
    if max_age_seconds is None:
        return {'state': 'not_assessed', 'reason': 'freshness_threshold_not_configured'}
    if member['captured_at'] is None:
        return {'state': 'unknown', 'reason': 'capture_time_unknown', 'basis': 'source_capture'}
    age = (now - _timestamp(member['captured_at'])).total_seconds()
    if age < 0:
        return {'state': 'unknown', 'reason': 'capture_time_in_future', 'basis': 'source_capture'}
    return {'state': 'fresh' if age <= max_age_seconds else 'stale', 'basis': 'source_capture',
            'age_seconds': int(age), 'max_age_seconds': max_age_seconds}


def _max_age(scope):
    """The saved freshness threshold; a saved scope that is not an object has none, so a read can show the other values (S22 E26)."""
    return scope.get('max_age_seconds') if isinstance(scope, dict) else None


def _unknowns(member, claims):
    unknowns = [a['field'] + ':' + a['state'] for a in member.get('assertions', []) if a['state'] != 'observed']
    coverage = member.get('coverage', {})
    declared_missing = coverage.get('unavailable_fields', []) if isinstance(coverage, dict) else []
    if isinstance(declared_missing, list):
        unknowns.extend(field for field in declared_missing if isinstance(field, str))
    if member['availability'] == 'available' and member.get('source_as_of') is None:
        unknowns.append('source_as_of_unknown')
    if not claims:
        unknowns.append('caption_interpretations_not_published')
    return unknowns


class KnowledgeQueries:
    """Materialize bounded current-KB selections and reopen their immutable support."""

    method_version = 'published-ranked-window-v2'

    def __init__(self, db: Database, workspace_id: str = 'local'):
        self.db = db
        self.workspace_id = workspace_id
        self.publications = KnowledgePublications(db, workspace_id)

    def migrate(self) -> None:
        """Install knowledge-owned result manifests after ingestion migrations."""
        self.publications.migrate()

    def search(self, scope: QueryScope, actor: ActorContext, *, request_id: str,
               purpose: Literal['display', 'process'] = 'display', include_synthetic: bool = False, connection=None) -> dict[str, Any]:
        """Pin a bounded ranked window; retries reopen exact support before selection."""
        from .selection import select_page

        actor.require_workspace(self.workspace_id)
        if purpose not in {'display', 'process'} or type(include_synthetic) is not bool:
            raise EvidenceError('invalid_evidence_purpose')
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200:
            raise EvidenceError('invalid_knowledge_query_request_id')
        document = {'scope': scope.document(), 'purpose': purpose, 'include_synthetic': include_synthetic,
                    'producer': {'actor_id': actor.actor_id, 'kind': actor.kind}, 'method_version': self.method_version}
        digest = hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'knowledge-query:{self.workspace_id}:{request_id}',))
            existing = connection.execute('SELECT id,request_digest,method_version FROM knowledge_query_results WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if existing:
                compatible = existing['request_digest'] == digest
                if existing['method_version'] == 'published-literal-query-v1' and scope.legacy_document() is not None:
                    legacy = {**document, 'method_version': existing['method_version'], 'scope': scope.legacy_document()}
                    compatible = existing['request_digest'] == hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()
                if not compatible:
                    raise EvidenceError('knowledge_query_request_conflict')
                result_id = str(existing['id'])
            else:
                result_id = str(uuid.uuid4())
                queried_at = datetime.now(timezone.utc)
                candidates, coverage = select_page(self, scope, actor, purpose=purpose, include_synthetic=include_synthetic, reference_time=queried_at, connection=connection)
                selected = []
                groups: dict[Any, list] = {}
                for candidate, feature in candidates:
                    groups.setdefault(candidate['publication_id'], []).append((candidate, feature))
                materialized = {}
                for publication_id, group in groups.items():
                    references = tuple(SupportReference(c['observation_id'], c['derivation_id'], tuple(c['assertion_ids']), tuple(c['metric_ids'])) for c, _ in group)
                    ids = tuple(dict.fromkeys(i for _, f in group for i in f['interpretation_ids']))
                    publication = self.publications.read_members(publication_id, references, ids, actor, purpose=purpose,
                        include_synthetic=include_synthetic, connection=connection)
                    for member in publication['members']:
                        materialized[member['observation_id']] = (publication, member)
                for candidate, feature in candidates:
                    publication, member = materialized[candidate['observation_id']]
                    if member['availability'] != 'available' or member['support_status'] != 'current' or not all(member['policy'][f'can_{p}'] for p in {'process', 'retain', purpose}):
                        raise EvidenceError('retrieval_support_changed')
                    claims = [c for c in publication['interpretations'] if c['id'] in feature['interpretation_ids'] and c['state'] == 'supported']
                    versions = {'selected_freshness': _freshness(member, scope.max_age_seconds, queried_at), 'method': member['method'],
                        'publication_method': publication['method_version'], 'publication_time': publication['published_at'], 'publication_producer': publication['producer'],
                        'interpretations': [{'id': c['id'], 'run_id': c['run_id'], 'method_version': c['method_version'], 'catalog_id': c['catalog_id']} for c in claims]}
                    selected.append((candidate['publication_id'], member, claims, versions))
                    state = versions['selected_freshness']['state']
                    coverage[{'stale': 'stale_members', 'fresh': 'fresh_members'}.get(state, 'freshness_unknown_members')] += 1
                unknowns = ['not_complete_market_coverage', 'ranking_within_inspected_window']
                if LIMIT_DIAGNOSTICS.intersection(scope.diagnostics):
                    unknowns.append('derived_scope_limited_recall')
                if coverage['index_limited_members']:
                    unknowns.append('indexing_limited_or_unsupported')
                if not selected:
                    unknowns.append('no_matching_permitted_published_support')
                connection.execute('INSERT INTO knowledge_query_results(id,workspace_id,request_id,request_digest,method_version,query_scope,purpose,synthetic,producer_id,producer_kind,coverage,unknowns,queried_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                    (result_id, self.workspace_id, request_id, digest, self.method_version, Jsonb(scope.document()), purpose,
                     any(m['synthetic'] for _, m, _, _ in selected), actor.actor_id, actor.kind, Jsonb(coverage), Jsonb(unknowns), queried_at))
                for position, (publication_id, member, claims, versions) in enumerate(selected):
                    connection.execute('INSERT INTO knowledge_query_members(result_id,position,publication_id,observation_id,derivation_id,assertion_ids,metric_ids,interpretation_ids,versions) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                        (result_id, position, publication_id, member['observation_id'], member['derivation_id'], list(member['assertion_ids']), list(member['metric_ids']), [c['id'] for c in claims], Jsonb(versions)))
            return self.read(result_id, actor, purpose=purpose, include_synthetic=include_synthetic, connection=connection)

    def read(self, result_id: str, actor: ActorContext, *, purpose: Literal['display', 'process'] = 'display',
             include_synthetic: bool = False, connection=None, ordered_locks: bool = False) -> dict[str, Any]:
        """Reopen exact actual support under current purpose policy, never rerunning search.

        With ``ordered_locks`` a result of several publications first takes every source and interpretation lock in ID
        order (``_lock_support``). The P1 paths and the packet operations ask for it (E179).
        """
        actor.require_workspace(self.workspace_id)
        if purpose not in {'display', 'process'}:
            raise EvidenceError('invalid_evidence_purpose')
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT * FROM knowledge_query_results WHERE id=%s AND workspace_id=%s', (result_id, self.workspace_id)).fetchone()
            if row is None:
                raise EvidenceError('knowledge_query_result_not_found')
            if row['synthetic'] and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            rows = connection.execute('SELECT * FROM knowledge_query_members WHERE result_id=%s ORDER BY position', (result_id,)).fetchall()
            if ordered_locks and len({row['publication_id'] for row in rows}) > 1:
                self._lock_support(rows, actor, include_synthetic=include_synthetic, connection=connection)
            manifest, members, interpretations, cache = [], [], [], {}
            for selected in rows:
                publication_id = str(selected['publication_id'])
                if publication_id not in cache:
                    group = [r for r in rows if str(r['publication_id']) == publication_id]
                    references = tuple(SupportReference(str(r['observation_id']), str(r['derivation_id']), tuple(str(i) for i in r['assertion_ids']), tuple(str(i) for i in r['metric_ids'])) for r in group)
                    ids = tuple(dict.fromkeys(str(i) for r in group for i in r['interpretation_ids']))
                    cache[publication_id] = self.publications.read_members(publication_id, references, ids, actor, purpose=purpose,
                        include_synthetic=include_synthetic, connection=connection)
                publication = cache[publication_id]
                member = next(m for m in publication['members'] if m['observation_id'] == str(selected['observation_id']))
                claim_ids = {str(i) for i in selected['interpretation_ids']}
                claims = [c for c in publication['interpretations'] if c['id'] in claim_ids]
                reference = {'publication_id': publication_id, 'observation_id': str(selected['observation_id']),
                             'derivation_id': str(selected['derivation_id']), 'assertion_ids': [str(i) for i in selected['assertion_ids']],
                             'metric_ids': [str(i) for i in selected['metric_ids']], 'interpretation_ids': [str(i) for i in selected['interpretation_ids']], **selected['versions']}
                manifest.append(reference)
                members.append({**member, 'assertion_ids': reference['assertion_ids'], 'metric_ids': reference['metric_ids'], 'publication_id': publication_id, 'freshness': _freshness(member, _max_age(row['query_scope']), datetime.now(timezone.utc)),
                                'unknowns': _unknowns(member, claims)})
                interpretations.extend(claims)
        return {'result_id': result_id, 'workspace_id': self.workspace_id, 'scope': row['query_scope'], 'purpose': row['purpose'],
                'read_purpose': purpose, 'queried_at': row['queried_at'].isoformat(), 'method_version': row['method_version'],
                'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'coverage': row['coverage'],
                'unknowns': row['unknowns'], 'manifest': manifest, 'members': members, 'interpretations': interpretations,
                'current_coverage': {'available_members': sum(m['availability'] == 'available' for m in members),
                                     'unavailable_members': sum(m['availability'] != 'available' for m in members),
                                     'superseded_members': sum(m['support_status'] != 'current' for m in members)}}

    def remove_question_words(self, result_id: str, actor: ActorContext, *, connection) -> None:
        """Remove the question words from the saved scope of one answer result, in the caller transaction (S15-G2).

        Accept only a result whose request ID starts with ``answer:`` (else ``knowledge_query_result_not_found``).
        Set ``query_scope.text`` to the empty text and ``query_scope.logical_terms`` to the empty list; add no
        key and change no other field, so the membership, coverage, digests and graph continuations stay. A
        second call changes nothing.
        """
        actor.require_workspace(self.workspace_id)
        row = connection.execute("SELECT id FROM knowledge_query_results WHERE id=%s AND workspace_id=%s AND request_id LIKE 'answer:%%'",
                                 (result_id, self.workspace_id)).fetchone()
        if row is None:
            raise EvidenceError('knowledge_query_result_not_found')
        connection.execute("UPDATE knowledge_query_results SET query_scope=jsonb_set(jsonb_set(query_scope,'{text}','\"\"'::jsonb,false),"
                           "'{logical_terms}','[]'::jsonb,false) WHERE id=%s AND jsonb_typeof(query_scope)='object'", (result_id,))

    def _lock_support(self, rows, actor, *, include_synthetic, connection) -> None:
        """Take every source lock and then every shared interpretation lock of a saved result, each in ID order.

        The materialization reads one publication after the other, and the publications hold the interpretation IDs in no
        common order. Readers share the rows and never wait for each other; the order counts beside a search or a purge,
        which lock the rows for update in ID order. The copies of each source that lost retention are purged first, so the
        later reads of this transaction take no update lock on a row that it shares. An unreadable policy purges nothing.
        """
        support = self.publications.evidence.validity(tuple((str(row['observation_id']), str(row['derivation_id'])) for row in rows), actor,
                                                      include_synthetic=include_synthetic, connection=connection)
        lost = [identity for identity, state in support['members'].items() if state['readable'] and not state['can_retain']]
        KnowledgeStore(self.db, self.workspace_id)._purge_withdrawn(connection, lost)
        connection.execute('SELECT a.id FROM knowledge_assertions a JOIN knowledge_runs r ON r.id=a.run_id '
                           'WHERE r.workspace_id=%s AND a.id=ANY(%s::uuid[]) ORDER BY a.id FOR SHARE OF a',
                           (self.workspace_id, [i for row in rows for i in row['interpretation_ids']]))

    def statuses(self, result_id: str, actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> dict[str, dict[str, bool]]:
        """Lock exact source policy/derivation health without locking interpretation copies."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT synthetic FROM knowledge_query_results WHERE id=%s AND workspace_id=%s', (result_id, self.workspace_id)).fetchone()
            if row is None:
                raise EvidenceError('knowledge_query_result_not_found')
            if row['synthetic'] and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            rows = connection.execute('SELECT * FROM knowledge_query_members WHERE result_id=%s ORDER BY position', (result_id,)).fetchall()
            statuses = {}
            for selected in rows:
                reference = SupportReference(str(selected['observation_id']), str(selected['derivation_id']),
                                             tuple(str(i) for i in selected['assertion_ids']), tuple(str(i) for i in selected['metric_ids']))
                member = IngestedEvidence(self.db, self.workspace_id).read((reference,), actor, include_synthetic=include_synthetic, connection=connection)[0]
                statuses[member['observation_id']] = {**member['policy'], 'current': member['support_status'] == 'current'}
        return statuses

    def support_references(self, result_id: str, observation_ids, actor: ActorContext, *, include_synthetic: bool = False,
                           connection=None) -> tuple[tuple[str, str], ...]:
        """Resolve the pinned derivation of exact result observations without reading values.

        Returns ``(observation_id, derivation_id)`` pairs in the nominated order
        for the support owner's validity read. A synthetic result requires
        explicit visibility; an observation outside the result is not found.
        """
        actor.require_workspace(self.workspace_id)
        identities = list(dict.fromkeys(observation_ids))
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT synthetic FROM knowledge_query_results WHERE id=%s AND workspace_id=%s',
                                     (result_id, self.workspace_id)).fetchone()
            if row is None:
                raise EvidenceError('knowledge_query_result_not_found')
            if row['synthetic'] and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            rows = connection.execute('SELECT DISTINCT ON (observation_id) observation_id,derivation_id FROM knowledge_query_members '
                                      'WHERE result_id=%s AND observation_id=ANY(%s::uuid[]) ORDER BY observation_id,position',
                                      (result_id, identities)).fetchall()
        derivations = {str(r['observation_id']): str(r['derivation_id']) for r in rows}
        if len(derivations) != len(identities):
            raise EvidenceError('knowledge_query_member_not_found')
        return tuple((identity, derivations[identity]) for identity in identities)

    def validity(self, interpretation_ids, actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> dict[str, Any]:
        """Return content-free support state of exact interpretation IDs.

        ``checked_at`` is the transaction database time, ``frontier`` an opaque
        digest of every ID's support state and ``states`` maps each ID to
        ``supported`` or ``withdrawn``. ``expiries`` is empty: interpretation
        support has no display deadline of its own. No interpretation value is
        read and no copy is locked; source policy stays with the support owner's
        validity read.
        """
        actor.require_workspace(self.workspace_id)
        if type(include_synthetic) is not bool:
            raise EvidenceError('invalid_synthetic_visibility')
        identities = list(dict.fromkeys(interpretation_ids))
        if not 1 <= len(identities) <= 10_000:
            raise EvidenceError('invalid_interpretation_selection')
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
            rows = connection.execute('SELECT a.id,a.support_state FROM knowledge_assertions a JOIN knowledge_runs r ON r.id=a.run_id '
                                      'WHERE r.workspace_id=%s AND a.id=ANY(%s::uuid[]) ORDER BY a.id',
                                      (self.workspace_id, identities)).fetchall()
        if len(rows) != len(identities):
            raise EvidenceError('knowledge_interpretation_not_found')
        states = {str(r['id']): 'supported' if r['support_state'] == 'active' else 'withdrawn' for r in rows}
        frontier = hashlib.sha256(json.dumps(sorted(states.items())).encode()).hexdigest()
        return {'checked_at': checked_at, 'frontier': frontier, 'expiries': [], 'states': states}

    def member_support(self, result_id: str, actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> dict[str, dict[str, bool]]:
        """Return the content-free support of each pinned member of one result, one member at a time (S22-GF4).

        Maps each observation ID to ``readable``, ``can_process``, ``can_display``, ``can_retain``,
        ``current`` and ``claims_supported`` (every pinned interpretation of the member is
        supported; true when it has none). A stored source policy that cannot be read gives
        ``readable: false`` and no permission for that member only, through the support owner's
        ``validity``; it never stops the check of another member, as ``read`` and ``statuses``
        do. No source or interpretation value is read. A result of the first member of each
        observation ID; raise ``knowledge_query_result_not_found`` and ``synthetic_evidence_excluded``.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT synthetic FROM knowledge_query_results WHERE id=%s AND workspace_id=%s', (result_id, self.workspace_id)).fetchone()
            if row is None:
                raise EvidenceError('knowledge_query_result_not_found')
            if row['synthetic'] and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            members: dict[str, tuple[str, list[str]]] = {}
            for selected in connection.execute('SELECT observation_id,derivation_id,interpretation_ids FROM knowledge_query_members '
                                               'WHERE result_id=%s ORDER BY position', (result_id,)).fetchall():
                members.setdefault(str(selected['observation_id']), (str(selected['derivation_id']), [str(i) for i in selected['interpretation_ids']]))
            if not members:
                return {}
            sources = IngestedEvidence(self.db, self.workspace_id).validity(
                [(observation, derivation) for observation, (derivation, _) in members.items()], actor,
                include_synthetic=include_synthetic, connection=connection)['members']
            claims = [claim for _, identities in members.values() for claim in identities]
            states = self.validity(claims, actor, include_synthetic=include_synthetic, connection=connection)['states'] if claims else {}
        names = ('readable', 'can_process', 'can_display', 'can_retain', 'current')
        return {observation: {**{name: sources[observation][name] is True for name in names},
                              'claims_supported': all(states[claim] == 'supported' for claim in identities)}
                for observation, (_, identities) in members.items()}

    def account_support(self, result: dict[str, Any], actor: ActorContext) -> dict[str, Any]:
        """Expose stable account keys from permitted exact support, including incomplete profiles.

        The input is a search/read result from this owner. Handles and source URLs
        never establish account identity. Post author assertions and account subject
        identities both support eligibility; metrics need no profile assertion.
        """
        actor.require_workspace(self.workspace_id)
        if result['workspace_id'] != self.workspace_id:
            raise EvidenceError('workspace_access_denied')
        members = []
        for member in result['members']:
            accounts = {}
            if member['availability'] == 'available' and member['support_status'] == 'current':
                for item in member['assertions'] + member['metrics']:
                    key = {field: item[field] for field in ('platform', 'namespace', 'kind', 'native_id')}
                    if key['kind'] == 'account':
                        accounts[json.dumps(key, sort_keys=True)] = key
                    if item.get('field') == 'author_account' and item['state'] == 'observed':
                        key = item['value']
                        if isinstance(key, dict) and key.keys() == {'platform', 'namespace', 'kind', 'native_id'} and key['kind'] == 'account' and all(isinstance(v, str) and v for v in key.values()):
                            accounts[json.dumps(key, sort_keys=True)] = key
            members.append({**member, 'account_keys': list(accounts.values())})
        return {**result, 'members': members}
