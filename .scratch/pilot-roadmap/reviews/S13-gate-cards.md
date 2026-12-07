# S13 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S13: "Read asynchronous progress and exact pipeline lineage". It adds public /api/v1 reads for task progress events and for the exact pipeline lineage of a task, and a T1 screen. The spec permits a new table "only where cursor or timestamp requirements are unmet".

## S13-Q1 — A new table for progress events
Facts: the stored list of phases holds plain strings with no time or code, and it is cut to the last 100 entries, so positions move. It cannot give a stable cursor or a time for each event.
(a) Add a task-owned table for progress events (a schema change).
(b) Derive events from the stored list and add a total count column (also a schema change, no times).
(c) Derive with no schema change; every cut is a reset; no event times.
Proposal: (a).

## S13-Q2 — How many events to keep for each task
(a) The newest 1,000, cut in the transaction that writes.
(b) 100, like the stored list today.
(c) Keep all.
Proposal: (a).

## S13-Q4 — Addresses of the new screen
(a) The new screen serves the old addresses `/tasks` and `/tasks/{id}`. Navigation, inbox links and redirects do not change.
(b) Use `/?view=tasks` and `/?view=task&task=<id>`, as the campaign screens do; links, redirects and their tests change.
Proposal: (a).

## S13-Q5 — Agent tools for task status and events
Facts: no tool framework exists. The next ticket (S14, exact approval and governed agent operations) lists these tools.
(a) This ticket delivers the reads only; S14 registers the read-only tools over them.
(b) This ticket adds a minimal tool registry with the two tools.
Proposal: (a).

## S13-Q6 — Event detail
(a) One event for each committed phase, like the stored list (one for each observation in two of the phases).
(b) One event for each stage change, with counts.
Proposal: (a).

## S13-Q7 — The first event "accepted"
(a) Write it in each transaction that admits a task (campaign, approved assistant proposal, schedule, campaign discovery).
(b) No "accepted" event; the screen shows the submit time only.
Proposal: (a).

## S13-Q8 — A support item whose rights were revoked, in the lineage read
(a) Leave out each revoked item, count it in `support_restricted`, and keep the rest of the read visible.
(b) Withhold the whole read when one item is restricted (the rule of the candidate read today).
Proposal: (a).
