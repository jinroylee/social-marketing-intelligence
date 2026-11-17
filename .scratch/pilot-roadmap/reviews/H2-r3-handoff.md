# H2 review round 3 — neutral handoff

- Spec: `.scratch/pilot-roadmap/harness/tickets/H2-role-worktrees.md`. Contract (final, incl. R126–R133): `.scratch/pilot-roadmap/contracts/H2-contract.md`. Constraints: `.scratch/pilot-roadmap/reviews/H2-constraints.md` (1–33).
- Ticket baseline `b662c7a`. Round-2 review head `688fe75`. Round-3 review head `d5db56d` (product code last changed at `333726c`; later commits are scratch evidence only).
- **Round-3 hunting scope (harness v2 4.4):** the correction diff `git diff 688fe75..d5db56d -- . ':!.scratch'` (8 files, +456/−26), and the classes accepted in rounds 1–2 across the cumulative range `b662c7a..d5db56d`: spec-intent, behaviour-change, test-gap, registry-drift, doc-drift, composition-order, hostile-input, text-unicode (see the decided list).
- Neutral change summary: `.scratch/pilot-roadmap/reviews/H2-r2-fix-summary.md`.
- Decided findings (do not raise again without new evidence): `.scratch/pilot-roadmap/reviews/H2-decided.md`.

## Check record and evidence
- Script-written record: `.scratch/pilot-roadmap/harness/check-records/634ec9a22fc4-1794930250845350000-cb65114452d04026a3d8ed8ab7396e83.json` (product recorder at 634ec9a, exit 1, valid, source unchanged). Python/Node stages not_run because the guard stopped first. Guard diagnostics: exactly PROTECTED_CHANGE on `tools/role_worktrees/AGENTS.md` and `tools/role_worktrees/CLAUDE.md` — expected until product-owner sign-off, not a finding. Any other guard diagnostic would be a finding.
- Test output copies: `.scratch/pilot-roadmap/reviews/H2-evidence/r2-fix/` (per-finding failing-before / passing-after logs and final suites: 584 H2, 972 rest of the Python suite, Node 49, lint, docs, catalog); round-1 copies remain in `r1-fix/`. The coordinator re-ran all four H2 test files independently at the head.
- Run pytest directly where needed (`uv run --locked pytest -q <paths>`); any test touching PostgreSQL goes through `.scratch/pilot-roadmap/tools/dbtest_lock.sh <command>`, one at a time.

## Out of scope this round (pending by contract, owned by others)
Coordinator activation of the routing in `.scratch/pilot-roadmap/tools/` and `roles.json`, operator provisioning of the three databases, fresh human approval of the protected files, and the real overlapping two-reader acceptance run are not yet done; their absence is not a finding. The product interfaces offered for them are in scope.
Do not create managed worktrees in a real external layout, do not connect to real databases, do not create or read a real holdout directory, do not run `git checkout` or `git switch` in the control checkout (use a temporary `git worktree add --detach` and remove it), and never write `<git-common-dir>/h1-trust/`.
