# S13 contract-gap cards, set 2. Decide each. Short rules in ASD-STE100. At most 4 lines for each card in your answer.
Ticket S13: public reads for task progress events and pipeline lineage, and a task screen (T1). Proposals are marked.

## S13-G16 — A task with more than 10,000 support items (the validity check accepts 10,000)
(a) Check and show only the displayed items (at most 100), give the total count, and mark the list truncated. (b) Withhold the read. (c) HTTP 503. Proposal: (a).

## S13-G17 — A read that finds expired data
The existing reads delete expired data when they read it. The earlier ticket S12 kept that behaviour.
(a) Keep it: a read may delete expired source data; the task and event data never change on a read. (b) A read must change nothing. Proposal: (a).

## S13-G18 — The 100-item display cap and items with revoked rights
(a) Remove restricted items first, then show at most 100; count all restricted items; "truncated" means more visible items exist. (b) Cap first, then filter. Proposal: (a).

## S13-G19 — The same support item in the prepared list and in the publication
(a) Count and show it once. (b) Twice. Proposal: (a).

## S13-G20 — Hand-edited stored data of a wrong type breaks the task reads
(a) The task reads return 200 and show the bad value as unreadable or empty; the shared task reader may change for this only, with valid data unchanged. (b) Leave the reader; these reads fail with 503 on such data. Proposal: (a).

## S13-G22 — Hand-edited free text in the failure phase or actor fields
(a) Show only known values; show null for anything else. (b) Echo the stored text. Proposal: (a).

## S13-G24 — The screen of a long task: how fast the event list catches up
(a) One refresh reads pages until it reaches the newest event. (b) One page of 50 for each 15-second poll. Proposal: (a).

## S13-G25 — The "accepted" step when the event does not exist (old task, or removed by retention)
(a) The screen shows the submit time as the acceptance, and says that older events were removed or are not recorded. (b) Show nothing. Proposal: (a).

## S13-G26 — Old tasks have a stored phase list but no events: what says "evidence was saved"
(a) The stored phases and the new events both count. (b) Only the new events. Proposal: (a).

## S13-G27 — The old task pages show facts that no new read holds
Facts: initiator, immutable scope, limits, attempt limit, proposal approval, original authority and producer, resumed by, recorded phases, resource limits.
(a) Add these facts to the new reads and the screen, so the new screen has parity before the old pages go. (b) Drop them and list them. Proposal: (a).
