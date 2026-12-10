# S13 round 4 — hunter L1 (spec intent) findings

Code head 2ba4b0059850616e0e8b584f715f64e0e4fed311. Correction range ab2c07e..2ba4b00 hunted first, then 4499aa6..2ba4b00.
Count: 0 BLOCKER, 0 MAJOR, 3 MINOR (all MINOR findings are candidates for known issues; none is on the decided list).

---

## S13-R4-L1-1 — E35/A01: the "poll while the worker runs" test reads almost every event after the worker has exited

- Class tag: test-gap (spec-intent)
- Severity: MINOR
- Input: real (the E35 test itself, F13 campaign task with 5 inputs, worker in a separate process on real PostgreSQL).
- Location: `tests/test_task_recovery.py:72-97` (`test_e35_polling_and_a_new_client_from_the_saved_cursor_read_each_event_once_in_order`).
- Expected: S13 §Acceptance S13-A01 "Observe events through public reads while a real PostgreSQL worker runs with simulated I/O; reconnect using the cursor"; contract AC9 "While a worker runs on real PostgreSQL with simulated I/O, TR3 pages from `after=0`, then from each `cursor`, hold each sequence once, in order"; E35 "the test polls TR3 during the run". The module docstring says "The test reads TR3 over loopback HTTP while it runs".
- Actual: the live loop is `while process.poll() is None and reads < 6`, with a 0.1 s sleep. It ends after about 0.9 s, while the worker process (which first imports the stack) runs for about 4.5 s. The only liveness assertion is `reads >= 2`; nothing requires that a worker-written event was read while the worker ran. In the probe the live polls saw `accepted` (written at admission, before the worker starts) and, in the 6th poll only, `collecting` and `evidence_committed`; 13 of the 16 events were read after the worker had exited. With a slightly slower worker start, the live polls see only `accepted` and the test still passes. So a defect that makes the worker events visible only at completion (for example events buffered and written in the completion transaction: same sequences, same order, equal `recorded_at` values still pass `times == sorted(times)`) would pass this test.
- Reproduction: probe `OUT/work/L1/test_l1_e35.py` (a copy of the E35 loop that records what each live poll returned), run through `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -m pytest -p no:cacheprovider -q -s OUT/work/L1/test_l1_e35.py`. Literal output (two runs, same result):
  ```
  E35PROBE reads=6 live_pages=[['accepted'], [], [], [], [], ['collecting', 'evidence_committed']] loop_end_s=0.89 worker_alive_at_loop_end=True worker_total_s=4.49 events_after_loop=13 final_cursor=16
  1 passed, 1 warning in 6.52s
  ```
- Instances of the class: this test only. E36/E37/E38/E84 use pause points (`reached`, `paused`) and do read while the worker is held.

## S13-R4-L1-2 — E70: the "replayed committed observation" clause is tested by a direct `progress.record` call of a waiting effect, not by a replayed observation commit

