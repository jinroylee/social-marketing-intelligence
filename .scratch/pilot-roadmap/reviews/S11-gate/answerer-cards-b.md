## S11-Q4 — Where is the selection basis stored?
Situation: Each discovery run must keep the rank inputs and the reasons why candidates were left out. A left-out candidate makes no observation. Runs and observations already have free-form JSON fields.
Requirement: "Save selection basis and omission reasons." "Add fields only with explicit legacy-unrecorded migration."
Options:
  (a) No table change: the run's JSON checkpoint holds positions and omission reasons; each admitted observation's JSON coverage holds its rank inputs. Old rows have no key, and the read reports them as legacy unrecorded. There is no migration step.
  (b) A new selections table (schema change, migration with an explicit legacy-unrecorded marker, data model docs).
Proposal: Implementor (a).
Earlier decision: none

## S11-Q6 — Which routes does the registry list?
Situation: 8 routes acquire records for tasks. 3 more write source observations without an acquisition task: HTML fixture, snapshot import, monitoring capture promotion.
Requirement: "Describe installed fixture, Bright Data keyword/profile, official recent-X and other existing adapters truthfully."
Options:
  (a) All 11 routes; S16 can filter. (b) Only the 8 acquisition routes.
Proposal: Implementor (a).
Earlier decision: none

## S11-Q7 — What are the public read paths?
Situation: Two new public reads: the list of routes and one route.
Options:
  (a) /api/v1/sources and /api/v1/sources/{route_id}.
  (b) /api/v1/source-capabilities and /api/v1/source-capabilities/{route_id}.
  (c) /api/v1/readiness... — the same word as the existing configuration readiness read, which stays unchanged.
Proposal: Implementor (a).
Earlier decision: none
Checked facts: the existing read `/readiness` is at src/smi_review/app.py:334.

## S11-Q8 — Does the selection policy apply to the live keyword route?
Situation: The live keyword route asks the provider for exactly one record per request, so it ranks a sample of one. The offline route returns up to 100 records.
Requirement: "Selection is deterministic/versioned and cannot expand acquisition"
Options:
  (a) Yes: rank inputs are recorded for live results too; the order is trivial; the request size is never raised; the docs say so.
  (b) Offline route only; live results have no rank inputs.
Proposal: Implementor (a).
Earlier decision: none
Checked facts: live request body has `num_of_posts: 1` (src/smi_ingestion/adapters/tiktok_keyword/__init__.py:102); fixture corpus at most 100 records (keyword_fixture.py:85).

## S11-Q9 — Is the capability pin inside the approved task scope?
Situation: Putting the pin inside a new discovery task's scope changes the digest of new scopes only. Tests that compare a whole scope then need an approved test change; 4 module instruction files also change. The owner approves both at sign-off.
Requirement: "persist pinned capability/selection versions in task scope and receipts."
Options:
  (a) Inside the scope; the owner approves the exact test and instruction-file changes at sign-off.
  (b) Outside the scope, so the digest never changes. — does not meet the requirement.
Proposal: Implementor (a).
Earlier decision: none
