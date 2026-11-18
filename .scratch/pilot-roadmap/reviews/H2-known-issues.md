# H2 — known issues at review closure (product-owner decision, 2026-11-18)

H2 used all 5 review rounds. After round 5 the ticket was NEEDS ATTENTION with four accepted MINOR findings open; the product owner decided to close the review loop and record them here without correction. H2 is **not PASS**: the H2 close also still needs coordinator activation, the three operator databases, the real overlapping two-reader acceptance run and the product owner's protected-change and close sign-off.

Review head `be6db2c` (product code last changed at `4b98607`). Votes: `reviews/H2-r5/tally.txt`. Each finding's reproduction is in `reviews/H2-r5/candidates.md`; its correction instruction (for a later ticket) is in `reviews/H2-r5/validator-vote.md` and, for C3, `answers/H2-r5-decisions.md` (R137, constraint 37).

| ID | Severity | Tag | Known issue |
| --- | --- | --- | --- |
| H2-R5-C1 | MINOR | hostile-input | The credential screen (`tools/role_worktrees/model.py:114-115`, `credential_token`) lets `password=` through when it follows an unbalanced `[` or a stray `]`, at the run-token, absolute-path and input-path boundaries. |
| H2-R5-C2 | MINOR | text-unicode | Pytest IDs with nested brackets followed by a separator and `password=` are still refused: the bracket-span strip is single-pass (`model.py:114`). |
| H2-R5-C3 | MINOR | registry-drift | `tools/accept_role_worktrees.py` loads the layout before checking `--base`/`--sha` syntax (`tools/role_worktrees/acceptance.py:93-99`), so a malformed revision exits 1 when the layout is missing. R137 / constraint 37 state the intended order; not implemented. |
| H2-R5-C4 | MINOR | composition-order | `Layout.status` can report `active_or_stale` for a run that completed cleanly: open-then-lock race on `active.json` (`tools/role_worktrees/layout.py:115-123` with `execution.py:106-125`). |

Closed without a known issue: H2-R5-C5 and H2-R5-C6 (rejected, 3 NOT REAL each; no stated time budget).

Process note: accepted findings were open after round 3, but no Implementor step-back note was requested before round 4 as harness v2 4.4 requires. Recorded in the ledger as a process deviation.
