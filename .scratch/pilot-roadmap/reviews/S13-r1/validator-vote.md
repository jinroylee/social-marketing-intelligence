# S13 round 1: Validator vote (blind third voter)

role: validator · generation: 9b6e18dce4be4b8a8fb79072c974187e · dispatch_id: S13-r1-validate

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/9b6e18dce4be4b8a8fb79072c974187e/tree; `git rev-parse HEAD` = 81f0be22db7d82adfb86c822c6f21d01d7c5cb58 (equals the pinned SHA); `git branch --show-current` = (empty, detached HEAD). Product files equal 1e76572.

Reproduction: my own probes in this directory, `probes/test_validator_probe.py` (C1–C7) and `probes/test_validator_extra.py` (one more C5 instance). Both ran through `dbtest_lock.sh --managed validator`, one at a time. Runs `validator-20261209225309-8481` (7 passed: the probes print results and do not assert them) and `validator-20261209225437-9211` (1 passed). Raw logs: `/Users/makinarocks/smi-h2/outputs/validator/9b6e18dce4be4b8a8fb79072c974187e/runs/<run id>/stdout.log`. Command (OUT = this directory, TREE = the worktree above):

```sh
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed validator -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$OUT/probes/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/probes" --basetemp="$OUT/probes/tmp" -s -q "$OUT/probes/test_validator_probe.py"
```

All inputs are SQL tampers or direct owner calls. They are synthetic: no file in the tree and no documented caller or user path produces them. So under REVIEW.md, every REAL vote here is MINOR at most. I did not rerun the full suite. `git status --short` in the worktree stayed empty.

Root-cause classes: C3 and C4 have one root cause: a new S13 projection tests set membership on a stored value before it checks that the value is a string. One class instruction covers both (see C4). C5 is a separate class: the pre-existing shared reader raises on wrong-type stored values. C1, C2, C6 and C7 are distinct.

---

## C1: Wrong-type stored `progress` is shown as recorded progress (TR2)

**Vote: REAL, MINOR** (own_repro=true)

Evidence (run 8481):
```text
C1 "not-an-object" TR2 200 {"phase": "queued"}
C1 [] TR2 200 {"phase": "queued"}
C1 5 TR2 200 {"phase": "queued"}
C1 true TR2 200 {"phase": "queued"}
C1 control object TR2 200 {"phase": "queued"}
```
The wrong-type values give the same answer as the valid control. `AcquisitionTasks.read` (store.py:549) turns any non-object into `{}` and then into `{'phase': status}`. `status()` (status.py:212, 228) then shows that fallback as the stored phase.

Severity: AC4 fails. Its last bullet says "an object or list (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value with code `task_value_unreadable`", and docs/tasks.md:837 says the same. A wrong result is MINOR because the input is only synthetic (an SQL tamper).

**Correction instruction**
- Behaviour to reach (AC4, S13-G20): when the stored `acquisition_tasks.progress` is not a JSON object, TR2 `data.progress` is `{"state":"unreadable","code":"task_value_unreadable"}` (`status.unreadable()`) and TR2 still answers 200. `status()` already selects `row['progress_type']` (`jsonb_typeof(t.progress)`, from `runnable.COLUMNS`), so test it in `status.py` at line 228 before it uses `view['progress']`. When the stored value is an object, the result stays the same as now.
- Non-binding: keep JSON `null` and `{}` on the installed fallback (`{'phase': status}`). AC13 requires the same result for valid or legacy data, and the shared reader already treats them that way.
- Write this failing test first: `tests/test_task_status.py::test_e19_a_non_object_progress_reads_as_unreadable`. Input: an F13 queued task (`campaign_task`) with `UPDATE acquisition_tasks SET progress=%s::jsonb`, parametrized `'"not-an-object"'`, `'[]'`, `'5'`, `'true'`. Expected: `tasks.status(task_id, HUMAN)['progress'] == {'state': 'unreadable', 'code': 'task_value_unreadable'}`, and HTTP `GET /tasks/{id}` gives 200 with the same value. Control: `'{"phase":"queued"}'` gives `{'phase': 'queued'}`.
- Scope limits: change only the TR2 `progress` projection. Do not change the `AcquisitionTasks.read` result (AC13), `_waiting` or E19 `waiting` behaviour. Do not change the TR1 state.

