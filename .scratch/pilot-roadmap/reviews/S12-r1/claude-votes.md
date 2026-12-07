# S12 review round 1 — blind votes (claude-1, claude-2)

Each section copies one vote file from votes/ unchanged. Each voter was a fresh independent general-purpose subagent with no inherited context. The voters' probes and logs are in votes/C<n>-claude-<k>/. The votes for C1–C4 and C5 claude-1 were cast under the previous lead; the other 11 votes were cast in this session.

<!-- source: votes/C1-claude-1.md -->
# C1 — claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC1 makes `expected_head` an R4 command-body field; AC2 requires same request ID plus changed body to return 409 `conflict` with the command's request-conflict reason.
- At pinned HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`, `src/smi_review/decisions/commands.py:250` skips head validation for a recorded comparison request; line 254 passes no head into the owner.
- `src/smi_campaigns/store.py:363` hashes brief, method, interpretation, synthetic visibility and age, omitting the sent head. The prior row therefore matches after the head changes.
- Own probe: `votes/C1-claude-1/probe.py`, real F12 producers and loopback public HTTP, no owner stubs, no SQL tampering, no live provider calls.
- Managed DB run `review-20261207194644-45914` exited 0; literal output in `votes/C1-claude-1/probe.log`:
```text
first 200 {"comparison_id": "0fd97026-a719-4dd2-907e-285a76d4516b", "status": "prepared"}
exact_retry 200 {"comparison_id": "0fd97026-a719-4dd2-907e-285a76d4516b", "status": "duplicate"}
changed_head_same_id 200 {"comparison_id": "0fd97026-a719-4dd2-907e-285a76d4516b", "status": "duplicate"} error None
rows_unchanged_after_retries True
changed_head_new_id 409 conflict brief_version_conflict expected 2 current 1
AC2_CHANGED_BODY_VIOLATION_CONFIRMED True
```
- This is a reachable public command input and an explicit AC2 failure, hence BLOCKER under REVIEW.md. The adapter is new in the product range; the omission is not excused by the older owner interface.
- No full-suite rerun; staged records report the expected guard stop and the serial full-suite log reports 5,950 passed. Database slot released after the probe.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true,"evidence":"votes/C1-claude-1/probe.log","run_id":"review-20261207194644-45914"}


<!-- source: votes/C1-claude-2.md -->
# C1 — claude-2

Vote: **REAL**
Severity: **BLOCKER**
Own reproduction: **true**

Evidence:
- AC1 R4 requires a brief-version `expected_head`; the command-body definition includes it. AC2 requires a changed body on the same request ID to return 409 `conflict` / `comparison_request_conflict`; only the same body is a duplicate.
- At pinned HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`, `src/smi_review/decisions/commands.py:250–256` skips replay head checks and does not pass the sent head to `prepare_current_comparison`; `src/smi_campaigns/store.py:362–370` hashes no head and returns the prior comparison.
- Independently ran `votes/C1-claude-2/probe.py` through the required `dbtest_lock.sh --managed review -- uv run --locked --no-sync python` wrapper after an explicit slot grant; managed run `review-20261207194706-46666`. Full captured output: `votes/C1-claude-2/probe.log`.
- Real reachable input: F12 built by the normal ingestion/publication owners, R1 creation, then public loopback HTTP R4 requests; no row tampering or substituted owner. Same target, payload and request ID; only head changes 1 → 2.
- Literal output:
```text
new_request_head_2 409 {'code': 'conflict', 'phase': 'command', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': 'brief_version_conflict', 'expected_head': 2, 'current_head': 1}
first_head_1 200 {'status': 'prepared', 'comparison_id': '7f287dd5-1e65-4b8c-8e43-4989d066899f'}
exact_replay_head_1 200 {'status': 'duplicate', 'comparison_id': '7f287dd5-1e65-4b8c-8e43-4989d066899f'}
changed_replay_head_2 200 {'status': 'duplicate', 'comparison_id': '7f287dd5-1e65-4b8c-8e43-4989d066899f'} None
changed_replay_rows_unchanged True
AssertionError: AC2 requires HTTP 409 for changed expected_head
```
- The new-request control proves head 2 is parsed and meaningful. The changed-body replay fails AC2, so REVIEW.md assigns BLOCKER. The old comparison owner lacked an expected-head argument; the new R4 adapter introduces this contract mismatch.
- Full suite was not rerun; staged records report the expected guard stop and the staged summary reports 5950 Python / 95 Node passes. Source remained clean. Database slot released after the single probe.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true,"probe":"votes/C1-claude-2/probe.py","log":"votes/C1-claude-2/probe.log","run_id":"review-20261207194706-46666"}


<!-- source: votes/C2-claude-1.md -->
Vote: REAL
Severity: BLOCKER

