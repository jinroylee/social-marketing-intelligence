# S17 round-1 implementation report: governed graph pages

## Context

- Ticket: `S17-implement`. Generation `1a05a042635841a6b68b635b5f453d4c`. Branch `integration/pilot-roadmap`.
- Base: `d952b3da4ddb3351559a86db174db381552596ea`. Code head: `85b7c23693b63f46a741e1a9bcdcf0af31b6d086`.
- Inputs:
  - the spec `implementation-roadmap/specs/17-graph-reads.md` (not edited);
  - the contract `.scratch/pilot-roadmap/contracts/S17-contract.md` (11 ACs, rows E01 to E59);
  - the constraints `reviews/S17-constraints.md`, with the S17-E12 and S17-E16 decisions (option (a) for both).
- Out of scope: S11 known issues R2-C1 and R2-C3, and the traceability-trace acceptance item.

## Lessons and catalog rows applied

- IMPLEM-003: each database run used the managed wrapper. The recorder and the full suite ran through it.
- IMPLEM-007: `uv run --locked smi-ingest migrate` runs two times for real in E22. The route runs over real loopback HTTP (E13 to E15, E23, E24, E36 to E39, E51, G08).
- IMPLEM-010: structural argument checks run before the first database statement. `test_ac1_structural_rules_refuse_before_any_database_statement` and `test_e04_bounds_out_of_range_reach_no_database` count statements with `CountingDatabase`.
- IMPLEM-014: docs and both AGENTS.md files change in one commit (`85b7c23`). `tools/check_docs.py` passes.
- IMPLEM-015 and catalog C3.7: each stored JSON field that the page path decodes has its own tamper row. Fields: the graph search `scope`, the query result `query_scope`, `coverage` and `unknowns`, the member `versions`, and the page `state`. Values: 5,000 digits (both signs), depth 10,000 and `1e400`.
- IMPLEM-017: the AC table below maps each AC and row to a test.
- IMPLEM-020: the S07 member cap (100 for each ordinal) has a row with more members (F2, 230 accounts; E08, E09, E41). The validity batch (10,000 IDs) has a row with more IDs (E49, E50).
- IMPLEM-021: the page path reuses `KnowledgeGraph._usable_support` and `_catalogs`, which `read` also uses. There is no second copy of the policy rule.
- IMPLEM-022: expected values come from literals in the fixture or from the independent walk `walk(...)` in the test. Each set that an "every item" check uses is asserted non-empty.
- IMPLEM-023: `read` and `page` share one support predicate (`_usable_support`). E58 asserts that `read` stays on ordinal 0 while a branch uses all bound ordinals.
- Catalog C4.5: the documented command `migrate` ran as written (E22). The route paragraph in `docs/local-review.md` is checked by E19 and E20.
- Catalog C8.4: each expected value of a row has an assertion. The E12 and E46 oracles follow the contract text after commit `5304112`.

## Commits

| Commit | Content |
|---|---|
| `b5d6c3d` chore(scratch) | Contract rows E12, E16 and E17 follow the S17-E12 and S17-E16 decisions; one notes line. |
| `08ad60f` test(graph) | New file `tests/test_graph_pages.py`, before any code. At this commit collection fails with `ImportError: cannot import name 'GraphPageBounds'`. |
| `5304112` chore(scratch) | Contract E12 wording and the AC7 byte rule (a new endpoint node comes before its relationship); one notes line. |
| `784b9a7` test(graph) | Fixture handle dedupe and the E12 and E46 byte-rule oracles. |
| `699d948` feat(graph) | `pages.py`, the two page tables in `schema.sql`, the shared helpers in `store.py`, the `GraphPageBounds` export. |
| `8d85af5` feat(review) | `graph_routes.py` and the route registration in `app.py`. |
| `abc9ca0` refactor(review) | A type annotation that mypy asked for. |
| `85b7c23` docs(graph) | `docs/knowledge.md`, `docs/data-model.md`, `docs/architecture.md`, `docs/local-review.md` and the two AGENTS.md files. |

## Files

- New product code: `src/smi_knowledge/graph/pages.py`, `src/smi_review/graph_routes.py`.
- Changed product code: `src/smi_knowledge/graph/schema.sql`, `src/smi_knowledge/graph/store.py`, `src/smi_knowledge/graph/__init__.py`, `src/smi_review/app.py`.
- Docs: `docs/knowledge.md`, `docs/data-model.md`, `docs/architecture.md`, `docs/local-review.md`.
- Protected paths changed: `src/smi_knowledge/graph/AGENTS.md`, `src/smi_review/api/AGENTS.md`. The CLAUDE.md symlinks did not change.
- New test file: `tests/test_graph_pages.py`.
- Existing test, helper or fixture edits: none. No line of an existing test file changed. `tests/test_graph.py` is unchanged.
- Not changed: `tools/check.py`, `conftest.py`, `pyproject.toml`, CI, the API registry and the client registry module.

## Per-AC evidence

All tests are in `tests/test_graph_pages.py` unless the row says a different file.

