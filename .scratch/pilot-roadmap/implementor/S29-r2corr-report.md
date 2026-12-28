# S29-r2corr — implementor report

Ticket: `tools/tickets/S29-r2corr.txt`. The goal is to correct S29-R1K-1 and S29-R1K-2 in `reread` of `src/smi_review/static/client/inbox.mjs`, each with a failing test first. The code head is `d5fb019d3d7a56031ae03653c9a58edddf576cf3`. The commit of this report and of the summary follows it. Nothing is pushed.

## Commits

| ID | Failing test | Fix |
|---|---|---|
| S29-R1K-1 | `dbd3b630e0544f24089cbe973d0785ff94a55c46` | `0d7bf89f1e1041025ef4b8e3d8a62cdb3a88ceba` |
| S29-R1K-2 | `ef098637c2917587cb65950c6bd339bfb4916468` | `d5fb019d3d7a56031ae03653c9a58edddf576cf3` |

I amended the last fix commit one time while it was local: a mutation showed that one argument had no effect, and I removed it.

## S29-R1K-1 — an ignored older answer clears newer values

Cause: `reread` gave the envelope of each answer to `shorten`, also when `take` ignored the body.

Correction: `reread` has the new parameter `newest`, which is rule R1 for the read. When it is false, `reread` uses neither the body nor the envelope. The rule reads the public state of the reducer (`last_items_read`, `last_channel_read`, `floor`) or, for the inspector, `applied` and `floor`.

| Instance (caller of `reread`) | Older body whose support ended | Older `withheld` answer |
|---|---|---|
| Inspector | corrected | corrected |
| Event page `/inbox/{id}` | corrected | corrected |
| List, each open page | corrected | corrected |
| Channel panel | not possible: NR3 is source-free | corrected |

The seven cases failed at the old code. Four controls show that the newest answer still clears the values when it is `withheld`.

## S29-R1K-2 — values with no lease

Cause: `reread` checked the lease only before the read, and it applied the body before it checked the deadline.

Correction: after the read, `reread` checks the lease, then calls `shorten`, then checks the lease again, and only then applies the body. With no lease it starts the read of the view again, as the check before the read does. `shorten` uses the clock and the metadata rules of `freshness.mjs`, so `inbox.mjs` has no second deadline rule.

| Instance | Inspector | Event page | List | Channel panel |
|---|---|---|---|---|
| The lease ends while the receipt read waits | corrected | corrected | corrected | corrected (maximum age, 30 s) |
| Only the deadline of the late body has passed | corrected | corrected | corrected | not possible |
| A newer answer is `withheld`, then the older body arrives | corrected | corrected | corrected | the same check |
| A newer 404, then the older body arrives | correct since round 1 | corrected | the same rule | not possible |

- The two findings do not name the channel panel or the 404 order. I included them because of the class rule. Each one failed at the old code.
- For the 404 order, an entry of a page has the new number `missing`: the newest read of its view that gave a 404. A receipt read below it changes nothing. A receipt read that gives a 404 needs no number, because the receipt floor covers it.
- The newest receipt read still replaces the values (R5). The round 1 tests pass with no change.

## Not changed

- `inbox-form.mjs`, the model checker, its constants, `freshness.mjs` and the server have no diff.
- An older 404 can still clear the list or the event page. This is the known limit of S29-D10 (backlog).
- Observation: the own read of a view that is older than a receipt read can end the lease (`withheld` or a deadline that has passed) and then clears the values. This path is in `freshness.mjs` and not in `reread`. It removes values and shows none.

## Tests

New in `tests/client/inbox-screen.test.mjs`: 22 tests (11 for each finding) and one import line. No existing line changed. The late answer waits after the API client, so its `checked_at` is older than its arrival. I made ten mutations of the new code in scratch copies, and each one made one or more tests fail.

Lessons applied: IMPLEM-001 (the round 1 tests again), IMPLEM-019 (sibling callers and orders), IMPLEM-022 (one mutation for each guard, controls).

## Checks at the code head

| Check | Result |
|---|---|
| The 13 `tests/test_s29_*.py` files | 865 passed, 0 failed (56 + 59 + 39 + 164 + 110 + 437) |
| Node, all 48 files | 1,125 passed, 0 failed, 0 skipped (931 + 74 + 120) |
| ruff; mypy (29 changed Python files of the branch); import contracts (12 kept) | pass; this round changed no Python file |
| `tools/check_docs.py`; `tools/check_client.mjs` (5,024 keys) | pass |

No database connection was lost in this round. There was no full pytest run for evidence.

## One full run started by mistake

I started one full pytest run by mistake, id `implementor-20261228184339-49771`: I called my own scratch helper with no test path. This ticket excludes a full run. I returned QUESTION (S29-r2corr-Q1). With the approval of the coordinator (option A) I stopped only this run. The coordinator verified that its process groups were dead and archived the lease. Its result is not evidence, because the worktree changed while it ran. The helper now refuses a call with no test path.

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/d5fb019d3d7a-1798453185884946000-15ebeb179afd45b994ef4ae3c7c90ef4.json`, base `c9907d36`, label `S29-r2corr`, exit code 1 (`CHECK_FAILED` at the guard, as expected). It has 13 `PROTECTED_CHANGE`, 55 `TEST_CHANGE` and 75 `ASSERTION_CHANGE` lines, equal to the lines of the S29-gatefix record. There is no other diagnostic.
