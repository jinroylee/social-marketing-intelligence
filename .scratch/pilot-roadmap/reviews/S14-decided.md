# S14 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S14-Q1 to Q8, G1 to G8, D1, D2 and L: reviews/S14-constraints.md (binding).
- The owner approved the existing-test edits that the contract Risk flags list (S14-Q5, Q5b, Q5c). The coordinator approved, under the owner's delegation, tests/test_task_callers.py:569, tests/test_task_reads_http.py:485-487 and tests/test_tasks.py:476. The owner decides all of them again at sign-off.

## Known limits
- The agent tools are not composed in `ReviewApp` and have no HTTP or MCP transport (S14-Q1). Trusted host code builds `AgentTools` and `ToolContext`.
- AR3 `limit` outside 1 to 100 gives the owner code `invalid_enrichment_journey_limit`.
- `AssistantEnrichment.find_journey` returns None when the journey table does not exist (a database with only the task owner migrated).
- `research_reads.py` holds two route codes as literals, so that the capability consumer imports no adapter module; a test keeps them equal to the adapter constants.
- The human browser checklist is not executed (S25 and S35).

## Expected guard result (not findings)
- PROTECTED_CHANGE for the changed AGENTS.md files and the new tools AGENTS.md/CLAUDE.md pair.
- TEST_CHANGE, ASSERTION_CHANGE and one PARAMETER_CHANGE on the approved lines of existing test files.
- `check.py --static` stops at the guard.

## Test evidence
- Check record (staged): commit ac3be4b, exit 1 at the guard, `valid` true, test stages not run.
- Full suite (staged log): one managed run at f13f6bb, 6390 passed and 3 failed. The 3 failures are fixed (e0aea81, ac3be4b); a targeted run of 95 tests passed. Node: 155 passed.
- After that run, two corrections changed product code (src/smi_tasks, src/smi_review/research_reads.py, docs). Each has focused test runs; no full run at the review head yet.

## Round 1 (reviews/S14-r1/)
- All 11 findings (C1 to C11) were accepted and corrected (reviews/S14-r1/accepted.md). Answerer rule S14-R1-C5: an exact system gap template purpose shows as localized gap text; every other purpose shows unchanged.
- Recorded, not fixed (outside S14): the S12 R5 `_own_request` preflight has the same two-campaign race that C1 had in the tool.
- Owner-delegated edits of existing tests in round 1: tests/test_campaign_coverage.py:285 (S14-Q8b), with a new test that keeps the approval-required check on a real proposal.

## Test evidence at the round 2 head (supersedes the list above)
- Check record S14-r1fix (staged): code head cf7247f, exit 1 at the guard, `valid` true, test stages not run. Diagnostics are only the expected ones, plus EXCEPTION_GUARD_CHANGE on an approved line.
- Full suite (staged log S14-full-suite.log): one managed run at e6ec91a, 6435 passed and 3 failed. The 3 failures are fixed (6f7cfac, cf7247f and a stale local cache). Targeted run at cf7247f: 957 passed, 0 failed, 47 files. Node: 160 of 160 pass.
