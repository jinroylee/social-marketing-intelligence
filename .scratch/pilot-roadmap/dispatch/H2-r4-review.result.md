DONE
Task: H2 review round 4 — hunt, merge and blind Claude votes (harness v2 section 4).
Head SHA: a5feafd (control checkout HEAD, branch integration/pilot-roadmap; reviewed product head a37308c, correction diff d5db56d..a37308c plus accepted classes across b662c7a..a37308c).
Outcome: succeeded.
Report path: .scratch/pilot-roadmap/reviews/H2-r4/candidates.md

Hunt: L1 3 findings, L2 2, L3 3, L4 `NO CANDIDATES`; merged into 6 candidates (C1–C6).
Candidates by tag/severity (proposed): 6 total, all MINOR, 0 MAJOR, 0 BLOCKER.
- C1 text-unicode/behaviour-change: `credential_token` Unicode `\w` lookbehind hides `password=` glued to a non-ASCII letter (round-3 regression; reproduced by lead).
- C2 behaviour-change/hostile-input: writer holdout-link check stats host paths; unrelated tracked links refuse create/refresh/status (EACCES/ELOOP/ENAMETOOLONG; NUL raises ValueError).
- C3 spec-intent/composition-order: CLI loads layout before argument validation; invalid input exits 1 when layout is missing.
- C4 spec-intent/hostile-input: `..` after a host symlink collapsed lexically in writer holdout-link check (variant of decided H2-R3-C1).
- C5 behaviour-change: `status` reports `drift` for a ready reader during `refresh` (round-3 regression).
- C6 behaviour-change: pre-child run-output `mkdir` failure drops the observed `lock_probe` receipt.
PRE-EXISTING count: 0. `tools/role_worktrees/` does not exist at b662c7a (25 new files in the ticket diff), so no candidate can be present at the baseline; C6's receipt loss predates round 3 (also at d5db56d) and is noted.
Decided-list handling: no candidate dropped; each has new evidence stated in candidates.md (C4 and C5 are variants of decided H2-R3-C1 and H2-R3-C5 respectively).

claude-votes written: .scratch/pilot-roadmap/reviews/H2-r4/claude-votes.md (12 votes, 2 per candidate, all with own reproduction). C1, C2, C4, C5, C6: REAL/REAL, MINOR. C3: split — claude-1 PRODUCT DECISION (contract sets no precedence between argument error and unavailable layout), claude-2 REAL, both MINOR.

Files modified (all under .scratch/pilot-roadmap/reviews/H2-r4/, untracked, not committed): candidates.md, claude-votes.md, hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md; plus this file. No other repository file changed; all temporary detached worktrees were removed (`git worktree list` shows only the main checkout). No database connection, no live provider call, full suite not rerun.
