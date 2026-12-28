QUESTION
role: implementor
generation: not given in ticket (worktree directory e1d07b3f77a94d10a867417780809382)
dispatch_id: not given in ticket (S29-r2corr)

## Question

May I stop the managed run `implementor-20261228184339-49771`, and will you then recover the lease `~/smi-h2/leases/implementor.active.json`?

I started this run by mistake at 18:43. I called my own test helper with no test path, and it started the full pytest suite, which this ticket excludes. At 18:52 it had done approximately 510 tests (4 %), with no failure. At this rate it needs 3 to 4 more hours. It holds the implementor lease, so the Python tests and the recorder of this ticket cannot start. It uses only the implementor database. I did not stop it, because a stopped managed run leaves a stale lease, and the recovery is yours. I edited the worktree while it ran, so its result is not evidence. The helper now refuses a call without a test path.

- Option A (recommended): I stop my background task `blnlqj3y7` (this run only), you recover the lease, and I continue. The remaining database work then takes approximately 15 to 20 minutes, from the times of the last round.
- Option B: the run continues to its end, and I do the database work after it.

## State

- Head SHA = code head: d5fb019d3d7a56031ae03653c9a58edddf576cf3. Branch integration/pilot-roadmap, worktree clean, not pushed.
- Both findings are corrected in `src/smi_review/static/client/inbox.mjs`; the tests are in `tests/client/inbox-screen.test.mjs`. No existing test line changed.
  - S29-R1K-1: test dbd3b630e0544f24089cbe973d0785ff94a55c46, fix 0d7bf89f1e1041025ef4b8e3d8a62cdb3a88ceba
  - S29-R1K-2: test ef098637c2917587cb65950c6bd339bfb4916468, fix d5fb019d3d7a56031ae03653c9a58edddf576cf3
- Done at the code head: the inbox Node tests (78 passed, 0 failed), check_docs, check_client (5,024 keys). ruff, mypy and the import contracts passed; no Python file changed.
- In progress: the Node suite (all 48 files). It needs no database.
- Not done: tests/test_s29_*.py, the recorder, the report, the summary.
