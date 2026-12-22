REAL — MINOR — own_repro=true.

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; detached branch (empty branch output).
AC6 explicitly injects saved `neighbor_limit` only when both bounds are blank. AC18/E40 requires the graph documentation to show the new behavior.
`docs/local-review.md:636` instead says “A blank filter sends no key, so the saved default applies.” The added sentence is absent from the baseline in the scoped diff.
Independent commands: `node OUT/vote-C5-2/probe.mjs`; the supplied review virtualenv's `python -B OUT/vote-C5-2/probe.py` (no database access).
Literal output:
```text
both_blank={"relationship_limit":"5","node_limit":"6"}
node_only={"node_limit":"8"}
relationship_only={"relationship_limit":"8"}
node_only_server_limits=node:8,relationship:50
relationship_only_server_limits=node:51,relationship:8
```
Reachable through normal blank filter fields: `parseFilterForm` omits their keys; `expand` and `filters` call `traversalQuery`; the page reader uses the resulting traversal unchanged (`pages.py:334`).
Thus the implementation follows AC6, but the documentation promises the saved default for partial-bound inputs that use server defaults. Both-blank inputs also contradict its no-key claim. This is doc drift, MINOR under REVIEW.md.

```jsonl
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
