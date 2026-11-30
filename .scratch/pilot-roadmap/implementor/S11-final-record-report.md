# S11 final record report

## Context

- Ticket: `S11-record` (harness v2 step 10). The product owner approved the S11 protected changes, and the approval `S11-signoff-2026-11-30` is installed in the trust store. I did not change product code, tests, docs or tools.
- Preconditions, checked before the run:
  - `git status` was clean.
  - HEAD was `17a10dfbcfe2a8bd31a619cf9c2b9ff88bf3e97d`.
  - `git diff --stat 9aef968 HEAD -- . ':!.scratch'` was empty.
- Lessons applied: IMPLEM-003 (the run used the shared recorder entry point through the managed wrapper, not direct pytest) and IMPLEM-007 (the documented command ran one time, for real).

## Command

From the worktree root:

```text
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 8ca1200f9ac2098316669ce05de2df552e58cfb8 --label S11-final
```

The recorder ran one time. There was no rerun.

## Result

- HEAD: `17a10dfbcfe2a8bd31a619cf9c2b9ff88bf3e97d`.
- Managed run ID: `implementor-20261201073017-19735`. The wrapper status is `child`, and the source SHA is `17a10df`.
- Wrapper exit code: 0.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/17a10dfbcfe2-1796077820433611000-db3cf08abb734827ac8b7ef62e1a2f44.json`.
  - Status `RECORDED`, label `S11-final`.
  - `exit_code` 0, `valid` true, `source_unchanged` true.
  - `base_sha` `8ca1200f9ac2098316669ce05de2df552e58cfb8`.
  - `approval_context` `d2444906598c92e1057f809f4822f848692d87b396bac0c398e4800fb92b8ebe`.
  - `duration_s` 3297.52. The pytest summary is `5502 passed in 3290.32s (0:54:50)`.
- Counts:
  - Python: 5502 passed, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected.
  - Node: 68 pass, 0 fail, 0 cancelled.
- Stages: python `completed`, node `completed`.
- Guard: no diagnostic. The run log has no PROTECTED_CHANGE, TEST_CHANGE or ASSERTION_CHANGE line.
- Static lines in the log:
  - ruff: `All checks passed!`
  - mypy: `Success: no issues found in 25 source files`
  - import-linter: `Contracts: 11 kept, 0 broken.`
  - client catalog: `117 keys in EN/KO; 121 references checked`.
- Diff coverage against the base: 96.1% (616 lines, 24 missing). This is for information only.