Evidence:
- Candidate C2; voter claude-1; own_repro=true; pinned source 1319fb516133bfeb9d09c196c51f544e5a0722e0.
- AC2 says one request ID names one command in the workspace; another command must receive 409 with its request-conflict reason and unchanged rows.
- AC9 allows R7 to record a missing admission and otherwise return the current disposition; it does not exempt successful admissions from AC2's workspace identity rule.
- `src/smi_review/decisions/commands.py:332`–336 checks existing ownership, then drops R7's request ID; `src/smi_tasks/campaigns/__init__.py:108`–118 accepts no request ID and therefore claims none.
- Independent public-HTTP reproduction uses documented F12-tiktok and the OSError admission seam, with normal producers and simulated external I/O; real input under REVIEW.md, no SQL tampering.
- Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/votes/C2-claude-1/probe.py`.
- Explicit DB slot granted; managed run `review-20261207194731-47350`, exit 0; slot released afterward. Own log: `votes/C2-claude-1/probe.log`.
- Literal output:
```text
R5: 200 not_recorded
R7: 200 {"disposition": {"reason": null, "status": "submitted", "task_id": "56725688-f7e4-43ef-80f4-94841c12cf0e"}}
request ownership immediately after R7: []
R1 with completed R7 ID: 200 created error= None
changed tables: ['campaign_briefs', 'campaigns']
Original R7 replay after R1: 409 shortlist_request_conflict
```
- R7-to-R1 is independently proven; all R7 executions share the missing claim, while later commands consult the same claim reader. Other later-command permutations were not executed.
- This is serial, so the decided concurrent-first-submission limit does not apply. The command adapter and R7 are new in the scoped diff, not pre-existing.
- BLOCKER follows REVIEW.md because acceptance criterion AC2 fails. No full suite or live providers were run; staged suite evidence is independent of this probe.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true,"evidence":"votes/C2-claude-1/probe.log","run_id":"review-20261207194731-47350"}


<!-- source: votes/C2-claude-2.md -->
# C2 — claude-2

Vote: REAL
Severity: BLOCKER

Evidence:
- AC2 explicitly requires one request ID to name one command in the workspace; another command reusing it must return HTTP 409 with its request-conflict reason and leave rows unchanged.
- AC9 permits repeated admission recovery; it does not exempt a successful R7 from workspace command identity.
- `src/smi_review/decisions/commands.py:332–336` checks existing ownership, then calls admission without passing or saving `request_id`; `src/smi_tasks/campaigns/__init__.py:108` likewise takes no request ID.
- Independently reproduced on pinned HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`, managed run `review-20261207194848-49075`, exit 0.
- Real documented input: F12-tiktok built by normal owners, public loopback HTTP, contract OSError seam on the first admission; R7 actually writes the recovered disposition/task before R1 runs serially.
- Own probe: `C2-claude-2/probe.py`; log: `C2-claude-2/probe.log` (both beside this vote).
- Literal output:
```text
R5 first admission: 200 not_recorded
R7 recovered admission: 200 submitted task present=True
R7 request identity records: []
R1 reusing R7 ID: 200 {"brief_id": "ad676810-d5ba-4e2f-b5a5-de6547cda801", "brief_version": 1, "campaign_id": "994a9f8d-6b73-4d5f-8d1a-68737adde6d4", "status": "created"} error=null
Database changed: True
```
- Expected R1: 409 `conflict`, reason `campaign_request_conflict`, database unchanged. The known concurrent-first-submission limit cannot explain this serial result.
- The same missing R7 record affects all later command identity checks; independently executed R7→R1 only. No full-suite rerun or live provider call. Database slot released.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true,"artifact":"votes/C2-claude-2/probe.log"}


<!-- source: votes/C3-claude-1.md -->
# C3 — claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC5 explicitly states: “The read writes nothing and performs no assessment.” E40 applies the no-write expectation to every S12 GET, including after restart. No binding constraint grants a retention-purge exception.
- Pinned source HEAD verified: `1319fb516133bfeb9d09c196c51f544e5a0722e0`.
- `src/smi_campaigns/reads.py:822` calls `_purge` in `_open_comparison`; both new reads enter this helper (`read_comparison_page:994`, `read_shortlist_view:1033`). The connection context commits the updates in `store.py:659-665`.
- Independent probe: `votes/C3-claude-1/expiry_http_probe.py`; managed run `review-20261207194944-50207`, exit 0. Full wrapper invocation is the standard `dbtest_lock.sh --managed review -- uv run --locked --no-sync python <probe>` with `PYTHONDONTWRITEBYTECODE=1`.
- Real input: F12's normal ingestion/publication owners received a `SourcePolicy` expiring in 30 seconds; two campaigns were recommended before expiry. No policy SQL tamper or live provider calls. A new app instance served each expired read over loopback HTTP.
- Literal output (retained tuple = non-null candidate bodies, non-null selection reasons):
  `R13 unexpired control: HTTP 200; retained (4, 4) -> (4, 4)`
  `R14 unexpired control: HTTP 200; retained (4, 4) -> (4, 4)`
  `Waiting for genuine policy expiry (29.0s); no source-policy SQL mutation`
  `R13 after app restart/expiry: HTTP 200 governed; retained (4, 4) -> (0, 0); database changed=True`
  `R14 after app restart/expiry: HTTP 200 governed; retained (4, 4) -> (0, 0); database changed=True`
- Log: `votes/C3-claude-1/expiry_http_probe.log`. Both route instances were independently exercised on separate comparisons; the first GET did not pre-purge the second comparison.
- The purge mechanism predates S12; the new read paths violate S12's explicit no-write acceptance requirement. Withholding expired values remains required, but does not authorize persisted mutations on GET.
- Full suite was not rerun; staged evidence reports 5950 passing tests. No source files were modified; database slot released after the probe.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true,"probe":"votes/C3-claude-1/expiry_http_probe.py","log":"votes/C3-claude-1/expiry_http_probe.log","pre_existing":true}


<!-- source: votes/C3-claude-2.md -->
Vote: REAL
Severity: BLOCKER
Candidate: C3
Voter: claude-2

