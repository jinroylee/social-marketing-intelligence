# S29-r1corr — implementor report

Ticket: `tools/tickets/S29-r1corr.txt`. The goal is to correct C1 to C3 of review round 1, each with a failing test first. The code head is `b6640b6efb437e55b7013f9e34ca0902ea38b85a`. The commit of this report and of the summary follows it. Nothing is pushed.

## Commits

| ID | Failing test | Fix |
|---|---|---|
| C1 | `5569cd96319b659420556790a70296346288d960` | `70abd77d04a49a292171b65cb39329113823d859` |
| C2 | `fa5ca4b24781ab547dce9827aa854f7a9ad9c01f` | `3b35a5ff0054b0cfc7c10e9b86289a6925731359` |
| C3 | `358f211af13d4078d8577540297e0da8dac9daaa` | `b6640b6efb437e55b7013f9e34ca0902ea38b85a` |

I amended the three test commits before the handoff, while they were local, to make the tests stricter or to correct my expected text. I ran each test at the old code after its last change, and it failed there.

## C1 — an older inspector read replaces newer values

Cause: the inspector is outside the reducer, and its paths did not compare read numbers. Only the body of the freshness read compared with the floor of the last receipt.

Correction: one function, `applyInspector(shown, seq, state, data)` in `inbox.mjs`, applies each read answer. It ignores a read with a number below the newest applied read or below the floor. `inbox-form.mjs`, `freshness.mjs`, the model checker and the server did not change.

| Instance (path that writes the inspector values) | Before | After |
|---|---|---|
| `rereadInspector`, body | no rule | `applyInspector` |
| `rereadInspector`, 404 | no rule | `applyInspector` |
| `openInspector` `show`, body of the freshness read | floor only | `applyInspector` |
| 404 of the freshness read (`lost` with a read number) | no rule | `applyInspector` |
| End of the lease, withheld answer, `invalidate` (`lost` with no number) | clears | clears, no change: these are not read answers |

Tests in `tests/client/inbox-screen.test.mjs`: the withdrawal order of the finding (E150); `markRead` then `markUnread`, with a control in which the late read is the newest one and does replace the values (R5); both receipt reads late; an older 404 and an older body in both orders of the receipt read and the freshness read. I removed each of the six guards in turn, and each time a test failed. The reproduction of `candidates.md` now prints 0 links after the older read returns (1 before).

Observation, not changed: the list and the page `/inbox/{id}` apply bodies through R1 of the reducer, but the event `itemsWithheld` has no read number in the contract. Thus an older 404 can clear the page until the next successful read. It shows no old value. A change needs the reducer and the contract, which the instruction excludes.

## C2 — a saved receipt with a damaged leaf

Cause: the predicates in `store.py` checked the keys and the JSON types, and not the form of the values.

| Layer | Leaves | Form that is accepted |
|---|---|---|
| `_time_or_marker` | `changed_at`, `frontier_at` | the exact text that `utc_text` writes, the unreadable marker, or null (as before) |
| `_attention_receipt` | `event_id`; `state`; `status` | a canonical UUID; the closed set (as before); `recorded` or `unchanged` |
| `_channel_receipt` | `version`; `state`; `status` | 1 to `MAX_VERSION` + 1; the closed set (as before); `recorded` or `unchanged` |
| `_reissue_receipt` | `delivery_id`, `original_id`; `number`; `message_id`; `status` | canonical UUIDs; 1 to 10 (`BOUNDS['max_reissues']`); `contracts.is_message_id`; `recorded` |

- `is_message_id` is beside `message_id` in `contracts.py` and uses the domain rule of the address check. Its limit is 319 characters.
- The leaf `status` is not in the Validator's list. I added it because `accepted.md` says "each leaf". Its value is never in an answer.
- No predicate compares a leaf with the current rows. A readable receipt of an older state stays as saved (E95).

Tests in `tests/test_s29_commands.py`: `test_e208_a_damaged_leaf_of_a_receipt` damages each leaf of the three receipts (it asserts that the list of leaves is complete), with texts of 1,100,000 characters in the text leaves. The other leaves are of an older state, so only a real rebuild gives the expected answer. `test_e95_e208_a_readable_receipt_of_an_older_state_stays_as_saved` holds the limits of each form. `test_e208_a_saved_receipt_stays_after_the_commands_changed_the_state` uses real commands. The three existing E208 inputs did not change.

One difference from the instruction: the tables are compared one time before and after all the values of a command, and not for each value. A snapshot for each value opened so many connections that the server closed some of them.

## C3 — the retired inbox order in the monitoring guide

Instances: `docs/monitoring.md:439` and `docs/monitoring.md:564`. Both now say "The inbox N1 (`/inbox`) lists these alerts by time in its one list", with the same labels. I searched the 219 tracked Markdown files outside `.scratch` and found no other instance.

Tests in `tests/test_s29_docs.py`: `test_no_active_document_states_an_inbox_order_by_method` and a control that finds the two old sentences at the base commit. The existing E233 assertions did not change.

## The Validator's optional notes

| Note | Result |
|---|---|
| Lease check of `reread` after its read | Not done. The Validator claims no reachable failure, and the function also serves the list and the channel |
| A receipt `event_id` equals the target of the request | Not done. The form check is the accepted rule; the note is optional |
| The docs pattern for all active documents of AC21 | Done; the seven files are asserted to be in the set |

## Lessons applied

IMPLEM-001 (the reproduction and all earlier S29 tests again), IMPLEM-014 (the sentences of the class), IMPLEM-015 and IMPLEM-023 (each leaf, the producer's own form rules), IMPLEM-019 (sibling paths: the two 404 paths), IMPLEM-022 (literal expected values, one mutation for each guard, positive controls).

## Checks at the code head

| Check | Result |
|---|---|
| The 13 `tests/test_s29_*.py` files, `test_s22_docs.py`, `test_s24_docs.py`, `test_task_reads_http.py` | 969 passed, 0 failed (160 + 59 + 39 + 164 + 110 + 437); 865 of them are in the S29 files |
| Node, all 48 files | 1,103 passed, 0 failed, 0 skipped (909 + 74 + 120) |
| ruff; mypy (29 changed Python files); import contracts (12 kept) | pass |
| `tools/check_docs.py`; `tools/check_client.mjs` (5,024 keys) | pass |

- Lost database connections: the first run of `test_s29_notifications.py` with `test_s29_owner_events.py` had 1 failure and 98 errors, and a second run of `test_s29_owner_events.py` had 1 failure and 58 errors. Each cause was "server closed the connection unexpectedly". The counts above are of the later runs, in smaller parts.
- There was no full pytest run, as the ticket tells.

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/b6640b6efb43-1798448901552114000-452b2093993140e783f6feaae1eadc49.json`, base `c9907d36`, label `S29-r1corr`, exit code 1 (`CHECK_FAILED` at the guard, as expected). It has 13 `PROTECTED_CHANGE`, 55 `TEST_CHANGE` and 75 `ASSERTION_CHANGE` lines, equal to the lines of the S29-gatefix record. There is no other diagnostic.

No existing test line changed: `git diff 69483280 b6640b6e -- tests` has only added lines.
