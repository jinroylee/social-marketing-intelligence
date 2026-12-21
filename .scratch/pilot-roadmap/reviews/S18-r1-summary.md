# S18 round 1: summary of changes

Base `6ae04fc7d86b72dc17950848e80fb9cbfa996219`. Recorded head `146d227d1564ea743bbcada4ee9a780945691b84` (before the commit of the report and this summary). Full report: `.scratch/pilot-roadmap/implementor/S18-r1-report.md`.

## Owner

- `KnowledgeGraph.save` does the checks and the insert of `search` under the same advisory lock and gives `{search_id, replayed}`. An exact replay reads only the row ID and digest; a changed digest is `graph_request_conflict`.
- `KnowledgeGraph.header` gives the source-free saved header. It writes no row and evaluates no source policy; an unreadable stored value gives `stored_state_unreadable`.
- `KnowledgeGraph.search` is `save` followed by `read`.

## Routes

- GC1 `POST /api/v1/graph/searches` (`reply.command`) and GR1 `GET /api/v1/graph/searches/{search_id}` (`reply.read`) in `src/smi_review/graph_routes.py`. PR is unchanged.
- `GET /knowledge/graph` serves the shell `views.graph_shell`. `GET /knowledge/graph/{id}` answers 303 to `/knowledge/graph?search=<canonical UUID>` for each spelling that `uuid.UUID` accepts and looks up no search. Other graph paths and both form POSTs answer 404.
- `src/smi_review/graph_views.py` is removed. `src/smi_review/http.py` serves four new client modules.

## Client

- New modules `graph.mjs`, `graph-state.mjs`, `graph-layout.mjs` and `graph-display.mjs`. There is no third-party code and no network fetch.
- `graph-state.mjs` has the pure `reduce`, `offers` and `visible`. `tests/client/graph-state-check.mjs` checks rules R1–R15 in every event order of its model at depth 10 and has one mutation for each rule.
- `workspace.mjs` exports `registerInspectorKind` and the mounted workspace has `inspect`.
- `catalogs.mjs` has 432 `graph.*` keys in EN and KO.
- `review.css` has the graph rules and uses four colour values; the old `.graph-edge` rules are removed.

## Documentation

- ADR 0025 (graph layout and client state), committed as `7782eebc` before the first client and screen commits.
- `docs/local-review.md`, `docs/user-guide.md`, `docs/client-review-checklist.md` (10 S18 steps), `docs/knowledge.md`, `docs/architecture.md`, `docs/functional-requirements.md` and `implementation-roadmap/traceability.md`.
- Four `AGENTS.md` files: `src/smi_knowledge/graph`, `src/smi_review`, `src/smi_review/api`, `src/smi_review/static/client`. Each `CLAUDE.md` stays a relative symlink.

## Tests

- New Python files: `tests/test_graph_owner_s18.py`, `tests/test_graph_screen.py`, `tests/test_graph_display.py`, `tests/test_graph_parity.py`, `tests/test_graph_docs.py`.
- New Node files: `graph-state.test.mjs`, `graph-layout.test.mjs`, `graph-display.test.mjs`, `graph.test.mjs` and their helpers under `tests/client/`.
- Changed existing tests, in the lines that S18-Q9 and S18-Q10 approve: `tests/test_decisions_commands.py` (the S18 route set), `tests/test_graph_pages.py::test_e39_*`, and three tests of `tests/test_graph.py` that moved from the form pages to GC1, GR1 and PR.
- ACs with tests: 18 of 18. E rows with a named test: 138 of 138. P rows: 72 of 72.

## Checks

- Full managed pytest at `3eae85f9` (run `implementor-20261221135612-89313`): 7007 passed, 0 failed, 0 errors, 0 skipped. The later commit `146d227d` changes only a Node checker file.
- Node stage at `146d227d`: 516 tests, 516 pass, 0 fail.
- Check record `S18-r1` at `146d227d`: exit 1, `CHECK_FAILED`. Diagnostics are 4 `PROTECTED_CHANGE` (the four `AGENTS.md` files), 5 `TEST_CHANGE` and 42 `ASSERTION_CHANGE` in the approved test lines. The record test stages did not run.
- `ruff`, `lint-imports` (11 contracts kept), mypy on the changed Python under `src/` and `tools/`, `tools/check_docs.py` and `node tools/check_client.mjs` pass.
