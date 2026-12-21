# S18 round 1: implementation report

Ticket `S18-implement`. Base `6ae04fc7d86b72dc17950848e80fb9cbfa996219`. Branch `integration/pilot-roadmap`. Generation `1a05a042635841a6b68b635b5f453d4c`. Recorded head `146d227d1564ea743bbcada4ee9a780945691b84` (before the commit of this report and the summary).

## Commits

The commits of this ticket, in order (the S16/S18 `chore(scratch)` and merge commits before `95fdfe2d` came from the coordinator and the earlier tickets):

| SHA | Commit |
| --- | --- |
| `95fdfe2d` | chore(scratch): S18 contract corrections (10 GC1 payload keys; zoom factor rule of E126 and AC9) |
| `1425526e` | test(graph): S18 owner save and header (failing) |
| `a2190cad` | test(review): S18 GC1 and GR1 routes over loopback HTTP (failing) |
| `9ea67bfd` | feat(graph): KnowledgeGraph.save and header; search is save then read |
| `27c5196a` | test(review): S18 E23, E26 and E57 test inputs |
| `87866e5e` | feat(review): GC1 POST /api/v1/graph/searches and GR1 GET /api/v1/graph/searches/{id} |
| `7782eebc` | docs(adr): 0025 graph layout and client state (S18 AC1 spike and decision) |
| `746aaa02` | test(client): S18 graph state model checker, mutations, state and layout tests (failing) |
| `4d63a6f5` | feat(client): S18 graph state model and layout (AC5, AC9, AC15) |
| `ba529795` | test(client): S18 graph display schema over real owner output (failing) |
| `ee7c6041` | feat(client): S18 graph display schema and EN/KO catalogs (AC12) |
| `3a231d96` | test(client): S18 owner relationship UUID IDs are held and kept by popstate (failing) |
| `f7a04e8b` | fix(client): S18 graph state accepts owner relationship UUID IDs |
| `8542dc0a` | test(client): S18 graph screen URL, form, canvas, list, inspector and keyboard (failing) |
| `903fb171` | feat(client): S18 graph screen (AC2 URL, AC3 form, AC6-AC11) |
| `dbc9f970` | test(review): S18 parity rows P01-P72 against the retired graph pages (AC14) |
| `5ac44695` | fix(client): S18 P33 inspector text keeps the base meaning |
| `452ed4cc` | test(review): S18 retirement of the graph pages and the approved route edits (failing) |
| `cb13d55f` | test(docs): S18 graph screen documents, client bounds and S25 steps (failing) |
| `1bd15b28` | feat(review): S18 retire the server graph pages (AC2) |
| `6b8fb216` | fix(review): S18 type annotation of the GC1 payload defaults |
| `67419a44` | docs: S18 graph screen, GC1 and GR1, owner save and header, S25 graph steps (AC16, AC18) |
| `282511db` | test(client): S18 rows E72, E73, E87, E88 and E91 |
| `3eae85f9` | test(graph): S18 race test raises through the thread pool; lint fixes |
| `146d227d` | test(client): S18 checker reaches clear selection and unpin in the default profile |

Commit order (AC1): the ADR `7782eebc` is before the first client commit `746aaa02`, the state model `4d63a6f5` and the first screen commit `903fb171`. The build order of the ticket holds: owner changes (`9ea67bfd`), reads and commands (`87866e5e`), the reducer and the checker (`746aaa02`, `4d63a6f5`), the screen (`903fb171`), the parity tests (`dbc9f970`) before the retirement (`1bd15b28`).

## Files

