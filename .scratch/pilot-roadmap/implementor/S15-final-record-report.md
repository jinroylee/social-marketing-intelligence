# S15 final record report

## Result

The product recorder passed on the clean final head. The record is valid, and its exit code is 0. With the approval of the owner in the trust store (decision `S15-signoff-2026-12-17`), the guard did not stop the run, and all stages ran to completion.

| Item | Value |
| --- | --- |
| HEAD | `4126c03aa444d8a4b1ae2fb08cd4f41dd3c3b9a3` (after `git merge --ff-only coord/pilot-roadmap`, which added only `.scratch` files) |
| Product code head | `dfe3e37c9592e251eed7736f9216d5e62bd9635d`. `git diff --stat dfe3e37c HEAD -- . ':!.scratch'` was empty, and `git status` was clean before the run |
| Command | `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 0c17ac1c4cef7995c941dc4943cdbb42b757868c --label S15-final` |
| Run ID | `implementor-20261218091236-33458` |
| Wrapper exit code | 0 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4126c03aa444-1797552758678941000-6b91cdd87fee47e4b6212e73131c29af.json` |
| Record exit code | 0 |
| Valid | `true`; `source_unchanged` `true`; mode `full` |
| Stages | node `completed`; python `completed` |
| Python counts | 6,601 passed; 0 failed, 0 errors, 0 skipped, 0 deselected, 0 xfailed, 0 xpassed |
| Node counts | 246 pass; 0 fail, 0 cancelled |
| Approval context | `7720b5e96033f7236e75c6e606c65b4498c0e7d372aaec5af0693a7ff8737065` |
| Duration | 7,646 s in the record (about 2 h 7 min). The run started at 09:12:36 KST and stopped at 11:20:05 KST on 2026-12-18. Pytest alone took 7,621.67 s |

## Other output of the run

- ruff: all checks passed. mypy: no issues in 20 changed Python files. import-linter ran.
- Diff coverage against the base: 95.89 % (1,022 lines, 42 lines not covered).

## Notes

- I changed no product code, test, doc or tool.
- I did not stop the managed run.
- Lesson applied: IMPLEM-007 (run each gate for real on the range of the ticket and keep the figures).
