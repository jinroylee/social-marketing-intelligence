# H1 review round 1 — neutral handoff

- Ticket: H1 test-integrity guard and check record (harness ticket). Spec: `.scratch/pilot-roadmap/harness/tickets/H1-test-integrity-guard.md`.
- Contract (final, approved): `.scratch/pilot-roadmap/contracts/H1-contract.md` (AC1–AC12, Q01–Q21, N1–N9, rows R01–R93).
- Constraints (product owner, neutral): `.scratch/pilot-roadmap/reviews/H1-constraints.md`.
- Ticket baseline: `4403f6c`. Review head: `eb4b625`. Review range: `git diff 4403f6c..eb4b625 -- . ':!.scratch'` (25 files, +2264/−50).
- Change summary (neutral, from the implementation): `.scratch/pilot-roadmap/reviews/H1-r1-summary.md`.

## Check record and evidence
- Script-written record: `.scratch/pilot-roadmap/harness/check-records/f74b1ad9de93.json` (interim recorder; SHA f74b1ad9de93, exit 1). Its child stopped at the new guard, so Python/Node counts are empty. The guard reported PROTECTED_CHANGE for 21 protected paths and ASSERTION_CHANGE/TEST_CHANGE in `tests/test_repository_checks.py` against base 4403f6c.
- By product-owner rule, protected changes in H1 are approved only by the product owner at sign-off; until then PROTECTED_CHANGE on H1's own protected paths is expected. Whether the `tests/test_repository_checks.py` changes are acceptable is a review question.
- Test output copies (implementation runs at the head's code): `.scratch/pilot-roadmap/reviews/H1-evidence/` — full pytest 1432 passed (no early stop), Node 49 pass, focused H1 suites, guard output, contract row → test map.
- Because the guarded shared check cannot pass before approval, run pytest directly for evidence where needed (`uv run --locked pytest -q <paths>`), database tests one at a time via `.scratch/pilot-roadmap/tools/dbtest_lock.sh`.

## Decided findings
None yet (`.scratch/pilot-roadmap/reviews/H1-decided.md`).
