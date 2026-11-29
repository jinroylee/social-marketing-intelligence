# H4 final record report

Ticket: H4-record (harness v2 step 10). Product code, tests, docs and tools did not change.

## Preconditions

- `git status --porcelain` printed nothing.
- HEAD was `969efea2ac8ee2f758e01c2ca9e380e2e2e41a92`.
- `git diff --stat 389a9fa HEAD -- . ':!.scratch'` printed nothing.
- There was no `.hypothesis/` directory before or after the run.

## Command

From the worktree root, once:

```
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 829634ddf9f133b77cea809ab2fc6b8ea54e8172 --label H4-final
```

## Result

- Run id: `implementor-20261130000928-72765`.
- Wrapper exit code: 0.
- The recorder printed `check_record: RECORDED`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/969efea2ac8e-1795964971447903000-ccbc8b815ccc4e8e8ee90fad74d8e5fc.json`.
- Record fields:
  - `sha`: `969efea2ac8ee2f758e01c2ca9e380e2e2e41a92`.
  - `base_sha`: `829634ddf9f133b77cea809ab2fc6b8ea54e8172`.
  - `label`: `H4-final`. `execution.mode`: `full`.
  - `exit_code`: 0. `valid`: true. `source_unchanged`: true. `termination`: null. `launch_error`: null.
  - `stages.python`: completed. `stages.node`: completed.
  - `approval_context`: `8802bd43a4c23a7d35eccc269b8a8d40556c0c1f618ed5a0f9a9e6a9c8960e9a`.
  - `duration_s`: 2984.95 (0:49:45).
- Guard: no diagnostic. The record log shows the comparison base line and then the later stages. It has no PROTECTED_CHANGE, TEST_CHANGE, ASSERTION_CHANGE, SUPPRESSION_ADDED or BROAD_EXCEPT_ADDED line.
- Static stages: ruff `All checks passed!`, mypy 0 changed Python files, import-linter, docs and client_catalog passed.
- Python: 4991 passed, 0 failed, 0 errors, 0 skipped, 0 deselected, 0 xfailed, 0 xpassed, in 2980.21 s (0:49:40). 4991 = 4,791 + 200 H4 tests.
- Node: 68 pass, 0 fail, 0 cancelled.
- Coverage: diff-cover reports no lines with coverage information in the diff, because the diff has 0 changed lines under `src/`.
- Wall clock of the wrapper: 2026-11-29T15:09:28Z to 15:59:14Z (49 min 46 s).
- There was no timing failure and no rerun.

## Lessons applied

- IMPLEM-003: the full suite ran through the shared recorder entry point, not direct pytest.
- IMPLEM-007: the documented recorder command ran once for real, with no stubs.