| AC | Rows | Tests |
|---|---|---|
| AC1 | E04, E05, E31, E43, E44 | `test_ac1_structural_rules_refuse_before_any_database_statement`, `test_ac1_search_id_shape_and_workspace_check_come_first`, `test_e04_*` (3 tests), `test_e05_bounds_defaults_and_partial_input`, `test_e31_foreign_workspace_and_foreign_search`, `test_e43_scan_bound_is_the_saved_value`, `test_e44_scan_bound_refusal_precedes_expiry` |
| AC2 | E03, E06, E08, E09, E29, E32, E41, E45, E46, E52 | `test_ac2_first_seed_page_lists_matching_entities_sorted_and_bounded`, `test_ac2_repeated_seed_cursor_pins_one_ordinal_once`, `test_e03_*`, `test_e06_*`, `test_e08_e09_e41_*`, `test_e29_*`, `test_e32_*`, `test_e45_*`, `test_e46_*`, `test_e52_*` |
| AC3 | E01, E02, E07, E11, E12, E58, E59 | `test_ac3_paged_branch_never_duplicates_and_reaches_the_same_union`, `test_ac3_work_and_node_limits_page_without_losing_edges`, `test_e01_*`, `test_e02_e11_*`, `test_e07_*`, `test_e12_*` (2 tests), `test_e58_*`, `test_e59_*` |
| AC4 | E40 | `test_ac4_memberships_generation_and_shared_entities`, `test_e40_branch_id_is_derived_and_only_checked` |
| AC5 | E16, E17, E18, E30, E35 | `test_ac5_manifest_holds_no_source_value`, `test_e30_*` (2 tests), `test_e16_*` (3 cases), `test_e17_*` (with `float_1e400`), `test_e18_*`, `test_e35_cursor_lives_exactly_900_seconds` |
| AC6 | E25, E27, E28, E33, E34, E42, E47, E48, E49, E50, E53 to E57 | `test_ac6_seed_cursor_restarts_when_its_ordinal_changes`, `test_e25_*`, `test_e27_*`, `test_e28_*`, `test_e33_*`, `test_e34_*`, `test_e42_*`, `test_e47_*`, `test_e48_*`, `test_e49_e50_*`, `test_e53_e57_*` (5 fields × 3 values) |
| AC7 | E04, E05, E12, E46, E51, E52 | the AC1, AC2 and AC3 tests named above; `test_e51_oversize_item_is_listed_by_id_and_the_response_fits` |
| AC8 | E10 | `test_ac8_result_statement_has_the_ten_items`, `test_e10_synthetic_visibility` |
| AC9 | E13, E14, E15, E23, E24, E36, E37, E38, E39, E51 | `test_e13_*`, `test_e14_*`, `test_e15_*`, `test_e23_e24_*`, `test_e36_e37_*`, `test_e38_*`, `test_e39_*`, `test_e51_*`, `test_g08_unreadable_state_through_the_route_is_a_source_free_answer` |
| AC10 | E22, E26 | `test_e22_migrate_command_is_additive_and_repeatable`; E26 is the 17 unchanged tests of `tests/test_graph.py`, which pass in the full run |
| AC11 | E19, E20, E21 | `test_e19_e20_docs_state_the_page_contract`, `test_e21_absence_phrases_are_replaced`; `tools/check_docs.py` passes |

ACs with tests: 11 of 11. Rows with tests: 59 of 59.

## Checks

- Static stages (run one by one, because the guard stops `tools/check.py --static` on the two expected PROTECTED_CHANGE lines):
  - ruff: all checks passed;
  - mypy on the changed Python files: no issues (after `abc9ca0`);
  - import-linter: 11 contracts kept, 0 broken;
  - `tools/check_docs.py`: passed;
  - `tools/check_client.mjs`: 117 keys in EN/KO, 121 references.
- The pyproject baselines are not widened.
- Recorder: `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base d952b3da4ddb3351559a86db174db381552596ea --label S17-r1` at `85b7c23`.
  - Exit code 1, status CHECK_FAILED.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/85b7c23693b6-1796259491044698000-d15be95105004a098668e49d31d93582.json`.
  - The only diagnostics are the two PROTECTED_CHANGE lines for the two AGENTS.md files. The later stages did not run.
- Full suite: run id `implementor-20261203095818-53513`, `uv run --locked pytest -q --tb=short` at `85b7c23`. Result: 5620 passed in 3796.17 s. 0 failed, 0 errors, 0 skipped.
- Node stage (`node --test tests/client/*.test.mjs`): 68 tests, 68 pass, 0 fail, 0 cancelled.

## Known limits

1. Seed continuation by another actor or another synthetic mode gives `invalid_graph_cursor` when a new ordinal must be pinned. The S07 continuation token is bound to the actor, kind, purpose, `include_synthetic` and the context digest. An ordinal that is already pinned is usable by all actors.
2. E46: the fixture seed entity is 4,041 bytes. The row estimate is 4,000 bytes, because the size depends on fixture metadata. The test asserts `2500 <= size <= 4096` and `size * 2 > 4096`. This keeps the row's behaviour (one entity fits, two do not).
3. E12: the contract row text first said "pair". The byte rule is per item, in traversal order, with a new endpoint node before its relationship (commit `5304112`, with a notes line).
4. E21: the traceability files stay as a planning snapshot.
5. E49 and E50 take about 265 s (more than 10,000 interpretation IDs).
6. A seed-page restart uses the `page_issued` value of the issuing ordinal. For ordinal 0 this is the same as the literal rule.
7. A stored JSON tamper of the catalog association values is not on the G08 list and has no row.
