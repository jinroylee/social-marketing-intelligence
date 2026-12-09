FINAL

# S13 round 2 — hunter L4 (contracts and drift)

Source: managed tree at 002bceb (product code = 4f79402). Probes and logs: hunt-L4-work/.

## S13-RK-L4-1 — doc-drift / registry-drift (G20 residual of R1-C5): a supplementation support entry that passes `_support_entry` still makes the shared reader raise, so TR2 and TR4 answer 400 or 404 for an existing task

- Severity: MINOR (synthetic SQL tamper only).
- Reproduction input: synthetic (SQL tamper of `acquisition_tasks.supplementation`).
- PRE-EXISTING: yes for the raise itself (at 4499aa6 the shared reader built `SupportReference` from every stored entry and raised the same codes; TR2/TR4 did not exist). The r1fix predicate `_support_entry` and the doc sentence that claims tolerance are new in this ticket.
- Locations:
  - `src/smi_tasks/store.py:58-61` (`_support_entry`): accepts any dict with `str` `observation_id`/`derivation_id` and `list` `assertion_ids`/`metric_ids`.
  - `src/smi_tasks/store.py:589-591`: each accepted entry becomes `SupportReference(...)` and the tuple goes to `IngestedEvidence.read(refs, actor)`.
  - `src/smi_ingestion/support/reader.py:47-58` (`SupportReference.__post_init__`): requires canonical UUID strings for every ID, unique and non-empty assertion/metric IDs, at most 1,000 IDs; else `invalid_support_reference`.
  - `src/smi_ingestion/support/reader.py:347-357` (`IngestedEvidence.read`): 1-100 refs with unique observations (`invalid_support_selection`), each ref must exist (`ingested_support_not_found`).
  - `src/smi_review/decisions/faults.py:57-65`: `*_not_found` -> 404 `not_found`; `invalid_*` -> 400 `invalid_request` (`retry_kind` `new-human-request`).
- Expected:
  - contract AC4 last bullet and AC6 last bullet (S13-G20): a stored JSON value of a wrong type in the task row reads as the empty value or the unreadable value, and TR2/TR4 answer HTTP 200; S13-R1-C56 RULE: "the shared task reader reads the three wrong-type shapes as unreadable or empty so that TR2 and TR4 answer HTTP 200".
  - `docs/tasks.md:874`: "the shared task reader gives the empty value of its type for a stored value of a wrong type ... and it does not raise. ... A `support` that is not a list reads as `[]`, and the read skips a support entry of another shape."
  - AC5: 404 `not_found` is for "a canonical task ID that is unknown or of another workspace"; 400 `invalid_request` is for a bad query/path value.
- Actual: the "shape" test of `_support_entry` is weaker than the shape `SupportReference` and `IngestedEvidence.read` accept. Entries with wrong-typed list elements (`assertion_ids: [1]`, `metric_ids: [null]`), non-UUID strings, an empty assertion and metric list, a repeated observation or more than 100 entries pass the filter, and the owner read raises. TR2 and TR4 then answer 400 `invalid_request` (`new-human-request`) or 404 `not_found` for an existing task with a valid path ID.
- Reproduction: probe `hunt-L4-work/probes/test_probe_l4_supplementation.py` (F13 campaign task, `run`, then `UPDATE acquisition_tasks SET supplementation=<case>`), run through the managed DB wrapper:
  ```
  PROBE unknown_uuids        (assertion_ids [], metric_ids [])            : owner read=EvidenceError:invalid_support_reference TR2=400 invalid_request TR4=400 invalid_request
  PROBE non_uuid_text        (observation_id "not-a-uuid")                : owner read=EvidenceError:invalid_support_reference TR2=400 TR4=400
  PROBE int_assertion_ids    (assertion_ids [1], metric_ids [null])       : owner read=EvidenceError:invalid_support_reference TR2=400 TR4=400
  PROBE duplicate_observation                                             : owner read=EvidenceError:invalid_support_reference TR2=400 TR4=400
  PROBE over_100                                                          : owner read=EvidenceError:invalid_support_reference TR2=400 TR4=400
  PROBE valid_ref_unknown_ids (canonical UUIDs, 1 assertion ID)           : owner read=EvidenceError:ingested_support_not_found TR2=404 {"code": "not_found", "retry_kind": "same-read"} TR4=404
  PROBE valid_ref_duplicate_observation                                   : owner read=EvidenceError:invalid_support_selection TR2=400 TR4=400
  PROBE valid_ref_over_100                                                : owner read=EvidenceError:invalid_support_selection TR2=400 TR4=400
  ```
  (logs: `hunt-L4-work/probe_supplementation_shape.log`, `hunt-L4-work/probe_supplementation_valid_ref.log`.) The `int_assertion_ids` case is a wrong-type stored value in the plain sense of G20; the others are tampered right-type values that the doc sentence "skips a support entry of another shape ... does not raise" also covers.
