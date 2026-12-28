# S29-gatefix — implementor report

Ticket: `tools/tickets/S29-gatefix.txt`. Decision: S29-D9, items 5 to 7. The code head is `eb0ccc426f1789825433c91b6fb30974e28b76d6`. The commit of this report follows it and changes only this file. Nothing is pushed.

## Corrections

| Item | Change |
|---|---|
| E154 | `tests/test_s29_screen.py` makes the name of the old views from two parts. The test now asserts that the only file in `tests` with the name is `tests/fixtures/s29/make_legacy.py` (`==`, before `<=`). `git grep -n inbox_views -- src tests` finds that file only |
| E211 | The count `sending` of the channel panel shows "Email is being sent" and "이메일 전송 중". `inbox-display.mjs` takes this label from `INBOX_MAPS.deliveryState.sending`, so the count and the item use the one key `inbox.deliveryState.sending`. The key `inbox.channel.sending` is removed from both languages. The other four labels are the same as before |
| E211 test | `tests/client/inbox-screen.test.mjs` compares the five labels and values of the panel with literal texts, in both languages. With the old product files this test fails and shows `Being sent` |
| AC17 text | `contracts/S29-contract.md` has the two sentences of the ticket, for F7 and for the `floor` |

I read `inbox-form.mjs` before the contract edit. `itemsLoaded` compares a read with `last_items_read[page]` and with `floor.items`. Only `succeeded` writes the `floor`; `submit` and `dismissNotice` clear the receipt and keep the `floor`. The two sentences agree with this code. The reducer did not change.

No test that exists at `c9907d36` has the old label, so there was no question. The three changed test and display files are new in S29. `catalogs.mjs` is a product file that S29 already changes. The contract edit is in the worktree copy only; the control copy is not changed.

## Checks at the code head

| Check | Result |
|---|---|
| All 13 `tests/test_s29_*.py` files | 856 passed, 0 failed (54 + 91 + 274 + 437) |
| Node, all 48 files | 1,099 passed, 0 failed, 0 skipped (905 + 74 + 120) |
| `tools/check_docs.py` | pass |
| `tools/check_client.mjs` | pass, 5,024 keys (5,025 before) |
| ruff on `src`, `tests` and `tools` | pass |
| mypy, 29 changed Python files | pass |
| Import contracts | 12 kept, 0 broken |

- Node parts: 46 files with four workers, 905 tests. `graph-state.test.mjs`, 74 tests. `schedule-form.test.mjs`, 120 tests in four separate parts (1 + 1 + 1 + 117), split by test name to finish sooner.
- `graph-state.test.mjs` took 332 s with other runs on the computer, and 290 s in S29-i2.
- There was no full pytest run, as the ticket tells.

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/eb0ccc426f17-1798441708299110000-d98e731a3a044b96a2f508770e0f7195.json`, base `c9907d36`, label `S29-gatefix`, exit code 1 (`CHECK_FAILED` at the guard). It has 13 `PROTECTED_CHANGE`, 55 `TEST_CHANGE` and 75 `ASSERTION_CHANGE` lines. These lines are equal to the lines of the S29-i2 record. The record is at the code head, because this report contains its path.
