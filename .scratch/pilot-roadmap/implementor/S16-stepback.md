# S16 step-back before round 2 corrections (harness v2.1 4.2)

Inputs: `reviews/S16-r2/accepted.md` (C1 BLOCKER, C2 and C3 MAJOR). Lessons applied: IMPLEM-011 (state model and all-orders checker first; record a user action as a state fact), IMPLEM-004 (recursive parser helpers), IMPLEM-015 (a bound one above), IMPLEM-017 (one failing mutation per rule).

## Why findings stayed after round 1

### Decoder (C1)

- The read of a stored document had two depth limits: our read bound (`stored.MAX_DEPTH`, 32) and the recursion limit of the C JSON decoder. Only the first one is a rule of the contract.
- The decoder limit is not the same on each interpreter. Measured with `json.loads('[' * d + ']' * d)`:

  | Interpreter | 5,000 | 9,000 | 10,000 | 100,000 |
  |---|---|---|---|---|
  | 3.12.12 | decodes | decodes | RecursionError | RecursionError |
  | 3.13.9 | decodes | decodes | RecursionError | RecursionError |
  | 3.14.9 | decodes | decodes | decodes | RecursionError |

  `sys.setrecursionlimit` does not change these results: the limit is in C.
- `marked_loads` turns a decoder refusal into one `DAMAGED` value for the whole text. So a field nested 10,000 deep made the whole document unreadable on 3.12 and 3.13, and only that field unreadable on 3.14. The round 1 test wrote the 3.12 result as the expected value (`'whole'`). That oracle came from the implementation, not from S16-Q7.
- Root cause: the result of a read depended on a limit that is outside the owner. The fix must remove that dependence. It must not move the expected value to another interpreter.

### Form reducer (C2, C3)

- The checker held the facts of the network and the owner, but not the fact "the user edited the form after the send". The reducer guessed it from text: `apply()` took a read when `edited` equalled the old stored document, and `resend` compared the form document with the retained payload.
- An edit back to the old stored value (C3) and an edit before a resend (C2) make the text equal or different without a change of the user intent. A text comparison cannot see the difference (IMPLEM-011: never infer a user action by comparing texts).
- The checker had only negative rules for R3 ("no other command starts") and a receipt-time rule for R7. It had no positive rule "the resend sends the retained command" and no rule at the read after the receipt. So the default budget passed with both defects in it.

## Method now

### Decoder

- One schedule-owned loader, `stored.bounded_loads`, for every stored jsonb value that the schedule owner decodes. Before it calls `marked_loads`, an iterative scan of the text replaces each container that opens deeper than `MAX_DEPTH` with `NaN`. `marked_loads` decodes `NaN` as `DAMAGED`, so only the field that holds the deep container is damaged.
- The C decoder never sees text deeper than `MAX_DEPTH + 1`, so no result depends on a recursion limit. `stored.bounded` already reads both "damaged" and "deeper than `MAX_DEPTH`" as unreadable, so every reader keeps its result for each depth that decoded before.
- Every decode site of the schedule tables: the five `set_json_loads` cursors (`_command`, `read`, `read_configuration` and `read_occurrence` in `__init__.py`; `ScheduledPostAllowance.read` in `allowance.py`) and the two direct calls in `tick`. The structural `ast` test requires the new loader name at each site. The two named plain loads (`require_occurrence`, `ScheduledPostAllowance.admit`) stay exempt, with their recorded reasons.
- Tests: depth 10,000 (above every decoder limit) and 100,000 (above the 3.14 limit) in every document field, in DR1, DR2 and every command; depth `MAX_DEPTH + 1` and 5,000 as before; a pure test of the scan (strings with brackets and escapes, doubled depth in bounded time, IMPLEM-004).

### Form reducer

- New state fact `edited_since_send`: null when no command is open; false at the send of a new command; true after an edit, an added row or a removed row while a command is in flight, uncertain or between its receipt and the first DR1 read applied after it. An exact resend keeps the fact. A refusal or a conflict ends it, and so does the first read applied with no command in flight or uncertain.
- `apply()`: while the fact is true, a read replaces the edits only when they equal the document of that read (R7).
- `resend` sends the retained command with no document comparison (R3); the R9 gate and the guard on a pending recovery read stay.
- Checker: the model records the same fact from the events (independent of the reducer field) and adds two positive oracles. R3: a resend that may send must send exactly the retained command and keep the edits. R7: at an applied read, an edit made after the send stays when it differs from the read. One mutation for each oracle (an inert resend; `apply()` without the fact) must fail the checker. The default budget already holds `editEqual`, `editDifferent`, `save`, `lostRequest`, `resend`, `accepted` and `timerRead`, so every pair of events is in the all-orders run.

## Supported interpreters tested

- 3.12 (3.12.12, the managed environment and CI) and 3.14 (3.14.9) through the managed wrapper with the full damage file.
- 3.13 (3.13.9): the pure loader test and the depth table above, with no database.
