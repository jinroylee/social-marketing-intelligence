# S13 review round 2 — merged candidates

Review head: tree `002bcebdc835ec1d2fae9ffcf1732b44b90a9a22`; product code = code head `4f7940209f9f`. Baseline for PRE-EXISTING: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2` (checked with `git show`).
Sources: `verify-r1.md` (round 1 corrections; C5 and C6 PARTIAL), `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md` (all FINAL). Probes and logs are in `hunt-L<n>-work/` and beside `verify-r1.md`.
This file holds no votes.

Count: 14 candidates. Proposed severity: 1 MAJOR, 13 MINOR, 0 BLOCKER. PRE-EXISTING yes: 3 (C1, C2, C6). Two are PARTIAL corrections of accepted round 1 MINOR findings: C1 and C2 (R1-C5), C3 and C4 (R1-C6).

Dropped or folded: none dropped. No candidate repeats a decided point without new evidence. C7 touches the decided note "TR2 supplementation.status and reason keep their earlier shape". The new evidence is that the owner never writes the key `status`, so the value is null on untampered real data (this is not a tamper shape). C3 is not the decided known limit, which says that non-identifier values read as null. C3 is the reverse case: a URL-form value passes as an identifier.

---

## C1 — Prepared-publication recovery: a tampered `coverage` makes TR2 and TR4 answer 503
- Lenses: verify (V-C5-A, PARTIAL of R1-C5), L2 (S13-R2-L2-2). Tag: hostile-input. Proposed severity: MINOR.
- Input: synthetic (SQL tamper). PRE-EXISTING: yes. The base `store.py:544-570` (`read_committed_publication`, `attempt['task_coverage'].get('interpretation')`, unchecked indexing) raises the same way. TR2 and TR4 are new public reads that reach it.
- file:line: `src/smi_tasks/store.py:572-579`, `:620-644` (`read_committed_publication`: plain JSON decode, unchecked `task_coverage.get` and interpretation indexing, `except` catches only `EvidenceError`). Callers: `status.py:284` (TR2), `lineage/__init__.py:67` (TR4).
- Expected: S13-G20, AC4, AC6, AC13. A wrong-type stored coverage reads as empty or unreadable, and TR2 and TR4 answer HTTP 200. S13-G1 makes this recoverable state one that the reads must serve.
- Actual: HTTP 503 `unavailable` on both TR2 and TR4.
- Reproduction (verify): F13 producer task, worker to publication, then
  ```sql
  UPDATE acquisition_tasks SET status='publishing',outcome=NULL,finished_at=NULL,
   progress='{"phase":"publication_prepared"}'::jsonb WHERE id=%s;
  UPDATE acquisition_tasks SET coverage='null'::jsonb WHERE id=%s;
  ```
  `{"coverage":"null","owner":"AttributeError: 'NoneType' object has no attribute 'get'","TR2":{"status":503,"error":{"code":"unavailable",...}},"TR4":{"status":503,...}}` (`prepared-recovery-matrix.json`; replay `test_verify_r1_probes.py::test_prepared_recovery_loader_matrix`).
- Reproduction (L2, `hunt-L2-work/probes/test_l2_probe.py::test_p2_recoverable_prepared_task_with_tampered_coverage`): `PROBE P2-control TR2 status=200`; `PROBE P2 coverage-list owner read raised AttributeError 'list' object has no attribute 'get'`; `PROBE P2-coverage-list TR2 status=503 ... error={'code': 'unavailable', ...}`; `PROBE P2-coverage-digits TR4 status=503`.
- All instances: `coverage` = null, list, number, boolean, string, 20,000-char string, depth 5,000 and 10,000 lists, ±4,300-digit and ±5,000-digit integers, ±10**400, 1e400. `coverage.interpretation` = `"x"`, `[1]`, a nonempty list or string, and `{"status":"prepared"}` without `interpretation_ids` (KeyError). The 5,001/5,000-digit cases fail in the driver decoder (`ValueError: Exceeds the limit (4300 digits)`). Both prepared phases (`publication_prepared`, `interpretation_prepared`) enter this branch. Only the empty object `{}` is a control that returns 200.

## C2 — Supplementation support entries that pass `_support_entry` still make TR2 and TR4 answer 400 or 404
- Lenses: verify (V-C5-B, PARTIAL of R1-C5), L2 (S13-R2-L2-1), L4 (S13-RK-L4-1). Tags: hostile-input, doc-drift. Proposed severity: MINOR.
- Input: synthetic (SQL tamper of `acquisition_tasks.supplementation`). PRE-EXISTING: yes. The base `store.py:524` builds `SupportReference` from every stored entry with no check. TR2 and TR4, the `_support_entry` filter and the doc sentence are new.
- file:line: `src/smi_tasks/store.py:58-61` (`_support_entry` checks only the Python types of the four fields), `:587-591` (`SupportReference(...)`, `IngestedEvidence.read`). `src/smi_ingestion/support/reader.py:44-59` (canonical UUIDs, unique non-empty IDs) and `:347-357` (1-100 refs, unique observations, existence). Mapping: `src/smi_review/decisions/faults.py:57-65`. Docs: `docs/tasks.md:874` ("the read skips a support entry of another shape ... does not raise"), `src/smi_tasks/AGENTS.md:38` ("never an exception").
- Expected: S13-G20, S13-R1-C56, AC4, AC6: TR2 and TR4 answer HTTP 200, and wrong-shape entries are skipped. AC5 gives 404 only for an unknown task ID and 400 only for a bad request value.
- Actual: TR2 and TR4 answer 400 `invalid_request` (`retry_kind` `new-human-request`) or 404 `not_found` for an existing task. TR3 answers 200.
- Reproduction (verify): use the valid real F13 prepared support entry `s`, set `s['assertion_ids']=[null]` (or the same in `metric_ids`), and run `UPDATE acquisition_tasks SET supplementation=%s::jsonb WHERE id=%s` with `{"support":[s]}`. Result: `owner="EvidenceError: invalid_support_reference"`; TR2 and TR4 each HTTP 400, `error.code="invalid_request"` (`supplementation-nested-matrix.json`, 36 rows).
- Reproduction (L4, `hunt-L4-work/probes/test_probe_l4_supplementation.py`):
  ```
  PROBE int_assertion_ids    (assertion_ids [1], metric_ids [null])       : owner read=EvidenceError:invalid_support_reference TR2=400 TR4=400
  PROBE non_uuid_text        (observation_id "not-a-uuid")                : owner read=EvidenceError:invalid_support_reference TR2=400 TR4=400
  PROBE valid_ref_unknown_ids (canonical UUIDs, 1 assertion ID)           : owner read=EvidenceError:ingested_support_not_found TR2=404 {"code": "not_found", "retry_kind": "same-read"} TR4=404
  PROBE valid_ref_duplicate_observation                                   : owner read=EvidenceError:invalid_support_selection TR2=400 TR4=400
  PROBE valid_ref_over_100                                                : owner read=EvidenceError:invalid_support_selection TR2=400 TR4=400
  ```
- Reproduction (L2): `PROBE P1-non-uuid-strings TR2 status=400 ... error={'code': 'invalid_request', ...}`; `PROBE P1-unknown-uuids TR2 status=404 ... error={'code': 'not_found', ...}`; `PROBE P1-101-entries TR4 status=400`.
- All instances: `assertion_ids` or `metric_ids` members that are null, list, object, number, boolean or `"x"` (12 cases, all 400); non-UUID `observation_id`/`derivation_id`; empty assertion and metric lists; a repeated observation; more than 100 entries; canonical but unknown IDs (404). One call site, `store.py:589-591`, is reached by TR2 (`status.py:284`) and TR4 (`lineage/__init__.py:67`, `current.py:98`). Doc instances: `docs/tasks.md:874`, `src/smi_tasks/AGENTS.md:38`. The round 1 test `test_e71_wrong_type_task_row_values_keep_the_reads_at_200` tampers only entries that `_support_entry` already rejects.

## C3 — The closed identifier form `_IDENTIFIER` accepts URL-scheme values; TR2 `scope` and TR4 `authority` echo them
- Lenses: verify (V-C6-A, PARTIAL of R1-C6), L2 (S13-R2-L2-4). Tag: hostile-input. Proposed severity: MINOR.
- Input: real for `route_version`, which an operator can configure: `OfflineRoute.validate` (`contracts.py:69-71`) accepts any nonblank version of at most 100 characters. Synthetic (SQL tamper) for the other keys. PRE-EXISTING: no (the form was added in the correction range).
- file:line: `src/smi_tasks/status.py:87` (`_IDENTIFIER = '[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}'`), `:90-91`, `:127-134`. TR4 uses it at `src/smi_tasks/lineage/current.py:84-88`.
- Expected: AC7 ("No S13 read holds ... a URL other than an in-app link"), S13-R1-C56 and the accepted R1-C6 instruction: only `purpose`, `search_queries` and `discovery.query` may hold free text, a path or a URL. The code comment at `status.py:81-82` says the same.
- Actual: `mailto:`, `javascript:`, `file:`, `data:`, `tel:`, `urn:` and `C:private.json` values pass and are echoed.
- Reproduction (verify, real producer): `AcquisitionTasks(tasks.db, route=replace(tasks.route, version='mailto:secret@example.com'), authority=tasks.authority).submit_campaign(...)`. Both HTTP reads return 200 with `route_version: "mailto:secret@example.com"` in TR2 `scope` and TR4 `authority` (`c6-route-version-url.json`; replay `test_verify_r1_probes.py::test_c6_url_in_operator_route_version`).
- Reproduction (L2): pure probe `route_version 'mailto:secret@provider.invalid' -> mailto:secret@provider.invalid`, `'javascript:alert.call' -> javascript:alert.call`, `'file:secret.json' -> file:secret.json`. DB probe `test_p4_url_forms_in_closed_identifier_keys`: `PROBE P4 TR2 status=200 hits=['mailto:secret@provider.invalid', 'file:private.json', 'javascript:alert.call']`, `PROBE P4 TR4 status=200 hits=['mailto:secret@provider.invalid']`.
- All instances: `route_version`, `coverage_profile`, each member of `subject_ids`, `platforms` and `unsearched_platforms`, `discovery.subject_ids`, `schedule.keyword_key`, `schedule.operator_id` (TR2 `scope`). In TR4 `authority`: `route_version` and `schedule.*`.

## C4 — Stored text columns copied as stored into public bodies: TR2/TR4 `scope_version` and TR3 `events[].phase/status/outcome`
- Lenses: verify (V-C6-B, PARTIAL of R1-C6), L2 (S13-R2-L2-3). Tag: hostile-input. Proposed severity: MINOR.
- Input: synthetic (SQL tamper; the columns are `text` with no CHECK). PRE-EXISTING: no. TR2, TR3, the progress events table and the closed TR4 `_authority` projection are new. Note: the base `TaskLineage.read` already copied `scope_version` into the authority of the retired lineage page.
- file:line: `src/smi_tasks/status.py:289` (`'scope_version': row['scope_version']`); `src/smi_tasks/lineage/current.py:87` (`_authority` passes non-scope keys through; `scope_version` is copied at `lineage/__init__.py:70`); `src/smi_tasks/progress.py:179-180` (TR3 copies `phase`, `status`, `outcome` from `task_progress_events`).
- Expected: AC7 (no file or manifest path, no URL other than an in-app link, no arbitrary text; the only free text is the three scope keys); `src/smi_tasks/AGENTS.md` (the reads "return only closed codes, IDs, times and counts").
- Actual: HTTP 200 with the stored text in each field.
- Reproduction (verify): `UPDATE acquisition_tasks SET scope_version=%s WHERE id=%s` with `secret /srv/private.json`, `https://provider.invalid/secret` or `private caption` gives HTTP 200, and TR2.scope_version and TR4.authority.scope_version each hold the whole value (`scalar-schema-and-public-copies.json`).
- Reproduction (L2, `test_p3_tampered_event_text_and_scope_version`): `UPDATE task_progress_events SET phase='secret /tmp/x.json', status='https://provider.invalid/secret', outcome='private caption' WHERE sequence=2` gives `PROBE P3 TR3 event2 {"sequence": 2, "phase": "secret /tmp/x.json", "status": "https://provider.invalid/secret", "outcome": "private caption", ...}` (HTTP 200); `PROBE P3 TR2 scope_version secret /srv/private.json`; `PROBE P3 TR4 authority.scope_version secret /srv/private.json`.
- All instances: TR2 `scope_version`, TR4 `authority.scope_version`, and TR3 `events[].phase`, `events[].status`, `events[].outcome`. TR1/TR2 task `status`/`outcome`/`origin` are safe because of CHECK constraints. Initiator actor IDs are excluded: the known-actor definition of the contract permits them.