- Owner: `src/smi_knowledge/graph/store.py` (`save`, `header`; `search` is `save` then `read`).
- Routes: `src/smi_review/graph_routes.py` (GC1, GR1; PR unchanged), `src/smi_review/app.py` (shell, 303 redirect, removed form routes), `src/smi_review/views.py` (`graph_shell`), `src/smi_review/http.py` (four bundled modules). Removed: `src/smi_review/graph_views.py`.
- Client: new `graph.mjs`, `graph-state.mjs`, `graph-layout.mjs`, `graph-display.mjs`; changed `workspace.mjs` (`registerInspectorKind`, `inspect`), `entry.mjs`, `catalogs.mjs` (432 `graph.*` keys in EN and KO), `review.css` (graph rules; legacy `.graph-edge` rules removed).
- Docs: `docs/adr/0025-graph-layout-and-client-state.md`, `docs/local-review.md`, `docs/user-guide.md`, `docs/client-review-checklist.md`, `docs/knowledge.md`, `docs/architecture.md`, `docs/functional-requirements.md`, `implementation-roadmap/traceability.md`, and the four `AGENTS.md` files below.
- New tests: `tests/test_graph_owner_s18.py`, `tests/test_graph_screen.py`, `tests/test_graph_display.py`, `tests/test_graph_parity.py`, `tests/test_graph_docs.py`, `tests/client/graph-state.test.mjs`, `tests/client/graph-state-check.mjs`, `tests/client/graph-state-mutations.mjs`, `tests/client/graph-session.mjs`, `tests/client/graph-layout.test.mjs`, `tests/client/graph-display.test.mjs`, `tests/client/graph-display-values.mjs`, `tests/client/graph.test.mjs`, `tests/client/graph-dom.mjs`, `tests/client/graph-screen.mjs`, `tests/client/graph-parity.mjs`.

## Per-AC evidence

| AC | Evidence |
| --- | --- |
| AC1 | ADR 0025 with each label; `test_ac1_adr_0025_has_each_labelled_item_and_the_rule`, `test_e95_static_file_set_is_the_base_set_plus_the_four_graph_modules`, `test_ac1_csp_header_is_the_base_text` (`tests/test_graph_screen.py`); Node `E96 each graph module imports only ./<name>.mjs` |
| AC2 | Node `AC2 E22 E25 E29 E30 E39 E118`, `E39 E30`, `E119 Back and Forward`; Python `test_e120_*`, `test_e86_*`, `test_ac2_graph_get_serves_the_translated_shell_and_no_legacy_view` |
| AC3 | `tests/test_graph_screen.py` GC1 tests (E01–E08, E23–E28, E55, E58–E60, E98, E99, CSRF and origin, owner code map); Node `E100`, `E101` (two), `P03` |
| AC4 | `tests/test_graph_screen.py` GR1 tests (E50–E54, E103, E137, 400/404/503); `tests/test_graph_owner_s18.py` header tests; Node `AC4 AC7`, `AC4 E102` |
| AC5 | `tests/client/graph-state.test.mjs` (F1–F9, R1–R15 oracles, the controls table), `tests/client/graph-state-check.mjs` |
| AC6 | Node `E13 E134`, `E14 E129`, state tests of filters, bounds and Load more |
| AC7 | Node `E61 E117`, `E63 E116`, `E132`, `E73`; state tests of replay and withhold |
| AC8 | Node `AC8 E123 E90`, `E123`, `AC8 registerInspectorKind` |
| AC9 | `tests/client/graph-layout.test.mjs`; Node `E80 E81 E126 E82`, `E126 E128` |
| AC10 | Node `E130 E83`, `E84 E131`, `E133`, `E02 E03 E06 E122`, `E132` |
| AC11 | Node `AC11 E33 E34`, `E136` |
| AC12 | `tests/client/graph-display.test.mjs` (9 tests), `tests/test_graph_display.py` (real owner output), Node `E87`; `node tools/check_client.mjs` |
| AC13 | GR1 damaged-value tests E50–E54, E103; GC1 E55; display tests E31–E34; state tests E35–E37 |
| AC14 | `tests/test_graph_parity.py` (4 tests; rows P01–P72) |
| AC15 | `tests/client/graph-state.test.mjs` AC15 tests: default profile, R1–R15 mutations, offers table |
| AC16 | `docs/client-review-checklist.md` "S18 knowledge graph" (10 steps); `test_e44_each_s25_graph_step_names_its_expected_outcome_and_an_existing_node_test` |
| AC17 | `tests/test_graph_owner_s18.py` (save, header, search literal comparison); the listed existing owner tests run unchanged in the full suite |
| AC18 | `tests/test_graph_docs.py` (E40–E45); `tools/check_docs.py` passes |

