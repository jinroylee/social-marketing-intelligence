"""Governed graph pages: seed and branch continuation over the pinned seed ordinals of one saved search.

A seed page lists the matching entities of one seed ordinal. Ordinal 0 is the query result that
``KnowledgeGraph.search`` pinned; ordinal n + 1 is one S07 ``KnowledgeQueries.search`` continuation, pinned
once in ``knowledge_graph_seed_pages``. A branch page continues one bounded breadth-first traversal from a
root over the projection of the first ``seed_pages`` ordinals. A cursor is the ID of a source-free manifest row
in ``knowledge_graph_pages``; it binds the request and the policy frontier of the page that issued it.

Each page reopens current process/display/retention and derivation health through the public owners. A
changed frontier or an expired cursor gives ``restart_required``. Stored JSON on the page path that cannot be
decoded, or that decodes with the wrong shape, gives only ``{search_id, workspace_id, status: "stored_state_unreadable",
checked_at}``.
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, replace
from datetime import timedelta
import hashlib
from itertools import pairwise
import json
import re
from typing import Any
import uuid

from psycopg.types.json import Jsonb

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence

from ..queries import QueryScope
from .store import GraphTraversal, _matches, _projection, saved_scope

METHOD_VERSION = 'governed-graph-pages-v1'
TRAVERSAL_METHOD_VERSION = 'bounded-breadth-first-v1'
CURSOR_SECONDS = 900
ITEM_CAP = 786_432
FRONTIER_BATCH = 10_000
MAX_GENERATION = 2_147_483_647
NO_DEPENDENCIES = 'none'
ID_LIST_CAP = 2_000
# One page lists at most 2,500 IDs (67 bytes each in JSON at most): 167,500 bytes. With items of at most 786,432 bytes,
# 94,644 bytes stay for the other fields and the API envelope below the 1,048,576-byte response limit.
ID_BUDGET = 2_500
# The order in which the capped lists take the page ID budget, after the memberships of a branch page.
BUDGET_ORDER = ('seed_query_results', 'omitted_oversize', 'repeated_entity_ids', 'unavailable_entity_ids',
                'unavailable_relationship_ids')
LIMITATIONS = ('work_limit_excludes_projection_build', 'bounded_published_support', 'not_complete_market_coverage',
               'adjacency_does_not_establish_identity_equivalence', 'mentions_do_not_establish_use_or_endorsement')
_ENTITY = re.compile('[a-f0-9]{64}')
# Relationship IDs are assertion or interpretation UUIDs, or the 64-hex catalog association digest.
_RELATIONSHIP = re.compile('[a-f0-9]{64}|[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}')
# A stored query JSON value that decodes but has the wrong shape makes the owner read raise one of these.
_WRONG_SHAPE = (TypeError, KeyError, AttributeError)
# S07 continuation codes that make a stored seed cursor unusable for this actor or synthetic mode.
_CONTINUATION_REFUSALS = frozenset({'invalid_knowledge_continuation', 'knowledge_query_request_conflict'})


@dataclass(frozen=True)
class GraphPageBounds:
    """Per-call page bounds; graph traversal limits stay in ``GraphTraversal``.

    ``scan_bound`` is ``None`` or 1-10,000 and must equal the saved scan bound of the search (checked by the
    page). ``projection_member_limit`` (1-1,000) cuts the branch projection. ``byte_limit`` (4,096-786,432)
    bounds the sum of the item sizes of one page. A range or type error (``bool`` included) raises
    ``invalid_graph_page``.
    """

    scan_bound: int | None = None
    projection_member_limit: int = 500
    byte_limit: int = 262_144

    def __post_init__(self):
        if ((self.scan_bound is not None and (type(self.scan_bound) is not int or not 1 <= self.scan_bound <= 10_000))
                or type(self.projection_member_limit) is not int or not 1 <= self.projection_member_limit <= 1_000
                or type(self.byte_limit) is not int or not 4_096 <= self.byte_limit <= ITEM_CAP):
            raise EvidenceError('invalid_graph_page')


class _Unreadable(Exception):
    """Stored JSON on the page path cannot be decoded; the whole page fails closed."""

    def __init__(self, checked_at):
        super().__init__('stored_state_unreadable')
        self.checked_at = checked_at


def canonical(value) -> str:
    """Canonical JSON: sorted keys, no spaces, UTF-8 text."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def item_size(item) -> int:
    """UTF-8 byte length of the canonical JSON of one ``nodes`` or ``relationships`` item."""
    return len(canonical(item).encode())


