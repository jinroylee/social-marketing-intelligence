# S13 contract-gap cards, set 1. Decide each. Short rules in ASD-STE100. At most 4 lines for each card in your answer.
Ticket S13: public reads for task progress events and pipeline lineage, and a task screen (T1). Proposals are marked.

## S13-G1 — A fault after the publication commit and before completion
The contract says the task state is `published`. Another state rule gives `recoverable` first, because no worker holds the task.
(a) `recoverable` as the state, and the committed publication stays visible in the read. (b) `published`. Proposal: (a).

## S13-G3 — Status on `resumed` and `publication_committed` events (their transaction writes no task status)
(a) The stored task status at that moment. (b) null. Proposal: (a).

## S13-G4 — Which events carry the failure code
(a) Only `waiting` events and the `completed` event. (b) Every event whose transaction stores the code. Proposal: (a).

## S13-G5 — What makes two events the same event
Repeated waits and resumes are real, separate events.
(a) Each committed phase entry is one event; only a replay of the same commit is not written again. (b) One event for each phase name. Proposal: (a).

## S13-G6 — Which transaction writes the evidence and canonical events
(a) The later transaction that records the phase in the task's list. (b) The run's own commit. Proposal: (a).

## S13-G8 — Task list: the last page is exactly full
(a) `next_cursor` is null on that page. (b) A cursor that gives an empty page. Proposal: (a).

## S13-G9 — Task IDs written in another UUID spelling (upper case, no hyphens, braces)
(a) Refuse them as malformed, like the other reads of this product. (b) Accept them. Proposal: (a).

## S13-G10 — The screen address for an unknown or malformed task ID
(a) The screen loads (200) and shows "not found". (b) HTTP 404 page. Proposal: (a).

## S13-G11 — "Owner" of a task whose worker is gone, or that is finished
(a) null. (b) The last stored actor. Proposal: (a).

## S13-G13 — Stored waiting data with two different codes (hand-edited data)
(a) Use the installed rule: unknown, so not resumable. (b) Take the `code` key. Proposal: (a).

## S13-G14 — Lineage read of synthetic support with the default "synthetic off"
(a) Leave the synthetic items out, count them, and keep the rest of the read visible. (b) Withhold the whole read. Proposal: (a).

## S13-G15 — Lineage read of a task with no support yet (queued, refused, no update)
(a) A normal 200 read with an empty support list. (b) "Withheld". Proposal: (a).
