DONE
head: 769909d8a1677194ab34a204585abc01ba13edc9
base: b2beb1b22880b5750b5e3f74287bfe45e8859b11
branch: integration/pilot-roadmap-b (worktree clean, not pushed)
report: .scratch/pilot-roadmap/implementor/M2-r1-report.md (section "Part B", with the GROUP-1 test list for parts A and B)

## Outcome
Part B is complete. Readiness shows the resolved model and endpoint, the client has the EN and KO texts, the six shared documents describe the variables, and the allowlist follows M2-C6.
Rows done: E38 to E41, E44, E54, E55, E58 to E62, E70, the readiness part of E33 and E34, E63 again, and T1.

## Test counts
- Python test list, 222 files, first run: 6772 passed, 5 failed, 228 errors. After the repeats, 3 known failures stay.
- Document, registry, guard and static-tool tests again after the allowlist commit: 2430 passed, 1 failed. That test (test_e31) passed after I removed the cause, a folder that my own test run had made in the worktree.
- M2 tests with test_pilot_configuration.py: 486 passed.
- Node: 50 files, 1141 passed, 0 failed.
- Changed-line coverage: part B 100 % of 41 lines. Part A 98 % of 162 lines, a lower limit, because 18 tests of that run had a database connection error.
- Static check: exit 1 at the guard, only for the three approved files below. The later stages, run one by one, passed.
- Not run: recorder, full pytest.

## Failures and their causes
- **Open, known:** tests/test_source_selection_gatefix2.py, test_gf7_... [depth10000-policy_digest], [depth10000-ranked], [depth10000-omitted]. They fail also at b2beb1b2 and at 5510b8e7. M2 changes no file of smi_tasks. The S24 results name them.
- 228 errors and 2 failures in 7 files: the shared test database closed the connection. Each file passed alone later. Two of them needed a second repeat.

## Protected files that changed
- src/smi_review/configuration/AGENTS.md (M2-C4)
- tests/test_s22_docs.py (T1 only)
- tools/docs_freshness_allowlist.toml (M2-C6: one item removed, none added)
- Part A, already merged: src/smi_campaigns/responses/AGENTS.md (M2-C4), .env.example (M2-C3)

## For the coordinator
- The message of commit 8bc0d232 says M2-C5, the first number of the allowlist decision. 4b8d30f1 corrects the contract. I did not rewrite the history.
- An acceptance test that expects the three allowlist items of the old contract text would fail now.
- mypy gives 9 errors in two test files of part A (tests/m2_support.py 8, tests/test_m2_configuration.py 1). The types stage does not read test files. I did not change them, because they exist at the ticket base.

## Files modified since the base
- .scratch/pilot-roadmap/contracts/M2-contract.md
- .scratch/pilot-roadmap/implementor/M2-r1-report.md
- docs/architecture.md
- docs/costs.md
- docs/development.md
- docs/local-review.md
- docs/source-integrations.md
- docs/user-guide.md
- src/smi_review/configuration/AGENTS.md
- src/smi_review/configuration/credentials.py
- src/smi_review/configuration/readiness.py
- src/smi_review/static/client/catalogs.mjs
- src/smi_review/static/client/monitoring-display.mjs
- tests/client/m2-model.test.mjs
- tests/test_m2_client_reads.py
- tests/test_m2_documents.py
- tests/test_m2_readiness.py
- tests/test_s22_docs.py
- tools/docs_freshness_allowlist.toml