- Class tag: test-gap (test asserts the implementation's reading)
- Severity: MINOR
- Input: real test in the tree; the gap concerns the worker path, which the test does not reach.
- Location: `tests/test_task_events.py:202-221` (`test_e70_repeated_waits_are_separate_events_and_a_replayed_commit_writes_nothing`).
- Expected: contract E70 "then a replay of one committed observation (the run commit returns the existing observation)" → "the replayed commit adds no `evidence_committed` event and raises no error"; S13-G5 "only a replay of the same commit is not written again".
- Actual: the test takes the effect of sequence 3 (a `waiting` event, effect `waiting:<attempt>:0`) and calls `progress.record(connection, task_id, 'waiting', effect, ...)` directly. No observation is committed again, no `evidence_committed` effect (`evidence_committed:<attempt>:<observation_id>`) is replayed, and the worker checkpoint path (`worker.py:160-187`, which also appends the phase entry) is not run. The row is met only for the owner helper's `ON CONFLICT` clause. By inspection the worker path keys the effect by observation ID, so I found no wrong output; the finding is that the row as written has no test. (E31 `checkpoint` shows that the successor after a checkpoint rollback does not call `on_commit` again for that observation, so I found no real input that replays an observation commit through the worker; if none exists, the contract row needs a stated reason instead of this test.)
- Reproduction: `sed -n 202,221p tests/test_task_events.py` — lines 216-220:
  ```
  effect = sql(tasks, "SELECT effect FROM task_progress_events WHERE task_id=%s AND sequence=3", (task_id,))[0]['effect']
  with tasks.db.connect() as connection:
      progress.record(connection, task_id, 'waiting', effect, code='cost_allowance_exhausted')
  assert len(all_events(tasks, task_id)) == 5
  ```
- Instances: this row only.

## S13-R4-L1-3 — AC11 `[data-task-facts]`: the TR4 G27 facts are not `task.fact.*` labelled and three of them are outside the facts element; docs say otherwise

- Class tag: spec-intent (narrow reading) / doc
- Severity: MINOR
- Input: real (every task; any TR4 read opened from T1).
- Location: `src/smi_review/static/client/workspace.mjs:377-391`; `docs/local-review.md:650`; `tests/test_task_parity.py` (`test_e53_e82_parity_of_the_retired_lineage_page`, the `having(report, 'data-fact', key)` loop).
- Expected: contract AC11 element text contract: "`[data-task-facts]`: the G27 facts of TR2 and TR4 (initiator, immutable scope, limits, attempt limit, proposal approval, original authority and producer, resumed by, recorded phases, resource limits), each in an element `[data-fact="<key>"]` with a `task.fact.*` label (S13-G27)". `docs/local-review.md:650` repeats "the facts of TR2 and TR4, each in `[data-fact="<key>"]` with a `task.fact.*` label".
- Actual:
  - The TR4 facts use `task.lineage.authority`, `task.lineage.limits`, `task.lineage.producer`, `task.lineage.resumedBy` and `task.lineage.phases`. No `task.fact.*` key exists for them (the `task.fact.*` namespace has only the 19 TR2 facts and `task.fact.none`).
  - `producer`, `resumed_by` and `recorded_phases` are rendered inside `[data-lineage-attempts]` (`workspace.mjs:381-391`), not inside the `[data-task-facts="lineage"]` section (`workspace.mjs:377-379`, which holds only `authority` and `resource_limits`).
  - The parity test checks only that an element with `data-fact=<key>` exists anywhere in the page, so it accepts the implementation's reading.
  - Text for the user is translated (EN and KO exist), so the user impact is small; the deviation is from the literal element contract and the doc sentence is false for TR4.
- Reproduction (Node, from the tree, writes nothing):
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
- Instances: the five TR4 facts above; the doc sentence `docs/local-review.md:650`. (Same line also says "A code that the client does not know shows `task.value.unknown`", but an unknown `progress` phase shows `task.phase.unknown` through `TASK_PHASE_TEXT.unknown`; the T1 display table at `docs/local-review.md:661` states the rule correctly.)

---

## Probes run with no finding (for the record)

- KeyError 'stages' (S13-decided known limit). The only S13 test that reads `['stages']` from a TR4 HTTP body before any other key is `tests/test_task_parity.py:229` (`lineage = client.get(...)[1]['data']`, no status check). A `KeyError: 'stages'` there means the TR4 reply had `data` without `stages`: an error envelope (`error_envelope` builds `data: {}`) or a withheld envelope (`data` = the metadata `{selection, reason}`). The router fails a governed read closed to withheld when `checked_at > now` or the display deadline (`checked_at + 30 s`, `PresentationSettings.display_max_age_seconds` default 30) has passed (`api/contracts.py:190-201`), and `current.py` withholds on `ingested_support_not_found`/`knowledge_interpretation_not_found`. Probes: (1) PostgreSQL `now()` minus the Python wall clock over 200 samples: `SKEW db_now_minus_python_now: max=-0.002636s min=-0.006001s ahead_count=0/200` (no DB clock lead); (2) the four lineage parity tests with `SMI_TEST_CLOCK_BASE` two hours in the past (a long-session frozen clock): `4 passed`. Not reproduced; no product deletion of knowledge assertions or source rows exists (`git grep "DELETE FROM knowledge_assertions\|DELETE FROM source_observations" -- src`: no hits). Cause not established.
- E74 no-update case (not in the tests): second run of the same F13 input → `no_usable_update`, `publication_support []`, TR4 `200 source_free None [] 0`; events `accepted, collecting, evidence_committed, canonical_committed, publication_prepared, completed` (contract-conformant).
- TR2 vs TR4 attempt times: DB TimeZone `Etc/UTC`; both `2026-12-10T08:01:13.179843+00:00`.
- `node tools/check_client.mjs`: `Client catalogs passed: 827 keys in EN/KO; 453 references checked.`; KO `task.*` values equal to EN: 0; KO `task.*` values with no Hangul: 0.
- `node --test tests/client/*.test.mjs`: 136 pass, 1 fail (`decisions-catalog.test.mjs:152`, `EACCES unlink` in the OS temp dir: sandbox permission, not product code).
- Code read against AC1-AC14: event writes on all four admission paths and every worker phase transaction, effect identities, retention in the writing statement set, one-statement TR3 snapshot and reset rule, TR1 keyset with `limit + 1`, state predicate order, `waiting`/`resumable`/`retry_not_before` rules, TR4 checked/shown/restricted/truncated arithmetic for ≤10,000 and >10,000 items, the T1 G24 cursor loop, reset rebuild, acceptance and history notes, links, legacy retirement routes. No other deviation found.
