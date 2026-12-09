# S13 review round 1 cards. Decide each. Short rules in ASD-STE100.

## S13-R1-C2 — Does an event identity last longer than the 1,000-event window?
Facts: each progress event has an effect identity. An insert with an identity that already exists for the task writes no row (ON CONFLICT DO NOTHING). AC1 says a replay of a commit with an existing effect identity writes no event. S13-Q2 keeps only the newest 1,000 events per task, so retention deletes the event row, and with it the identity. Today: a replay of an effect after 1,000 later events of the same task writes the event again and moves the head (synthetic input; the worker replays only the commit at its recovery point, and later waits and resumes have other identities, so no real path is shown).
(a) Keep the design. Say in AC1 and in the docs: "an identity is kept only while its event is retained". No schema change.
(b) Keep identities after retention (a task-owned record of retired identities or a per-task watermark). This needs a table or column change, the ERD and the docs.
Proposal: (a). No real path reaches the replay, and (b) adds a table or column for a case without a path.

## S13-R1-C56 — Fix two old-code reader issues that the new reads expose?
Facts: (1) The shared task reader (store.py, lineage/__init__.py) throws on three wrong-type stored JSON shapes: a scalar scope, a scalar scope.schedule, and a scalar or malformed supplementation. TR2 and TR4 then answer 503. AC4, AC6 and S13-G20 say such values read as unreadable or empty and TR2 and TR4 answer 200. AC13 allows the shared reader change. The throwing lines are older than S13. (2) The task scope and authority projections copy tampered values under the allowed keys (a private path, an external URL, caption text, an object in route_version). AC7 allows free text only in scope.purpose, scope.search_queries and scope.discovery.query. The authority copy is older; the public forwarding of it is new. Both inputs are synthetic (SQL tamper).
(a) Fix both in this ticket: the shared reader tolerates the wrong types, and the projections keep only values of the closed shape (known route and route-version values, text only where AC7 allows).
(b) Record both as known issues.
Proposal: (a). The contract already asks for it and the fix is small.
