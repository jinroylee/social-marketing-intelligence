# S13 review round 4 — candidates (merged; no votes in this file)

Review head: tree 70dbdec4eccd12c4c772e544bd5196cb0abc0e96, code head 2ba4b0059850616e0e8b584f715f64e0e4fed311. Ticket base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2.
Sources: verify-r3.md (verify step), hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md (all in this directory; probe scripts under work/).
PRE-EXISTING was checked with `git show 4499aa6:<path>` / `git cat-file -e 4499aa6:<path>`.
Decided-list check: the R2/R3 known issues in S13-decided.md were compared with each candidate. C1 touches the known limit "one run showed a single KeyError: 'stages' at the TR4 read that was not reproduced"; it is kept because it brings new evidence (a reproduced cause). No other candidate is on the decided list.

Summary table

| ID | Lens(es) | Tag | Proposed severity | Real/synthetic | PRE-EXISTING |
|---|---|---|---|---|---|
| C1 | L2, L3, L4 | composition-order / registry-drift / timing-dependent test | MAJOR (L2, L3: MAJOR; L4: MINOR) | disputed: real environment trigger (L2, L3) vs synthetic (L4) | no |
| C2 | L1, L4 | spec-intent / doc-drift | MINOR | real | no |
| C3 | L3, L4 (L1 side note) | doc-drift | MINOR | real for the `queued` instance (L4); synthetic for the unknown-code instance (L3) | no |
| C4 | L2 | hostile-input | MINOR | synthetic | partly (see C4) |
| C5 | L2 | hostile-input | MINOR | synthetic | no |
| C6 | L2 | hostile-input | MINOR | synthetic | no |
| C7 | L1 | test-gap | MINOR | real | no |
| C8 | L1 | test-gap | MINOR | real (test in tree) | no |
| C9 | verify (row 32, G1, G2) | test-gap (PARTIAL of accepted MAJOR R3-C1) | MAJOR per the ticket rule for PARTIAL rows; input synthetic (REVIEW.md cap: MINOR at most) | synthetic | no |
| C10 | verify (row 33, G3) | test-gap (PARTIAL of accepted MAJOR R3-C1) | MAJOR per the ticket rule for PARTIAL rows; input synthetic (REVIEW.md cap: MINOR at most) | synthetic | no |

---

