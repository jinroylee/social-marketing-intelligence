# S12 final record report

## Context

- Ticket: `S12-record` (harness v2 step 10). Product code, tests, docs and tools did not change.
- The product owner approved the S12 protected changes. The decision is `S12-signoff-2026-12-09` in the trust store, and the approval commit is `b0b71d248534defe910af49b02da147cd6fafbb0`.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved `0d480ed` to `fb39a1b`, and it added only `.scratch` files.
- Preconditions: HEAD `fb39a1b` descends from `4499aa6`, and `git diff --stat 4499aa6 HEAD -- . ':!.scratch'` is empty.
- Lesson applied: IMPLEM-003 (the full check ran through the shared recorder entry point, not direct pytest).

## Run

- Command, from the worktree root: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-final`
- HEAD: `fb39a1b4daa282453b60b03769b95a6ce3cf0d68`.
- Run id: `implementor-20261209083153-85376`.
- Wrapper exit code: 0. Recorder status: `RECORDED`.
- Wall time of the wrapper: 5855 s.

## Record

- Path: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/fb39a1b4daa2-1796772716248911000-435ddc6cbae8433ea6b4bac9bb34c6bd.json`.
- `sha` `fb39a1b4daa282453b60b03769b95a6ce3cf0d68`, `base_sha` `5460afeec3b5c26901d48767cdc8d208e706d04f`, label `S12-final`.
- `command` `uv run --locked python tools/check.py` (the full check).
- `exit_code` 0, `valid` true, `source_unchanged` true, `termination` null, `launch_error` null.
- `duration_s` 5849.47.
- `approval_context` `23939f1ae9e31037e307aacce900264c1b63cad123e7186857248e7aa5aea2f8`.
- Stages: the frames file shows start and end for all ten stages in order: guard, lint, types, imports, docs, client_catalog, node, database, python, coverage.
- Counts:
  - Python: 6020 passed, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected.
  - Node: 115 pass, 0 fail, 0 cancelled.
- Changed-line coverage (diff-cover): 96.03 %, with a threshold of 90 %.
