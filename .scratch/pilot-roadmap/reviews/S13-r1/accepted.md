# S13 round 1 accepted findings (reviews/S13-r1/)

Tally: `python3 tools/tally.py reviews/S13-r1` (2 Claude votes and 1 Validator vote for each candidate). Answerer decisions: answers/S13-r1-answer-decisions.md (cards in reviews/S13-r1-cards.md). Round 1 sends every accepted finding to the Implementor. Binding lines: reviews/S13-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MINOR | MINOR | fix |
| C2 | MINOR | PRODUCT DECISION | no code fix; decided (a): contract and docs text only |
| C3 | MINOR | MINOR | fix (class with C4) |
| C4 | MINOR | MINOR | fix (class with C3) |
| C5 | MINOR | MINOR | fix; decided (a) |
| C6 | MINOR | MINOR | fix; decided (a) |
| C7 | MINOR | MINOR | fix |

Answerer RULE lines (binding):
- S13-R1-C2: Keep the design with no schema change, and state in AC1 and in the docs that an event identity is kept only while its event is retained.
- S13-R1-C56: Fix both in this ticket: the shared task reader reads the three wrong-type shapes as unreadable or empty so that TR2 and TR4 answer HTTP 200, and the scope and authority projections keep only values of the closed shape (known route and route-version values, and free text only where AC7 allows it).


## C1 — Wrong-type stored `progress` is shown as recorded progress (TR2) (reviews/S13-r1/candidates.md C1)
**CORRECTION INSTRUCTION C1 (Validator)**
- Behaviour to reach (AC4, S13-G20): when the stored `acquisition_tasks.progress` is not a JSON object, TR2 `data.progress` is `{"state":"unreadable","code":"task_value_unreadable"}` (`status.unreadable()`) and TR2 still answers 200. `status()` already selects `row['progress_type']` (`jsonb_typeof(t.progress)`, from `runnable.COLUMNS`), so test it in `status.py` at line 228 before it uses `view['progress']`. When the stored value is an object, the result stays the same as now.
- Non-binding: keep JSON `null` and `{}` on the installed fallback (`{'phase': status}`). AC13 requires the same result for valid or legacy data, and the shared reader already treats them that way.
- Write this failing test first: `tests/test_task_status.py::test_e19_a_non_object_progress_reads_as_unreadable`. Input: an F13 queued task (`campaign_task`) with `UPDATE acquisition_tasks SET progress=%s::jsonb`, parametrized `'"not-an-object"'`, `'[]'`, `'5'`, `'true'`. Expected: `tasks.status(task_id, HUMAN)['progress'] == {'state': 'unreadable', 'code': 'task_value_unreadable'}`, and HTTP `GET /tasks/{id}` gives 200 with the same value. Control: `'{"phase":"queued"}'` gives `{'phase': 'queued'}`.
- Scope limits: change only the TR2 `progress` projection. Do not change the `AcquisitionTasks.read` result (AC13), `_waiting` or E19 `waiting` behaviour. Do not change the TR1 state.

## C2 — Retention removes the replay identity together with the event (reviews/S13-r1/candidates.md C2)
Answerer decision S13-R1-C2 (binding). RULE: Keep the design with no schema change, and state in AC1 and in the docs that an event identity is kept only while its event is retained.
**NO CODE FIX.** Change the contract text of AC1 and the docs only: an event identity is kept only while its event is retained. The Validator instruction below (reading 2) is superseded.
**Correction instruction (if reading 2 is accepted)**
> - Behaviour to reach (S13-G5, AC1): an effect identity that was written once for a task is never written again, also after its event row was removed by retention. `task_progress_events` still keeps at most the newest 1,000 events per task (S13-Q2, `RETAINED_EVENTS`). Non-binding: a task-owned record of the retired identities, or a per-task watermark for the phases whose identities are ordered. Any table or column change must update docs/data-model.md (ERD), docs/tasks.md and src/smi_tasks/AGENTS.md in the same change.
> - Write this failing test first: `tests/test_task_events.py::test_e70_a_replay_after_retention_writes_no_event`. Input: an F13 task. Call `progress.record(connection, task_id, 'waiting', 'waiting:<attempt>:1', code='provider_pending')`, then 1,000 events with distinct effects, then the first call again. Expected: `head` does not change (1,002), no row with the original effect, and `removed_through` does not change.
> - Scope limits: no change to the TR3 read, the reset or `removed_through` rules, or the 1,000 bound.

