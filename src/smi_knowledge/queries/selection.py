"""Knowledge-owned bounded windows, ranking and opaque continuation state."""

import uuid
from collections import defaultdict

from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.retrieval.terms import INDEX_VERSION, NORMALIZATION_VERSION, cjk, runs

from ..store import KnowledgeStore
from .scope import RANKING_VERSION


def _hard_matches(feature, scope):
    if scope.platforms and not set(scope.platforms).intersection(feature['platforms']):
        return False
    if scope.subject_ids and not set(scope.subject_ids).intersection(feature['subject_ids']):
        return False
    if not feature['within_capture_window'] or not feature['within_publication_window']:
        return False
    return True


def _matches(feature, scope):
    if not feature['eligible'] or not _hard_matches(feature, scope):
        return False
    if scope.selection_mode == 'accounts' or feature['target_hit']:
        return True
    explicit_runs = runs(scope.text)
    if (scope.selection_mode == 'insufficient' or (explicit_runs and not scope.subject_ids and all(cjk(t[0]) and len(t) == 1 for t in explicit_runs))):
        return False
    return (scope.selection_mode in {'accounts', 'browse'} or not (scope.text or scope.logical_terms or scope.derived_targets)
            or feature['target_hit'] or feature['literal_hit'] or bool(feature['logical_hits']))


def _rank(item, scope):
    candidate, feature = item
    return (-int(feature['target_hit'] or bool(scope.subject_ids)), -len(feature['logical_hits']),
            feature['capture_order'], candidate['observation_id'], candidate['derivation_id'], candidate['publication_id'])


def _accounts(items, limit):
    groups = defaultdict(list)
    unresolved = []
    for item in items:
        keys = item[1]['account_keys']
        if not keys:
            unresolved.append(item)
            continue
        for key in keys:
            groups[tuple(key[k] for k in ('platform', 'namespace', 'kind', 'native_id'))].append(item)
    # Dict insertion follows the best-ranked support for each account.
    admitted = set(list(groups)[:100])
    if any(len(item[1]['account_keys']) > 100 for item in items):
        raise EvidenceError('retrieval_account_projection_limit')
    considered = len(admitted)
    ordered, seen = [], set()
    for round_number in range(3):
        for group in list(groups.values())[:100]:
            if len(group) <= round_number:
                continue
            item = group[round_number]
            item_keys = {tuple(key[k] for k in ('platform', 'namespace', 'kind', 'native_id')) for key in item[1]['account_keys']}
            if not item_keys <= admitted:
                continue
            identity = (item[0]['observation_id'], item[0]['derivation_id'])
            if identity not in seen:
                seen.add(identity)
                ordered.append(item)
    selected = ordered[:limit]
    remainder = ordered[limit:] + [item for item in items if item[1]['account_keys'] and (item[0]['observation_id'], item[0]['derivation_id']) not in seen]
    selected_accounts = {tuple(key[k] for k in ('platform', 'namespace', 'kind', 'native_id')) for _, f in selected for key in f['account_keys']}
    return selected, remainder, {'distinct_accounts_considered': considered, 'distinct_accounts_selected': len(selected_accounts),
                     'account_associations_inspected': len(groups), 'unresolved_account_members': len(unresolved),
                     'account_limit': 100, 'per_account_evidence_limit': 3, 'account_limit_reached': len(groups) > 100}


