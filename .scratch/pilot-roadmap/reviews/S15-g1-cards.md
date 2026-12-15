# S15 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S15: saved conversations with question-scoped extractive turns. A user sends a question ("send"), then the system prepares an answer ("prepare"), at most once. A live model can take up to 30 s; the browser stops a request after 10 s.

Decisions already made (do not reopen; a new rule must agree with them):
- S15-Q1: The model input of a turn holds only the selected prior human questions, labelled as human statements, and their answer IDs, with no prior finding value, and the allowed output stays the turn's own support.
- S15-Q2: Select context by the recorded automatic rule (newest max_context_turns prior turns, cancelled turns omitted, byte bound applied newest first, older turns counted), record each examined turn with its disposition and reason, and let the user inspect this per turn.
- S15-Q3: A conversation expires retention_days after its last activity (create, send, prepare or draft save), and a draft expires draft_retention_days after its last save; a read is not activity.
- S15-Q4: Deletion or expiry removes all conversation prose and the question text of each turn answer, keeps a prose-free row so an exact retry stays exact, and keeps answer status, support IDs, cost and journeys.
- S15-Q5: Reads withhold expired rows by database time and never write, and each conversation command and the CLI command `expire-conversations` remove all expired rows, not only those of the current conversation.
- S15-Q6: Use a `[conversations]` section with the five listed keys and ranges, all required and without defaults, disable persistence when the section is absent, and enforce 500 turns per conversation, 120 characters per title and 4,000 bytes per input and draft.
- S15-Q7: "Send" accepts the turn and returns its receipt, "prepare" makes the answer at most once, "cancel" stops a turn only before preparation starts, and after a reload a turn whose preparation started shows the unknown state and offers no second prepare.
- S15-Q8: After parity tests pass, the old question form POST returns 404, the old question and answer page addresses serve the new screen (thread list and standalone answer), and the old English views are removed.
- S15-Q9: The user chooses "include synthetic" once when a conversation is created (default no), the choice cannot change later, and every turn of that conversation uses it.
- S15-Q11: A conversation takes an optional title at creation, the thread list shows the first question when there is no title, and there is no rename command.


## S15-G1. Saved answers when conversation storage is off
Facts: Storage is off unless the operator adds `[conversations]`. The old question page and answer page are removed. With storage off, a user cannot ask a question or open an old answer in the browser.
- (a) Keep the single saved answer (CR4) open when storage is off. Asking needs storage.
- (b) Keep all new reads and commands off, as the contract says.
- (c) Keep the old pages until the operator turns storage on.
Proposal: (a). CR4 stores no new data. Say in the user guide that asking now needs storage.

## S15-G2. Question words that stay after deletion
Facts: Each answer keeps a saved search record. It holds up to 64 words of the question (lower case, common words and brand names removed). A user who has the record ID can open it. Deletion blanks the question but not these words.
- (a) Also blank these words at deletion and expiry. The record then shows less detail about how it searched.
- (b) Keep them, and say so in the delete confirmation and the documents.
Proposal: (a). Q4 says deletion removes all conversation text.

## S15-G4. Retries and old links after deletion
Facts: Deletion removes each turn record. An old tab that sends the same message again is told "conversation deleted", not "already done". An old link to a turn says "not found".
- (a) Keep turn records without text. Retries say "already done" and old links say "deleted".
- (b) Remove the records. Change AC6 and E-rows to "not found".
Proposal: (b). It keeps less data. State that only the delete and create retries stay exact.

## S15-G6. Another user's saved answer
Facts: The old answer page showed each answer of the workspace to the local user. The new single-answer page can show the question text of another user's private thread.
- (a) "Not found" for a thread answer of another user. Old standalone answers stay visible.
- (b) Show all answers, as before.
Proposal: (a).

## S15-G8. A turn whose source was withdrawn
Facts: The source text must go. The user's own question, the list of earlier questions used and the dates are not source text.
- (a) Show the question, context, IDs and dates. Show no findings.
- (b) Show only "unavailable".
Proposal: (a). The spec asks for per-turn sources.

## S15-G12. A preparation that started but has no answer record
Facts: For a short time, or after a failure, the system knows that preparation started but has no answer. The contract calls this "accepted", so the screen can offer "Prepare" again. No model call has occurred.
- (a) Show "preparing" for 120 s, then "interrupted". Refuse a second prepare.
- (b) Show "preparing", then "interrupted", but let a second request run if there is no answer record.
Proposal: (a). It agrees with Q7.

## S15-G13. Who starts preparation, and how the screen learns the result
Facts: The contract does not say if the screen prepares automatically after send, or which buttons each state has. The browser stops a request after 10 s. A live model can take 30 s.
- (a) Prepare automatically. Read the log every few seconds while a turn is not final. A turn that did not start shows "Prepare" and "Cancel".
- (b) Prepare with a button. Refresh only by hand.
Proposal: (a).

## S15-G16. Text that the user types while a send is in progress
- (a) Keep the new text in the box. Clear only the sent text.
- (b) Lock the box until the send ends.
Proposal: (b). It is simple and loses no text.

## S15-G18. Two tabs edit one draft
Facts: The screen shows a conflict and keeps the local text.
- (a) Stop automatic saves until the user chooses "keep mine" or "load the saved text".
- (b) The next key overwrites the other draft.
Proposal: (a).

## S15-G20. Scroll and cursor position after a page change
Facts: A click on a main menu item loads a new page. Without browser storage, the screen cannot keep the scroll or cursor position.
- (a) Keep drafts only (save at once when the user leaves the page). Keep scroll and cursor only between threads and on a language change.
- (b) Make menu changes without a page load. This is a larger change.
- (c) Permit browser storage for positions.
Proposal: (a).

## S15-G23. The "draft expired" message for an empty draft
- (a) Show it only when the draft had text.
- (b) Show it for each old draft record.
Proposal: (a).

## S15-G24. A question that the user cancels after the next question was sent
Facts: The next question already lists the first one as context. The first text goes to the model when the next one is prepared.
- (a) Keep the list as fixed at send time.
- (b) Omit a turn that is cancelled at preparation time.
Proposal: (b). A cancel then means "do not use this".

## S15-G26. Context that makes the model request too large
- (a) The follow-up fails with a clear reason.
- (b) Drop the oldest context until the request fits, and record each drop.
Proposal: (a) for the pilot. Add the case to the table and the documents.

## S15-G28. A shorter retention setting
Facts: Each thread stores its deletion date when the user last used it. A shorter setting does not move old dates.
- (a) Keep the stored date. Say so in the documents.
- (b) Use the earlier of the stored date and the new setting.
Proposal: (b). The operator expects the shorter limit to apply.

## S15-G32. A thread deleted in another tab
- (a) Clear the old tab at its next read or command.
- (b) Also check at intervals and clear without user action.
Proposal: (b) if G13 (a) adds a periodic read. Else (a).