---

## C2: Retention removes the replay identity together with the event

**Vote: PRODUCT DECISION** (severity MINOR if it is decided to be a defect; own_repro=true)

Evidence (run 8481): I call `progress.record` directly with synthetic effect strings.
```text
C2 replay within window head 2
C2 before head 1002 removed_through 2 after head 1003 original effect rows [1003]
```
While the original event is still retained, a replay writes nothing. After 1,000 later events, the same effect is written again as sequence 1003.

The two readings:
1. Implemented as contracted. The contract's definition of the mechanism is "An insert whose effect identity **exists for the task** writes no row (`ON CONFLICT DO NOTHING`)". AC1 says "A replay of a commit with an **existing** effect identity writes no event". S13-Q2 says older events are removed. When the row is removed, the identity no longer exists, so the code matches the contract as written. No worker path is shown that replays a commit after 1,000 later events of the same task: the worker replays only the commit at its recovery point, and the effect identities of later waits and resumes differ.
2. A defect against S13-G5 ("only a replay of the same commit is not written again") and AC1 ("`accepted`, `completed` and each `publication_committed` occur at most once per task; `collecting` once per attempt"). Under this reading, deduplication must last longer than the 1,000-event display window.

The constraints do not settle which reading applies. The outcome also needs a data-model choice: where to keep identities after their event rows are removed.

**Correction instruction (if reading 2 is accepted)**
- Behaviour to reach (S13-G5, AC1): an effect identity that was written once for a task is never written again, also after its event row was removed by retention. `task_progress_events` still keeps at most the newest 1,000 events per task (S13-Q2, `RETAINED_EVENTS`). Non-binding: a task-owned record of the retired identities, or a per-task watermark for the phases whose identities are ordered. Any table or column change must update docs/data-model.md (ERD), docs/tasks.md and src/smi_tasks/AGENTS.md in the same change.
- Write this failing test first: `tests/test_task_events.py::test_e70_a_replay_after_retention_writes_no_event`. Input: an F13 task. Call `progress.record(connection, task_id, 'waiting', 'waiting:<attempt>:1', code='provider_pending')`, then 1,000 events with distinct effects, then the first call again. Expected: `head` does not change (1,002), no row with the original effect, and `removed_through` does not change.
- Scope limits: no change to the TR3 read, the reset or `removed_through` rules, or the 1,000 bound.

---

## C3: Wrong-type interpretation status crashes TR2

**Vote: REAL, MINOR** (own_repro=true)

Evidence (run 8481):
```text
C3 {"interpretation": {"status": []}} owner status TypeError cannot use 'list' as a set element (unhashable type: 'list')
C3 {"interpretation": {"status": []}} TR2 503 TR4 200
C3 {"interpretation": {"status": {}}} owner status TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
C3 {"interpretation": {"status": {}}} TR2 503 TR4 200
C3 {"interpretation": {"status": 5}} owner status RETURN
C3 {"interpretation": {"status": 5}} TR2 200 TR4 200
```
In `_interpretation` (status.py:126), the set membership runs before any type check. The baseline `TaskLineage.read` checks `isinstance(status, str)` first.

Severity: AC4 fails ("a count or scalar reads as null … TR2 answers HTTP 200"; S13-G20 "The task reads return HTTP 200"). The input is only synthetic, so the severity is MINOR.

**Correction instruction:** this is the shared C3/C4 class. See the class instruction under C4. The C3 part is: `_interpretation` in status.py returns `None` unless `interpretation['status']` is a `str` in `INTERPRETATION_STATUSES`. Write this failing test first: `tests/test_task_status.py::test_e71_a_wrong_type_interpretation_status_reads_as_null`. Input: a completed F13 task with `UPDATE acquisition_tasks SET coverage=%s::jsonb`, values `{"interpretation":{"status":[]}}` and `{"interpretation":{"status":{}}}`. Expected: `tasks.status(...)['interpretation'] is None`, and HTTP TR2 200.

---

## C4: Wrong-type actor `kind` crashes TR4 (and the TR2 owner projection)

**Vote: REAL, MINOR** (own_repro=true)

