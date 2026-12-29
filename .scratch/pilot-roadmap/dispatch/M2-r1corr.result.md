DONE
head: f7cb5d21049a185b2da045de6157a028bb630f84
code head: 0adadb7701fbd47db657cb3ee432a388f0298123 (all checks ran here; the later commit adds only the report and the summary)
base: 769909d8a1677194ab34a204585abc01ba13edc9 (integrated ticket base: 44e2e8ace47a1a6329dff284669b6532d8428364)
branch: integration/pilot-roadmap-b (worktree clean, not pushed, coord not merged)
report: .scratch/pilot-roadmap/implementor/M2-r1corr-report.md
summary: .scratch/pilot-roadmap/reviews/M2-r1corr-summary.md

## Outcome
C1, C2 and C4 are corrected, each with its failing test commit first. C3: no change. M2-C7 and M2-C8 are in the contract.
- C1: `compose` reads each named variable one time. `readiness` uses the same one-time read.
- C2: the deadline limits each send and each receive. The seven instances are proved with TCP and with TLS on 127.0.0.1.
- C4: the six sentences of the Validator's table.

## Counts
- Selection: 263 Python files and 42 Node files (218 and 35 before the caller review), 97 review paths, no HOLD.
- Python, end result: 11052 tests, 11048 passed, 4 failed, 0 skipped.
  - First run: 9728 passed, 25 failed, 1320 errors. Second run of the 67 files with a failure or an error, each alone: 2352 passed, 4 failed, 0 errors.
- Node: 841 passed, 0 failed, 0 skipped.
- Changed-line coverage: 99.49 % of 584 lines against 44e2e8ac; 100 % of 36 lines against 769909d8.
- Total test time: Python 11398 s (8002 s first run, 3396 s second run), Node 539 s (sum of the file times).
- ruff, types, imports, check_docs and check_client passed. Not run: full pytest, recorder.
- check_test_integrity: exit code not zero, only for the expected files (M2-C4, C6, C7, T1 and the approved S28 files; the report names them).

## Needs your attention
- One failure is not on your list of known failures: tests/test_source_selection_tasks.py::test_r33_tampered_checkpoint_selection_reads_unreadable_and_resume_refuses[depth10000]. It is old. It fails with the same message at 44e2e8ac on Python 3.13.9, as do the 3 known depth10000 failures of test_source_selection_gatefix2. Please add it to the list.
- The shared PostgreSQL crashed one time, at 18:25:15 KST on 2026-12-29, and was ready again at 18:26:10. Its log says only "server process (PID 15518) exited with exit code 2". The cause and the client are not known. Other agents that tested at that time can have the same errors. Later parts also lost new connections, with no second crash in the log.

## Files modified since 769909d8
- .scratch/pilot-roadmap/contracts/M2-contract.md
- .scratch/pilot-roadmap/implementor/M2-r1corr-report.md (new)
- .scratch/pilot-roadmap/reviews/M2-r1corr-summary.md (new)
- docs/adr/0008-generated-criteria-preserve-human-constraints.md
- docs/costs.md
- docs/local-review.md
- docs/user-guide.md
- src/smi_campaigns/interpretation/AGENTS.md
- src/smi_campaigns/responses/__init__.py
- src/smi_campaigns/responses/http.py
- src/smi_review/configuration/composition.py
- src/smi_review/configuration/credentials.py
- src/smi_review/configuration/readiness.py
- tests/test_m2_configuration.py
- tests/test_m2_docs.py
- tests/test_m2_documents.py
- tests/test_m2_transport.py
