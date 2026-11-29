# S11 constraints (neutral; binding decisions of the plan gate)

- S11-L: Run S11 in the full lane.
- S11-Q1: The readiness read shows five separate facets per route (installed, configuration, permission, access, activation), and activation means the route's trusted server switch is on.
- S11-Q2: Order candidates newest first in operator-set day buckets, then by the route's main engagement metric (highest first), then by source order; always record trend as "unknown: no supported baseline"; put candidates with unknown inputs after all known ones (there is no "exclude" disposition); require every policy key with no default; with no policy configured, keep today's source order.
- S11-Q3: A change to a route's operations, platform, namespace, fields, unavailable fields, metrics, time rules, limits, policy basis, task integration, supplement rule, or the registry version is material; a label text change is not; old tasks and schedules are compared with registry version 1 (source-capabilities-v1).
- S11-Q4: Positions and omission reasons go in the run's JSON checkpoint and rank inputs in each admitted observation's JSON coverage, with no table change; the read reports rows without these keys as legacy unrecorded.
- S11-Q5: One required operator key names the expected registry version, and startup fails when the installed version differs.
- S11-Q6: The registry lists all 11 installed routes and states for each one whether it acquires records for tasks or only writes source observations.
- S11-Q7: The two reads are served at /api/v1/source-capabilities and /api/v1/source-capabilities/{route_id}; /readiness stays unchanged.
- S11-Q8: The selection policy applies to live keyword results too: their rank inputs are recorded, the request size is never raised, and the docs state that the live order ranks one record.
- S11-Q9: The capability pin is inside a new discovery task's scope; the exact test and instruction-file changes are presented for owner approval at sign-off.