ACs with tests: 18 of 18. Rows with at least one named test: E01–E138 138 of 138; P01–P72 72 of 72 (`tests/test_graph_parity.py`: 60 rows with catalog keys and 2 rows with page values checked in EN and KO, 1 shell row, 6 dropped rows with their S18-G26 decision, 3 behaviour rows that name their test).

## Existing-test edits (S18-Q9, S18-Q10)

Only the approved lines changed. Diff hunks against the base:

- `tests/test_decisions_commands.py`: line 407 (new `S18_ROUTES` set) and lines 416–417 → 417–418 (count and union). This is commit `a2190cad`.
- `tests/test_graph_pages.py::test_e39_no_api_command_route_and_the_form_post_is_unchanged`: base lines 1211 and 1216–1218. The POST `/api/v1/graph/searches` 404 assertion became GC1 400 `invalid_request` for the body with the extra key `expected_head`, with no row. The POST on the pages path stays 404. The form lines became `GET /knowledge/graph` 200 with `<section data-graph-screen` and `POST /knowledge/graph` 404 with no `Location` and no row.
- `tests/test_graph.py::test_local_graph_journey_escapes_filters_neighbors_restarts_and_withholds_denied_support` (base 230–289): the form POST became GC1; the detail pages became PR seed and branch reads with the same values (`author_account`, `observed`, `graph-fixture:v1`, `2026-10-01T00:00:00+00:00`, the observation ID, `named-graph-marketer` from GR1). The page texts (P14, P32, P33, P36, P40, P41) are read from `catalogs.mjs` through `catalog_texts()` of `tests/test_graph_parity.py`. Escaping: the base asserted the escaped HTML; the edit asserts the exact JSON string value, `application/json; charset=utf-8` and `nosniff`. The forged POST is GC1 400 `invalid_request` with `forged-actor` and `<img` not in the reply. The base asserted that the form echoed the escaped `<img src=x>`; keeping the inputs is now the client rule P03 (Node test `P03 AC3`). Bad CSRF is GC1 403 `csrf_required`; a foreign Origin is 403. The empty search is PR `status` `empty`. After the withdrawal the branch read is `root_unavailable` and no source text is present. Line 289 (S18-Q10) reads GR1 in the foreign workspace and keeps `== 404`.
- `tests/test_graph.py::test_http_multi_hop_filters_back_reopen_errors_and_exact_source_detail` (base 483–545): GC1 and PR with the same traversal values. `FIRST-SOURCE-LABEL` is read on a branch from the neighbour with the same observation filter (a branch page does not hold its root). The form values became the PR `traversal` echo. "Back to previous selection" became the P22 Node test `E119`. `max_hops=99` became PR 400 `invalid_request`; the base error page kept `FIRST-SOURCE-LABEL` and the value `99`; the PR error has no data, so the edit asserts that neither label nor `99` is in it. Keeping filter input after an error is now the client rule (Node `E13 E134`). `&actor_id=forged` is PR 400. After the withdrawal PR is `root_unavailable`.
- `tests/test_graph.py::test_http_explicit_multi_hop_relationship_basis_and_truncation_survive_navigation` (base 599–630): GC1 and PR; `depth_reached` 2 (P36), bases `{derived, human}` (P66), `traversal_coverage.truncated` (P30), status `empty` (P37), `root_unavailable` (P33), and the claim ID and `caption-literal-rules-v1` in the page.

The reviewer can compare these mapped assertions with the base; the three inverted error-page assertions above (`<img` echo, `99` echo, the label on the error page) are the base behaviour that moved to the client.

## Protected paths

`src/smi_knowledge/graph/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` (PROTECTED_CHANGE, as the contract Risk flags state). Each `CLAUDE.md` stays a relative symlink (test E45). `tools/check.py`, `conftest.py`, `pyproject.toml` and CI are unchanged.

## Check record

`uv run --locked python tools/check_record.py --base 6ae04fc7d86b72dc17950848e80fb9cbfa996219 --label S18-r1` through the managed wrapper.