- New evidence versus decided R1-C5: R1-C5 (d) named only non-object entries and non-string/non-list fields; the r1fix test `test_e71_wrong_type_task_row_values_keep_the_reads_at_200` tampers `{"support": [null]}`, `{"support": [{"observation_id": 1}]}` and `{"support": 1}`, all of which `_support_entry` rejects. No test stores an entry that `_support_entry` accepts but `SupportReference` refuses.
- Doc instances of the same claim: `docs/tasks.md:874` (above) and `src/smi_tasks/AGENTS.md:38` ("a stored value of a wrong type reads as null (scalar) or `task_value_unreadable` (object/list), never an exception").
- Every instance of the class found: the single call site `store.py:589-591` (reached by `AcquisitionTasks.read`, so by TR2 via `status.py:284` and TR4 via `lineage/__init__.py:67` and `current.py:98`).

## S13-RK-L4-2 — registry-drift (C5 emitter/consumer key): TR2 `supplementation.status` reads a key the supplementation owner never writes, so it is null for every real supplementation task and T1 shows "Status: none"

- Severity: MAJOR (real input through the documented proposal -> approval -> worker path; AC12 parity key and AC4 wire key). If the review weighs the contract as silent on the sub-keys, MINOR.
- Reproduction input: real (the producer path of `tests/test_supplementation.py::test_exact_approved_missing_nickname_uses_one_profile_call_and_publishes_separate_support`, with its simulated Bright Data boundary; no network).
- PRE-EXISTING: no (`status._supplementation` and T1 are new in S13; at 4499aa6 the task page dumped the whole stored object, `state` included).
- Locations:
  - Consumer: `src/smi_tasks/status.py:248` `'status': value.get('status') if isinstance(value.get('status'), str) else None`; `src/smi_review/static/client/tasks.mjs:462` renders `task.supplementation.status` from `value.status`.
  - Emitter: `src/smi_tasks/supplementation/__init__.py:65` (`'state': 'stopped'`), `:143` (`'decision': 'retrieve', 'state': 'selected'`), `:207` (`'state': 'returned'`), `:226` (`'state': 'completed'`). No writer in `src/` stores a `status` key in `acquisition_tasks.supplementation` (`git grep` of the supplementation writers; `not_requested` appears only in the Node stub).
  - Test that passes on the wrong key: `tests/client/tasks.test.mjs:309` stubs `supplementation: {status: 'not_requested', ...}` (a value and key no producer writes) and `:328` asserts it renders. `tests/test_task_parity.py` builds campaign, assistant, discovery and schedule tasks only, so no Python test reads TR2 `supplementation` of a real supplementation task.