## C3 — Wrong-type interpretation status crashes TR2 (reviews/S13-r1/candidates.md C3)
**CORRECTION INSTRUCTION C3 (Validator)**
 this is the shared C3/C4 class. See the class instruction under C4. The C3 part is: `_interpretation` in status.py returns `None` unless `interpretation['status']` is a `str` in `INTERPRETATION_STATUSES`. Write this failing test first: `tests/test_task_status.py::test_e71_a_wrong_type_interpretation_status_reads_as_null`. Input: a completed F13 task with `UPDATE acquisition_tasks SET coverage=%s::jsonb`, values `{"interpretation":{"status":[]}}` and `{"interpretation":{"status":{}}}`. Expected: `tasks.status(...)['interpretation'] is None`, and HTTP TR2 200.

## C4 — Wrong-type actor `kind` crashes TR4 (and the TR2 owner projection) (reviews/S13-r1/candidates.md C4)
**CORRECTION INSTRUCTION C4 (Validator)**
- Behaviour to reach (S13-G20, G22, AC4, AC6): every test of a stored value against a closed set in the S13 read code first requires `isinstance(value, str)`. Otherwise the value reads as null (scalar) or as not known. The layers:
  - (a) `progress.known_actor`: `isinstance(value['kind'], str) and value['kind'] in {...}`, so that an actor with a non-string kind returns `None`. This covers TR4 `attempts[].producer`, `attempts[].resumed_by[]` and TR2 `execution.owner`.
  - (b) `status._interpretation` (C3).
  - (c) Before you finish, check each other membership test in status.py, progress.py and lineage/current.py. The ones I read (status.py:119, 218, 228; progress.py:66; current.py:58) already check the type, or they read a text column.
- Write these failing tests first:
  - `tests/test_task_status.py::test_e71_e72_an_actor_kind_of_a_wrong_type_reads_as_null`. Input: a completed F13 task with `UPDATE acquisition_attempts SET resumed_by=%s::jsonb`, values `[{"actor_id":"w","kind":[]}]` and `[{"actor_id":"w","kind":{}}]`. Expected: HTTP `GET /tasks/{id}/lineage?synthetic=true` gives 200 with `attempts[0]['resumed_by'] == [None]`.
  - Also a unit check: `progress.known_actor({'actor_id':'w','kind':[]}) is None`.
  - Also the C3 test above.
- Scope limits: no change to the definition of a known actor, the valid-data results, or the `AcquisitionTasks.read` result (AC13).

## C5 — The shared task reader still raises for several wrong-type stored JSON fields (PRE-EXISTING; TR2 and TR4 are new) (reviews/S13-r1/candidates.md C5)
Answerer decision S13-R1-C56 (binding). RULE: Fix both in this ticket: the shared task reader reads the three wrong-type shapes as unreadable or empty so that TR2 and TR4 answer HTTP 200, and the scope and authority projections keep only values of the closed shape (known route and route-version values, and free text only where AC7 allows it).
**CORRECTION INSTRUCTION C5 (Validator)**
- Behaviour to reach (S13-G20, AC4, AC6, AC13): when a stored task-row value has a wrong type, the shared reader returns the empty value of its type instead of raising. For valid data the result is unchanged. The layers:
  - (a) store.py:538: a scope that is not a JSON object must not reach the jsonb `-` operator (guard it with `jsonb_typeof(scope)='object'`). A scalar or list scope reads as `{}` for the reader's own uses, and `selection` stays `{'status': 'unreadable'}`.
  - (b) store.py:552: `progress.get('phase')` is compared only when it is a `str`.
  - (c) store.py:565: the schedule allowance read runs only when `scope` and `scope['schedule']` are objects and `accounting_day` is a string. Otherwise `daily_allowance` is `None`.
  - (d) store.py:566–568: a non-object `supplementation` reads as `None`. A non-list `support` reads as `[]`. A support entry that is not an object with string `observation_id` and `derivation_id` and list `assertion_ids` and `metric_ids` is skipped.
  - (e) `TaskLineage.read` (lineage/__init__.py:68–72): the authority copy runs only when `task['scope']` is a dict. `schedule` is copied only when it is a dict; otherwise leave the key out, or set it to the empty value.
  - TR2 `scope` must still read as `task_value_unreadable` for a non-object stored scope. `status._scope` reads the raw row, so this result holds once the reader stops raising.
- Write this failing test first: `tests/test_task_status.py::test_e71_wrong_type_task_row_values_keep_the_reads_at_200`. Input: a completed F13 task. Parametrize the SQL tampers `scope` = `'"text"'`, `'12'`; `scope.schedule` = `'4'` (via `jsonb_set`); `supplementation` = `'"x"'`, `'{"support": 1}'`, `'{"support": [null]}'`; `progress` = `'{"phase": []}'`. Expected: `tasks.read` returns; HTTP TR2 and TR4 each 200; TR2 `scope` is the unreadable value for the scope tampers. Add a control: the same task without a tamper equals the E29 literal result (AC13).
- Scope limits: change only the type guards. Do not change the result for valid data (AC13, the E29 literals). Do not touch the worker's `_refuse_before_dispatch`, `runnable` or the admission paths.