Evidence (run 8481):
```text
C4 [{"actor_id": "w", "kind": []}] lineage.current TypeError cannot use 'list' as a set element (unhashable type: 'list')
C4 [{"actor_id": "w", "kind": []}] TR4 503 unavailable
C4 [{"actor_id": "w", "kind": {}}] TR4 503 unavailable
C4 [{"actor_id": "w", "kind": "root"}] TR4 200 [null]
C4 known_actor list kind TypeError cannot use 'list' as a set element (unhashable type: 'list')
```
`progress.known_actor` (progress.py:79) runs `value['kind'] in {'human','automation'}` on any type. It is called from `_attempt` (lineage/current.py:57, for `resumed_by` and `producer`) and from TR2 `execution.owner` (status.py:217). In the TR2 call, `execution_actor` is a JSONB column. I did not reproduce the TR2 variant, which needs a live session. My direct `known_actor` call shows that the same function raises.

Severity: AC6 fails. Its last bullet says that a wrong-type value in `resumed_by` "reads as the empty value of its type or as the unreadable value … TR4 answers HTTP 200". The Definitions "Known values" say "Another stored value reads as null" (S13-G22). The input is only synthetic, so the severity is MINOR.

**Correction instruction (class C3 + C4: a set-membership test on an unchecked stored value in the new S13 projections)**
- Behaviour to reach (S13-G20, G22, AC4, AC6): every test of a stored value against a closed set in the S13 read code first requires `isinstance(value, str)`. Otherwise the value reads as null (scalar) or as not known. The layers:
  - (a) `progress.known_actor`: `isinstance(value['kind'], str) and value['kind'] in {...}`, so that an actor with a non-string kind returns `None`. This covers TR4 `attempts[].producer`, `attempts[].resumed_by[]` and TR2 `execution.owner`.
  - (b) `status._interpretation` (C3).
  - (c) Before you finish, check each other membership test in status.py, progress.py and lineage/current.py. The ones I read (status.py:119, 218, 228; progress.py:66; current.py:58) already check the type, or they read a text column.
- Write these failing tests first:
  - `tests/test_task_status.py::test_e71_e72_an_actor_kind_of_a_wrong_type_reads_as_null`. Input: a completed F13 task with `UPDATE acquisition_attempts SET resumed_by=%s::jsonb`, values `[{"actor_id":"w","kind":[]}]` and `[{"actor_id":"w","kind":{}}]`. Expected: HTTP `GET /tasks/{id}/lineage?synthetic=true` gives 200 with `attempts[0]['resumed_by'] == [None]`.
  - Also a unit check: `progress.known_actor({'actor_id':'w','kind':[]}) is None`.
  - Also the C3 test above.
- Scope limits: no change to the definition of a known actor, the valid-data results, or the `AcquisitionTasks.read` result (AC13).

---

## C5: The shared task reader still raises for several wrong-type stored JSON fields (PRE-EXISTING; TR2 and TR4 are new)

**Vote: REAL, MINOR** (own_repro=true). The tag PRE-EXISTING is correct for the owner operations. The finding is valid in this range because the new TR2 and TR4 reads must answer 200, and AC13 explicitly allows this change to the reader.

Evidence (run 8481, plus run 9211 for the last line):
```text
C5 scope="text" owner read InvalidParameterValue cannot delete from scalar
C5 scope "text" TR2 503 TR4 503
C5 scope=12 owner read InvalidParameterValue cannot delete from scalar
C5 scope.schedule=4 owner read RETURN
C5 scope.schedule 4 TR2 200 TR4 503
C5 supplementation="secret /srv/private.json" owner read ValueError dictionary update sequence element #0 has length 1; 2 is required
C5 supplementation "secret /srv/private.json" TR2 503 TR4 503
C5 supplementation={"support": 1} owner read TypeError 'int' object is not iterable
C5 supplementation={"support": [null]} owner read TypeError 'NoneType' object is not subscriptable
EXTRA owner read TypeError cannot use 'list' as a set element (unhashable type: 'list')   # progress {"phase": []}
EXTRA TR2 503 TR4 503
```
The baseline (`git show 4499aa6:src/smi_tasks/store.py` lines 505–508 and `lineage/__init__.py` lines 66–72) has the same operations, including `progress.get('phase') in {...}`. I found that additional instance, store.py:552, by inspection and confirmed it in run 9211.

