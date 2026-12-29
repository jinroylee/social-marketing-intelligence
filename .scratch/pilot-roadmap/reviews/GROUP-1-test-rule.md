# Test rule for the group S28, M2, L1 and D1

The product owner approved this pilot on 2026-12-29 (in the sidekick tab at about 14:05, and confirmed to the Orchestrator). It replaces the full Python run before handoff and the separate final record of each of these four tickets.

1. **For each ticket**: a written test list. It names the tests that run, the tests that wait for the group check, and the rule that each check protects. It has: the new tests; the installed tests that the changed files reach (importers, documents, registries, route sets, governed reads, copied module lists, client modules); each test that the contract names; the cross-module checks (`test_h3_registries`, `test_h3_docs_freshness`, the import and static checks, the route-set and count tests). When the effect of a change is not clear, the full suite runs.
2. The holdout gate, the review, the correction and the focused check do not change.
3. **For the group**: one full recorded check on the combined commit, before one of the four tickets closes. A new failure blocks closure. A database error needs a rerun. A known failure stays visible with its reason.
4. Each ticket keeps its own approvals and its own changed-line coverage of 90 %.
5. No test is deleted. No parallel Python run.

The full run of S28 that started at 11:11 finishes, because it was above 85 % at the approval. The sidekick (branch `harness/sidekick`) prepares the selection tool. The Orchestrator merges it when the owner names the commit.