## C6 — The scope and authority projections copy tampered paths, URLs and caption text from closed metadata keys (reviews/S13-r1/candidates.md C6)
Answerer decision S13-R1-C56 (binding). RULE: Fix both in this ticket: the shared task reader reads the three wrong-type shapes as unreadable or empty so that TR2 and TR4 answer HTTP 200, and the scope and authority projections keep only values of the closed shape (known route and route-version values, and free text only where AC7 allows it).
**CORRECTION INSTRUCTION C6 (Validator)**
- Behaviour to reach (AC7, S13-G20, AC4, AC6):
  - In TR2 `scope` and TR4 `authority`, a value of a closed scope key that does not have that key's stored type reads as null. Examples: an object `route_version`, a list `route`, a non-list `subject_ids`, a non-string `schedule.operator_id`.
  - No value other than `purpose`, `search_queries` and `discovery.query` may hold free text, a path or a URL.
  - Non-binding (the contract does not give these forms): validate each key against the form the installed producers write. Canonical lowercase UUID for `campaign_id`, `brief_id`, `shortlist_id`, `schedule.occurrence_id`. 64-hex for `manifest_hash`, `execution_digest`, `catalog_digest`. A route in the installed route set. ISO 8601 times for the windows. An actor-ID form for `operator_id`. Values that fail read as null.
  - Do this in one closed projection shared by TR2 `_scope` and TR4 `authority`, applied in `status.py` and `lineage/current.py`. Do not change `TaskLineage.read` or `AcquisitionTasks.read` results (AC13).
  - If the owner wants arbitrary stored text in `subject_ids` or `operator_id` shown as stored, that is a product decision. AC7 as written does not allow it.
- Write this failing test first: `tests/test_task_reads_http.py::test_e45_tampered_scope_metadata_is_not_echoed`. Input: a completed F13 task. Apply `UPDATE acquisition_tasks SET scope=scope || %s` with `{"route":"secret /srv/private.json","route_version":{"caption":"private caption"},"manifest_hash":"https://provider.invalid/secret","subject_ids":["secret /tmp/private.json"],"schedule":{"operator_id":"https://provider.invalid/secret"}}`. Expected: TR2 and TR4 each 200; the bodies contain none of `secret`, `private caption`, `https://provider.invalid`; the wrong-type `route_version` is null. Control: the untampered F13 task keeps its E82 values.
- Scope limits: only the TR2 `scope` and TR4 `authority` projections. The free-text keys stay as stored. No change to the owner reads (AC13) or to the reply-budget shapes.

## C7 — Two derivations of one observation make TR4 answer 400 (reviews/S13-r1/candidates.md C7)
**CORRECTION INSTRUCTION C7 (Validator)**
- Behaviour to reach (AC6, S13-G16, G18): TR4 checks every distinct pair, including pairs that share an observation, and answers 200.
  - Split the checked pairs into `validity` calls in which each observation ID occurs at most once, at most 10,000 pairs per call (`VALIDITY_LIMIT`). Keep the stored order for display and counting. Classify each pair with the answer of the call that checked it.
  - The installed `_usable` rule (`member['current']` is false for an inactive derivation) puts a superseded pair in `support_restricted`.
  - Non-binding: combine the per-call `checked_at`, `frontier` and `expiries` into the one `ingestion` owner entry under the S10 rules (the earliest `checked_at`, one frontier digest over all calls). Do not change `IngestedEvidence.validity` or its `_pairs` check.
- Write this failing test first: `tests/test_task_lineage_support.py::test_e78_two_derivations_of_one_observation_are_two_items`. Input: `published_task`; one `ingested_pairs(tasks, evidence, 1)` pair `(o, d1)`; a second derivation `d2 = CanonicalWriter(tasks.db).apply(o, <changed handle batch>, 'bulk:v2')['derivation_id']`; `prepared(tasks, task_id, [first, (o, d1), (o, d2)])`. Expected: HTTP `GET /tasks/{id}/lineage?synthetic=true` gives 200, `support_count` 3, `support_restricted` 1, and `support` holds `first` and `(o, d2)` in that order.
- Scope limits: no change to the support-item definition, the 100 and 10,000 bounds, the E75 single-call oracle for at most 10,000 pairs with unique observations, or the validity port.
