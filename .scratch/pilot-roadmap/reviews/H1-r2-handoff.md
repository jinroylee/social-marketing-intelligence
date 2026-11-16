# H1 review round 2 — neutral handoff

- Spec: `.scratch/pilot-roadmap/harness/tickets/H1-test-integrity-guard.md`. Contract (final, incl. R94–R96): `.scratch/pilot-roadmap/contracts/H1-contract.md`. Constraints: `.scratch/pilot-roadmap/reviews/H1-constraints.md` (incl. B1–B5, C1–C5).
- Ticket baseline `4403f6c`. Round-1 review head `eb4b625`. Round-2 review head `4b9fcdf`.
- **Round-2 hunting scope (harness v2 4.4):** the correction diff `git diff eb4b625..4b9fcdf -- . ':!.scratch'` (15 files, +624/−75), and the classes accepted in round 1 across the cumulative range `4403f6c..4b9fcdf`: spec-intent, behaviour-change, hostile-input, test-gap, doc-drift (see the decided list for the accepted claims). Also in scope: the guard's remaining non-protected diagnostics on the existing file `tests/test_repository_checks.py` (TEST_CHANGE at lines 4, 5, 6, 13; ASSERTION_CHANGE at 20–23) — decide whether those changes weaken existing tests.
- Neutral change summary: `.scratch/pilot-roadmap/reviews/H1-r1-fix-summary.md`.
- Decided findings (do not raise again without new evidence): `.scratch/pilot-roadmap/reviews/H1-decided.md`.

## Check record and evidence
- Script-written record: `.scratch/pilot-roadmap/harness/check-records/802f7793712b.json` (exit 1 at the guard: 20 PROTECTED_CHANGE on H1 protected paths, expected until product-owner sign-off; plus the `tests/test_repository_checks.py` diagnostics above).
- Test output copies: `.scratch/pilot-roadmap/reviews/H1-evidence/r1-fix/` — per-finding failing-before / passing-after logs, full pytest (1554 passed, no early stop), Node 49, focused H1 suites, guard output, row map.
- Run pytest directly where needed; database tests one at a time via `.scratch/pilot-roadmap/tools/dbtest_lock.sh`. Never write to the real trust store.
