# S12 round 1 candidates

Pinned source: `1319fb516133bfeb9d09c196c51f544e5a0722e0`; scoped product range: `5460afeec3b5c26901d48767cdc8d208e706d04f..0c9c0293faade962730978716bf93f2db6452457`.

Eleven hunter findings merge into ten candidates. S12-R1-L1-1 and S12-R1-L3-2 are duplicates and are merged into C1 with both reproductions retained verbatim. No candidate is dropped as decided: C1 adds changed-head evidence; C2 proves serial reuse after completed admission, outside the decided concurrent-first-submission limit. The expected guard diagnostics are not candidates. Plan-gate output was ignored, as directed. Baseline classifications come from literal git show checks recorded in baseline-evidence.md; no baseline worktree was created. These are proposed findings and severities; this file contains no votes.

## C1 — R4 excludes expected_head from replay identity

- Lens(es): L1, L3
- Tag: `spec-intent`
- Proposed severity: **BLOCKER**
- PRE-EXISTING: **no**
- Baseline evidence: The expected-head API adapter did not exist at baseline. The older comparison owner had no expected-head argument, so its digest cannot excuse dropping the new public input.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L1-1

#### S12-R1-L1-1 — R4 drops the expected head from replay identity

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

### Reproduced evidence S12-R1-L3-2

#### S12-R1-L3-2 — R4 drops expected_head from replay identity

- Class: `behaviour-change` (C6.1 explicit command input lost in composition).
- Severity: **BLOCKER** (AC2 changed-body replay rule fails).
- Location: `src/smi_review/decisions/commands.py:250` and `:254`; owner digest at `src/smi_campaigns/store.py:362`.
- Expected: AC2 states that the same `request_id` with a changed body returns 409 `conflict` and the command's request-conflict reason. AC1 makes `expected_head` part of the R4 body. Therefore an R4 replay that changes only `expected_head` must give `comparison_request_conflict`, while an exact retry must remain `duplicate`.
- Actual: the executor skips all head handling once a comparison request exists, then calls `prepare_current_comparison` without the expected head. That owner's digest covers brief, interpretation, method, synthetic visibility and max age, but no head. Changing head 1 to 2 silently returns 200 `duplicate` for the old comparison. The API has accepted two different command bodies as the same command.
- Input: **real**, two normal public R4 submissions after R1, with an exact-replay control. No tampering or stubs.
- Reproduction: `l3/test_l3_probe.py::test_r4_changed_expected_head_conflicts`, executed by the managed command above.

Literal output:

```text
R4 first 200 {'status': 'prepared', 'comparison_id': 'aae30f84-2351-4e98-9a25-bc809c13ea2f'}
R4 exact replay 200 {'status': 'duplicate', 'comparison_id': 'aae30f84-2351-4e98-9a25-bc809c13ea2f'}
R4 changed-head replay 200 {'status': 'duplicate', 'comparison_id': 'aae30f84-2351-4e98-9a25-bc809c13ea2f'} None
E       assert 200 == 409
2 failed, 1 warning in 4.61s
```

- Full literal log: the same managed run log cited above.
- All instances found: R4's `expected_head`. R2, R3, R5, R6 and R8 pass their heads into the owner request body/digest; R1 and R7 require null heads.
- Baseline: the new `/api/v1` R4 command is absent at `5460afe`; the old owner comparison method has no expected-head argument, so the adapter introduced the mismatch. **PRE-EXISTING: no.** Not on the decided list.


## C2 — A successful R7 does not claim its request ID

- Lens(es): L1
- Tag: `spec-intent`
- Proposed severity: **BLOCKER**
- PRE-EXISTING: **no**
- Baseline evidence: R7 and the workspace-wide S12 command-identity adapter did not exist at baseline. The demonstrated commands are serial, so the decided concurrent-first-submission limit does not apply.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L1-2

#### S12-R1-L1-2 — a successful R7 never claims its request ID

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


## C3 — Governed GET purges stored bodies and saved reasons

- Lens(es): L1
- Tag: `behaviour-change` / `PRE-EXISTING`
- Proposed severity: **BLOCKER**
- PRE-EXISTING: **yes**
- Baseline evidence: PRE-EXISTING: the baseline store._purge at store.py:659-664 and read_comparison at :682 already commit these updates. S12 adds R13/R14 and an explicit no-write promise, but the persistence side effect itself predates the ticket.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L1-3

#### S12-R1-L1-3 — governed GET purges persisted candidate bodies and saved reasons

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


## C4 — Malformed auxiliary screen IDs bypass the not-found guard