Evidence:
- AC5 explicitly requires: “The read writes nothing and performs no assessment.” E40 applies no-write behavior to every S12 GET, including restart. Binding constraints give no retention exception.
- At pinned HEAD 1319fb516133bfeb9d09c196c51f544e5a0722e0, `src/smi_campaigns/reads.py:822` invokes `store._purge` within the committing transactions of both R13 and R14; `store.py:662-664` updates candidate bodies and saved selection reasons.
- Own independent probe used normal ingestion/publication and public HTTP R1/R5, a legitimate expiring SourcePolicy, real waiting, application restart, then separate R14 and R13 GET cases. No stored-policy tamper or live provider.
- Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync python /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/votes/C3-claude-2/expiry_probe.py`
- Managed run `review-20261207195103-52197`, exit 0; database slot granted before execution and released after completion.
```text
R14 after restart: HTTP 200 governed
R14 expired before GET: True
R14 stored before={'bodies': 4, 'reasons': 4, 'withdrawn': 0}; after={'bodies': 0, 'reasons': 0, 'withdrawn': 4}
R14 changed tables=['comparison_candidates', 'field_assertions', 'knowledge_assertions', 'shortlist_selections', 'source_observations']
R13 after restart: HTTP 200 governed
R13 expired before GET: True
R13 stored before={'bodies': 4, 'reasons': 4, 'withdrawn': 0}; after={'bodies': 0, 'reasons': 0, 'withdrawn': 4}
R13 changed tables=['comparison_candidates', 'field_assertions', 'knowledge_assertions', 'shortlist_selections', 'source_observations']
```
- Input is reachable through the supported source-policy lifecycle; expiry itself needs no SQL manipulation. BLOCKER follows the REVIEW.md rule for a failed acceptance criterion, rather than treating required retention cleanup itself as unintended data loss.
- Baseline `5460afe` already has the purge in `store.py:659-664`; the new S12 governed routes and explicit no-write promise expose the pre-existing side effect. Existing campaign docs describe synchronous cleanup, but cannot grant an exception absent from binding AC5/E40.
- Full suite was not rerun; staged full-suite evidence reports 5950 passed. Check records stop at the expected approved guard changes. Own probe/log: `votes/C3-claude-2/expiry_probe.py`, `votes/C3-claude-2/expiry_probe.log`.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true,"input":"real","pre_existing":true,"probe":"votes/C3-claude-2/expiry_probe.py","log":"votes/C3-claude-2/expiry_probe.log","run_id":"review-20261207195103-52197"}


<!-- source: votes/C4-claude-1.md -->
# C4 — claude-1

Vote: REAL
Severity: MINOR

Evidence:
- Reviewed pinned HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`; no source changes.
- AC13 documents all decision ID query keys and requires a noncanonical UUID to show not-found without an API request. No binding constraint exempts auxiliary IDs.
- `decision-ui.mjs:21–29` marks every malformed ID `invalid`; `decisions.mjs:66–74` checks only `view` globally, then delegates to screen-specific subsets. An invalid default campaign returns without rendering not-found.
- Independently ran `node /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/votes/C4-claude-1/probe.mjs` (exit 0).
- The probe uses the actual `mountDecisions`, `createApi`, i18n and freshness modules, repository DOM fixtures, and mocked HTTP 503 responses; it records real API-adapter fetch attempts. No database/provider contacted.
- Literal output: `{"name":"primary control","search":"?view=shortlist&shortlist=oops","invalidKeys":["shortlist"],"calls":[],"notFound":true,"briefForm":false}`
- Literal output: `{"name":"shortlist auxiliary","search":"?view=shortlist&shortlist=22222222-2222-4222-8222-222222222222&brief=oops","invalidKeys":["brief"],"calls":["GET /api/v1/shortlists/22222222-2222-4222-8222-222222222222"],"notFound":false,"briefForm":false}`
- Literal output: `{"name":"new invalid campaign","search":"?view=new-brief&campaign=oops","invalidKeys":["campaign"],"calls":[],"notFound":false,"briefForm":true}`
- Literal output: `{"name":"default invalid campaign","search":"?campaign=oops","invalidKeys":["campaign"],"calls":[],"notFound":false,"briefForm":false}`
- Own `probe.log` also confirms comparison, offer, interpretation, history and edit-brief branches issue reads with malformed auxiliary IDs; all lack not-found.
- These query strings are reachable through the documented browser URL interface. Severity MINOR: rare malformed navigation; no demonstrated data mutation or corruption.
- Full suite was not rerun; staged GF1 evidence reports 5950 Python passes and 95 Node passes, with expected approved guard refusals. Database slot neither requested nor held.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"votes/C4-claude-1/probe.log","db_slot_held":false}


<!-- source: votes/C4-claude-2.md -->
Vote: REAL
Severity: MINOR
Candidate: C4
Voter: claude-2

Evidence:
- Independently ran the bundled router/screens and real createApi transport at pinned HEAD `1319fb516133bfeb9d09c196c51f544e5a0722e0`; fetch was intercepted, so no network/provider/database was contacted.
- Contract AC13: “A value that is not a canonical UUID shows the not-found text without an API request.” No binding constraint limits this requirement to primary IDs.
- `src/smi_review/static/client/decision-ui.mjs:20–29` correctly marks malformed IDs `invalid`; `decisions.mjs:66–75` does not guard all those IDs before dispatching each screen.
- Independent reproduction command: `node /Users/makinarocks/smi-h2/outputs/review/36da23197f6547e5a8117f57074f7032/dispatches/S12-r1-review/votes/C4-claude-2/reproduce.mjs` (exit 0).
- Literal output for one representative case:
  `{"name":"shortlist auxiliary brief","query":{"view":"shortlist","campaign":null,"brief":"invalid","interpretation":null,"comparison":null,"shortlist":"22222222-2222-4222-8222-222222222222","offer":null},"calls":[["GET","/api/v1/shortlists/22222222-2222-4222-8222-222222222222"]],"notFound":false,"form":false}`
- Also independently reproduced comparison/interpretation, offer/shortlist, interpretation/comparison, campaign/brief and edit-brief/offer malformed auxiliary IDs: all issued reads and none showed not-found.
- `?view=new-brief&campaign=oops` rendered a brief form; `?campaign=oops` rendered no not-found text. Both sent zero API requests.
- Primary-ID controls `?view=shortlist&shortlist=oops` and `?view=edit-brief&campaign=oops` both showed not-found and sent zero API requests.
- Full literal output: sibling `C4-claude-2/reproduce.log`. Final line: `Confirmed: eight malformed query cases bypass not-found; two primary-ID controls show it. No network/database/provider used.`
- These are real address-bar inputs in the documented query language; MINOR reflects rare malformed navigation, without demonstrated lost state or incorrect saved decisions. The router is new in the product diff, so this is not pre-existing.
- Used staged suite/check evidence; did not rerun the full suite or perform browser/layout checks. No database slot requested or held. Source was not modified.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


<!-- source: votes/C5-claude-1.md -->
# C5 — claude-1
Vote: REAL
Severity: MINOR

