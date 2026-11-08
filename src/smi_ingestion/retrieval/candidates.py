"""Batch inspection of exact caller-nominated canonical support, without values."""

from contextlib import nullcontext
from dataclasses import asdict
from datetime import datetime, timezone

from psycopg.types.json import Jsonb

from ..evidence import EvidenceError, policy_allows, policy_from_json
from .lifecycle import purge
from .terms import INDEX_VERSION, contains, keys, logical_hits

AUTOMATIC_MATCHING_PROFILE = 'observed-human-fields-native-id-v1'
HUMAN_TEXT_FIELDS = frozenset({'caption', 'title', 'description', 'handle', 'nickname', 'display_name', 'biography'})


def _automatic_values(item):
    values = [item['native_id']]
    if item.get('state') == 'observed':
        value = item['value']
        if item['field'] in HUMAN_TEXT_FIELDS and isinstance(value, str):
            values.append(value)
        elif (isinstance(value, dict) and value.keys() == {'platform', 'namespace', 'kind', 'native_id'}
              and all(isinstance(v, str) and v.strip() and '\x00' not in v for v in value.values()) and value['kind'] in {'account', 'content'}):
            values.append(value['native_id'])
    return values


OVERLAP_SQL = (
    'WITH requested AS (SELECT * FROM jsonb_to_recordset(%s) AS x(position int,observation_id uuid,derivation_id uuid,assertion_ids uuid[],metric_ids uuid[])) '
    'SELECT f.id FROM requested x JOIN field_assertions f ON f.derivation_id=x.derivation_id AND f.id=ANY(x.assertion_ids) '
    'WHERE f.retrieval_terms && %s::text[] UNION ALL '
    'SELECT m.id FROM requested x JOIN metric_observations m ON m.derivation_id=x.derivation_id AND m.id=ANY(x.metric_ids) '
    'WHERE m.retrieval_terms && %s::text[]'
)


def _within_publication_window(items, start, end):
    if start is None and end is None:
        return True
    value = None
    for item in items:
        if item.get('field') == 'published_at' and item.get('state') == 'observed':
            value = item['value']
    try:
        published = datetime.fromisoformat(value)
        if published.tzinfo is None or published.utcoffset() is None:
            return False
    except (TypeError, ValueError):
        return False
    return (start is None or published >= start) and (end is None or published <= end)


