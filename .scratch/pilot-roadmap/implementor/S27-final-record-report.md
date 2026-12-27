# S27 final record report

Goal: one product record of the S27 sign-off head, with the installed approval. I changed no product code, test, doc or tool.

**The record is valid but not green.** Seven failures are the known Python 3.14 failures. Three failures and all 64 errors are lost database connections in six files. One failure is a CPU-time test. Each of these tests passed on a rerun. The changed-line coverage stage did not run.

| Fact | Value |
|---|---|
| H | `8ed964edc53d90d7df4d4a96a2ab99f8893c63af` (detached temporary worktree; clean before and after) |
| Base | `4e1fd3027f19a5752535dc59ecb6999ec661068b` |
| Managed run ID | `implementor-20261227081641-9663` |
| Wrapper exit code | 1 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/8ed964edc53d-1798327004887439000-46c14e09cb274b7a907f8e3456c16823.json` |
| Record result | `CHECK_FAILED`, `exit_code` 1, `valid` true, `source_unchanged` true |
| Python | 9,049 passed, 11 failed, 64 errors, 0 skipped, 0 deselected |
| Node | 870 passed, 0 failed, 0 cancelled |
| Duration | 10,573 s (2 h 56 min): Python 8,316 s, Node 2,233 s |

The directory also has an older record of H, label `S27-signoff`, exit code 1, with no test stage. It is not this run.

## Stages

| Stage | Result |
|---|---|
| guard | passed with the installed approval |
| ruff | passed |
| mypy | no issues in 15 files |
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

I did not run these seven again.

## The other four failures

| Test | Message |
|---|---|
| `tests/test_discovery_rows.py::test_e12_e19_…` | "server closed the connection unexpectedly", port 6543 |
| `tests/test_s27_avoidance.py::test_e53_e54_only_the_newest_100_earlier_tasks_are_read[101 tasks]` | the same |
| `tests/test_decisions_regeneration.py::test_b3_r15_…` | the API gave 503 and not 200. The teardown of the same test lost its connection. I infer the same cause |
| `tests/test_h3_docs_freshness.py::test_r52_run_time_is_linear_in_document_size[…]` | the ratio of two CPU times was 3.057, and the limit is 3. S27 changed no file in `tools` and did not change this test |

## The lost database connections

A script read the report section of each error. Each of the 64 errors (61 at setup, 3 at teardown) has "server closed the connection unexpectedly" on port 6543.

| File | Failed | Errors |
|---|---|---|
| `tests/test_s27_checkpoints.py` | 0 | 36 |
| `tests/test_s27_avoidance.py` | 1 | 14 |
| `tests/test_discovery_rows.py` | 1 | 6 |
| `tests/test_decisions_request_identity.py` | 0 | 6 |
| `tests/test_decisions_regeneration.py` | 1 | 1 |
| `tests/test_decisions_reply_budget.py` | 0 | 1 |

Two of these files are test files of S27. They have only this error.

## Reruns at H

Only the failing files ran again. **Rerun 1** did not clear the connection errors:

| Files | Result | Run |
|---|---|---|
| `test_h3_docs_freshness.py` | 342 passed | `implementor-20261227111523-34750` |
| `test_s27_avoidance.py`, `test_s27_checkpoints.py`, `test_decisions_request_identity.py`, `test_decisions_reply_budget.py`, in one command | 34 passed, 3 failed, 86 errors | `implementor-20261227111805-36746` |
| `test_decisions_regeneration.py` | 11 passed, 1 failed, 1 error | `implementor-20261227112051-37313` |
| `test_discovery_rows.py` | 22 passed, 1 failed, 6 errors | `implementor-20261227112238-37975` |

All of its failures and errors are lost connections. `test_b3_r15` had the same 503 and the same teardown error.

**Rerun 2** ran each of the six files in its own command, after a wait for a quiet database port of not more than five minutes:

| File | Result | Run |
|---|---|---|
| `test_s27_checkpoints.py` | 37 passed | `implementor-20261227113030-39407` |
| `test_decisions_request_identity.py` | 36 passed | `implementor-20261227113603-40335` |
| `test_decisions_reply_budget.py` | 7 passed | `implementor-20261227113733-40680` |
| `test_s27_avoidance.py` | 41 passed | `implementor-20261227114728-42779` |
| `test_decisions_regeneration.py` | 12 passed | `implementor-20261227114950-43171` |
| `test_discovery_rows.py` | 28 passed | `implementor-20261227115624-43997` |

Each command had exit code 0 and no lost connection.

## What I know about the cause

- The errors come in blocks that start at a test with many new connections, for example `test_e12_e19` or `test_e53_e54`.
- One such file leaves some thousand closed connections in the state TIME_WAIT on port 6543 (2,238 after `test_s27_avoidance.py`).
- The number in TIME_WAIT alone does not give the errors. Two files of rerun 2 started with about 2,900 and passed.
- I infer that the Docker port of the database refuses new connections for a short time after a burst. I did not prove it.
- `test_e53_e54` is a new S27 test, and it makes such a burst. Thus S27 adds one more place where this problem can start. The same problem was there before S27.

## How the command ran

The managed wrapper always starts its child in the managed source, which is the integration head. Thus the child was a small script that goes to the temporary worktree and then runs the exact recorder command of the ticket. The script removes `UV_PROJECT_ENVIRONMENT`, `VIRTUAL_ENV` and `UV_CACHE_DIR`, so that uv uses the own `.venv` of the temporary worktree (Python 3.14.9). The Node parser came from `npm ci --prefix tools --ignore-scripts`. I removed the temporary worktree after the reruns.
