## S11-Q1
DECISION: a
RULE: The readiness read shows five separate facets per route (installed, configuration, permission, access, activation), and activation means the route's trusted server switch is on.
WHY: This is the route's own readiness with no extra reads; schedule and topic pages already show operator activations.

## S11-Q2
DECISION: d
RULE: Order candidates newest first in operator-set day buckets, then by the route's main engagement metric (highest first), then by source order; always record trend as "unknown: no supported baseline"; put candidates with unknown inputs after all known ones; require every policy key with no default; with no policy configured, keep today's source order.
WHY: Unknown candidates use the cap only when known ones leave room, so a "leave out" choice adds a key with little value, and it is easy to add later.

## S11-Q3
DECISION: a
RULE: Treat a change to a route's operations, platform, namespace, fields, unavailable fields, metrics, time rules, limits, policy basis, task integration, supplement rule, or the registry version as material, and not a label text change; compare old tasks and schedules with registry version 1.
WHY: Existing digests stay valid, so old work continues, and every change that alters what is collected needs new approval.

## S11-Q5
DECISION: b
RULE: Add one required operator key that names the expected registry version, and fail startup when the installed version differs.
WHY: A registry upgrade must be visible to the operator at startup, not found later when tasks stop at dispatch.
