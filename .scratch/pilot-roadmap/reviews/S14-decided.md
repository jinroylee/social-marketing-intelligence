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
