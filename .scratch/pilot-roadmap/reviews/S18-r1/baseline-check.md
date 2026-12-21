# Baseline checks

Baseline: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`.

Explicit `git show` checks for every current candidate class; missing new modules return exit 128 as expected (not a failed review action).

## Check 1

```text
fatal: path 'src/smi_review/static/client/graph-state.mjs' exists on disk, but not in '6ae04fc7d86b72dc17950848e80fb9cbfa996219'
```

## Check 2

```text
fatal: path 'src/smi_review/static/client/graph.mjs' exists on disk, but not in '6ae04fc7d86b72dc17950848e80fb9cbfa996219'
```

## Check 3

```text
import {startShell} from './shell.mjs';
import {createI18n} from './i18n.mjs';
import {mountWorkspace} from './workspace.mjs';
import {mountDecisions} from './decisions.mjs';
import {mountTasks} from './tasks.mjs';
import {mountResearch} from './research.mjs';
import {mountConversations} from './conversations.mjs';
import {mountDiscovery} from './discovery.mjs';

const initialLocale = new URL(globalThis.location.href).searchParams.get('locale');
startShell(document, {initialLocale}).then(shell => {
  if (!shell.available) return;
  // The workspace is the default screen; the decisions region shows the screen of the `view` key.
  // A page with the `[data-tasks]` mount (`/tasks`, `/tasks/{task_id}`) shows the task screen T1 and
  // the shared inspector instead of the decisions region. A page with the `[data-research]` mount (the four scope review
  // addresses of S14) shows the scope review screen and the shared inspector instead. A page with the `[data-conversations]`
  // mount (`/knowledge/questions`, `/knowledge/conversations/{id}`, `/knowledge/answers/{id}`, S15) shows the conversation screen.
  // Its `close()` sends the leave-save of a changed composer text first, so it runs before the shell closes freshness.
  // A page with the `[data-discovery]` mount (`/schedules`, S16) shows the discovery operations screen D1.
  // The screens read one URL, so a selection that one of them pushes routes the others too.
  const screens = [];
  const shared = {
    get state() { return globalThis.history.state; },
    pushState(...values) { globalThis.history.pushState(...values); for (const screen of screens) screen.route?.(); },
    replaceState(...values) { globalThis.history.replaceState(...values); },
  };
  const options = {document, api: shell.api, translator: shell.locale, freshness: shell.freshness, history: shared};
  const mountScreen = document.querySelector('[data-tasks]') ? mountTasks
    : document.querySelector('[data-research]') ? mountResearch
      : document.querySelector('[data-conversations]') ? mountConversations
        : document.querySelector('[data-discovery]') ? mountDiscovery : mountDecisions;
  screens.push(mountWorkspace(options), mountScreen(options));
  globalThis.addEventListener('pagehide', event => {
    if (event.persisted) shell.freshness?.suspend();
    else { for (const screen of screens) screen.close(); shell.close?.(); }
  });
}).catch(() => {
  const status = document.querySelector('[data-client-status]');
  if (status) status.textContent = createI18n(undefined, initialLocale === 'ko' ? 'ko' : 'en').t('error.unavailable');
});
```

## Check 4

```text
      for (const key of Object.keys(FINDING.fields)) if (finding && typeof finding === 'object' && Object.hasOwn(finding, key)) entry.append(line(FINDING, finding, key));
      findings.append(entry);
    }
    if (data.findings_truncated === true) {
      const count = researchDisplayAt(KIND, data, ['finding_count']);
      findings.append(inspector.text('p', tr => tr.t('research.evidence.findingsTruncated', {shown: Array.isArray(data.findings) ? data.findings.length : 0,
        count: count.text(tr)}), {'data-findings-truncated': ''}));
    }
    inspector.add(findings);
  }

  /** Render the CR3 sources of a conversation turn (S15 AC12): the turn, its exact context and its answer. Governed values (the
   * findings) exist only here, inside the freshness `show` callback; a withhold clears them through `withhold`. */
  function renderTurn(data) {
    inspector.clear();
    state('available');
    inspector.add(...renderSources(inspector, data));
  }

  function openInspector(next, lineageSynthetic) {
    const prefix = {task_lineage: 'task-lineage:', scope_review: 'scope-review:', conversation_turn: 'conversation-turn:', candidate: 'candidate:'};
    const key = next === null || next === 'invalid' ? next : `${prefix[next.kind]}${next.id}`;
    const changedSynthetic = lineageSynthetic !== synthetic;
    synthetic = lineageSynthetic;
    if (key === inspected) {
      // The same task with another `synthetic` value reads TR4 again; the old values clear first.
      if (changedSynthetic && view && key?.startsWith('task-lineage:')) { view.invalidate(); view.refresh('navigation'); }
      return;
    }
    inspected = key;
    if (placeholder) { if (key === null) placeholder.removeAttribute('hidden'); else placeholder.setAttribute('hidden', ''); }
    if (key === null || key === 'invalid') {
      view?.close();
      view = null;
      inspector.clear();
      inspector.mount?.removeAttribute('data-view-state');
      inspector.mount?.removeAttribute('data-inspector-kind');
      if (key === 'invalid') inspector.add(inspector.text('p', LABEL.evidenceNotFound, {'data-state-text': 'not-found'}));
      return;
    }
    inspector.mount?.setAttribute('data-inspector-kind', next.kind);
    if (view) { view.setKey(key); return; }
    view = freshness.open({key, withhold,
      // The key of the response decides the renderer; freshness drops a response of an earlier key.
      show: data => {
        const current = view?.state.key ?? key;
        if (current.startsWith('task-lineage:')) renderLineage(data);
        else if (current.startsWith('scope-review:')) renderScopeReview(data);
        else if (current.startsWith('conversation-turn:')) renderTurn(data);
        else render(data);
      },
      read: ({key: current, signal}) => current.startsWith('task-lineage:')
        ? api.read(`/tasks/${current.slice('task-lineage:'.length)}/lineage?synthetic=${synthetic}`, {signal})
        : current.startsWith('scope-review:') ? api.read(`/proposals/${current.slice('scope-review:'.length)}/evidence`, {signal})
          : current.startsWith('conversation-turn:') ? api.read(`/conversation-turns/${current.slice('conversation-turn:'.length)}`, {signal})
          : api.read(`/evidence/candidates/${current.slice('candidate:'.length)}`, {signal})});
    view.refresh('explicit');
  }

  function route() {
    if (closed) return;
    const next = readSelection(location.search);
    const lineage = readLineage(location.search), scope = readScope(location.search), turn = readTurn(location.search);
    if (index.mount && next.campaign !== selection.campaign) loadDetail(next.campaign);
    // A lineage selection takes the inspector, then a scope review selection, then a conversation turn; without any of them,
    // the candidate selection keeps it.
    const target = lineage.task !== null ? (lineage.task === 'invalid' ? 'invalid' : {kind: 'task_lineage', id: lineage.task})
      : scope !== null ? (scope === 'invalid' ? 'invalid' : {kind: 'scope_review', id: scope})
        : turn !== null ? (turn === 'invalid' ? 'invalid' : {kind: 'conversation_turn', id: turn})
        : next.candidate === null || next.candidate === 'invalid' ? next.candidate : {kind: 'candidate', id: next.candidate};
    openInspector(target, lineage.synthetic);
    selection = next;
  }
  const popstate = () => route();
  events?.addEventListener('popstate', popstate);
  if (index.mount) loadIndex();
  route();
  return Object.freeze({
    route,
    get view() { return view; },
    close() { closed = true; unsubscribe(); events?.removeEventListener('popstate', popstate); view?.close(); view = null; },
  });
}
diff --git a/src/smi_knowledge/graph/store.py b/src/smi_knowledge/graph/store.py
index afc1ccf8..249db6bb 100644
--- a/src/smi_knowledge/graph/store.py
+++ b/src/smi_knowledge/graph/store.py
@@ -146,6 +146,63 @@ def saved_scope(document):
     return GraphScope(**{**document, **{k: tuple(document[k]) for k in ('platforms', 'namespaces', 'kinds')}})
 
 
