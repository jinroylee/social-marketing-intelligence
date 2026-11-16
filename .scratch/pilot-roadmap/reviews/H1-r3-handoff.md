# H1 review round 3 — neutral handoff

- Spec: `.scratch/pilot-roadmap/harness/tickets/H1-test-integrity-guard.md`. Contract (final, incl. closed static-evasion scope and R97–R101): `.scratch/pilot-roadmap/contracts/H1-contract.md`. Constraints: `.scratch/pilot-roadmap/reviews/H1-constraints.md` (incl. D1–D7).
- Ticket baseline `4403f6c`. Round-2 review head `4b9fcdf`. Round-3 review head `bfa2fa8`.
- **Round-3 hunting scope (harness v2 4.4):** the correction diff `git diff 4b9fcdf..bfa2fa8 -- . ':!.scratch'` (8 files, +806/−97), and the classes accepted in earlier rounds across `4403f6c..bfa2fa8` (spec-intent, behaviour-change, hostile-input, test-gap, doc-drift). Static-evasion findings count only inside the closed scope in the contract (D5–D6): a new evasion mechanism outside that scope is out of scope for H1 and is not a finding.
- Neutral change summary: `.scratch/pilot-roadmap/reviews/H1-r2-fix-summary.md`.
- Decided findings (do not raise again without new evidence): `.scratch/pilot-roadmap/reviews/H1-decided.md`. Note H1-R2-C5: the `tests/test_repository_checks.py` changes were judged not weakening.

## Check record and evidence
- Script-written record: `.scratch/pilot-roadmap/harness/check-records/9fe171958d12.json` (exit 1 at the guard: 22 PROTECTED_CHANGE on H1 protected paths, expected until product-owner sign-off; plus the 8 known `tests/test_repository_checks.py` diagnostics).
- Test output copies: `.scratch/pilot-roadmap/reviews/H1-evidence/r2-fix/` — per-finding failing-before / passing-after logs, full pytest (1680 passed, no early stop), Node 49, focused suites, guard output, row map.
- Run pytest directly where needed; database tests one at a time via `.scratch/pilot-roadmap/tools/dbtest_lock.sh`. Never write to the real trust store.
