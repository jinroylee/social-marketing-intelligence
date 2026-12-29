DONE
role: implementor
generation: e1d07b3f77a94d10a867417780809382
dispatch_id: S28-gapmerge

Head SHA: 8cacd7d4bfa4331551b55ff473bbdcf80806ac1b (branch integration/pilot-roadmap, not pushed, no merge of coord/pilot-roadmap)

Outcome: the S28 contract holds the decisions S28-Q1 to Q15 and S28-G-Q1 to G-Q13. Each of G1 to G41 has an edge-case row that names it. The 14 criteria that were not testable have literal values. The 12 conflicts are resolved. No product code, test or tools/ file changed in the worktree.

Report path: .scratch/pilot-roadmap/implementor/S28-plan-notes.md, section "Gap merge"
Contract: .scratch/pilot-roadmap/contracts/S28-contract.md

Counts:
- Acceptance criteria: 17
- Edge-case rows: 134 (110 before; 24 new, E180 to E203)
- Listed existing-test edits: 12 (T1 to T12), and the 7 AGENTS.md files of AC16

Files modified (one chore(scratch) commit):
- .scratch/pilot-roadmap/contracts/S28-contract.md
- .scratch/pilot-roadmap/implementor/S28-plan-notes.md
- .scratch/pilot-roadmap/reviews/S28-constraints.md, .scratch/pilot-roadmap/reviews/S28-contract-gaps.md (copied from coord)
- .scratch/pilot-roadmap/answers/S28-gate-a-ans-decisions.md, .scratch/pilot-roadmap/answers/S28-gate-b-ans-decisions.md (copied from coord)

Checks:
- tools/check_docs.py passes. A script confirmed the row format, the row references, a row for each criterion and a row for each gap.
- To test the list of existing-test edits, I changed a throwaway copy in the session scratchpad and ran tests that need no database. This code is not in the branch. Client: 48 of 48 files pass with no change; 3 fail with the change, and all 3 are listed. Python: 42 files that read the changed values; the 7 failures are in T1, T2, T4, T7 and in the documentation table that AC16 changes.
- Not run: tests that use the database, and the other Python files. T3, T9, T10 and T11 come from git grep and from reading the tests.

Points for the coordinator:
1. T12 (tests/client/tasks.test.mjs, one word in the CODE_WORDS exemption list) and T9 (tests/test_s27_signoff_checks.py, an exact member set) are not in S28-G-Q12. T12 exempts the word "caption" in one test. The new row E203 checks this word exactly.
2. TR2 and T1 get a second new step key, earlier_unknown. It is a derived count that shows an earlier unknown detail result (S28-G-Q7). A person sees it only in the plan after the approval (S28-G-Q13).
3. profile_metrics gives field_observed for each of the four counts, but only the follower count is a match (S28-Q9). A response with no follower count can thus be paid for again. No constraint changes this rule for the profile kind. The contract keeps it and names it as a limit for the sign-off.
4. A build before S28 cannot migrate a database that has a detail cost binding (G24). The documents must state it.

Question: none.