## C1 — TR4 compares the database `checked_at` with the review-process clock; a database clock that leads withholds TR4 (cause of the `KeyError: 'stages'`)
- Lenses: L2 (S13-R4-L2-1), L3 (S13-R4-L3-1), L4 (S13-R4-L4-1). Tag: composition-order, registry-drift, timing-dependent test.
- Proposed severity: MAJOR (L2 and L3 MAJOR; L4 MINOR because it treats the clock lead as synthetic).
- PRE-EXISTING: no (`src/smi_review/task_reads.py` does not exist at 4499aa6).
- file:line: `src/smi_review/task_reads.py:120` `return compose_governed(view['data'], view['owners'], metadata=metadata)` (no `request_time`); consumed by `src/smi_review/api/router.py:137` (`now = result.request_time or self.clock()`) and `src/smi_review/api/contracts.py:192-194` (`if checked > utc(now) ...: raise ValueError` → withheld). `checked` is the database `now()` of `IngestedEvidence.validity` (`src/smi_ingestion/support/reader.py`) through `src/smi_tasks/lineage/current.py:135`.
- Expected: contract AC5/AC6 (TR4 is governed with stages, authority, attempts, publications, support for a task with support; withheld only for the owner outcomes; "`checked_at`, `frontier` keyed by owner and `display_valid_until` follow the S10 rules"). `src/smi_review/api/AGENTS.md:13`: "request time (`ApiRead.request_time`) comes from the owner transaction". `docs/architecture.md:57`: "the router takes its request time from the owner transaction". Other governed reads pass it: `src/smi_review/decisions/governed.py:111`, `src/smi_review/graph_routes.py:100`, `src/smi_review/workspace.py:236`.
- Actual: TR4 is the only `compose_governed` caller without `request_time` (`git grep -n "compose_governed(" -- src`). When the database clock leads the process clock by more than the read latency (measured 1-23 ms), TR4 is `withheld` with `data = {selection, reason: 'unavailable'}`; `tests/test_task_parity.py:229` then raises `KeyError: 'stages'`.
- Reproductions (verbatim):
  - L2 `OUT/work/L2/probe_clock.py`, run `review-20261210165522-46000`:
    ```
    ### db_now - py_before (ms): min -0.514 median -0.430 max 0.883
    ### py_after - db_now (ms): min 1.240 median 1.293 max 2.551; negatives 0/300
    ### TR4 states over 100 reads: {'governed': 100}
    ### TR4 py_after_response - checked_at (ms): min 5.399 median 7.156 max 22.704
    ```
  - L2 `OUT/work/L2/probe_skew.py`, run `review-20261210165807-48279` (app clock set `lead` ms behind real time via `client.app.api.clock`):
    ```
    ### DB clock 0 ms ahead: TR4 (status, content_state) over 20 reads: {(200, 'governed'): 20}
    ### DB clock 5 ms ahead: TR4 (status, content_state) over 20 reads: {(200, 'governed'): 20}
    ### DB clock 10 ms ahead: TR4 (status, content_state) over 20 reads: {(200, 'withheld'): 20}
    ### the test_task_parity access lineage["stages"] on this body raises KeyError 'stages'; data = {'selection': {'kind': 'task_lineage', 'task_id': 'ccbfcd81-...'}, 'reason': 'unavailable'}
    ### same lead, TR2: 200 source_free
    ```
  - L3 `OUT/work/L3/test_l3_probe.py`, run `review-20261210171016-59824` (router clock 50 ms behind):
    ```
    P1 samples=200 db_now_after_process_now=0 max_lead_s=-0.001144 min_lead_s=-0.002344
    P2 TR4 x200 unpatched: {(200, 'governed'): 200}
    P3 TR4 status=200 content_state=withheld data={'selection': {'kind': 'task_lineage', 'task_id': 'fdb2cbd2-...'}, 'reason': 'unavailable'}
    P3 data["stages"] -> KeyError: 'stages'
    P4 TR4 status=200 content_state=governed stages={'queue': 'accepted', 'source': 'completed', 'ingestion': 'completed', 'publication': 'published', 'completion': 'usable_update'}
    ```
    (P4 = same clock, with the owner `checked_at` passed as `request_time`.)
  - L4 `OUT/work/L4/test_probe_l4_tr4_clock.py`, run `review-20261210171044-60375` (router clock 1 s behind): `skewed TR4: 200 withheld {... 'reason': 'unavailable'}`, `skewed TR2: 200 source_free True`, `KeyError: KeyError('stages')`.
  - L1 (no finding; for completeness): `SKEW db_now_minus_python_now: max=-0.002636s min=-0.006001s ahead_count=0/200`; four lineage parity tests with `SMI_TEST_CLOCK_BASE` two hours in the past: `4 passed`. L1 did not establish the cause.
- Real or synthetic: disputed. L2/L3: real environment trigger (`docs/development.md:23` allows PostgreSQL in Docker or another instance, a separate clock; the decided list records one real `KeyError: 'stages'` in the full suite). L4: the clock lead itself is synthetic in the probes (injected through the router `clock` parameter); on this host the database clock is 0.3-6 ms behind.
- All instances: product `task_reads.py:120` (governed); `task_reads.py:117` (owner-withheld `ApiRead` without `request_time`; envelope `checked_at` only, no functional effect). L4 also notes the same cross-clock comparison withholds when a member expiry falls between `checked_at` and the router clock. Tests that read TR4 `data` without a `content_state` check: `tests/test_task_parity.py:225,229`, `tests/test_task_lineage_support.py:68-71` (helper `lineage`, used at 86, 102, 115, 120, 176), `tests/test_task_reads_http.py:199`.

