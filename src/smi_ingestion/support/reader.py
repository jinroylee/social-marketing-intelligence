"""Read pinned source support without substituting current canonical values."""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from datetime import datetime, UTC
from decimal import Decimal
from typing import Any, Literal

from psycopg import sql
from psycopg.types.json import Jsonb

from ..adapters import selection as ranking
from ..db import Database
from ..dependencies import SourceDependencies
from ..evidence import EvidenceError, policy_allows, policy_from_json, policy_permits, readable_policy
from ..evidence_sets import ActorContext
from ..stored_json import tolerant_loads
from .dates import subject_published_at
from smi_ingestion import codes as wait_codes


def _json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return int(value) if value == int(value) else str(value)
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_value(item) for item in value]
    return value


@dataclass(frozen=True)
class SupportReference:
    """Exact source membership; IDs must belong to the nominated derivation."""

    observation_id: str
    derivation_id: str
    assertion_ids: tuple[str, ...]
    metric_ids: tuple[str, ...] = ()

    def __post_init__(self):
        try:
            if not isinstance(self.assertion_ids, tuple) or not isinstance(self.metric_ids, tuple):
                raise ValueError
            for value in (self.observation_id, self.derivation_id, *self.assertion_ids, *self.metric_ids):
                if str(uuid.UUID(value)) != value:
                    raise ValueError
            if (not self.assertion_ids and not self.metric_ids) or len(set(self.assertion_ids)) != len(self.assertion_ids) or len(set(self.metric_ids)) != len(self.metric_ids):
                raise ValueError
            if len(self.assertion_ids) + len(self.metric_ids) > 1000:
                raise ValueError
        except (ValueError, TypeError, AttributeError) as error:
            raise EvidenceError('invalid_support_reference') from error


VALIDITY_LIMIT = 10_000


def _pairs(references) -> tuple[tuple[str, str], ...]:
    """Validate canonical, unique ``(observation_id, derivation_id)`` pairs within the validity bound."""
    pairs = []
    try:
        for observation_id, derivation_id in references:
            if str(uuid.UUID(observation_id)) != observation_id or str(uuid.UUID(derivation_id)) != derivation_id:
                raise ValueError('non-canonical id')
            pairs.append((observation_id, derivation_id))
    except (ValueError, TypeError, AttributeError):
        raise EvidenceError('invalid_support_selection') from None
    if not 1 <= len(pairs) <= VALIDITY_LIMIT or len({pair[0] for pair in pairs}) != len(pairs):
        raise EvidenceError('invalid_support_selection')
    return tuple(pairs)


