# S15 gap decisions (Answerer)
## S15-G1
DECISION: a
RULE: When conversation storage is off, the single saved answer page (CR4) stays open, every ask command and thread read stays off, and the user guide says that asking needs storage.
WHY: Old answers stay reachable without new stored data, and asking stays behind the retention setup.

## S15-G2
DECISION: a
RULE: Deletion and expiry also blank the question words in the saved search record of each affected answer.
WHY: S15-Q4 removes all conversation text; these words are question text.

## S15-G4
DECISION: b (clarifies S15-Q4: the kept prose-free row is the conversation row, not the turn rows)
RULE: Deletion removes the turn records, delete and create retries stay exact, a send retry after deletion returns "conversation deleted" and never makes a turn, model call or charge, and an old turn link returns "not found".
WHY: It keeps less user data, and no retry can make a second charge.

## S15-G6
DECISION: a
RULE: The single-answer page returns "not found" for a thread answer of another user, and old standalone answers stay visible as before.
WHY: A private thread question must not leak to other users.

## S15-G8
DECISION: a
RULE: A turn whose source was withdrawn shows its question, the context list, the IDs and the dates, shows no findings, and states that the answer is withheld because a source was withdrawn.
WHY: The user keeps the per-turn record, and no withdrawn source text shows.

## S15-G12
DECISION: a
RULE: A turn whose preparation started without an answer record shows "preparing" for 120 s and then "interrupted", and the system refuses a second prepare for it.
WHY: It agrees with S15-Q7: never a second model call.

## S15-G13
DECISION: a
RULE: The screen starts "prepare" automatically after a send, reads the turn state every few seconds while a turn is not final, and shows "Prepare" and "Cancel" only for a turn whose preparation did not start.
WHY: The browser stops a request after 10 s, and a live model can take 30 s.

## S15-G16
DECISION: b
RULE: The input box is locked from the send click until the send receipt or error returns, and answer preparation does not lock it.
WHY: Simple, loses no text, and the user can still write a follow-up while the answer prepares.

## S15-G18
DECISION: a
RULE: On a draft conflict, automatic saves stop until the user chooses "keep mine" or "load the saved text".
WHY: No silent overwrite of either text.

## S15-G20
DECISION: a
RULE: Save the draft at once when the user leaves the page, keep scroll and cursor only between threads and on a language change, and use no browser storage.
WHY: Smallest change, and drafts are what users must not lose.

## S15-G23
DECISION: a
RULE: Show "draft expired" only when the expired draft had text.
WHY: A message about an empty draft is noise.

## S15-G24
DECISION: b
RULE: At preparation time, omit from the context each listed turn that was cancelled, record it with the disposition "cancelled", and do not replace it with an older turn.
WHY: A cancel means "do not use this", and the record keeps the omission explicit.

## S15-G26
DECISION: a
RULE: When the context makes the model request too large, the follow-up fails before any model call with a clear localized reason, and the table and documents list this case.
WHY: Predictable for the pilot; automatic trimming can come later.

## S15-G28
DECISION: b
RULE: A conversation or draft expires at the earlier of its stored date and the date that the current setting gives from its last activity or last save.
WHY: An operator who shortens retention expects the shorter limit to apply at once.

## S15-G32
DECISION: a, plus the periodic reads of S15-G13
RULE: An old tab clears a deleted thread at its next read or command, and also at each periodic read that the screen already makes, with no extra polling.
WHY: It uses existing reads only and adds no new load.
