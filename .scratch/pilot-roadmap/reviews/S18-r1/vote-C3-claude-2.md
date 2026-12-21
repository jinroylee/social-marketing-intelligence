# C3 — REAL

Severity: BLOCKER

Evidence:
- Evaluated pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52` independently; no database command was run.
- AC10 explicitly applies the keys with focus on the canvas **or a list row**, then requires arrows to move focus to the nearest entity within 45 degrees. Binding S18-G35 repeats this; the decided list provides no exemption.
- `src/smi_review/static/client/graph.mjs:1004` returns immediately for every list row inside the shared four-arrow branch. Entity rows are focusable (`tabindex=0`) and ordinary user keyboard input reaches this branch. Relationship-row arrows need no target.
- My probe mounts the real screen/transport/freshness modules using the tracked `graph-screen.mjs` harness and its normal two-entity seed. For both directions, the canvas control moves to the qualifying entity while the same key from its entity list row leaves focus unchanged. This is real reachable UI input; the test harness supplies valid page data and does not change product code.
- This fails AC10, hence BLOCKER under REVIEW.md's acceptance-criterion rule. The shared early return affects ArrowUp, ArrowDown, ArrowLeft and ArrowRight.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C3-claude-2.mjs`
- Literal output:
```text
{"key":"ArrowDown","start":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","fromRow":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","fromCanvas":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963"}
{"key":"ArrowUp","start":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","expected":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","fromRow":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","fromCanvas":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324"}
```

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