Evidence:
- Pinned source HEAD: `1319fb516133bfeb9d09c196c51f544e5a0722e0`.
- AC5's stored-value rule and `docs/local-review.md:83` require a wrong-type stored key to produce HTTP 200 with an unreadable projection, preserving the other keys; E24 identifies `candidate_body_unreadable`.
- `src/smi_campaigns/reads.py:745–748` admits `source_dates: null` and dictionaries with missing, boolean or malformed `captured_at`; `:921–929` then invokes `coverage.assess` on those admitted bodies.
- Both new governed reads call `_statement_inputs`, hence `_freshness`; the validator and read-time recomputation are absent at the ticket base.
- Own reproduction was core-only: execute the unchanged pinned validator definitions via AST and the actual coverage module; no database access. Command: `PYTHONDONTWRITEBYTECODE=1 python3 votes/C5-claude-1/probe_core.py` (path relative to OUT).
- Literal output (`votes/C5-claude-1/core-stdout.log`):
```text
captured_bool readable=True AttributeError: 'bool' object has no attribute 'replace'
captured_missing readable=True KeyError: 'captured_at'
captured_invalid readable=True ValueError: Invalid isoformat string: 'x'
dates_null readable=True TypeError: 'NoneType' object is not iterable
captured_null_control readable=True unknown_capture_candidates=1
future_offset_control readable=True unknown_capture_candidates=1
wrong_list_type_control readable=False
```
- Independent PostgreSQL/loopback HTTP probe was prepared as `votes/C5-claude-1/test_dates.py` but NOT RUN: no explicit DB-slot grant arrived. The claimed whole-route 503 on R13/R14 relies on C5's cited `l2/probe2-stdout.log` evidence and the verified shared call path.
- Normal producer `src/smi_campaigns/comparison.py:118–119` supplies valid date records; these failures require synthetic stored-data tampering, so severity is MINOR. Full suite was not rerun; staged evidence reports 5950 passed. No source edits or DB slot acquired/held.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"own_repro_scope":"core-only; PostgreSQL/HTTP not run without DB-slot grant; route status relies on candidate evidence","probe":"votes/C5-claude-1/probe_core.py","log":"votes/C5-claude-1/core-stdout.log"}


<!-- source: votes/C5-claude-2.md -->
# C5 — claude-2
Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Code at pinned head: src/smi_campaigns/reads.py:745-748 `_readable_candidate_body` accepts `source_dates` None or any list of dicts, with no check on `captured_at`. reads.py:921-929 `_freshness` then passes the body to `coverage.assess` (coverage.py:31-34): `d['captured_at'].replace(...)`, `fromisoformat`, `d > assessed_at`, iteration of `body['source_dates']`. Any bad shape raises; the route answers 503.
- Requirement: contract AC5 ("all S12 reads"): a stored value with "a key [that] has the wrong type" is read with HTTP 200 and `{"state":"unreadable","code":...}`, and the other keys stay. docs/local-review.md:83 says the same. E24 gives `candidate_body_unreadable` for the R13 item. Catalog C3.7 says a source time with no UTC value is an unknown input, "never an exception".
- Own probe: votes/C5-claude-2/test_c5_dates.py, run through the managed wrapper (run review-20261207202015-63982, exit 0, log votes/C5-claude-2/probe-stdout.log). Setup: real F12 owners. Then an SQL jsonb_set on body.source_dates of candidate position 0 (eligible). Literal output:
  untampered R14 200 R13 200
  source_dates null comparisons 503 {'code': 'unavailable', ... 'reason': None}
  source_dates null shortlists 503 {'code': 'unavailable', ...}
  source_dates [{}] comparisons 503 / shortlists 503
  source_dates [{"captured_at": 5}] comparisons 503 / shortlists 503
  source_dates [{"captured_at": "not-a-date"}] comparisons 503 / shortlists 503
  source_dates [{"captured_at": "2026-01-01T00:00:00"}] comparisons 503 / shortlists 503   (naive time: extra shape, not in the candidate)
  source_dates [1] comparisons 200 ('item.judgments=', {'state': 'unreadable', 'code': 'candidate_body_unreadable'}); shortlists 200
  source_dates "x" comparisons 200 (candidate_body_unreadable); shortlists 200
  restored R13 200 R14 200
- The controls `[1]` and `"x"` show the documented unreadable path. A list of dicts with a bad `captured_at` skips that path, so the whole R13 page and the R14 read fail with 503. All other candidates and keys are lost.
- Baseline: 5460afe reads.py has no `assess`/`_freshness` call, so the read path is new in S12 (confirmed with `git show`).
- Severity: synthetic only. The only producer is comparison.py:118. It always writes a list of dicts with `captured_at` copied from the manifest, which is an aware DB time or null (null is handled). No tree file or user path makes these shapes, so the severity is MINOR (REVIEW.md: synthetic input is MINOR at most).
- Not run: the full suite (staged record used). No live provider was called.
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


<!-- source: votes/C6-claude-1.md -->
# C6 — claude-1
Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Requirement: contract AC5 "Stored values (all S12 reads): ... A stored value is unreadable when the loader cannot decode it (an integer of more than 4,300 digits) ... or when a key has the wrong type ... The read then returns 200 and puts {state: unreadable, code}"; docs/local-review.md:83 states the same for every S12 read. Catalog C3.7 requires covering existing owner loaders that decode in the driver.
- Code at 1319fb5: new R12 (history.py:97 -> CampaignStore.read_interpretation, store.py:160-175, `SELECT i.*,b.version,b.document` decoded by psycopg) and R15 / R14 successor path (history.py:115, governed.py:144 -> regeneration_offer -> read_shortlist_context store.py:798-815, `b.document,b.executable_profile` decoded by psycopg). Both owner SELECTs are identical at base 5460afe (PRE-EXISTING loaders); the R12/R14/R15 routes calling them are new in S12. history.py:100 iterates `profile.get('criteria', ())` with no type check (new).
- Own probe: votes/C6-claude-1/test_c6_probe.py, run via dbtest_lock.sh --managed review (2 passed); log votes/C6-claude-1/probe-stdout.log. Literal output:
  PROBE R12 baseline 200 ok
  PROBE R9 control brief.document=5000digits (safe loader) 200 ok
  PROBE R12 campaign_briefs.document=5000digits 503 {'code': 'unavailable', ..., 'reason': None}
  PROBE R12 campaign_criteria_interpretations.configuration=5000digits 503 {... 'unavailable' ...}
  PROBE R12 campaign_criteria_interpretations.configuration=4300digits-control 200 ok
  PROBE R12 campaign_criteria_interpretations.usage=5000digits 503 {... 'unavailable' ...}
  PROBE R12 campaign_criteria_interpretations.executable_profile=5000digits 503 {... 'unavailable' ...}
  PROBE R12 executable_profile.criteria=null 503 {... 'unavailable' ...}
  PROBE R15 campaign_briefs.document=5000digits 503 / R14 same 503
  PROBE R15 campaign_briefs.executable_profile=5000digits 503 / R14 same 503
  PROBE R15 restored 200 ok / R14 restored 200 ok
