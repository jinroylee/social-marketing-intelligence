# S13 contract-gap Answerer decisions, set 1
## S13-G1
DECISION: (a).
RULE: After a fault between the publication commit and completion, the task state is `recoverable`, and the read still shows the committed publication.
WHY: The person must see that the task needs recovery, and must not lose sight of what is already published.
## S13-G3
DECISION: (a).
RULE: A `resumed` or `publication_committed` event carries the stored task status at the moment of that event.
WHY: Each event then shows a real state, and the timeline has no gaps.
## S13-G4
DECISION: (a).
RULE: Only `waiting` events and the `completed` event carry the failure code.
WHY: The code then appears only where it explains a wait or the end, and never as a stale value.
## S13-G5
DECISION: (a).
RULE: Each committed phase entry is one event, repeated waits and resumes are separate events, and only a replay of the same commit is not written again.
WHY: The timeline shows what really happened, with no duplicates.
## S13-G6
DECISION: (a).
RULE: The transaction that records the phase in the task's list writes the evidence and canonical events.
WHY: Same rule as S13-Q6: one event for each committed phase entry.
## S13-G8
DECISION: (a).
RULE: When the last page of the task list is exactly full, its `next_cursor` is null.
WHY: The client never asks for an empty page.
## S13-G9
DECISION: (a).
RULE: Refuse a task ID in another UUID spelling (upper case, no hyphens, braces) as malformed, as the other reads of this product do.
WHY: One ID spelling across the product; acceptance is easy to add later.
## S13-G10
DECISION: (a).
RULE: The task screen address for an unknown or malformed task ID loads with HTTP 200 and shows "not found".
WHY: The person stays in the screen and can go back to the list.
## S13-G11
DECISION: (a).
RULE: The owner of a task is null when its worker is gone or the task is finished.
WHY: The read must not name an actor that does not hold the task now.
## S13-G13
DECISION: (a).
RULE: Stored waiting data with two different codes uses the installed rule: the code is unknown, so the task is not resumable.
WHY: Damaged data must not start work again.
## S13-G14
DECISION: (a). Same rule as S12-E57 and S13-Q8.
RULE: With synthetic off, the lineage read leaves out synthetic support items, counts them, and keeps the rest of the read visible.
WHY: One excluded item must not hide the whole lineage, and the count shows that items are missing.
## S13-G15
DECISION: (a).
RULE: The lineage read of a task with no support yet (queued, refused or no update) is a normal HTTP 200 read with an empty support list.
WHY: No support yet is a normal state, not a restriction.
