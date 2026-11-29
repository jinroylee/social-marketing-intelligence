## S11-G15 — Capability changed and the live switch off at the same time
Situation: a changed capability is a terminal failure; the live switch off is a wait (the task can resume later).
Options: (a) capability first: terminal failure, because the task can never run under its approval; (b) switch first: wait, and fail on a later resume.
Proposal: coordinator (a).
Earlier decision: S11-Q3.

## S11-G16 — Stored task capability edited by hand in the database
Situation: the stored task scope is protected by a digest that is checked first at dispatch. A hand edit of the stored capability therefore fails as "task configuration changed". The draft contract expects "source capability changed" for this case.
Options: (a) keep "task configuration changed" for a tampered stored scope; "source capability changed" only when the installed registry differs from an intact pin; (b) check the capability before the digest.
Proposal: coordinator (a): the digest is the existing tamper guard.
Earlier decision: none.
Checked facts: the digest check raises task_configuration_changed (src/smi_tasks/worker.py:257).

## S11-G18 — Live record outside the approved time window
Situation: the provider can return a record outside the approved window. Today it is stored as an observation (request and cost history) and produces no facts.
Options: (a) it keeps its request and cost history, has no rank and no rank inputs, and the omission list gives "outside query scope" for it; (b) it is ranked like other records.
Proposal: coordinator (a).
Earlier decision: S11-Q8.
Checked facts: such a record maps to no facts (src/smi_ingestion/adapters/tiktok_keyword/__init__.py:218).

## S11-G23/G24 — How the readiness "configuration" facet is found
Situation: the facet must match the existing /readiness read, which reads the database (cost scopes) on each request. The app must never read manifest files at startup. For fixture routes the configuration names only a manifest path.
Options: (a) each source read calls the same readiness reader as /readiness (database reads at the read, no manifest reads); for fixture routes "configured" means a manifest path is set, and the read states that the file is checked when a task is admitted; (b) compute facets once at startup (they go stale); (c) read the manifest file on each read.
Proposal: coordinator (a).
Earlier decision: S11-Q1.
Checked facts: src/smi_tasks/AGENTS.md:24 "never read manifests during read-only app startup".

## S11-G25 — Empty route segment
Situation: a request to the one-route read with an empty route ID (trailing slash).
Options: (a) the router's existing 404 not_found for a path that matches no route; (b) 400 invalid_request.
Proposal: coordinator (a): same as every other unmatched path.
Checked facts: unmatched paths give 404 (src/smi_review/api/router.py:121).

## S11-G26 — Manifest of a route that cannot do keyword discovery
Situation: a manifest of a profile, oEmbed or web route is refused today with "unsupported task route" before any capability check.
Options: (a) keep that refusal; the new "keyword discovery unavailable (supplied-reference route)" refusal applies only to fixture-json proposals with a publication window; (b) use the new refusal for all of them.
Proposal: coordinator (a): existing public behaviour stays.
Checked facts: src/smi_tasks/contracts.py:84 raises unsupported_task_route.
