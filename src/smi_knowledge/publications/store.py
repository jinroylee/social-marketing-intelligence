"""Atomic publication membership; source copies stay with their existing owners."""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import nullcontext
from dataclasses import asdict
from typing import Any, Literal

from psycopg.types.json import Jsonb

from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence, SupportReference
from smi_ingestion.support.reader import VALIDITY_LIMIT

from ..store import KnowledgeStore


class KnowledgePublications:
    """Publish exact source support without requiring a frozen imported dataset."""

    method_version = 'ingested-support-publication-v1'

    def __init__(self, db: Database, workspace_id: str = 'local'):
        self.db = db
        self.workspace_id = workspace_id
        self.evidence = IngestedEvidence(db, workspace_id)

    def migrate(self) -> None:
        """Install shared knowledge and publication tables after ingestion migrations."""
        KnowledgeStore(self.db, self.workspace_id).migrate()

    def lock_current(self, actor: ActorContext, *, connection) -> None:
        """Keep the workspace publication frontier fixed through a caller's commit."""
        actor.require_workspace(self.workspace_id)
        connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'knowledge-current:{self.workspace_id}',))

    def publish(self, support: tuple[SupportReference, ...], actor: ActorContext, *, request_id: str,
                interpretation_ids: tuple[str, ...] = (), include_synthetic: bool = False, connection=None) -> dict[str, Any]:
        """Publish a validated selection, optionally in a caller-owned transaction."""
        actor.require_workspace(self.workspace_id)
        if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200:
            raise EvidenceError('invalid_publication_request_id')
        document = {'support': [asdict(reference) for reference in support],
                    'producer': {'actor_id': actor.actor_id, 'kind': actor.kind}, 'method_version': self.method_version,
                    'interpretation_ids': interpretation_ids, 'include_synthetic': include_synthetic}
        digest = hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            self.lock_current(actor, connection=connection)
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'publication:{self.workspace_id}:{request_id}',))
            existing = connection.execute('SELECT id,request_digest FROM knowledge_publications WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if existing:
                if existing['request_digest'] != digest:
                    raise EvidenceError('publication_request_conflict')
                return {'status': 'duplicate', 'publication_id': str(existing['id'])}
            members = self.evidence.read(support, actor, purpose='process', include_synthetic=include_synthetic, connection=connection)
            if any(m['availability'] != 'available' or m['support_status'] != 'current' for m in members):
                raise EvidenceError('publication_support_unavailable')
            interpretations = KnowledgeStore(self.db, self.workspace_id).read_interpretations(
                interpretation_ids, actor, purpose='process', include_synthetic=include_synthetic, connection=connection)
            selected_assertions = {(m['observation_id'], a['assertion_id']) for m in members for a in m['assertions']}
            for claim in interpretations:
                if (claim['observation_id'], claim['source_assertion_id']) not in selected_assertions:
                    raise EvidenceError('publication_interpretation_support_mismatch')
                if claim['state'] != 'supported':
                    raise EvidenceError('publication_interpretation_unavailable')
            publication_id = str(uuid.uuid4())
            coverage = {'scope': 'selected_ingested_support', 'members': len(members), 'interpretations': len(interpretations)}
            connection.execute(
                'INSERT INTO knowledge_publications(id,workspace_id,request_id,request_digest,method_version,producer_id,producer_kind,coverage,synthetic) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                (publication_id, self.workspace_id, request_id, digest, self.method_version, actor.actor_id, actor.kind, Jsonb(coverage), any(m['synthetic'] for m in members)),
            )
            for position, reference in enumerate(support):
                connection.execute(
                    'INSERT INTO knowledge_publication_support(publication_id,position,observation_id,derivation_id,assertion_ids,metric_ids,content_version) VALUES (%s,%s,%s,%s,%s,%s,%s)',
                    (publication_id, position, reference.observation_id, reference.derivation_id, list(reference.assertion_ids), list(reference.metric_ids), members[position]['content_version']),
                )
            for position, identity in enumerate(interpretation_ids):
                connection.execute('INSERT INTO knowledge_publication_interpretations(publication_id,position,interpretation_id) VALUES (%s,%s,%s)',
                                   (publication_id, position, identity))
        return {'status': 'published', 'publication_id': publication_id}

    def unpublished(self, support: tuple[SupportReference, ...], actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> tuple[SupportReference, ...]:
        """Select captures/mappings not already usable in a committed publication.

        This compares source-owned capture identities, not entity counts or market
        novelty. A later capture or mapping is distinct. Current process policy and
        derivation health are required on both sides; withdrawn support cannot make
        a newly permitted capture appear already usable. A supplied connection
        retains policy locks and legacy identity updates in its owner transaction.
        """
        actor.require_workspace(self.workspace_id)
        if not support:
            return ()
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            members = self.evidence.read(support, actor, purpose='process', include_synthetic=include_synthetic, connection=connection)
            if any(m['availability'] != 'available' or m['support_status'] != 'current' for m in members):
                raise EvidenceError('publication_support_unavailable')
            existing = self._usable_versions(members, actor, include_synthetic, connection)
        return tuple(reference for reference, member in zip(support, members) if member['content_version'] not in existing)

    def usable_publications(self, support: tuple[SupportReference, ...], actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> tuple[str, ...]:
        """Resolve publication IDs covering every exact current capture/mapping.

        Returns empty when any selected content is unpublished or unavailable. These are links
        to usable evidence, not a caller's ownership receipt or a new publication.
        Policy and derivation locks remain held on the optional caller connection.
        """
        actor.require_workspace(self.workspace_id)
        if not support:
            return ()
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            members = self.evidence.read(support, actor, purpose='process', include_synthetic=include_synthetic, connection=connection)
            if any(m['availability'] != 'available' or m['support_status'] != 'current' for m in members):
                return ()
            existing = self._usable_versions(members, actor, include_synthetic, connection)
        if any(m['content_version'] not in existing for m in members):
            return ()
        return tuple(dict.fromkeys(existing[m['content_version']] for m in members))

    def _usable_versions(self, members, actor, include_synthetic, connection):
        versions = {m['content_version'] for m in members}
        existing = {}
        rows = connection.execute(
            'SELECT s.* FROM knowledge_publication_support s JOIN knowledge_publications p ON p.id=s.publication_id '
            'WHERE p.workspace_id=%s AND (NOT p.synthetic OR %s) AND (s.content_version=ANY(%s) OR s.content_version IS NULL) '
            'ORDER BY p.published_at,p.id,s.position',
            (self.workspace_id, include_synthetic, list(versions)),
        ).fetchall()
        for row in rows:
            reference = SupportReference(str(row['observation_id']), str(row['derivation_id']), tuple(str(i) for i in row['assertion_ids']), tuple(str(i) for i in row['metric_ids']))
            member = self.evidence.read((reference,), actor, purpose='process', include_synthetic=include_synthetic, connection=connection)[0]
            if member['availability'] == 'available' and member['support_status'] == 'current':
                existing.setdefault(member['content_version'], str(row['publication_id']))
                if row['content_version'] is None:
                    connection.execute('UPDATE knowledge_publication_support SET content_version=%s WHERE publication_id=%s AND position=%s', (member['content_version'], row['publication_id'], row['position']))
        return existing

    def find_request(self, request_id: str, actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> dict[str, Any] | None:
        """Find committed source-free metadata after a lost publication acknowledgment.

        This preserves exact source-free membership, original producer and
        coverage independently of current value permissions. Request text alone
        establishes no caller-owned task/run lineage.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT id,producer_id,producer_kind,coverage,synthetic FROM knowledge_publications WHERE workspace_id=%s AND request_id=%s', (self.workspace_id, request_id)).fetchone()
            if row is None:
                return None
            if row['synthetic'] and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            support = connection.execute('SELECT observation_id,derivation_id,assertion_ids,metric_ids FROM knowledge_publication_support WHERE publication_id=%s ORDER BY position', (row['id'],)).fetchall()
            interpretations = connection.execute('SELECT interpretation_id FROM knowledge_publication_interpretations WHERE publication_id=%s ORDER BY position', (row['id'],)).fetchall()
        return {'publication_id': str(row['id']), 'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'coverage': row['coverage'],
                'support': [{'observation_id': str(s['observation_id']), 'derivation_id': str(s['derivation_id']),
                             'assertion_ids': [str(i) for i in s['assertion_ids']], 'metric_ids': [str(i) for i in s['metric_ids']]} for s in support],
                'interpretation_ids': [str(i['interpretation_id']) for i in interpretations]}

    def list(self, actor: ActorContext, *, include_synthetic: bool = False, limit: int | None = None, newest_first: bool = False, connection=None) -> list[dict[str, Any]]:
        """List committed publication metadata within the trusted actor's workspace."""
        actor.require_workspace(self.workspace_id)
        if limit is not None and (type(limit) is not int or not 1 <= limit <= 1000):
            raise EvidenceError('invalid_publication_limit')
        order = 'published_at DESC,id DESC' if newest_first else 'published_at,id'
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            rows = connection.execute('SELECT id,published_at,producer_id,producer_kind,coverage FROM knowledge_publications WHERE workspace_id=%s AND (NOT synthetic OR %s) ORDER BY ' + order + ' LIMIT %s', (self.workspace_id, include_synthetic, limit)).fetchall()
        return [{'publication_id': str(row['id']), 'published_at': row['published_at'].isoformat(),
                 'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'coverage': row['coverage']} for row in rows]

    def eligibility_window(self, actor, *, frontier, after, limit, include_synthetic, connection):
        """Enumerate source-free support rows, including duplicate/superseded work.

        Successor order stays publication timestamp/UUID order within the frozen
        committed frontier. Enumeration order is frontier descending/member ascending.
        No source policy or relevance filter is pushed ahead of successor choice.
        """
        actor.require_workspace(self.workspace_id)
        rows = connection.execute('SELECT s.*,p.frontier_position,p.published_at,p.method_version,p.producer_id,p.producer_kind, '
            'NOT EXISTS (SELECT 1 FROM knowledge_publication_support n JOIN knowledge_publications q ON q.id=n.publication_id '
            'WHERE n.observation_id=s.observation_id AND n.derivation_id=s.derivation_id AND q.workspace_id=p.workspace_id '
            'AND q.frontier_position<=%s AND (NOT q.synthetic OR %s) AND (q.published_at,q.id)>(p.published_at,p.id)) AS newest '
            'FROM knowledge_publication_support s JOIN knowledge_publications p ON p.id=s.publication_id '
            'WHERE p.workspace_id=%s AND p.frontier_position<=%s AND (NOT p.synthetic OR %s) '
            'AND (p.frontier_position<%s OR (p.frontier_position=%s AND s.position>%s)) '
            'ORDER BY p.frontier_position DESC,s.position LIMIT %s',
            (frontier, include_synthetic, self.workspace_id, frontier, include_synthetic, after[0], after[0], after[1], limit)).fetchall()
        return [{'publication_id': str(r['publication_id']), 'observation_id': str(r['observation_id']), 'derivation_id': str(r['derivation_id']),
                 'assertion_ids': [str(i) for i in r['assertion_ids']], 'metric_ids': [str(i) for i in r['metric_ids']],
                 'key': [r['frontier_position'], r['position']], 'newest': r['newest']} for r in rows]

    def read_members(self, publication_id, references, interpretation_ids, actor, *, purpose, include_synthetic, connection):
        """Materialize nominated exact publication members without reading siblings."""
        actor.require_workspace(self.workspace_id)
        row = connection.execute('SELECT * FROM knowledge_publications WHERE id=%s AND workspace_id=%s', (publication_id, self.workspace_id)).fetchone()
        if row is None:
            raise EvidenceError('knowledge_publication_not_found')
        if row['synthetic'] and not include_synthetic:
            raise EvidenceError('synthetic_evidence_excluded')
        selected = connection.execute('SELECT * FROM knowledge_publication_support WHERE publication_id=%s AND observation_id=ANY(%s::uuid[])',
                                      (publication_id, [r.observation_id for r in references])).fetchall()
        memberships = {(str(r['observation_id']), str(r['derivation_id']), tuple(str(i) for i in r['assertion_ids']), tuple(str(i) for i in r['metric_ids'])) for r in selected}
        if any((r.observation_id, r.derivation_id, r.assertion_ids, r.metric_ids) not in memberships for r in references):
            raise EvidenceError('publication_support_mismatch')
        claims = connection.execute('SELECT interpretation_id FROM knowledge_publication_interpretations WHERE publication_id=%s AND interpretation_id=ANY(%s::uuid[])', (publication_id, list(interpretation_ids))).fetchall()
        restrictions = [{'observation_id': r.observation_id, 'assertion_ids': list(r.assertion_ids)} for r in references]
        invalid = connection.execute('SELECT a.id FROM knowledge_assertions a WHERE a.id=ANY(%s::uuid[]) AND NOT EXISTS '
            '(SELECT 1 FROM jsonb_to_recordset(%s) AS x(observation_id uuid,assertion_ids uuid[]) '
            'WHERE x.observation_id=a.observation_id AND a.source_assertion_id=ANY(x.assertion_ids))',
            (list(interpretation_ids), Jsonb(restrictions))).fetchall()
        if len(claims) != len(interpretation_ids) or invalid:
            raise EvidenceError('publication_interpretation_support_mismatch')
        members = self.evidence.read(tuple(references), actor, purpose=purpose, include_synthetic=include_synthetic, connection=connection)
        interpretations = KnowledgeStore(self.db, self.workspace_id).read_interpretations(tuple(interpretation_ids), actor, purpose=purpose,
                include_synthetic=include_synthetic, connection=connection)
        return {'publication_id': publication_id, 'published_at': row['published_at'].isoformat(), 'method_version': row['method_version'],
                'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'members': members, 'interpretations': interpretations}

    def read(self, publication_id: str, actor: ActorContext, *, purpose: Literal['display', 'process'] = 'display', include_synthetic: bool = False, connection=None) -> dict[str, Any]:
        """Reopen committed membership under current policy without replacing support."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            row = connection.execute('SELECT * FROM knowledge_publications WHERE id=%s AND workspace_id=%s', (publication_id, self.workspace_id)).fetchone()
            if row is None:
                raise EvidenceError('knowledge_publication_not_found')
            if row['synthetic'] and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            rows = connection.execute('SELECT * FROM knowledge_publication_support WHERE publication_id=%s ORDER BY position', (publication_id,)).fetchall()
            references = tuple(SupportReference(str(r['observation_id']), str(r['derivation_id']), tuple(str(i) for i in r['assertion_ids']), tuple(str(i) for i in r['metric_ids'])) for r in rows)
            members = self.evidence.read(references, actor, purpose=purpose, include_synthetic=include_synthetic, connection=connection)
            interpretation_rows = connection.execute('SELECT interpretation_id FROM knowledge_publication_interpretations WHERE publication_id=%s ORDER BY position', (publication_id,)).fetchall()
            interpretations = KnowledgeStore(self.db, self.workspace_id).read_interpretations(
                tuple(str(r['interpretation_id']) for r in interpretation_rows), actor, purpose=purpose, include_synthetic=include_synthetic, connection=connection)
        return {'publication_id': publication_id, 'workspace_id': self.workspace_id, 'published_at': row['published_at'].isoformat(),
                'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'method_version': row['method_version'],
                'coverage': row['coverage'], 'members': members, 'interpretations': interpretations,
                'current_coverage': {'available_members': sum(m['availability'] == 'available' for m in members),
                                     'unavailable_members': sum(m['availability'] != 'available' for m in members),
                                     'superseded_members': sum(m['support_status'] != 'current' for m in members)}}

    def current_members(self, publication_ids, actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> dict[str, Any]:
        """Count the available and the unavailable members of each named publication of the workspace, with no source value (S29).

        A member is available when its source permits display now and its derivation is current, as in ``read``. The result is
        ``{publications, owner}``: ``publications`` maps an ID to ``{available_members, unavailable_members}`` and leaves out
        an unknown ID; ``owner`` is the freshness metadata of the source check, or None when no member was checked. A member
        that the workspace does not have, or whose stored policy cannot be read, is unavailable.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            known = connection.execute('SELECT id::text AS id FROM knowledge_publications WHERE workspace_id=%s AND id=ANY(%s::uuid[])',
                                       (self.workspace_id, list(publication_ids))).fetchall()
            rows = connection.execute('SELECT publication_id::text AS publication_id,observation_id::text AS observation_id,derivation_id::text AS derivation_id '
                                      'FROM knowledge_publication_support WHERE publication_id=ANY(%s::uuid[]) ORDER BY observation_id,derivation_id',
                                      ([row['id'] for row in known],)).fetchall()
            pairs = self.evidence.known_pairs(dict.fromkeys((r['observation_id'], r['derivation_id']) for r in rows), actor,
                                              include_synthetic=include_synthetic, connection=connection)
            answers = [(call, self.evidence.validity(call, actor, include_synthetic=include_synthetic, connection=connection)) for call in _calls(pairs)]
        available = {pair for call, answer in answers for pair in call
                     if answer['members'][pair[0]]['can_display'] and answer['members'][pair[0]]['current']}
        publications = {row['id']: {'available_members': 0, 'unavailable_members': 0} for row in known}
        for row in rows:
            state = 'available_members' if (row['observation_id'], row['derivation_id']) in available else 'unavailable_members'
            publications[row['publication_id']][state] += 1
        owner = {'checked_at': min(answer['checked_at'] for _, answer in answers),
                 'frontier': hashlib.sha256(json.dumps([answer['frontier'] for _, answer in answers]).encode()).hexdigest(),
                 'expiries': [expiry for _, answer in answers for expiry in answer['expiries']]} if answers else None
        return {'publications': publications, 'owner': owner}


def _calls(pairs: tuple[tuple[str, str], ...]) -> list[list[tuple[str, str]]]:
    """Split pairs into validity calls of at most ``VALIDITY_LIMIT`` pairs, each observation at most one time in a call."""
    turns: list[list[tuple[str, str]]] = []
    seen: dict[str, int] = {}
    for pair in pairs:
        turn = seen.get(pair[0], 0)
        seen[pair[0]] = turn + 1
        if turn == len(turns):
            turns.append([])
        turns[turn].append(pair)
    return [turn[start:start + VALIDITY_LIMIT] for turn in turns for start in range(0, len(turn), VALIDITY_LIMIT)]
