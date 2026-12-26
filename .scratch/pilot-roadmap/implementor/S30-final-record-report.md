# S30 final record report

Goal: one product record of the S30 sign-off head, with the installed approval. I changed no product code, test, doc or tool.

**The record is valid but not green.** Seven failures are the known Python 3.14 failures. The other 4 failures and all 201 errors are lost database connections in ten files. Those ten files passed on a rerun. The changed-line coverage stage did not run.

| Fact | Value |
|---|---|
| H | `4e1fd3027f19a5752535dc59ecb6999ec661068b` (detached temporary worktree; clean before and after) |
| Base | `abd984c62c624a011584f69b9d28534042027945` |
| Managed run ID | `implementor-20261226122557-86590` |
| Wrapper exit code | 1 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4e1fd3027f19-1798255561754479000-073ee5af9e0c49e1a546cf215b1ef37b.json` |
| Record result | `CHECK_FAILED`, `exit_code` 1, `valid` true, `source_unchanged` true |
| Python | 8,375 passed, 11 failed, 201 errors, 0 skipped, 0 deselected |
| Node | 853 passed, 0 failed, 0 cancelled |
| Duration | 10,537 s (2 h 56 min): Python 8,132 s, Node 2,389 s |

The directory also has an older record of H, label `S30-signoff`, exit code 1, 7 s, with no test stage. It is not this run.

## Stages

| Stage | Result |
|---|---|
| guard | passed with the installed approval |
| ruff | passed |
| mypy | no issues in 12 files |
| import contracts | 11 kept, 0 broken |
| docs, client catalogs | passed |
| Node | passed |
| Python | **failed** |
| changed-line coverage | **did not run**. `tools/check.py` stops when the Python stage fails |

## The seven known Python 3.14 failures

- `tests/test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]`
- `tests/test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]`
- `tests/test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]`
- `tests/test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-phases]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-resumed_by]`

## The lost database connections

A script read the report section of each failed test. Each of the other 4 failures and each of the 201 errors (197 at setup, 4 at teardown) has "server closed the connection unexpectedly" on port 6543.

| File | Failed | Errors |
|---|---|---|
| `tests/test_costs.py` | 1 | 7 |
| `tests/test_criteria_interpretation.py` | 0 | 45 |
| `tests/test_current_comparisons.py` | 0 | 10 |
| `tests/test_decisions_commands.py` | 1 | 63 |
| `tests/test_decisions_governed.py` | 0 | 19 |
| `tests/test_decisions_governed_bounds.py` | 1 | 11 |
| `tests/test_decisions_governed_shortlist.py` | 0 | 2 |
| `tests/test_runtime_monitoring.py` | 1 | 7 |
| `tests/test_runtime_process.py` | 0 | 3 |
| `tests/test_runtime_runnable.py` | 0 | 34 |

The 4 failed tests:

- `tests/test_costs.py::test_task_attribution_rejects_missing_foreign_or_mismatched_attempt_through_task_owner`
- `tests/test_decisions_commands.py::test_e21_recommendation_method_is_required_and_exact[capitalized]`
- `tests/test_decisions_governed_bounds.py::test_e69_one_hundred_real_candidates_have_one_member_each`
- `tests/test_runtime_monitoring.py::test_volume_stops_starting_detections_at_the_time_budget`

**Rerun of only these ten files at H**, one command, run `implementor-20261226152210-722`: wrapper exit 0, 296 passed, 531 s, no lost connection.

The ticket names three other files for this rerun (`test_discovery_rows.py`, `test_decisions_regeneration.py`, `test_workspace_inspector.py`). All three passed in the record. I applied the same rule to these ten files because the cause is the same.

The errors come in blocks of neighbour tests, and the blocks are in different files from the earlier runs. I infer that the database server refused connections for short periods, and that S30 is not the cause. I did not prove it. I saw an S22 record of the second writer at the start of this run (`S22-final`) and at its end (`S22-final2`, then 1 h 52 min old). They use another database. I did not test if that load is the cause.

## How the command ran

The managed wrapper always starts its child in the managed source, which is the integration head. Thus the child was a small script that goes to the temporary worktree and then runs the exact recorder command of the ticket. The script removes `UV_PROJECT_ENVIRONMENT`, `VIRTUAL_ENV` and `UV_CACHE_DIR`, so that uv uses the own `.venv` of the temporary worktree (Python 3.14.9). The Node parser came from `npm ci --prefix tools --ignore-scripts`. I removed the temporary worktree after the rerun.
