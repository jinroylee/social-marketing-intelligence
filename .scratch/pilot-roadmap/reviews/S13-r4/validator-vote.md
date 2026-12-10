# S13 review round 4: validator vote (blind third voter)

role: validator · generation: 9c89c40fc8c748a59e8c5e3f5eec692a · dispatch_id: S13-r4-validate · model: claude-opus-5-5

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/9c89c40fc8c748a59e8c5e3f5eec692a/tree`; `git rev-parse HEAD` = `70dbdec4eccd12c4c772e544bd5196cb0abc0e96` (the pinned SHA); `git branch --show-current` = empty (detached HEAD). Product files equal code head `2ba4b00`.

How I checked: I read the contract, the constraints, the decided list, the step-back note, R3 accepted, REVIEW.md, the catalog and the voter template. I did not open any vote, hunt or Implementor file. My probes are in `/private/tmp/claude-501/s/627958260929/scratchpad/` (`c1/test_v_c1_clock.py`, `c1/test_v_c4_c6.py`, `c3.mjs`, `m4/`). I ran the database probes only through `dbtest_lock.sh --managed validator` (runs `validator-20261210172128-75779` and a second run with no printed run ID, both `1 passed`). I did not rerun the full suite.

| ID | Vote | Severity | own_repro |
|---|---|---|---|
| C1 | REAL | MAJOR | true |
| C2 | REAL | MINOR | true |
| C3 | REAL | MINOR | true |
| C4 | REAL | MINOR | true |
| C5 | NOT REAL | — | false |
| C6 | NOT REAL | — | true |
| C7 | REAL | MINOR | false |
| C8 | REAL | MINOR | true |
| C9 | REAL | MINOR | true |
| C10 | REAL | MINOR | true |

Root causes: C1 has its own root cause. C9 and C10 are one class: the R3-C1 structural tests are weaker than the step-back test plan. One instruction covers both (see C9/C10). C3 is the same doc sentence as part of C2, so the C2 instruction also fixes the C3 sentence (one doc edit at `docs/local-review.md:650`). The other candidates are independent.

---

## C1: REAL, MAJOR

Evidence (own probe, `c1/test_v_c1_clock.py`, managed run `validator-20261210172128-75779`, published F13 task, router clock moved behind real time through `client.app.api.clock`):
```
### db_clock_minus_process_ms -4.46
### unpatched TR4 x20 {(200, 'governed'): 20}
### router clock 0 ms behind: TR4 200 governed [... 'stages', 'support', ...]
### router clock 50 ms behind: TR4 200 withheld ['reason', 'selection']
###   data["stages"] -> KeyError('stages')
###   TR2 same clock: 200 source_free
### router clock 1000 ms behind: TR4 200 withheld ['reason', 'selection']
```
- Code: `src/smi_review/task_reads.py:120` `compose_governed(view['data'], view['owners'], metadata=metadata)` is the only `compose_governed` caller with no `request_time` (`git grep -n "compose_governed(" -- src`: `decisions/governed.py:111`, `graph_routes.py:100` and `workspace.py:236` pass the owner time). `router.py:137` then uses `self.clock()`, and `contracts.envelope` withholds when `checked > utc(now)` (`contracts.py:193`). `checked` is the database `now()` of `IngestedEvidence.validity` (`support/reader.py:297`).
- The `TaskLineage.current` docstring (`src/smi_tasks/lineage/current.py`) says it returns `{'outcome', 'checked_at', 'owners', 'data'}`, but neither return value has `checked_at`. The designed request time was dropped.
- Severity: MAJOR on the REVIEW.md scale (wrong result on a reachable input that the contract covers). AC6 says "`checked_at`, `frontier` keyed by owner and `display_valid_until` follow the S10 rules". The S10 rule is in `docs/local-review.md:740`: "The router takes its request time from the owner transaction, so a database clock ahead of the application host does not withhold the read". `src/smi_review/api/AGENTS.md:13` and `docs/architecture.md:57` say the same. That doc sentence names this exact input. The input is real, not synthetic. `docs/development.md:23` documents PostgreSQL in Docker (`docker compose up -d --wait postgres`) or "a different PostgreSQL instance", and each has its own clock. The decided list also records a real `KeyError: 'stages'` in a managed full-suite run. The only synthetic part of my probe is the simulated lead.

CORRECTION INSTRUCTION C1 (covers C1 only)
- Behaviour to reach (binding: AC6, the S10 rule in `docs/local-review.md:740` and `api/AGENTS.md:13`): a governed TR4 takes its request time from the owner transaction. In `TaskReads.lineage_read` (`src/smi_review/task_reads.py`), pass `request_time` to `compose_governed`: the earliest `checked_at` of `view['owners']`, which is the same instant that `compose_governed` uses as the envelope `checked_at`. Then a database clock ahead of the process clock keeps TR4 `governed`, with its data and the S10 deadline rules. Non-binding: `TaskLineage.current` returns that `checked_at` as its docstring says (or the docstring is corrected), and the owner-withheld branch (`task_reads.py:117`) also carries an owner time. The source-free branch compares no clocks and needs no change.
- Failing regression test (commit first): `tests/test_task_reads_http.py::test_r4_c1_tr4_stays_governed_when_the_database_clock_leads_the_router_clock`.
  - Input: an F13 task published by `run` (`task_events_support.campaign_task`, `run`), served by `served_tasks`, with `client.app.api.clock = lambda: datetime.now(timezone.utc) - timedelta(seconds=1)`. Control: the same read with the default clock.
  - Expected: TR4 `GET /tasks/{id}/lineage` gives 200, `content_state` `governed`, `data['stages']` equal to the stages of the control read, `frontier` with the `ingestion` key, and `display_valid_until` later than `checked_at`. TR2 stays `source_free`. At HEAD it gives `withheld` and `data` `{selection, reason}`.
- Scope limits: `src/smi_review/task_reads.py`; optionally `src/smi_tasks/lineage/current.py` (return value or docstring only); S13-new tests. No change to `contracts.py`, `router.py`, the other governed reads, or the envelope rules. Non-binding: the S13-new tests that read TR4 `data` without a state check (`tests/test_task_parity.py:225,229`, the helper `lineage` in `tests/test_task_lineage_support.py`, `tests/test_task_reads_http.py:199`) may assert `content_state == 'governed'` first, so a later regression fails with a clear message and not a `KeyError`.

## C2: REAL, MINOR

Evidence (own commands at HEAD):
```
task.fact.* keys (EN): status outcome workspace origin initiator submitted finished scope_version scope limits attempt_limit
  proposal_approval execution execution_owner progress coverage failure waiting attempts none   (no authority/producer/resumed_by/phases/resource_limits)
