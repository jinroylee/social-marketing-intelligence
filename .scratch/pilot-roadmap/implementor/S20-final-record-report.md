# S20 final record report

Goal: one product record of the final S20 head, with the installed approval. I changed no product code, test, doc or tool.

| Fact | Value |
|---|---|
| HEAD | `a233230d53b8537a9031e884fb371fa73941a6ed` (fast-forward to `coord/pilot-roadmap`; no difference from `54eaae04` outside `.scratch`) |
| Base | `cda051a85a061f876919d46fe15d09f1b7a24448` |
| Managed run ID | `implementor-20261225042421-57168` |
| Wrapper exit code | 1 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/a233230d53b8-1798140265046169000-2457475e3a6a4d41b439a1b591d2ed35.json` |
| Record result | `CHECK_FAILED`, `exit_code` 1, `valid` true, `source_unchanged` true |
| Python | 7,642 passed, 7 failed, 0 errors, 0 skipped, 0 deselected |
| Node | 671 passed, 0 failed, 0 cancelled |
| Duration | 8,630 s (2 h 24 min): Python 6,234 s, Node 2,381 s |

## Stages

| Stage | Result |
|---|---|
| guard | passed with the installed approval `S20-signoff-2026-12-25`: no finding |
| ruff | passed |
| mypy | no issues in 26 files |
| import contracts | 11 kept, 0 broken |
| docs, client catalogs | passed |
| Node | passed |
| Python | **failed**, 7 tests |
| changed-line coverage | **did not run**. `tools/check.py` stops when the Python stage fails |

## The seven failures

They are exactly the known Python 3.14 failures (the managed Python is 3.14.9). They are not S20. See `S18-interpreter-evidence.md`.

- `tests/test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]`
- `tests/test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]`
- `tests/test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]`
- `tests/test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-phases]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-resumed_by]`

## Notes

- No database connection dropped in this run. `test_b3_r15…` and `tests/test_h1_round6.py` passed. I ran no file again.
- The changed-line coverage of S20 has no result in this record.
- Lesson applied: IMPLEM-003 (run through the recorder entry point, not direct pytest).