## C2 — AC11 `[data-task-facts]`: the TR4 G27 facts have `task.lineage.*` labels, not `task.fact.*`, and three sit outside the facts element; docs state the contract wording
- Lenses: L1 (S13-R4-L1-3), L4 (S13-R4-L4-2). Tag: spec-intent / doc-drift. Proposed severity: MINOR. Input: real (every TR4 read opened from T1). PRE-EXISTING: no (base `workspace.mjs` and `docs/local-review.md` have no `data-fact` / `data-task-facts`).
- file:line: `src/smi_review/static/client/workspace.mjs:377-391`; `docs/local-review.md:650`; `tests/test_task_parity.py` (`test_e53_e82_parity_of_the_retired_lineage_page`, `having(report, 'data-fact', key)` loop).
- Expected: contract AC11: "`[data-task-facts]`: the G27 facts of TR2 and TR4 (initiator, immutable scope, limits, attempt limit, proposal approval, original authority and producer, resumed by, recorded phases, resource limits), each in an element `[data-fact="<key>"]` with a `task.fact.*` label (S13-G27)". `docs/local-review.md:650`: "the facts of TR2 and TR4, each in `[data-fact="<key>"]` with a `task.fact.*` label."
- Actual: TR4 facts use `task.lineage.authority`, `task.lineage.limits`, `task.lineage.producer`, `task.lineage.resumedBy`, `task.lineage.phases`; `producer`, `resumed_by`, `recorded_phases` are inside `[data-lineage-attempts]` (`:381-391`), not the `[data-task-facts="lineage"]` section (`:377-379`). The parity test accepts any element with `data-fact=<key>` anywhere. EN and KO texts exist.
- Reproduction (verbatim, L1):
  ```
  node --input-type=module -e "import('./src/smi_review/static/client/catalogs.mjs').then(c => console.log(JSON.stringify(Object.keys(c.catalogs.en).filter(k=>k.startsWith('task.fact.')))))"
  ["task.fact.status","task.fact.outcome","task.fact.workspace","task.fact.origin","task.fact.initiator","task.fact.submitted","task.fact.finished","task.fact.scope_version","task.fact.scope","task.fact.limits","task.fact.attempt_limit","task.fact.proposal_approval","task.fact.execution","task.fact.execution_owner","task.fact.progress","task.fact.coverage","task.fact.failure","task.fact.waiting","task.fact.attempts","task.fact.none"]
  grep -n "data-fact" src/smi_review/static/client/workspace.mjs
  378:    facts.append(labelled((tr, value) => tr.t('task.lineage.authority', {value}), at('authority'), {'data-lineage-authority': '', 'data-fact': 'authority'}),
  379:      labelled((tr, value) => tr.t('task.lineage.limits', {value}), at('limits'), {'data-lineage-limits': '', 'data-fact': 'resource_limits'}));
  388:        labelled((tr, value) => tr.t('task.lineage.producer', {value}), field('producer'), {'data-producer': '', 'data-fact': 'producer'}),
  390:        labelled((tr, value) => tr.t('task.lineage.resumedBy', {value}), field('resumed_by'), {'data-resumed-by': '', 'data-fact': 'resumed_by'}),
  391:        labelled((tr, value) => tr.t('task.lineage.phases', {value}), field('phases'), {'data-phases': '', 'data-fact': 'recorded_phases'}));
  ```
  L4 adds: the import-time map check (`['task.fact.', TASK_FACT_TEXT, ['task.fact.none']]` in `catalogs.mjs`) forbids a `task.fact.*` key without a `TASK_FACT_TEXT` entry.
- All instances: the five TR4 facts (workspace.mjs:378, 379, 388, 390, 391) and `docs/local-review.md:650`. The 19 TR2 facts in `tasks.mjs` use `task.fact.*`.

