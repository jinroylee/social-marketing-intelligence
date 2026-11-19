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

## H2 acceptance review round H2-accept-r1 (review head `415e1c0`)

Votes: `reviews/H2-accept-r1/tally.txt` (if present) and the vote files in that directory; decisions: `answers/H2-accept-decisions.md`, section "C1-C3 (H2-accept-r1)".

| ID | Severity | Tag | Known issue |
| --- | --- | --- | --- |
| H2-AR1-C1 | MINOR | environment-inheritance | Managed execution removes only VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT and the PATH entry of the inherited environment. Other inherited uv or tooling variables (for example UV_FROZEN, UV_NO_PROJECT, UV_PYTHON_PREFERENCE, UV_NO_DEV, UV_CONFIG_FILE, RUST_LOG) reach managed children and can add output before the runner's first frame or fail the run. The operator starts managed tools from a shell that sets none of them (constraint 41, R141). Failure is closed: invalid evidence, a failed child or a `dependency_setup` refusal. |
| H2-AR1-C3 | MINOR | text-unicode | Provisioned acceptance is supported for an ASCII layout path. With a non-ASCII layout path the overlap witness (`role_pytest` over `ps` output in the C locale) can fail to match and acceptance stays incomplete and nonzero (constraint 42, R141). Lifecycle commands keep their non-ASCII support (R14). |

Candidate H2-AR1-C2 (PATH) was accepted as finding H2-A8 and corrected; it is not a known issue.
