DONE
implementor2, worktree /Users/makinarocks/smi-b, branch integration/pilot-roadmap-b at 50b6bc651b2fc542a1318d4736c895b36fbc4b45 (clean, not pushed). At the start: git merge --ff-only coord/pilot-roadmap (ff9ed870 to c3785277, scratch files only); then the report commit.

- H: c9907d36323108068d39dfd58f07e2c929d9ffd3 (parent of approval commit 0b4bbb8b). Temporary worktree /private/tmp/claude-501/s24-final-wt at H, clean, parser from `npm ci --prefix tools --ignore-scripts`; removed after the reruns.
- Record (one attempt, no --rerun): /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/c9907d363231-1798432678578169000-8f8a18a018df40bf8d607a00a53c4d17.json
- Run ID c9907d363231-1798432678578169000-8f8a18a018df40bf8d607a00a53c4d17; 13:37:52 to 17:42:39 KST; duration_s 14679.6.
- Wrapper exit 1; record exit_code 1 (CHECK_FAILED); valid true; source_unchanged true; launch_error null; termination null; stages node and python completed.
- Guard: approval accepted, no diagnostic. ruff passed; mypy 16 files no issues; import contracts 11 kept 0 broken; docs passed; client catalogs 4668 keys, 1731 references.
- Node: 1047 tests, 1047 pass, 0 fail, 0 cancelled, 0 skipped.
- Python: 10490 passed, 10 failed, 170 errors, 0 skipped.
- Trust store: modification time 2026-12-28 13:36:42, 5584 bytes, unchanged from before the record to after the reruns (stat only). I need it no longer.

Failures: 176 different tests in 8 files; S24 changes none of these files.
- All 170 errors and 5 of the 10 failures are lost DB connections (port 6543, "server closed the connection unexpectedly"): test_research_r1, test_research_r1_display, test_research_reads, test_s27_plans, test_s27_reads, and test_discovery_rows::test_e12_e19.
- 4 failures are the known depth10000 tests (test_source_selection_gatefix2 gf7 x3, test_source_selection_tasks r33). They fail at the base b552ca93 too.
- 1 failure is test_discovery_rows::test_e70_dr3 (TypeError at line 470, the same as in the S23 final record). It passed in rerun round 3.

Reruns alone through the wrapper at H (one command at a time, 17:42 to 18:22 KST): 172 of the 176 tests passed alone in at least one rerun (checked by a script). The 4 others are exactly the depth10000 tests.
- Round 1: test_research_r1_display 2 passed; test_research_reads 20 passed; test_s27_plans 93 passed; test_s27_reads 179 passed; gatefix2 3 failed (depth10000), 111 passed; selection_tasks 1 failed (depth10000), 96 passed; test_research_r1 28 errors (lost connections); test_discovery_rows 1 failed, 22 passed, 6 errors (lost connections).
- Round 2: test_research_r1 28 passed; test_discovery_rows the same as round 1.
- Round 3: test_discovery_rows without test_e12_e19: 27 passed; test_e12_e19 alone: 1 failed, 1 error (lost connections).
- Round 4: test_e12_e19 alone: 1 passed (538 s).
Note: test_e12_e19 lost the connection in the record and in 3 rerun rounds before it passed. It also passed in the sign-off prep rerun on the same commit. The cause of the lost connections is not proven.

Report: .scratch/pilot-roadmap/implementor/S24-final-record-report.md (commit 50b6bc65). Files modified: that report only. No product code, test, doc, tool or protected file changed.