class LiteralCandidates:
    """Return permission-checked source-free matching/ranking/account features."""

    def __init__(self, db, workspace_id='local'):
        self.db, self.workspace_id = db, workspace_id

    @staticmethod
    def _term_hits(connection, document, query_keys):
        """Resolve index overlap IDs under exact assertion/metric restrictions."""
        return {str(r['id']) for r in connection.execute(OVERLAP_SQL,
            (Jsonb(document), query_keys, query_keys)).fetchall()}

    def inspect(self, references, actor, *, logical_terms=(), literal='', purpose='display', include_synthetic=False,
                captured_from=None, captured_to=None, publication_from=None, publication_to=None, matching_profile=None, reference_time=None, connection=None):
        """Inspect at most 10,000 exact bundles on the caller's transaction.

        Metadata and matched IDs are not a grant to display source values. Locks
        remain held through the dependent manifest commit. Repeated references
        are permitted because knowledge counts duplicate publication candidates.
        """
        actor.require_workspace(self.workspace_id)
        if matching_profile is not None and matching_profile != AUTOMATIC_MATCHING_PROFILE:
            raise EvidenceError('incompatible_retrieval_matching_profile')
        if purpose not in {'display', 'process'} or not 1 <= len(references) <= 10000:
            raise EvidenceError('invalid_retrieval_candidates')
        reference_time = reference_time or datetime.now(timezone.utc)
        start = datetime.fromisoformat(captured_from) if captured_from else None
        end = datetime.fromisoformat(captured_to) if captured_to else None
        try:
            publication_start = datetime.fromisoformat(publication_from) if publication_from else None
            publication_end = datetime.fromisoformat(publication_to) if publication_to else None
            if (any(value is not None and (value.tzinfo is None or value.utcoffset() is None) for value in (publication_start, publication_end))
                    or publication_start is not None and publication_end is not None and publication_start > publication_end):
                raise ValueError
        except (ValueError, TypeError) as error:
            raise EvidenceError('invalid_retrieval_publication_window') from error
        document = [{'position': i, **asdict(r)} for i, r in enumerate(references)]
        with nullcontext(connection) if connection is not None else self.db.connect() as connection:
            rows = connection.execute('SELECT o.*,d.id AS derivation_id,d.active FROM source_observations o '
                'JOIN ingestion_runs r ON r.id=o.run_id JOIN derivations d ON d.observation_id=o.id '
                'WHERE o.id=ANY(%s::uuid[]) AND d.id=ANY(%s::uuid[]) AND r.workspace_id=%s ORDER BY o.id,d.id FOR UPDATE OF o FOR SHARE OF d',
                (list({r.observation_id for r in references}), list({r.derivation_id for r in references}), self.workspace_id)).fetchall()
            from ..dependencies import SourceDependencies

            SourceDependencies().reconcile(connection, observation_ids=[r['id'] for r in rows])
            refreshed = connection.execute('SELECT id,policy,retrieval_purged FROM source_observations WHERE id=ANY(%s::uuid[])', ([r['id'] for r in rows],)).fetchall()
            policies = {r['id']: r for r in refreshed}
            for row in rows:
                row.update(policies[row['id']])
            metadata = {(str(r['id']), str(r['derivation_id'])): r for r in rows}
            for row in rows:
                if not policy_allows(policy_from_json(row['policy']), 'retain'):
                    purge(connection, row['id'])
                    row['retrieval_purged'] = True
            eligibility = {}
            for position, reference in enumerate(references):
                row = metadata.get((reference.observation_id, reference.derivation_id))
                if row is None:
                    raise EvidenceError('ingested_support_not_found')
                policy = policy_from_json(row['policy'])
                eligibility[position] = bool(row['active'] and row['status'] == 'applied' and not row['retrieval_purged']
                    and (include_synthetic or not row['synthetic'])
                    and all(policy_allows(policy, action) for action in {'process', 'retain', purpose}))
            valid_captures = sorted({r['captured_at'] for position, reference in enumerate(references)
                if eligibility[position] and (r := metadata[(reference.observation_id, reference.derivation_id)])['captured_at'] is not None
                and r['captured_at'] <= reference_time}, reverse=True)
            capture_order = {value: position for position, value in enumerate(valid_captures)}
            prefix = 'WITH requested AS (SELECT * FROM jsonb_to_recordset(%s) AS x(position int,observation_id uuid,derivation_id uuid,assertion_ids uuid[],metric_ids uuid[])) '
            counts = connection.execute(prefix + 'SELECT x.position, '
                '(SELECT count(*) FROM field_assertions f WHERE f.derivation_id=x.derivation_id AND f.id=ANY(x.assertion_ids)) + '
                '(SELECT count(*) FROM metric_observations m WHERE m.derivation_id=x.derivation_id AND m.id=ANY(x.metric_ids)) AS n FROM requested x', (Jsonb(document),)).fetchall()
            for count in counts:
                reference = references[count['position']]
                if count['n'] != len(reference.assertion_ids) + len(reference.metric_ids):
                    raise EvidenceError('invalid_support_reference')
            permitted_document = [d for d in document if eligibility[d['position']]]
            params = (Jsonb(permitted_document),)
            fields = connection.execute(prefix +
                'SELECT x.position,f.id,f.state,f.value,f.field,f.entity_id,e.platform,e.namespace,e.kind,e.native_id,f.retrieval_terms,f.retrieval_version,f.retrieval_limited '
                'FROM requested x JOIN field_assertions f ON f.derivation_id=x.derivation_id AND f.id=ANY(x.assertion_ids) '
                'JOIN external_identities e ON e.entity_id=f.entity_id ORDER BY x.position,f.id', params).fetchall()
            metrics = connection.execute(prefix +
                'SELECT x.position,m.id,m.entity_id,e.platform,e.namespace,e.kind,e.native_id,m.retrieval_terms,m.retrieval_version,m.retrieval_limited '
                'FROM requested x JOIN metric_observations m ON m.derivation_id=x.derivation_id AND m.id=ANY(x.metric_ids) '
                'JOIN external_identities e ON e.entity_id=m.entity_id ORDER BY x.position,m.id', params).fetchall()
            # The GIN overlap supplies candidate IDs; verification below preserves
            # selected field boundaries and the stricter CJK logical-run rule.
            query_keys = sorted(set().union(*(keys(term) for term in logical_terms)))
            hit_ids = set()
            if query_keys:
                hit_ids = self._term_hits(connection, permitted_document, query_keys)
            by_position = [[] for _ in references]
            for item in fields + metrics:
                by_position[item['position']].append(item)
            output = []
            for position, reference in enumerate(references):
                row = metadata.get((reference.observation_id, reference.derivation_id))
                if row is None:
                    raise EvidenceError('ingested_support_not_found')
                policy = policy_from_json(row['policy'])
                eligible = eligibility[position]
                items = by_position[position]
                hits, matched, accounts = set(), [], {}
                literal_hit, limited = False, False
                if eligible:
                    for item in items:
                        limited |= item['retrieval_limited'] or item['retrieval_version'] != INDEX_VERSION
                        if item['retrieval_version'] != INDEX_VERSION:
                            continue
                        values = [item['native_id']]
                        if item.get('state') == 'observed':
                            values.append(item['value'])
                        logical_values = _automatic_values(item) if matching_profile == AUTOMATIC_MATCHING_PROFILE else values
                        item_hits = logical_hits(logical_values, logical_terms) if str(item['id']) in hit_ids else set()
                        explicit = bool(literal) and contains(values, literal)
                        if item_hits or explicit:
                            matched.append(str(item['id']))
                        hits |= item_hits
                        literal_hit |= explicit
                        key = {k: item[k] for k in ('platform', 'namespace', 'kind', 'native_id')}
                        if key['kind'] == 'account':
                            accounts[tuple(key.values())] = key
                        if item.get('field') == 'author_account' and item['state'] == 'observed':
                            key = item['value']
                            if isinstance(key, dict) and key.keys() == {'platform', 'namespace', 'kind', 'native_id'} and key['kind'] == 'account' and all(isinstance(v, str) and v for v in key.values()):
                                accounts[tuple(key[k] for k in ('platform', 'namespace', 'kind', 'native_id'))] = key
                output.append({'eligible': bool(eligible), 'current': bool(row['active']),
                    'process': policy_allows(policy, 'process'), 'retain': policy_allows(policy, 'retain'),
                    'logical_hits': sorted(hits), 'literal_hit': literal_hit, 'matched_ids': matched,
                    'platforms': sorted({i['platform'] for i in items}) if eligible else [],
                    'subject_ids': sorted({str(i['entity_id']) for i in items}) if eligible else [],
                    'observed_assertion_ids': [str(i['id']) for i in items if i.get('state') == 'observed'] if eligible else [],
                    'account_keys': list(accounts.values()), 'index_limited': bool(limited),
                    'within_publication_window': bool(eligible and _within_publication_window(items, publication_start, publication_end)),
                    'within_capture_window': bool(eligible and (not (start or end) or (row['captured_at'] is not None
                        and (start is None or row['captured_at'] >= start) and (end is None or row['captured_at'] < end)))),
                    'capture_order': capture_order.get(row['captured_at'], len(capture_order)) if eligible else len(capture_order)})
            return output
