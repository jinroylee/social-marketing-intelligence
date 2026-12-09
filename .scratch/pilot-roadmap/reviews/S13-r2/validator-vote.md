# S13 review round 2 — Validator votes (blind third voter)

role: validator · generation: 05b495d6015d4d0c83cb0e700234492e · dispatch_id: S13-r2-validate

## Activation
```
$ pwd
/Users/makinarocks/smi-h2/sources/validator/05b495d6015d4d0c83cb0e700234492e/tree
$ git rev-parse HEAD
002bcebdc835ec1d2fae9ffcf1732b44b90a9a22      (= pinned SHA)
$ git branch --show-current
                                              (empty: detached HEAD)
```

## Method
- Product files at the tree equal code head 4f79402. I read the staged inputs (spec, contract, constraints, decided, r1 accepted, summaries, check records, full-suite log), REVIEW.md and templates/voter.md. I did not open any vote, hunt, candidate-C*, plan-gate, result or probe file, or any isolated path.
- My probes are in `/private/tmp/claude-501/s/500510391425/scratchpad/s13v/test_validator_probes.py` (scratchpad only). I ran them through `dbtest_lock.sh --managed validator`: `29 passed, 1 warning in 30.34s`. The probes print `VPROBE` lines and assert nothing. I quote these lines below.
- C14: I ran the four named E71 parameters in the managed runtime (`4 failed, 13 passed`) and a decoder-depth script (run `validator-20261210074804-41194`).
- I did not rerun the full suite. The record (4f79402, S13-r1fix: guard only, with the expected diagnostics) and the log (6301 passed) exist.

Common root causes:
- **Class A, R1-C5 residual** (C1, C2, C6, C11): an S13 public read composes an owner path that raises on a stored value of a wrong shape. One class instruction covers it; see C1.
- **Class B, AC7 closed projection** (C3, C4): stored text reaches a public body without a closed-shape check. One class instruction covers it; see C4.
- C5 is the same kind of problem, but the contract conflicts with itself, so it is a PRODUCT DECISION.

---

## C1 — Prepared-publication recovery with a tampered `coverage`: TR2 and TR4 answer 503
**Vote: REAL · MINOR · own_repro=true**
```
VPROBE C1 null owner AttributeError:'NoneType' object has no attribute 'get' TR2 503 unavailable TR4 503 unavailable
VPROBE C1 [1] owner AttributeError:'list' object has no attribute 'get' TR2 503 unavailable TR4 503 unavailable
VPROBE C1 7 owner AttributeError:'int' object has no attribute 'get' TR2 503 unavailable TR4 503 unavailable
VPROBE C1 "x" owner AttributeError:'str' object has no attribute 'get' TR2 503 unavailable TR4 503 unavailable
VPROBE C1 {"interpretation": "x"} owner TypeError:string indices must be integers, not 'str' TR2 503 unavailable TR4 503 unavailable
VPROBE C1 {} owner ok TR2 200 None TR4 200 None        (control)
```
Input: an F13 task completed by the worker. SQL sets it back to `publishing`/`publication_prepared` and then tampers `coverage`.
- `store.py:620-621` calls `attempt['task_coverage'].get('interpretation')` and indexes `interpretation['interpretation_ids']` without a type check.
- `store.py:574-579` catches only `EvidenceError`.

Severity: AC6 fails: "A stored JSON value of a wrong type … in the task row … reads as the empty value of its type or as the unreadable value …; TR4 answers HTTP 200". AC4 also fails: "TR2 answers HTTP 200". The input is synthetic: no producer writes a non-object coverage. So the severity is MINOR at most. The code is PRE-EXISTING (base `store.py:544-570`), but TR2 and TR4 are new reads that reach it.

