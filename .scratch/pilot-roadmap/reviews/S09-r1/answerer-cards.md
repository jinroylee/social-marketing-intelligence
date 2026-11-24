## S09-R1-C1 — Tick concurrency above the pool size
Situation: a tick takes an explicit bound `max_concurrency` (1-8) from the caller. The runtime pool is sized once from the configured value (for example 2). A review found the explicit bound is ignored. A caller can also pass a bound larger than the pool (for example 3 with a pool of 2).
Requirement: "at most `max_concurrency` executing at once" for each tick.
Options: (a) refuse a bound above the configured pool size with the existing invalid-tick-bounds error, before any work; (b) cap silently at the pool size; (c) size the pool at the maximum, 8, and honour any valid bound.
Proposal: orchestrator: (a), because a silently changed explicit input is a failure.
