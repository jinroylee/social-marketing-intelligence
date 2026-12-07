# L1 spec-intent hunt — S12 round 1

Activation: `/Users/makinarocks/smi-h2/sources/review/36da23197f6547e5a8117f57074f7032/tree`; HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`; detached branch (empty `git branch --show-current`). No source files were changed; final `git status --short --untracked-files=no` was empty. No full suite, live provider, forbidden review material or environment values were used.

## S12-R1-L1-1 — R4 drops the expected head from replay identity

- Class: `spec-intent` (explicit input / command identity). Proposed severity: **BLOCKER** (AC2 fails).
- Location: `src/smi_review/decisions/commands.py:250`; owner digest at `src/smi_campaigns/store.py:363`.
- Expected: contract AC2 says the same request ID with a changed body gives HTTP 409 `conflict`, the command's request-conflict reason, and unchanged rows. A duplicate is only the same command with the same body. `expected_head` is one of the four command body keys.
- Actual: after an R4 with `expected_head: 1`, the same request with `expected_head: 2` gives HTTP 200 `duplicate` and the original comparison. The executor deliberately skips the head check on replay and `prepare_current_comparison` hashes the brief, interpretation and method but no expected head. The explicitly changed input is ignored.
- Input: **real**; canonical public HTTP command bodies from a normal F12 journey. A human can retry with changed heads. No tamper or stub owner is needed.
- Reproduction command (managed database slot obtained first):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l1/identity_probe.py
```

Literal relevant output (the complete output is in `l1/identity_probe.log`, managed run `review-20261207193132-33029`):

```text
R4 first: 200 {'status': 'prepared', 'comparison_id': '58de02b6-38fb-45c9-83db-cc4641d77e11'}
R4 changed expected_head: 200 {'status': 'duplicate', 'comparison_id': '58de02b6-38fb-45c9-83db-cc4641d77e11'} None
```

- Instances found: R4's `expected_head` only. R1/R2, R3, R5, R6 and R8 use owner request bodies/digests that include their applicable heads. R7 has the separate omission below. This is new evidence beyond GF1/E76: those checks vary method, command and campaign, not R4's expected head.

## S12-R1-L1-2 — a successful R7 never claims its request ID

- Class: `spec-intent` (workspace command identity). Proposed severity: **BLOCKER** (AC2 fails).
- Location: `src/smi_review/decisions/commands.py:332`–336; `src/smi_tasks/campaigns/__init__.py:108` (admission has no request ID input).
- Expected: contract AC2 says one request ID names one command in the workspace; reuse for another command must be HTTP 409 with that command's request-conflict reason, before any write. AC9 permits R7 to record a missing disposition once; it does not exempt R7 from request identity.
- Actual: R7 checks whether some other command already owns the ID, then discards it. Even when R7 actually creates the submitted disposition and its task, R1 can reuse its ID, return HTTP 200 `created`, and save another campaign. The request-identity rule is one-way for R7.
- Input: **real**; F12-tiktok and the contract's `OSError` admission fault seam. R5 saves first with `not_recorded`; R7 successfully admits the pending coverage need through public HTTP. All rows come from normal owners and simulated external I/O.
- Reproduction command (managed database slot obtained first):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l1/r7_admission_probe.py
```

Literal output (`l1/r7_admission_probe.log`, managed run `review-20261207193525-36699`):

```text
R5: 200 not_recorded
R7: 200 {'disposition': {'status': 'submitted', 'reason': None, 'task_id': '2dbfb822-c66b-46eb-b228-6caf07a24a9c'}}
R1 reusing successful R7 request_id: 200 {'status': 'created', 'campaign_id': '9b73d919-8390-4911-a9df-64bf42252da1', 'brief_id': 'c1be8f96-7c30-48b5-90e8-8c4e5bd7a4a0', 'brief_version': 1} None
R1 after successful R7 changed database: True
```

- Instances found: every R7 execution drops `request_id`; there is no stored R7 record in `campaign_request_records` or its six campaign-owner record tables. The probe proves R7→R1; the same missing identity affects a later R2–R8 ownership check and a changed R7 shortlist path. Existing E76 tests cover another command→R7, not R7→another command. This case is not the decided concurrent-first-submission limit: both commands are serial, and R7 has completed.

## S12-R1-L1-3 — governed GET purges persisted candidate bodies and saved reasons

- Class: `behaviour-change` / `test-gap` (C6.2). Proposed severity: **BLOCKER** (AC5's no-write guarantee fails).
- Location: `src/smi_campaigns/reads.py:822`; new public read callers `read_comparison_page` at line 994 and `read_shortlist_view` at line 1033. The destructive helper is `src/smi_campaigns/store.py:659`–665.
- Expected: contract AC5: “The read writes nothing and performs no assessment.” E40 requires every S12 GET, including after restart, to write no row; the review task expressly includes “reads that write nothing.”
- Actual: a real retention expiry followed by R13 returns HTTP 200 governed, but changes four candidate bodies to null and four persisted shortlist selection reasons to null. `_open_comparison` calls `_purge` inside its committing database context. S12 owner docstrings explicitly acknowledge the purge exception, which the binding contract does not grant.
- Input: **real**. The probe supplies a normal `SourcePolicy` with a 15-second `expires_at` through the normal ingestion/publication owners, saves the recommendation while the permission is valid, waits until expiry, then performs one public HTTP GET. No stored-policy SQL tamper is used. Waiting out a valid source retention deadline is an ordinary supported lifecycle path.
- Reproduction command (managed database slot obtained first):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l1/read_write_probe.py
```

