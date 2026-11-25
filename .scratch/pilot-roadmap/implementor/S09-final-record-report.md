# S09 final record report

## Context

- Ticket: `S09-record` (harness v2 step 10). The product owner approved the 8 S09 `PROTECTED_CHANGE` paths with decision `S09-signoff-2026-11-25`, installed in the trust store.
- I changed no product code, tests, docs or tools, and I did not write or edit any record.
- Lessons applied:
  - IMPLEM-003: the recorder ran through the managed wrapper.
  - IMPLEM-007: the real documented command ran, with no stubs.

## Preconditions

- `git status` was clean.
- HEAD was `27686fd9a063f89f284e07e71bf2fc1821784028`.
- `git diff --stat 7dae98c HEAD -- . ':!.scratch'` was empty.

## Run

- Command, from the worktree root: `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 1c48eadbc34189cbf865c9ba261a7db10a37949e --label S09-final`.
- Run ID: `implementor-20261125095722-21620`. The wrapper reports source_sha `27686fd9a063f89f284e07e71bf2fc1821784028` and child code 0.
- Wrapper exit code: **0**.
- Duration:
  - record `duration_s`: 3630.0 s (about 1:00:30);
  - pytest wall time: 3625.69 s;
  - wrapper elapsed time: 3633 s.
- It ran once, with no rerun. No timing test failed.

## Record

- Path: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/27686fd9a063-1795568244960854000-5c60c769908649b78742ca619b6bf03e.json`.
- Fields:
  - `schema_version` 1;
  - `sha` `27686fd9a063f89f284e07e71bf2fc1821784028`, `base_sha` `1c48eadbc34189cbf865c9ba261a7db10a37949e`;
  - **`exit_code` 0, `valid` true**, `source_unchanged` true;
  - `approval_context` `76502dacf09b1bc8374b1724f6f8c71a2e079607becf7d57ec752046dc5c165c`.
- Stages: python `completed`, node `completed`.
- Python counts: **4406 passed**, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected.
- Node counts: **53 pass**, 0 fail, 0 cancelled.
- Guard:
  - The record log has no guard diagnostic: no `PROTECTED_CHANGE`, `TEST_CHANGE`, `APPROVAL_INVALID` or other rule line.
  - The guard line is `comparison base=1c48ead… head=working-tree-and-index`.
- The other stages also passed:
  - lint: `All checks passed!`;
  - docs: links, ERD and symlinks passed, then `Documentation freshness passed.`;
  - client catalogs passed.