def _canonical_uuid(value) -> bool:
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def _validate(search_id, root_id, traversal, cursor, generation, branch_id, bounds, include_synthetic):
    """Apply the structural rules (no stored value) in parameter order; the first failure raises."""
    if not _canonical_uuid(search_id):
        raise EvidenceError('invalid_graph_selection')
    if root_id is not None and (not isinstance(root_id, str) or not _ENTITY.fullmatch(root_id)):
        raise EvidenceError('invalid_graph_entity')
    if traversal is not None:
        if not isinstance(traversal, GraphTraversal):
            raise EvidenceError('invalid_graph_traversal')
        if root_id is None:
            raise EvidenceError('invalid_graph_page')
    if cursor is not None and not _canonical_uuid(cursor):
        raise EvidenceError('invalid_graph_page')
    if type(generation) is not int or not 0 <= generation <= MAX_GENERATION:
        raise EvidenceError('invalid_graph_page')
    if branch_id is not None and (root_id is None or not isinstance(branch_id, str) or not _ENTITY.fullmatch(branch_id)):
        raise EvidenceError('invalid_graph_page')
    if bounds is not None and not isinstance(bounds, GraphPageBounds):
        raise EvidenceError('invalid_graph_page')
    if type(include_synthetic) is not bool:
        raise EvidenceError('invalid_graph_page')


def _decode(text, checked_at):
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        raise _Unreadable(checked_at) from None


def _tuples(value):
    return tuple(_tuples(v) for v in value) if isinstance(value, list) else value


def _continuation_scope(document, token):
    """Rebuild the pinned ordinal-0 ``QueryScope`` with an S07 page token; the context digest is unchanged."""
    return QueryScope(**{**{key: _tuples(value) for key, value in document.items()}, 'continuation': token})


def _ids(values, pattern):
    """True for a strictly ascending list of IDs (sorted, no repeats), the only form that ``_issue`` stores."""
    return (isinstance(values, list) and all(isinstance(v, str) and pattern.fullmatch(v) for v in values)
            and all(a < b for a, b in pairwise(values)))


def _depth(value, max_hops):
    return type(value) is int and 0 <= value <= max_hops


def _valid_state(state, row, *, pinned, root_id, max_hops) -> bool:
    """Check the manifest state shape and its static bounds; a failure gives ``invalid_graph_cursor``.

    ``pinned`` is the number of pinned seed ordinals. Static bounds: ``0 <= ordinal < pinned``,
    ``1 <= seed_pages <= pinned``, each queue depth from 0 to ``max_hops`` in breadth-first order (the depths do not
    go down and differ by at most 1), the queue entities are unique and in ``seen``, the root is in ``seen``,
    ``page_issued`` is in ``issued`` and every list is strictly ascending. The bounds that need the projection
    (``position`` and the list contents) are in ``_fits_projection`` and ``_seed``.
    """
    if not isinstance(state, dict):
        return False
    if row['kind'] == 'seed':
        return (set(state) == {'kind', 'ordinal', 'issued', 'page_issued'} and state['kind'] == 'seed'
                and type(state['ordinal']) is int and state['ordinal'] == row['seed_ordinal'] and 0 <= state['ordinal'] < pinned
                and _ids(state['issued'], _ENTITY) and _ids(state['page_issued'], _ENTITY)
                and set(state['page_issued']) <= set(state['issued']))
    if not (set(state) == {'kind', 'seed_pages', 'queue', 'position', 'seen', 'seen_edges'} and state['kind'] == 'branch'
            and type(state['seed_pages']) is int and state['seed_pages'] == row['seed_pages'] and 1 <= state['seed_pages'] <= pinned
            and type(state['position']) is int and state['position'] >= 0
            and _ids(state['seen'], _ENTITY) and _ids(state['seen_edges'], _RELATIONSHIP) and root_id in state['seen']
            and isinstance(state['queue'], list) and bool(state['queue'])
            and all(isinstance(e, list) and len(e) == 2 and isinstance(e[0], str) and _depth(e[1], max_hops) for e in state['queue'])):
        return False
    entities, depths = [e[0] for e in state['queue']], [e[1] for e in state['queue']]
    return (len(set(entities)) == len(entities) and set(entities) <= set(state['seen'])
            and all(a <= b for a, b in pairwise(depths)) and depths[-1] - depths[0] <= 1)


def _fits_projection(state, nodes, adjacency) -> bool:
    """Check a stored branch state against the projection that issued it (the same projection when no restart).

    Bounds: ``seen`` is in the projection nodes, ``seen_edges`` is in the traversal relationships and
    ``position`` is less than the number of relationships of the queue head. So no list is longer than the
    projection, and the queue is not longer than ``seen``.
    """
    head = adjacency.get(state['queue'][0][0], [])
    edges = {edge['relationship_id'] for neighbors in adjacency.values() for edge, _ in neighbors}
    return set(state['seen']) <= set(nodes) and set(state['seen_edges']) <= edges and state['position'] < len(head)


def budgeted(lists, used):
    """Cut each list of ``lists`` (a ``BUDGET_ORDER`` key to a sorted list) to its share of the page ID budget.

    ``used`` IDs (the memberships of a branch page, at most 149) take the budget first. Then each list, in
    ``BUDGET_ORDER``, keeps its first IDs: at most ``ID_LIST_CAP`` and at most what the budget has left. Returns the
    cut lists and the ``list_truncation`` entries: the full ``count``, and ``truncated`` when an ID is not listed.
    """
    left, kept, truncation = ID_BUDGET - used, {}, {}
    for key in BUDGET_ORDER:
        ids = lists[key]
        kept[key] = ids[:max(0, min(ID_LIST_CAP, left))]
        left -= len(kept[key])
        truncation[key] = {'count': len(ids), 'truncated': len(ids) > len(kept[key])}
    return kept, truncation