- Extra: R12 with campaign_briefs.document = a 4,300-digit integer (wrong type, decodable) is also 503 (store.py:171 `.get` on int), so the wrong-type clause fails too.
- Contrast: R9 reads the same tampered brief through the safe ::text loader and returns 200, so the new rule exists but R12/R14/R15 bypass it.
- Severity: input exists only after a SQL tamper (no owner or user path writes these values) -> synthetic -> MINOR at most per REVIEW.md. Loader defect is PRE-EXISTING; its exposure through the new S12 reads and the criteria:null iteration are new.
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


<!-- source: votes/C6-claude-2.md -->
# C6 — claude-2
Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Requirement: contract line 112 "Stored values (all S12 reads): ... unreadable when the loader cannot decode it (an integer of more than 4,300 digits) ... The read then returns 200 and puts {"state":"unreadable","code":<code>}"; docs/local-review.md:83 states the same for every read; catalog C3.7 asks for every loader on the read path, including owner loaders that decode in the driver.
- Code at 1319fb5: R12 (history.py:97) calls CampaignStore.read_interpretation (store.py:164-175, `SELECT i.*,b.version,b.document`, driver jsonb decode); R15 (history.py:115) and R14 _successors (governed.py:144) go through regeneration_offer -> store read with b.document/b.executable_profile selected as jsonb (store.py:798-815) plus read_interpretation per succeeded interpretation. R9 uses reads.py `::text` + _decode and is safe. history.py:100 `profile.get('criteria', ())` iterates a stored null.
- Own probe (synthetic SQL tamper, real PostgreSQL, simulated I/O, via dbtest_lock.sh --managed review):
  votes/C6-claude-2/test_c6_probe.py, log votes/C6-claude-2/probe-stdout.log (2 passed). Literal lines:
  C6PROBE R12 baseline 200 ok
  C6PROBE R12 whole campaign_criteria_interpretations.usage=5000-digit 503 {'code': 'unavailable', ..., 'reason': None}
  C6PROBE R12 whole campaign_criteria_interpretations.configuration=5000-digit 503 {'code': 'unavailable', ...}
  C6PROBE R12 whole campaign_criteria_interpretations.executable_profile=5000-digit 503 {'code': 'unavailable', ...}
  C6PROBE R12 whole campaign_briefs.document=5000-digit 503 {'code': 'unavailable', ...}
  C6PROBE R9 control same tamper campaign_briefs.document 200 {'document': {'state': 'unreadable', 'code': 'campaign_brief_unreadable'}, ...}
  C6PROBE R12 executable_profile.criteria=null 503 {'code': 'unavailable', ...}
  C6PROBE R15 baseline 200 ok
  C6PROBE R15 leaf campaign_briefs.document{objective}=5000-digit 503 {'code': 'unavailable', ...}
  C6PROBE R14 source shortlist same tamper 503 {'code': 'unavailable', ...}
- So R12/R15/R14 return 503 where the contract requires 200 with the unreadable sentinel; R9 shows the safe path exists but the new compositions bypass it.
- Severity: input only reachable by SQL tamper (no owner/user path writes a >4,300-digit integer or criteria:null), so synthetic -> MINOR at most per REVIEW.md.
- Pre-existing note: the driver-decoding owner loaders exist at 5460afe; the S12 routes newly expose them under the new contract, and the criteria:null iteration at history.py:100 is new code.
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


<!-- source: votes/C7-claude-1.md -->
# C7 — claude-1
Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Requirement: contract Definitions "Text cut" applies only to "a JSON string that is not an ID, code, enum value or date"; R9 "returns the exact brief version: original human `document`". `decisions/text.py:cut` docstring also says dates are never cut.
- Code: `History.brief` (decisions/history.py:73) runs `cut(data)` over the whole R9 document; `cut` = `workspace.excerpt`, whose `_text_key` (workspace.py:42-45) exempts `*_id`, `*_at` and `_EXEMPT` names only, so `publication_from`/`publication_to` are treated as text. R1 has no length bound on these fields (commands.py TEXT_BOUNDS omits them) and `window_time` uses `datetime.fromisoformat`, which accepts an arbitrarily long fraction.
- Own probe: votes/C7-claude-1/test_c7_probe.py, run once via dbtest_lock.sh --managed review (run review-20261207202144-67212, source_sha 1319fb5). Log: votes/C7-claude-1/probe.log. Literal output:
    cwd .../tree head 1319fb516133bfeb9d09c196c51f544e5a0722e0
    python parses sent value as 2025-01-01 00:00:00.111111+00:00
    R1 status 200
    R9 status 200 sent len 3026 returned len 2000 equal False truncated_fields ['publication_from'] tail '111111111111'
    returned parses as 2025-01-01 00:00:00.111111 tzinfo None
    control R1 200 R9 2025-01-01T00:00:00+00:00