class IngestedEvidence:
    """Public exact-support reader with current policy and source transaction locks."""

    def __init__(self, db: Database, workspace_id: str = 'local'):
        self.db = db
        self.workspace_id = workspace_id

    def run_lineage(self, run_id: str, actor: ActorContext, *, include_synthetic: bool = False) -> dict[str, Any]:
        """Read bounded, content-free run history without files or collector access.

        Return at most 100 observations and 20 derivations per observation,
        with explicit truncation. Historical effects survive policy withdrawal;
        source dates require current process/display/retention permission and
        explicit synthetic visibility. Checkpoints, raw coverage and issue text
        stay private to acquisition. This read never advances a run.
        """
        actor.require_workspace(self.workspace_id)
        if type(include_synthetic) is not bool:
            raise EvidenceError('invalid_synthetic_visibility')
        with self.db.connect() as connection:
            SourceDependencies().reconcile(connection, workspace_id=self.workspace_id)
            run = connection.execute('SELECT id,status,input_complete,created_at,requests_used,bytes_used,records_used,waiting '
                                     'FROM ingestion_runs WHERE id=%s AND workspace_id=%s', (run_id, self.workspace_id)).fetchone()
            if run is None:
                raise EvidenceError('ingestion_run_not_found')
            counts = connection.execute('SELECT status,count(*) AS n FROM source_observations WHERE run_id=%s GROUP BY status', (run_id,)).fetchall()
            rows = connection.execute('SELECT id,status,synthetic,policy,captured_at,source_as_of,ingested_at,adapter_id,provider_id,format_version '
                                      'FROM source_observations WHERE run_id=%s ORDER BY item_index,id LIMIT 101', (run_id,)).fetchall()
            issue_count = connection.execute('SELECT count(*) AS n FROM ingestion_issues WHERE run_id=%s', (run_id,)).fetchone()['n']
            observations = []
            for row in rows[:100]:
                derivations = connection.execute('SELECT id,mapper_key,policy_version,active,created_at FROM derivations '
                                                 'WHERE observation_id=%s ORDER BY created_at DESC,id DESC LIMIT 21', (row['id'],)).fetchall()
                policy = policy_from_json(row['policy'])
                permitted = all(policy_allows(policy, purpose) for purpose in ('process', 'display', 'retain'))
                visible = permitted and (include_synthetic or not row['synthetic'])
                observations.append({'observation_id': str(row['id']), 'status': row['status'], 'synthetic': row['synthetic'],
                    'source': {'adapter': row['adapter_id'], 'provider': row['provider_id'], 'format_version': row['format_version']},
                    'availability': 'available' if visible else 'unavailable',
                    'reason': None if visible else 'synthetic_evidence_excluded' if row['synthetic'] and not include_synthetic else 'source_policy_denied',
                    'captured_at': row['captured_at'] if visible else None, 'source_as_of': row['source_as_of'] if visible else None,
                    'ingested_at': row['ingested_at'],
                    'derivations': [{'derivation_id': str(d['id']), 'mapper_key': d['mapper_key'], 'policy_version': d['policy_version'],
                                     'support_status': 'current' if d['active'] else 'superseded_review_required', 'derived_at': d['created_at']} for d in derivations[:20]],
                    'derivations_truncated': len(derivations) > 20})
        return _json_value({'run_id': str(run['id']), 'status': run['status'], 'input_complete': run['input_complete'],
                'created_at': run['created_at'], 'requests_used': run['requests_used'], 'bytes_used': run['bytes_used'],
                'records_used': run['records_used'], 'counts': {r['status']: r['n'] for r in counts}, 'issue_count': issue_count,
                'waiting': {'code': run['waiting'].get('code') if run['waiting'].get('code') in {wait_codes.PROVIDER_PENDING, wait_codes.PROVIDER_OPERATION_AMBIGUOUS} else 'unclassified_wait',
                            'resumable': run['waiting'].get('code') == wait_codes.PROVIDER_PENDING and run['waiting'].get('resumable') is True} if run['waiting'] else None,
                'observations': observations, 'observations_truncated': len(rows) > 100,
                'limits': {'observations': 100, 'derivations_per_observation': 20}})

    def run_selection(self, run_id: str, actor: ActorContext, *, connection=None) -> dict[str, Any] | str | None:
        """Return the source-free selection basis of a discovery run, or None when it recorded none.

        The result holds only source positions, omission codes, the collected count, the
        run status and its issue codes. A stored value that cannot be read gives
        ``'unreadable'``; nothing raises at decoding.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            # Each checkpoint key decodes on its own, so an unreadable unrelated key cannot hide the selection.
            run = connection.execute("SELECT jsonb_typeof(checkpoint) AS kind,checkpoint ? 'selection' AS has_selection,"
                                     "(checkpoint->'selection')::text AS selection,(checkpoint->'position')::text AS position,"
                                     "checkpoint->>'phase' AS phase,status FROM ingestion_runs WHERE id=%s AND workspace_id=%s",
                                     (run_id, self.workspace_id)).fetchone()
            if run is None:
                raise EvidenceError('ingestion_run_not_found')
            issues = [row['code'] for row in connection.execute(
                'SELECT code FROM ingestion_issues WHERE run_id=%s ORDER BY id LIMIT 100', (run_id,)).fetchall()]
        if run['kind'] != 'object':
            return 'unreadable'
        if not run['has_selection']:
            return None
        saved = _decoded(run['selection'])
        if not isinstance(saved, dict) or set(saved) != {'policy_digest', 'ranked', 'omitted'}:
            return 'unreadable'
        ranked, omitted = saved['ranked'], saved['omitted']
        if (not isinstance(saved['policy_digest'], str) or len(saved['policy_digest']) != 64
                or not isinstance(ranked, list) or len(ranked) > 100 or not all(_position(p) for p in ranked)
                or len(set(ranked)) != len(ranked) or not isinstance(omitted, list) or len(omitted) > 100
                or not all(isinstance(o, list) and len(o) == 2 and _position(o[0]) and isinstance(o[1], str) and len(o[1]) <= 64
                           for o in omitted)):
            return 'unreadable'
        position = _decoded(run['position'])
        if position is None:
            collected = len(ranked) if run['phase'] == 'completed' else 0
        elif type(position) is int and 0 <= position <= len(ranked):
            collected = position
        else:
            return 'unreadable'
        return {'policy_digest': saved['policy_digest'], 'ranked': list(ranked), 'omitted': [list(o) for o in omitted],
                'collected': collected, 'run_status': run['status'], 'issues': issues}

    def rank_inputs(self, observation_ids, actor: ActorContext, *, include_synthetic: bool = False) -> dict[str, Any]:
        """Return each observation's recorded rank inputs under current display policy.

        Values are ``'legacy_unrecorded'`` when the stored coverage has no readable rank
        inputs, and ``'unavailable'`` when current policy does not permit display. Members
        of a stored object that cannot be read are projected as null.
        """
        actor.require_workspace(self.workspace_id)
        if type(include_synthetic) is not bool:
            raise EvidenceError('invalid_synthetic_visibility')
        try:
            identities = [str(uuid.UUID(str(value))) for value in observation_ids]
        except (TypeError, ValueError, AttributeError) as error:
            raise EvidenceError('ingested_support_not_found') from error
        if len(identities) > 100:
            raise EvidenceError('invalid_rank_input_request')
        with self.db.connect() as connection:
            checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
            rows = connection.execute(
                "SELECT o.id,o.synthetic,o.policy::text AS policy,jsonb_typeof(o.coverage->'discovery'->'rank_inputs') AS kind,"
                "(o.coverage->'discovery'->'rank_inputs'->'published_at')::text AS published_at,"
                "(o.coverage->'discovery'->'rank_inputs'->'recency_bucket')::text AS recency_bucket,"
                "(o.coverage->'discovery'->'rank_inputs'->'engagement')::text AS engagement,"
                "(o.coverage->'discovery'->'rank_inputs'->'unknowns')::text AS unknowns "
                'FROM source_observations o JOIN ingestion_runs r ON r.id=o.run_id WHERE o.id=ANY(%s::uuid[]) AND r.workspace_id=%s',
                (identities, self.workspace_id)).fetchall()
        found = {str(row['id']): row for row in rows}
        if set(found) != set(identities):
            raise EvidenceError('ingested_support_not_found')
        if any(row['synthetic'] for row in rows) and not include_synthetic:
            raise EvidenceError('synthetic_evidence_excluded')
        result: dict[str, Any] = {}
        for identity in identities:
            row = found[identity]
            policy = readable_policy(row['policy'])
            if policy is None or not policy_permits(policy, 'display', checked_at):
                result[identity] = 'unavailable'
                continue
            # Each member decodes on its own: one unreadable member is null, the others are kept.
            result[identity] = (_rank_projection({name: _decoded(row[name]) for name in _RANK_MEMBERS})
                                if row['kind'] == 'object' else 'legacy_unrecorded')
        return result

    def select_run(self, run_id: str, actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> tuple[SupportReference, ...]:
        """Select up to 100 applied observations and their current exact assertions."""
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            run = connection.execute('SELECT id FROM ingestion_runs WHERE id=%s AND workspace_id=%s', (run_id, self.workspace_id)).fetchone()
            if run is None:
                raise EvidenceError('ingestion_run_not_found')
            rows = connection.execute(
                'SELECT o.id,d.id AS derivation_id FROM source_observations o JOIN derivations d ON d.observation_id=o.id '
                "WHERE o.run_id=%s AND o.status='applied' AND d.active AND (NOT o.synthetic OR %s) ORDER BY o.item_index LIMIT 101",
                (run_id, include_synthetic),
            ).fetchall()
            if len(rows) > 100:
                raise EvidenceError('support_selection_limit')
            references = []
            for row in rows:
                fields = connection.execute('SELECT id FROM field_assertions WHERE derivation_id=%s ORDER BY id', (row['derivation_id'],)).fetchall()
                metrics = connection.execute('SELECT id FROM metric_observations WHERE derivation_id=%s ORDER BY id', (row['derivation_id'],)).fetchall()
                if fields or metrics:
                    references.append(SupportReference(str(row['id']), str(row['derivation_id']), tuple(str(f['id']) for f in fields), tuple(str(m['id']) for m in metrics)))
        return tuple(references)

    def require_run_support(self, run_id: str, references: tuple[SupportReference, ...], actor: ActorContext, *,
                            include_synthetic: bool = False, connection=None) -> None:
        """Validate exact applied support's immutable run lineage without reading values.

        Historical publication recovery still needs this lineage after source
        policy withdrawal or derivation supersession. This grants no permission
        to process/display values or publish support. Caller transactions retain
        the source/derivation locks through their dependent commit.
        """
        actor.require_workspace(self.workspace_id)
        if not 1 <= len(references) <= 100 or len({r.observation_id for r in references}) != len(references):
            raise EvidenceError('invalid_support_selection')
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            for reference in references:
                row = connection.execute(
                    'SELECT o.synthetic FROM source_observations o JOIN ingestion_runs r ON r.id=o.run_id '
                    'JOIN derivations d ON d.observation_id=o.id '
                    "WHERE o.id=%s AND d.id=%s AND o.run_id=%s AND r.workspace_id=%s AND o.status='applied' FOR SHARE OF o,d",
                    (reference.observation_id, reference.derivation_id, run_id, self.workspace_id),
                ).fetchone()
                if row is None:
                    raise EvidenceError('ingested_support_run_mismatch')
                if row['synthetic'] and not include_synthetic:
                    raise EvidenceError('synthetic_evidence_excluded')
                fields = connection.execute('SELECT count(*) AS n FROM field_assertions WHERE derivation_id=%s AND id=ANY(%s::uuid[])',
                                            (reference.derivation_id, list(reference.assertion_ids))).fetchone()['n']
                metrics = connection.execute('SELECT count(*) AS n FROM metric_observations WHERE derivation_id=%s AND id=ANY(%s::uuid[])',
                                             (reference.derivation_id, list(reference.metric_ids))).fetchone()['n']
                if fields != len(reference.assertion_ids) or metrics != len(reference.metric_ids):
                    raise EvidenceError('invalid_support_reference')

    def known_pairs(self, references, actor: ActorContext, *, include_synthetic: bool = False, connection=None) -> tuple[tuple[str, str], ...]:
        """Return the ``(observation_id, derivation_id)`` pairs that the workspace has, in the given order.

        A maintenance caller drops the other pairs, and without ``include_synthetic`` the synthetic pairs, before
        ``validity``, which refuses its whole selection for one such pair. No source value or policy is read. A text that
        is not a canonical UUID is not a known pair.
        """
        actor.require_workspace(self.workspace_id)
        pairs = []
        for observation_id, derivation_id in references:
            try:
                if str(uuid.UUID(observation_id)) == observation_id and str(uuid.UUID(derivation_id)) == derivation_id:
                    pairs.append((observation_id, derivation_id))
            except (ValueError, TypeError, AttributeError):
                continue
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            rows = connection.execute(
                'SELECT o.id,d.id AS derivation_id FROM jsonb_to_recordset(%s) AS x(observation_id uuid,derivation_id uuid) '
                'JOIN source_observations o ON o.id=x.observation_id JOIN derivations d ON d.id=x.derivation_id AND d.observation_id=o.id '
                'JOIN ingestion_runs r ON r.id=o.run_id WHERE r.workspace_id=%s AND (NOT o.synthetic OR %s)',
                (Jsonb([{'observation_id': o, 'derivation_id': d} for o, d in pairs]), self.workspace_id, include_synthetic)).fetchall()
        known = {(str(row['id']), str(row['derivation_id'])) for row in rows}
        return tuple(pair for pair in pairs if pair in known)

    def require_exact(self, references: tuple[SupportReference, ...], actor: ActorContext, *, connection=None) -> None:
        """Raise ``invalid_support_reference`` unless each assertion and metric ID belongs to its nominated derivation.

        This is a content-free existence check in the workspace, also for synthetic, withdrawn and superseded support. It reads
        no source value or policy, purges nothing and gives no permission. ``validity`` checks only the observation and the
        derivation, so a caller that shows a count of saved references uses both.
        """
        actor.require_workspace(self.workspace_id)
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            for table, member in (('field_assertions', 'assertion_ids'), ('metric_observations', 'metric_ids')):
                named = {(r.observation_id, r.derivation_id, identity) for r in references for identity in getattr(r, member)}
                owned = connection.execute(
                    sql.SQL('SELECT d.observation_id,d.id AS derivation_id,x.id FROM {} x JOIN derivations d ON d.id=x.derivation_id '
                            'JOIN source_observations o ON o.id=d.observation_id JOIN ingestion_runs r ON r.id=o.run_id '
                            'WHERE x.id=ANY(%s::uuid[]) AND r.workspace_id=%s').format(sql.Identifier(table)),
                    (sorted({identity for _, _, identity in named}), self.workspace_id)).fetchall() if named else []
                if named - {(str(row['observation_id']), str(row['derivation_id']), str(row['id'])) for row in owned}:
                    raise EvidenceError('invalid_support_reference')

    def validity(self, references, actor: ActorContext, *, include_synthetic: bool = False, connection=None,
                 display_ids=None) -> dict[str, Any]:
        """Return content-free current state of exact ``(observation_id, derivation_id)`` pairs.

        No source value, link or date is read. ``checked_at`` is the database time
        of the (caller-owned) transaction; ``frontier`` is an opaque digest of the
        stored policy, retention purge, synthetic and derivation state of every
        pair; ``expiries`` holds the policy deadlines of the members whose policy
        permits display and retention at ``checked_at``, limited to ``display_ids`` (the
        observation IDs the caller will display) when it is given; the frontier
        and member states always cover every pair. A stored policy that cannot be read
        gives ``readable: false``: it permits no purpose and is never reconciled
        or purged. Readable policies are reconciled through the lifecycle port,
        and a retention loss purges the observation as ``read`` does. Accepts at
        most 10,000 pairs; synthetic support requires explicit visibility.
        """
        actor.require_workspace(self.workspace_id)
        if type(include_synthetic) is not bool:
            raise EvidenceError('invalid_synthetic_visibility')
        pairs = _pairs(references)
        selected = Jsonb([{'observation_id': o, 'derivation_id': d} for o, d in pairs])
        query = ('SELECT o.id,o.synthetic,o.policy::text AS policy,o.retrieval_purged,d.id AS derivation_id,d.active '
                 'FROM jsonb_to_recordset(%s) AS x(observation_id uuid,derivation_id uuid) '
                 'JOIN source_observations o ON o.id=x.observation_id JOIN derivations d ON d.id=x.derivation_id AND d.observation_id=o.id '
                 'JOIN ingestion_runs r ON r.id=o.run_id WHERE r.workspace_id=%s ORDER BY o.id')
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            checked_at = connection.execute('SELECT now() AS now').fetchone()['now']
            owned = connection.execute(query, (selected, self.workspace_id)).fetchall()
            if len(owned) != len(pairs):
                raise EvidenceError('ingested_support_not_found')
            if any(row['synthetic'] for row in owned) and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            policies = {row['id']: readable_policy(row['policy']) for row in owned}
            readable = [identity for identity, policy in policies.items() if policy is not None]
            if readable:
                SourceDependencies().reconcile(connection, observation_ids=readable)
            from ..retrieval.lifecycle import purge

            lost = [row['id'] for row in owned if not row['retrieval_purged'] and (policy := policies[row['id']]) is not None
                    and not policy_permits(policy, 'retain', checked_at)]
            if lost:
                for row in connection.execute('SELECT id FROM source_observations WHERE id=ANY(%s::uuid[]) ORDER BY id FOR UPDATE',
                                              (lost,)).fetchall():
                    purge(connection, row['id'])
            rows = connection.execute(query + ' FOR SHARE OF o,d', (selected, self.workspace_id)).fetchall()
        members, expiries, state = {}, [], []
        shown = frozenset(str(identity) for identity in display_ids) if display_ids is not None else frozenset()
        for row in rows:
            policy = readable_policy(row['policy'])
            flags = {f'can_{p}': policy is not None and policy_permits(policy, p, checked_at) for p in ('process', 'display', 'retain')}
            members[str(row['id'])] = {'readable': policy is not None, **flags, 'current': row['active'], 'synthetic': row['synthetic'],
                                       'derivation_id': str(row['derivation_id']), 'expires_at': policy.expires_at if policy else None}
            if (policy is not None and flags['can_display'] and flags['can_retain'] and policy.expires_at is not None
                    and (display_ids is None or str(row['id']) in shown)):
                expiries.append(policy.expires_at)
            state.append([str(row['id']), row['policy'], row['retrieval_purged'], row['synthetic'], str(row['derivation_id']), row['active']])
        frontier = hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()
        return {'checked_at': checked_at, 'frontier': frontier, 'expiries': expiries, 'members': members}

    def read(
        self, references: tuple[SupportReference, ...], actor: ActorContext, *,
        purpose: Literal['display', 'process'] = 'display', include_synthetic: bool = False, connection=None,
        published_at: bool = False,
    ) -> list[dict[str, Any]]:
        """Read only exact selected IDs; caller-owned transactions lock policy and derivations.

        With ``published_at=True`` each returned assertion entry of a permitted member
        also carries ``published_at``: the date of that entry's own subject in the
        nominated derivation, by ``subject_published_at`` (the observed text value, or
        ``None``; a date of a sibling subject is never used). The date is read under
        the same purpose check as the other values; a stored value that is not text
        is not decoded and gives ``None``. Without the keyword the result is unchanged.
        """
        actor.require_workspace(self.workspace_id)
        if purpose not in {'display', 'process'}:
            raise EvidenceError('invalid_evidence_purpose')
        if not 1 <= len(references) <= 100 or len({r.observation_id for r in references}) != len(references):
            raise EvidenceError('invalid_support_selection')
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            # Validate before cleanup, without upgrading healthy historical reads
            # that may share source locks with a dependent owner connection.
            owned = connection.execute('SELECT o.id,o.synthetic,o.policy,o.retrieval_purged FROM jsonb_to_recordset(%s) AS x(observation_id uuid,derivation_id uuid) '
                'JOIN source_observations o ON o.id=x.observation_id JOIN derivations d ON d.id=x.derivation_id AND d.observation_id=o.id '
                'JOIN ingestion_runs r ON r.id=o.run_id WHERE r.workspace_id=%s ORDER BY o.id',
                (Jsonb([{'observation_id': r.observation_id, 'derivation_id': r.derivation_id} for r in references]), self.workspace_id)).fetchall()
            if len(owned) != len(references):
                raise EvidenceError('ingested_support_not_found')
            if any(row['synthetic'] for row in owned) and not include_synthetic:
                raise EvidenceError('synthetic_evidence_excluded')
            SourceDependencies().reconcile(connection, observation_ids=[r['id'] for r in owned])
            from ..retrieval.lifecycle import purge

            lost = [r['id'] for r in owned if not r['retrieval_purged'] and not policy_allows(policy_from_json(r['policy']), 'retain')]
            if lost:
                # Take needed update locks before final source share locks. A
                # witnessed retention loss remains final even if policy recovers.
                rows = connection.execute('SELECT id FROM source_observations WHERE id=ANY(%s::uuid[]) ORDER BY id FOR UPDATE', (lost,)).fetchall()
                for row in rows:
                    purge(connection, row['id'])
            members = []
            for reference in references:
                row = connection.execute(
                    'SELECT o.*,d.active,d.mapper_key,d.policy_version,d.created_at AS derived_at FROM source_observations o '
                    'JOIN ingestion_runs r ON r.id=o.run_id JOIN derivations d ON d.observation_id=o.id '
                    'WHERE o.id=%s AND d.id=%s AND r.workspace_id=%s FOR SHARE OF o,d',
                    (reference.observation_id, reference.derivation_id, self.workspace_id),
                ).fetchone()
                if row is None:
                    raise EvidenceError('ingested_support_not_found')
                if row['synthetic'] and not include_synthetic:
                    raise EvidenceError('synthetic_evidence_excluded')
                fields = connection.execute(
                    'SELECT f.id::text AS assertion_id,f.entity_id::text AS subject_id,f.field,f.state,f.value,f.reason,'
                    'f.source_locator AS locator,e.platform,e.namespace,e.kind,e.native_id FROM field_assertions f '
                    'JOIN external_identities e ON e.entity_id=f.entity_id WHERE f.derivation_id=%s AND f.id=ANY(%s::uuid[]) ORDER BY f.id',
                    (reference.derivation_id, list(reference.assertion_ids)),
                ).fetchall()
                metrics = connection.execute(
                    'SELECT m.id::text AS metric_id,m.entity_id::text AS subject_id,m.definition,m.native_name,m.value,m.raw_display,m.precision,m.unit,m.measured_at,'
                    'm.source_locator AS locator,e.platform,e.namespace,e.kind,e.native_id FROM metric_observations m '
                    'JOIN external_identities e ON e.entity_id=m.entity_id WHERE m.derivation_id=%s AND m.id=ANY(%s::uuid[]) ORDER BY m.id',
                    (reference.derivation_id, list(reference.metric_ids)),
                ).fetchall()
                if len(fields) != len(reference.assertion_ids) or len(metrics) != len(reference.metric_ids) or row['status'] != 'applied':
                    raise EvidenceError('invalid_support_reference')
                # A capture/mapping/selection identity, independent of new run UUIDs.
                # Keep the raw digest inside the source owner; consumers get only
                # the one-way identity needed to compare already published support.
                version = {'capture': [row[key] for key in (
                    'adapter_id', 'provider_id', 'format_version', 'reference', 'payload_hash',
                    'captured_at', 'source_as_of', 'synthetic', 'mapper_key', 'policy_version')],
                    'fields': sorted((f['field'], f['locator'], f['platform'], f['namespace'], f['kind'], f['native_id']) for f in fields),
                    'metrics': sorted((m['definition'], m['locator'], m['platform'], m['namespace'], m['kind'], m['native_id']) for m in metrics)}
                content_version = hashlib.sha256(json.dumps(_json_value(version), sort_keys=True, default=str).encode()).hexdigest()
                policy = policy_from_json(row['policy'])
                permissions = {f'can_{p}': policy_allows(policy, p) for p in ('process', 'display', 'retain')}
                member = {**asdict(reference), 'support_status': 'current' if row['active'] else 'superseded_review_required',
                          'availability': 'available' if permissions[f'can_{purpose}'] else 'unavailable',
                          'policy': permissions}
                if member['availability'] == 'unavailable':
                    member['reason'] = 'source_policy_denied'
                else:
                    member.update(content_version=content_version, source_reference=row['reference'], run_id=str(row['run_id']), synthetic=row['synthetic'],
                                  provider=row['provider_id'], adapter=row['adapter_id'], captured_at=row['captured_at'],
                                  source_as_of=row['source_as_of'], ingested_at=row['ingested_at'], coverage=row['coverage'],
                                  policy=permissions,
                                  method={'mapper_key': row['mapper_key'], 'policy_version': row['policy_version'], 'derived_at': row['derived_at']},
                                  assertions=fields, metrics=metrics)
                    if published_at:
                        # Only a JSON string is decoded, so a tampered value cannot fail the driver decode.
                        dates = connection.execute(
                            "SELECT entity_id::text AS subject_id,field,state,"
                            "CASE WHEN jsonb_typeof(value)='string' THEN value #>> '{}' END AS value FROM field_assertions "
                            "WHERE derivation_id=%s AND field='published_at' AND entity_id=ANY(%s::uuid[])",
                            (reference.derivation_id, sorted({f['subject_id'] for f in fields}))).fetchall()
                        member['assertions'] = [{**f, 'published_at': subject_published_at(dates, f['subject_id'])} for f in fields]
                members.append(member)
        return _json_value(members)


_RANK_UNKNOWNS = frozenset({'engagement', 'published_at'})
_RANK_MEMBERS = ('published_at', 'recency_bucket', 'engagement', 'unknowns')


def _decoded(text: str | None) -> Any:
    """Decode stored JSON text tolerantly: oversized numbers stay text and too-deep values become a marker string."""
    return tolerant_loads(text) if text is not None else None


def _position(value: Any) -> bool:
    return type(value) is int and 1 <= value <= 100


def _rank_projection(stored: dict[str, Any]) -> dict[str, Any]:
    """Project recorded rank inputs, keeping each member only when it has the type and range the collector writes."""
    published = stored.get('published_at')
    if isinstance(published, str) and len(published) <= 40:
        try:
            parsed = datetime.fromisoformat(published)
            published = published if parsed.utcoffset() is not None and parsed.astimezone(UTC) else None
        except (ValueError, OverflowError):
            published = None
    else:
        published = None
    bucket = stored.get('recency_bucket')
    bucket = bucket if type(bucket) is int and abs(bucket) <= ranking.MAX_RANK_VALUE else None
    engagement = stored.get('engagement')
    if not (isinstance(engagement, dict) and set(engagement) == {'metric', 'value'} and isinstance(engagement['metric'], str)
            and len(engagement['metric']) <= 100 and ranking.count(engagement['value']) is not None):
        engagement = None
    unknowns = stored.get('unknowns')
    unknowns = sorted(set(unknowns)) if isinstance(unknowns, list) and all(isinstance(u, str) and u in _RANK_UNKNOWNS for u in unknowns) else None
    return {'published_at': published, 'recency_bucket': bucket, 'engagement': engagement,
            'trend': 'unknown_no_supported_baseline', 'unknowns': unknowns}