## C3 — `docs/local-review.md:650` value-text rule for the T1 facts disagrees with the R3 display schema (and with line 659/660 of the same section)
- Lenses: L3 (S13-R4-L3-2), L4 (S13-R4-L4-3); L1 noted the same sentence as a side instance of S13-R4-L1-3. Tag: doc-drift (stale prose after the correction range). Proposed severity: MINOR. PRE-EXISTING: no (sentence absent at base).
- file:line: `docs/local-review.md:650` vs `src/smi_review/static/client/catalogs.mjs:443` (`progress: record({phase: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)})`) and `codeText` (`catalogs.mjs:485-489`).
- Expected (doc text): "The values of `status`, `outcome`, `origin`, `execution` and `progress` show the `task.lifecycle.*`, `task.outcome.*`, `task.origin.*`, `task.execution.*` and `task.phase.*` text. ... A code that the client does not know shows `task.value.unknown`, never the code."
- Actual: (a) the `progress` fact shows `task.lifecycle.*` text (not `task.phase.*`) for the status fallback values `queued`, `collecting`, `ingesting`, `publishing`, `failed`; TR2 gives `progress.phase` = stored status when stored progress is `{}` (every queued task, `schema.sql:88` default `'{}'`; `tests/test_task_status.py:485`). (b) An unknown `progress` code shows `task.phase.unknown` ("Unknown step"), not `task.value.unknown`; at `ab2c07e` it showed "Unknown value". `docs/local-review.md:659-660` (kind table) states the new rule, so the section contradicts itself.
- Reproductions (verbatim):
  - L4 (Node, from the tree):
    ```
    progress.phase "zzz" -> task.phase.unknown data-value= zzz
    progress.phase "unknown" -> task.phase.unknown data-value= unknown
    progress.phase "queued" -> task.lifecycle.queued data-value= queued
    progress.phase "waiting" -> task.phase.waiting data-value= waiting
    status zzz -> task.value.unknown
    ```
  - L3:
    ```
    $ node work/L3/probe_display.mjs <tree>          # code head 2ba4b00
    progress unknown-to-client: text="Unknown step" data-value="retrying"
    progress wire unknown: text="Unknown step" data-value="unknown"
    status unknown-to-client: text="Unknown value" data-value="paused"
    execution unknown-to-client: text="Unknown value" data-value="paused"
    $ node work/L3/probe_old.mjs work/L3/old          # catalogs.mjs at ab2c07e
    ab2c07e progress retrying: "Unknown value"
    ab2c07e progress unknown: "Unknown value"
    ```
- Real or synthetic: instance (a) real (every queued task); instance (b) synthetic per L3 (TR2 closes `progress.phase` to the owner set or `unknown`; a tampered row gives wire `unknown`).
- All instances: the two sentences of `docs/local-review.md:650`. `src/smi_review/static/client/AGENTS.md:19` states the rule correctly.

## C4 — An out-of-range stored timestamp makes TR1 (whole list), TR2, TR3 and TR4 answer 503
- Lens: L2 (S13-R4-L2-2). Tag: hostile-input (catalog C3.7). Proposed severity: MINOR. Input: synthetic (SQL tamper; producers write `now()`).
- PRE-EXISTING: partly. At 4499aa6, `AcquisitionTasks.list` (`src/smi_tasks/store.py:419-420`) already decoded `submitted_at` for the retired `/tasks` list and `AcquisitionTasks.read` (`store.py:537,542`) decoded `submitted_at`, `finished_at`, `started_at`. New in S13: the TR1 `status.page` fetch (also `finished_at`), the TR2 read in `status.py`, and the TR3 read in `progress.py` (both files new).
- file:line: `src/smi_tasks/status.py:79` (TR1 page fetch), `:274`, `:278` (TR2 task row and attempts), `src/smi_tasks/progress.py:163-174` (TR3), TR4 through `AcquisitionTasks.read`.
- Expected: AC5 "Each response is HTTP 200"; E19 TR1 200 under a tamper; catalog C3.7 out-of-range UTC conversions read as unknown and never raise.
- Actual: psycopg's timestamptz loader raises `DataError` at the fetch; `owner_call` maps it to 503.
- Reproduction (verbatim, `OUT/work/L2/probe_db.py::test_probe_timestamps`, run `review-20261210165404-44956`):
  ```
  ### event recorded_at=infinity | TR3: (503, 'source_free', [], {'code': 'unavailable', ...})
  ### event recorded_at=10000-01-01Z | TR3: (503, 'source_free', [], {'code': 'unavailable', ...})
  ### attempt started_at=infinity | TR2: (503, ...)        | TR4: (503, ...)   | TR1: (200, ...)
  ### task finished_at=10000-01-01Z | TR1 /tasks: (503, 'source_free', [], {'code': 'unavailable', 'phase': 'request', ...})
  ### task finished_at=10000-01-01Z | TR2: (503, ...)  | TR2 of the untouched task: (200, ...)  | TR4: (503, ...)
  ### task submitted_at=-infinity | TR1 /tasks: (503, ...) | TR2: (503, ...) | TR4: (503, ...)
  ### control recorded_at=9999-12-31T23:59:59Z | TR3: (200, 'source_free', [...], None)
  ```
