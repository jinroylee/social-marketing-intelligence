Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- At pinned HEAD 9b654802d08a214447fcd8669524eb43dbe3db52, independently reproduced every claimed URL-key instance with the real transport, freshness, workspace and graph modules through the repository DOM harness.
- Contract AC2 and binding S18-G23 require the graph screen to ignore each key other than search/select/locale while keeping valid graph keys; AC8 requires the selected graph entity in the shared inspector. This is a direct acceptance failure under REVIEW.md's BLOCKER rule.
- Input is a reachable public graph deep link with valid search/select and one extra UUID query key; the probe does not inject internal state. HTTP responses are simulated, and no browser or database was run.
- entry.mjs:37 mounts workspace before graph; workspace.mjs:696 refuses registered graph rendering when its route has consumed candidate/lineage/scope/turn. The graph entity remains selected and visible.
- The new workspace docstring and graph.test.mjs test intentionally assert this precedence, but do not override approved AC2/G23; preserving readSelection itself does not require applying workspace URL keys on the graph screen.
- Reproduction: node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C4-claude-1.mjs
Literal output:
```text
{"key":"control","selectedVisible":true,"inspector":"graph_entity","extraReads":[]}
{"key":"candidate","selectedVisible":true,"inspector":"candidate","extraReads":["GET /evidence/candidates/99999999-2222-4333-8444-555555555555"]}
{"key":"lineage","selectedVisible":true,"inspector":"task_lineage","extraReads":["GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false"]}
{"key":"scope","selectedVisible":true,"inspector":"scope_review","extraReads":["GET /proposals/99999999-2222-4333-8444-555555555555/evidence"]}
{"key":"turn","selectedVisible":true,"inspector":"conversation_turn","extraReads":["GET /conversation-turns/99999999-2222-4333-8444-555555555555"]}
```
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
