# C4 — Unknown graph URL keys reserve the shared inspector

Baseline check: Baseline entry.mjs mounts workspace with the earlier screens and workspace.mjs consumes these keys, but graph.mjs and graph inspector registration/integration are absent. This graph URL/selection regression is introduced by the new integration.

Decided-list check: New mounted/deep-linked evidence; G23 requires isolation of unknown graph keys. L2 reproduces the production history callbacks and already-selected deep link.

### Evidence S18-R1-L1-4

- Class: spec-intent, behaviour-change (C3.5/C6.1).
- Locations: `src/smi_review/static/client/entry.mjs:37` (workspace and graph mounted together), `src/smi_review/static/client/workspace.mjs:696` (registered renderer refused while a workspace URL selection owns the inspector).
- Input: **real** public user URL: `/knowledge/graph?search=<valid>&select=e:<visible ID>&candidate=<UUID>` (and the three sibling key spellings below). No internal state injection is needed.
- Expected: AC2 / S18-G23 require the graph screen to ignore **each other key alone** and keep valid search/select; AC8 requires its selected visible graph entity in the shared inspector. Only search/select/locale are graph screen URL keys. The existing `readSelection` interface must stay unchanged; that does not waive graph URL isolation.
- Actual: the graph reducer retains the correct selected entity, but the separately mounted workspace consumes the otherwise-unknown key, issues an unrelated read, and refuses `inspect('graph_entity', ...)`. The inspector shows another selection kind/error rather than the graph selection. `readGraphUrl` alone is correct, so its unit tests do not cover the mounted result.
- Every confirmed instance: `candidate`, `lineage`, `scope`, `turn`. Each overrides the graph inspector and triggers its owner read. A malformed value of each also occupies the inspector as `invalid` and prevents graph rendering; the valid-key cases below suffice without relying on malformed input.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs url
```

Literal output:

```text
{"key":"candidate","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"candidate","extraRead":"GET /evidence/candidates/11111111-2222-4333-8444-555555555555"}
{"key":"lineage","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"task_lineage","extraRead":"GET /tasks/11111111-2222-4333-8444-555555555555/lineage?synthetic=false"}
{"key":"scope","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"scope_review","extraRead":"GET /proposals/11111111-2222-4333-8444-555555555555/evidence"}
{"key":"turn","selection":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","graphEntity":false,"inspectorKind":"conversation_turn","extraRead":"GET /conversation-turns/11111111-2222-4333-8444-555555555555"}
```

### Evidence S18-R1-L2-2

- Class: hostile-input (C3.5/C3.9), behaviour-change (C6.13)
- Locations: `src/smi_review/static/client/entry.mjs:36`, `src/smi_review/static/client/workspace.mjs:696`
- Expected: contract AC2/S18-G23 says to ignore each URL key other than valid `search`, `select`, and shell `locale`, retaining valid graph state. AC8 requires the selected graph entity or relationship to occupy the shared inspector.
- Actual: on a graph deep link with a valid `search` and `select`, each of the otherwise unknown `candidate`, `lineage`, `scope`, and `turn` keys is consumed by the simultaneously mounted workspace. It starts an unrelated read and reserves the inspector; `inspect('graph_entity', …)` returns false. The selected graph entity has no graph inspector. Selecting that same entity again does not help, because the reducer makes no new history entry for the existing selection.
- Reachability: real URL input and real client transport/freshness/workspace/graph modules, with the repository's DOM shim and simulated HTTP responses. The probe includes the production entry's pushState → screen.route callbacks. This is not a browser run. The URLs and selected entities are normal documented input; no damaged wire shape is needed.
- Every instance found: valid UUID values for each of `candidate`, `lineage`, `scope`, and `turn`. They respectively reserve inspector kinds `candidate`, `task_lineage`, `scope_review`, and `conversation_turn`. Choosing a *different* entity makes a clean graph URL and can recover; this finding concerns initial/deep-linked selection.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_client.mjs
```

Literal output:

```text
URL candidate SELECTION true INSPECTOR candidate GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /evidence/candidates/99999999-2222-4333-8444-555555555555","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL lineage SELECTION true INSPECTOR task_lineage GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL scope SELECTION true INSPECTOR scope_review GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /proposals/99999999-2222-4333-8444-555555555555/evidence","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL turn SELECTION true INSPECTOR conversation_turn GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /conversation-turns/99999999-2222-4333-8444-555555555555","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
HOSTILE_ENTITY_MATRIX 189
```