+TRAVERSAL_METHOD_VERSION = 'bounded-breadth-first-v1'
+# A saved scope is one object of lists of strings: a stored text deeper than this is damaged and is never decoded.
+MAX_STORED_SCOPE_DEPTH = 16
+MAX_STORED_TIME_LENGTH = 40
+SCOPE_FIELDS = frozenset(GraphScope.__dataclass_fields__)
+
+
+def _depth(text: str) -> int:
+    """The largest bracket depth of a JSON text, counted outside strings, without decoding it."""
+    depth = deepest = 0
+    in_string = escaped = False
+    for character in text:
+        if in_string:
+            if escaped:
+                escaped = False
+            elif character == '\\':
+                escaped = True
+            elif character == '"':
+                in_string = False
+        elif character == '"':
+            in_string = True
+        elif character in '[{':
+            depth += 1
+            deepest = max(deepest, depth)
+        elif character in ']}':
+            depth -= 1
+    return deepest
+
+
+def _stored_scope(text: Any) -> dict[str, Any] | None:
+    """The stored scope document when ``saved_scope`` accepts it exactly, else None (a damaged value).
+
+    The checks run in this order: the depth scan before decoding (so Python versions agree), the decode, the exact 9 keys,
+    the list types, the 40-character time rule, then ``GraphScope`` construction.
+    """
+    if not isinstance(text, str) or _depth(text) > MAX_STORED_SCOPE_DEPTH:
+        return None
+    try:
+        document = json.loads(text)
+    except (ValueError, RecursionError):
+        return None
+    if (not isinstance(document, dict) or set(document) != SCOPE_FIELDS
+            or any(not isinstance(document[key], list) for key in ('platforms', 'namespaces', 'kinds'))
+            or any(value is not None and (not isinstance(value, str) or len(value) > MAX_STORED_TIME_LENGTH)
+                   for value in (document['captured_from'], document['captured_to']))):
+        return None
+    try:
+        saved_scope(document)
+    except (EvidenceError, TypeError, ValueError):
+        return None
+    return document
+
+
+def _unreadable_header(search_id: str, workspace_id: str, checked_at) -> dict[str, Any]:
+    return {'search_id': search_id, 'workspace_id': workspace_id, 'status': 'stored_state_unreadable', 'checked_at': checked_at.isoformat()}
+
+
 def _identity(key):
     return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()
 