- Expected: contract AC12 "Parity keys: TR2 and TR4 carry the parity keys of the wire table, each a closed projection of the installed owner value" and E53 "each fact of the AC12 lists is in TR1, TR2 or TR4 with an equal value (or its closed projection), and T1 renders it" (supplementation is in the AC12 list of the old `/tasks/{id}` page); `docs/tasks.md:835` "Each is a closed projection of the installed owner value"; `docs/local-review.md:406` "Task detail shows the durable selection or stop reason, the known source outcome ...". The installed owner value carries the decision state in `state` (`selected`/`returned`/`completed`/`stopped`) and `decision` (`retrieve`/`stop`).
- Actual: TR2 `supplementation.status` is always null for real data; the state and decision of the supplementation are in no S13 read and T1 never renders them.
- Reproduction: probe `hunt-L4-work/probes/test_probe_l4_supplementation_real.py` (managed DB wrapper), log `hunt-L4-work/probe_supplementation_real.log`:
  ```
  PROBE owner supplementation keys: ['basis', 'checks', 'current_support', 'decided_at', 'decision', 'http_attempts', 'operation_id', 'policy', 'reason', 'state', 'support']
  PROBE owner state/decision/reason: completed retrieve field_observed | 'status' in owner: False
  PROBE TR2 supplementation: 200 {"status": null, "reason": "field_observed", "current_support_count": 1, "available_count": 1}
  ```
- Relation to decided points: S13-decided "Known limits after the correction" says the TR2 `supplementation.status` and `reason` projections "were outside the round 1 candidates and keep their earlier shape". That note is about tamper handling of the projection; it does not decide that `status` is the owner key. New evidence: the owner writes `state`, never `status`, so the projection is empty on valid data.
- Every instance of the class found: this one key. The other TR2 parity projections were checked against their emitters: `discovery_history` (`HISTORY_KEYS`, all present in `DiscoveryHistory.read`, `src/smi_tasks/discovery/history.py:162-170`), `daily_allowance` (`ALLOWANCE_KEYS`, all present in `ScheduledPostAllowance.read`, `src/smi_tasks/schedules/allowance.py:117-121`), `interpretation` (`INTERPRETATION_STATUSES`/counts), `historical_coverage` (`COVERAGE_KEYS`). Client maps `TASK_PHASE_TEXT`/`TASK_STATE_TEXT`/`TASK_CODE_TEXT` equal `progress.PHASES`/`STATES`/`EVENT_CODES` exactly (probe below), and `FILTERS` equal `status.STATUSES`/`OUTCOMES`/`ORIGINS`.

## S13-RK-L4-3 — doc-drift: `docs/local-review.md:401` says the task detail shows discovery freshness, policy, query/processing context and capture metadata; T1 (TR2 `discovery_history`) shows none of them

- Severity: MINOR (doc drift that misstates behaviour).
- Reproduction input: real (the discovery-skip task of `tests/test_task_parity.py::built('discovery')`, real producers).
- PRE-EXISTING: no. The sentence is unchanged from 4499aa6, where the legacy task page dumped the whole `discovery_history` object (`git show 4499aa6:src/smi_review/task_views.py` lines 60-63). S13 retired that page and TR2 keeps only `HISTORY_KEYS`, so the sentence became false in this ticket, and AC14/E56 required the docs to follow.
- Locations: doc `docs/local-review.md:401` ("Task details show the retrieval history of discovery, the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures."); code `src/smi_tasks/status.py:34` (`HISTORY_KEYS = ('decision', 'reason', 'decided_at', 'prior_task_id', 'prior_publication_id', 'publication_id', 'processing_complete', 'outcome')`) and `:304`; T1 `src/smi_review/static/client/tasks.mjs:408-429` renders only decision, reason, decided, processing, outcome and the three links.
- Expected: AC14 / E56 (docs state the changed behaviour; "each hit has the new text or a stated reason to keep it"); CLAUDE.md "Keep docs/ aligned with ... the current implementation".
- Actual: TR2 and T1 drop `freshness`, `policy`, `query_scope`, `retrieval_context`, `captures`, `failure`, `usable_publication_ids`, `recorded_usable_publication_ids`, `capture_basis_task_id`. The inspector (TR4) does not show them either.
- Reproduction: probe `hunt-L4-work/probes/test_probe_l4_parity_docs.py`, log `hunt-L4-work/probe_discovery_history.log`:
  ```
  PROBE owner discovery_history keys: ['capture_basis_task_id', 'captures', 'decided_at', 'decision', 'failure', 'freshness', 'outcome', 'policy', 'prior_publication_id', 'prior_task_id', 'processing_complete', 'publication_id', 'query_scope', 'reason', 'recorded_usable_publication_ids', 'retrieval_context', 'usable_publication_ids']
  PROBE TR2   discovery_history keys: ['decided_at', 'decision', 'outcome', 'prior_publication_id', 'prior_task_id', 'processing_complete', 'publication_id', 'reason'] HTTP 200
  PROBE owner keys missing from TR2: ['capture_basis_task_id', 'captures', 'failure', 'freshness', 'policy', 'query_scope', 'recorded_usable_publication_ids', 'retrieval_context', 'usable_publication_ids']
  ```
