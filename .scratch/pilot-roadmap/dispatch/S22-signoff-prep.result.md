DONE
Worker: implementor2. Worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b (not pushed; no merge, fast-forward or rebase onto coord, per S22-D5).
Guard base: 1ca76ac785fa34728de4768471ac0b3a241f5586. Code head of the review: 65f60f369d5c0f57555bc8f68e8e3cf04aedcea4 (product code unchanged after it).
Sign-off head: 4daf748fb05e375a93d1c20d00dddacedb2e85ce. Branch head: 1d1394a6 (report and evidence commit, scratch only; worktree clean).
Commits of this ticket: 19fcb66f test(S22) new lost-check tests; 4daf748f chore(scratch) sign-off scripts and mutation proof; 1d1394a6 chore(scratch) report and evidence.

Approval commit: 1c48f078c1267496a7c35547417f8aaa49bc3214 on local branch approval/S22-signoff-2026-12-26 (parent 4daf748f; adds only tools/check_approvals.json; made with plumbing and a temporary index).
Manifest SHA-256: 313f68cd4970f5fcc0c54341df547b192dc5f7c3b3590d8c85610fa93dd22d13 (equal to the blob in the approval commit). 21 paths: 5 AGENTS.md (PROTECTED_CHANGE) and 16 test files; 93 diagnostics (55 ASSERTION_CHANGE, 32 TEST_CHANGE, 5 PROTECTED_CHANGE, 1 EXCEPTION_GUARD_CHANGE at tests/test_s20_retirement.py). No CLAUDE.md link and no tool file is reported.
Trust JSON (the human adds it to approvals; I did not touch the real trust store):
{"approval_commit": "1c48f078c1267496a7c35547417f8aaa49bc3214", "manifest_sha256": "313f68cd4970f5fcc0c54341df547b192dc5f7c3b3590d8c85610fa93dd22d13", "decision_id": "S22-signoff-2026-12-26"}
Synthetic verification (clone, own git-common-dir, final approval): no approval exit 1 (93); with approval exit 0 (0); revoked exit 1 (93; PROTECTED paths = the 5 AGENTS.md).

Record: .scratch/pilot-roadmap/harness/check-records/4daf748fb05e-1798239223960133000-6060b0795f1148939a4dc90231e720e5.json (label S22-signoff; exit 1, CHECK_FAILED at the guard with the 93 expected diagnostics; rerun after the approval is installed).
Static: ruff passed; mypy passed on the 9 changed src/tools files (2 errors in tests/fixtures/s22/make_legacy.py:86, outside the types stage); lint-imports 11 kept 0 broken; check_docs passed; check_client passed (4367 keys, 1666 references).
Node: 973 tests, 973 pass, 0 fail, 0 cancelled, 0 skipped.
Full serial pytest (one run): 2 failed, 8809 passed, 32 errors (7398 s). All 34 are lost DB connections on port 6543 in test_decisions_regeneration.py, test_discovery_rows.py and test_workspace_inspector.py (files S22 does not change). Reruns: 3 files together: decisions_regeneration passed, others lost connections again after test_discovery_rows.py:172; each file alone: still lost connections (discovery_rows 1F/22P/6E, workspace_inspector 1F/149P/1E); the two remaining tests alone: both passed (3 s and 529 s). Every test of the 3 files passed in at least one run. The two known S12 base failures did not occur.

New tests (step 5): tests/test_s22_lost_checks.py (3 tests) with tests/client/investigation-lost-checks.mjs: native ID with markup shown as text; capture text with markup shown as text; uncertainty text denies a cause in EN and KO. Mutation proof: double escape -> 2 fail; EN text changed -> 1 fails; revert -> 3 pass. No product defect found.
Dropped facts (no equal fact in the new screen):
D1 '9'*5000 shown on the pages (AC8: unreadable marker instead).
D2 'infinity' shown on the pages (AC8).
D3 the five kept view functions are callable (AC15, S22-Q1).
D4 echo of the request ID 'browser-context' in the refused page (P37, P83, P18).
D5 /in English/ link texts (P82).
D6 a promotion beside a damaged capture succeeds, and 'invalid_recent_x_time' (S22-G6, AC6: 409 monitoring_state_unreadable).
Observation for the owner: the new uncertainty text is narrower than the old sentence (report, Read this first, point 5).

Report: /Users/makinarocks/smi-b/.scratch/pilot-roadmap/implementor/S22-signoff-prep-report.md (test changes grouped by the 22 entries of the S22 contract table, S22-Q1 = entry 22).
Files modified: tests/test_s22_lost_checks.py (new), tests/client/investigation-lost-checks.mjs (new), .scratch/pilot-roadmap/implementor/S22-signoff-prep-report.md, .scratch/pilot-roadmap/implementor/S22-signoff-prep-evidence/ (build_manifest.py, make_approval.sh, synthetic_verify.sh, check_approvals.json, guard-head.log, guard-revoked.log, synthetic-verification.log, mutation-proof.log, pytest-summary.log). No product code, existing test, tool or protected file changed.
