## S11-Q1 — What does "activated" mean on the source readiness read?
Situation: A new public read shows, per source route, whether it can be used. The later screen S16 must show the states separately.
Requirement: "The public readiness read exposes installed, access-unknown, permission-denied, configuration-blocked and activated states separately for S16."
Options:
  (a) Five separate facets per route: installed, configuration, permission, access, activation. Activation = the route's trusted server switch is on (for example the live discovery switch). — no extra reads; schedule and topic pages already show their own activation.
  (b) The same five facets, but activation = at least one recorded operator activation exists (a live schedule or a monitoring topic). — the readiness read must read schedules and topics.
  (c) One combined state per route. — cannot show "permission recorded but access unknown".
Proposal: Implementor (a).
Earlier decision: none
Checked facts: live discovery is on only through a trusted server switch (src/smi_review/app.py:103 `live_discovery_enabled`).

## S11-Q2 — How are discovery candidates ordered, and what happens to candidates with unknown inputs?
Situation: Today candidates are admitted in source order, and records that cannot be assessed still use the record cap. No trend baseline exists in the product.
Requirement: "Selection is deterministic/versioned and cannot expand acquisition or guarantee fifty posts." "Absent ranking inputs remain explicit unknowns." FR: "Give priority to recency, engagement and trend evidence".
Options:
  (a) Newest first in operator-set day buckets, then the route's main engagement metric (highest first), then source order. Trend is always recorded as "unknown: no supported baseline". The operator chooses for candidates with unknown inputs: after all known ones, or left out with a recorded reason. Every policy key is required, with no default. No policy configured = today's source order.
  (b) Exact recency, then engagement. — with exact times, engagement almost never decides.
  (c) Engagement first, then recency. — an old popular post can push out new ones.
  (d) As (a), but unknown candidates always go last; no "leave out".
Proposal: Implementor (a).
Earlier decision: none
Checked facts: the offline fixture records priority `source_response_order` (keyword_fixture.py:136); monitoring reports trend as `not_assessable` (smi_monitoring/alerts/store.py:84).

## S11-Q3 — Which capability changes need new approval, and what happens to old tasks?
Situation: A new task stores the capability it was approved under. If the installed capability differs at dispatch, the task stops; it never switches to another route. Tasks and schedules made before S11 store no capability.
Requirement: "Existing scope digests remain unchanged; new versions require new approval/activation as material."
Options:
  (a) Material = a change to a route's operations, platform, namespace, fields, unavailable fields, metrics, time rules, limits, policy basis, task integration or supplement rule, or to the registry version. Label text is not material. Old tasks and schedules are compared with registry version 1, so they continue while nothing changes.
  (b) As (a), but every old live schedule needs a new operator activation after S11.
  (c) Only operations and fields are material.
Proposal: Implementor (a).
Earlier decision: none

## S11-Q5 — Does the operator pin the registry version?
Situation: The software defines the registry entries as version "source-capabilities-v1". The operator's pilot configuration file selects which routes are configured and enabled.
Requirement: "Registry configuration is operator-owned and versioned"
Options:
  (a) The software declares the version; the operator configures routes and the selection policy only. — an upgrade that changes the registry is not visible at startup.
  (b) As (a), plus one operator key that names the expected registry version; startup fails if the installed version differs. — one more key in the configuration digest.
Proposal: Implementor (b).
Earlier decision: none