- The closed projection itself is allowed (AC12 "A fact that the old page showed only as a whole JSON object is shown through its closed projection"); the finding is the doc sentence only. Other instance of the same class: `docs/local-review.md:406` "Task detail shows the durable selection or stop reason, the known source outcome ..." (the selection/stop state is not shown, see S13-RK-L4-2).

## Probes run with no finding (L4)

- Server code lists vs client maps (`hunt-L4-work/server_lists.txt`, node import of `catalogs.mjs`): `progress.EVENT_CODES` (47) = `TASK_CODE_TEXT` minus `unknown`; `progress.PHASES` = `TASK_PHASE_TEXT` minus `unknown`; `progress.STATES` = `TASK_STATE_TEXT`. Output: `codes server-not-client [] client-not-server []`, `phases [] []`, `states [] []`.
- `tasks.mjs` `FILTERS` = `status.STATUSES`/`OUTCOMES`/`ORIGINS`; `status.TASK_ROUTES` = the routes `OfflineRoute.snapshot` admits (`fixture-json`, `offline-keyword-json`, `brightdata-tiktok-keyword`); `INTENTS` = `EnrichmentProposal.validate`; `cost_codes.PAUSED_REASONS` = the two cost codes the contract names.
- Owner codes `invalid_task_list_query`/`invalid_task_event_cursor`/`invalid_task_event_limit` -> 400 and `acquisition_task_not_found` -> 404 through `faults.campaign_fault` (prefix rules), as `src/smi_review/api/AGENTS.md` states.
- Doc anchors used by the S13 doc changes (`#task-reads`, `#task-screen-t1`, `#task-cost-page`, `#task-lineage-in-the-inspector`, `#task-routes-retired-by-s13`, `#decision-routes`, `#d2-versioned-adapters-and-transport`, `tasks.md#tr4-task-lineage`, `#progress-events`, `#read-only-task-pipeline-lineage`, `data-model.md#implemented-offline-task-model`) all resolve; no doc links the removed `#task-pipeline-lineage` heading or the retired lineage page.
- `schema.sql` `task_progress_events` vs `docs/data-model.md` ERD and dictionary (PK, UNIQUE, CHECK sequence > 0, attempt FK, no publication FK, snapshot backfill): agree. E62 `git grep "task\.status\|task\.events" -- src`: 0 hits.
- r1fix doc text vs code: `closed_scope` forms (route set, UUID keys, 64-hex digests, integer versions, intents, aware ISO times, ISO date, identifier regex) agree with `docs/tasks.md:826`; `_calls`/frontier digest agree with `docs/tasks.md:856` and `src/smi_tasks/lineage/AGENTS.md:15`; `_authority` agrees with `docs/tasks.md:864`.
