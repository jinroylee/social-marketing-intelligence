# S28 decided points, known limits and expected checks (do not re-report)

Ticket base and guard base `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`. Code head and review head `79efeaa4abb02918c4c833222b350d8b3adf5592`. The branch head `f42747ad` adds only scratch files to it. Branch `integration/pilot-roadmap`.

## Decisions (they bind; text in S28-constraints.md)

S28-Q1 to Q15 (plan gate) and S28-G-Q1 to G-Q15 (gap decisions). Where a gap decision says AMENDED or "replaces", the later text binds.

- S28-Q14, G-Q12, G-Q14, G-Q15: the contract lists the edits T1 to T13 of existing tests and the `AGENTS.md` edits. The product owner approves each line at sign-off. `tools/`, `conftest.py`, `pyproject.toml` and CI do not change. Judge if an edit makes a check weaker.
- S28-D1: the lines of a step on T1 keep the installed order (`purpose` after `namespace`); the new members come directly after `source_outcome`.
- S28-D2: `fetch_detail` has the optional keyword `names` for the names of the approved policy version.

## Holdout gate (facts only)

Hidden acceptance tests ran before this review. Do not look for them. This file gives no count and no content.

## Known limits and not findings

- The match rule of `profile_metrics` accepts only the follower count. A later task can pay again for a response with no follower count (S28-Q9).
- After the first cost binding of `brightdata-tiktok-detail`, the migration of a build before S28 stops at the CHECK of `cost_route_controls` and changes no row. The documents state it (G24).
- A person sees an earlier unknown detail result only in the plan after the approval, and not in the proposal (S28-G-Q7, G-Q13).
- A change of the configured detail policy stops each active live schedule at its next tick until a person activates it again (S28-G-Q11, G-Q13).
- The premises P1 to P4 of the contract are provisional until S05. No live probe exists. No test makes a live call.
- `bright_data.py` has four typing changes in installed code. The `types` stage checks a changed file as a whole.
- T1 shows the keys of a nested member (`estimate`, `bounds`, `avoidance`, `field_support`) as lines with no group title. This is the installed form.
- The recorder stops at the approval guard before sign-off. Expected: 7 `AGENTS.md` files and the test files of T1 to T13 only.
- Full Python run at the review head: 12,046 passed, 9 failed, 3 errors. Seven failures occur on Python 3.14 only (`test_graph_pages` 2, `test_task_status` 4, `test_role_worktrees_round3` 1). One failure came from a leftover `.hypothesis` directory in the tree. One failure and the 3 errors came with lost database connections (`test_s20_monitoring_reads`). The last two files passed in a second run.
- The test rule of the group S28, M2, L1 and D1: one full recorded check runs on the combined code before a ticket closes. The absence of a second full run is not a finding.
