# S10 sign-off pack (2026-11-27)
1. Result: CLOSED WITH KNOWN ISSUES (v2.1 4.4). 3 review rounds, full lane. After round 3 only MINOR findings are open; no MAJOR or BLOCKER is open.
2. Code head a7c72cd (integration 829634d, coord f795490). Product diff from 8761748: 49 files, +4216/-98 (src+docs +1818/-97).
3. Sign-off reasons: protected files (7 AGENTS.md), 1 approved existing-test edit, new DDL (table review_locale_preferences), new public API routes, more than 2,000 changed lines.
4. Full serial suite at a7c72cd: 4791 passed, 0 failed (61 min). Holdout tests at the final head: Python 800/800, Node 30/30.
5. Check record (S10-r2-fix): valid; the only diagnostics are the 9 that this approval covers.
6. Findings: 26 raised, 24 accepted. MAJOR ×2 corrected: R1-C1 and R2-C1 (date of each shown post; the series rule changed the method to one subject-date rule).
7. Known issues: 10 MINOR (R2-C2..C8, R3-C1..C3), each with a correction instruction: reviews/S10-known-issues.md. Plan-time limits: G2, M1, G16, G18.
8. Answerer decisions (Opus): R1-C2, R1-C4, R2-Q1, R3-Q1 (a stored date text is shown in full); plan and gate cards.
9. Approval request: branch approval/S10-signoff-2026-11-27, commit bc6c267 (only tools/check_approvals.json, parent 734054b).
10. Manifest SHA-256 3e06a8545c2c96443d51b8ad8306c3b899bd77a04bc68912bbb12e45499d6f11. The coordinator checked all 8 path entries (modes and SHA-256) against the git objects.
11. Covered: PROTECTED_CHANGE on src/smi_campaigns, smi_ingestion/evidence_sets, smi_ingestion/support, smi_knowledge, smi_review, smi_review/api, smi_review/static/client AGENTS.md; tests/test_review.py TEST_CHANGE :384 and ASSERTION_CHANGE :394.
12. Synthetic guard check (Implementor): exit 1 without the approval, 0 with it, 1 after revocation.
13. To install: add this object to "approvals" in /Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json and keep the existing entries:
14. {"approval_commit": "bc6c267782dec20f7acb862d983fee295df92250", "manifest_sha256": "3e06a8545c2c96443d51b8ad8306c3b899bd77a04bc68912bbb12e45499d6f11", "decision_id": "S10-signoff-2026-11-27"}
15. After you install it, the Implementor runs the green record (--label S10-final). Your "approved" then closes S10.
16. Incidents: reboot, Fable 5-hour and weekly limits (about 18 h quota wait), review reader drift (restored with your approval), Implementor stopped on a limit screen.
17. Close artifacts: ledger (26 findings, 8 incidents), metrics rows, S10-deltas merged into playbooks, catalog C3.7, C5.5, new C8, backlog lines, 1 protected-change request.
18. Next: H4 (Hypothesis strategies). Its plan phase may overlap this sign-off wait (v2.1 section 6). H6 is not started.
