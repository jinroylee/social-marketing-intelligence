# S16 gap decisions (Answerer)
## S16-G1
DECISION: a
RULE: An exact replay of save or activate returns "duplicate" with `mode` set to the "unreadable" value when the stored authority is damaged, an empty object or an empty list.
WHY: The replay outcome stays truthful, and damage shows without blocking the receipt.

## S16-G2
DECISION: a
RULE: Check errors in this fixed order and return only the first: request shape (extra key, request ID, expected version), document size bound, keyword limit, each keyword rule in key order, then time and timezone.
WHY: Predictable and testable; the user fixes one error at a time.

## S16-G3
DECISION: a
RULE: The form is dirty only while its values differ from the stored values.
WHY: No false leave warning or "newer version" prompt for an unchanged form.

## S16-G4
DECISION: a
RULE: After a command result is unknown, the screen blocks every other save, activation and tick until it reads the saved state, offers only "check the saved state", and permits a resend with the same request ID.
WHY: The operator never stacks a second command on an unknown first one.

## S16-G5
DECISION: a
RULE: Show times in the schedule's accounting time zone with its name, and accept only zone names from a closed list that is the same on every platform, with exact case.
WHY: Times match the accounting day, and the same input works everywhere.

## S16-G6
DECISION: a
RULE: A tick that creates nothing returns a reason (`before_daily_at`, `already_created_today` or `no_keywords`), and the screen shows its EN or KO text.
WHY: The operator learns why nothing happened.

## S16-G7
DECISION: b
RULE: For a live schedule whose recorded authority is out of date, the screen shows "authority out of date" with the reason and tells the operator to deactivate and then activate, with no combined command.
WHY: No new authority path; both steps stay explicit and recorded.

## S16-G8
DECISION: a
RULE: Show the newest 20 configuration versions with the total count and a truncated flag, and record in the contract that older versions are not reachable on this screen.
WHY: A bounded read is enough for the pilot; paging can come later.