- All instances: `acquisition_tasks.submitted_at`, `finished_at` (TR1, TR2, TR4); `acquisition_attempts.started_at`, `finished_at` (TR2, TR4); `task_progress_events.recorded_at` (TR3).

## C5 — A stored event sequence at the integer bound makes every `run_one` of that task raise (poison task)
- Lens: L2 (S13-R4-L2-3). Tag: hostile-input (catalog C3.11). Proposed severity: MINOR. Input: synthetic (about 2^31 events per task; SQL tamper). PRE-EXISTING: no (`src/smi_tasks/progress.py` and `task_progress_events` are new).
- file:line: `src/smi_tasks/progress.py:137` (`head.s+1` into `sequence integer`, `src/smi_tasks/schema.sql:156`); `src/smi_tasks/worker.py` (the `collecting` write in the attempt-insert transaction).
- Expected: AC2 cursor domain 0 to 2,147,483,647; AC1 the worker writes each event in its phase transaction; catalog C3.11 a stored state at its bound gives a named error, no other exception.
- Actual: `psycopg.errors.NumericValueOutOfRange` propagates from `run_one`; no attempt row, task stays `queued`; each later `run_one` raises again.
- Reproduction (verbatim, `OUT/work/L2/probe_db.py::test_probe_sequence_overflow`, run `review-20261210165404-44956`):
  ```
  ### run_one after accepted at sequence 2^31-1: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
  ### task row after: [{'status': 'queued', 'outcome': None, 'failure_code': None, 'progress': {}}]
  ### events after: [{'sequence': 2147483647, 'phase': 'accepted'}]
  ### attempts after: []
  ### second run_one: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
  ### task row after second: [{'status': 'queued', 'outcome': None, 'failure_code': None}]
  ### TR3 after=2147483647: (200, 'source_free', ['cursor', 'events', 'head', 'removed_through', 'reset'], None)
  ```
- All instances: `progress.record` is the only sequence writer (worker and the four admission paths).

