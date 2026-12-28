# S29 final record report

Goal: one product record of the S29 sign-off head, with the installed approval. I changed no product code, test, doc or tool.

**The record is valid but not green.** The only failures are the seven known Python 3.14 failures. There is no error and no lost database connection. The changed-line coverage stage did not run.

| Fact | Value |
|---|---|
| H | `2d859aefecbc87d005feaf758ba6f052dfadb7a2` (detached temporary worktree; no tracked change before or after) |
| Base | `c9907d36323108068d39dfd58f07e2c929d9ffd3` |
| Managed run ID | `implementor-20261228225759-3975` |
| Wrapper exit code | 1 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2d859aefecbc-1798466283274025000-cf1c59d15a254028a16fade36e9723f9.json` |
| Record result | `CHECK_FAILED`, `exit_code` 1, `valid` true, `source_unchanged` true |
| Python | 11,540 passed, 7 failed, 0 errors, 0 skipped, 0 deselected (3.14.9) |
| Node | 1,125 passed, 0 failed, 0 cancelled |
| Duration | 14,646 s (4 h 4 min), of which pytest 12,436 s |

The directory also has an older record of H, label `S29-signoff`, with no test stage. It ran before the approval, so it has a different identity. Thus `--rerun` was not necessary.

## Stages

| Stage | Result |
|---|---|
| guard | passed with the installed approval |
| ruff | passed |
| mypy | no issues in 29 files |
| import contracts | passed |
| docs, client catalogs | passed |
| Node | passed |
| Python | **failed** |
| changed-line coverage | **did not run**. `tools/check.py` stops when the Python stage fails |

## The seven failures

- `tests/test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]`
- `tests/test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]`
- `tests/test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]`
- `tests/test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-phases]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-resumed_by]`

The sign-off run had the same seven failures.

## Reruns at H

I ran only the three failing files again, each in its own command:

| File | Python | Result | Run |
|---|---|---|---|
| `test_graph_pages.py` | 3.14.9 | 178 passed, 2 failed | `implementor-20261229030231-35254` |
| `test_task_status.py` | 3.14.9 | 119 passed, 4 failed | `implementor-20261229031354-37062` |
| `test_role_worktrees_round3.py` | 3.14.9 | 113 passed, 1 failed | `implementor-20261229031547-37540` |
| only the seven failing tests | 3.13.9 | **7 passed** | `implementor-20261229031704-45180` |

The failures are the same seven tests.

The ticket accepts known failures in files that S29 does not change. S29 did change `test_graph_pages.py`: two table counts, in two other tests. Thus I added the last run, which the ticket does not ask for. The same code at H passes on 3.13.9 and fails on 3.14.9, so the Python version causes the failures and S29 does not.

## How the command ran

- The managed wrapper always starts its child in the managed source, which is the integration head. Thus the child was a small script that goes to the temporary worktree and then runs the exact recorder command of the ticket. The script removes `UV_PROJECT_ENVIRONMENT`, `VIRTUAL_ENV` and `UV_CACHE_DIR`, so that uv uses the `.venv` of the temporary worktree. S27 did the same.
- The Node parser came from `npm ci --prefix tools --ignore-scripts`.
- I made the `.venv` before the run. My shell first gave Python 3.13.9. I made it again with 3.14.9, the version that the ticket names, before the recorder started.
- I removed the temporary worktree and the 3.13 environment after the reruns.

## An option for a green record

CI uses Python 3.13. A record on 3.13 would probably pass the Python stage and then run the changed-line coverage. This is not proved: only the seven tests ran on 3.13 at H. It needs a new run with `--rerun` (about four hours), because the record identity does not contain the Python version.