**CORRECTION INSTRUCTION — Class A (covers C1, C2, C6, C11)**
- Behaviour to reach (S13-G20, AC4, AC6, AC5, S13-R1-C56): TR2 and TR4 answer HTTP 200 for each tamper below. A stored value of the wrong shape reads as the empty value or the unreadable value. AC5 keeps 404 for an unknown task ID only, and 400 for a bad request value only. Results for valid data do not change (AC13, the E29 literals). Layers:
  - (C1) `AcquisitionTasks.read_committed_publication` (`src/smi_tasks/store.py:620-644`): when `task_coverage` is not a dict, or `interpretation` is present but is not a dict with a list `interpretation_ids`, raise `EvidenceError('publication_request_conflict')`. Do not raise `AttributeError`, `TypeError` or `KeyError`. Non-binding: the existing `read()` handler at `store.py:576-579` already maps that code to "no committed publication".
  - (C2) the supplementation block of `AcquisitionTasks.read` (`store.py:586-591`): a stored support entry that the support owner refuses never makes the read raise. Non-binding: make `_support_entry` (`store.py:58-61`) check the support-owner shape (canonical lowercase UUID text for `observation_id`, `derivation_id` and each member of `assertion_ids` and `metric_ids`; at least one ID; at most 100 entries; unique observations; see `src/smi_ingestion/support/reader.py:44-59` and `:347-357`). Also catch `EvidenceError` from `IngestedEvidence.read` for these refs and read `current_support` as `[]`. `docs/tasks.md:874` and `src/smi_tasks/AGENTS.md:38` must then state the result.
  - (C11) `CompletionInbox.read_task` (`src/smi_tasks/notifications/store.py:89`): read `campaign_id` and `shortlist_id` only from a dict scope, with `.get`. Otherwise use null. TR2 `completion` then stays a value, and the read answers 200.
  - (C6) `IngestedEvidence.run_lineage` (`src/smi_ingestion/support/reader.py:128-129`): when `run['waiting']` is not a dict, or its `code` is not a string, read `waiting` as `{'code': 'unclassified_wait', 'resumable': False}` (non-binding; any closed value is acceptable). This is the R1-C3/C4 rule `isinstance(value, str)` before a closed-set test.
- Write these failing tests first (all in S13-new test files):
  - `tests/test_task_status.py::test_e71_a_prepared_task_with_a_wrong_type_coverage_reads_at_200`. Input: F13 completed task. Run `UPDATE acquisition_tasks SET status='publishing',outcome=NULL,finished_at=NULL,progress='{"phase":"publication_prepared"}'` and `coverage=` each of `'null'`, `'[1]'`, `'7'`, `'"x"'`, `'{"interpretation":"x"}'`, `'{"interpretation":{"status":"prepared"}}'`. Expected: `tasks.read` returns; HTTP TR2 and TR4 (`?synthetic=true`) are 200. Control: `'{}'` is 200.
  - `tests/test_task_status.py::test_e71_a_refused_supplementation_support_entry_keeps_the_reads_at_200`. Input: F13 completed task. Copy entry `s` of `attempts[0].publication_support` into `supplementation={"support":[s']}` with `s'` = `assertion_ids [null]`; `observation_id "not-a-uuid"`; canonical unknown UUIDs; 101 entries; a repeated observation. Expected: TR2 and TR4 are 200, and `supplementation.current_support_count` is 0.
  - `tests/test_task_status.py::test_e71_a_campaign_discovery_task_with_a_wrong_type_scope_reads_at_200`. Input: `completed_discovery` (tests/test_campaign_regeneration.py). `scope` = `'"text"'`, `'[]'`, `'{"route":"x"}'`. Expected: TR2 is 200 and `scope` is the unreadable value for the non-object cases. Control (no tamper): `completion.regeneration_offered` true.
  - `tests/test_task_lineage_support.py::test_e71_a_wrong_type_run_waiting_keeps_tr4_at_200`. Input: F13 completed task, then `UPDATE ingestion_runs SET waiting=` each of `'{"code":[]}'`, `'"x"'`, `'[1]'` for the attempt's run. Expected: TR4 is 200. Control: `{"code":"provider_pending","resumable":true}` gives an unchanged result.
- Scope limits: change only type and shape guards. Do not change valid-data results (AC13, E29, the S12 R14 byte-equal reads). Do not change `runnable`, the worker, the admission paths or the validity ports. C6 touches an ingestion-owned file. Keep the change to the guard, and keep `src/smi_ingestion/support/AGENTS.md` true.

## C2 — Supplementation support entries that pass `_support_entry` still give TR2 and TR4 400 or 404
**Vote: REAL · MINOR · own_repro=true** (Class A; see the C1 instruction)
```
VPROBE C2 null_assertion owner EvidenceError:invalid_support_reference TR2 400 invalid_request TR3 200 TR4 400 invalid_request
VPROBE C2 non_uuid owner EvidenceError:invalid_support_reference TR2 400 invalid_request TR3 200 TR4 400 invalid_request
VPROBE C2 unknown_uuids owner EvidenceError:ingested_support_not_found TR2 404 not_found TR3 200 TR4 404 not_found
VPROBE C2 control owner EvidenceError:synthetic_evidence_excluded TR2 503 unavailable TR3 200 TR4 503 unavailable
```
Extra instance: my "control" was the real, unchanged F13 synthetic support entry, copied into `supplementation`. It gives 503, because `IngestedEvidence.read` is called without synthetic visibility. Supplementation support from the real (live) path is not synthetic: C7 gives 200. This instance is therefore also synthetic-only, and it belongs to the same call site, `store.py:589-591`.

