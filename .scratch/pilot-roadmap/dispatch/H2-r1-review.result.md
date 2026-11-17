DONE
# H2 r1 review lead result

- Outcome: succeeded. Hunt, merge and blind Claude votes are complete.
- Review head: 908266c (product commit 058ea0e; control checkout HEAD d32da9c is scratch-only after it). Baseline b662c7a.
- Report path: `.scratch/pilot-roadmap/reviews/H2-r1/candidates.md`
- Files written (all under `.scratch/pilot-roadmap/reviews/H2-r1/`): `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md`, `candidates.md`, `claude-votes.md`; plus this result file. No other repository file was modified (`git status` shows only the untracked `reviews/H2-r1/` directory before this file). The L3 hunter ran `git checkout -q --detach` once in the control checkout by mistake and restored `integration/pilot-roadmap`; I confirmed the branch and a clean tree afterwards.

## Counts
Hunters: L1 9 findings, L2 10, L3 5, L4 6 (30 raw). Merged into **21 candidates** (C1–C21); none dropped (decided list is empty).

By proposed severity: BLOCKER 4 (C1–C4), MAJOR 7 (C5, C6, C7, C13, C14, C15, C17), MINOR 10 (C8–C12, C16, C18–C21).
By tag: spec-intent / behaviour-change C1, C2; test-gap / registry-drift C3; spec-intent / test-gap C4; spec-intent / doc-drift C5; composition-order C6, C7; behaviour-change C8; registry-drift C9, C21; doc-drift C10; test-gap C11; spec-intent C12; text-unicode / hostile-input C13, C16, C20; hostile-input C14, C15, C17, C18, C19.
**PRE-EXISTING: 1** (C5: `docs/adr/0024-governed-literal-retrieval.md:75` link into `implementor/`, present at b662c7a). All H2 tool and test code is new in the range (nothing under `tools/role_worktrees/` exists at b662c7a), so no other candidate is PRE-EXISTING; C1 and C2 are new-code defects triggered by baseline repository content (`.env.example`, `.claude/skills/frontend-design` symlink).

## Claude votes written (42 votes, 2 per candidate, all with own reproductions except C21/claude-2)
- Both REAL, BLOCKER: C1 (writer refused at the real tip because tracked `.env.example` matches the reader secret-name rule), C2 (reader refused: tracked symlink to an in-tree directory), C3 (19 new tests read `implementor/H2-integration-handoff.md`, absent in readers), C4 (`npm ci --userconfig=/dev/null --globalconfig=/dev/null` fails on npm 11.6.2, so no role can be created).
- Both REAL, MAJOR: C5 (ADR link makes every reader refuse; the refusal names no path), C6 (writer refresh fast-forwards and rewrites the record before the holdout check).
- Both REAL, MINOR (C14 split MINOR/MAJOR): C10, C11, C14, C16, C17, C18, C19, C20, C21.
- Both NOT REAL: C13 (doc-link regex mirrors `tools/check_docs.py`), C15 (operator-authored layout inputs).
- No agreement (PRODUCT DECISION or split with NOT REAL): C7 (PD, PD), C8 (PD, NOT REAL), C9 (NOT REAL, PD), C12 (PD, NOT REAL).
Voters downgraded C13, C15 and C17 from the proposed MAJOR and C7 from MAJOR to MINOR; C5 stays MAJOR (voters called it contract-consistent but blocking).

## Notes for the coordinator
- Hunters and voters followed the review rules (no real layout, no real database, no holdout directory, no `h1-trust` writes). No database tests were run by any subagent.
- `claude-votes.md`: the vote files for C9/claude-2 and C11/claude-1 had no jsonl line of their own; their lines in the final fenced block come from the voters' hand-back reports.
- The handoff names logs under `.scratch/pilot-roadmap/implementor/`, which REVIEW.md lists as a path to skip; hunters and voters did not open them.