@@ -282,7 +339,19 @@ class KnowledgeGraph:
 
     def search(self, scope: GraphScope, actor: ActorContext, *, request_id: str,
                include_synthetic: bool = False) -> dict[str, Any]:
-        """Save exact support and entity filters; changed producer/request payloads conflict."""
+        """Save exact support and entity filters, then reopen them: ``save`` followed by ``read``."""
+        saved = self.save(scope, actor, request_id=request_id, include_synthetic=include_synthetic)
+        return self.read(saved['search_id'], actor, include_synthetic=include_synthetic)
+
+    def save(self, scope: GraphScope, actor: ActorContext, *, request_id: str,
+             include_synthetic: bool = False) -> dict[str, Any]:
+        """Save exact support and entity filters once for each request ID; return ``{search_id, replayed}``.
+
+        The advisory lock ``knowledge-graph:{workspace}:{request_id}`` holds the lookup, the digest check and the
+        insert. A saved request ID with the same digest gives ``replayed`` true and reads only ``id`` and
+        ``request_digest`` of its row, so a damaged stored scope cannot break an exact retry. A changed scope,
+        producer or synthetic choice raises ``graph_request_conflict``.
+        """
         actor.require_workspace(self.workspace_id)
         if not isinstance(scope, GraphScope) or not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 200 or type(include_synthetic) is not bool:
             raise EvidenceError('invalid_graph_request')
@@ -294,23 +363,63 @@ class KnowledgeGraph:
             if row:
                 if row['request_digest'] != digest:
                     raise EvidenceError('graph_request_conflict')
