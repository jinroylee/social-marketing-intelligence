# H2 sign-off evidence pack (risk tier: new protected instruction files, agent config)
1. Ticket: H2 role worktrees + per-role test databases. Review loop closed WITH KNOWN ISSUES after 5 rounds (your decision 2026-11-18); not PASS.
2. Product head `4b98607` (candidate `d8c1083`); baseline `b662c7a`; 26 files +4075/−3 = 17 files +1657/−3 code and docs, 9 test files +2418. Over the 2,000-line flag.
3. Local evidence at head: 840 H2 tests (coordinator re-ran them each round), 972 rest of the Python suite, Node 49, lint/docs/catalog clean.
4. Check record `3c300a2`: exit 1 only at the guard, exactly 2 PROTECTED_CHANGE (below). Later stages not run until approval.
5. Protected paths needing your exact approval (2, both new): tools/role_worktrees/AGENTS.md and tools/role_worktrees/CLAUDE.md (relative symlink to AGENTS.md).
6. Approval request: branch `approval/H2-signoff-2026-11-18`, commit `1a904ed` (adds only tools/check_approvals.json), manifest SHA-256 `fbea833b…cdbe44a`.
   Coordinator re-verified: hash, single-file commit, after-hashes/modes equal HEAD, before = absent. Synthetic guard: 1 without, 0 with, 1 after revoke.
7. To grant: append {"approval_commit": "1a904edae9525caf15d2fc1494eced57fab1b0f7", "manifest_sha256": "fbea833b1cc408952291bffa0f94f21c6c6fefa57219020ab0ac44880cdbe44a",
   "decision_id": "H2-signoff-2026-11-18"} to `approvals` in .git/h1-trust/context.json, keeping the H1 entry. Agents never write it.
8. Known issues (not fixed, `reviews/H2-known-issues.md`), all MINOR: R5-C1 credential screen misses `password=` after unbalanced `[`/`]`;
   R5-C2 nested-bracket pytest IDs refused; R5-C3 acceptance CLI reads layout before checking --base/--sha (R137 unimplemented); R5-C4 status open-then-lock race.
9. Process deviation: no Implementor step-back note was requested before round 4 (harness v2 4.4). Recorded in the ledger.
10. Still required before H2 can close: three operator databases; coordinator activation of routing (writer branch handover, scratch tools);
    the real overlapping two-reader acceptance run; a green product record; Retrospector + metrics; then your H2 close sign-off.