Literal output (`l1/read_write_probe.log`, managed run `review-20261207193359-35356`):

```text
Input: real SourcePolicy expires_at from normal ingestion; waited until expiry; no policy SQL tamper
Before GET: {'candidate_bodies': 4, 'selection_reasons': 4}
R13: 200 governed
After GET: {'candidate_bodies': 0, 'selection_reasons': 0}
GET changed database: True
```

- Instances found: both R13 and R14 call `_open_comparison`, and thus the same purge; the probe executes R13 and shows mutations to both comparison and shortlist tables. The underlying owner purge exists at the ticket baseline; the S12 routes and their explicit no-write contract are new. This is not a claim that retention loss should remain visible: values must be withheld, but the GET's persistence side effect violates the stated contract.
- Test gap: `tests/test_decisions_governed.py:407` checks only row counts (updates preserve those counts) with unexpired policies; `tests/test_decisions_regeneration.py:217` additionally snapshots content, but also uses unexpired policies. Neither exercises the deadline path.

## S12-R1-L1-4 — malformed auxiliary decision IDs bypass the not-found route guard

- Class: `spec-intent` / `hostile-input`. Proposed severity: **MINOR** (rare reachable malformed navigation).
- Location: `src/smi_review/static/client/decisions.mjs:66`–74; each screen validates only its own subset after `readDecisionQuery` marks the other IDs invalid.
- Expected: contract AC13 says: “A value that is not a canonical UUID shows the not-found text without an API request.” The documented ID query keys are `campaign`, `brief`, `interpretation`, `comparison`, `shortlist`, and `offer`.
- Actual: an invalid non-primary query ID is ignored. Shortlist, comparison, offer, interpretation, campaign-history and edit-brief screens issue API reads and show no not-found state. The new-brief screen renders the form even with `campaign=oops`; `?campaign=oops` with no explicit view renders neither not-found nor a form.
- Input: **real**; these are URLs in the documented shell query language, directly producible in the browser address bar. The probe runs the real bundled screen/router modules with the repository's DOM/freshness fixtures and records every `api.read`; it uses a harmless unavailable response, so no database or provider is contacted.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l1/url_probe.mjs
```

Literal output (`l1/url_probe.log`):

```text
{"search":"?view=shortlist&shortlist=11111111-1111-4111-8111-111111111111&brief=oops","calls":["/shortlists/11111111-1111-4111-8111-111111111111"],"notFound":false,"briefForm":false}
{"search":"?view=comparison&comparison=11111111-1111-4111-8111-111111111111&interpretation=oops","calls":["/comparisons/11111111-1111-4111-8111-111111111111"],"notFound":false,"briefForm":false}
{"search":"?view=offer&offer=11111111-1111-4111-8111-111111111111&shortlist=oops","calls":["/regeneration-offers/11111111-1111-4111-8111-111111111111"],"notFound":false,"briefForm":false}
{"search":"?view=interpretation&campaign=11111111-1111-4111-8111-111111111111&brief=11111111-1111-4111-8111-111111111111&comparison=oops","calls":["/briefs/11111111-1111-4111-8111-111111111111","/campaigns/11111111-1111-4111-8111-111111111111"],"notFound":false,"briefForm":false}
{"search":"?campaign=11111111-1111-4111-8111-111111111111&brief=oops","calls":["/campaigns/11111111-1111-4111-8111-111111111111/briefs","/campaigns/11111111-1111-4111-8111-111111111111/shortlists"],"notFound":false,"briefForm":false}
{"search":"?view=edit-brief&campaign=11111111-1111-4111-8111-111111111111&offer=oops","calls":["/campaigns/11111111-1111-4111-8111-111111111111"],"notFound":false,"briefForm":false}
{"search":"?view=new-brief&campaign=oops","calls":[],"notFound":false,"briefForm":true}
{"search":"?campaign=oops","calls":[],"notFound":false,"briefForm":false}
```

- Instances found: all seven decision screen branches shown above plus the no-view invalid-campaign branch. Existing `tests/client/decisions.test.mjs` invalid-query tests vary the primary ID only.
