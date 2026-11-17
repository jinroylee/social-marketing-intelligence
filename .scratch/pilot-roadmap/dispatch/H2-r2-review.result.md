DONE

# H2-r2-review result

- Head SHA reviewed: 688fe75 (control checkout at 83606af; product code last changed at f196ac0). Round 2 per harness v2 4.4; baseline b662c7a.
- Outcome: succeeded. Report path: `.scratch/pilot-roadmap/reviews/H2-r2/candidates.md`.
- Files written (all under `.scratch/pilot-roadmap/reviews/H2-r2/`): `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md`, `candidates.md`, `claude-votes.md`; plus this result file. No other repository file was modified. The control checkout is clean on `integration/pilot-roadmap`, with no leftover worktrees (`git worktree list` shows only the control checkout).

## Candidate counts
8 candidates: MAJOR 1, MINOR 7. PRE-EXISTING: 0 — every `tools/role_worktrees/*` file and the `lock_probe` doc text are new since b662c7a, so no candidate defect exists at the baseline. "Regression" is relative to 908266c.

| ID | Lens | Tag | Proposed | One-line claim |
|---|---|---|---|---|
| C1 | L1,L2,L3 | behaviour-change / hostile-input | MAJOR | `credential_token` accepts `host=… password=…` and other non-leading `password=`; 908266c refused them (AC13/R101) |
| C2 | L1 | spec-intent / test-gap | MINOR | run child/signal results still carry no `status` (decided C21, second half) |
| C3 | L1 | spec-intent | MINOR | writer accepts a tracked symlink to the external holdout path (AC8) |
| C4 | L3 | composition-order | MINOR | `refresh` of an absent role initialises/chmods the layout before refusing (same class as decided C8) |
| C5 | L2 | hostile-input | MINOR | non-UTF-8 tracked doc/file name: unclassified exception, cleanup skipped |
| C6 | L2 | hostile-input | MINOR | over-long path gives `invalid_input` with exit 1 |
| C7 | L2 | hostile-input | MINOR | vote-file exclusion still a finite basename list (decided C20, widened fix) |
| C8 | L4 | doc-drift | MINOR | `docs/development.md:333` over-states `lock_probe` retention for plain managed runs |

## Claude votes written (16 votes, 2 per candidate, blind)
`claude-votes.md` (final fenced jsonl block included). Tally:
- C1 REAL/REAL, MAJOR/MAJOR.
- C2 REAL/REAL, MINOR/MINOR.
- C3 REAL/REAL, MINOR/MINOR.
- C5 REAL/REAL, MINOR/MINOR (voters narrow it to the `signature()`/cleanup half; the doc-decode half is a diagnostic-quality gap).
- C4 NOT REAL / PRODUCT DECISION (R128 and constraint 28 name run and remove only).
- C6 PRODUCT DECISION / NOT REAL. claude-2 found contract row R10 (C3.4) covers a 4,097-character component ("exits 1 if unsupported"), with tests at `tests/test_role_worktrees.py:619` and `tests/test_role_worktrees_round1.py:318`. That contradicts the hunter's "no contract row" claim.
- C7 NOT REAL / PRODUCT DECISION (a pattern fix would exclude `reviews/neutral/vote-analysis-neutral.md`, which `tests/test_role_worktrees_round1.py:348-352` keeps available).
- C8 NOT REAL / REAL (split; wording only).

## Notes for the coordinator
- I re-ran the C1 probe myself at head: `'host=db user=u password=s3cret' False`, `'a=1&password=2' False`, `'password=x' True`. The 908266c line (`re.search(r'\bpassword\s*=',value,re.I)`, model.py:83) rejected all of them. All three C1 hunters and both voters reproduced it. The L2 hunter also lists missed spellings: `postgresql+pg8000://`, `postgresql+psycopg_async://`, `--passwd=`, `--pwd=`.
- C2, C7 touch decided entries H2-R1-C21 and H2-R1-C20. They are kept only on the stated new evidence: the correction is incomplete at head.
- Skip-list disclosure: hunter L1 ran one grep that touched `reviews/H2-r1/accepted.md` and read only matched lines about decided C1/C5/C6/C10. It used none for a finding.
- Guard diagnostics: only the expected PROTECTED_CHANGE on `tools/role_worktrees/AGENTS.md` and `CLAUDE.md` were cited. No other guard diagnostic was examined.
- No database test, live provider call, real holdout, real managed layout or `<git-common-dir>/h1-trust/` write was made by any agent. All temporary detached worktrees were removed.
