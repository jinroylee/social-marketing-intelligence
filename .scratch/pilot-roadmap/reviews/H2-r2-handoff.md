# H2 review round 2 — neutral handoff

- Spec: `.scratch/pilot-roadmap/harness/tickets/H2-role-worktrees.md`. Contract (final, incl. R126–R130): `.scratch/pilot-roadmap/contracts/H2-contract.md`. Constraints: `.scratch/pilot-roadmap/reviews/H2-constraints.md` (1–30).
- Ticket baseline `b662c7a`. Round-1 review head `908266c`. Round-2 review head `688fe75` (product code last changed at `f196ac0`; later commits are scratch evidence only).
- **Round-2 hunting scope (harness v2 4.4):** the correction diff `git diff 908266c..688fe75 -- . ':!.scratch'` (18 files, +968/−84), and the classes accepted in round 1 across the cumulative range `b662c7a..688fe75`: spec-intent, behaviour-change, test-gap, registry-drift, doc-drift, composition-order, hostile-input, text-unicode (see the decided list for the accepted claims).
- Neutral change summary: `.scratch/pilot-roadmap/reviews/H2-r1-fix-summary.md`.
- Decided findings (do not raise again without new evidence): `.scratch/pilot-roadmap/reviews/H2-decided.md`.

## Check record and evidence
- Script-written record: `.scratch/pilot-roadmap/harness/check-records/5022f4bbee8d-1794926352032086000-67ddbf2df8d94260b116b9a3b8eeb769.json` (product recorder at 5022f4b, exit 1, valid, source unchanged). Python/Node stages not_run because the guard stopped first. Guard diagnostics: exactly PROTECTED_CHANGE on `tools/role_worktrees/AGENTS.md` and `tools/role_worktrees/CLAUDE.md` — expected until product-owner sign-off, not a finding. Any other guard diagnostic would be a finding.
- Test output copies: `.scratch/pilot-roadmap/reviews/H2-evidence/r1-fix/` — per-finding failing-before / passing-after logs, focused H2 suite (389 passed), rest of the Python suite (972 passed), Node 49, lint, docs, catalog, read-only projection. The coordinator re-ran the three H2 test files independently at the head.
- Run pytest directly where needed (`uv run --locked pytest -q <paths>`); any test touching PostgreSQL goes through `.scratch/pilot-roadmap/tools/dbtest_lock.sh <command>`, one at a time.

## Out of scope this round (pending by contract, owned by others)
Coordinator activation of the routing in `.scratch/pilot-roadmap/tools/` and `roles.json`, operator provisioning of the three databases, fresh human approval of the protected files, and the real overlapping two-reader acceptance run are not yet done; their absence is not a finding. The product interfaces offered for them are in scope.
Do not create managed worktrees in a real external layout, do not connect to real databases, do not create or read a real holdout directory, do not run `git checkout` or `git switch` in the control checkout (use a temporary `git worktree add --detach` and remove it), and never write `<git-common-dir>/h1-trust/`.
