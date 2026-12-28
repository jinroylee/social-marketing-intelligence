DONE
role: implementor
generation: not given in ticket (worktree directory e1d07b3f77a94d10a867417780809382)
dispatch_id: not given in ticket (S29-r1corr)

- Head SHA: 801d207d86e06e274a53e3ef0e7d659f68bb6426 (report and summary). Code head: b6640b6efb437e55b7013f9e34ca0902ea38b85a. Branch integration/pilot-roadmap, worktree clean, not pushed.
- Outcome: C1, C2 and C3 are corrected, each with a failing-test commit first. No question.
- Commits (failing test, fix):
  - C1: 5569cd96319b659420556790a70296346288d960, 70abd77d04a49a292171b65cb39329113823d859
  - C2: fa5ca4b24781ab547dce9827aa854f7a9ad9c01f, 3b35a5ff0054b0cfc7c10e9b86289a6925731359
  - C3: 358f211af13d4078d8577540297e0da8dac9daaa, b6640b6efb437e55b7013f9e34ca0902ea38b85a
- Files modified: src/smi_review/static/client/inbox.mjs, src/smi_notifications/store.py, src/smi_notifications/contracts.py, docs/monitoring.md, tests/client/inbox-screen.test.mjs, tests/test_s29_commands.py, tests/test_s29_docs.py. No existing test line changed. New: the report and the summary.
- Class instances: C1 four paths (body and 404 of the receipt read and of the freshness read); C2 each leaf of the three receipts, status included; C3 the two sentences, no other in 219 Markdown files.
- Counts: Python 969 passed, 0 failed (the 13 S29 files 865; test_s22_docs, test_s24_docs, test_task_reads_http 104). Node, all 48 files: 1,103 passed, 0 failed. ruff, mypy (29 files), import contracts (12 kept), check_docs and check_client (5,024 keys) pass. No full pytest run.
- Lost database connections: two runs of the event files had failures and errors with the one cause "server closed the connection unexpectedly" (99 and 59); each test passed in a later run in smaller parts.
- Record (at the code head, base c9907d36, label S29-r1corr): /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/b6640b6efb43-1798448901552114000-452b2093993140e783f6feaae1eadc49.json, exit code 1 at the guard; 13 PROTECTED_CHANGE, 55 TEST_CHANGE, 75 ASSERTION_CHANGE, equal to the S29-gatefix lines; no other diagnostic.
- Observation, not changed: an older 404 can clear the list or the page /inbox/{id} until the next successful read, because the event itemsWithheld has no read number in the contract. It shows no old value.
- Report: .scratch/pilot-roadmap/implementor/S29-r1corr-report.md. Summary: .scratch/pilot-roadmap/reviews/S29-r1corr-summary.md (worktree).
