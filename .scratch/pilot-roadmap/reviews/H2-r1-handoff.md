# H2 review round 1 — neutral handoff

- Ticket: H2 role worktrees and per-role test databases (harness ticket). Spec: `.scratch/pilot-roadmap/harness/tickets/H2-role-worktrees.md`.
- Contract (final, approved): `.scratch/pilot-roadmap/contracts/H2-contract.md` (AC1–AC20, rows R01–R125).
- Constraints (product owner, neutral): `.scratch/pilot-roadmap/reviews/H2-constraints.md` (1–25).
- Ticket baseline: `b662c7a`. Review head: `908266c` (product commit `058ea0e`; later commits are scratch evidence only). Review range: `git diff b662c7a..908266c -- . ':!.scratch'` (18 files, +1989/−0).
- Change summary (neutral, from the implementation): `.scratch/pilot-roadmap/reviews/H2-r1-summary.md`.

## Check record and evidence
- Script-written record: `.scratch/pilot-roadmap/harness/check-records/0367fea9eaf5-1794912373747935000-5922d2b5d3bd42e39995cf2930d54a5d.json` (product recorder, SHA 0367fea, exit 1, valid, source unchanged). Its child stopped at the guard, so Python/Node stages are not_run. The guard reported exactly two diagnostics: PROTECTED_CHANGE on `tools/role_worktrees/AGENTS.md` and `tools/role_worktrees/CLAUDE.md`.
- By product-owner rule, those two new instruction files are approved only by the product owner at H2 sign-off; until then those two PROTECTED_CHANGE diagnostics are expected and are not findings. Any other guard diagnostic would be a finding.
- Direct test output at the head's code (implementation runs): `.scratch/pilot-roadmap/implementor/H2-r1-unit.log` (H2 tests, 186 passed), `H2-r1-h1.log` (rest of the Python suite, 972 passed), `H2-r1-node.log` (49 pass), `H2-r1-lint.log`, `H2-r1-docs.log`, `H2-r1-catalog.log`; contract row → test map `.scratch/pilot-roadmap/implementor/H2-r1-row-map.md`. The coordinator re-ran the two H2 test files independently at the head.
- Because the guarded shared check cannot pass before approval, run pytest directly where needed (`uv run --locked pytest -q <paths>`); any test touching PostgreSQL goes through `.scratch/pilot-roadmap/tools/dbtest_lock.sh <command>`, one at a time.

## Out of scope this round (pending by contract, owned by others)
Coordinator activation of the routing in `.scratch/pilot-roadmap/tools/` and `roles.json`, operator provisioning of the three databases, fresh human approval of the protected files, and the real overlapping two-reader acceptance run are not yet done. Their absence is not a finding. The product interfaces offered for them (CLI, status/route data, acceptance driver, lease/recovery behaviour, docs) are in scope.
Do not create managed worktrees in a real external layout, do not connect to real databases, do not create or read a real holdout directory, and never write `<git-common-dir>/h1-trust/`. Use temporary repositories and the controlled ports the tests use.

## Decided findings
None yet (`.scratch/pilot-roadmap/reviews/H2-decided.md`).
