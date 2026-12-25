# S21 and S26 final record report

Goal: one product record of the joint S21 and S26 sign-off head, with the installed approval. I changed no product code, test, doc or tool.

**The record is valid but not green.** Seven failures are the known Python 3.14 failures. The other failure and the 6 errors are lost database connections in one file, which passed alone on a rerun. The changed-line coverage stage did not run.

| Fact | Value |
|---|---|
| H' | `abd984c62c624a011584f69b9d28534042027945` (detached temporary worktree; clean before and after) |
| Base | `7987374145f72e799e5345429368349ca5390016` |
| Managed run ID | `implementor-20261225184355-88391` |
| Wrapper exit code | 1 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/abd984c62c62-1798191838864904000-747bbf608b9c47d992149e53d366e3be.json` |
| Record result | `CHECK_FAILED`, `exit_code` 1, `valid` true, `source_unchanged` true |
| Python | 8,198 passed, 8 failed, 6 errors, 0 skipped, 0 deselected |
| Node | 772 passed, 0 failed, 0 cancelled |
| Duration | 9,507 s (2 h 38 min): Python 7,167 s, Node 2,318 s |

## Stages

| Stage | Result |
|---|---|
| guard | passed with the installed approval `S21-S26-signoff-2026-12-25` |
| ruff | passed |
| mypy | no issues in 25 files |
| import contracts | 11 kept, 0 broken |
| docs, client catalogs | passed |
| Node | passed |
| Python | **failed** |
| changed-line coverage | **did not run**. `tools/check.py` stops when the Python stage fails |

## The seven known Python 3.14 failures

They are exactly the seven test IDs of the S20 record. They are not S21 or S26.

- `tests/test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]`
- `tests/test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]`
- `tests/test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]`
- `tests/test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-phases]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-resumed_by]`

## The lost database connections

All are in `tests/test_discovery_rows.py`: "server closed the connection unexpectedly" on port 6543.

- Failed, then an error at the teardown: `test_e12_e19_the_owner_maximum_document_with_full_history_fits_and_every_listed_version_reads`
- Error: `test_e18_route_basis_and_the_live_pin_show_the_composed_selection_policy`
- Error: `test_e42_dr1_mode_allowance_and_live_authority_follow_the_owner_predicates`
- Error: `test_e68_a_successor_save_keeps_the_acknowledged_occurrence_and_moves_only_the_limit`
- Error: `test_e80_authority_keys_in_a_payload_are_refused_and_dc1_saves_offline`
- Error: `test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart`

Rerun of this file alone at H', run `implementor-20261225212245-77852`: exit 0, 28 passed, 483 s.

**This may come back in each full run.** In the sign-off preparation run the connection was lost at the same line, `tests/test_discovery_rows.py:172`. There the test calls `configure` 198 times, and each call opens many short connections. I infer that this load, after a long run, makes the server refuse connections. I did not prove it. The S20 record had no such loss. The test file, `tests/conftest.py`, `src/smi_tasks` and `src/smi_ingestion/db.py` have no change between the base and H'.

## How the command ran

The managed wrapper always starts its child in the managed source, which is the integration head. That head has S30. Thus the child was a small script that goes to the temporary worktree and then runs the exact recorder command of the ticket:

`dbtest_lock.sh --managed implementor -- inwt.sh uv run --locked python tools/check_record.py --base 7987374145f72e799e5345429368349ca5390016 --label S21-S26-final`

The script also removes `UV_PROJECT_ENVIRONMENT`, `VIRTUAL_ENV` and `UV_CACHE_DIR`, so that uv uses the own `.venv` of the temporary worktree. That `.venv` has the managed interpreter, Python 3.14.9. The managed environment did not change. The Node parser came from the documented `npm ci --prefix tools --ignore-scripts`.

## Notes

- `tests/test_h1_round6.py` and `test_b3_r15…` passed in the record.
- Lesson applied: IMPLEM-003 (run through the recorder entry point, not direct pytest).
