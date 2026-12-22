REAL — MINOR — own_repro=true

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; branch output empty.
`docs/local-review.md:636` says “A blank filter sends no key, so the saved default applies.” AC6 instead explicitly injects saved neighbor limits only when both node and relationship limits are blank; AC18/E40 requires the graph documentation to show the new behavior.
Independent probe: `node OUT/vote-C5-1/probe.mjs` uses the real form parser and reducer through open, header, replay, filters and Expand, with saved `neighbor_limit=5`. Literal output:
```text
both_blank_parsed={}
both_blank_request={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","relationship_limit":"5","node_limit":"6","generation":"0"}
node_only_parsed={"node_limit":"8"}
node_only_request={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","node_limit":"8","generation":"0"}
relationship_only_parsed={"relationship_limit":"9"}
relationship_only_request={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","relationship_limit":"9","generation":"0"}
```
Independent Python probe calls public `parse_page_query` with root plus only one limit, without a database. Literal output:
```text
node_only_server_relationship_limit=50
relationship_only_server_node_limit=51
```
The ordinary filter inputs are reachable through the documented UI; fixtures supply only the saved header and seed. The implementation follows AC6, but the new documentation overstates the saved fallback and omits the both-blank injection. Doc drift is MINOR under REVIEW.md. Probe and logs are in `OUT/vote-C5-1/`.
```jsonl
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```