-                search_id = str(row['id'])
-            else:
-                search_id = str(uuid.uuid4())
-                from smi_knowledge.queries import derive_scope
-
-                knowledge = KnowledgeStore(self.db, self.workspace_id)
-                contexts = tuple(knowledge.catalog_context(c['catalog_id'], actor, connection=connection)
-                                 for c in knowledge.list_catalogs(actor, connection=connection)) if scope.text else ()
-                compiled = derive_scope(question=scope.text, catalog_contexts=contexts,
-                    controls=QueryScope(platforms=scope.platforms, captured_from=scope.captured_from,
-                                        captured_to=scope.captured_to, limit=scope.member_limit)) if scope.text else QueryScope(
-                    platforms=scope.platforms, captured_from=scope.captured_from, captured_to=scope.captured_to, limit=scope.member_limit)
-                result = self.queries.search(compiled, actor, request_id=f'graph:{search_id}',
-                    include_synthetic=include_synthetic, connection=connection)
-                connection.execute('INSERT INTO knowledge_graph_searches(id,workspace_id,request_id,request_digest,query_result_id,scope,producer_id,producer_kind,method_version) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
-                    (search_id, self.workspace_id, request_id, digest, result['result_id'], Jsonb(asdict(scope)), actor.actor_id, actor.kind, self.method_version))
-        return self.read(search_id, actor, include_synthetic=include_synthetic)
+                return {'search_id': str(row['id']), 'replayed': True}
+            search_id = str(uuid.uuid4())
+            from smi_knowledge.queries import derive_scope
+
+            knowledge = KnowledgeStore(self.db, self.workspace_id)
+            contexts = tuple(knowledge.catalog_context(c['catalog_id'], actor, connection=connection)
+                             for c in knowledge.list_catalogs(actor, connection=connection)) if scope.text else ()
+            compiled = derive_scope(question=scope.text, catalog_contexts=contexts,
+                controls=QueryScope(platforms=scope.platforms, captured_from=scope.captured_from,
+                                    captured_to=scope.captured_to, limit=scope.member_limit)) if scope.text else QueryScope(
+                platforms=scope.platforms, captured_from=scope.captured_from, captured_to=scope.captured_to, limit=scope.member_limit)
+            result = self.queries.search(compiled, actor, request_id=f'graph:{search_id}',
+                include_synthetic=include_synthetic, connection=connection)
+            connection.execute('INSERT INTO knowledge_graph_searches(id,workspace_id,request_id,request_digest,query_result_id,scope,producer_id,producer_kind,method_version) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
+                (search_id, self.workspace_id, request_id, digest, result['result_id'], Jsonb(asdict(scope)), actor.actor_id, actor.kind, self.method_version))
+        return {'search_id': search_id, 'replayed': False}
+
+    def header(self, search_id: str, actor: ActorContext) -> dict[str, Any]:
+        """Return the source-free header of one saved search; write no row and evaluate no source policy.
+
+        The result is ``{search_id, workspace_id, status: "ok", created_at, producer {actor_id, kind}, method_version,
+        traversal_method_version, selection_method_version, query_result_id, include_synthetic, scope}``. ``scope`` is the
+        stored document. ``include_synthetic`` is true when the pinned query result holds synthetic members: the public
+        ``KnowledgeQueries.support_references`` probe with no observation refuses such a result. A stored value that fails
+        the checks of ``_stored_header`` gives only ``{search_id, workspace_id, status: "stored_state_unreadable",
+        checked_at}``. A malformed ID raises ``invalid_graph_selection``; an unknown or foreign ID ``graph_search_not_found``.
+        """
+        actor.require_workspace(self.workspace_id)
+        try:
+            if str(uuid.UUID(search_id)) != search_id:
+                raise ValueError
+        except (ValueError, TypeError, AttributeError) as error:
+            raise EvidenceError('invalid_graph_selection') from error
+        with self.db.connect() as connection:
+            now = connection.execute('SELECT now() AS now').fetchone()['now']
+            row = connection.execute('SELECT id,query_result_id,scope::text AS scope,producer_id,producer_kind,method_version,created_at '
+                                     'FROM knowledge_graph_searches WHERE id=%s AND workspace_id=%s',
+                                     (search_id, self.workspace_id)).fetchone()
+            if row is None:
+                raise EvidenceError('graph_search_not_found')
+            scope = _stored_scope(row['scope'])
+            if (scope is None or not isinstance(row['producer_id'], str) or not row['producer_id']
+                    or row['producer_kind'] not in {'human', 'automation'} or not isinstance(row['method_version'], str) or not row['method_version']):
+                return _unreadable_header(search_id, self.workspace_id, now)
+            try:
+                self.queries.support_references(str(row['query_result_id']), (), actor, include_synthetic=False, connection=connection)
+                synthetic = False
+            except EvidenceError as error:
+                if error.code == 'knowledge_query_result_not_found':
+                    return _unreadable_header(search_id, self.workspace_id, now)
+                if error.code != 'synthetic_evidence_excluded':
+                    raise
+                synthetic = True
+        return {'search_id': search_id, 'workspace_id': self.workspace_id, 'status': 'ok', 'created_at': row['created_at'].isoformat(),
+                'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'method_version': self.method_version,
+                'traversal_method_version': TRAVERSAL_METHOD_VERSION, 'selection_method_version': row['method_version'],
+                'query_result_id': str(row['query_result_id']), 'include_synthetic': synthetic, 'scope': scope}
 
     def _usable_support(self, result_id, actor, *, include_synthetic, connection, display=None):
         """Reopen one pinned query result under current process AND display rights.
```

## Check 5

```text
354:    def read(self, search_id: str, actor: ActorContext, *, entity_id: str | None = None,
355-             include_synthetic: bool = False, traversal: GraphTraversal | None = None) -> dict[str, Any]:
356-        """Reopen exact bounded support with current process AND display rights.
357-
358-        Entity filters select search matches. A selected entity's neighbors may
359-        have other kinds/namespaces; they retain their exact identities. Unknown
360-        or no-longer-permitted selection IDs return a content-free unavailable
361-        state. Explicit traversal filters/bounds apply to every step; later
362-        publications never substitute for the original support sample.
363-        """
364-        actor.require_workspace(self.workspace_id)
365-        try:
366-            if str(uuid.UUID(search_id)) != search_id or type(include_synthetic) is not bool:
367-                raise ValueError
368-        except (ValueError, TypeError, AttributeError) as error:
369-            raise EvidenceError('invalid_graph_selection') from error
370-        if entity_id is not None and (not isinstance(entity_id, str) or not re.fullmatch('[a-f0-9]{64}', entity_id)):
371-            raise EvidenceError('invalid_graph_entity')
372-        if traversal is not None and not isinstance(traversal, GraphTraversal):
373-            raise EvidenceError('invalid_graph_traversal')
374-        with self.db.connect() as connection:
375-            row = connection.execute('SELECT * FROM knowledge_graph_searches WHERE id=%s AND workspace_id=%s',
376-                                     (search_id, self.workspace_id)).fetchone()
377-            if row is None:
378-                raise EvidenceError('graph_search_not_found')
379-            scope = saved_scope(row['scope'])
380-            display, members, claims = self._usable_support(str(row['query_result_id']), actor, include_synthetic=include_synthetic,
381-                                                            connection=connection)
382-            catalogs = self._catalogs(claims, actor, connection=connection)
383-            projection_members = [m for m in members if not traversal or not traversal.observation_ids
384-                                  or m['observation_id'] in traversal.observation_ids]
385-            nodes, edges = _projection({**display, 'members': projection_members, 'interpretations': claims}, catalogs)
386-            matches = _matches(nodes, scope)
387-            selected = nodes.get(entity_id) if entity_id else None
388-            incident = [edge for edge in edges if entity_id in (edge['source'], edge['target'])] if selected else []
389-            incident.sort(key=lambda edge: edge['relationship_id'])
390-            controls = traversal or GraphTraversal(relationship_limit=scope.neighbor_limit, node_limit=scope.neighbor_limit + 1)
391-            visible, neighbors, traversal_coverage = _traverse(nodes, edges, entity_id, controls)
392-            traversal_coverage['truncated'] = any(v for k, v in traversal_coverage.items() if k.endswith('_limit_reached'))
393-            return {'search_id': search_id, 'workspace_id': self.workspace_id, 'query_result_id': display['result_id'],
394-                'method_version': self.method_version, 'selection_method_version': row['method_version'], 'created_at': row['created_at'].isoformat(),
395-                'producer': {'actor_id': row['producer_id'], 'kind': row['producer_kind']}, 'scope': row['scope'],
396-                'entities': matches[:scope.entity_limit], 'selected': selected, 'requested_entity_id': entity_id,
397-                'selection_status': 'available' if selected else 'unavailable' if entity_id else 'not_selected',
398-                'neighbors': [nodes[key] for key in sorted(neighbors)], 'relationships': visible,
399-                'traversal': asdict(controls), 'traversal_method_version': 'bounded-breadth-first-v1',
400-                'traversal_coverage': traversal_coverage,
401-                'manifest': display['manifest'], 'coverage': display['coverage'],
402-                'current_coverage': {'permitted_members': len(members), 'source_filtered_members': len(projection_members), 'unavailable_or_superseded_members': len(display['members']) - len(members),
403-                    'unavailable_or_review_interpretations': len(display['interpretations']) - len(claims),
404-                    'matching_entities': len(matches), 'entity_limit_reached': len(matches) > scope.entity_limit,
405-                    'immediate_relationships': len(incident), 'neighbor_limit_reached': traversal_coverage['relationship_limit_reached'] or traversal_coverage['node_limit_reached']},
406-                'limitations': ['bounded_published_support', 'not_complete_market_coverage',
407-                    'adjacency_does_not_establish_identity_equivalence', 'mentions_do_not_establish_use_or_endorsement']}
```

## Check 6

```text
"""The read-only ``GET /api/v1/graph/searches/{search_id}/pages`` route over ``KnowledgeGraph.page``.