Severity: AC5 fails ("404 `not_found`" only for "a canonical task ID that is unknown or of another workspace"; 400 only for a bad request value). S13-G20 fails ("The task reads return HTTP 200"). `docs/tasks.md:874` ("skips a support entry of another shape … does not raise") is doc drift. The input is synthetic (an SQL tamper), so the severity is MINOR. The code is PRE-EXISTING (base `store.py:524`).

## C3 — `_IDENTIFIER` accepts URL-scheme values; TR2 `scope` and TR4 `authority` echo them
**Vote: REAL · MINOR · own_repro=true** (Class B; see the C4 instruction)
```
VPROBE C3 TR2 200 mailto:secret@example.com TR4 200 mailto:secret@example.com
```
Input: real. `AcquisitionTasks(..., route=replace(tasks.route, version='mailto:secret@example.com'))` and `submit_campaign`. `OfflineRoute.validate` accepts the version (`contracts.py:69-71`).

Severity: AC7 fails: "No S13 read holds … a URL other than an in-app link". S13-R1-C56 also fails: "free text only where AC7 allows it". The `route_version` value is real but rare: a trusted operator must configure a scheme-shaped version. The other keys are reachable only by SQL tamper. So the severity is MINOR.

This is not the decided known limit. That limit covers non-identifier values that read as null; this is the reverse case. `_IDENTIFIER` (`status.py:87`) must allow `:`, because real IDs such as `account:new` and `product:…` contain one. A pure character-class rule therefore cannot close this. The rule needs a scheme check.

## C4 — Stored text columns copied into public bodies (TR2/TR4 `scope_version`, TR3 `events[].phase/status/outcome`)
**Vote: REAL · MINOR · own_repro=true**
```
VPROBE C4 TR2 200 secret /srv/private.json TR3 200 secret /tmp/x.json https://provider.invalid/secret private caption TR4 200 secret /srv/private.json
```
Input: synthetic. These are SQL tampers of the `text` columns `acquisition_tasks.scope_version` and `task_progress_events.phase/status/outcome`. The copies are at `status.py:289`, `lineage/__init__.py:70` (passed through by `current.py:87`) and `progress.py:179-180`.

Severity: AC7 fails: "no … file or manifest path, … URL …, or arbitrary error text". `src/smi_tasks/AGENTS.md` says the reads "return only closed codes, IDs, times and counts", which is also untrue. The input is synthetic, so the severity is MINOR. The definitions give the closed lists: `phase` is "one value of the closed phase list", `status` is a stored task status, and `outcome` is a stored outcome.

**CORRECTION INSTRUCTION — Class B (covers C3, C4)**
- Behaviour to reach (AC7, S13-R1-C56, the AC1/AC2 event definitions): no S13 read value outside TR2 `scope.purpose`, `scope.search_queries` and `scope.discovery.query` holds a path, a URL or free text. Layers:
  - (C4a) TR2 `scope_version` (`status.py:289`) and TR4 `authority.scope_version` (`lineage/current.py` `_authority`; the value comes from `lineage/__init__.py:70`): the stored value if it is a member of the closed set of installed scope versions, else null. Non-binding: collect the set from every admission INSERT. It includes at least `campaign-offline-v1`, `assistant-offline-v1`, `schedule-offline-v1`, `schedule-live-v1` and `campaign-coverage-discovery-v1`, plus every proposal `scope_version` that the installed producers write (`store.py:315`, `:443`). Before you close the set, check the keyword, discovery and live proposal paths.
  - (C4b) TR3 `events[]` (`progress.py:179-180`, the event read): `phase` must be a member of `progress.PHASES`, else null. Non-binding: `'unknown'` is also acceptable, because T1 renders `task.phase.unknown` (E25). `status` must be a member of `status.STATUSES` and `outcome` a member of `status.OUTCOMES`, else null.
  - (C3) The `_identifier` form (`status.py:87-91`), which TR2 `scope` and TR4 `authority` share through `closed_scope`: a value whose part before the first `:` is a URL scheme, or a drive letter, reads as null. Non-binding: use a case-insensitive closed denylist of at least `http`, `https`, `ftp`, `file`, `mailto`, `javascript`, `data`, `tel`, `urn`, `ws`, `wss` and a single ASCII letter (`C:`). Valid IDs such as `account:new`, `product:aprilskin-hero-cushion` and `tiktok:public` keep their value.
