# D1 decided points, known limits and expected checks (do not re-report)

The product change is two ranges: `76d25560..c636a671` (part A: the setup and the command) and `d365b86c..HEAD` (part B: the screen and the documents). The base of part B holds S28, M2 and L1 with their corrections.

## Decisions (they bind; text in D1-constraints.md)

D1-Q1 to Q5, D1-G1 to G12, the readings, and the answers to the gapmerge questions.

- The guide, not a tool, gives the operator a result on each date (Q3). No date of the bundled corpus changes.
- The health panel keeps one block for each instance (Q5, G10).
- The simulated keyword route is off for the one invocation only (Q2). The check in `compose` stays.
- The three conversation reads keep `configuration_required` (Q1).

## Holdout gate (facts only)

Hidden acceptance tests ran before this review. Do not look for them. This file gives no count and no content.

## Known limits and not findings

- D1 has no approved edit of an existing test, an `AGENTS.md` file, SQL or another protected file. Such an edit IS a finding.
- The guard reports approved files of S28, M2 and L1 before sign-off. Only a D1 file is a finding.
- Known failures at the base: depth10000 in `test_source_selection_gatefix2` (3) and in `test_source_selection_tasks` test_r33 (1), and on Python 3.14 `test_graph_pages` (2), `test_task_status` (4), `test_role_worktrees_round3` (1).
- The shared test database drops connections. A lost connection is not evidence: run the command again.
- One full recorded check runs for the group S28, M2, L1 and D1 before a ticket closes. The absence of a full run for D1 is not a finding.
- Defects of S28, M2 or L1 code that D1 does not change are out of scope. The known issue S28-V1 is recorded.
- Other defects of the demo screens that the owner reported are for a later ticket.