The parser validates every query key before the owner call. Owner refusal codes map to fixed API errors;
page statuses (``restart_required`` included) are normal ``data.status`` values with HTTP 200.
"""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any
import uuid

from smi_ingestion.evidence import EvidenceError
from smi_knowledge.graph import GraphPageBounds, GraphTraversal, KnowledgeGraph

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed
from .api.router import Route

SCALAR_KEYS = frozenset({'root', 'cursor', 'generation', 'synthetic', 'direction', 'max_hops', 'node_limit', 'relationship_limit',
                         'work_limit', 'scan_bound', 'projection_member_limit', 'byte_limit'})
# Query list keys and the GraphTraversal field each one fills.
LIST_KEYS = {'predicate': 'predicates', 'basis': 'bases', 'kind': 'kinds', 'platform': 'platforms', 'namespace': 'namespaces',
             'observation': 'observation_ids'}
TRAVERSAL_KEYS = {'direction': 'direction', 'max_hops': 'max_hops', 'node_limit': 'node_limit',
                  'relationship_limit': 'relationship_limit', 'work_limit': 'work_limit'}
BOUND_KEYS = {'scan_bound': 'scan_bound', 'projection_member_limit': 'projection_member_limit', 'byte_limit': 'byte_limit'}
REQUEST_CODES = frozenset({'invalid_graph_page', 'invalid_graph_cursor', 'invalid_graph_branch', 'invalid_graph_entity',
                           'invalid_graph_selection', 'invalid_graph_traversal'})
_NUMBER = re.compile('0|[1-9][0-9]{0,9}')
_ENTITY = re.compile('[a-f0-9]{64}')


def _canonical_uuid(value: str) -> str:
    try:
        if str(uuid.UUID(value)) == value:
            return value
    except ValueError:
        pass
    raise ApiFault()


def parse_page_query(document: dict, captures: dict) -> dict:
    """Parse the page query; any unknown, repeated or malformed key is ``invalid_request`` (no owner call)."""
    if set(document) - SCALAR_KEYS - set(LIST_KEYS):
        raise ApiFault()
    if any(len(document[key]) != 1 for key in SCALAR_KEYS & set(document)):
        raise ApiFault()
    if any(len(document[key]) > 10 for key in set(LIST_KEYS) & set(document)):
        raise ApiFault()
    value = {key: document[key][0] for key in SCALAR_KEYS & set(document)}
    numbers = {}
    for key in ('generation', *TRAVERSAL_KEYS, *BOUND_KEYS):
        if key in value and key != 'direction':
            if not _NUMBER.fullmatch(value[key]):
                raise ApiFault()
            numbers[key] = int(value[key])
    root = value.get('root')
    if root is not None and not _ENTITY.fullmatch(root):
        raise ApiFault()
    if value.get('synthetic') not in {None, 'true', 'false'}:
        raise ApiFault()
    traversal_fields: dict[str, Any] = {field: numbers.get(key, value.get(key)) for key, field in TRAVERSAL_KEYS.items() if key in value}
    traversal_fields.update({field: tuple(document[key]) for key, field in LIST_KEYS.items() if key in document})
    try:
        traversal = GraphTraversal(**traversal_fields) if traversal_fields else None
        bounds = GraphPageBounds(**{field: numbers[key] for key, field in BOUND_KEYS.items() if key in numbers})
    except EvidenceError:
        raise ApiFault() from None
    return {'search_id': _canonical_uuid(captures['search_id']), 'root_id': root,
            'cursor': _canonical_uuid(value['cursor']) if 'cursor' in value else None,
            'generation': numbers.get('generation', 0), 'traversal': traversal, 'bounds': bounds,
            'include_synthetic': value.get('synthetic') == 'true'}


def _instant(text: str) -> datetime:
    return datetime.fromisoformat(text)


def graph_page_routes(graph: KnowledgeGraph) -> tuple[Route, ...]:
    """Return the one graph page route; the handler calls ``graph.page`` with the server actor."""

    def execute(context, request):
        try:
            result = graph.page(request['search_id'], context.actor, root_id=request['root_id'], traversal=request['traversal'],
                                cursor=request['cursor'], generation=request['generation'], bounds=request['bounds'],
                                include_synthetic=request['include_synthetic'])
        except EvidenceError as error:
            if error.code in REQUEST_CODES:
                raise ApiFault() from None
            if error.code == 'graph_search_not_found':
                raise ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ) from None
            raise ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_SAME_READ) from None
        checked_at = _instant(result['checked_at'])
        if result['status'] == 'stored_state_unreadable':
            return ApiRead(result, request_time=checked_at)
        owner = {'checked_at': checked_at, 'frontier': result['policy_frontier'],
                 'expiries': [_instant(expiry) for expiry in result['expiries']]}
        return compose_governed(result, {'knowledge': owner}, request_time=checked_at,
                                metadata={'search_id': result['search_id'], 'status': result['status']})

    return (Route('GET', '/graph/searches/(?P<search_id>[^/]+)/pages', parse_page_query, execute),)
"""Escaped bounded graph navigation and current governed evidence details."""

import json
import re
import uuid
from urllib.parse import urlencode

from smi_ingestion.evidence import EvidenceError
from smi_knowledge.graph import GraphScope, GraphTraversal

from .forms import one
from .views import e, hidden, source_link, value


FIELDS = {'csrf', 'request_id', 'text', 'platforms', 'namespaces', 'kinds', 'captured_from', 'captured_to',
          'member_limit', 'entity_limit', 'neighbor_limit', 'include_synthetic'}


TRAVERSAL_FIELDS = {'max_hops', 'node_limit', 'relationship_limit', 'work_limit', 'direction',
                    'kinds', 'platforms', 'namespaces', 'predicates', 'bases', 'observation_ids'}
NUMERIC_FIELDS = {'max_hops', 'node_limit', 'relationship_limit', 'work_limit'}
NAVIGATION_FIELDS = TRAVERSAL_FIELDS | {'entity', 'previous', 'include_synthetic'}


def navigation_from_query(query):
    """Parse opaque navigation context and finite traversal controls only."""
    if not query.keys() <= NAVIGATION_FIELDS or one(query, 'include_synthetic') not in {'', 'yes'}:
        raise EvidenceError('invalid_form')
    previous = one(query, 'previous')
    if previous and not re.fullmatch('[a-f0-9]{64}', previous):
        raise EvidenceError('invalid_graph_entity')
    controls = {}
    for key in query.keys() & TRAVERSAL_FIELDS:
        raw = one(query, key)
        controls[key] = int(raw) if key in NUMERIC_FIELDS else raw if key == 'direction' else tuple(v.strip() for v in raw.split(',') if v.strip())
    return {'entity_id': one(query, 'entity') or None, 'include_synthetic': one(query, 'include_synthetic') == 'yes',
            'traversal': GraphTraversal(**controls) if controls else None}, previous


def error_navigation(query):
    """Preserve valid source narrowing on errors; retain no submitted source wording."""
    controls, submitted = {}, {}
    for key in query.keys() & TRAVERSAL_FIELDS:
        try:
            raw = one(query, key)
            parsed = int(raw) if key in NUMERIC_FIELDS else raw if key == 'direction' else tuple(v.strip() for v in raw.split(',') if v.strip())
            GraphTraversal(**{key: parsed})
        except (EvidenceError, ValueError):
            if key in NUMERIC_FIELDS and len(query[key]) == 1 and re.fullmatch('[0-9]{1,6}', query[key][0]):
                submitted[key] = query[key]
            if key == 'observation_ids':
                controls[key] = ('00000000-0000-0000-0000-000000000000',)
            continue
        controls[key] = parsed
    safe = {key: query[key] for key in ('entity', 'previous', 'include_synthetic') if key in query and len(query[key]) == 1}
    for key in ('entity', 'previous'):
        if key in safe and not re.fullmatch('[a-f0-9]{64}', safe[key][0]):
            del safe[key]
    if safe.get('include_synthetic', [''])[0] != 'yes':
        safe.pop('include_synthetic', None)
    safe.update({key: [str(val) if key in NUMERIC_FIELDS or key == 'direction' else ','.join(val)] for key, val in controls.items()})
    kwargs, previous = navigation_from_query(safe)
    return kwargs, previous, submitted


def _navigation(graph, entity_id, synthetic, previous=None):
    query = {key: ','.join(val) if isinstance(val, (tuple, list)) else str(val) for key, val in graph['traversal'].items()}
    query['entity'] = entity_id
    if synthetic:
        query['include_synthetic'] = 'yes'
    if previous:
        query['previous'] = previous
    return f'/knowledge/graph/{graph["search_id"]}?{urlencode(query)}'


def _traversal_form(graph, synthetic, previous, submitted):
    content = '<h2>Bounded traversal</h2><p>This is a current exploration over the original support sample. Graph membership is not an immutable campaign decision.</p>'
    content += f'<form method="get" action="/knowledge/graph/{e(graph["search_id"])}">'
    if graph['selected']:
        content += hidden('entity', graph['selected']['entity_id'])
```


## Missing-required graph display baseline check (C8)

`git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:src/smi_review/static/client/graph-display.mjs` exits 128: file absent. Baseline catalogs.mjs:4555-4559 contains the same record-field presence filter. Graph schema/required-code use is new. This inherited routine is newly incompatible with graph's required leaf rule, so graph contract failure is tagged PRE-EXISTING no.

C1/C2/C7: baseline graph-state.mjs absent. C3/C6: baseline graph.mjs absent. C4: baseline workspace consumes foreign selection keys, but no graph screen integration exists. C5: baseline store.py:375-376 fetches native created_at with SELECT *, so the identical out-of-range timestamp fails before old read validation too; PRE-EXISTING yes.
