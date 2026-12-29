# Test rule for the group S28, M2, L1 and D1

The product owner approved this pilot on 2026-12-29 (in the sidekick tab at about 14:05, and confirmed to the Orchestrator). It replaces the full Python run before handoff and the separate final record of each of these four tickets.

1. **For each ticket**: a written test list. It names the tests that run, the tests that wait for the group check, and the rule that each check protects. It has: the new tests; the installed tests that the changed files reach (importers, documents, registries, route sets, governed reads, copied module lists, client modules); each test that the contract names; the cross-module checks (`test_h3_registries`, `test_h3_docs_freshness`, the import and static checks, the route-set and count tests). When the effect of a change is not clear, the full suite runs.
2. The holdout gate, the review, the correction and the focused check do not change.
3. **For the group**: one full recorded check on the combined commit, before one of the four tickets closes. A new failure blocks closure. A database error needs a rerun. A known failure stays visible with its reason.
4. Each ticket keeps its own approvals and its own changed-line coverage of 90 %.
5. No test is deleted. No parallel Python run.

The full run of S28 that started at 11:11 finishes, because it was above 85 % at the approval. The sidekick (branch `harness/sidekick`) prepares the selection tool. The Orchestrator merges it when the owner names the commit.

## Selection tool (merged 2026-12-29 at 8ff71149; the owner said "yes")

- From the next dispatch of each of the four tickets, the writer obeys `harness/sidekick/PILOT.md`, "Implementor instructions": `pilot.py TICKET BASE` gives the minimum list, the writer adds the callers, and the changed-line coverage of the ticket is measured on this selection. A running dispatch does not change.
- `HOLD` from the tool means the normal full check. Nobody edits the tool to avoid a HOLD without the owner: the sidekick owns the tool.
- S28 at `79efeaa4`: 201 Python and 33 Node files. Its full run exists. The selection runs after the corrections, with the coverage.
- M2 with part B: HOLD, because M2 changes `tools/docs_freshness_allowlist.toml` (M2-C6). The tool accepts changes below `src/`, `docs/` and `tests/` and three named files only. Open: the owner asks the sidekick for a rule for this file, or M2 gets a full run.
- Group check: `uv run --locked python tools/check_record.py --base GROUP_BASE --label S28-M2-L1-D1-final` on the clean combined head. The group base is a commit before the four product changes.
