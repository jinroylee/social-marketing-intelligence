# S13 plan-gate Answerer decisions

## S13-Q1
DECISION: (a).
RULE: Add a task-owned table for progress events that gives each event a stable cursor position and a time.
WHY: The stored list cannot meet the cursor and time requirements, which is the case where the spec permits a new table.

## S13-Q2
DECISION: (a).
RULE: Keep the newest 1,000 events for each task, remove older events in the same transaction that writes, and make the events read show when older events were removed.
WHY: A bounded size that is ten times today's list, and the person knows when the list is not complete.

## S13-Q4
DECISION: (a).
RULE: The new screen serves the old addresses `/tasks` and `/tasks/{id}`, and navigation, inbox links and redirects do not change.
WHY: Smallest change with no broken links.

## S13-Q5
DECISION: (a). Same approach as S12-Q7.
RULE: S13 delivers the reads only, and S14 registers the read-only tools over them.
WHY: S14 owns the tool framework, and the reads are ready for it.

## S13-Q6
DECISION: (a).
RULE: Write one event for each committed phase, as in the stored list, with one event for each observation in the two phases that do this today.
WHY: Same detail as today, so the screen shows what people already know.

## S13-Q7
DECISION: (a).
RULE: Write the "accepted" event in each transaction that admits a task: campaign, approved assistant proposal, schedule and campaign discovery.
WHY: The timeline starts at the same point for every task, whatever path admitted it.

## S13-Q8
DECISION: (a).
RULE: The lineage read leaves out each support item whose rights were revoked, counts it in `support_restricted`, and keeps the rest of the read visible.
WHY: One revoked item must not hide the whole lineage, and the count shows that items are missing.
