# S13 constraints (neutral; binding decisions of the plan gate)

- S13-Q1: Add a task-owned table for progress events that gives each event a stable cursor position and a time.
- S13-Q2: Keep the newest 1,000 events for each task, remove older events in the same transaction that writes, and make the events read show when older events were removed.
- S13-Q4: The new screen serves the old addresses `/tasks` and `/tasks/{id}`, and navigation, inbox links and redirects do not change.
- S13-Q5: S13 delivers the reads only, and S14 registers the read-only tools over them.
- S13-Q6: Write one event for each committed phase, as in the stored list, with one event for each observation in the two phases that do this today.
- S13-Q7: Write the "accepted" event in each transaction that admits a task: campaign, approved assistant proposal, schedule and campaign discovery.
- S13-Q8: The lineage read leaves out each support item whose rights were revoked, counts it in `support_restricted`, and keeps the rest of the read visible.
- S13-L: Run S13 in the full lane.
