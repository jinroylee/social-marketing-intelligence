# Vote C6 — claude-2

Vote: REAL
Severity: MAJOR
own_repro: true

Evidence (head 0b1e4925, product 4fc773fc):
- Producer: `OfflineRoute.discovery_authority()` (src/smi_tasks/contracts.py:48-53) spreads `discovery_configuration`, which adds
  `supplementation_policy` when `self.supplementation` is set (:38-39). `settings.py:331-339` builds that from the documented
  `[offline.supplementation]` table (docs/development.md:342,345); DC2 `live` records it (schedules/__init__.py:238,348). Real input.
- Display: `ROUTE_AUTHORITY` (catalogs.mjs:6015-6017) has no `supplementation_policy` key; `createDisplay` `case 'record'`
  (catalogs.mjs:4537-4541) keeps only schema keys, so the extra key vanishes with no unknown/unreadable marker.
  `renderDetail` (discovery.mjs:537-538) shows DR2 `route_authority` only through this schema; DR1 `current.route_authority` likewise.
- Requirement: contract AC13 P23 "DR2 detail with each document and authority value as a labelled field"; the recorded drops
  for P23 are only the raw JSON block and versions older than 20. docs/data-model.md:1581 says the supplementation policy is
  "part of ... the recorded schedule route authority". The retired page showed it (whole JSON).
- My probe (scratch-vote-C6-claude-2/producer.py with the real owner class, then display.mjs on its JSON output):
  ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version', 'supplementation_policy']
  DR2 | text: Route: Live TikTok keyword search; Route version: live-v1; Manifest hash: 48575b5d...; Manifest path: .../manifest.json; Hard limits: (Maximum requests: 10; Maximum pages: 10; Maximum records: 10; Maximum bytes: 1048576); Capability pin: (Registry version: source-capabilities-v1; Route: Live TikTok keyword search; Entry digest: b616c9b3...); Input identity: (Response SHA-256: None; Provider: brightdata; Format version: tiktok-posts-2026-10-23)
  DR2 | supplementation shown: false
  DR1 current | supplementation shown: false
- Severity: a wrong (incomplete) result on a reachable, documented configuration (live activation with [offline.supplementation])
  that the contract's P23 row covers -> MAJOR per REVIEW.md. Impact is display-only (no wrong command or data); a reader who
  weighs that should not go above MAJOR. The `discovery_policy` instance is synthetic (settings.py:339 never sets it) -> MINOR at most.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
