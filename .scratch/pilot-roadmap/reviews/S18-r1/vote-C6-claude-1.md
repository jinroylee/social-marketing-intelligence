# C6 — claude-1
Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, `graph.mjs:842` returns without clearing the shared inspector when the search ends; `syncView` closes its freshness view and ignores the resulting `closed` withhold.
- AC2/S18-GF13 requires popstate without search to close the search and show the empty form; AC5 F11 ends on that event. The spec §Failure and recovery forbids an offline evidence cache, and AC7 governs graph values through the shared freshness view.
- Independent probe starts on the empty form, submits GC1, selects an entity (or expands and selects a relationship), then models native `history.go(-2)` by applying the existing empty-form history entry and dispatching its single popstate. Production `entry.mjs` pushState route callbacks are mirrored.
- This is a documented URL/history user path with valid response shapes, not malformed synthetic input. A direct jump to the older entry is significant: it does not visit the intermediate unselected-search entry. DOM harness proof, not a browser execution or database test.
- Both selected labels survive with no search and no active graph lease, including after focus and expiration. The same early return affects explicit `close()`.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C6-claude-1-history.mjs`

Literal output:
```text
entity: history.go(-2) search=null canvasHidden=true inspector=graph_entity labelRemains=true
entity: afterFocusAnd600s inspectorUnchanged=true additionalCalls=0
relationship: history.go(-2) search=null canvasHidden=true inspector=graph_relationship labelRemains=true
relationship: afterFocusAnd600s inspectorUnchanged=true additionalCalls=0
```

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