## C6 — One unknown support pair or one unknown interpretation ID withholds the whole TR4
- Lens: L2 (S13-R4-L2-4). Tag: hostile-input (catalog C3.7). Proposed severity: MINOR. Input: synthetic (SQL tamper; no producer deletes source, derivation or knowledge rows). PRE-EXISTING: no (`src/smi_tasks/lineage/current.py` is new; the owner error codes existed at base).
- file:line: `src/smi_tasks/lineage/current.py:142-145` (`ingested_support_not_found`, `knowledge_interpretation_not_found` → `{'outcome': 'withheld', 'reason': 'unavailable'}` for the whole read).
- Expected: S13-Q8 and AC6: leave out each support item that cannot be shown, count it in `support_restricted`, keep the other TR4 keys ("The other keys of TR4 stay in the read; the envelope stays governed"); S13-G20/AC6: a tampered stored value in `publication_support` reads as empty or unreadable, TR4 answers 200 with its data.
- Actual: TR4 `withheld`, `data` holds only `selection` and `reason`.
- New evidence vs decided list: the known limit "TR4 withheld reason is `unavailable`" names the reason value only; this shows one item withholds the whole read. R2-C2 (support entries → 400/404) is a different path.
- Reproduction (verbatim, `OUT/work/L2/probe_db.py::test_probe_dangling_support`, run `review-20261210165404-44956`):
  ```
  ### TR4 before: (200, 'governed', ['attempt_count', 'attempts', 'attempts_truncated', 'authority', 'costs_href', 'include_synthetic'], None)
  ### TR4 one dangling prepared pair: (200, 'withheld', {'selection': {'kind': 'task_lineage', 'task_id': '619cb3cb-...'}, 'reason': 'unavailable'}, None, None)
  ### TR4 one unknown interpretation id: (200, 'withheld', {'selection': {'kind': 'task_lineage', 'task_id': '619cb3cb-...'}, 'reason': 'unavailable'}, None)
  ```
- All instances: the two codes at `current.py:143`; also a dangling pair in a publication's `support` from `KnowledgePublications.read`.

## C7 — E35/A01: the "poll while the worker runs" test reads almost every event after the worker exits
- Lens: L1 (S13-R4-L1-1). Tag: test-gap. Proposed severity: MINOR. Input: real (the E35 test itself, real PostgreSQL, worker in a separate process). PRE-EXISTING: no (`tests/test_task_recovery.py` is new).
- file:line: `tests/test_task_recovery.py:72-97` (`test_e35_polling_and_a_new_client_from_the_saved_cursor_read_each_event_once_in_order`).
- Expected: spec S13-A01 "Observe events through public reads while a real PostgreSQL worker runs with simulated I/O; reconnect using the cursor"; contract AC9 "While a worker runs ... TR3 pages from `after=0`, then from each `cursor`, hold each sequence once, in order"; E35 "the test polls TR3 during the run".
- Actual: the live loop is `while process.poll() is None and reads < 6` with 0.1 s sleep (~0.9 s) while the worker runs ~4.5 s; the only liveness assertion is `reads >= 2`. A defect that makes worker events visible only at completion would pass.
- Reproduction (verbatim; probe `OUT/work/L1/test_l1_e35.py`, `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -m pytest -p no:cacheprovider -q -s OUT/work/L1/test_l1_e35.py`, two runs, same result):
  ```
  E35PROBE reads=6 live_pages=[['accepted'], [], [], [], [], ['collecting', 'evidence_committed']] loop_end_s=0.89 worker_alive_at_loop_end=True worker_total_s=4.49 events_after_loop=13 final_cursor=16
  1 passed, 1 warning in 6.52s
  ```
- All instances: this test only (E36/E37/E38/E84 use pause points).