Severity: AC4 fails (a wrong-type `scope` "reads as the unreadable value … TR2 answers HTTP 200"), and so does AC6 (a wrong-type value "in the task row … TR4 answers HTTP 200"). The input is only synthetic, so the severity is MINOR.

**Correction instruction (one class: the shared reader `AcquisitionTasks.read` and its composer `TaskLineage.read`)**
- Behaviour to reach (S13-G20, AC4, AC6, AC13): when a stored task-row value has a wrong type, the shared reader returns the empty value of its type instead of raising. For valid data the result is unchanged. The layers:
  - (a) store.py:538: a scope that is not a JSON object must not reach the jsonb `-` operator (guard it with `jsonb_typeof(scope)='object'`). A scalar or list scope reads as `{}` for the reader's own uses, and `selection` stays `{'status': 'unreadable'}`.
  - (b) store.py:552: `progress.get('phase')` is compared only when it is a `str`.
  - (c) store.py:565: the schedule allowance read runs only when `scope` and `scope['schedule']` are objects and `accounting_day` is a string. Otherwise `daily_allowance` is `None`.
  - (d) store.py:566–568: a non-object `supplementation` reads as `None`. A non-list `support` reads as `[]`. A support entry that is not an object with string `observation_id` and `derivation_id` and list `assertion_ids` and `metric_ids` is skipped.
  - (e) `TaskLineage.read` (lineage/__init__.py:68–72): the authority copy runs only when `task['scope']` is a dict. `schedule` is copied only when it is a dict; otherwise leave the key out, or set it to the empty value.
  - TR2 `scope` must still read as `task_value_unreadable` for a non-object stored scope. `status._scope` reads the raw row, so this result holds once the reader stops raising.
- Write this failing test first: `tests/test_task_status.py::test_e71_wrong_type_task_row_values_keep_the_reads_at_200`. Input: a completed F13 task. Parametrize the SQL tampers `scope` = `'"text"'`, `'12'`; `scope.schedule` = `'4'` (via `jsonb_set`); `supplementation` = `'"x"'`, `'{"support": 1}'`, `'{"support": [null]}'`; `progress` = `'{"phase": []}'`. Expected: `tasks.read` returns; HTTP TR2 and TR4 each 200; TR2 `scope` is the unreadable value for the scope tampers. Add a control: the same task without a tamper equals the E29 literal result (AC13).
- Scope limits: change only the type guards. Do not change the result for valid data (AC13, the E29 literals). Do not touch the worker's `_refuse_before_dispatch`, `runnable` or the admission paths.

---

## C6: The scope and authority projections copy tampered paths, URLs and caption text from closed metadata keys

**Vote: REAL, MINOR** (own_repro=true). PRE-EXISTING applies only to the owner authority copy (baseline lineage/__init__.py:67–72). The TR2 scope projection and the public TR4 forwarding are new in this range.

Evidence (run 8481):
```text
C6 TR2 200 {"route": "secret /srv/private.json", "route_version": {"caption": "private caption"}, "manifest_hash": "https://provider.invalid/secret", "subject_ids": ["secret /tmp/private.json"], "schedule": {"operator_id": "https://provider.invalid/secret"}}
C6 TR4 200 {"route": "secret /srv/private.json", "route_version": {"caption": "private caption"}, "schedule": {"operator_id": "https://provider.invalid/secret"}}
C6 route array TR2 200 ["a"] TR4 200 ["a"]
```
`status._scope` (status.py:85, 88) filters the keys and copies the values unchanged. `current()` (lineage/current.py:115) forwards `trace['authority']` unchanged.

Severity: AC7 fails ("No S13 read holds … a file or manifest path, a URL other than an in-app link …; The only free text is the human-entered `purpose`, `search_queries` and `discovery.query`"). S13-G20 also fails for the wrong-type values ("show a stored value of a wrong type as unreadable or empty"; AC4 "a count or scalar reads as null"). The input is only synthetic, so the severity is MINOR.

