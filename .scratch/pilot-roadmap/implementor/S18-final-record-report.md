# S18 final record, attempt 2: CHECK_FAILED

Goal: one green product record for S18 on the final head. The record is valid, but it is not green. 7 Python tests failed.
Nothing was fixed and nothing was rerun.

## Record

- HEAD: `5438558ad0f546e7ff5b9e95ebdfd959dd483511` (fast-forward to `coord/pilot-roadmap`; `.scratch` files only)
- Base: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`. Label: `S18-final`. Run once, without `--rerun`.
- Preconditions: `git status` clean; product diff against `96c512ee269ca30e9c411966c32d8644d1369e70` empty.
- Run ID: `implementor-20261223171546-25425`. Wrapper exit code: 1.
- Record (control checkout, not yet committed there): `.scratch/pilot-roadmap/harness/check-records/5438558ad0f5-1798013749247747000-638c2903363e484cb8d96a5cace95338.json`
- Record exit code: 1. `valid`: true. `source_unchanged`: true. `termination`: null.
- Node: 589 passed, 0 failed, 0 cancelled.
- Python: 7,020 passed, 7 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected.
- Duration: 10,368.9 s in the record (2 h 53 min). Wall clock: 9 h 5 min (2026-12-23T08:15:46Z to 17:21:03Z). The probable reason for the
  difference is that the computer slept during the run (inferred, not checked).
- Failing stage: `python`. The stages before it (static checks, Node, database) passed.
- The log has no `server closed the connection` or `OperationalError` line. No test in `tests/test_h1_round6.py` failed.
  So neither rerun rule of the ticket applies.

## Failed tests

1. `tests/test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]`: raised `invalid_graph_cursor`.
2. `tests/test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]`: a full page came back, not the closed page.
3. `tests/test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`: `{'requested_inputs': None}`, not `task_value_unreadable`.
4. `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`: the nested list, not `None`.
5. The same test, `[depth-10000-phases]`: the nested list, not `[]`.
6. The same test, `[depth-10000-resumed_by]`: the nested list, not `[]`.
7. `tests/test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]`: `JSONDecodeError` at character 0 of stderr (no refusal was printed there).

## Cause: the managed environment uses Python 3.14.9

- This record ran on CPython 3.14.9. The two earlier full Python runs whose logs were checked (`2428c6b814c8`, `6c06afa94765`) ran on 3.12.12.
  Each had 1 failure, in `tests/test_h1_round6.py`.
- The environment of the old implementor generation `1a05a042` has Python 3.12.12. The environment of the new generation `e1d07b3f` has 3.14.
  uv has a managed Python 3.14.9 with the directory date 2026-12-02. The last role environment with 3.12.12 is from 2026-11-30, and the first
  with 3.14 is from 2026-12-02. `tools/role_worktrees/runtime.py` runs `uv sync` without a Python version, and `requires-python` is `>=3.12`.
- Failures 1 to 6 (measured with a `json.loads` probe, no database). The readers depend on `RecursionError` from the decoder to refuse deep values:

  | Python | depth 5,000 | depth 10,000 | depth 19,000 | depth 50,000 |
  |---|---|---|---|---|
  | 3.12.12 | decodes | RecursionError | RecursionError | RecursionError |
  | 3.13.9 | decodes | RecursionError | RecursionError | RecursionError |
  | 3.14.9 | decodes | decodes | decodes | decodes |

- Failure 7 (probe plus code reading). `tools/role_worktrees/cli.py:43` calls `Path.exists()` on a path that is too long. Python 3.12 and 3.13
  raise `OSError` 63, which gives the refusal `unsupported_path`. Python 3.14 returns `False`, so `status` reports `present: false`.
- S18 did not change these tests, `tools/role_worktrees`, or the JSON decoders `src/smi_ingestion/stored_json.py` and
  `src/smi_knowledge/graph/pages.py` (`git diff` from the base).
- Not proved: the 7 tests were not run on 3.12.12 at this head.

These are real defects on Python 3.14, which `requires-python` permits. Lesson IMPLEM-004 names the class: a result must not depend on the decoder
depth limit. CI uses Python 3.13, so CI does not show them.

## Setup step outside the ticket text

Before the record, `npm ci --prefix tools --ignore-scripts` ran once (exit 0, Acorn 8.15.0). It is the prerequisite in `docs/development.md`.
The new worktree had no `tools/node_modules`, which `tests/h3_js_scan.mjs` reads. Git ignores the directory. No tracked file changed.
`uv run ... check_record.py --help` also created an ignored `.venv` in the worktree (Python 3.13.9). The managed run did not use it.

## Lessons applied

IMPLEM-003 (shared recorder entry point), IMPLEM-004 (decoder depth differs between Python versions).