- Write these failing tests first:
  - `tests/test_task_reads_http.py::test_e45_tampered_text_columns_are_not_echoed`. Input: F13 completed task. `UPDATE acquisition_tasks SET scope_version='secret /srv/private.json'`. `UPDATE task_progress_events SET phase='secret /tmp/x.json', status='https://provider.invalid/secret', outcome='private caption' WHERE task_id=%s AND sequence=2`. Expected: TR2, TR3 and TR4 are 200. No body contains `secret`, `private caption` or `https://`. TR2 `scope_version` and TR4 `authority.scope_version` are null. TR3 event 2 has `phase` null or `unknown`, and `status` and `outcome` null.
  - `tests/test_task_reads_http.py::test_e45_a_url_scheme_route_version_is_not_echoed`. Input: a real producer, `replace(tasks.route, version=v)` with `v` in `mailto:secret@example.com`, `javascript:alert.call`, `file:private.json`, `C:private.json`. Expected: TR2 `scope.route_version` and TR4 `authority.route_version` are null. Control: `offline-fixture-v1` keeps its value, and the E82 parity values are unchanged.
- Scope limits: change only the TR2, TR3 and TR4 projections. Do not change `AcquisitionTasks.read`, `TaskLineage.read`, `AcquisitionTasks.events` stored rows or the E29 literals (AC13). Valid producer values keep their value. The decided known limit stays: non-identifier operator values read as null.

## C5 — TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` copy free text entered at approval
**Vote: PRODUCT DECISION · severity n/a (MINOR if decided as reading 2) · own_repro=true**
```
VPROBE C5 TR2 200 https://provider.invalid/secret /srv/private.json TR4 200 https://provider.invalid/secret /srv/private.json
```
Input: real, `approve_proposal(..., request_id=<text>)`. `_request_id` (`store.py:347-349`) accepts any non-blank text of at most 200 characters.

The contract conflicts with itself:
- AC4 lists `request_id` in the `proposal_approval` shape, and E82 requires TR2 `proposal_approval` to equal the `AcquisitionTasks.read` value.
- AC7 says "The only free text is the human-entered `purpose`, `search_queries` and `discovery.query`", and no S13 read may hold a path or a URL.

The two readings:
1. `request_id` is a client idempotency identifier. AC4 and E82 copy it as stored, and AC7 does not cover it. Not a defect.
2. AC7 governs. `request_id` must keep a closed identifier form, else null, and E82 equality then holds only for such values.

The constraints do not settle this.

