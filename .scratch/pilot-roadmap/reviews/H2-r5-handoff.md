# H2 review round 5 — neutral handoff

- Spec: `.scratch/pilot-roadmap/harness/tickets/H2-role-worktrees.md`. Contract (final, incl. R126–R136): `.scratch/pilot-roadmap/contracts/H2-contract.md`. Constraints: `.scratch/pilot-roadmap/reviews/H2-constraints.md` (1–36).
- Ticket baseline `b662c7a`. Round-4 review head `a37308c`. Round-5 review head `be6db2c` (product code last changed at `4b98607`; later commits are scratch evidence only).
- **Round-5 hunting scope (last round of five) (harness v2 4.4):** the correction diff `git diff a37308c..be6db2c -- . ':!.scratch'` (8 files, +419/−46), and the classes accepted in rounds 1–4 across the cumulative range `b662c7a..be6db2c`: spec-intent, behaviour-change, test-gap, registry-drift, doc-drift, composition-order, hostile-input, text-unicode (see the decided list).
- Neutral change summary: `.scratch/pilot-roadmap/reviews/H2-r4-fix-summary.md`.
- Decided findings (do not raise again without new evidence): `.scratch/pilot-roadmap/reviews/H2-decided.md`.

## Check record and evidence
- Script-written record: `.scratch/pilot-roadmap/harness/check-records/3c300a2ef70e-1794965712545197000-d2a5c33d303844279aac12e0985cbd34.json` (product recorder at 3c300a2, exit 1, valid, source unchanged). Python/Node stages not_run because the guard stopped first. Guard diagnostics: exactly PROTECTED_CHANGE on `tools/role_worktrees/AGENTS.md` and `tools/role_worktrees/CLAUDE.md` — expected until product-owner sign-off, not a finding. Any other guard diagnostic would be a finding.
- Test output copies: `.scratch/pilot-roadmap/reviews/H2-evidence/r4-fix/` (per-finding failing-before / passing-after logs and final suites: 840 H2, 972 rest of the Python suite, Node 49, lint, docs, catalog); earlier copies remain in `r1-fix/`, `r2-fix/` and `r3-fix/`. The coordinator re-ran all four H2 test files independently at the head.
- Run pytest directly where needed (`uv run --locked pytest -q <paths>`); any test touching PostgreSQL goes through `.scratch/pilot-roadmap/tools/dbtest_lock.sh <command>`, one at a time.

## Out of scope this round (pending by contract, owned by others)
Coordinator activation of the routing in `.scratch/pilot-roadmap/tools/` and `roles.json`, operator provisioning of the three databases, fresh human approval of the protected files, and the real overlapping two-reader acceptance run are not yet done; their absence is not a finding. The product interfaces offered for them are in scope.
Do not create managed worktrees in a real external layout, do not connect to real databases, do not create or read a real holdout directory, do not run `git checkout` or `git switch` in the control checkout (use a temporary `git worktree add --detach` and remove it), and never write `<git-common-dir>/h1-trust/`.