def _bound(limit, actual, reached):
    return {'limit': limit, 'actual': actual, 'reached': bool(reached)}


def run_page(graph, search_id: str, actor: ActorContext, *, root_id=None, traversal=None, cursor=None, generation=0,
             branch_id=None, bounds=None, include_synthetic=False) -> dict[str, Any]:
    """Validate, then build one page on one transaction; see ``KnowledgeGraph.page``."""
    actor.require_workspace(graph.workspace_id)
    _validate(search_id, root_id, traversal, cursor, generation, branch_id, bounds, include_synthetic)
    request = {'search_id': search_id, 'root_id': root_id, 'traversal': traversal, 'cursor': cursor, 'generation': generation,
               'branch_id': branch_id, 'bounds': bounds or GraphPageBounds(), 'include_synthetic': include_synthetic}
    try:
        with graph.db.connect() as connection:
            return _Page(graph, connection, actor, request).run()
    except _Unreadable as unreadable:
        # The transaction rolled back; only fixed metadata leaves the page.
        return {'search_id': search_id, 'workspace_id': graph.workspace_id, 'status': 'stored_state_unreadable',
                'checked_at': unreadable.checked_at.isoformat()}


class _Page:
    """One page request on one caller-owned transaction."""

    def __init__(self, graph, connection, actor, request):
        self.graph, self.connection, self.actor = graph, connection, actor
        self.request = request
        self.synthetic = request['include_synthetic']
        self.displays: dict[str, dict] = {}

    # Owner reads -----------------------------------------------------------------------------------------------

    def _owner(self, call, *args, **kwargs):
        """Run one public owner read; a stored value that the driver cannot decode fails the page closed."""
        try:
            return call(*args, **kwargs)
        except (ValueError, RecursionError):
            raise _Unreadable(self.now) from None

    def _stored(self, call, *args, **kwargs):
        """Run one owner read of stored query JSON; a value that does not decode or has the wrong shape fails the page closed."""
        try:
            return self._owner(call, *args, **kwargs)
        except _WRONG_SHAPE:
            raise _Unreadable(self.now) from None

    def _display(self, result_id):
        """The display read of one query result; ``coverage`` must be an object and ``unknowns`` a list of strings."""
        if result_id not in self.displays:
            display = self._stored(self.graph.queries.read, result_id, self.actor, include_synthetic=self.synthetic,
                                   connection=self.connection)
            if not (isinstance(display['coverage'], dict) and isinstance(display['unknowns'], list)
                    and all(isinstance(reason, str) for reason in display['unknowns'])):
                raise _Unreadable(self.now)
            self.displays[result_id] = display
        return self.displays[result_id]

    def _ordinal(self, ordinal, result_id):
        """Usable members, claims and coverage of one pinned seed ordinal."""
        display, members, claims = self._stored(self.graph._usable_support, result_id, self.actor, include_synthetic=self.synthetic,
                                                connection=self.connection, display=self._display(result_id))
        return {'ordinal': ordinal, 'result_id': result_id, 'display': display, 'members': members, 'claims': claims}

    def _project(self, parts, members):
        """Project ``members`` (each tagged with its ordinal result) with the supported claims of ``parts``."""
        observations = {m['observation_id'] for m in members}
        claims = list({c['id']: c for part in parts for c in part['claims'] if c['observation_id'] in observations}.values())
        manifest = [entry for part in parts for entry in part['display']['manifest']]
        catalogs = self._owner(self.graph._catalogs, claims, self.actor, connection=self.connection)
        return _projection({'members': members, 'interpretations': claims, 'manifest': manifest}, catalogs)

    def _frontier(self, members, edges):
        """Policy frontier of the dependency set, and the ingestion member states for expiries.

        The dependency set is the ``(observation_id, derivation_id)`` pairs of ``members`` and the interpretation
        IDs of the derived relationships of the projection. An empty pair set gives ``"none"`` with no read.
        """
        if not members:
            return NO_DEPENDENCIES, {}
        pairs = []
        for result_id in dict.fromkeys(m['_result_id'] for m in members):
            nominated = [m['observation_id'] for m in members if m['_result_id'] == result_id]
            pairs.extend(self._owner(self.graph.queries.support_references, result_id, nominated, self.actor,
                                     include_synthetic=self.synthetic, connection=self.connection))
        pairs = list(dict.fromkeys(pairs))
        ingestion = self._owner(IngestedEvidence(self.graph.db, self.graph.workspace_id).validity, pairs, self.actor,
                                include_synthetic=self.synthetic, connection=self.connection)
        interpretations = sorted({e['relationship_id'] for e in edges if e['basis'] == 'derived'})
        knowledge = None
        if interpretations:
            batches = [interpretations[i:i + FRONTIER_BATCH] for i in range(0, len(interpretations), FRONTIER_BATCH)]
            knowledge = digest([self._owner(self.graph.queries.validity, batch, self.actor, include_synthetic=self.synthetic,
                                            connection=self.connection)['frontier'] for batch in batches])
        return digest({'ingestion': ingestion['frontier'], 'knowledge': knowledge}), ingestion['members']

    # Request flow ----------------------------------------------------------------------------------------------

    def run(self):
        request, connection = self.request, self.connection
        self.now = connection.execute('SELECT now() AS now').fetchone()['now']
        search = connection.execute('SELECT id,query_result_id,scope::text AS scope,method_version FROM knowledge_graph_searches '
                                    'WHERE id=%s AND workspace_id=%s', (request['search_id'], self.graph.workspace_id)).fetchone()
        if search is None:
            raise EvidenceError('graph_search_not_found')
        try:
            self.scope = saved_scope(_decode(search['scope'], self.now))
        except (TypeError, KeyError, EvidenceError):
            raise _Unreadable(self.now) from None
        self.search = search
        origin = self._display(str(search['query_result_id']))
        document = origin['scope']
        saved_scan = document.get('scan_bound') if isinstance(document, dict) else None
        if type(saved_scan) is not int or not 1 <= saved_scan <= 10_000:
            raise _Unreadable(self.now)
        bounds = request['bounds']
        if bounds.scan_bound is not None and bounds.scan_bound != saved_scan:
            raise EvidenceError('invalid_graph_page')
        self.origin, self.saved_scan = origin, saved_scan
        self.bounds = replace(bounds, scan_bound=saved_scan)
        self.traversal = request['traversal'] or (GraphTraversal() if request['root_id'] else None)
        self.traversal_digest = digest({'traversal': asdict(self.traversal) if self.traversal else None, 'bounds': asdict(self.bounds)})
        rows = connection.execute('SELECT ordinal,query_result_id FROM knowledge_graph_seed_pages WHERE search_id=%s ORDER BY ordinal',
                                  (request['search_id'],)).fetchall()
        self.ordinals = [str(search['query_result_id'])] + [str(r['query_result_id']) for r in rows]
        manifest = self._manifest() if request['cursor'] else None
        self.selection_digest = digest({'query_result_id': self.ordinals[0], 'publication_frontier': origin['coverage'].get('publication_frontier'),
                                        'scope_digest': origin['coverage'].get('scope_digest')})
        if request['root_id'] is None:
            return self._seed(manifest)
        seed_pages = manifest['state']['seed_pages'] if manifest else len(self.ordinals)
        derived = digest({'search_id': request['search_id'], 'root_id': request['root_id'],
                          'traversal_digest': self.traversal_digest, 'seed_pages': seed_pages})
        if request['branch_id'] is not None and request['branch_id'] != derived:
            raise EvidenceError('invalid_graph_branch')
        return self._branch(manifest, seed_pages, derived)

    def _manifest(self):
        """Look up and bind the cursor (AC5); decode its state."""
        request = self.request
        row = self.connection.execute(
            'SELECT id,workspace_id,search_id,kind,actor_id,actor_kind,include_synthetic,root_id,traversal_digest,seed_pages,'
            'seed_ordinal,policy_frontier,generation,method_version,expires_at <= now() AS expired,state::text AS state '
            'FROM knowledge_graph_pages WHERE id=%s', (request['cursor'],)).fetchone()
        expected = (self.graph.workspace_id, request['search_id'], 'seed' if request['root_id'] is None else 'branch',
                    self.actor.actor_id, self.actor.kind, self.synthetic, request['root_id'], self.traversal_digest,
                    request['generation'], METHOD_VERSION)
        if row is None or (row['workspace_id'], str(row['search_id']), row['kind'], row['actor_id'], row['actor_kind'],
                           row['include_synthetic'], row['root_id'], row['traversal_digest'], row['generation'],
                           row['method_version']) != expected:
            raise EvidenceError('invalid_graph_cursor')
        state = _decode(row['state'], self.now)
        if not _valid_state(state, row, pinned=len(self.ordinals), root_id=request['root_id'],
                            max_hops=self.traversal.max_hops if self.traversal else 0):
            raise EvidenceError('invalid_graph_cursor')
        return {**row, 'state': state}

    def _restart(self, manifest, expired, frontier):
        return expired or frontier != manifest['policy_frontier']

    # Seed pages ------------------------------------------------------------------------------------------------

    def _seed_projection(self, ordinal):
        part = self._ordinal(ordinal, self.ordinals[ordinal])
        members = [{**m, '_result_id': part['result_id']} for m in part['members']]
        nodes, edges = self._project([part], members)
        return part, members, nodes, edges

    def _continuation(self, token):
        """The saved ordinal-0 ``QueryScope`` with an S07 token; a saved key or value of the wrong type fails the page closed."""
        try:
            return _continuation_scope(self.origin['scope'], token)
        except _WRONG_SHAPE:
            raise _Unreadable(self.now) from None

    def _pin(self, ordinal, part, cursor):
        """Return the query result of seed ordinal ``ordinal``; pin it once through one S07 continuation."""
        connection = self.connection
        search_id = self.request['search_id']
        connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'knowledge-graph-seed:{search_id}',))
        row = connection.execute('SELECT query_result_id FROM knowledge_graph_seed_pages WHERE search_id=%s AND ordinal=%s',
                                 (search_id, ordinal)).fetchone()
        if row:
            return str(row['query_result_id'])
        token = part['display']['coverage'].get('continuation')
        if not token:
            raise EvidenceError('invalid_graph_cursor')
        try:
            scope = self._continuation(token)
            result = self._owner(self.graph.queries.search, scope, self.actor, request_id=f'graph:{search_id}:seed:{ordinal}',
                                 include_synthetic=self.synthetic, connection=connection)
        except EvidenceError as error:
            if error.code in _CONTINUATION_REFUSALS or error.code == 'invalid_knowledge_query_scope':
                raise EvidenceError('invalid_graph_cursor') from error
            raise
        connection.execute('INSERT INTO knowledge_graph_seed_pages(search_id,ordinal,query_result_id,source_cursor_id) VALUES (%s,%s,%s,%s)',
                           (search_id, ordinal, result['result_id'], cursor))
        return result['result_id']

    def _seed(self, manifest):
        issued, target = set(), 0
        if manifest:
            state = manifest['state']
            issuing = state['ordinal']
            part, members, nodes, edges = self._seed_projection(issuing)
            frontier, _ = self._frontier(members, edges)
            if self._restart(manifest, manifest['expired'], frontier):
                self._used = [issuing]
                gone = sorted(set(state['page_issued']) - set(nodes))
                return self._restarted(None, frontier, issuing, {'entity_ids': gone, 'relationship_ids': []}, self._limits())
            # Same frontier, so the same projection that issued ``page_issued``: it must be in its matches.
            if not set(state['page_issued']) <= {n['entity_id'] for n in _matches(nodes, self.scope)}:
                raise EvidenceError('invalid_graph_cursor')
            target = issuing + 1
            if target == len(self.ordinals):
                self.ordinals.append(self._pin(target, part, self.request['cursor']))
            issued = set(state['issued'])
        self._used = [target]
        part, members, nodes, edges = self._seed_projection(target)
        frontier, states = self._frontier(members, edges)
        matches = _matches(nodes, self.scope)
        repeated = sorted(n['entity_id'] for n in matches if n['entity_id'] in issued)
        returned, omitted, cut, actual, stop = [], [], [], 0, None
        for node in (n for n in matches if n['entity_id'] not in issued):
            size = item_size(node)
            if size > ITEM_CAP:
                omitted.append(node['entity_id'])
                continue
            if stop is None and len(returned) == self.scope.entity_limit:
                stop = 'nodes'
            elif stop is None and returned and actual + size > self.bounds.byte_limit:
                stop = 'bytes'
            if stop:
                cut.append(node['entity_id'])
            else:
                returned.append(node)
                actual += size
        nodes_reached, bytes_reached = stop == 'nodes', stop == 'bytes'
        coverage = part['display']['coverage']
        page_issued = sorted({n['entity_id'] for n in returned} | set(omitted) | set(cut))
        state = {'kind': 'seed', 'ordinal': target, 'issued': sorted(issued | set(page_issued)), 'page_issued': page_issued}
        limits = self._limits()
        inspections = coverage.get('metadata_inspections', 0) + coverage.get('candidate_inspections', 0)
        bounds = {'scan': _bound(limits['scan'], inspections, inspections == limits['scan']),
                  'members': _bound(limits['members'], len(part['display']['members']), coverage.get('result_limit_reached')),
                  'projection_members': _bound(limits['projection_members'], len(members), False),
                  'nodes': _bound(limits['nodes'], len(returned), nodes_reached),
                  'relationships': _bound(limits['relationships'], 0, False), 'work': _bound(limits['work'], 0, False),
                  'bytes': _bound(limits['bytes'], actual, bytes_reached or actual > limits['bytes'])}
        cursor = self._issue('seed', state, frontier, ordinal=target) if coverage.get('continuation') else None
        return self._result(
            status='ok' if members else 'empty', frontier=frontier, states=states, items=(returned, []), omitted=sorted(omitted),
            cursor=cursor, bounds=bounds, parts=[part], members=members,
            extra={'seed_ordinal': target, 'seed_truncation': {'omitted_matching_entities': len(cut), 'truncated': bool(cut)},
                   'repeated_entity_ids': repeated, 'branch_id': None, 'memberships': {}, 'traversal_coverage': None,
                   'unavailable_ids': {'entity_ids': [], 'relationship_ids': []}})

    # Branch pages ----------------------------------------------------------------------------------------------

    def _branch(self, manifest, seed_pages, branch_id):
        root, traversal = self.request['root_id'], self.traversal
        self._used = list(range(seed_pages))
        parts = [self._ordinal(n, self.ordinals[n]) for n in range(seed_pages)]
        usable = [{**m, '_result_id': part['result_id']} for part in parts for m in part['members']]
        kept = usable[:self.bounds.projection_member_limit]
        members = [m for m in kept if not traversal.observation_ids or m['observation_id'] in traversal.observation_ids]
        nodes, edges = self._project(parts, members)
        frontier, states = self._frontier(members, edges)
        last = parts[-1]['display']['coverage']
        limits = self._limits(seed_pages)
        bounds = {'scan': _bound(limits['scan'], 0, False),
                  'members': _bound(limits['members'], sum(len(p['display']['members']) for p in parts), bool(last.get('continuation'))),
                  'projection_members': _bound(limits['projection_members'], len(members), len(usable) > len(kept))}
        if manifest:
            state = manifest['state']
            if self._restart(manifest, manifest['expired'], frontier):
                gone = {'entity_ids': sorted(set(state['seen']) - {root} - set(nodes)),
                        'relationship_ids': sorted(set(state['seen_edges']) - {e['relationship_id'] for e in edges})}
                return self._restarted(branch_id, frontier, None, gone, limits, seed_pages=seed_pages)
        else:
            state = {'kind': 'branch', 'seed_pages': seed_pages, 'queue': [[root, 0]], 'position': 0, 'seen': [root], 'seen_edges': []}
        common = {'branch_id': branch_id, 'seed_ordinal': None, 'seed_truncation': None, 'repeated_entity_ids': []}
        if root not in nodes:
            bounds.update({key: _bound(limits[key], 0, False) for key in ('nodes', 'relationships', 'work', 'bytes')})
            return self._result(
                status='root_unavailable', frontier=frontier, states=states, items=([], []), omitted=[], cursor=None,
                bounds=bounds, parts=parts, members=members, seed_pages=seed_pages,
                extra={**common, 'memberships': {}, 'traversal_coverage': None,
                       'unavailable_ids': {'entity_ids': [root], 'relationship_ids': []}})
        adjacency = _adjacency(edges, traversal)
        if manifest and not _fits_projection(state, nodes, adjacency):
            raise EvidenceError('invalid_graph_cursor')
        walk = _walk(nodes, adjacency, traversal, state, self.bounds.byte_limit)
        returned_nodes, returned_edges, omitted = walk['nodes'], walk['edges'], walk['omitted']
        coverage = walk['coverage']
        bounds.update(nodes=_bound(limits['nodes'], len(returned_nodes), coverage['node_limit_reached']),
                      relationships=_bound(limits['relationships'], len(returned_edges), coverage['relationship_limit_reached']),
                      work=_bound(limits['work'], coverage['inspected_relationships'], coverage['work_limit_reached']),
                      bytes=_bound(limits['bytes'], walk['bytes'], walk['bytes_reached'] or walk['bytes'] > limits['bytes']))
        cursor = self._issue('branch', walk['state'], frontier, seed_pages=seed_pages, branch_id=branch_id) if walk['state'] else None
        empty = not manifest and not returned_nodes and not returned_edges and not omitted
        page_ids = sorted({n['entity_id'] for n in returned_nodes} | {i for i in omitted if i in nodes})
        return self._result(
            status='empty' if empty else 'ok', frontier=frontier, states=states, items=(returned_nodes, returned_edges),
            omitted=sorted(omitted), cursor=cursor, bounds=bounds, parts=parts, members=members,
            seed_pages=seed_pages,
            extra={**common, 'traversal_coverage': coverage, 'unavailable_ids': {'entity_ids': [], 'relationship_ids': []},
                   'memberships': {branch_id: {'entity_ids': page_ids, 'relationship_ids': sorted(
                       {e['relationship_id'] for e in returned_edges} | {i for i in omitted if i not in nodes})}}})

    # Output ----------------------------------------------------------------------------------------------------

    def _issue(self, kind, state, frontier, *, ordinal=None, seed_pages=None, branch_id=None):
        """Write one manifest row; its ID is the cursor. ``expires_at`` is transaction time plus 900 seconds."""
        cursor = str(uuid.uuid4())
        request = self.request
        self.connection.execute(
            'INSERT INTO knowledge_graph_pages(id,workspace_id,search_id,kind,actor_id,actor_kind,include_synthetic,root_id,branch_id,'
            'traversal_digest,support_digest,seed_pages,seed_ordinal,policy_frontier,generation,method_version,state,expires_at) '
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now() + interval '900 seconds')",
            (cursor, self.graph.workspace_id, request['search_id'], kind, self.actor.actor_id, self.actor.kind, self.synthetic,
             request['root_id'], branch_id, self.traversal_digest, self.support_digest, seed_pages or len(self.ordinals), ordinal,
             frontier, request['generation'], METHOD_VERSION, Jsonb(state)))
        return cursor

    def _limits(self, seed_pages=None):
        """The ``bounds`` limits of a seed page (``seed_pages=None``) or of a branch page over ``seed_pages`` ordinals.

        A normal page and a ``restart_required`` page of the same kind report these same limits.
        """
        if seed_pages is None:
            return {'scan': self.saved_scan, 'members': self.scope.member_limit, 'projection_members': self.scope.member_limit,
                    'nodes': self.scope.entity_limit, 'relationships': 0, 'work': 0, 'bytes': self.bounds.byte_limit}
        traversal = self.traversal
        return {'scan': self.saved_scan, 'members': self.scope.member_limit * seed_pages,
                'projection_members': self.bounds.projection_member_limit, 'nodes': traversal.node_limit,
                'relationships': traversal.relationship_limit, 'work': traversal.work_limit, 'bytes': self.bounds.byte_limit}

    def _restarted(self, branch_id, frontier, ordinal, unavailable, limits, *, seed_pages=None):
        """A cursor whose frontier changed or that expired: no items, no cursor, no new row; the limits of the kind, counts 0."""
        return self._result(
            status='restart_required', frontier=frontier, states={}, items=([], []), omitted=[], cursor=None,
            bounds={key: _bound(limit, 0, False) for key, limit in limits.items()}, parts=[], members=[], seed_pages=seed_pages,
            extra={'branch_id': branch_id, 'seed_ordinal': ordinal, 'seed_truncation': None, 'repeated_entity_ids': [],
                   'memberships': {}, 'traversal_coverage': None, 'unavailable_ids': unavailable})

    @property
    def support_digest(self):
        return digest([[n, self.ordinals[n]] for n in self._used])

    def _result(self, *, status, frontier, states, items, omitted, cursor, bounds, parts, members, extra, seed_pages=None):
        nodes, relationships = items
        displayed = {s['observation_id'] for item in (*nodes, *relationships)
                     for s in (item['support'] if isinstance(item['support'], list) else [item['support']])}
        expiries = sorted({state['expires_at'] for observation, state in states.items() if observation in displayed
                           and state['can_display'] and state['can_retain'] and state['expires_at'] is not None})
        displays = [p['display'] for p in parts]
        lists, truncation = budgeted(
            {'seed_query_results': [[n, self.ordinals[n]] for n in self._used], 'omitted_oversize': omitted,
             'repeated_entity_ids': extra['repeated_entity_ids'], 'unavailable_entity_ids': extra['unavailable_ids']['entity_ids'],
             'unavailable_relationship_ids': extra['unavailable_ids']['relationship_ids']},
            sum(len(ids) for membership in extra['memberships'].values() for ids in membership.values()))
        extra = {**extra, 'repeated_entity_ids': lists['repeated_entity_ids'],
                 'unavailable_ids': {'entity_ids': lists['unavailable_entity_ids'], 'relationship_ids': lists['unavailable_relationship_ids']},
                 'list_truncation': truncation}
        checked_at = self.now.isoformat()
        cursor_expires_at = (self.now + timedelta(seconds=CURSOR_SECONDS)).isoformat() if cursor else None
        current = {'permitted_members': len(members) if status != 'restart_required' else 0,
                   'unavailable_or_superseded_members': sum(len(d['members']) for d in displays) - sum(len(p['members']) for p in parts),
                   'unavailable_or_review_interpretations': sum(len(d['interpretations']) for d in displays) - sum(len(p['claims']) for p in parts)}
        statement = {
            'decision': 'none_exploration_view',
            'observed_population': {'seed_ordinals': len(self._used), 'pinned_members': sum(len(d['members']) for d in displays),
                                    'permitted_members': current['permitted_members']},
            'market_coverage': 'not_complete_market_coverage',
            'source_coverage': {'scope': self.origin['coverage'].get('scope'), 'scan_bound': self.saved_scan,
                                'publication_frontier': self.origin['coverage'].get('publication_frontier')},
            'time_window': {'captured_from': self.scope.captured_from, 'captured_to': self.scope.captured_to},
            'versions': {'method_version': METHOD_VERSION, 'traversal_method_version': TRAVERSAL_METHOD_VERSION,
                         'selection_method_version': self.search['method_version'], 'query_method_version': self.origin['method_version']},
            'evidence': {'nodes': len(nodes), 'relationships': len(relationships), 'omitted_oversize': len(omitted),
                         'support_digest': self.support_digest},
            'uncertainty': sorted({u for d in displays for u in d['unknowns']}),
            'freshness': {'checked_at': checked_at, 'policy_frontier': frontier, 'cursor_expires_at': cursor_expires_at},
            'limits': list(LIMITATIONS)}
        return {
            'search_id': self.request['search_id'], 'workspace_id': self.graph.workspace_id, 'status': status,
            'root_id': self.request['root_id'], 'method_version': METHOD_VERSION,
            'selection_digest': self.selection_digest, 'support_digest': self.support_digest,
            'seed_pages': seed_pages or len(self.ordinals),
            'seed_query_results': lists['seed_query_results'],
            **extra, 'omitted_oversize': lists['omitted_oversize'], 'nodes': nodes, 'relationships': relationships,
            'traversal': asdict(self.traversal) if self.traversal else None, 'traversal_digest': self.traversal_digest,
            'current_coverage': current, 'result_statement': statement, 'policy_frontier': frontier, 'checked_at': checked_at,
            'expiries': [e.isoformat() for e in expiries] if frontier != NO_DEPENDENCIES else [],
            'cursor': cursor, 'generation': self.request['generation'], 'bounds': bounds, 'limitations': list(LIMITATIONS)}