def select_page(owner, scope, actor, *, purpose, include_synthetic, reference_time, connection):
    """Return selected exact refs/features; each issued next state is immutable."""
    if (scope.index_version, scope.normalization_version, scope.ranking_version) != (INDEX_VERSION, NORMALIZATION_VERSION, RANKING_VERSION):
        raise EvidenceError('incompatible_retrieval_version')
    context = scope.context_digest()
    if scope.continuation:
        row = connection.execute('SELECT * FROM knowledge_query_pages WHERE id=%s', (scope.continuation,)).fetchone()
        if row is None or (row['workspace_id'], row['context_digest'], row['actor_id'], row['actor_kind'], row['purpose'], row['include_synthetic'], row['method_version']) != (
                owner.workspace_id, context, actor.actor_id, actor.kind, purpose, include_synthetic, owner.method_version):
            raise EvidenceError('invalid_knowledge_continuation')
        state = row['state']
    else:
        owner.publications.lock_current(actor, connection=connection)
        frontier = connection.execute('SELECT coalesce(max(frontier_position),0) AS n FROM knowledge_publications WHERE workspace_id=%s', (owner.workspace_id,)).fetchone()['n']
        state = {'frontier': frontier, 'after': [frontier + 1, -1], 'pending': [], 'ranked': False, 'exhausted': False}
    coverage = {'scope': 'bounded_committed_publication_window', 'ranking_scope': 'inspected_window',
        'publication_frontier': state['frontier'], 'scan_bound': scope.scan_bound, 'metadata_inspections': 0, 'candidate_inspections': 0,
        'publication_limit': scope.scan_bound, 'publication_limit_reached': False, 'publications_scanned': 0,
        'unavailable_members': 0, 'process_denied_members': 0, 'superseded_members': 0, 'duplicate_members': 0,
        'nonmatching_members': 0, 'index_limited_members': 0, 'matched_members': 0, 'materialized_members': 0,
        'stale_members': 0, 'fresh_members': 0, 'freshness_unknown_members': 0, 'result_limit_reached': False,
        'member_limit': scope.limit, 'scope_digest': context, 'continuation': None, 'diagnostics': list(scope.diagnostics)}
    explicit_runs = runs(scope.text)
    if explicit_runs and all(cjk(t[0]) and len(t) == 1 for t in explicit_runs) and not (scope.subject_ids or scope.derived_targets):
        coverage['diagnostics'].append('insufficient_single_character_cjk')
    pending = state['pending']
    was_ranked = state['ranked']
    exhausted = state['exhausted']
    after = state['after']
    if not pending and not exhausted:
        size = max(1, scope.scan_bound // 2)
        pending = owner.publications.eligibility_window(actor, frontier=state['frontier'], after=after, limit=size,
                        include_synthetic=include_synthetic, connection=connection)
        coverage['metadata_inspections'] = len(pending)
        exhausted = len(pending) < size
        if pending:
            after = pending[-1]['key']
        was_ranked = False
    available = scope.scan_bound - coverage['metadata_inspections']
    inspected, uninspected = pending[:available], pending[available:]
    coverage['candidate_inspections'] = len(inspected)
    coverage['publications_scanned'] = len({c['publication_id'] for c in inspected + pending[:coverage['metadata_inspections']]})
    latest = [c for c in inspected if c['newest']]
    features = KnowledgeStore(owner.db, owner.workspace_id).retrieval_candidates(latest, scope, actor, purpose=purpose,
                include_synthetic=include_synthetic, reference_time=reference_time, connection=connection) if latest else []
    ranked = []
    for candidate, feature in zip(latest, features):
        if not feature['eligible']:
            coverage['unavailable_members'] += 1
            coverage['process_denied_members'] += int(not feature['process'])
            coverage['superseded_members'] += int(not feature['current'])
        elif _matches(feature, scope):
            ranked.append((candidate, feature))
        else:
            coverage['nonmatching_members'] += 1
        coverage['index_limited_members'] += int(feature['index_limited'])
    coverage['duplicate_members'] = len(inspected) - len(latest)
    if not was_ranked:
        ranked.sort(key=lambda item: _rank(item, scope))
    if scope.selection_mode == 'accounts':
        selected, remaining, accounts = _accounts(ranked, scope.limit)
        coverage.update(accounts)
    else:
        selected, remaining = ranked[:scope.limit], ranked[scope.limit:]
    # Saved pending order contains owner-side IDs only, never scores/capture dates.
    # Uninspected metadata remains a separate phase for scan_bound=1 progression.
    if remaining and uninspected:
        raise EvidenceError('invalid_retrieval_window_state')
    next_pending = [c for c, _ in remaining] or uninspected
    more = bool(next_pending) or not exhausted
    budget_reached = coverage['metadata_inspections'] + coverage['candidate_inspections'] == scope.scan_bound
    coverage['result_limit_reached'] = bool(more or budget_reached or (scope.selection_mode == 'accounts' and coverage['account_limit_reached']))
    coverage['publication_limit_reached'] = not exhausted
    coverage['matched_members'] = len(selected)
    coverage['materialized_members'] = len(selected)
    coverage['window_after'] = after
    if more or budget_reached:
        token = str(uuid.uuid4())
        next_state = {'frontier': state['frontier'], 'after': after, 'pending': next_pending,
                      'ranked': bool(remaining), 'exhausted': exhausted}
        connection.execute('INSERT INTO knowledge_query_pages(id,workspace_id,context_digest,actor_id,actor_kind,purpose,include_synthetic,method_version,state) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
            (token, owner.workspace_id, context, actor.actor_id, actor.kind, purpose, include_synthetic, owner.method_version, Jsonb(next_state)))
        coverage['continuation'] = token
    return selected, coverage
