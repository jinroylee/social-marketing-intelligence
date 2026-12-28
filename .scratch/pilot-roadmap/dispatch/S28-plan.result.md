DONE
role: implementor
generation: not given in ticket (worktree directory e1d07b3f77a94d10a867417780809382)
dispatch_id: not given in ticket (S28-plan)

Goal: the plan for one Bright Data detail step (profile metrics or post history) in the acquisition plan.

- Contract: .scratch/pilot-roadmap/contracts/S28-contract.md
- Plan notes: .scratch/pilot-roadmap/implementor/S28-plan-notes.md
- Counts: 17 ACs, 110 edge rows, 15 questions, 6 provisional premises (P1 to P6)
- Lane: full
- Head SHA: 5ded9548b3c278b7f30e8b9a95f6d7582ab0b017
- SPEC CONFLICT: none found

Questions (the contract holds the recommended option of each; none has a decision):
- S28-Q1 Step position and parent scope. Recommended: one detail step in position 2, one kind for each task.
- S28-Q2 Capability entry and digest. Recommended: a new entry brightdata-tiktok-detail; the 11 digests stay.
- S28-Q3 Field set (provisional). Recommended: 4 profile metrics; post identity, author, address, time and 5 counts.
- S28-Q4 Subject identity. Recommended: the exact approved native ID is necessary on each post.
- S28-Q5 Capture time. Recommended: unknown; the retrieval time is in the coverage.
- S28-Q6 Post history window. Recommended: the returned posts, with no filter by the broad window.
- S28-Q7 Bounds and charge. Recommended: one unit for each requested record, 10 at most.
- S28-Q8 HTTP 202. Recommended: stop, no poll.
- S28-Q9 Match with retained support. Recommended: one observed metric of the kind stops the step; no refresh.
- S28-Q10 Runtime permission. Recommended: the installed permission of brightdata_profile.
- S28-Q11 Policy shape. Recommended: the same six keys, two more field values.
- S28-Q12 Storage and version. Recommended: one nullable column; broad-detail-plan-v1 stays.
- S28-Q13 Partial response. Recommended: map the valid rows and give the other rows a reason.
- S28-Q14 Existing tests and protected files. 7 test entries (T1 to T7) and 7 AGENTS.md files need the approval of the product owner.
- S28-Q15 A1 card and proposal form. Recommended: catalog texts for the policy field and route.

S28 adds no route, screen, table, client reducer or configuration key, and it retires no page, route or form. Parity rows are not mandatory.

Files modified: the two files above (committed, not pushed). A short copy of the plan for the sidebar is in /Users/makinarocks/.claude/plans/a31fdf18-240d-4b0a-b62e-1b96a0ef78db-drafts/plan-for-review.md (a hook asked for it).

Checks: tools/check_docs.py passed. No test ran. The list of tests that change comes from a search and from reading, not from a run.
Not done: I did not read the full S18 and S20 contracts again; the plan notes state this limit.
