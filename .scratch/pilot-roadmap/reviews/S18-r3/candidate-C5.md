## Candidate C5

Lens(es): L4. Primary class tag: `doc-drift`. Proposed severity: **MINOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The inaccurate blank-filter sentence is added in the scoped diff and absent from the baseline graph section.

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
