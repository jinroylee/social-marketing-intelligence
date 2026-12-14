# S14 sign-off pack (2026-12-14)
1. Result: CLOSED WITH KNOWN ISSUES. Two review rounds, full lane. Round 2 had only MINOR findings.
2. What S14 does: a marketer reviews a proposed scope on the A1 screen, approves that exact revision, and follows one task. The assistant gets listed tools. It cannot approve, and it cannot act without a saved human approval. The old proposal and journey form pages are retired. No database schema change.
3. Code head e85f2c8 (coordination branch 78d6022). Product diff from 7cc96c9: 29 src and docs files (+3,035/-313); 27 test files.
4. Tests: full serial Python run 6,439 passed, 0 failed (run implementor-20261214180643-84648, head 813f157). Node 160 of 160. ruff, lint-imports, check_docs, check_client pass. After that run, only test files changed: the four touched Python files 105 passed, Node 161 of 161. mypy is clean on the 11 source files that S14 changed. mypy on the whole tree fails (93 errors), and it also fails on main (132 errors). Holdout tests: 811 passed at gate 3; no holdout re-run after the review corrections.
5. Findings: 16 (round 1: 11, with 4 MAJOR, all corrected; one of them was a product decision of the Answerer. Round 2: 5 MINOR). Open: 9 MINOR known issues (reviews/S14-known-issues.md). Two that a user can see: after a reload, an interrupted journey save cannot be resumed, and "send again" creates a second journey (PC-F1); the answer link of a synthetic journey gives an error page (PC-F3).
6. Extra check before this pack: a focused Validator check of parity, secrecy and test diffs found no MAJOR or BLOCKER issue.
7. Sign-off reasons: 7 protected AGENTS.md/CLAUDE.md items; edits of 12 existing test files; new public API reads and commands; a new agent tool adapter; retired form routes; more than 2,000 changed lines.
8. Existing-test edits. You approved S14-Q5 (2026-12-12), Q5b and Q5c (2026-12-13).
   The coordinator decided these under your instruction of 2026-12-13; you did not approve them before:
   - Q6: tests/test_task_callers.py:569 excludes one tools file from the grep; tests/test_task_reads_http.py:485-487 counts 5 callers, not 4.
   - Q7: tests/test_tasks.py:476 expects `enrichment_proposal_not_found`, not `proposal_approval_required` (an error code changes).
   - Q8b: tests/test_campaign_coverage.py:285, the same code change; a new test keeps the old refusal for a real proposal without approval.
   - Two sign-off preparations made weak edited assertions stronger, inside the approved ranges (implementor/S14-signoff-prep-report.md and S14-signoff-prep2-report.md).
   Two tests changed on purpose with the design: a retry of "submit" now uses a new request ID, and the original ID is checked in the saved approval (test_tasks and test_assistant_enrichment).
9. Approval request: branch approval/S14-signoff-2026-12-14b, commit 9c395be (only tools/check_approvals.json). The older branch without "b" is replaced; do not use it.
10. Manifest SHA-256 f2219d3863de748b4f762b6e82cf76ea9c2c7aab0bf76ac70ab07e0bc045e198 (the coordinator checked it against the Git object). 19 paths: 7 PROTECTED_CHANGE; 26 TEST_CHANGE, 70 ASSERTION_CHANGE, 1 PARAMETER_CHANGE, 2 EXCEPTION_GUARD_CHANGE lines in the 12 test files. The guard reports no other rule.
11. Synthetic guard check: exit 1 without the approval, 0 with it, 1 after revocation.
12. To install on your "approved" (the coordinator adds it, backup first) into .git/h1-trust/context.json "approvals":
{"approval_commit": "9c395bee6e90f04053d8cc8fea33381291ce24b8", "manifest_sha256": "f2219d3863de748b4f762b6e82cf76ea9c2c7aab0bf76ac70ab07e0bc045e198", "decision_id": "S14-signoff-2026-12-14"}
13. After the install: the Implementor runs the green record (--label S14-final). A passing record closes S14 without a second question.
14. Process notes: the Codex review lead hit the OpenAI content notice in rounds 1 and 2 (Claude voted instead). The preflight tool needed a fix to read the new Codex status screen. The contract's list of test edits was too short and was extended five times.
