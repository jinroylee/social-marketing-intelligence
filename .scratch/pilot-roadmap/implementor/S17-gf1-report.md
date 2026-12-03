# S17 gate fix 1 report

## Context

- Ticket: `S17-gatefix1`. Generation `1a05a042635841a6b68b635b5f453d4c`. Branch `integration/pilot-roadmap`.
- Start: clean tree, `git merge --ff-only coord/pilot-roadmap` to `0a18cde`. Code head: `50e506211a6d` (see the Commits table).
- Inputs: the contract `contracts/S17-contract.md` and the constraints `reviews/S17-constraints.md` (all lines, S17-E12 and S17-E16 included). I did not look for the holdout tests.
- Lessons applied (control checkout; no new active lesson since S17-implement):
  - IMPLEM-003: all test evidence used the managed wrapper.
  - IMPLEM-014: each docs and AGENTS.md sentence that states the changed behaviour is in the same commit as the fix.
  - IMPLEM-015 and catalog C3.7: there is one row for each integer and list field of the stored state, with literals (4,300 digits, negative, one above the bound, 10,000 fake or repeated IDs).
  - IMPLEM-017: the GF4 amendment has its own test assertion.
  - IMPLEM-022: the expected values are literals of fixture F1 (the root A1 has two relationships), not values computed by the code under test.
  - Catalog C8.4: each expected value of the amended row E33 has an assertion.

## Commits

| Item | Test commit | Fix commit |
|---|---|---|
| GF1 | `05bd494` test(S17): failing regression for GF1 | `b630201` fix(graph): upper bounds for every count, depth, position and list of a page state |
| GF2 | `dac0ef0` test(S17): failing regression for GF2 | `16d9eab` docs(review): name each graph page owner code in the API AGENTS.md |
| GF3 | `2af5e90` test(S17): failing regression for GF3 | `7a60e9c` docs(review): the local-review graph section names the page tables and cursor life |
| GF4 | `50e5062` test(S17): regression for the amended E33 oracle (GF4) (passes at once; added after the contract commit) | `bb97a8d` chore(scratch): S17 contract row E33 follows S17-E12 (GF4) |

Existing test edits: none. All new tests are at the end of `tests/test_graph_pages.py`. `test_e33_*` is unchanged.

## GF1: bounds of the stored manifest state

The defect: a branch `position` of 4,300 digits decoded and passed the shape check, and the page continued.

Fix (`src/smi_knowledge/graph/pages.py`):

- `_valid_state` applies the static bounds before expiry and frontier. To do this, the pinned ordinals are now read before the cursor lookup. This is a read only.
- `_fits_projection` (branch) and a check in `_seed` (seed) apply the projection bounds when the page continues. With no restart, the frontier is the same, so the projection is the one that issued the state.
- `_adjacency` is taken out of `_walk`, so the check and the walk use one adjacency.

The bounds are written in the "State bounds" paragraph of `docs/knowledge.md` and referenced from `src/smi_knowledge/graph/AGENTS.md`.

Instances found by the class check, with each bound and test case. Static cases are in `test_gf1_branch_state_above_its_bound_is_an_invalid_cursor[...]` or `test_gf1_seed_state_above_its_bound_is_an_invalid_cursor[...]` unless the row names another test.

