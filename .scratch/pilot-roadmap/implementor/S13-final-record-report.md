# S13 final record report

## Context

- Ticket: `S13-record` (harness v2 step 10). The owner approved the S13 protected changes. The approval is installed in the trust store (decision `S13-signoff-2026-12-10`). This task changed no product code, test, doc or tool.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved `62bd36e` to `6da33d4`. The merge added only `.scratch` files.
- Checks before the run:
  - `git status` was clean.
  - `7cc96c9` is an ancestor of HEAD.
  - `git diff --stat 7cc96c9 HEAD -- . ':!.scratch'` was empty.
- Lessons applied:
  - IMPLEM-003: the suite ran through the shared recorder entry point, not through a direct pytest.
  - IMPLEM-007: the real command ran once, with no stubs.

## Run

- HEAD: `6da33d4144e5244f5b78ba0a79674fbadb453289`. Base: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`.
- Command, from the worktree root: `PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 --label S13-final`.
- Managed run ID: `implementor-20261211140534-88583`.
- Wrapper exit code: 0.
- Wall time of the wrapper: 2026-12-11 05:05:34Z to 07:03:48Z (about 1 h 58 min).

## Record

- Path: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/6da33d4144e5-1796965538037014000-29124d66ee1443259595d9722ee890bc.json`.
- `exit_code` 0, `valid` true, `source_unchanged` true.
- `sha` is `6da33d4144e5244f5b78ba0a79674fbadb453289`, and `base_sha` is `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`.
- `approval_context` (hash): `6e3bad7778209cd56eb933b8334f9fb8d88531e82ce055f2e969fd8e83e9f6d7`.
- `duration_s`: 7089.88 (pytest: 7075.28 s).
- Stages: python `completed`, node `completed`. The guard reported no diagnostic, because the installed approval covers all 56.
- Counts:
  - Python: 6315 passed, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected.
  - Node: 138 pass, 0 fail, 0 cancelled.
- Diff coverage, from the run log: 98.32% (536 lines, 9 missing).
