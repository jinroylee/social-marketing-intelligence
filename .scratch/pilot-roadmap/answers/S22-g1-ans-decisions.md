# S22-g1 decisions (Answerer)

## S22-G3
DECISION: a
RULE: An IC2 whose every item fails saves its row with outcome `unavailable`, the row counts toward the 5,000 limit, and a replay gives `duplicate`.
WHY: The stored original result is what IR4 and a replay need, and `promote` stays unchanged.

## S22-G4
DECISION: b
RULE: IC2 publishes when process and retain are permitted, also when display is denied, each reader checks display, and the contract states this with an IR3 note that `allowed_actions` and the owner check are separate rules.
WHY: The copy needs only process and retain, and no reader shows a value that display denies.

## S22-G6
DECISION: a
RULE: IC1 and IC2 refuse with `monitoring_state_unreadable` when any capture of the window is damaged, also when it is not selected; AC2 and AC6 state this with rows, and IR1 and MR5 stay 200 with markers.
WHY: AC17 forbids owner changes for other callers, and the case needs SQL damage.

## S22-G8
DECISION: a
RULE: When IR2 finds lost support in one dependency and a damaged value in another, the result is `withheld` and the owner stores the flag.
WHY: A permanent denial must not depend on a second fault.

## S22-G13
DECISION: a
RULE: IR1 stays 200 with `alert.current_support` not `available`, `alert.query` null whenever the owner state denies display, rows and count kept, and `allowed_actions` `[]`, and AC9 names each field that uses the `recent_x` lease.
WHY: The marketer keeps the KB context, and no source-adjacent text stays after display is denied.

## S22-G14
DECISION: a
RULE: A wording that the KB query reads as insufficient keeps the one gap `existing_kb_context_missing`, the result `unknowns` and `coverage` carry the owner's insufficient diagnostic with EN and KO text, and rows cover `🙂`, `show posts` and `not aster`.
WHY: The marketer sees why the search found nothing, and no new code is needed.

## S22-G15
DECISION: a
RULE: After leave and return with an uncertain command, the view shows the pending body (the ID count and list, or the synthetic flag) beside `resend`.
WHY: A resend must never send a selection that the user cannot see.
