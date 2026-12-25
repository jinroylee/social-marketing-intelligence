DONE
Head: 65f60f369d5c0f57555bc8f68e8e3cf04aedcea4 (branch integration/pilot-roadmap-b, worktree /Users/makinarocks/smi-b; not pushed, not merged, no rebase onto coord/pilot-roadmap)
Report: .scratch/pilot-roadmap/implementor/S22-r1corr-report.md
Summary: .scratch/pilot-roadmap/reviews/S22-r1corr-summary.md

Findings (failing-test commit, then fix commit):
- C2: a2b6406c, 323c5858. window_damaged checks that each policy reference is text before it builds the set. {} / [] / {"a":1} / ["x"] now give a damaged window (IR1 200, IR2 unreadable with no flag, IC1 and IC2 409). Before: 12 failed. Instances: 8 places checked, 1 fixed; the new C3 helper also filters to text references.
- C1: 38918fb8, 8652463a. _knowledge, _lost_member and _published catch psycopg.DataError only (not psycopg.Error) inside their savepoints. 7 KB time columns × infinity and year 10000, metric_observations.measured_at included: IR2 unreadable then shown after repair; withheld beside a revoked member; IC2 409 with no row. Before: 27 failed.
- D2: 92ac4ab9, 955442f5. save() runs KnowledgeQueries.search in a savepoint. A decode error or DataError gives StateUnreadable (409, no row); EvidenceError refusals keep their codes. Before: 3 failed.
- C3: edd613d5, 84be44d1. For a damaged alert, _alert_lost(moment, alert) uses a readable loss in an alert window: a body removed with a stored reason, or a readable policy that denies process, display or retain. That gives withheld and stores the flag. Damage alone stays unreadable with no flag (S22-R1D1). Before: 4 failed; the controls passed.
- C4: e6abac4d, 8d5308f2. Two sentences in docs/local-review.md now name the command and selection state, the applied answers in memory, their removal, and no browser storage. Before: 1 failed.

Checks (at 8d5308f2, through dbtest_lock --env-db H2_IMPLEMENTOR2_DB):
- pytest tests/test_s22_*.py (14 files, all touched test files included): 373 passed, 0 failed, 0 errors (200.19 s)
- node --test tests/client/investigation*.test.mjs: 125 pass, 0 fail
- ruff check on the 9 changed .py files: passed. mypy on the 3 changed src files: no issues
- tools/check_docs.py: passed
- check_client.mjs: not run (no catalog changed). Full suite: not run (per the ticket)
- Recorder (--label S22-r1corr): CHECK_FAILED at the guard, as the ticket expects. 93 diagnostics: 55 ASSERTION / 32 TEST / 5 PROTECTED / 1 EXCEPTION_GUARD. All are S22 entries (the 16 contract-table test files plus 5 AGENTS.md files). The one diagnostic not in the S22-r1 record is src/smi_knowledge/queries/AGENTS.md, from S22-gf1b; this round did not change it. Record: harness/check-records/8d5308f21d56-1798236887880447000-9c49182ab2ba4c7fa97ba2d8ffdc9039.json

Files modified: src/smi_monitoring/recent/documents.py, src/smi_monitoring/context/store.py, src/smi_monitoring/promotion/store.py, src/smi_monitoring/context/AGENTS.md, docs/monitoring.md, docs/local-review.md, tests/s22_support.py, tests/test_s22_owners.py, tests/test_s22_commands.py, tests/test_s22_reads.py, tests/test_s22_lost_support.py, tests/test_s22_docs.py, plus the report and the summary.
Counts: 47 new test cases from 9 new test functions in 5 test files, plus 2 helper functions and 2 tables in tests/s22_support.py. Contract-table existing-test entries unchanged; no other existing test edited; no S30 file touched; queries/store.py untouched.