- So an admitted, timezone-aware brief date comes back from the exact brief read as a different string that has lost its timezone (now a naive datetime, which `window_time` would refuse with brief_window_requires_timezone). This contradicts the date exemption of the cut rule.
- Input is real (public R1 JSON body / brief form date text field; no SQL tamper), but a 3,000-digit fraction is pathological -> rare reachable input -> MINOR per REVIEW.md scale. Normal dates are not affected (control).
- Not run myself: R13/R14 `time_window` spellings (500-point bound); I confirm only by source reading that they use the same `excerpt` rule.
- Baseline note agreed: `excerpt` date-key omission predates S12 (5460afe), but the R9 exact-brief adapter and its contract are new in S12.
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


<!-- source: votes/C7-claude-2.md -->
# C7 — claude-2
Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Requirement: contract Definitions "Text cut" applies only to a JSON string "that is not an ID, code, enum value or date"; AC8 says R9 returns the exact original human brief `document`. The docstring of `src/smi_review/decisions/text.py:13-17` also says "dates are never cut".
- Code: `check_brief` (src/smi_review/decisions/commands.py:73-101) sets no length bound on `publication_from`/`publication_to`. `window_time` (src/smi_campaigns/contracts.py:27-35) accepts a fraction of any length. R9 (`src/smi_review/decisions/history.py` `History.brief`) keeps out only `original_input` and runs `cut(data)`. `_text_key` (src/smi_review/workspace.py:42-45) exempts `*_id`/`*_at` and `_EXEMPT`, not `publication_from`/`publication_to`.
- Own probe: votes/C7-claude-2/test_c7_probe.py. It sends public R1 over the F12 fixture with publication_from = '2025-01-01T00:00:00.'+'1'*3000+'+00:00' and publication_to = '2026-01-01T00:00:00.'+'2'*2500+'Z', then calls R9 live and again after a restart.
  Run: dbtest_lock.sh --managed review (run review-20261207202208-67932, pinned 1319fb5); log in votes/C7-claude-2/probe_db.log. Literal output:
    R1 status 200 reason None
    live R9 status 200 from sent 3026 returned 2000 to sent 2521 returned 2000 truncated_fields ['publication_from', 'publication_to']
    live from tail '111111111111' equal False
    live returned from refused by window_time: EvidenceError brief_window_requires_timezone
    restart R9 status 200 from sent 3026 returned 2000 to sent 2521 returned 2000 truncated_fields ['publication_from', 'publication_to']
    stored publication_from lengths [3026]
- Result: the owner stores the exact value. R9 returns a different string with no time zone, and the owner's own `window_time` refuses that string. The "exact brief" read therefore does not round-trip an admitted date, and an edit-brief client that resends the R9 document gets an invalid window. Both window fields are affected. I confirmed both; the candidate route-reproduced only `publication_from`.
- Reachability: a person can type this real input into the documented R1 JSON body or the brief form's publication date text field. No tamper is needed. But a date with thousands of fraction digits is a rare, hostile value, so this is MINOR (REVIEW.md: wrong result on a rare reachable input). Two fixes both satisfy the contract: bound or normalize the date on write, or exempt the date keys from the cut. I did not check R13/R14 `time_window` (500-code-point cut) myself; I accept it only from reading the source.
- Baseline note: the excerpt omission is in the S10 code before S12, but R9 and its exact-read clause are new in S12, so this instance is in range.
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


<!-- source: votes/C8-claude-1.md -->
# C8 — claude-1
Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- Own probe votes/C8-claude-1/test_c8_probe.py, run once via dbtest_lock.sh --managed review (log votes/C8-claude-1/run.log), pinned HEAD 1319fb5.
  Real path: build_f12(large=12), R1 with 50 brand_mention criteria (labels at the AC8 bound), R5 deterministic, R14 through the API.
- Worst case (50 labels of 500 `😀`), literal output:
  R5 200 {'status': 'generated', ..., 'disposition': {'status': 'not_needed', ...}}
  R14 status 500 bytes 374 error {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
- Control (same 50 criteria, labels of 10 `😀`): R14 status 200 bytes 282894; selected 16; 50 judgments per item,
  keys ['criterion_id','label','reason','required','review_status','state','support_ids','unknown_handling']; rationale 16540 bytes per item.
- Cause: src/smi_campaigns/reads.py:1065 `'rationale': ... body['judgments']` copies every judgment, with its full label, into
  every selected item. The 500-code-point cut (governed.py:176 cut(...GOVERNED_CUT)) bounds each value, not the 50 x items product.
  500 `😀` labels add ~98 KB per item, so 16 items exceed MAX_BYTES 1,048,576 (src/smi_review/api/contracts.py:15).
- Requirement: AC8 admits 50 criteria with labels of 500 code points; AC6 names this as the "largest valid input" and S12-G2 put
  criteria once at the top of R13 to fit 1 MiB. AC5/AC13 require R14 to reopen the saved shortlist; E13 (C2.10) asks R14 200 and
  body <= 1 MiB for the worst shortlist; catalog C2.10 asks one budget for the whole response at the worst admitted input.
  Here R5 saves (200) but R14 can never open that shortlist: the shortlist view of AC13 is unusable for this campaign.
- Input is real: normal R1/R5 path, no tamper, no synthetic support.
- Severity reasoning: MAJOR ("wrong result on a reachable input the contract covers"). The named E13 rows (3 criteria) pass, so I
  do not grade it BLOCKER; the failure needs criteria near the AC8 bounds. Inference only, not run: with 100 selected items
  (E13 shape) the 10-emoji control rationale alone (16.5 KB x 100) would also exceed 1 MiB.
- Skipped: ranked and human-curated revisions (same projection line; not run). No full suite, no provider call.

{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}


<!-- source: votes/C8-claude-2.md -->
# C8 — claude-2
Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- Code at 1319fb5: src/smi_campaigns/reads.py:1065 sets each selected item's `rationale` to the stored body['judgments'] (all criteria, with full
  `label`, `reason`, `required`, `unknown_handling`). src/smi_review/decisions/governed.py:176 cuts each value to 500 code points only; the
  product (criteria x selected items) is unbounded. src/smi_review/api/contracts.py:236-238 turns a body over the cap into 500 response_too_large.