## C8 — E70: the "replayed committed observation" clause is tested by a direct `progress.record` of a waiting effect, not by a replayed observation commit
- Lens: L1 (S13-R4-L1-2). Tag: test-gap (test asserts the implementation's reading). Proposed severity: MINOR. Input: real test in the tree; hunter found no wrong output in the worker path by inspection. PRE-EXISTING: no (`tests/test_task_events.py` is new).
- file:line: `tests/test_task_events.py:202-221` (`test_e70_repeated_waits_are_separate_events_and_a_replayed_commit_writes_nothing`).
- Expected: contract E70 "then a replay of one committed observation (the run commit returns the existing observation)" → "the replayed commit adds no `evidence_committed` event and raises no error"; S13-G5.
- Actual: the test calls `progress.record(connection, task_id, 'waiting', effect, ...)` with the effect of sequence 3 (`waiting:<attempt>:0`); no observation commit is replayed and the worker checkpoint path (`worker.py:160-187`) is not run.
- Reproduction (verbatim, `sed -n 202,221p tests/test_task_events.py`, lines 216-220):
  ```
  effect = sql(tasks, "SELECT effect FROM task_progress_events WHERE task_id=%s AND sequence=3", (task_id,))[0]['effect']
  with tasks.db.connect() as connection:
      progress.record(connection, task_id, 'waiting', effect, code='cost_allowance_exhausted')
  assert len(all_events(tasks, task_id)) == 5
  ```
- All instances: this row only.

## C9 — R3-C1 verify row 32 PARTIAL: the Node walk test passes on two wrong-code cases
- Source: verify-r3.md row 32, Class gaps G1 and G2. Tag: test-gap; PARTIAL of accepted MAJOR R3-C1. Proposed severity: MAJOR (original severity, per the ticket rule that a PARTIAL becomes a candidate with its original severity); the input is synthetic (mutated copies), so REVIEW.md caps it at MINOR. PRE-EXISTING: no (`tests/client/tasks.test.mjs` is new).
- file:line: `tests/client/tasks.test.mjs:592-626`, specifically `:602` (`known = tokens(baseline)`) and `:617` (`tokens(s.document, expected)`); `tests/test_task_parity.py:109` (`events[].status`, `events[].outcome` declared NOT_SHOWN).
- Expected: S13-r3-accepted C1 METHOD ("every coded leaf goes through its owner map ...", "a Node walk test over every code of every owner set in EN and KO"); step-back §3 test plan 2 ("no element text in the whole document contains a token of the union of the code sets").
- Actual: G1 — a coded wire key in NOT_SHOWN shown raw passes the whole Node suite and the static guard (mutation M3). G2 — a KO catalog text equal to its raw code passes every check (mutation M4).
- Reproductions (verbatim from verify-r3.md; control M0 has exactly 1 environment failure):
  - M3: `EVENT ROWS: ["대기열에 접수됨2026-11-01T00:00:05+00:00collecting시도 1","소스 수집 시작2026-11-01T00:00:05+00:00collecting시도 1"]`; `node --test work/verify/mut/M3/tasks.test.mjs` gives `ℹ pass 21 ℹ fail 1` (the M0 control failure).
  - M4 (`'task.discoveryReason.capture_stale': 'capture_stale'` in KO): `DISCOVERY REASON: "이유: capture_stale"`; `node --test work/verify/mut/M4/tasks.test.mjs` gives `ℹ pass 21 ℹ fail 1` (the M0 control failure).
  - At HEAD: P1 `rawLooking []` over 314 map entries; P3 strict walk `renders 551 problems 0` (no product instance).
- All instances: G1 and G2.

## C10 — R3-C1 verify row 33 PARTIAL: the schema-against-owner Python test types several owner sets instead of reading the writers
- Source: verify-r3.md row 33, Class gap G3. Tag: test-gap; PARTIAL of accepted MAJOR R3-C1. Proposed severity: MAJOR (original severity, per the ticket rule); the input is synthetic (no such writer at HEAD), so REVIEW.md caps it at MINOR. PRE-EXISTING: no (`tests/test_task_parity.py` is new).
- file:line: `tests/test_task_parity.py:426` (run status), `:428` (availability), `:432` (allowance enforcement, a substring presence check), `:443` (observation status), `:331-332` (execution and stage, test_c12); test body `:377-449`.
- Expected: step-back §3 test plan 3: "the keys of each code map equal its owner literal set: the Python constants, or an `ast` read of the writer literals for the discovery, allowance and ingestion run sets".
- Actual: these expected sets are literals in the test; a new writer value (for example `evidence.finish(run_id, 'failed')` or a second enforcement literal in `schedules/allowance.py`) would pass the test with no map entry (the screen would show the unknown fallback, not the raw code).
- Reproduction: by reading only (verify-r3.md G3); at HEAD the sets equal the writers (row 27).
- All instances: the five lines above.

---
Hunter probes with no finding are listed at the end of each hunt-L<n>.md file. L4 also notes that the S13-r3fix guard log has 22 ASSERTION_CHANGE lines, all in the decided files (the "16" in S13-decided.md is a stale count, not a new diagnostic); not a candidate.