def _adjacency(edges, traversal):
    """The traversal adjacency of the installed traversal: filtered edges by endpoint, in relationship ID order."""
    adjacency = {}
    for edge in edges:
        if ((traversal.predicates and edge['predicate'] not in traversal.predicates)
                or (traversal.bases and edge['basis'] not in traversal.bases)
                or (traversal.observation_ids and edge['support']['observation_id'] not in traversal.observation_ids)):
            continue
        if traversal.direction in {'both', 'outgoing'}:
            adjacency.setdefault(edge['source'], []).append((edge, edge['target']))
        if traversal.direction in {'both', 'incoming'}:
            adjacency.setdefault(edge['target'], []).append((edge, edge['source']))
    for neighbors in adjacency.values():
        neighbors.sort(key=lambda pair: pair[0]['relationship_id'])
    return adjacency


def _walk(nodes, adjacency, traversal, state, byte_limit):
    """Continue one breadth-first traversal from ``state`` for one page.

    The adjacency order, filters and hop rule are those of the installed traversal. Page limits stop the page
    before the item that does not fit; that item is the first item of the next page. Items are taken in traversal
    order, a new endpoint node before its edge; an oversize item goes to ``omitted`` and the page goes on.
    Returns the page items, coverage, byte count and the next state (``None`` when the traversal ends).
    """
    queue = deque((entity, depth) for entity, depth in state['queue'])
    position, seen, seen_edges = state['position'], set(state['seen']), set(state['seen_edges'])
    page_nodes, page_edges, omitted = [], [], []
    coverage = {'depth_reached': 0, 'inspected_relationships': 0, 'work_limit_reached': False, 'node_limit_reached': False,
                'relationship_limit_reached': False, 'hop_limit_reached': False}
    actual, bytes_reached, new_nodes, consumed_edges, stopped = 0, False, 0, 0, False
    while queue and not stopped:
        current, depth = queue[0]
        neighbors = adjacency.get(current, [])
        while position < len(neighbors):
            edge, neighbor = neighbors[position]
            if edge['relationship_id'] in seen_edges:
                position += 1
                continue
            if coverage['inspected_relationships'] == traversal.work_limit:
                coverage['work_limit_reached'] = stopped = True
                break
            identity = nodes[neighbor]['identity']
            skip = ((traversal.kinds and identity['kind'] not in traversal.kinds)
                    or (traversal.platforms and 'platform' in identity and identity['platform'] not in traversal.platforms)
                    or (traversal.namespaces and identity.get('namespace') not in traversal.namespaces))
            if not skip and depth == traversal.max_hops:
                coverage['hop_limit_reached'] = skip = True
            new = neighbor not in seen
            if not skip and new and traversal.node_limit == 1:
                coverage['node_limit_reached'] = skip = True
            if skip:
                coverage['inspected_relationships'] += 1
                position += 1
                continue
            if new and new_nodes == traversal.node_limit - 1:
                coverage['node_limit_reached'] = stopped = True
                break
            if consumed_edges == traversal.relationship_limit:
                coverage['relationship_limit_reached'] = stopped = True
                break
            if new:
                # A new endpoint precedes its edge, so every returned edge has issued endpoints.
                node, size = nodes[neighbor], item_size(nodes[neighbor])
                if size <= ITEM_CAP and (page_nodes or page_edges) and actual + size > byte_limit:
                    bytes_reached = stopped = True
                    break
                seen.add(neighbor)
                new_nodes += 1
                queue.append((neighbor, depth + 1))
                coverage['depth_reached'] = max(coverage['depth_reached'], depth + 1)
                if size > ITEM_CAP:
                    omitted.append(neighbor)
                else:
                    page_nodes.append(node)
                    actual += size
            size = item_size(edge)
            if size <= ITEM_CAP and (page_nodes or page_edges) and actual + size > byte_limit:
                bytes_reached = stopped = True
                break
            coverage['inspected_relationships'] += 1
            position += 1
            consumed_edges += 1
            seen_edges.add(edge['relationship_id'])
            if size > ITEM_CAP:
                omitted.append(edge['relationship_id'])
            else:
                page_edges.append(edge)
                actual += size
        if stopped:
            break
        queue.popleft()
        position = 0
    coverage['truncated'] = any(v for k, v in coverage.items() if k.endswith('_limit_reached'))
    next_state = ({'kind': 'branch', 'seed_pages': state['seed_pages'], 'queue': [list(entry) for entry in queue], 'position': position,
                   'seen': sorted(seen), 'seen_edges': sorted(seen_edges)} if queue else None)
    return {'nodes': page_nodes, 'edges': page_edges, 'omitted': omitted, 'coverage': coverage, 'bytes': actual,
            'bytes_reached': bytes_reached, 'state': next_state}
