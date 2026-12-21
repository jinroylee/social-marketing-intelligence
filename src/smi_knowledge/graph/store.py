"""Source-free graph search manifests and transient policy-filtered adjacency."""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Any
import uuid

from psycopg.types.json import Jsonb

from smi_ingestion.retrieval.terms import normalize
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext

from ..queries import KnowledgeQueries, QueryScope
from ..store import KnowledgeStore


@dataclass(frozen=True)
class GraphScope:
    """Bounded entity filters over one exact selection of published support."""

    text: str = ''
    platforms: tuple[str, ...] = ()
    namespaces: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()
    captured_from: str | None = None
    captured_to: str | None = None
    member_limit: int = 100
    entity_limit: int = 50
    neighbor_limit: int = 20

    def __post_init__(self):
        QueryScope(text=self.text, platforms=self.platforms, captured_from=self.captured_from,
                   captured_to=self.captured_to, limit=self.member_limit)
        if (any(not isinstance(values, tuple) or len(values) > 10
                or any(not isinstance(v, str) or not v or len(v) > 100 for v in values)
                for values in (self.namespaces, self.kinds))
                or any(kind not in {'account', 'content', 'brand', 'product'} for kind in self.kinds)
                or type(self.entity_limit) is not int or not 1 <= self.entity_limit <= 100
                or type(self.neighbor_limit) is not int or not 1 <= self.neighbor_limit <= 50):
            raise EvidenceError('invalid_graph_scope')


@dataclass(frozen=True)
class GraphTraversal:
    """Transient traversal controls; filters constrain every step after the root.

    Empty filters admit the saved support sample. Entity filters apply to each
    reached neighbor, so a filtered node cannot act as an invisible bridge.
    Source filters narrow all projected labels/facts to exact observation support.
    Work limits count traversal-edge inspections after the finite projection
    and adjacency build; they do not bound all database/projection work.
    """

    max_hops: int = 1
    node_limit: int = 51
    relationship_limit: int = 50
    work_limit: int = 5000
    direction: str = 'both'
    kinds: tuple[str, ...] = ()
    platforms: tuple[str, ...] = ()
    namespaces: tuple[str, ...] = ()
    predicates: tuple[str, ...] = ()
    bases: tuple[str, ...] = ()
    observation_ids: tuple[str, ...] = ()

    def __post_init__(self):
        bounds = ((self.max_hops, 3), (self.node_limit, 100),
                  (self.relationship_limit, 50), (self.work_limit, 5000))
        filters = (self.kinds, self.platforms, self.namespaces, self.predicates, self.bases, self.observation_ids)
        if (any(type(value) is not int or not 1 <= value <= maximum for value, maximum in bounds)
                or not isinstance(self.direction, str) or self.direction not in {'both', 'outgoing', 'incoming'}
                or any(not isinstance(values, tuple) or len(values) > 10
                       or any(not isinstance(v, str) or not v or len(v) > 100 for v in values) for values in filters)
                or any(v not in {'account', 'content', 'brand', 'product'} for v in self.kinds)
                or any(v not in {'author_account', 'brand_mention', 'product_mention', 'catalog_brand'} for v in self.predicates)
                or any(v not in {'observed', 'derived', 'human'} for v in self.bases)):
            raise EvidenceError('invalid_graph_traversal')
        try:
            if any(str(uuid.UUID(v)) != v for v in self.observation_ids):
                raise ValueError
        except ValueError as error:
            raise EvidenceError('invalid_graph_traversal') from error


