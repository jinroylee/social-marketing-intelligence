# Vote C6 — claude-1

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence:
- Requirement: contract AC13 parity P23: "DR2 detail with each document and authority value as a labelled field" (only raw JSON and versions >20 are recorded drops). docs/data-model.md:1581: `supplementation_policy` "is part of ... the recorded schedule route authority".
- Producer (head 4fc773fc): `OfflineRoute.discovery_authority()` adds `supplementation_policy` when `[offline.supplementation]` is set (src/smi_tasks/contracts.py:39-40); settings.py:339 passes the policy; schedules/__init__.py:238,348 record this authority on DC2 `live`. `[offline.supplementation]` is a documented pilot option (docs/development.md:345), so the input is real, not synthetic.
- Consumer: `ROUTE_AUTHORITY` in catalogs.mjs:6015 has no `supplementation_policy`; `case 'record'` (catalogs.mjs:4537-4541) keeps only schema keys, with no unknown marker.
- Own probe 1 (scratch-vote-C6-claude-1/probe.mjs, `discoveryDisplay` with the real schemas, authority with and without the key):
    DR2 identical text with and without supplementation_policy: true
    DR1 current identical text with and without supplementation_policy: true
- Own probe 2 (Python, real OfflineRoute with SupplementationPolicy(), hunter's live manifest, no DB):
    ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version', 'supplementation_policy']
    True
- So a live version pinned with a supplementation policy shows in DR2 and DR1 exactly as one without it; the retired page showed it (raw JSON). That is a silent drop not recorded in P23.
- Severity: wrong result on a reachable, documented configuration that P23 covers -> MAJOR (REVIEW.md scale). The `discovery_policy` instance alone is synthetic (settings never sets it) and would be MINOR at most.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