- Lens(es): L1
- Tag: `spec-intent`
- Proposed severity: **MINOR**
- PRE-EXISTING: **no**
- Baseline evidence: The decision URL router/screens are absent at baseline.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L1-4

#### S12-R1-L1-4 — malformed auxiliary decision IDs bypass the not-found route guard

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


## C5 — Malformed stored source dates break governed reads

- Lens(es): L2
- Tag: `hostile-input`
- Proposed severity: **MINOR**
- PRE-EXISTING: **no**
- Baseline evidence: The new _readable_candidate_body and read-time _freshness recomputation are absent at baseline; the prior comparison/shortlist read did not recompute this freshness.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L2-1

#### S12-R1-L2-1 — Candidate date shapes pass validation and break both governed reads

- Tag: `hostile-input` (C3.5/C3.7); severity: **MINOR** (synthetic-only SQL tamper).
- Location: `src/smi_campaigns/reads.py:745`–748 and `:928`.
- Expected: `docs/local-review.md:83` states that a stored JSON value with a wrong-type key becomes `{state: "unreadable", code}` and the other keys stay. AC5/AC6 and contract E24 require unreadable candidate bodies to be projected as `candidate_body_unreadable` while the public read returns 200. Catalog C3.7 covers every field a loader reads, including source times converted by bucket rules.
- Actual: `_readable_candidate_body` admits `source_dates: null` and any list of dictionaries without checking `captured_at`. `_freshness` sends that body to `coverage.assess`, which dereferences `captured_at`, calls `.replace`, parses the string and iterates the dates. The exception becomes a whole-route 503, hiding every other item.
- Reproduction input: **synthetic**. Real F12 owners create the campaign, comparison and saved shortlist; SQL replaces one available candidate's `body.source_dates`. Normal producers do not emit these date shapes.
- Probe: `l2/test_hostile.py::test_hostile_read_paths` (all setup, SQL and public API calls in the file). Managed command used:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -m pytest -c pyproject.toml -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l2/tmp2 -s -q /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l2/test_hostile.py
```

Literal output (full log `l2/probe2-stdout.log`):

```text
candidate dates [{"captured_at":true}] comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{"captured_at":true}] shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{}] comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{}] shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{"captured_at":"x"}] comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates [{"captured_at":"x"}] shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates null comparisons 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
candidate dates null shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```

All observed route instances: R13 comparison and R14 shortlist, through shared `_statement_inputs`/`_freshness`. Control `[{"captured_at":"9999-12-31T23:59:59-05:00"}]` returned 200 on both routes. Baseline: this validator, freshness recomputation and both governed route adapters are new in S12; the old `read_comparison`/`read_shortlist` did not recompute coverage freshness on read.


## C6 — New read compositions traverse unsafe JSON owner loaders

- Lens(es): L2
- Tag: `hostile-input` / `PRE-EXISTING`
- Proposed severity: **MINOR**
- PRE-EXISTING: **yes**
- Baseline evidence: PRE-EXISTING: the direct driver JSON loaders in read_interpretation and read_shortlist_context are present at baseline (store.py:164-175 and :804-822). S12 routes newly traverse them under its unreadable-value promise. The additional criteria:null iteration at new history.py:100 is a new instance, not a claim that every instance predates the ticket.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L2-2

#### S12-R1-L2-2 — New read compositions still traverse unsafe driver JSON loaders

- Tag: `hostile-input` (C3.7); severity: **MINOR** (synthetic-only SQL tamper).
- Locations in changed code: `src/smi_review/decisions/history.py:97`, `:100`, `:112`; `src/smi_review/decisions/governed.py:144`. Owner loaders: `src/smi_campaigns/store.py:164`–175 and `:798`–815.
- Expected: `docs/local-review.md:83` promises an unreadable sentinel for stored JSON that cannot decode or has a wrong-type key; other keys stay. Catalog C3.7 explicitly requires safe decoding through every loader on the real read path, including existing owner loaders that decode inside the driver. Contract E24 gives the `campaign_brief_unreadable` convention for malformed brief/profile values.
- Actual: R12 calls `read_interpretation` (`SELECT i.*, b.document`) and R15 calls `read_shortlist_context` (JSON columns selected directly, then `read_interpretation` for each succeeded interpretation). R14 calls the same offer composition when a discovery completion exists. A 5,000-digit JSON integer raises during psycopg decoding before the new safe loaders can run; all affected reads return 503. Separately, an interpretation `executable_profile.criteria: null` reaches iteration at history.py:100 and also gives 503.
- Reproduction input: **synthetic** SQL tamper of normal owner-produced rows. The fixture runs only simulated external I/O.
- Probe command: same managed command as above for `l2/test_hostile.py`; additionally substitute `l2/test_more.py` and `l2/tmp3` for the final matrix. Full literal logs: `l2/probe2-stdout.log` and `l2/probe3-stdout.log`.

Literal output from the first matrix:

```text
R12 baseline 200
R12 5000-digit configuration 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R12 5000-digit usage 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R12 5000-digit executable_profile 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R12 criteria null 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```

All observed field/route instances from the second matrix (every 503 had the identical error object above):

| SQL-tampered field, whole value = 5,000-digit integer | R12 | R15 | R14 of source shortlist with completion |
|---|---:|---:|---:|
| `campaign_briefs.document` of current brief | 503 | 503 | 503 |
| `campaign_briefs.executable_profile` of current brief | 200 control | 503 | 503 |
| `campaign_criteria_interpretations.configuration` of current succeeded interpretation | 503 | 503 | 503 |
| `campaign_criteria_interpretations.usage` of current succeeded interpretation | 503 | 503 | 503 |
| `campaign_criteria_interpretations.executable_profile` of current succeeded interpretation | 503 | 503 | 503 |

Example literal output:

```text
nested loader campaign_briefs.document regeneration-offers 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
nested loader campaign_briefs.executable_profile shortlists 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
nested loader campaign_criteria_interpretations.usage regeneration-offers 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
```

Baseline caveat: **the unsafe owner loaders themselves ARE PRE-EXISTING**. `git show 5460afe:src/smi_campaigns/store.py` has the same direct JSON SELECT in both owner methods. The new S12 R12/R15 adapters and R14 successor composition route through them despite the new documented unreadable-read contract. This finding must retain that pre-existing classification for the loader defect; the new `criteria: null` iteration at history.py:100 is new.


## C7 — An admitted publication date is cut by the exact brief read

- Lens(es): L2
- Tag: `hostile-input` / `PRE-EXISTING`
- Proposed severity: **MINOR**
- PRE-EXISTING: **yes**
- Baseline evidence: PRE-EXISTING: baseline workspace._text_key at :42-45 excludes *_at but not publication_from/publication_to, and excerpt cuts those strings. S12 adds exact R9 and repeats the omission via its cut helper.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L2-3

#### S12-R1-L2-3 — An admitted date is truncated into an invalid date by the exact brief read

- Tag: `hostile-input` (C3.10); severity: **MINOR** (rare real input).
- Location: `src/smi_review/decisions/history.py:73`; shared rule `src/smi_review/decisions/text.py:18` and `src/smi_review/workspace.py:42`–45.
- Expected: contract Definitions “Text cut” excludes dates; AC8 describes R9 as the exact original human brief document. `text.cut` itself documents that dates are never cut. An admitted date must retain its value or be normalized/refused before saving, not lose its timezone during projection.
- Actual: R1 accepts `publication_from = '2025-01-01T00:00:00.' + '1'*3000 + '+00:00'` because Python accepts the long fractional part and the API has no date length check. R9 cuts `publication_from` to 2,000 code points. The returned value has lost `+00:00`, is a different string and is no longer an admitted timezone-aware brief date. The shared excerpt recognizes `*_at` dates but not the brief's `publication_from`/`publication_to` names.
- Input: **real**, producible by the documented R1 JSON body or the brief screen's publication date text field. No SQL tamper or owner stub.
- Reproduction: `l2/test_hostile.py::test_long_timestamp`, same managed command above.

Literal output:

```text
long timestamp write 200
long timestamp read 200 sent 3026 returned 2000 truncated ['publication_from']
```

All inspected instances: R9 document publication window fields (`publication_from`, `publication_to`) share this cut rule; `publication_from` was run through PostgreSQL and the public routes. R13/R14 result statement `time_window.publication_from`/`publication_to` use the same rule at the smaller 500-point bound. Those additional spellings are source-inspected, not separately route-reproduced.

Baseline caveat: the shared S10 `excerpt` already had this date-key omission at 5460afe, so an old overview with a long date could be cut too. The exact brief R9 adapter and its explicit date-preserving contract are new. Preserve this caveat in merge classification.


## C8 — R14 cannot reopen a valid maximum-criteria shortlist

- Lens(es): L3
- Tag: `composition-order`
- Proposed severity: **BLOCKER**
- PRE-EXISTING: **no**
- Baseline evidence: The unpaged R14 JSON projection with repeated rationale labels and the API response-cap composition are new; read_shortlist_view is absent at baseline.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L3-1

#### S12-R1-L3-1 — R14 repeats the full criterion labels per selection and cannot reopen a valid saved recommendation

- Class: `composition-order` (C2.10 response-size composition).
- Severity: **BLOCKER** (AC5/AC13 cannot deliver the saved shortlist on valid inputs).
- Location: `src/smi_campaigns/reads.py:1065`; composition at `src/smi_review/decisions/governed.py:176`.
- Expected: AC8 admits 50 criteria with labels of 500 code points; AC5 provides the saved shortlist through R14, and AC13 opens that automatically saved result. The review request explicitly includes the 1,048,576-byte response budget at the worst valid input. E13 is intended to prove that a worst shortlist remains a successful bounded read. R14 should return HTTP 200 for an admitted brief and normally produced saved shortlist.
- Actual: R14 copies all 50 full judgments, including each 500-code-point label, into **every** selected item's `rationale`. The per-value 500-code-point cut does not bound their product. A normal 16-candidate result with these admitted labels is saved by R5, but opening R14 gives HTTP **500** `response_too_large`. The user lands on an unavailable shortlist immediately after a successful save. Existing E13 tests have only three criteria, so they do not exercise the product of the admitted criteria bound and selection bound.
- Input: **real**, produced by `build_f12(..., large=12)` (normal ingestion, interpretation and publication owners), R1 with 50 distinct optional `brand_mention` criteria, each with a label of 500 emoji, and R5 deterministic. No stored-value tampering, hand-inserted campaign/publication rows, provider call or synthetic support was used.
- Reproduction: `l3/test_l3_probe.py::test_real_r14_full_criteria_composition` (test source retained). The single managed command below ran this and the second finding's control:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l3/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l3/tmp-composition -s -q /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l3/test_l3_probe.py
```

