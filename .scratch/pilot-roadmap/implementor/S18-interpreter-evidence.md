# S18 interpreter evidence: the 7 failures do not depend on S18

Goal: show if the 7 failures of the S18-final record come from S18 or from the Python version.

Result: the 7 tests pass on Python 3.12.12 and fail on Python 3.14.9, at the S18 head and at the ticket base. The Python version decides the
result. S18 does not. All four results are as the ticket expected.

## Results

- S18 head: `ca971ecae0d31851547010bbc73a9cc03e9f161a`. Its diff against `96c512ee` outside `.scratch` is empty.
- Base: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`.

| Test | A: 3.12.12, S18 head | B: 3.14.9, S18 head | C: 3.12.12, base | D: 3.14.9, base |
|---|---|---|---|---|
| `test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]` | pass | fail | pass | fail |
| `test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]` | pass | fail | pass | fail |
| `test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]` | pass | fail | pass | fail |
| `test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]` | pass | fail | pass | fail |
| `test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-phases]` | pass | fail | pass | fail |
| `test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]` | pass | fail | pass | fail |
| `test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-resumed_by]` | pass | fail | pass | fail |
| Total | 7 passed | 7 failed | 7 passed | 7 failed |
| Run ID | `implementor-20261224023924-88417` | `implementor-20261224023950-88583` | `implementor-20261224023958-88690` | `implementor-20261224024007-88802` |
| Wrapper exit code | 0 | 1 | 0 | 1 |

The visible failure messages are the same in B, in D and in the record run `implementor-20261223171546-25425`: `invalid_graph_cursor`, the full page in
place of the closed page, the `JSONDecodeError` at character 0, and `{'requested_inputs': None}`. The cause analysis is in
`S18-final-record-report.md`.

Limits: each environment ran the 7 tests one time. Python 3.13 was not in the ticket and was not run.

## Commands

`$S` is a scratch directory. The node IDs come from the log of the record run.

- Base source: `git worktree add --detach $S/base 6ae04fc7d86b72dc17950848e80fb9cbfa996219`.
- Environments, one for each letter: `UV_PROJECT_ENVIRONMENT=$S/env-<A|B|C|D> uv sync --locked --python <3.12|3.14.9> --project <source>`,
  with `UV_PYTHON_DOWNLOADS=never`. All four built. Each has psycopg 3.3.6 and pytest 9.1.1. Each run printed its Python version, its commit
  and the path of `smi_ingestion`, which was in its own source tree.
- Tests, one run at a time: `dbtest_lock.sh --managed implementor -- $S/run7.sh <letter> <source>`. The script goes to the source and runs
  `$S/env-<letter>/bin/python -m pytest -rA --tb=line -q --show-capture=no <the 7 node IDs>`.

## Which Python uv chooses for a new managed environment

- uv is 0.13.10. `tools/role_worktrees/runtime.py` runs `uv sync --locked --no-config` with no `--python`. It removes `UV_PYTHON`, `VIRTUAL_ENV`
  and `CONDA_PREFIX`. The repository has no `.python-version` file, and `requires-python` is `>=3.12`.
- With these rules, `uv python find --no-config` and `uv sync --dry-run` choose **3.14.9** (minor 3.14) from `~/.local/share/uv/python`.
- Since when: the directory of 3.14.9 was created on 2026-12-02 at 17:31:57 local time. Without the 3.14 install, the same search in the uv-managed
  versions chooses 3.12.12 (`uv python find --managed-python '>=3.12,<3.14'`). This agrees with the last 3.12 role environment of 2026-11-30
  and the first 3.14 one of 2026-12-02 (from the earlier report).
- What installed 3.14.9 is not known.
- In a shell with an active conda environment (`CONDA_PREFIX` set), the same command chooses conda's 3.13.9. This is why the local `.venv` of the
  worktree has 3.13.9. The role tool does not see that variable.
- A later install of a newer minor would move the default again. uv lists 3.15.2 as available for download.

These were read-only checks. No interpreter was installed, removed or pinned.

## Cleanup

The temporary base worktree and the four environments were removed. No tracked product file changed.

## Lessons applied

IMPLEM-004 (the decoder depth limit differs between Python versions).