| Field | Bound | Where | Test case(s) |
|---|---|---|---|
| branch `position` | `< ` number of traversal relationships of the queue head (from the code: the walk index into the head's neighbor list; a page stops only inside that list) | projection | `position_4300_digits`, `position_at_head_degree` (2 for A1), `position_negative` |
| branch queue depth | `0..max_hops` of the bound traversal (was a fixed 0..3) | static | `depth_above_max_hops`, `depth_4300_digits` |
| branch queue order | depths do not go down; first and last differ by at most 1 (breadth-first) | static | `depth_order_reversed` |
| branch `queue` length | entities unique and in `seen`, so not longer than `seen` | static | `queue_long_duplicate`, `queue_outside_seen`, `queue_long_fake` (in `seen` too, refused by the projection bound) |
| branch `seen` | strictly ascending; root in `seen`; in the projection entities | static + projection | `seen_long_duplicate`, `seen_unsorted`, `seen_without_root`, `seen_long_fake` |
| branch `seen_edges` | strictly ascending; in the traversal relationships of the projection | static + projection | `seen_edges_long_duplicate`, `seen_edges_long_fake` |
| branch `seed_pages` | `1..` number of pinned ordinals, equal to the row | static | `seed_pages_4300_digits`; `test_gf1_branch_seed_pages_above_the_pinned_ordinals_is_an_invalid_cursor` (row and state 2 and 2,147,483,647) |
| seed `ordinal` | `0..` pinned ordinals − 1, equal to the row | static | `ordinal_4300_digits`, `ordinal_negative`; `test_gf1_seed_ordinal_past_the_pinned_ordinals_is_an_invalid_cursor` (row and state 1 and 2,147,483,647) |
| seed `page_issued` | in `issued`; in the matching entities of the issuing ordinal | static + projection | `page_issued_outside_issued`, `page_issued_outside_the_ordinal`, `page_issued_long_fake` |
| seed `issued` | strictly ascending; contains `page_issued` | static | `issued_long_duplicate`, `issued_unsorted` |

Each refusal case asserts `invalid_graph_cursor`, no other exception, and unchanged row counts in `knowledge_graph_pages` and `knowledge_graph_seed_pages`. The control `test_gf1_issued_branch_state_has_the_expected_shape` writes the issued state back without change and gets `ok`. A test-helper assertion checks that the 4,300-digit text is really stored.

Failing, then passing (managed runs; logs in `implementor/S17-gf1-evidence/`):

- `gf1-before.log` at `05bd494`: `18 failed, 9 passed`. Failed cases: `depth_above_max_hops`, `depth_order_reversed`, `position_4300_digits`, `position_at_head_degree`, `queue_long_duplicate`, `queue_long_fake`, `queue_outside_seen`, `seen_edges_long_duplicate`, `seen_edges_long_fake`, `seen_long_duplicate`, `seen_long_fake`, `seen_unsorted`, `seen_without_root`, `issued_long_duplicate`, `issued_unsorted`, `page_issued_long_fake`, `page_issued_outside_issued`, `page_issued_outside_the_ordinal`. Each failed with "DID NOT RAISE EvidenceError" (the page continued). The 9 that passed were already refused by the row-equality or type rules (`ordinal_*`, `seed_pages_*`, `depth_4300_digits`, `position_negative`), plus the control and the known-limit test.
- `gf1-after.log` at `b630201`: `27 passed`.
- `tests/test_graph_pages.py` and `tests/test_graph.py` (without E49) at `b630201`: `161 passed`.

Known limits (also in the docs):

1. A `restart_required` answer can come after a policy change. So the current projection does not bound the branch `seen` and `seen_edges` that it compares; they have only the static bounds there. `position` and the queue are not used on that path.
2. The seed `issued` list also holds IDs of earlier ordinals, and those ordinals have no restart check. Its length has only the static bounds. An ID of `issued` that is not a current match never shows in a result (`test_gf1_seed_issued_ids_of_earlier_ordinals_never_reach_the_result`).

## GF2: owner codes in the API AGENTS.md

- Class check: `git grep` for `invalid_graph_*` over the six AC11 files found one instance, `src/smi_review/api/AGENTS.md` line 17. The other docs already named each code.
- Fix: the paragraph names `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch` and the installed `invalid_graph_entity`, `invalid_graph_selection`, `invalid_graph_traversal` (400 `invalid_request`), `graph_search_not_found` (404) and `stored_state_unreadable`.
- Before (`gf2-before.log`): `2 failed, 5 passed`. Failed: `test_gf2_api_agents_names_each_graph_page_code`, `test_gf2_no_ac11_doc_names_graph_codes_by_a_wildcard[src/smi_review/api/AGENTS.md]`.
- After (`gf2-after.log`, with E19 to E21): `9 passed`.

## GF3: local-review graph section

- Fix: one sentence group at the end of the graph section, before the route paragraph. It names `knowledge_graph_pages`, `knowledge_graph_seed_pages` and the 900-second cursor life, and links to `knowledge.md#branch-and-seed-pages` for the full rules. It also says that the HTML graph views store no navigation state.
- Before (`gf3-before.log`): `1 failed` (`AssertionError: knowledge_graph_pages`).
- After (`gf3-after.log`, with GF2 and E19 to E21): `10 passed`.

## GF4: contract row E33

- Amended row E33. A new branch of root A1 after the withdrawal:
  - has status `ok` on its first page;
  - lists the other author relationship with its content node;
  - keeps `current_coverage.unavailable_or_superseded_members == 1`;
  - has no `"alpha-handle"` oracle, because the root is not an item.
- There is one plan-notes line.
- Class check: I searched all 59 rows for a root shown as an item. Only E33 did. E01, E02, E11, E36, E40, E48, E50, E51 and E58 already treat the root correctly.
- Test `test_gf4_e33_new_branch_after_withdrawal_keeps_the_root_usable` passes (`gf4.log`, with E33: `2 passed`).

## Checks

- `uv run --locked python tools/check.py --static`: exit 0 at `50e5062` (default base `HEAD~1`). Also run by stage with the ticket range: ruff passed; mypy on the changed files had no issues; import-linter kept 11 contracts; the docs check passed; the client catalog had 117 keys.
- Node: 68 tests, 68 pass, 0 fail, 0 cancelled.
- Recorder (`--base d952b3da4ddb3351559a86db174db381552596ea --label S17-gf1`) at `50e5062`:
  - exit 1, CHECK_FAILED;
  - record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/50e506211a6d-1796265659472634000-026c1b27cfd841dda51cbca3f07440b4.json`;
  - its only diagnostics are the two PROTECTED_CHANGE lines (`src/smi_knowledge/graph/AGENTS.md`, `src/smi_review/api/AGENTS.md`).
- Full suite: run `implementor-20261203114105-69889` at `50e5062`: 5656 passed, 0 failed, 0 errors, 0 skipped, in 3577.82 s.