- Contract: AC8/E62 admit 50 criteria with `label` up to 500 code points; AC5 says R14 reopens the saved shortlist; C2.10 (catalog row 10) needs
  the worst real page to give HTTP 200 under 1,048,576 bytes. AC6/S12-G2 already fixed this exact repetition for R13 (criteria once, judgments
  as IDs), but R14 still repeats the labels per item. E13 "worst shortlist" does not set the criteria count, so the tests miss it.
- Own probe (a different input from the hunter: 500 x '가' labels, 3 bytes each, not emoji):
  votes/C8-claude-2/test_c8_vote_probe.py, one run through dbtest_lock.sh --managed review (run review-20261207202320-70507), log votes/C8-claude-2/probe.log:
    [large=0 char='가'] R5 200 {'status': 'generated', ... 'version': 1, ...}
    [large=0] R14 status 200 bytes 457179
    selected count 4
    rationale entries 50 judgment keys ['criterion_id', 'label', 'reason', 'required', 'review_status', 'state', 'support_ids', 'unknown_handling']
    label len in rationale[0] 500
    per-item rationale bytes [89540, 89540, 89540, 86840]
    [large=12 char='가'] R5 200 {'status': 'generated', ... 'disposition': {'status': 'not_needed', ...}}
    [large=12] R14 status 500 bytes 374
    R14 error {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
- Input is real: a normal brief through R1 within the AC8 bounds, the F12 producers, and R5 deterministic. No tamper, no synthetic support.
  R5 saves the shortlist (200), but R14 cannot reopen it. About 90 KB per item means about 12 or more selected items exceed 1 MiB.
- Severity: MAJOR, not BLOCKER. The result is wrong on a reachable input that the contract covers (AC5 with the AC8 bounds and C2.10). The named
  AC5 rows (E13, E44, E51) and the S12 acceptance journeys pass at normal criteria sizes. Only an extreme but admitted combination fails.
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}


<!-- source: votes/C9-claude-1.md -->
# C9 — claude-1
Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- Requirement: contract AC3 last bullet: "`reason` is always one value of these lists or null." AC3 also says "503 `unavailable`, `same-read`, reason null: ... any reason outside these lists." src/smi_review/AGENTS.md says the same: "`reason` is a code of `REASONS` or null", and lists "a reason outside `REASONS`" as an antipattern.
- Code at 1319fb5: src/smi_review/decisions/faults.py:52-53 `if code.endswith('not_found'): return ApiFault(... 404 ..., detail={'reason': code})`. The code is not checked against NOT_FOUND_REASONS/REASONS.
- Producer: src/smi_knowledge/store.py:103 raises `knowledge_catalog_not_found`. CampaignStore._brief_document (src/smi_campaigns/store.py) calls it from start (R1) and revise_brief (R2).
- The R1/R2 parser only bounds `catalog_id` by length (commands.py:36 TEXT_BOUNDS 'catalog_id': 100), so an unknown catalog ID is a real, reachable user input.
- `git grep knowledge_catalog_not_found` finds the code only in src/smi_knowledge/store.py. It is not in faults.REASONS, and catalogs.mjs REASON_TEXT has no key for it.
- My own probe: votes/C9-claude-1/test_c9_probe.py. It uses the real F12 fixture and the loopback HTTP server, with an otherwise valid brief and catalog_id 'catalog-does-not-exist'. There is no mock and no DB tamper. It ran through dbtest_lock.sh --managed review, run review-20261207202348-71502. Literal output:
  C9PROBE R1 {"error": {"code": "not_found", "next_action": "retry-read", "phase": "command", "reason": "knowledge_catalog_not_found", "retry_kind": "same-read"}, "reason_in_REASONS": false, "status": 404}
  C9PROBE R2 {"error": {"code": "not_found", "next_action": "retry-read", "phase": "command", "reason": "knowledge_catalog_not_found", "retry_kind": "same-read"}, "reason_in_REASONS": false, "status": 404}
  1 passed, 1 warning in 2.10s
- I also reproduced R2. The hunter's R2 attempt was invalid; mine used a correct null target and expected_head 1.
- Note: AC3 also says "every reason that ends in `not_found`" is 404. So the correct status (404 or 503) is open to debate. The reason value is not: under either reading it must be a listed value or null. The emitted `knowledge_catalog_not_found` breaks the closed-list rule on both R1 and R2.
- Severity: this is a wrong result on a reachable, non-synthetic input that the contract covers (a mistyped or stale catalog ID). The client falls back to the `unavailable` text, so users see little harm. For that reason I vote MAJOR, not BLOCKER.
- Not pre-existing: faults.py and the S12 reason envelope do not exist at 5460afe. This is not in S12-decided.md.
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}


<!-- source: votes/C9-claude-2.md -->
# C9 — claude-2
Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- Requirement: contract AC3 says "`reason` is always one value of these lists or null" and "503 `unavailable` ... reason null: ... any reason outside these lists". src/smi_review/AGENTS.md:27 says "`reason` is a code of `REASONS` or null" and lists "a reason outside `REASONS`; an unmapped owner code" as antipatterns.
- Code: src/smi_review/decisions/faults.py:52-53 `if code.endswith('not_found'): return ApiFault(NOT_FOUND, 404, ..., detail={'reason': code})` forwards any *_not_found code. The invalid_ branch (:58-59) nulls unlisted codes, but this branch does not.
- Producer (real path): src/smi_knowledge/store.py:103 raises EvidenceError("knowledge_catalog_not_found"). CampaignStore._brief_document (src/smi_campaigns/store.py:63) calls it from start (R1) and revise_brief (R2).
- The code is not in REASONS. The client REASON_TEXT/catalogs.mjs has 0 matches for knowledge_catalog_not_found, so the client shows its generic unavailable text for a 404.
- Own probe: votes/C9-claude-2/test_c9_probe.py uses the real F12 fixture and the loopback HTTP server, with a valid brief that has catalog_id "catalog-does-not-exist" and no mocks. It ran through dbtest_lock.sh --managed review, run_id review-20261207202359-72140, log votes/C9-claude-2/probe.log:
  C9PROBE {"error": {"code": "not_found", "next_action": "retry-read", "phase": "command", "reason": "knowledge_catalog_not_found", "retry_kind": "same-read"}, "reason_in_REASONS": false, "route": "R1", "status": 404}
  C9PROBE {"error": {"code": "not_found", ..., "reason": "knowledge_catalog_not_found", ...}, "reason_in_REASONS": false, "route": "R2", "status": 404}
  1 passed, 1 warning in 1.91s
