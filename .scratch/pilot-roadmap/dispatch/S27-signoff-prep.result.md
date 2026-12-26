DONE

Ticket: S27-signoff-prep. Role: IMPLEMENTOR (Claude Code, claude-opus-5-6). Date: 2026-12-27.
Worktree: /Users/makinarocks/smi-h2/sources/implementor/e1d07b3f77a94d10a867417780809382/tree
Branch: integration/pilot-roadmap, clean, not pushed.

## Heads

- Head: c578994d97ed65d601ada3d1c3984df9dc36bdd5 (report and evidence, only .scratch)
- Sign-off head, on which all checks ran: 8ed964edc53d90d7df4d4a96a2ab99f8893c63af (new tests)
- Product code head: 5e247acb8df44552f84a45cead7dee205fdf4fc1. No file in src, tools or docs changed after it.
- Guard base: 4e1fd3027f19a5752535dc59ecb6999ec661068b

## Outcome

The approval request is ready for the human. I installed no approval, and I did not open or write the real trust store.

- Approval commit: 61295e05a57741958c9d6f404080e3454f164591 on the local branch approval/S27-signoff-2026-12-27. Its parent is the sign-off head. Not pushed.
- Manifest: tools/check_approvals.json in that commit, 29 paths
- Manifest SHA-256: 91083a94fb46f3fae3adfdfceb3db211c1bb842c6983b59777bf8417dcc513e6
- Git common directory: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.git
- Trust JSON:

{"approval_commit": "61295e05a57741958c9d6f404080e3454f164591", "manifest_sha256": "91083a94fb46f3fae3adfdfceb3db211c1bb842c6983b59777bf8417dcc513e6", "decision_id": "S27-signoff-2026-12-27"}

- Synthetic verification: exit 1 with 115 findings without the approval; exit 0 with it; exit 1 with the same 115 after the revoke.

## Checks

- Guard: 115 findings (56 assertion, 47 test, 11 protected, 1 parameter). No other rule or path.
- Record (exit 1 at the guard, expected without an approval): /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/8ed964edc53d-1798310450462163000-49f63befeab040dd9eedb98602eefad0.json
- ruff (src tests tools), mypy on the changed src and tools files, lint-imports, check_docs, check_client: passed.
- Full pytest run (one, serial): 9000 passed, 8 failed, 115 errors. NOT green. Run implementor-20261227035111-22782.
  - 7 failures are the known Python 3.14.9 failures.
  - The other failure (test_e12_e19) and all 115 errors have one message: the database port 6543 closed the connection.
  - I ran the eight affected files again at the same head. Seven files passed: 118 tests. test_discovery_rows.py gave 26 passed, 1 failed and 2 errors (test_e12_e19 and test_e18). These two tests then passed alone.
  - test_e12_e19 stays intermittent: two failures and one pass at this head.
  - No S27 test file has a failure or an error.
- Node stage: 870 passed, 0 failed, 0 cancelled, 0 skipped (36 files).

## Dropped facts

- D1: completed['supplementation']['resumable'] is False (tests/test_supplementation.py:333). A step of the plan has no member "resumable". It has the stop class response_unknown.

## Weakened old checks

Five old checks became weaker through the edits: L1 and L2 in tests/test_task_parity.py, L3 and L4 in tests/test_task_status.py, L5 in tests/client/tasks.test.mjs. New tests hold all five, and two more checks (K1, K2). Each has a mutation that makes it fail. They show no product defect.

## Texts of the ticket that name another ticket

I read tests/test_s22_* as the S27 test files, the base 1ca76ac7 of step 2 as 4e1fd302, "the 22 entries" as T1 to T16 and S27-D4, and 65f60f36 with 93 findings as 5e247acb with 115 findings. If one of these readings is wrong, tell me before the human approves.

## Files

- Report: .scratch/pilot-roadmap/implementor/S27-signoff-prep-report.md
- Evidence: .scratch/pilot-roadmap/implementor/S27-signoff-prep-evidence/ (11 files)
- New: tests/test_s27_signoff_checks.py (12 cases)
- Changed: tests/client/task-plan.test.mjs (one new test; S27 made this file)

Known issue F1 stays open.