**Correction instruction**
- Behaviour to reach (AC7, S13-G20, AC4, AC6):
  - In TR2 `scope` and TR4 `authority`, a value of a closed scope key that does not have that key's stored type reads as null. Examples: an object `route_version`, a list `route`, a non-list `subject_ids`, a non-string `schedule.operator_id`.
  - No value other than `purpose`, `search_queries` and `discovery.query` may hold free text, a path or a URL.
  - Non-binding (the contract does not give these forms): validate each key against the form the installed producers write. Canonical lowercase UUID for `campaign_id`, `brief_id`, `shortlist_id`, `schedule.occurrence_id`. 64-hex for `manifest_hash`, `execution_digest`, `catalog_digest`. A route in the installed route set. ISO 8601 times for the windows. An actor-ID form for `operator_id`. Values that fail read as null.
  - Do this in one closed projection shared by TR2 `_scope` and TR4 `authority`, applied in `status.py` and `lineage/current.py`. Do not change `TaskLineage.read` or `AcquisitionTasks.read` results (AC13).
  - If the owner wants arbitrary stored text in `subject_ids` or `operator_id` shown as stored, that is a product decision. AC7 as written does not allow it.
- Write this failing test first: `tests/test_task_reads_http.py::test_e45_tampered_scope_metadata_is_not_echoed`. Input: a completed F13 task. Apply `UPDATE acquisition_tasks SET scope=scope || %s` with `{"route":"secret /srv/private.json","route_version":{"caption":"private caption"},"manifest_hash":"https://provider.invalid/secret","subject_ids":["secret /tmp/private.json"],"schedule":{"operator_id":"https://provider.invalid/secret"}}`. Expected: TR2 and TR4 each 200; the bodies contain none of `secret`, `private caption`, `https://provider.invalid`; the wrong-type `route_version` is null. Control: the untampered F13 task keeps its E82 values.
- Scope limits: only the TR2 `scope` and TR4 `authority` projections. The free-text keys stay as stored. No change to the owner reads (AC13) or to the reply-budget shapes.

---

## C7: Two derivations of one observation make TR4 answer 400

**Vote: REAL, MINOR** (own_repro=true)

Evidence (run 8481): a real F13 task that published one member, plus one observation that `CanonicalWriter.apply` derived twice. The prepared support is set by SQL.
```text
C7 derivations distinct True
C7 control one derivation TR4 200 2 0
C7 two derivations TR4 400 {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None}
```
`current()` (lineage/current.py:80, 88) keeps both distinct pairs and sends them in one `IngestedEvidence.validity` call. The `_pairs` check of that port (smi_ingestion/support/reader.py:75) refuses repeated observation IDs with `invalid_support_selection`. The API reports that as 400. This restriction already existed at the baseline; the consumer is new.

Severity: AC6 fails ("A support item is a distinct (`observation_id`, `derivation_id`) pair … `support_count` is the number of distinct support items"), and so does AC5 ("Each response is HTTP 200"). A valid GET gets a request error. The two-derivation prepared support is SQL-installed and not shown to come from a producer, so the severity is MINOR.

**Correction instruction**
- Behaviour to reach (AC6, S13-G16, G18): TR4 checks every distinct pair, including pairs that share an observation, and answers 200.
  - Split the checked pairs into `validity` calls in which each observation ID occurs at most once, at most 10,000 pairs per call (`VALIDITY_LIMIT`). Keep the stored order for display and counting. Classify each pair with the answer of the call that checked it.
  - The installed `_usable` rule (`member['current']` is false for an inactive derivation) puts a superseded pair in `support_restricted`.
  - Non-binding: combine the per-call `checked_at`, `frontier` and `expiries` into the one `ingestion` owner entry under the S10 rules (the earliest `checked_at`, one frontier digest over all calls). Do not change `IngestedEvidence.validity` or its `_pairs` check.
- Write this failing test first: `tests/test_task_lineage_support.py::test_e78_two_derivations_of_one_observation_are_two_items`. Input: `published_task`; one `ingested_pairs(tasks, evidence, 1)` pair `(o, d1)`; a second derivation `d2 = CanonicalWriter(tasks.db).apply(o, <changed handle batch>, 'bulk:v2')['derivation_id']`; `prepared(tasks, task_id, [first, (o, d1), (o, d2)])`. Expected: HTTP `GET /tasks/{id}/lineage?synthetic=true` gives 200, `support_count` 3, `support_restricted` 1, and `support` holds `first` and `(o, d2)` in that order.
- Scope limits: no change to the support-item definition, the 100 and 10,000 bounds, the E75 single-call oracle for at most 10,000 pairs with unique observations, or the validity port.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