workspace.mjs:376-379  section {'data-task-facts': 'lineage'} holds only data-fact authority (task.lineage.authority) and resource_limits (task.lineage.limits)
workspace.mjs:381-391  producer / resumed_by / recorded_phases sit in [data-lineage-attempts] > article, labels task.lineage.producer / resumedBy / phases
task.lineage.producer | en: Original producer: {value} | ko: 원래 생성자: {value}   (EN and KO exist for all five)
tests/test_task_parity.py:249-250  only `having(report, 'data-fact', key)` anywhere in the page
```
- Severity: MINOR. AC11 says "`[data-task-facts]`: the G27 facts of TR2 and TR4 (… original authority and producer, resumed by, recorded phases, resource limits), each in an element `[data-fact="<key>"]` with a `task.fact.*` label". For TR4, the label namespace is `task.lineage.*`, and three of the five facts are outside `[data-task-facts]`. `docs/local-review.md:650` states the contract wording, which the code does not do. The input is real (every TR4 inspector render). But the shown text is the correct fact with a catalog label in EN and KO, so no user sees a wrong value. That is element-contract and doc drift, not a wrong displayed result.

CORRECTION INSTRUCTION C2 (also fixes the C3 doc sentence)
- Behaviour to reach (binding: AC11, S13-G27): in the `task_lineage` inspector, each TR4 G27 fact `authority`, `resource_limits`, `producer`, `resumed_by` and `recorded_phases` is an element `[data-fact="<key>"]` inside an element with `data-task-facts`, labelled by a `task.fact.*` key with EN and KO text. The per-attempt facts may be in one `[data-task-facts]` section in each attempt article (non-binding layout). Keep the existing attributes `data-lineage-authority`, `data-lineage-limits`, `data-producer`, `data-resumed-by`, `data-phases` and the `data-value` codes. Non-binding: the five new keys cannot simply join `TASK_FACT_TEXT`, because `tasks.mjs:361` iterates it over the TR2 `FACT_PATHS` and the import-time check (`catalogs.mjs:2328`, `['task.fact.', TASK_FACT_TEXT, ['task.fact.none']]`) ties every `task.fact.*` key to that map. Use a separate TR4 fact map that the check also covers. Remove the `task.lineage.*` keys that become unused.
- Docs: `docs/local-review.md:650` states the TR4 placement, and (C3) the true value rule.
- Failing regression test (commit first): `tests/client/tasks.test.mjs` test `R4-C2: the TR4 G27 facts are in [data-task-facts] with task.fact.* labels in EN and KO`.
  - Input: locale `ko`, then `en`. Stub TR4 (`governed`) with `authority.origin 'campaign'`, `limits` with four counts, and one attempt with `producer {actor_id:'worker', kind:'automation'}`, `resumed_by []`, `phases ['collecting']`.
  - Expected: for each of the five keys, exactly one element `[data-fact=key]` per fact (per attempt for the three attempt facts) has an ancestor with `data-task-facts`, and its text begins with the locale text of its `task.fact.*` label. No text uses a `task.lineage.*` label for these five facts.
  - Non-binding: `tests/test_task_parity.py:249-250` checks the ancestor too.
- Scope limits: `src/smi_review/static/client/workspace.mjs` (`renderLineage`), `catalogs.mjs` (keys and the map check), S13-new tests, `docs/local-review.md` and `static/client/AGENTS.md` if it lists the labels. No wire change, no TR2 fact change.

## C3: REAL, MINOR

Evidence (own Node probe `c3.mjs`, `taskDisplayAt(TASK_DISPLAY.task, …, ['progress','phase'])`, EN):
```
progress.phase "queued" -> "Queued" data-value=queued        (task.lifecycle.queued, not task.phase.*)
progress.phase "zzz" -> "Unknown step" data-value=zzz         (task.phase.unknown, not task.value.unknown)
progress.phase "unknown" -> "Unknown step" data-value=unknown
status "zzz" -> "Unknown value"
```
- Code: `catalogs.mjs:2202` `progress: record({phase: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)})`; `codeText` (`catalogs.mjs:2244-2248`) uses the `unknown` entry of the first map that has one. `status.PROGRESS_PHASES` is `progress.PHASES | STATUSES` (`status.py:36-37`).
- Severity: MINOR (REVIEW.md "doc drift that misstates behaviour"). `docs/local-review.md:650` says "The values of … `progress` show the … `task.phase.*` text … A code that the client does not know shows `task.value.unknown`, never the code". The code shows `task.lifecycle.*` for the status fallback (real input: every queued task) and `task.phase.unknown` for an unknown progress code. The behaviour is consistent with the kind table at `:659-660` and with AGENTS.md. Only the sentence is wrong.

CORRECTION INSTRUCTION C3 (doc only; done together with C2's doc edit)
- Behaviour to reach (binding: AC14 "docs … state AC1–AC12"; E25): `docs/local-review.md:650` says that `progress` shows `task.phase.*` text, or `task.lifecycle.*` text for the status fallback of an empty stored progress, and that an unknown code shows the `unknown` entry of its first map (`task.phase.unknown` for progress, `task.code.unknown` for codes), else `task.value.unknown`, never the code. No code change.
- Failing regression test (commit first): `tests/test_task_docs.py::test_r4_c3_the_t1_value_rule_matches_the_display_schema`. Input: the text of `docs/local-review.md` (T1 element contract section). Expected: the section has no sentence that says an unknown code shows only `task.value.unknown`, and it names `task.lifecycle.*` for the progress status fallback. Non-binding: a pin of the exact sentence is enough.
- Scope limits: `docs/local-review.md` and the S13-new docs test only.

## C4: REAL, MINOR

Evidence (own probe `c1/test_v_c4_c6.py`, managed run, `UPDATE acquisition_tasks SET finished_at='infinity'` on one published task):
```
### C4 finished_at=infinity /tasks 503 source_free unavailable
### C4 finished_at=infinity /tasks/<id> 503 source_free unavailable
### C4 finished_at=infinity /tasks/<id>/lineage 503 source_free unavailable
```
- Severity: MINOR (synthetic: only SQL can write `infinity`; producers write `now()`). AC5 says "Each response is HTTP 200", and S13-G20 says "The task reads return HTTP 200 and show a stored value … as unreadable or empty". One tampered row makes the whole TR1 list (every task of the workspace) 503. Partly pre-existing: at `4499aa6`, `AcquisitionTasks.list`/`read` already decoded these columns (`git show 4499aa6:src/smi_tasks/store.py`, lines 415-420). TR1 `page`, TR2 `status` and TR3 are new. I count it as REAL because G20 says that the task reads answer 200 for a tampered stored value. If the panel reads G20 as JSON values only, this is NOT REAL.

CORRECTION INSTRUCTION C4 (if accepted)
- Behaviour to reach (binding: S13-G20 and AC5 for TR1, TR2, TR3; AC13 for `read`): a stored `timestamptz` that Python cannot represent (`infinity`, `-infinity`, year 10000 or later) in `acquisition_tasks.submitted_at`/`finished_at`, `acquisition_attempts.started_at`/`finished_at` or `task_progress_events.recorded_at` reads as null in TR1, TR2, TR3 and TR4, and the read answers 200. Valid times are unchanged (AC13). Non-binding: guard in SQL (`CASE WHEN isfinite(col) AND col < '10000-01-01' THEN col END`) in the S13 reads (`status.page`, `status.status`, `progress.events`) and in the shared reader only for the out-of-range case (G20 allows this change only for values that do not decode). TR1 keeps the tampered task in order; its `submitted_at` reads as null. The ordering and cursor use the stored column in SQL.
- Failing regression test (commit first): `tests/test_task_status.py::test_r4_c4_an_out_of_range_stored_time_reads_as_null`. Input: one published F13 task and one untouched task. SQL sets `finished_at='infinity'` on the first, `submitted_at='-infinity'` on another, `started_at='infinity'` on an attempt and `recorded_at='10000-01-01Z'` on one event. Expected: TR1, TR2, TR3, TR4 each 200, each tampered time null, and the untouched task equal to its value before the tamper.
- Scope limits: `src/smi_tasks/status.py`, `src/smi_tasks/progress.py`, the shared task reader only for this case, S13-new tests. No change for valid data.

## C5: NOT REAL

Evidence: I did not reproduce it. The code reading shows the claim mechanism (`progress.record` writes `head + 1` into `sequence integer`), but the cited requirements do not say what the candidate claims.
- AC2 bounds the read cursor (`after_sequence` "0 to 2,147,483,647"). No contract row or constraint says what the worker does when a task's head reaches 2,147,483,647. Catalog C3.11 (row 53) says "(S17 only; a second ticket confirms the class)" and is about client-chosen cursor state.
- AC1's rollback rule still holds: "A rolled-back transaction leaves no event" (the hunter output shows no attempt row and no event added).
- `run_one(task_id, …)` (`worker.py:246`) takes one named task, so other tasks are not blocked.
- Reaching the bound needs 2^31 events on one task, with 1,000 retained, or an SQL tamper.
- If the panel accepts it anyway: MINOR at most (synthetic). Instruction: `progress.record` refuses a write at `head == progress.MAX_SEQUENCE` with a named owner `EvidenceError` before the insert, the worker transaction rolls back, and the task keeps its stored status. Test `tests/test_task_events.py::test_r4_c5_a_head_at_the_sequence_bound_gives_the_named_error` (SQL sets the `accepted` event sequence to 2147483647; `run_one` raises the named code, no attempt and no event added). Scope: `progress.py`, its owner code registry, S13-new tests.

## C6: NOT REAL

Evidence (own probe `c1/test_v_c4_c6.py`):
```
### C6 TR4 before: 200 governed 1
### C6 TR4 one dangling pair: 200 withheld {'selection': {'kind': 'task_lineage', 'task_id': '1bad6738-…'}, 'reason': 'unavailable'}
```
The behaviour reproduces, but the cited requirements do not cover this input:
- S13-Q8 says "leaves out each support item whose rights were revoked". AC6 says each item "whose current policy denies process, display or retention, whose support is revoked, or that is synthetic". The candidate turns this into "each support item that cannot be shown". A pair that names no observation row is none of the listed cases.
- S13-G20 and the AC6 last bullet cover "a stored JSON value of a wrong type" in `publication_support`, with TR4 answering 200. A dangling pair is the right type, and TR4 does answer 200, with a withheld envelope carrying the closed `reason` `unavailable`, which AC6 allows.
- No product path deletes the rows: `git grep -n -i "delete from knowledge\|delete from derivations\|delete from source_obs\|DELETE FROM ingestion_runs" -- src` finds 0 hits. Retention tombstones rows; it does not delete them, and the expired case reads as `member is None`/not usable and is counted restricted (E76). The input is SQL-only.
- If the panel accepts it: MINOR at most. Leaving out one unknown pair (counted in `support_restricted`) instead of withholding is a product decision about integrity errors.

## C7: REAL, MINOR

Evidence (own reading; I rely on the hunter's timing output, own_repro false): `tests/test_task_recovery.py:76-81` loops `while process.poll() is None and reads < 6`, and the only liveness assertion is `assert reads >= 2` (`:89`). The union assertion (`:90-93`) is checked over the live pages and the post-exit reconnect pages together. Nothing asserts that a worker-written event (any phase other than `accepted`, which admission writes before the worker starts) was read while the worker was alive. Hunter: `live_pages=[['accepted'], [], [], [], [], ['collecting', 'evidence_committed']] … worker_alive_at_loop_end=True … events_after_loop=13`.
- Severity: MINOR (test gap; no wrong product result is shown). S13-A01 says "Observe events through public reads while a real PostgreSQL worker runs", and AC9 says "While a worker runs …, TR3 pages … hold each sequence once, in order". A defect that makes worker events visible only after the worker exits would pass this test. The input is real (the test in the tree).

CORRECTION INSTRUCTION C7 (test only)
- Behaviour to reach (binding: S13-A01, AC9, E35, E46 "each every-item assertion asserts a non-empty set"): the E35 test polls until the worker exits (bounded by a timeout, not by 6 reads). It records which events it read while `process.poll() is None`, and asserts that this set is not empty and holds at least one event other than `accepted`. The union assertions stay.
- Failing regression test: edit `tests/test_task_recovery.py::test_e35_polling_and_a_new_client_from_the_saved_cursor_read_each_event_once_in_order` (S13-new file). Input: as now (`inputs=5`, `pause=0.15`). Expected: `live` events (read while the process is alive) non-empty and with a phase in `{'collecting', 'evidence_committed', 'canonical_committed'}`. Show that it fails against a near-miss (for example, polling only after `process.wait()`), because at HEAD the product passes.
- Scope limits: this test only; no product change.

## C8: REAL, MINOR

Evidence (own reading, `sed -n 202,221p tests/test_task_events.py`): after the two waits, the test calls `progress.record(connection, task_id, 'waiting', effect, code='cost_allowance_exhausted')` with the sequence-3 effect and asserts 5 events. No observation is committed. The test runs no run commit that returns an existing observation, and no worker checkpoint path.
- Severity: MINOR (test gap; the test asserts the implementation's mechanism, `ON CONFLICT DO NOTHING`, instead of the row). E70 says "then a replay of one committed observation (the run commit returns the existing observation)" with the expected result "the replayed commit adds no `evidence_committed` event and raises no error" (S13-G5). No wrong product result is shown. The effect identity `evidence_committed:<attempt>:<observation>` makes the product likely correct.

CORRECTION INSTRUCTION C8 (test only)
- Behaviour to reach (binding: E70, S13-G5, AC1): a test replays one committed observation through the worker path and checks the events.
- Failing regression test: `tests/test_task_events.py::test_r4_c8_e70_a_replayed_observation_commit_adds_no_evidence_event`.
  - Input: an F13 task run by `run_one` with a `before_commit` fault after the `checkpoint` commit that appended `evidence_committed` for the first observation and before the next phase commit. Then a successor `run_one` replays that observation (the run commit returns the existing observation).
  - Expected: exactly one `evidence_committed` and one `canonical_committed` event for that observation (by effect identity), no exception, and the sequences continue with no gap. If no public fault point gives this replay, say so in the report and keep the direct `progress.record` assertion only as a unit check beside it.
- Scope limits: S13-new test files; no product change unless the test shows a duplicate.

## C9 and C10: one class (the R3-C1 structural tests are weaker than the step-back test plan)

### C9: REAL, MINOR

Evidence (own mutation M4 on a copy in `/private/tmp/claude-501/s/627958260929/scratchpad/m4`: KO `'task.discoveryReason.capture_stale': 'capture_stale'`):
```
1091:    'task.discoveryReason.capture_stale': 'capture_stale',
node --test tests/client/tasks.test.mjs  -> ℹ tests 22 ℹ pass 22 ℹ fail 0
HEAD control                             -> ℹ tests 22 ℹ pass 22 ℹ fail 0
```
The walk (`tests/client/tasks.test.mjs:592-626`) removes the expected catalog text before it tokenizes (`tokens(s.document, expected)`), so a catalog text equal to its code passes (G2). It compares only with the baseline tokens (`known`), so a NOT_SHOWN coded key shown raw in the baseline passes (G1, mutation M3 of the hunter; I did not rerun M3).
- Severity: MINOR. The partial-correction rule of REVIEW.md keeps MAJOR only when "the rest of the class still fails the same binding sentence on real input". At HEAD there is no product instance (the hunter's strict walk found `problems 0`, and my HEAD control passes), and the failing inputs are mutated copies, so the input is synthetic. The binding METHOD of R3-C1 ("a Node walk test over every code of every owner set in EN and KO"), as the step-back test plan 2 makes it concrete ("no element text in the whole document contains a token of the union of the code sets"), is only partly met.

### C10: REAL, MINOR

Evidence (own reading, `tests/test_task_parity.py:405-449`): the expected sets for run status (`{'running', 'completed', 'partial', 'waiting'}`), publication availability, the observation status counts (`{'pending', 'applied', 'quarantined', 'skipped'}`), the discovery decision, and allowance enforcement (a substring presence check of `'enforcement': 'atomic_unique_new_posts'`) are literals in the test. `:331-332` (execution and stage sets, test_c12) are literals too. A new writer literal (for example `EvidenceStore.finish(run_id, 'failed')`) would pass.
- Severity: MINOR (synthetic: at HEAD the sets equal the writers). The failure mode is the unknown fallback text, not a raw code, so the R3-C1 binding sentence is not failed on real input. Step-back test plan 3 says "the keys of each code map equal its owner literal set: the Python constants, or an `ast` read of the writer literals for the discovery, allowance and ingestion run sets".

CORRECTION INSTRUCTION C9+C10 (covers C9 and C10; test only, one class)
- Behaviour to reach (binding: the R3-C1 METHOD in S13-r3-accepted and the step-back test plans 2 and 3). Two layers:
  1. Node walk (C9). In each baseline and each leaf render in EN and KO, no element `ownText` token (word boundaries, attributes not checked) equals any code of the union of the `code` maps of `TASK_DISPLAY`, plus the coded wire values of the `NOT_SHOWN` keys (`events[].status`, `events[].outcome`). This check does not subtract the expected text. Also assert that, for every code of every map, the EN and KO texts do not equal the code and do not contain it as a token. Non-binding: list explicit exemptions with a reason if a catalog word equals a code by case-sensitive match.
  2. Python schema-against-owner test (C10). Derive the run status set, the observation status set, the allowance enforcement set and the discovery decision/reason sets from the writers with an `ast` read of `src` (the literal arguments of the writer calls and the column defaults/CHECKs), as test plan 3 says, instead of typed literals. Non-binding: the execution and stage sets (`:331-332`) come from a Python owner constant or an `ast` read of `TaskLineage` `_stages`.
- Failing regression tests (commit first; each fails on a mutated copy, not at HEAD):
  - `tests/client/tasks.test.mjs` test `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code`. Input: the walk stubs. Expected: passes at HEAD. Must fail on mutation M4 (KO `task.discoveryReason.capture_stale` = `capture_stale`) and on M3 (a timeline row that also shows `events[].status` raw).
  - `tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast`. Expected: passes at HEAD. Fails when a copy of `src` adds `evidence.finish(run_id, 'failed')` or a second enforcement literal in `src/smi_tasks/schedules/allowance.py`. The mutation check may use a temporary copy in the test.
- Scope limits: `tests/client/tasks.test.mjs` and `tests/test_task_parity.py` (S13-new) only. No product change, unless the new tests find a product instance, which then goes to the coordinator as a finding.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"","own_repro":false}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":false}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