Literal output:

```text
R5 status 200 receipt {'status': 'generated', 'shortlist_id': 'bdeecda5-74ca-4fd1-a258-ea47a8959cb1', 'version': 1, 'disposition': {'status': 'not_needed', 'reason': None, 'task_id': None}}
R14 status 500 bytes 374
R14 error {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
E       assert 500 == 200
```

- Full literal log: `/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/runs/review-20261207194142-42533/stdout.log`.
- All instances found: the unpaged R14 selected-item `rationale` projection at the cited line is shared by generated deterministic, model-ranked and human-curated revisions; the real failing reproduction uses generated deterministic. R13 already projects judgment IDs and pages candidates, so it does not repeat these labels per candidate.
- Baseline: new R14 route and projection; absent at `5460afe`. The legacy HTML read had no JSON response budget. **PRE-EXISTING: no.** Not on the decided list.


## C9 — An unregistered missing-catalog reason escapes the closed map

- Lens(es): L4
- Tag: `registry-drift`
- Proposed severity: **MAJOR**
- PRE-EXISTING: **no**
- Baseline evidence: The knowledge owner code existed, but the finite S12 reason adapter and its faults.py file are absent at baseline.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L4-1

#### S12-R1-L4-1 — registry-drift — MAJOR

**Location:** `src/smi_review/decisions/faults.py:52-53`.

