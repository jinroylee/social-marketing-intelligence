# H2 acceptance-fix review (single focused round) — neutral handoff

- Spec: `.scratch/pilot-roadmap/harness/tickets/H2-role-worktrees.md`. Contract: `.scratch/pilot-roadmap/contracts/H2-contract.md`. Constraints: `.scratch/pilot-roadmap/reviews/H2-constraints.md`. Decided findings: `.scratch/pilot-roadmap/reviews/H2-decided.md`. Known issues accepted by the product owner: `.scratch/pilot-roadmap/reviews/H2-known-issues.md` (not findings).
- Finding being corrected: `.scratch/pilot-roadmap/reviews/H2-accept/accepted.md` (H2-A1, found by the coordinator in the first provisioned acceptance attempt).
- Ticket baseline `b662c7a`. Pre-fix head `7238df5`. Fix: test `2da92af`, fix `8a2d6c9`, scratch record `c2adbd1`; review source SHA = this reader's HEAD (product tree identical to `c2adbd1`).
- **Hunting scope:** the correction diff `git diff 7238df5..8a2d6c9 -- . ':!.scratch'` (2 files) and the A1 class across `b662c7a..8a2d6c9`: side effects of real (non-controlled) subprocess launches under the managed environment — helper/child environment, bytecode/cache placement, output-directory ownership, and unit tests that use controlled pools in place of real launches.
- Neutral change summary: `.scratch/pilot-roadmap/reviews/H2-accept-fix-summary.md`.

## Check record
- Product recorder at `8a2d6c9`: `.scratch/pilot-roadmap/harness/check-records/8a2d6c9e4553-1794995833665341000-8cc312a227514616ac72945065fa8767.json` (main checkout) — exit 0, valid, Python 3061 passed / 0 failed / 0 errors / 0 skipped, Node 49 pass / 0 fail, guard clean (H2 protected-path approval installed).

## Environment (activated 2026-11-18)
- H2 routing is active: you work in your managed read-only source; provisioned role databases exist; the protected-path approval is installed; the coordinator runs the real two-reader acceptance separately. Their existence is not a finding; defects in them are.
- Database-touching commands go only through the managed wrapper named in your ticket notes. The review pool shares one database lease: if the wrapper returns `busy`, wait and retry — never run two at once.
- Do not run create/refresh/remove or acceptance against the real layout, never read database variable values, never create or read the holdout path, never write `<git-common-dir>/h1-trust/`.
