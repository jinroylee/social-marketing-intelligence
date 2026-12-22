REAL — MINOR — own_repro=true

Pinned head: 560e3546009ce1631f95d864cb803bcaa43f0309; branch: detached.
Cwd: /Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree.
The graph-display.mjs:9 public contract says each GRAPH_*_TEXT map covers one owner code set.
The installed RecentXMapper emits source_did_not_return_author (mapper.py:26), but GRAPH_ATTRIBUTE_REASON_TEXT (graph-display.mjs:73) omits it.
CanonicalWriter stores field.reason unchanged (canonical.py:120–124), and graph _projection appends the assertion unchanged (store.py:246–248).
This is reachable through the documented selected recent evidence promotion (docs/user-guide.md §18.2); it loses the specific reason while preserving the unknown author state, so MINOR.
The graph display module is absent at baseline 6ae04fc7, confirming the new consumer mismatch is introduced in range.
Independent producer fixture follows tests/test_source_capability_receipts.py:275–277; no database/provider calls.
Probe artifacts: vote-C4-2/produce.py, display.mjs, attribute.json.
Commands (OUT is the assigned S18-r3-review output directory):
`/Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B "$OUT/vote-C4-2/produce.py" "$PWD" > "$OUT/vote-C4-2/attribute.json"`
`node "$OUT/vote-C4-2/display.mjs" "$PWD" "$OUT/vote-C4-2/attribute.json"`
Literal output:
```text
producer_reason=source_did_not_return_author
registered=false
en=Unknown value
ko=알 수 없는 값
```
```jsonl
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
