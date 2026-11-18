DONE

# H2 review round 5 — review lead result

- Head SHA: d4b7500d204d070d750d067fcde1029c35b06cdc (round-5 review head be6db2c; product code unchanged since 4b98607).
- Outcome: succeeded. Report path: `.scratch/pilot-roadmap/reviews/H2-r5/candidates.md`.
- Files written (all under `.scratch/pilot-roadmap/reviews/H2-r5/`, plus this file): `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md`, `candidates.md`, `claude-votes.md`. No other file was modified; `git status` shows only the untracked `reviews/H2-r5/` directory. No temporary worktree of mine remains (`git worktree list` shows only the control checkout).
- Hunt: 4 fresh subagents (L1–L4) in parallel produced 8 raw findings (L1: 1, L2: 3, L3: 2, L4: 2) -> merged into 6 candidates.
- Candidates by tag / proposed severity (all MINOR; 0 BLOCKER, 0 MAJOR):
  - C1 hostile-input/doc-drift — credential screen misses `password=` after an unbalanced `[` or stray `]` (L1-1, L3-2, L4-2)
  - C2 text-unicode — nested-bracket pytest IDs still refused (L2-3)
  - C3 registry-drift/doc-drift — `accept_role_worktrees.py` checks SHA syntax after layout load (L4-1)
  - C4 composition-order/behaviour-change — `Layout.status` open-then-lock race reports `active_or_stale` for a cleanly finished run (L3-1)
  - C5 hostile-input — quadratic writer holdout-link walk on long symlink targets (L2-1)
  - C6 hostile-input — quadratic durable-doc link regex (L2-2)
- PRE-EXISTING (present at b662c7a): 0. Every cited file is absent at b662c7a (the H2 feature is new in `b662c7a..be6db2c`). Five candidates were already present at the round-4 head a37308c in the sense hunters used; that is not the harness definition and is noted per candidate.
- Decided list: no candidate is a decided finding. C1, C2, C3, C6 are related to decided entries and kept with stated new evidence.
- Votes (2 independent Claude voters per candidate, all with own reproductions): C1 REAL/REAL MINOR; C2 REAL/REAL MINOR; C3 PRODUCT DECISION/NOT REAL; C4 REAL/REAL MINOR; C5 NOT REAL/NOT REAL; C6 NOT REAL/NOT REAL. Votes were taken blind; the lead made no severity or tally rulings beyond the merge.
- Notes for the coordinator: (1) the C2 voters point out that the candidate's citation "R16 / constraint 14" is wrong; only the `docs/development.md:326` sentence supports it. (2) C3 turns on whether R135 / constraint 35 cover the acceptance CLI or only `manage_role_worktrees.py`. (3) C5/C6 voters rely on REVIEW.md's "no stated budget" exclusion.
- Pending by contract and not treated as findings: coordinator activation, database provisioning, protected-file approval, the real two-reader acceptance run. PROTECTED_CHANGE on `tools/role_worktrees/AGENTS.md` / `CLAUDE.md` is expected; no hunter reported any other guard diagnostic.
- Worker_done body equivalent: 6 candidates (6 MINOR), 0 PRE-EXISTING, claude-votes written.
