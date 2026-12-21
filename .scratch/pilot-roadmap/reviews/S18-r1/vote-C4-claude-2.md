Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, AC2 explicitly says the graph screen ignores each key other than `search`, `select`, and shell `locale` while retaining valid keys; binding S18-G23 repeats that requirement. AC8 requires the graph entity inspector. Keeping `readSelection` unchanged does not authorize unknown graph URL keys to override that inspector.
- `entry.mjs:36-37` mounts workspace and graph together. `workspace.mjs:675-685` consumes the four keys; `workspace.mjs:696` refuses the graph renderer while that URL selection owns the inspector. `graph.mjs:857` consequently cannot show the selected visible entity.
- Independent reproduction: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C4-claude-2.mjs`. Uses repository DOM harness with real transport, freshness, workspace and graph; fake HTTP responses, no database or browser. Initial deep-link failure requires no history callback. The input is a public URL with valid normal graph selection and one extra key, not an impossible internal state. Selecting the already-selected entity also leaves the failure unchanged.
- Literal output:
```text
{"key":"control","visible":true,"selected":true,"inspectorBefore":"graph_entity","inspectorAfterSameSelection":"graph_entity","graphInspector":true,"unrelatedReads":[]}
{"key":"candidate","visible":true,"selected":true,"inspectorBefore":"candidate","inspectorAfterSameSelection":"candidate","graphInspector":false,"unrelatedReads":["GET /evidence/candidates/99999999-2222-4333-8444-555555555555"]}
{"key":"lineage","visible":true,"selected":true,"inspectorBefore":"task_lineage","inspectorAfterSameSelection":"task_lineage","graphInspector":false,"unrelatedReads":["GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false"]}
{"key":"scope","visible":true,"selected":true,"inspectorBefore":"scope_review","inspectorAfterSameSelection":"scope_review","graphInspector":false,"unrelatedReads":["GET /proposals/99999999-2222-4333-8444-555555555555/evidence"]}
{"key":"turn","visible":true,"selected":true,"inspectorBefore":"conversation_turn","inspectorAfterSameSelection":"conversation_turn","graphInspector":false,"unrelatedReads":["GET /conversation-turns/99999999-2222-4333-8444-555555555555"]}
```
- MAJOR: wrong inspector result on reachable URL input explicitly covered by the contract. The DOM shim limits evidence to module/event behavior; the selected-entity failure occurs before any browser-specific layout behavior.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
