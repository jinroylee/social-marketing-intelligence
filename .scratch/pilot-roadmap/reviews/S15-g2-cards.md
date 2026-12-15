# S15 gate card (product decision). Decide. Short rules in ASD-STE100.
Ticket S15: saved conversations. Each answer in a thread can have "enrichment journeys": a human-approved plan to fetch more evidence, which becomes one background task. Requirement text: "Research status reads A1/T1, not generated prose." A1 is the review screen of a journey (approval state). T1 is the task screen (task status: queued, running, finished, failed). The thread screen already reads the list of journeys of an answer; that list holds the approval state of each journey and the task ID, but not the task status.

## S15-H1 — What research status a thread turn shows for a journey
(a) The approval state of the journey only (for example "approved", "waiting for approval") and the link to the journey. The task status stays on the task screen behind the link.
(b) The approval state and the current task status of the journey's task. The screen makes one more read for each journey that has a task.
Proposal: (a).
