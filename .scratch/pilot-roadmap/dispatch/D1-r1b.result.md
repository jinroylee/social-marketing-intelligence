DONE
BASE_B: 8a4b14f00c54aeea739bf6329ed7bf5bb1754e12
head: 8958496dd0863e65a32832ed5c90cdebd6d2c7b7
code head: 59c0d3a84d93cb570504b75f85a1b6423eea1411 (the test selection ran here; the later commit adds only the report and the summary)
branch: integration/pilot-roadmap-b (worktree clean, not pushed, coord not merged)
report: .scratch/pilot-roadmap/implementor/D1-r1-report.md (parts A and B)
summary: .scratch/pilot-roadmap/reviews/D1-r1-summary.md

## Outcome
AC3, AC4 and AC5 are implemented, with a test for each of the rows E23 to E37, E40 and E41. The failing tests have their own commits before the changes. Part A passed again on the integrated head. No open question.

## Counts
- Selection: 93 Python files and 33 Node files, 9 review paths, no HOLD. The tool selected 65 and 6 for part B; I added 55 suites after the caller review. The selection contains all of part A (61 and 5 files).
- Python (3.13.9): 4342 passed, 0 failed, 0 skipped. No lost database connection, no rerun.
- Node: 643 passed, 0 failed, 0 skipped.
- New tests of part B: 25 (12 Node, 13 Python).
- Total test time: 3995 s (Python 3874 s, Node 121 s as the sum of the file times).

## Coverage of the changed lines
- Part B: diff-cover against BASE_B has exit code 0, but it has no line to measure, because part B changes no Python product line. No tool measures the .mjs lines; the evidence for them is the 12 client tests.
- Part A: 100 % of 4 lines (76d25560 to head, cli.py and entrypoints.py), also with only the two test files of part A.

## Other checks
ruff, types, imports, check_docs and check_client passed. check_test_integrity --base BASE_B: exit code 0, no diagnostic. Not run: full pytest, recorder.

## Please note
- One edit is not in the plan of part A for part B: docs/evaluation.md told Python callers to call migrate() one time. AC5 does not permit this, so the sentence now says that a separate call is not necessary after smi-ingest migrate.
- The table "Documents" has no literal old text. The locations in the guide are equal to the contract base, but M2 changed the first paragraph of section 24. The sentence that D1 extends did not change.
- The suites of the known depth10000 failures, test_task_status and test_role_worktrees_round3 are deferred to the group record, so they did not run here. test_graph_pages ran and passed.

## Files modified since BASE_B
- .scratch/pilot-roadmap/implementor/D1-r1-report.md
- .scratch/pilot-roadmap/reviews/D1-r1-summary.md (new)
- docs/evaluation.md
- docs/local-review.md
- docs/tasks.md
- docs/user-guide.md
- src/smi_review/static/client/catalogs.mjs
- src/smi_review/static/client/discovery.mjs
- tests/client/d1-schedules.test.mjs (new)
- tests/test_d1_docs.py (new)
- tests/test_d1_walkthrough.py (new)