- This also reproduces R2 (expected_head 1, target null), which the hunter did not reproduce.
- Alternate reading considered: AC3's 404 bullet says "every reason that ends in not_found". Even if that pattern admits this code into the list, AC14/E34 then need a client catalog key for it, and there is none. So both readings have a mismatch: either the API emits a reason outside the closed list, or a listed reason has no client key.
- Severity: real user input (mistyped or unknown catalog ID) that the contract covers gives a wrong result. MAJOR, not BLOCKER: the status and code are sensible, and the client falls back without breaking.

{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}


<!-- source: votes/C10-claude-1.md -->
# C10 — claude-1
Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Claim: docs/local-review.md:378 (changed in 5460afe..0c9c029) says the offer screen (`view=offer`, R15) "shows the current human brief and executable criteria". At baseline the same sentence described /inbox/EVENT_ID/regenerate, which rendered them; S12 rewrote the sentence for the new screen but kept the claim.
- Code at 1319fb5: History.offer (src/smi_review/decisions/history.py, R15) returns only brief_id/brief_version/shortlist_version/campaign_id and interpretation IDs+times under `campaign`; openOffer (static/client/decision-results.mjs) reads only R15 and renders event, outcome, method, task/source links, heads, an "Open this brief" link, interpretation IDs, action history. No objective, no criteria.
- Own probe (votes/C10-claude-1/probe_c10_offer.py; run via dbtest_lock.sh --managed review, run review-20261207202502-73916; 1 passed): real F12-tiktok journey R1 -> R5 -> completed discovery task -> R15, rendered via the repo's tests/client/decisions-http.mjs harness (test_decisions_parity.screen) against the live loopback server. Literal output:
  R15 data keys=actions,campaign,event_id,method,outcome,source_shortlist_id,successor_shortlist_id,task_id
  R15 campaign keys=brief_id,brief_version,campaign_id,interpretations,shortlist_version
  R15 mentions objective=False
  R15 mentions criterion labels=[False, False, False]
  saved objective=Orbelle skincare | saved criterion labels=['Brand mention', 'Product mention', 'Fee']
  screen shows objective=False
  screen shows criterion labels=[False, False, False]
  screen criterion elements=0
  screen own texts=['Regeneration offer', ..., 'Current versions: brief 1, shortlist 1', 'Read the current state again', 'Open this brief', 'Criteria interpretations', 'Request history', 'The next action uses the human criteria only.', 'Regenerate and save a successor']
- Requirement: contract AC17/E29 require docs/local-review.md to state the installed behaviour of each changed public behaviour; REVIEW.md lists "Docs ... that state behaviour the code no longer has" as a finding. Real input (normal documented journey, no tampering).
- Severity MINOR: doc drift that misstates behaviour (REVIEW.md scale). The contract's R15 text ("current brief and heads") is satisfied by brief ID + heads, so no AC fails on the code side; the brief/criteria are reachable one click away via "Open this brief", which limits impact. Not on the decided list.
- Log: votes/C10-claude-1/probe_c10_offer.log.
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


<!-- source: votes/C10-claude-2.md -->
# C10 — claude-2
Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Claim: docs/local-review.md:378 (changed by S12) says the offer screen (`view=offer`, R15) "shows the current human brief and executable criteria". AC17/E29 require the AC17 files to state the installed behaviour.
- Code at the pinned head: history.py `offer()` (R15) builds `campaign` from only campaign_id, brief_version, shortlist_version, brief_id and interpretation IDs/recorded_at. It returns no objective, criteria or executable profile. decision-results.mjs `openOffer` reads only R15 and renders the heads plus an "Open this brief" link to view=interpretation.
- Own DB run (through dbtest_lock.sh --managed review, run review-20261207202513-74393), real PostgreSQL, F12-tiktok flow:
  tests/test_decisions_regeneration.py::test_e58_offer_then_one_successor_and_the_exact_repeat_is_duplicate
  tests/test_decisions_parity.py::test_e50_get_inbox_regenerate_is_the_offer_screen
  -> "2 passed, 1 warning in 5.07s". test_e58 asserts that R15 data.campaign == {campaign_id, brief_version: 1, shortlist_version: 1, brief_id, interpretations: []}, so the real R15 has no brief content. test_e50 (the offer screen parity) asserts no brief or criteria field.
- Own Node probe (votes/C10-claude-2/offer-probe.mjs, offer-probe.log). It mounts the repo client with an R15 payload in the shape that test_e58 asserts and records every API read:
  reads=/regeneration-offers/{E}
  criterion nodes=0
  links=/tasks/{T} | /?view=shortlist&campaign={C}&shortlist={S} | /?view=interpretation&campaign={C}&brief={B}
  text=Regeneration offer{E}Usable updateSaved methodDeterministic (unranked)Open the taskSource shortlist...Current versions: brief 1, shortlist 1Read the current state againOpen this briefCriteria interpretations{I}...Use this interpretationRequest history...
  The rendered screen has no objective text, no human criteria and no executable criteria. It shows only the version numbers and a link that opens them on a different screen.
- Baseline 5460afe src/smi_review/inbox_views.py: the old offer page called brief_summary(current) and profile_summary(...) for each interpretation. The doc sentence was true then and S12 made it false, so the defect is not pre-existing.
- Severity: this is documentation drift only. The brief and criteria are one click away and no data or authority is wrong, so the severity is MINOR. A possible PRODUCT DECISION reading (R15 "current brief" means identity only) applies to the API contract, not to this doc sentence about what the screen shows. The sentence is still inaccurate.
- I did not touch the source tree (git status is clean) and made no live provider calls.

{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


## All votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