def _traverse(nodes, edges, entity_id, traversal):
    """Breadth-first traversal with finite inspection/output budgets and cycle safety."""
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
    seen = {entity_id} if entity_id in nodes else set()
    queue = deque([(entity_id, 0)]) if seen else deque()
    visible, seen_edges = [], set()
    coverage = {'depth_reached': 0, 'inspected_relationships': 0, 'work_limit_reached': False,
                'node_limit_reached': False, 'relationship_limit_reached': False, 'hop_limit_reached': False}
    while queue:
        current, depth = queue.popleft()
        for edge, neighbor in adjacency.get(current, []):
            if edge['relationship_id'] in seen_edges:
                continue
            if coverage['inspected_relationships'] == traversal.work_limit:
                coverage['work_limit_reached'] = True
                return visible, seen - {entity_id}, coverage
            coverage['inspected_relationships'] += 1
            identity = nodes[neighbor]['identity']
            if ((traversal.kinds and identity['kind'] not in traversal.kinds)
                    or (traversal.platforms and 'platform' in identity and identity['platform'] not in traversal.platforms)
                    or (traversal.namespaces and identity.get('namespace') not in traversal.namespaces)):
                continue
            if depth == traversal.max_hops:
                coverage['hop_limit_reached'] = True
                continue
            if neighbor not in seen and len(seen) == traversal.node_limit:
                coverage['node_limit_reached'] = True
                continue
            if len(visible) == traversal.relationship_limit:
                coverage['relationship_limit_reached'] = True
                return visible, seen - {entity_id}, coverage
            visible.append(edge)
            seen_edges.add(edge['relationship_id'])
            if neighbor not in seen:
                seen.add(neighbor)
                coverage['depth_reached'] = max(coverage['depth_reached'], depth + 1)
                queue.append((neighbor, depth + 1))
    return visible, seen - {entity_id}, coverage


def saved_scope(document):
    """Rebuild the saved ``GraphScope`` from its stored JSON document (lists become tuples)."""
    return GraphScope(**{**document, **{k: tuple(document[k]) for k in ('platforms', 'namespaces', 'kinds')}})


TRAVERSAL_METHOD_VERSION = 'bounded-breadth-first-v1'
# A saved scope is one object of lists of strings: a stored text deeper than this is damaged and is never decoded.
MAX_STORED_SCOPE_DEPTH = 16
MAX_STORED_TIME_LENGTH = 40
SCOPE_FIELDS = frozenset(GraphScope.__dataclass_fields__)


def _depth(text: str) -> int:
    """The largest bracket depth of a JSON text, counted outside strings, without decoding it."""
    depth = deepest = 0
    in_string = escaped = False
    for character in text:
        if in_string:
            if escaped:
                escaped = False
            elif character == '\\':
                escaped = True
            elif character == '"':
                in_string = False
        elif character == '"':
            in_string = True
        elif character in '[{':
            depth += 1
            deepest = max(deepest, depth)
        elif character in ']}':
            depth -= 1
    return deepest


def _stored_scope(text: Any) -> dict[str, Any] | None:
    """The stored scope document when ``saved_scope`` accepts it exactly, else None (a damaged value).

    The checks run in this order: the depth scan before decoding (so Python versions agree), the decode, the exact 9 keys,
    the list types, the 40-character time rule, then ``GraphScope`` construction.
    """
    if not isinstance(text, str) or _depth(text) > MAX_STORED_SCOPE_DEPTH:
        return None
    try:
        document = json.loads(text)
    except (ValueError, RecursionError):
        return None
    if (not isinstance(document, dict) or set(document) != SCOPE_FIELDS
            or any(not isinstance(document[key], list) for key in ('platforms', 'namespaces', 'kinds'))
            or any(value is not None and (not isinstance(value, str) or len(value) > MAX_STORED_TIME_LENGTH)
                   for value in (document['captured_from'], document['captured_to']))):
        return None
    try:
        saved_scope(document)
    except (EvidenceError, TypeError, ValueError):
        return None
    return document


def _unreadable_header(search_id: str, workspace_id: str, checked_at) -> dict[str, Any]:
    return {'search_id': search_id, 'workspace_id': workspace_id, 'status': 'stored_state_unreadable', 'checked_at': checked_at.isoformat()}


def _identity(key):
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()


