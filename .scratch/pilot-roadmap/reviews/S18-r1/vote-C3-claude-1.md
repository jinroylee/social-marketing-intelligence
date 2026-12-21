# C3 — REAL

Severity: BLOCKER. Own reproduction: true.

Evidence:
- AC10 explicitly requires arrow navigation with focus on a list row; S18-G35 confirms this and has no canvas-only exception.
- `src/smi_review/static/client/graph.mjs:1004` returns on every list row before computing the arrow target, affecting all four arrows.
- Entity rows are reachable keyboard targets (`entityRow` assigns `tabindex="0"`). This is an ordinary documented user path, not an invented unsupported state.
- Independent probe mounts the real screen through the repository's Node harness. The initial entities have dx=0, dy=90, so the other entity is uniquely eligible for ArrowDown/ArrowUp. No database or provider is used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C3-claude-1.mjs` (exit 0).
- Literal output:
```text
{"case":"list-row ArrowDown","delta":{"x":0,"y":90},"expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","actual":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324"}
{"case":"list-row ArrowUp","expected":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","actual":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963"}
{"case":"canvas-node ArrowDown control","expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","actual":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963"}
```
- The positive canvas control reaches the expected entity with the same geometry; both row cases stay on their starting row. AC10 therefore fails (BLOCKER under REVIEW.md).

```jsonl
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
```