## C5 — TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` copy free text entered at approval
- Lens: L2 (S13-R2-L2-5). Tag: hostile-input. Proposed severity: MINOR (the hunter notes a contract conflict between AC7 and AC4/E82).
- Input: real (HTML form field `request_id`, CLI `approve-proposal --request-id`, `AssistantEnrichment.approve`; no SQL). PRE-EXISTING: no (TR2 and TR4 are new; the retired HTML page showed the same value).
- file:line: `src/smi_tasks/store.py:347-349` (`_request_id`: any non-blank text of at most 200 characters), `:370` (`_approval_view`); `src/smi_tasks/status.py:289`; `src/smi_tasks/lineage/__init__.py:73`; `src/smi_tasks/lineage/current.py:87` (`approval` is not in `AUTHORITY_SCOPE_KEYS`).
- Expected: AC7 ("The only free text is the human-entered `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`"; no path, no URL other than an in-app link). AC4 lists `request_id` in `proposal_approval`, and E82 requires equality with `AcquisitionTasks.read`.
- Actual: the text is copied into both bodies.
- Reproduction (`test_p5_proposal_approval_request_id_free_text`, real producers, request_id `https://provider.invalid/secret /srv/private.json`): `PROBE P5 TR2 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']`, `PROBE P5 TR4 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']`.
- All instances: TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id`, for each assistant-origin task.

## C6 — A tampered `ingestion_runs.waiting` makes TR4 answer 503
- Lens: L2 (S13-R2-L2-6). Tag: hostile-input. Proposed severity: MINOR.
- Input: synthetic (SQL tamper of an ingestion-owned column, which is not in the AC6 list of task columns). PRE-EXISTING: yes (base `src/smi_ingestion/support/reader.py:128-129` is identical; TR4 is the new public read that reaches it).
- file:line: `src/smi_ingestion/support/reader.py:128-129` (`run['waiting'].get('code') in {...}` with no type check), reached through `TaskLineage.read` (`lineage/__init__.py:79`).
- Expected: S13-G20 (task reads answer 200 and show a stored wrong-type value as unreadable or empty); owner approval 2026-12-02 theme C (stored values are untrusted); the R1-C3/C4 class rule (`isinstance(value, str)` before a closed-set test).
- Actual: TR4 503 `unavailable`; TR2 and TR3 200.
- Reproduction (`test_p6_run_waiting`, `UPDATE ingestion_runs SET waiting=<v> WHERE id=<task run>`): `{"code": []}`, `"x"` and `[1]` each give `TR4 status=503 ... error={'code': 'unavailable', ...}`. Control `{"code":"provider_pending","resumable":true}`: TR4 200.
- All instances: the three tampers above, on TR4 only.

## C7 — TR2 `supplementation.status` reads a key that the supplementation owner never writes; the selection/stop fact is in no S13 read
- Lenses: L3 (S13-R2-L3-2), L4 (S13-RK-L4-2). Tags: registry-drift, behaviour-change (AC12 parity), test-gap, doc-drift. Proposed severity: MAJOR (both hunters; both say MINOR if the contract is read as silent on the sub-keys or a live supplementation task is judged rare).
- Input: real (the documented proposal, approval and worker path of `tests/test_supplementation.py`, with the simulated provider boundary; no network). PRE-EXISTING: no (`status._supplementation` and T1 are new; the base task page printed the whole stored object, including `state` and `decision`).
- New evidence against the decided note "TR2 supplementation.status and reason keep their earlier shape": that note covers the shape under tampering. This is a key mismatch on untampered data.
- file:line: consumer `src/smi_tasks/status.py:248` (`'status': value.get('status') ...`) and `src/smi_review/static/client/tasks.mjs:462`. Emitter `src/smi_tasks/supplementation/__init__.py:65` (`'state': 'stopped'`), `:143` (`'decision': 'retrieve', 'state': 'selected'`), `:207` (`'state': 'returned'`), `:226` (`'state': 'completed'`). The test that passes on the wrong key is `tests/client/tasks.test.mjs:309` (its stub has `status: 'not_requested'`, a key and value no producer writes) with the assertion at `:328`. `tests/test_supplementation.py:139` asserts only the reason.
- Expected: AC12 (TR2 and TR4 carry the parity keys, "each a closed projection of the installed owner value"; supplementation is in the AC12 list of the old `/tasks/{id}` page). E53. `docs/tasks.md:835`. `docs/local-review.md:406` ("Task detail shows the durable selection or stop reason, the known source outcome and the current health of supplementary support"). `src/smi_review/AGENTS.md:47` ("Render the persisted choice, source outcome and current support health").
- Actual: `status` is null for every real task. `state`, `decision` and `source_outcome` are in no S13 read, and T1 shows "Status: none".
- Reproduction (L4, `hunt-L4-work/probes/test_probe_l4_supplementation_real.py`):
  ```
  PROBE owner supplementation keys: ['basis', 'checks', 'current_support', 'decided_at', 'decision', 'http_attempts', 'operation_id', 'policy', 'reason', 'state', 'support']
  PROBE owner state/decision/reason: completed retrieve field_observed | 'status' in owner: False
  PROBE TR2 supplementation: 200 {"status": null, "reason": "field_observed", "current_support_count": 1, "available_count": 1}
  ```
- Reproduction (L3, `hunt-L3-work/probes/test_probe_l3_supplementation.py`):
  ```
  COMPLETED STORED state= completed decision= retrieve reason= field_observed has status key: False
  COMPLETED TR2 supplementation = {'status': None, 'reason': 'field_observed', 'current_support_count': 1, 'available_count': 1}
  STOPPED STORED state= stopped decision= retrieve reason= source_failure has status key: False
  STOPPED TR2 supplementation = {'status': None, 'reason': 'source_failure', 'current_support_count': 0, 'available_count': 0}
  ```
- All instances: TR2 `supplementation.status` (always null); the lost facts `state`, `decision`, `source_outcome`; T1 render `tasks.mjs:462`; stale doc sentences `docs/local-review.md:406` and `src/smi_review/AGENTS.md:47` (both unchanged from the base, where they were true).

## C8 — Stale prose: `docs/local-review.md:401` says task details show discovery freshness, policy, query/processing context and capture metadata
- Lenses: L3 (S13-R2-L3-3), L4 (S13-RK-L4-3). Tag: doc-drift. Proposed severity: MINOR.
- Input: real (any discovery task). PRE-EXISTING: no. The sentence is at base `docs/local-review.md:407`, where it was true: the retired page printed the whole `discovery_history`. S13 retired that page, so the sentence became false.
- file:line: `docs/local-review.md:401`; code `src/smi_tasks/status.py:34` (`HISTORY_KEYS`) and `:304`; T1 `src/smi_review/static/client/tasks.mjs:408-429`.
- Expected: AC14/E56 (docs state the changed behaviour); CLAUDE.md docs alignment. AC12 allows the closed projection itself; only the prose is the finding.
- Actual: TR2 and T1 drop `freshness`, `policy`, `query_scope`, `retrieval_context`, `captures`, `failure`, `usable_publication_ids`, `recorded_usable_publication_ids`, `capture_basis_task_id`. TR4 and the inspector do not show them either.
- Reproduction (L4, `hunt-L4-work/probes/test_probe_l4_parity_docs.py`):
  ```
  PROBE TR2   discovery_history keys: ['decided_at', 'decision', 'outcome', 'prior_publication_id', 'prior_task_id', 'processing_complete', 'publication_id', 'reason'] HTTP 200
  PROBE owner keys missing from TR2: ['capture_basis_task_id', 'captures', 'failure', 'freshness', 'policy', 'query_scope', 'recorded_usable_publication_ids', 'retrieval_context', 'usable_publication_ids']
  ```
  L3: `git grep -n "Task details show the retrieval history" -- docs` finds `docs/local-review.md:401`.
- All instances: `docs/local-review.md:401`. The supplementation sentence `:406` is listed under C7.

## C9 — TR2 `waiting.resumable` is true for a wait that `runnable()` excludes as `runtime_wait_unreadable`
- Lenses: L1 (S13-R2-L1-2), L3 (S13-R2-L3-4). Tags: spec-intent, composition-order, test-gap. Proposed severity: MINOR.
- Input: synthetic (SQL tamper of `progress.retry_not_before`; the only producer writes `due.isoformat()`). PRE-EXISTING: no.
- file:line: `src/smi_tasks/status.py:219-221` (`_waiting`: `resumable` uses only the code, `progress.resumable` and `running`). Compare `src/smi_tasks/runnable.py` `classify`: when `retry_not_before` is present but unreadable, it gives `RUNTIME_WAIT_UNREADABLE`.
- Expected: E27 ("`resumable` true exactly when `runnable` lists the task as `resume_wait` at a due time"); S13-G12/G23 ("one rule"). Both hunters note that AC4 lists three conditions. If the owner reads AC4 as complete, this is a conflict in the contract.
- Actual: TR2 gives `resumable: True` with `retry_not_before: None`, but `runnable` never lists the task.
- Reproduction (L3, `hunt-L3-work/probes/test_probe_l3_resumable.py`):
  ```
  STORED "9999-12-31T23:59:59-05:00" TR2 {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} | runnable(now) [] | runnable(9999-12-30) [] {'cursor': None, 'next_not_before': None, 'excluded': {'runtime_wait_unreadable': 1}}
  STORED true TR2 {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} | runnable(now) [] | runnable(9999-12-30) [] {... 'excluded': {'runtime_wait_unreadable': 1}}
  STORED "2026-10-04T00:00:00" TR2 {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} | ...
  control "2026-10-04T09:00:00+09:00" TR2 {... 'resumable': True, 'retry_not_before': '2026-10-04T00:00:00+00:00'} | runnable(now) [{'task_id': ..., 'disposition': 'resume_wait'}]
  ```
  L1 (`test_l1_probe.py::test_probe_unreadable_retry_not_before`) gives the same result for `true`, `null` and a naive time.
- All instances: TR2 `waiting.resumable` for `true`, `null`, a naive time, and the E21 out-of-range forms `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00`. Test gap: `tests/test_task_status.py:352` (E21) asserts only `retry_not_before`.

## C10 — G1 recoverable task: TR2 `historical_coverage` projects the raw column (0 published / N unpublished) while the same body and the owner reads show the committed publication
- Lens: L3 (S13-R2-L3-5). Tags: composition-order, behaviour-change. Proposed severity: MINOR (the hunter says MAJOR is possible, because S13-G1/E44 cover this input).
- Input: real (the E44 fault path: `before_commit` raises in the completion transaction). PRE-EXISTING: no (TR2 is new; the retired page and `TaskLineage.read` show the owner value).
- file:line: `src/smi_tasks/status.py:294` (`_coverage(row['coverage'])`); the owner value is built at `src/smi_tasks/store.py:572-583` (`published_members=committed[...]`, `unpublished_members=0`). TR2 uses the owner view for `progress` (`status.py:302`) but not for coverage. The same root cause affects `interpretation.published_claims` (`status.py:198-201`, `:303`; found by reading the code, because the probe task has no claims).
- Expected: AC12 ("each a closed projection of the installed owner value"; coverage and historical coverage are AC12 facts); S13-G1 ("the read still shows the committed publication"). The hunter notes that AC4 says "`historical_coverage` holds the stored counts", which may conflict.
- Actual: one TR2 body has `progress {'phase': 'publication_committed'}`, `state recoverable` and one publication ID, with `historical_coverage` `{published_members: 0, unpublished_members: 1}`.
- Reproduction (`hunt-L3-work/probes/test_probe_l3_recoverable_coverage.py`, E44 setup of `tests/test_task_recovery.py:210`):
  ```
  OWNER read coverage    {'published_members': 1, 'unpublished_members': 0} progress publication_committed
  TR2 historical_coverage {'published_members': 0, 'unpublished_members': 1} progress {'phase': 'publication_committed'} state recoverable publication_ids 1
  TaskLineage.read coverage {'published_members': 1, 'unpublished_members': 0} ...
  ```
- All instances: TR2 `historical_coverage.published_members` and `unpublished_members`, the T1 coverage fact, and TR2 `interpretation.published_claims`. Test gap: E44 (`tests/test_task_recovery.py:210`) asserts only `state` and `publication_ids`.

## C11 — Campaign-discovery task: a wrong-type stored `scope` makes TR2 answer 503 through `CompletionInbox.read_task`
- Lens: L3 (S13-R2-L3-1). Tag: composition-order (residual of the R1-C5 class). Proposed severity: MINOR.
- Input: synthetic (SQL tamper of `acquisition_tasks.scope`). PRE-EXISTING: no. The base `notifications/store.py:89` has the same indexing, but at the base `AcquisitionTasks.read` raised first. TR2 is new, and the R1-C5 fix now lets `read` return `scope={}`, so the read reaches this line.
- file:line: `src/smi_tasks/status.py:285` (TR2 calls `CompletionInbox.read_task` for every task with an outcome); `src/smi_tasks/notifications/store.py:89` (`task['scope']['campaign_id']`, `task['scope']['shortlist_id']` for `scope_version == 'campaign-coverage-discovery-v1'`).
- Expected: AC4, S13-G20, S13-R1-C56: TR2 answers HTTP 200. AC1/E09 list campaign discovery as an admission origin. The round 1 test covers only the F13 `campaign-offline-v1` task.
- Actual: TR2 503 `unavailable` (KeyError `campaign_id`), while TR1, TR3 and TR4 answer 200 and the owner `read` returns.
- Reproduction (`hunt-L3-work/probes/test_probe_l3_discovery.py`, F12-tiktok `completed_offer`, `UPDATE acquisition_tasks SET scope=<value>::jsonb`):
  ```
  BEFORE TR2 200 {'event_id': '8a3e23c3-...', 'regeneration_offered': True}
  VALUE "text" PATH /tasks/85891486-... STATUS 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
  VALUE "text" PATH /tasks/85891486-.../lineage?synthetic=true STATUS 200 null
  VALUE "text" owner read OK
  VALUE "text" owner status RAISED KeyError KeyError('campaign_id')
  VALUE 12 ... /tasks/<id> STATUS 503 ... owner status RAISED KeyError KeyError('campaign_id')
  VALUE [] ... /tasks/<id> STATUS 503 ...
  VALUE None (control, no tamper) ... /tasks/<id> STATUS 200 ... owner status OK
  ```
- All instances: scope `"text"`, `12`, `[]`, and an object scope without `campaign_id` or `shortlist_id`, for finished campaign-discovery tasks.

## C12 — T1 in KO shows raw English codes for the filter options, the list row values and the detail facts
- Lens: L1 (S13-R2-L1-1). Tags: spec-intent, test-gap. Proposed severity: MINOR.
- Input: real (any KO user opens `/tasks`). PRE-EXISTING: no (T1 and `tasks.mjs` are new).
- file:line: `src/smi_review/static/client/tasks.mjs:154` (option text = raw code), `:201-202` (row `status`/`outcome`/`origin` via `taskValue`, `catalogs.mjs:1434`), `:68-77` (`FACT_VALUES` status/outcome/origin/execution/progress), and the inspector `STAGE_TEXT` in `workspace.mjs`.
- Expected: AC11 ("Every text uses `task.*` catalog keys with EN and KO values"); spec §UI ("add this screen's EN/KO catalog keys").
- Actual and reproduction (`node hunt-L1-work/ko-probe.mjs`, locale `ko`):
  ```
  KO status options: 전체, queued, collecting, ingesting, publishing, waiting, completed, failed
  KO outcome options: 전체, usable_update, partial_update, no_usable_update, failure
  KO origin options: 전체, campaign, assistant, schedule
  KO row fields: state=사용 가능한 업데이트로 완료 | status=completed | outcome=usable_update | origin=campaign | submitted=2026-11-01T00:00:00+00:00
  ```
- All instances: filter options (7 status, 4 outcome and 3 origin codes); list row status/outcome/origin; T1 facts status/outcome/origin/execution/progress; inspector stage values. There is no `task.status.*`, `task.outcome.*` or `task.origin.*` catalog namespace. Tests that assert the raw codes: `tests/client/tasks.test.mjs` (element text contract) and `tests/test_task_parity.py::test_e53_parity_of_the_retired_task_list`.

## C13 — The E30 no-write oracle runs at only 6 of the 10 T1 states
- Lens: L1 (S13-R2-L1-3). Tag: test-gap. Proposed severity: MINOR.
- Input: real. PRE-EXISTING: no.
- file:line: `tests/test_task_reads_http.py:310-350` (`assert list(states.values()) == ['completed_usable', 'queued', 'waiting', 'failed', 'recoverable', 'retrieved_not_usable']`).
- Expected: contract E30 ("TR1–TR4 at each T1 state, each with the rows of the AC8 tables before and after"); 10 states (`progress.STATES`).
- Actual: `published`, `running`, `completed_partial` and `completed_no_update` are absent. No Python test reaches `published` or `running` through the real state rule (rules 6 and 8). The hunter's probes show that the code is correct in those states, so only the evidence is missing.
- Reproduction (`test_l1_probe.py::test_probe_running_state`, `test_probe_published_state`, `test_probe_published_state_reads_write_nothing`):
  ```
  RUNNING-PAUSE collecting running {'state': 'running', 'owner': {'actor_id': 'offline-task-worker', 'kind': 'automation'}} running
  PUBLISHED-PAUSE publishing published {'state': 'running', ...} ['38a2d2a7-...'] published
  PUBLISHED-AC8 [200, 200, 200, 200, 200] True published
  ```
- All instances: the four states missing from E30; the state rules for `published` and `running` in the TR1/TR2 tests.

## C14 — Depth-10,000 JSON decodes in the managed runtime: existing E71 tests fail, and the reads keep nested values that E71 says must be empty or unreadable
- Lens: verify (focused test run). Tags: test-gap (decoder-dependent oracle), hostile-input. Proposed severity: MINOR.
- Input: synthetic (SQL tamper). PRE-EXISTING: no (the tests and the reads are new in S13).
- file:line: `tests/test_task_status.py:18` (`DEEP = '[' * 10_000 + ']' * 10_000`), `:395`, `:422`. The reader `_list_or` and the coverage projection in `src/smi_tasks/store.py` / `status.py` keep a value that decodes.
- Expected: contract E71 (nesting depth 10,000, control 5,000): `historical_coverage` is the unreadable value `task_value_unreadable`; attempt `phases` and `resumed_by` are `[]` or unreadable. The full-suite log for 4f79402 reports 6301 passed.
- Actual: in the managed runtime the JSON decoder returns depth-10,000 lists. Nested coverage reads as `{'requested_inputs': None}`, and the attempt columns keep the nested list.
- Reproduction (managed run `review-20261210065844-94476`, `uv run --locked python -m pytest -q -p no:cacheprovider tests/test_task_status.py tests/test_task_reads_http.py tests/test_task_lineage_support.py -k '... wrong_type ...'`): `4 failed, 58 passed, 133 deselected, 1 warning in 189.57s (0:03:09)`:
  - `test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`: `AssertionError: assert {'requested_inputs': None} == {'state': 'un...e_unreadable'}` (`tests/test_task_status.py:395`).
  - `test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`, `[depth-10000-phases]` and `[depth-10000-resumed_by]`: expected None or [], actual nested list (`:422`).
  Log: `focused-correction-tests.log`. The verifier notes that the whole-column matrix still gives HTTP 200 for these deep lists, so the HTTP status is not affected.
- All instances: the 4 test parameters above. The finding is that the test oracle depends on the decoder, and that the projection differs from E71 when the value decodes.