def _contains(value, text):
    if isinstance(value, dict):
        return any(_contains(item, text) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(_contains(item, text) for item in value)
    return value is not None and normalize(text) in normalize(str(value))


def _support(member, subject_id=None):
    dates = [a['value'] for a in member['assertions'] if a['subject_id'] == subject_id
             and a['field'] == 'published_at' and a['state'] == 'observed']
    return {**{key: member[key] for key in ('publication_id', 'observation_id', 'derivation_id',
            'source_reference', 'captured_at', 'source_as_of', 'ingested_at', 'method', 'synthetic', 'coverage', 'publication_context')},
            'source_subject_id': subject_id, 'source_published_at': dates[0] if dates and all(d == dates[0] for d in dates) else None}


def _projection(result, catalogs):
    nodes, edges, subjects = {}, [], {}

    def source_node(key, member, subject_id=None):
        identity = _identity(key)
        node = nodes.setdefault(identity, {'entity_id': identity, 'identity': key, 'label': key['native_id'],
            'basis': 'observed', 'attributes': [], 'metrics': [], 'unknowns': [], 'support': []})
        support = _support(member, subject_id)
        if support not in node['support']:
            node['support'].append(support)
        for unknown in member['unknowns']:
            if unknown not in node['unknowns']:
                node['unknowns'].append(unknown)
        return node

    for member in result['members']:
        for item in member['assertions'] + member['metrics']:
            key = {field: item[field] for field in ('platform', 'namespace', 'kind', 'native_id')}
            node = source_node(key, member, item['subject_id'])
            subjects[(member['publication_id'], member['observation_id'], item['subject_id'])] = node['entity_id']
            if 'field' in item:
                if not any(a['assertion_id'] == item['assertion_id'] for a in node['attributes']):
                    node['attributes'].append(item)
                if item['field'] in {'handle', 'display_name'} and item['state'] == 'observed' and isinstance(item['value'], str) and 'label_assertion_id' not in node:
                    node['label'] = item['value']
                    node['label_assertion_id'] = item['assertion_id']
                if item['state'] != 'observed':
                    node['unknowns'].append(f"{item['field']}:{item['state']}")
                if item['field'] == 'author_account' and item['state'] == 'observed':
                    author = item['value']
                    if (isinstance(author, dict) and set(author) == {'platform', 'namespace', 'kind', 'native_id'}
                            and author['kind'] == 'account' and all(isinstance(v, str) and v for v in author.values())):
                        target = source_node(author, member)
                        edges.append({'relationship_id': item['assertion_id'], 'source': node['entity_id'],
                            'target': target['entity_id'], 'predicate': 'author_account', 'basis': 'observed',
                            'assertion_id': item['assertion_id'], 'support': _support(member, item['subject_id'])})
            else:
                if not any(m['metric_id'] == item['metric_id'] for m in node['metrics']):
                    node['metrics'].append(item)

    def reference_node(kind, entry, member, catalog, subject_id):
        key = {'kind': kind, 'reference_id': entry['id']}
        identity = _identity(key)
        node = nodes.setdefault(identity, {'entity_id': identity, 'identity': key, 'label': entry['name'],
            'basis': 'human', 'attributes': [], 'metrics': [], 'unknowns': [], 'support': [], 'aliases': entry['aliases'], 'catalogs': []})
        support = _support(member, subject_id)
        if support not in node['support']:
            node['support'].append(support)
        attribution = {**{k: catalog[k] for k in ('catalog_id', 'digest', 'recorded_by', 'recorded_at')}, 'reference': entry}
        if attribution not in node['catalogs']:
            node['catalogs'].append(attribution)
        node['aliases'] = sorted(set(node['aliases']) | set(entry['aliases']))
        return node

    claims = {c['id']: c for c in result['interpretations']}
    manifest = {(m['publication_id'], m['observation_id']): m for m in result['manifest']}
    # One observation can have several published bundles. Bind each claim to
    # a bundle that actually selected it, preserving the query's newest-first
    # order rather than borrowing an older source-only publication's context.
    for member in result['members']:
        selected = manifest[(member['publication_id'], member['observation_id'])]
        for claim_id in selected['interpretation_ids']:
            claim = claims.get(claim_id)
            if not claim or claim['predicate'] not in {'brand_mention', 'product_mention'}:
                continue
            subject = (member['publication_id'], member['observation_id'], claim['subject_id'])
            if subject not in subjects or claim['source_assertion_id'] not in member['assertion_ids']:
                continue
            catalog = catalogs[claim['catalog_id']]
            kind = 'product' if claim['predicate'] == 'product_mention' else 'brand'
            entry = next(e for e in catalog['document'][kind + 's'] if e['id'] == claim['value'][kind + '_id'])
            target = reference_node(kind, entry, member, catalog, claim['subject_id'])
            edges.append({'relationship_id': claim['id'], 'source': subjects[subject],
                'target': target['entity_id'], 'predicate': claim['predicate'], 'basis': 'derived',
                'interpretation': claim, 'support': _support(member, claim['subject_id'])})
            if kind == 'product':
                brand = next(e for e in catalog['document']['brands'] if e['id'] == entry['brand_id'])
                brand_node = reference_node('brand', brand, member, catalog, claim['subject_id'])
                edges.append({'relationship_id': _identity([claim['id'], 'catalog_brand']), 'source': target['entity_id'],
                    'target': brand_node['entity_id'], 'predicate': 'catalog_brand', 'basis': 'human',
                    'catalog': {k: catalog[k] for k in ('catalog_id', 'digest', 'recorded_by', 'recorded_at')},
                    'support': _support(member, claim['subject_id'])})
    unique_edges = {}
    for edge in edges:
        unique_edges.setdefault(edge['relationship_id'], edge)
    return nodes, list(unique_edges.values())


def _matches(nodes, scope):
    """Return the projected entities that the saved entity filters select, sorted by entity ID."""
    found = [node for node in nodes.values() if
        (not scope.kinds or node['identity']['kind'] in scope.kinds)
        and (not scope.namespaces or node['identity'].get('namespace') in scope.namespaces)
        and (not scope.platforms or 'platform' not in node['identity'] or node['identity']['platform'] in scope.platforms)
        and (not scope.text or _contains([node['identity'], node['label'], node['attributes'], node.get('aliases', [])], scope.text.casefold()))]
    found.sort(key=lambda n: n['entity_id'])
    return found


class KnowledgeGraph:
    """Pin bounded support once; recompute currently permitted graph navigation on read."""

    method_version = 'published-one-hop-graph-v1'

    def __init__(self, db: Database, workspace_id: str = 'local'):
        self.db, self.workspace_id = db, workspace_id
        self.queries = KnowledgeQueries(db, workspace_id)

    def migrate(self) -> None:
        """Install source-free graph manifests after the existing knowledge tables."""
        self.queries.migrate()
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def search(self, scope: GraphScope, actor: ActorContext, *, request_id: str,
               include_synthetic: bool = False) -> dict[str, Any]:
        """Save exact support and entity filters, then reopen them: ``save`` followed by ``read``."""
        saved = self.save(scope, actor, request_id=request_id, include_synthetic=include_synthetic)
        return self.read(saved['search_id'], actor, include_synthetic=include_synthetic)

    def save(self, scope: GraphScope, actor: ActorContext, *, request_id: str,
             include_synthetic: bool = False) -> dict[str, Any]:
        """Save exact support and entity filters once for each request ID; return ``{search_id, replayed}``.

        The advisory lock ``knowledge-graph:{workspace}:{request_id}`` holds the lookup, the digest check and the
        insert. A saved request ID with the same digest gives ``replayed`` true and reads only ``id`` and
        ``request_digest`` of its row, so a damaged stored scope cannot break an exact retry. A changed scope,
        producer or synthetic choice raises ``graph_request_conflict``.
        """
        actor.require_workspace(self.workspace_id)
        if not isinstance(scope, GraphScope) or not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200 or type(include_synthetic) is not bool:
            raise EvidenceError('invalid_graph_request')
        digest = _identity({'scope': asdict(scope), 'producer': asdict(actor), 'synthetic': include_synthetic, 'method_version': self.method_version})
        with self.db.connect() as connection:
            connection.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (f'knowledge-graph:{self.workspace_id}:{request_id}',))
            row = connection.execute('SELECT id,request_digest FROM knowledge_graph_searches WHERE workspace_id=%s AND request_id=%s',
                                     (self.workspace_id, request_id)).fetchone()
            if row:
                if row['request_digest'] != digest:
                    raise EvidenceError('graph_request_conflict')
                return {'search_id': str(row['id']), 'replayed': True}
            search_id = str(uuid.uuid4())
            from smi_knowledge.queries import derive_scope

            knowledge = KnowledgeStore(self.db, self.workspace_id)
            contexts = tuple(knowledge.catalog_context(c['catalog_id'], actor, connection=connection)
                             for c in knowledge.list_catalogs(actor, connection=connection)) if scope.text else ()
            compiled = derive_scope(question=scope.text, catalog_contexts=contexts,
                controls=QueryScope(platforms=scope.platforms, captured_from=scope.captured_from,
                                    captured_to=scope.captured_to, limit=scope.member_limit)) if scope.text else QueryScope(
                platforms=scope.platforms, captured_from=scope.captured_from, captured_to=scope.captured_to, limit=scope.member_limit)
            result = self.queries.search(compiled, actor, request_id=f'graph:{search_id}',
                include_synthetic=include_synthetic, connection=connection)
            connection.execute('INSERT INTO knowledge_graph_searches(id,workspace_id,request_id,request_digest,query_result_id,scope,producer_id,producer_kind,method_version) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                (search_id, self.workspace_id, request_id, digest, result['result_id'], Jsonb(asdict(scope)), actor.actor_id, actor.kind, self.method_version))
        return {'search_id': search_id, 'replayed': False}

    def header(self, search_id: str, actor: ActorContext) -> dict[str, Any]:
        """Return the source-free header of one saved search; write no row and evaluate no source policy.

        The result is ``{search_id, workspace_id, status: "ok", created_at, producer {actor_id, kind}, method_version,
        traversal_method_version, selection_method_version, query_result_id, include_synthetic, scope}``. ``scope`` is the
        stored document. ``include_synthetic`` is true when the pinned query result holds synthetic members: the public
        ``KnowledgeQueries.support_references`` probe with no observation refuses such a result. A stored value that fails
        the checks of ``_stored_header``, or a ``created_at`` that the driver cannot decode, gives only ``{search_id, workspace_id,
        status: "stored_state_unreadable", checked_at}``. A malformed ID raises ``invalid_graph_selection``; an unknown or foreign ID ``graph_search_not_found``.
        """
        actor.require_workspace(self.workspace_id)
        try:
            if str(uuid.UUID(search_id)) != search_id:
                raise ValueError
        except (ValueError, TypeError, AttributeError) as error:
            raise EvidenceError('invalid_graph_selection') from error
        with self.db.connect() as connection:
            now = connection.execute('SELECT now() AS now').fetchone()['now']
            # created_at is NULL when the driver cannot decode it (S18-R1-C5): the text loader of psycopg decodes a finite
            # timestamptz whose year in the session time zone is 1 to 9999; any other value would raise and give a 503.
            row = connection.execute('SELECT id,query_result_id,scope::text AS scope,producer_id,producer_kind,method_version,'
                                     "CASE WHEN isfinite(created_at) AND created_at AT TIME ZONE current_setting('TimeZone') >= '0001-01-01' "
                                     "AND created_at AT TIME ZONE current_setting('TimeZone') < '10000-01-01' THEN created_at END AS created_at "
                                     'FROM knowledge_graph_searches WHERE id=%s AND workspace_id=%s',
                                     (search_id, self.workspace_id)).fetchone()
            if row is None:
                raise EvidenceError('graph_search_not_found')
            scope = _stored_scope(row['scope'])
            if (scope is None or row['created_at'] is None or not isinstance(row['producer_id'], str) or not row['producer_id']
                    or row['producer_kind'] not in {'human', 'automation'} or not isinstance(row['method_version'], str) or not row['method_version']):
                return _unreadable_header(search_id, self.workspace_id, now)
            try:
                self.queries.support_references(str(row['query_result_id']), (), actor, include_synthetic=False, connection=connection)
                synthetic = False
            except EvidenceError as error:
                if error.code == 'knowledge_query_result_not_found':
                    return _unreadable_header(search_id, self.workspace_id, now)
                if error.code != 'synthetic_evidence_excluded':
                    raise
                synthetic = True
        return {'search_id': search_id, 'workspace_id': self.workspace_id, 'status': 'ok', 'created_at': row['created_at'].isoformat(),
                'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'method_version': self.method_version,
                'traversal_method_version': TRAVERSAL_METHOD_VERSION, 'selection_method_version': row['method_version'],
                'query_result_id': str(row['query_result_id']), 'include_synthetic': synthetic, 'scope': scope}

    def _usable_support(self, result_id, actor, *, include_synthetic, connection, display=None):
        """Reopen one pinned query result under current process AND display rights.

        Returns ``(display, members, claims)``: the display read (``display`` when the caller already has it),
        the usable members (available for both purposes, current derivation, retention permitted) with their
        publication context, and the supported claims of those members that both purposes return.
        """
        process = self.queries.read(result_id, actor, purpose='process', include_synthetic=include_synthetic, connection=connection)
        if display is None:
            display = self.queries.read(result_id, actor, include_synthetic=include_synthetic, connection=connection)
        usable = {m['observation_id'] for m in process['members'] if m['availability'] == 'available' and m['support_status'] == 'current' and m['policy']['can_retain']}
        versions = {(m['publication_id'], m['observation_id']): m for m in display['manifest']}
        members = [m for m in display['members'] if m['observation_id'] in usable and m['availability'] == 'available' and m['support_status'] == 'current']
        members = [{**m, 'publication_context': {k: versions[(m['publication_id'], m['observation_id'])][k] for k in ('publication_method', 'publication_time', 'publication_producer')}} for m in members]
        process_claims = {c['id'] for c in process['interpretations'] if c['state'] == 'supported'}
        claims = [c for c in display['interpretations'] if c['state'] == 'supported'
                  and c['id'] in process_claims and any(m['observation_id'] == c['observation_id'] for m in members)]
        return display, members, claims

    def _catalogs(self, claims, actor, *, connection):
        """Read the catalog context of each Brand/Product claim's catalog on the caller transaction."""
        return {catalog_id: KnowledgeStore(self.db, self.workspace_id).catalog_context(catalog_id, actor, connection=connection)
                for catalog_id in {c['catalog_id'] for c in claims if c['predicate'] in {'brand_mention', 'product_mention'}}}

    def page(self, search_id: str, actor: ActorContext, *, root_id: str | None = None, traversal: GraphTraversal | None = None,
             cursor: str | None = None, generation: int = 0, branch_id: str | None = None, bounds=None,
             include_synthetic: bool = False) -> dict[str, Any]:
        """Return one governed seed page (``root_id=None``) or branch page of a saved search.

        See ``pages.py`` and the "Branch and seed pages" section of ``docs/knowledge.md`` for the
        validation order, statuses, bounds, cursor binding and policy frontier. Refusals raise
        ``EvidenceError`` and write no row; ``restart_required``, ``empty``, ``root_unavailable`` and
        ``stored_state_unreadable`` are normal result values.
        """
        from .pages import run_page

        return run_page(self, search_id, actor, root_id=root_id, traversal=traversal, cursor=cursor, generation=generation,
                        branch_id=branch_id, bounds=bounds, include_synthetic=include_synthetic)

    def read(self, search_id: str, actor: ActorContext, *, entity_id: str | None = None,
             include_synthetic: bool = False, traversal: GraphTraversal | None = None) -> dict[str, Any]:
        """Reopen exact bounded support with current process AND display rights.

        Entity filters select search matches. A selected entity's neighbors may
        have other kinds/namespaces; they retain their exact identities. Unknown
        or no-longer-permitted selection IDs return a content-free unavailable
        state. Explicit traversal filters/bounds apply to every step; later
        publications never substitute for the original support sample.
        """
        actor.require_workspace(self.workspace_id)
        try:
            if str(uuid.UUID(search_id)) != search_id or type(include_synthetic) is not bool:
                raise ValueError
        except (ValueError, TypeError, AttributeError) as error:
            raise EvidenceError('invalid_graph_selection') from error
        if entity_id is not None and (not isinstance(entity_id, str) or not re.fullmatch('[a-f0-9]{64}', entity_id)):
            raise EvidenceError('invalid_graph_entity')
        if traversal is not None and not isinstance(traversal, GraphTraversal):
            raise EvidenceError('invalid_graph_traversal')
        with self.db.connect() as connection:
            row = connection.execute('SELECT * FROM knowledge_graph_searches WHERE id=%s AND workspace_id=%s',
                                     (search_id, self.workspace_id)).fetchone()
            if row is None:
                raise EvidenceError('graph_search_not_found')
            scope = saved_scope(row['scope'])
            display, members, claims = self._usable_support(str(row['query_result_id']), actor, include_synthetic=include_synthetic,
                                                            connection=connection)
            catalogs = self._catalogs(claims, actor, connection=connection)
            projection_members = [m for m in members if not traversal or not traversal.observation_ids
                                  or m['observation_id'] in traversal.observation_ids]
            nodes, edges = _projection({**display, 'members': projection_members, 'interpretations': claims}, catalogs)
            matches = _matches(nodes, scope)
            selected = nodes.get(entity_id) if entity_id else None
            incident = [edge for edge in edges if entity_id in (edge['source'], edge['target'])] if selected else []
            incident.sort(key=lambda edge: edge['relationship_id'])
            controls = traversal or GraphTraversal(relationship_limit=scope.neighbor_limit, node_limit=scope.neighbor_limit + 1)
            visible, neighbors, traversal_coverage = _traverse(nodes, edges, entity_id, controls)
            traversal_coverage['truncated'] = any(v for k, v in traversal_coverage.items() if k.endswith('_limit_reached'))
            return {'search_id': search_id, 'workspace_id': self.workspace_id, 'query_result_id': display['result_id'],
                'method_version': self.method_version, 'selection_method_version': row['method_version'], 'created_at': row['created_at'].isoformat(),
                'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'scope': row['scope'],
                'entities': matches[:scope.entity_limit], 'selected': selected, 'requested_entity_id': entity_id,
                'selection_status': 'available' if selected else 'unavailable' if entity_id else 'not_selected',
                'neighbors': [nodes[key] for key in sorted(neighbors)], 'relationships': visible,
                'traversal': asdict(controls), 'traversal_method_version': 'bounded-breadth-first-v1',
                'traversal_coverage': traversal_coverage,
                'manifest': display['manifest'], 'coverage': display['coverage'],
                'current_coverage': {'permitted_members': len(members), 'source_filtered_members': len(projection_members), 'unavailable_or_superseded_members': len(display['members']) - len(members),
                    'unavailable_or_review_interpretations': len(display['interpretations']) - len(claims),
                    'matching_entities': len(matches), 'entity_limit_reached': len(matches) > scope.entity_limit,
                    'immediate_relationships': len(incident), 'neighbor_limit_reached': traversal_coverage['relationship_limit_reached'] or traversal_coverage['node_limit_reached']},
                'limitations': ['bounded_published_support', 'not_complete_market_coverage',
                    'adjacency_does_not_establish_identity_equivalence', 'mentions_do_not_establish_use_or_endorsement']}