**Expected:** Contract AC3 says the campaign reason is one value of its closed lists or null, and an owner reason outside those lists becomes 503 `unavailable`, reason null. `src/smi_review/AGENTS.md:27` also requires `reason` to belong to `REASONS` or be null. The server/client closed sets contain 71 identical values; neither contains `knowledge_catalog_not_found`.

**Actual:** `campaign_fault` forwards every code ending in `not_found`, even when absent from `NOT_FOUND_REASONS`/`REASONS`. A user supplies an unknown catalog ID in an otherwise valid brief through R1; the real knowledge owner emits `knowledge_catalog_not_found`, and the public HTTP route returns 404 with that unregistered reason. The client has only its generic unavailable fallback for this value. This is the existing producer → new adapter → closed client-map mismatch, not a fabricated future code.

**Real input:** A valid brief document with `catalog_id: "catalog-does-not-exist"`, accepted by the documented R1 parser. No database tamper or mocked owner exception.

**Reproduction:** External probe `l4/test_missing_catalog.py::test_missing_catalog_closed_reason`, via the real F12 producers and loopback HTTP server. Command (run with a lead-granted exclusive DB slot):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python -m pytest -s -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/test_missing_catalog.py
```

Literal output in `l4/real-payloads.log` (managed run `review-20261207194112-41909`):

```text
{"error": {"code": "not_found", "next_action": "retry-read", "phase": "command", "reason": "knowledge_catalog_not_found", "retry_kind": "same-read"}, "path": "/campaigns", "reason_in_REASONS": false, "status": 404}
E           AssertionError: AC3 unlisted owner reason must map to unavailable/null
1 failed, 1 passed, 1 warning in 4.35s
```

The same R1 result was independently obtained in the first probe, managed run `review-20261207193947-40287` (`l4/missing-catalog.log`). The second probe's R2 attempt used an incorrect non-null target and returned 400; it is not evidence for an R2 reproduction.

**Instances found:** The concrete missing-catalog producer is `src/smi_knowledge/store.py:103` (`KnowledgeStore.catalog`). `CampaignStore._brief_document` calls it at `src/smi_campaigns/store.py:63`; `start` and `revise_brief` both use that helper (`:82`, `:103`). R1 is reproduced; R2 has the same producer/mapper path by inspection. `catalog_context` also emits the same owner code (`src/smi_knowledge/store.py:117`), but a missing catalog on that saved-comparison path would need additional state manipulation and is not claimed as a separate real-input reproduction. The shared defect is the suffix branch at faults.py:52; all future/unlisted `*_not_found` values bypass the closed-list fallback there.

**Baseline:** Not pre-existing as an API registry defect: `src/smi_review/decisions/faults.py` and the S12 routes/reason contract do not exist at `5460afe`. The pre-existing knowledge owner emits the code; the new finite adapter fails to account for it. Not on the decided list.


## C10 — Offer-screen documentation promises absent brief and criteria

- Lens(es): L4
- Tag: `doc-drift`
- Proposed severity: **MINOR**
- PRE-EXISTING: **no**
- Baseline evidence: The updated new-screen claim is absent at baseline; the old inbox offer renderer called brief_summary(current) and rendered profile summaries.
- Decided-list disposition: retained; no decided finding is repeated without the new evidence stated here or in the reproduced evidence below.

### Reproduced evidence S12-R1-L4-2

#### S12-R1-L4-2 — doc-drift — MINOR

**Location:** `docs/local-review.md:378`; code `src/smi_review/decisions/history.py:119-122`, `src/smi_review/static/client/decision-results.mjs:455-471,485-486`.

**Expected:** The changed local-review sentence says: “This screen shows the current human brief and executable criteria”. Contract AC17/E29 requires the human docs to state the installed behavior. AC15/E50 additionally names regenerate-page offer/form parity, although this finding is conservatively classified as doc drift.

**Actual:** The offer screen shows heads and a link to open the brief elsewhere. R15 includes only brief ID/heads and interpretation IDs/times; `openOffer` fetches only R15 and never displays the brief objective or any executable criteria. Opening the offer is therefore not the inspection described by this sentence.

**Real input:** Normal documented F12-tiktok flow: R1 → deterministic R5 → simulated discovery worker completion → R15 offer. Every campaign/publication/completion is made by a real owner operation; no stored value was tampered. The Node render uses the exact captured successful public HTTP payload (`l4/real-payloads.json`), not a hand-invented response. The DOM helper is the repository's element-contract implementation; this proves the rendered content contract, not browser layout.

**Reproduction:** The second managed command above runs `test_real_offer_and_interpretation_payloads`, which passes and captures real R15/R9 payloads. Then run:

```sh
node /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/l4/render-real-offer.mjs
```

Literal output (`l4/render-real-offer.log`):

```text
real R15 campaign keys=brief_id,brief_version,campaign_id,interpretations,shortlist_version
API reads=/regeneration-offers/{event_id}
saved brief objective=Orbelle skincare
offer renders objective=false
saved criterion label=Brand mention
offer renders criterion label=false
offer criterion elements=0
offer links=/tasks/{task_id},/?view=shortlist&campaign={campaign_id}&shortlist={shortlist_id},/?view=interpretation&campaign={campaign_id}&brief={brief_id}
```

**Instances found:** The changed installed-behavior claim is `docs/local-review.md:378`. The broader paragraph at `:382` also promises accounting links, while this offer renderer has none, but this finding relies only on the directly reproduced missing brief/criteria claim. The similar user-guide instruction to inspect the current brief/profile can be fulfilled by following the open-brief link and is not claimed as another defect.

**Baseline:** Not pre-existing. At `5460afe`, `src/smi_review/inbox_views.py:57` calls `brief_summary(current)` and `:62` renders each generated `profile_summary`; the old offer had the content the documentation described. S12 removes that renderer and keeps the claim in its updated new-screen paragraph. Not on the decided list.