**CORRECTION INSTRUCTION (if reading 2 is decided)**
- Behaviour to reach: TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` give the stored value when it has the identifier form of the Class B instruction (`status._identifier` after the C3 change), else null. `AcquisitionTasks.read` and `read_proposal` do not change (AC13).
- Write this failing test first: `tests/test_task_reads_http.py::test_e45_an_approval_request_id_with_a_url_or_path_is_not_echoed`. Input: the `test_task_parity.built('assistant')` path with `approve_proposal(..., request_id='https://provider.invalid/secret /srv/private.json')`. Expected: TR2 and TR4 are 200, and both `request_id` values are null. Control: `request_id='approval'` keeps its value (E82).
- Scope limits: change only these two projections. Do not change `_request_id` admission validation.

## C6 — A tampered `ingestion_runs.waiting` makes TR4 answer 503
**Vote: REAL · MINOR · own_repro=true** (Class A; see the C1 instruction)
```
VPROBE C6 {"code": []} TR2 200 TR3 200 TR4 503 unavailable
VPROBE C6 "x" TR2 200 TR3 200 TR4 503 unavailable
VPROBE C6 [1] TR2 200 TR3 200 TR4 503 unavailable
VPROBE C6 {"code":"provider_pending","resumable":true} TR2 200 TR3 200 TR4 200 None   (control)
```
Severity: S13-G20 fails: "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". AC6's explicit list names only "the task row or the attempt columns", so the contract covers this case only through the general G20 sentence. The input is synthetic: an SQL tamper of an ingestion-owned column. So the severity is MINOR. The code is PRE-EXISTING (base `reader.py:128-129`), but TR4 is new.

## C7 — TR2 `supplementation.status` reads a key that the owner never writes; the selection and stop state is in no S13 read
**Vote: REAL · MAJOR · own_repro=true**
```
VPROBE C7 completed owner keys ['basis', 'checks', 'current_support', 'decided_at', 'decision', 'http_attempts', 'operation_id', 'policy', 'reason', 'state', 'support'] state completed decision retrieve has status False TR2 200 {"status": null, "reason": "field_observed", "current_support_count": 1, "available_count": 1} TR4 keys has supplementation False
VPROBE C7 stopped owner keys ['basis', 'checks', 'current_support', 'decided_at', 'decision', 'http_attempts', 'operation_id', 'policy', 'reason', 'state'] state stopped decision retrieve has status False TR2 200 {"status": null, "reason": "source_failure", "current_support_count": 0, "available_count": 0} TR4 keys has supplementation False
```
Input: real. This is the documented proposal, approval and worker path with a supplementation policy (the `tests/test_supplementation.py` helpers `configured`, `boundary`, `approved_task`, `target` and `profile`, with the simulated HTTP boundary). The owner writes only `state` (`supplementation/__init__.py:65, 143, 207, 226`). `status._supplementation` (`status.py:248`) reads `value.get('status')`, and T1 renders it (`tasks.mjs:462`).

Severity: AC12 fails: "TR2 and TR4 carry the parity keys …, each a closed projection of the installed owner value". The AC12 list of facts on the old `/tasks/{id}` page includes "supplementation". E53 fails: "each fact … is in TR1, TR2 or TR4 with an equal value (or its closed projection)". The selection and stop state is null for every real supplementation task, and the retired page showed it. The input is reachable through a documented path, and the contract covers it, so the severity is MAJOR. The decided note "supplementation.status and reason keep their earlier shape" only says that round 1 did not change the projection. It does not decide that a key the owner never writes is correct. The Node stub `tests/client/tasks.test.mjs:309` has `status: 'not_requested'`, a key and value that no producer writes. So the test passes on the implementation's own reading, not on the owner's.

**CORRECTION INSTRUCTION C7**
- Behaviour to reach (AC12, E53, AC7):
  - TR2 `supplementation` carries the owner's `state` as a closed value. The owner writes `selected`, `stopped`, `returned` and `completed`. A value outside this set reads as null.
  - It also carries the owner's `decision` as a closed value (`retrieve`, `stop`), plus the existing `reason`, `current_support_count` and `available_count`.
  - For every real supplementation task, `state` and `decision` are non-null.
  - T1 renders state, decision and reason with `task.*` catalog keys in EN and KO.
  - Non-binding: rename the wire key to `state` and add `decision`, or keep `status` and fill it from `state`. Either way, update `src/smi_review/static/client/tasks.mjs` (`supplementation()`), the catalogs, `tests/client/tasks.test.mjs` (the stub must use the owner keys) and `docs/tasks.md:835`.
  - `operation_id`, `http_attempts`, `policy`, `checks` and `basis` stay out of TR2 (AC7: no provider operation ID).
  - Make `docs/local-review.md:406` and `src/smi_review/AGENTS.md:47` true for T1, or state the reason in the docs.
- Write these failing tests first:
  - `tests/test_task_status.py::test_e53_supplementation_projects_the_owner_state`, with two parameters. Completed: `boundary(monkeypatch, [(200,[post()]),(200,[profile()])])`. Stopped: `profile(id='5555')`. Run both through `configured`, `approved_task(tasks, proposal(profile_supplement=target()))` and the worker with `profile_supplementation_authorized=True`. Expected: HTTP TR2 `supplementation` has the state `completed` and decision `retrieve` with reason `field_observed`, and the state `stopped` with reason `source_failure`. In each case the projected state equals `tasks.read(...)['supplementation']['state']`. No body contains the owner `operation_id`.
  - A Node test in `tests/client/tasks.test.mjs`: the stub supplementation `{state: 'completed', decision: 'retrieve', reason: 'field_observed', ...}` renders the catalog text of the state in EN and KO, not `task.fact.none`.
- Scope limits: change the TR2 supplementation projection, its T1 render, the catalog and the docs only. Do not change `AcquisitionTasks.read` (AC13) or the supplementation owner.

## C8 — Stale prose: `docs/local-review.md:401`
**Vote: REAL · MINOR · own_repro=true** (static)
- `docs/local-review.md:401` says: "Task details show the retrieval history of discovery, the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures."
- The owner returns `freshness`, `policy`, `query_scope`, `retrieval_context` and `captures` (`src/smi_tasks/discovery/history.py:162-170`). TR2 keeps only `HISTORY_KEYS` (`status.py:34`): `decision, reason, decided_at, prior_task_id, prior_publication_id, publication_id, processing_complete, outcome`. TR4 has no `discovery_history` key.
- Severity: this is doc drift that misstates behaviour (AC14: the docs state AC1–AC12; E56). The doc covers a real discovery task, so the severity is MINOR.

**CORRECTION INSTRUCTION C8**
- Behaviour to reach (AC14, E56): `docs/local-review.md:401` states what T1 and TR2 show for discovery history: decision, reason, decision time, prior task and publication links, processing completeness and outcome. It also states that freshness, policy, query scope, retrieval context and capture metadata are not in the S13 reads. Non-binding: give the reason (the AC12 closed projection) and the read where the facts remain available, if there is one.
- Write this failing test first: `tests/test_task_docs.py::test_e56_local_review_does_not_claim_capture_metadata_on_task_detail`. Input: `docs/local-review.md`. Expected: the sentence "the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures" is absent, and each key of `status.HISTORY_KEYS` is named or covered by the new text.
- Scope limits: docs and the doc test only. No code change, because the closed projection is allowed by AC12.

## C9 — TR2 `waiting.resumable` is true for a wait that `runnable()` excludes as `runtime_wait_unreadable`
**Vote: REAL · MINOR · own_repro=true**
```
VPROBE C9 true TR2 {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} classify(9999-12-30) None runtime_wait_unreadable
VPROBE C9 "2026-10-04T00:00:00" TR2 {... 'resumable': True, 'retry_not_before': None} classify(9999-12-30) None runtime_wait_unreadable
VPROBE C9 "9999-12-31T23:59:59-05:00" TR2 {... 'resumable': True, 'retry_not_before': None} classify(9999-12-30) None runtime_wait_unreadable
VPROBE C9 "2026-10-04T09:00:00+09:00" TR2 {... 'resumable': True, 'retry_not_before': '2026-10-04T00:00:00+00:00'} classify(9999-12-30) resume_wait None   (control)
```
- E27 fails: "`resumable` true exactly when `runnable` lists the task as `resume_wait` at a due time". This does not conflict with AC4, which says "`resumable` is true only when …". "Only when" gives necessary conditions; it does not list them all.
- `status._waiting` (`status.py:219-221`) ignores an unreadable `retry_not_before`. `runnable.classify` (`runnable.py:117-120`) excludes it.
- The input is synthetic: the only producer writes `due.isoformat()`. So the severity is MINOR.

**CORRECTION INSTRUCTION C9**
- Behaviour to reach (E27, S13-G12, G23 "one rule"): TR2 `waiting.resumable` is true only when `runnable.classify` gives `resume_wait` for the row at some due time. In particular, it is false when `retry_not_before` is present (`has_not_before`) but does not read as an instant (`runnable.instant` gives None, or the type is not string). Non-binding: derive `resumable` from `runnable.classify(row, <max instant>)` so that one rule decides.
- Write this failing test first: `tests/test_task_status.py::test_e27_an_unreadable_retry_not_before_is_not_resumable`. Input: an F13 task with `SimulatedWait('provider_pending')`, then `jsonb_set(progress,'{retry_not_before}', v)` for each `v` of `'true'`, `'null'`, `'"2026-10-04T00:00:00"'`, `'"9999-12-31T23:59:59-05:00"'`, `'"0001-01-01T00:00:00+05:00"'`. Expected: `waiting == {'code':'provider_pending','resumable':False,'retry_not_before':None}`. Control: `'"2026-10-04T09:00:00+09:00"'` gives `resumable` True.
- Scope limits: change only `status._waiting`. No change to `runnable` (the contract lists it as unchanged), to E21 `retry_not_before`, or to the live-session rule.

## C10 — G1 recoverable task: TR2 `historical_coverage` projects the raw column, but the same body and the owner read show the committed publication
**Vote: REAL · MINOR · own_repro=true**
```
VPROBE C10 owner coverage {'published_members': 1, 'unpublished_members': 0} owner progress {'phase': 'publication_committed', ...} TR2 200 state recoverable progress {'phase': 'publication_committed'} hc {'published_members': 0, 'unpublished_members': 1} publication_ids 1 interpretation {'status': 'prepared', ..., 'published_claims': 0}
```
Input: real. This is the E44 fault path (`before_commit` raises at `completion`).
- `status.py:294` projects `row['coverage']`, while `status.py:302` uses the owner view for `progress`. The `interpretation.published_claims` gate (`status.py:198`) reads the same raw `published_members`.
- AC12 requires the "closed projection of the installed owner value" for the old-page coverage fact (E53: "with an equal value (or its closed projection)"). S13-G1 says "the read still shows the committed publication".
- AC4 says "`historical_coverage` holds the stored counts". In context, this phrase contrasts historical counts with current usability ("current usability is only in TR4"), and the owner value is the stored historical result after adoption. So I read the contract as consistent, not as a conflict.
- The state window lasts only from a fault between the publication commit and completion until a successor runs. That makes the input rare but reachable, so the severity is MINOR.

**CORRECTION INSTRUCTION C10**
- Behaviour to reach (AC12, E53, S13-G1, AC4):
  - When the stored `coverage` is a JSON object, TR2 `historical_coverage` and `interpretation` project the owner value `AcquisitionTasks.read(...)['coverage']`. After G1 adoption that value has `published_members` equal to the committed members and `unpublished_members` 0.
  - When the stored value is not an object, `historical_coverage` stays the unreadable value (AC4, E71).
  - For a task with no committed-publication adoption the results do not change.
- Write this failing test first: `tests/test_task_recovery.py::test_e44_g1_tr2_coverage_shows_the_committed_publication`. Input: the E44 setup (`run(..., before_commit=interrupt)` at `completion`). Expected: TR2 `state` is `recoverable`. `historical_coverage.published_members` and `unpublished_members` equal `tasks.read(task_id, HUMAN)['coverage']` (1 and 0). After the successor run, TR2 `historical_coverage` equals the completed task's value.
- Scope limits: change only TR2 `historical_coverage` and the `interpretation.published_claims` input. Do not change `AcquisitionTasks.read` (AC13), TR4, or the E10 and E20 count rules.

## C11 — Campaign-discovery task: a wrong-type stored `scope` makes TR2 answer 503 through `CompletionInbox.read_task`
**Vote: REAL · MINOR · own_repro=true** (Class A; see the C1 instruction)
```
VPROBE C11 None scope_version campaign-coverage-discovery-v1 owner ok TR2 200 None TR3 200 TR4 200     (control)
VPROBE C11 "text" scope_version campaign-coverage-discovery-v1 owner ok TR2 503 unavailable TR3 200 TR4 200
VPROBE C11 [] scope_version campaign-coverage-discovery-v1 owner ok TR2 503 unavailable TR3 200 TR4 200
VPROBE C11 {"route": "x"} scope_version campaign-coverage-discovery-v1 owner ok TR2 503 unavailable TR3 200 TR4 200
```
Severity: AC4 fails ("TR2 answers HTTP 200"), and so do S13-G20 and S13-R1-C56. The input is synthetic, so the severity is MINOR. The `KeyError` is at `notifications/store.py:89`, reached from `status.py:285`.

## C12 — T1 in KO shows raw English codes for filter options, list-row values and detail facts
**Vote: REAL · MINOR · own_repro=true** (static read of the client; I did not rerun the hunter's Node probe)
- `tasks.mjs:154`: `filters.value('option', value, {value})` uses the raw code as the option text.
- `tasks.mjs:201-202`: the row `status`, `outcome` and `origin` use `taskValue`, which returns a string as it is (`catalogs.mjs:1431-1435`).
- `tasks.mjs:68-77`: `FACT_VALUES` passes status, outcome, origin and `progress.phase` as raw codes.
- No `task.status.*`, `task.outcome.*` or `task.origin.*` namespace exists. The import-time check covers only `task.phase.`, `task.state.`, `task.code.` and `task.fact.`.
- Severity: AC11 says "Every text uses `task.*` catalog keys with EN and KO values". The filter option labels are UI text, and every KO user sees them.
- I rate it MINOR, not MAJOR, for three reasons:
  - The element text contract of AC11 enumerates only the state, phase, code and fact keys.
  - Status, outcome and origin are closed stored codes, shown beside the translated `task.state.*` text.
  - E53 parity asserts equal values.
- If the owner reads "every text" to include these displayed code values, the severity is MAJOR.

**CORRECTION INSTRUCTION C12**
- Behaviour to reach (AC11):
  - The filter option labels, the list-row `status`, `outcome` and `origin`, and the T1 facts `status`, `outcome`, `origin`, `execution` and `progress` render through `task.*` catalog keys with EN and KO values.
  - The catalog has one key for each value of `status.STATUSES`, `status.OUTCOMES` and `status.ORIGINS`, the execution states, and `progress.PHASES`. An unknown value renders `task.value.unknown` (non-binding name).
  - Option `value` attributes and the request query values stay the raw codes (AC3).
  - The import-time map check and `tools/check.py` `client_catalog` cover the new namespaces.
- Write this failing test first: in `tests/client/tasks.test.mjs`, `T1 renders status, outcome and origin through the catalog in KO`. Input: the stub TR1 page with `{status:'completed', outcome:'usable_update', origin:'campaign'}` and locale `ko`. Expected: the option text and the row `[data-field="status"|"outcome"|"origin"]` equal the KO catalog values, and no element text equals the raw code. Add a test that each `status.STATUSES`, `OUTCOMES` and `ORIGINS` value has an EN and a KO key, beside `tests/test_task_parity.py::test_e24_the_client_maps_equal_the_owner_lists`.
- Scope limits: client, catalogs and S13 tests only. `test_task_parity.py` and `tests/client/tasks.test.mjs` are S13-new and can change. The wire values do not change.

## C13 — The E30 no-write oracle runs at only 6 of the 10 T1 states
**Vote: REAL · MINOR · own_repro=true** (static)
- `tests/test_task_reads_http.py:350` asserts `list(states.values()) == ['completed_usable', 'queued', 'waiting', 'failed', 'recoverable', 'retrieved_not_usable']`. The states `published`, `running`, `completed_partial` and `completed_no_update` are absent.
- E30 requires "TR1–TR4 at each T1 state, each with the rows of the AC8 tables before and after".
- No wrong product result is shown; only the contract row's evidence is incomplete (REVIEW: a test that does not cover the contract row). So the severity is MINOR.

**CORRECTION INSTRUCTION C13**
- Behaviour to reach (E30, AC8): the E30 test reads TR1–TR4 at all 10 values of `progress.STATES`, with the AC8 row-equality oracle and 0 collector, provider and cost calls.
- Write this failing test first: extend `tests/test_task_reads_http.py::test_e30_e45_reads_at_each_state_change_no_row_and_hold_no_source_value`, or add `test_e30_reads_at_the_remaining_states_change_no_row`. Use these inputs:
  - `running`: a worker paused through `test_task_status.paused` before its first evidence commit, with the session connected.
  - `published`: a worker paused after the publication commit and before completion, with the session connected.
  - `completed_partial`: the E39 setup.
  - `completed_no_update`: the E40 setup.
  Expected: `sorted(states.values()) == sorted(progress.STATES)`, `table_rows` is equal before and after each read, and no body has an `error`.
- Scope limits: test-only. Do not change the state predicate.

## C14 — Depth-10,000 JSON decodes in the managed runtime: E71 tests fail, and the reads keep nested values
**Vote: REAL · MINOR · own_repro=true**
```
$ dbtest_lock.sh --managed validator -- uv run --locked python -m pytest -p no:cacheprovider -q tests/test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty
FAILED ...test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]
FAILED ...test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]
FAILED ...[depth-10000-phases]
FAILED ...[depth-10000-resumed_by]
4 failed, 13 passed, 1 warning in 10.65s
$ (decoder script, run validator-20261210074804-41194)  3.14.9 1000 / main decoded / thread decoded
VPROBE C14 tolerant_loads depth-10000 -> list nested depth 9999
```
- On the managed Python 3.14.9, `json.loads` decodes nesting depth 10,000 in the main thread and in a worker thread. `tolerant_loads` (`src/smi_ingestion/stored_json.py:27-30`) therefore returns the nested list, and `_list_or` keeps it.
- E71 expects "attempt `phases` and `resumed_by` [] or unreadable" at depth 10,000 (control 5,000). In this runtime they are a one-item list.
- The full-suite log for 4f79402 (6301 passed) did not show this failure, so the oracle depends on the decoder and stack limits of the runtime.
- The input is synthetic, so the severity is MINOR.
- Risk for the coordinator: a later full suite in this managed runtime fails these four tests deterministically. A failed check would be a BLOCKER condition.

**CORRECTION INSTRUCTION C14**
- Behaviour to reach (E71, AC6, AC13): the E71 result does not depend on the interpreter's stack.
  - The task read paths treat a stored JSON value nested deeper than a fixed bound D as a value that does not decode: the empty value of its type, or the unreadable value.
  - D satisfies 5,000 ≤ D < 10,000, so the E71 control (depth 5,000, read as a one-item list) and the tamper (depth 10,000, read as `[]`, None or unreadable) both hold in every runtime.
  - Non-binding: check the depth in the `smi_tasks` read paths (`store._list_or` and the `coverage`/`progress`/`scope` uses in `store.py` and `status.py`) with an iterative depth measure, and leave the ingestion-owned `tolerant_loads` unchanged. If you change `tolerant_loads` instead, keep `src/smi_ingestion/AGENTS.md` true and the run-row reads unchanged for valid data.
- Write this failing test first: the four existing parameters above are the failing tests. They fail now in the managed runtime. Also add `tests/test_task_status.py::test_e71_depth_bound_is_independent_of_the_decoder`. Input: `phases` = depth D+1 and depth 5,000. Expected: `[]` and a one-item list. Run it under a monkeypatched decoder that decodes any depth (for example `json.loads` itself), so that the test fails today.
- Scope limits: no change to valid data (AC13, E29) or to the E19 and E20 rules.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"PRODUCT DECISION","severity":"n/a","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
