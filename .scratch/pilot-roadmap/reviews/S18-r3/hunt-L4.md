# S18-R3-L4-1 — Installed promotion attribute reason is absent from the graph registry

- Class: `registry-drift` (C5.1).
- Severity: **MINOR**.
- Location: `src/smi_review/static/client/graph-display.mjs:73` (consumer map); emitter `src/smi_monitoring/promotion/mapper.py:26`.
- Expected: S18 AC12 requires the visible PR leaves to use their EN/KO catalog texts; the public display-module contract at `graph-display.mjs:9` says each `GRAPH_*_TEXT` map covers one owner code set. Catalog C5.1 requires tracing every emitter and consumer. The installed reason `source_did_not_return_author` should retain its meaning (“the source did not return an author”), like the other installed attribute reasons.
- Actual: `RecentXMapper.normalize` always emits this reason for `author_account`. `CanonicalWriter` stores it unchanged (`src/smi_ingestion/canonical.py:120`–124), and graph projection appends the assertion unchanged (`src/smi_knowledge/graph/store.py:246`–248). The new graph reason map has only `absent_from_snapshot`, `invalid_source_value`, and `missing_stable_id`, so this normal reason shows the generic “Unknown value” in EN and KO. The reason itself is no longer explained.
- Real input: selected recent X promotion is a documented path (`docs/user-guide.md:964`–980; `docs/monitoring.md:398` explicitly says normal publication/query readers consume its support). The probe runs the actual installed mapper and passes its emitted reason to the actual graph display leaf. It requires no database or provider call.
- Reproduction (run from the pinned source tree):

  ```sh
  /Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/producer.py "$PWD" > /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/attribute.json
  node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/probe.mjs
  ```

  Relevant literal output:

  ```text
  producer_reason=source_did_not_return_author
  registered=false
  en=Unknown value
  ko=알 수 없는 값
  ```

- Every instance found: one missing code, consumed through the shared `ATTRIBUTE.reason` schema at `graph-display.mjs:382`; this affects both `GRAPH_DISPLAY.entity` and the `page.nodes[]` entity schema, and both locales. Catalog entries are absent from both the EN block near `catalogs.mjs:2141` and KO block near `catalogs.mjs:4530`. `git grep` across the tracked emitters found no other reachable missing attribute reason; `parent_support_purged` is emitted only by the purge path and is not claimed here.
- Decided-list overlap: none.

# S18-R3-L4-2 — Blank-filter documentation promises the saved default in a case that uses 50

- Class: `doc-drift` (C4.1, C4.8).
- Severity: **MINOR**.
- Location: `docs/local-review.md:636`; corresponding code `src/smi_review/static/client/graph-state.mjs:66`–68 and `src/smi_knowledge/graph/store.py:64`.
- Expected: S18 AC18/E40 says the graph docs describe the new behavior. The binding AC6 qualifies saved neighbor defaults: they are injected only when **both** `node_limit` and `relationship_limit` are blank.
- Actual: the changed documentation states, “A blank filter sends no key, so the saved default applies.” With a saved `neighbor_limit=5`, entering `node_limit=8` and leaving `relationship_limit` blank sends no relationship key and uses the server `GraphTraversal.relationship_limit=50`, not the saved 5. With both blank, the client actually sends explicit keys 5 and 6. Thus the sentence misstates both the request and the fallback users can expect.
- Real input: this is an ordinary filter-panel input on a valid saved search, not a synthetic malformed state. The reducer probe follows open/header/replay, filters, and Expand. The server probe uses the real public page parser.
- Reproduction: run `node .../l4/probe.mjs` as above, then:

  ```sh
  /Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B -c 'import sys; sys.path.insert(0,"src"); from smi_review.graph_routes import parse_page_query; p=parse_page_query({"root":["0"*64],"node_limit":["8"]},{"search_id":"11111111-2222-4333-8444-555555555555"}); print("server_relationship_limit="+str(p["traversal"].relationship_limit))'
  ```

  Relevant literal output:

  ```text
  both_blank={"relationship_limit":"5","node_limit":"6"}
  node_only={"node_limit":"8"}
  user_path_branch_query={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","node_limit":"8","generation":"0"}
  server_relationship_limit=50
  ```

- Every instance found: the saved-default claim is at `docs/local-review.md:636`. The sibling partial-input case also applies to a blank node limit when only relationship limit is filled (server default 51 instead of saved neighbor limit plus one). `graph.mjs:106` describes only the form parser, which correctly returns no key, and is not another instance of the saved-default claim.
- Decided-list overlap: none; implementation follows AC6, and the finding asks only that the documentation state that rule.

Probe record: activation HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`, detached branch output blank. Reviewed the whole product diff's docs/AGENTS and public graph interfaces; searched tracked source emitters/consumers for reason/status/kind/direction/basis/precision/withheld/limitation code sets and stale graph route/default claims. All four changed AGENTS have tracked relative `CLAUDE.md -> AGENTS.md` symlinks. `node --test tests/client/graph-display.test.mjs`: 12 passed, 0 failed. Custom probe output is in `l4/probe.log`. No database test, full-suite rerun, provider call, source write or forbidden-path read was performed. `git status --short` was empty at the end.