- Final, at `146d227d` (run `implementor-20261221155506-21999`): exit 1, `CHECK_FAILED`, record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/146d227d1564-1797836108988277000-48f37af207e944e7b22d6706762ad4be.json`.
- Earlier, at `3eae85f9` (run `implementor-20261221135127-85790`): exit 1, `CHECK_FAILED`, record `.../check-records/3eae85f9f62c-1797828692839414000-660d55d25eb644328a1421002a239d29.json`, with the same diagnostics.

Diagnostics of both: 4 `PROTECTED_CHANGE` (the four `AGENTS.md` files), 5 `TEST_CHANGE` and 42 `ASSERTION_CHANGE`, all in the approved lines of `tests/test_decisions_commands.py` (3 lines), `tests/test_graph_pages.py` (2 lines) and `tests/test_graph.py` (42 lines). No other kind. The node and python stages of the record did not run, because the guard stops the run until the product owner adds the approvals.

## Static checks

`tools/check.py --static --base 6ae04fc7…` stops at the guard with the same lines. An earlier run also showed `BROAD_EXCEPT_ADDED` and `SUPPRESSION_ADDED` at `tests/test_graph_owner_s18.py:123` (my new file); commit `3eae85f9` removed them. I then ran the other static stages one by one at `3eae85f9`: `ruff check src tests tools` passed; `lint-imports --no-cache` 11 contracts kept; mypy on the changed Python under `src/` and `tools/` (`src/smi_knowledge/graph/store.py`, `src/smi_review/app.py`, `src/smi_review/graph_routes.py`, `src/smi_review/http.py`, `src/smi_review/views.py`) found no issues; `tools/check_docs.py` passed (links, ERD, symlinks, freshness); `node tools/check_client.mjs` passed (2387 keys, 1088 references).

## Full suite

One managed run: `uv run --locked pytest -q --tb=short`, run `implementor-20261221135612-89313`, at `3eae85f9`: **7007 passed** in 7123.07 s (1:58:43), 0 failed, 0 errors, 0 skipped. The one later commit `146d227d` changes only `tests/client/graph-state-check.mjs`, which pytest does not run.

## Node stage

`node --test` over every sorted `tests/client/*.test.mjs`, as `tools/check.py` runs it, with no skip and no short timeout.

- At `3eae85f9`: 516 tests, 515 pass, 1 fail. The failure was `AC15 the default profile explores depth 10 within the bounds and finds no broken rule`: the checker found no broken rule, but its `seen` list lacked `clearSelection` (assertion at `tests/client/graph-state.test.mjs:37`). Root cause: clear selection and unpin shared a group budget of 1 with select and pin, and each needs a select or a pin first, so they never ran. Commit `146d227d` gives each a budget of its own; the assertions are unchanged.
- Final, at `146d227d`: **516 tests, 516 pass, 0 fail, 0 cancelled, 0 skipped**, 2,359.7 s. The AC15 default profile: 331,684 states at depth 10, no broken rule, all 25 events seen (measured 191–198 s alone under load, 153 s in the AC15 run).

## Known limits and deviations

- The default checker profile budget changed in `146d227d` (clear selection and unpin each have a budget of 1 of their own). The deep profile doubles the group budgets only, so these two stay at 1 there.

- E124: the fixture uses `display_name:not_returned`, because the database CHECK refuses the state `unknown`.
- AC2 `select=r:`: the screen also accepts a canonical UUID after `r:`, because PR gives the relationship ID of an author assertion or an interpretation as a UUID (`pages.py` `_RELATIONSHIP`). The contract text says `r:<64 lower-case hex>`.
- The parity tests are in the new file `tests/test_graph_parity.py`, not in `tests/test_graph_screen.py` as the contract file list says; the base views are literal text in it. P01 is checked on the server shell heading (`nav.graph`), because the screen heading is in the shell.
- P33: `graph.inspector.unavailable` now has the base meaning ("Selected entity unavailable under the current support, policy or selection, or not loaded. …"); the short title label is the new key `graph.inspector.notShown`.
- E87: `stored_state_unreadable` goes through a branch read; a failed seed replay keeps F9 (E109), so the seed path shows the withheld text.
- Rows E72, E73, E87, E88 and E91 got tests after the screen commit (`282511db`); the behaviour was in place, so these tests passed at once. They were not test-first.
- AC16: the checklist steps cite existing tests of `tests/client/graph.test.mjs`; no separate checklist test file. No agent ran the S25 browser steps.
- The guard approvals for the lines above need the product owner; I did not write the trust store.
