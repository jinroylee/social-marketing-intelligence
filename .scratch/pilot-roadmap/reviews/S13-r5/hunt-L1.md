# S13 round 5 hunt, lens L1 (spec intent)

Scope: the correction range `2ba4b00..7cc96c9` (src, tests, docs) and the classes of the round 4 accepted findings (C1, C3, C7, C8, C9+C10) on `4499aa6..7cc96c9`. Probes are in `OUT/work/hunt-L1/` (`m5`, `m6`, `m7`: mutated copies of the client and the Node tests; `probe/`: two pytest probes run through the managed wrapper).

Result: 2 candidates. Both are MINOR test gaps in S13-new tests. Neither shows a product defect.

## S13-R5-L1-1: the R4-C9 walk never renders an event `outcome`, so a raw `events[].outcome` passes

- Class tag: test-gap (class of R4-C9).
- Severity: **MINOR**. The input is synthetic: the failing case is a mutated copy. At HEAD no product instance exists (see the control probe below).
- At the base 4499aa6: not applicable. The test is new in S13.
- Location: `tests/client/tasks.test.mjs:656-695` (test `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code`). The walk bases are at `:674`, and the fixture `event` is at `:61`.
- Expected: the C9 correction instruction (S13-r4-accepted, "CORRECTION INSTRUCTION C9+C10", layer 1) says that no element `ownText` token equals any code of the `TASK_DISPLAY` maps, "plus the coded wire values of the `NOT_SHOWN` keys (`events[].status`, `events[].outcome`)". The binding source is the R3-C1 method plus step-back test plan 2: "no element text in the whole document contains a token of the union of the code sets".
- Actual: `CODE_UNION` contains the `TASK_OUTCOME_TEXT` keys. But every event that the walk renders comes from `event(sequence, phase)`, which has `status: 'collecting'` and `outcome: null` (`:61`). The walk varies only the `TASK_DISPLAY` leaves. `events[].outcome` is in `NOT_SHOWN`, so the walk never sets it.
  - As a result, a timeline row that shows the raw outcome is never checked.
  - `events[].status` is checked only for the one fixed value `collecting`. A raw status of `failed` is also never checked: `failed` is in the 16 global `CODE_WORDS` exemptions, and no event with that status is rendered.
- Reproduction (mutated copy `OUT/work/hunt-L1/m5`; `tasks.mjs` `eventRow` gets one line):
  ```
  > if (typeof event.outcome === 'string') row.append(rows.value('span', event.outcome, {'data-raw': ''}));
  (cd m5 && node --test tests/client/tasks.test.mjs)   -> ℹ tests 23 ℹ pass 23 ℹ fail 0
  (cd m5 && node --test tests/client/*.test.mjs)       -> 133 tests, 3 fail; all 3 are copy-environment ENOENT (tools/check_client.mjs, src/smi_review/http.py not copied), none about the raw outcome
  ```
  Control M3 (`OUT/work/hunt-L1/m6`): the same line with `event.status` instead fails the R4-C9 test (`pass 22, fail 1`). This works only because the fixture status is the non-exempt word `collecting`.
- Real input: a real TR3 `completed` event carries `outcome` (for example `usable_update`; contract AC1 `outcome` only on `completed`), and T1 renders every TR3 event. So the mutation reaches real wire values. The tests just never send one.
- Control at HEAD (`OUT/work/hunt-L1/m7`): I changed the exemption so that an exempt word fails when it is the whole own text of an element. The result was `pass 1, fail 0`. No element at HEAD shows an exempt code as its whole text, so there is no product instance.
- Instances of the class: `events[].outcome` (never rendered non-null), and `events[].status` (one fixed value, never varied over `TASK_STATUS_TEXT`). I found no other `NOT_SHOWN` coded key.

## S13-R5-L1-2: the R4-C8 test does not replay the observation commit that its name and docstring describe

- Class tag: test-gap (class of R4-C8; spec-intent of E70).
- Severity: **MINOR**. This is test-only. No duplicate event or product defect is shown. The input is real: an F13 task through the public worker path `OfflineTaskWorker.run_one`.
- At the base 4499aa6: not applicable. The test is new in S13.
- Location: `tests/test_task_events.py:224-254` (`test_r4_c8_e70_a_replayed_observation_commit_adds_no_evidence_event`). The docstring says that "the successor replays that observation".
- Expected: contract E70 says "a replay of one committed observation (the run commit returns the existing observation) … the replayed commit adds no `evidence_committed` event and raises no error". The C8 instruction asks for a test that "replays one committed observation through the worker path". If no public fault point gives this replay, the report must "say so … and keep the direct `progress.record` assertion only as a unit check beside it".
- Actual: after the `canonical` fault, the successor does not run the evidence commit again. It calls `progress.record` for `evidence_committed` zero times. The test's `count('evidence_committed') == 1` therefore holds without any replay, and the dedupe path (`ON CONFLICT (task_id,effect) DO NOTHING`) is not exercised.
  - The neutral r4fix summary says only "a fault at the first canonical commit, then a successor run". It does not say that no replay happens.
  - So the E70 replay clause is still covered only by the direct `progress.record` check, which was the R4-C8 complaint.
- Reproduction: `OUT/work/hunt-L1/probe/test_l1_c8_replay.py` and `test_l1_c8_checkpoint.py`, run as `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p conftest -s -q --rootdir=. -c pyproject.toml <probe>`. They use the same `campaign_task`, the same fault and the same successor as the test, plus a spy on `progress.record` and a `before_commit` recorder.
  ```
  PROBE first-run evidence effect: evidence_committed:d9d0956d-…:9a2fe465-…
  PROBE successor commits: ['attempt', 'publication_recovery', 'reconcile', 'canonical', 'checkpoint', 'ingestion_finished', 'selection', 'interpretation', 'publication', 'completion']
  PROBE successor record calls: [('resumed', …), ('canonical_committed', …), ('publication_prepared', …), ('interpretation_prepared', …), ('publication_committed', …), ('completed', 'completed')]
  PROBE replayed same evidence effect: False
  PROBE at=checkpoint successor_commits=['attempt', 'publication_recovery', 'reconcile', 'canonical', 'checkpoint', …]   (no 'evidence' commit either)
  1 passed / 2 passed
  ```
  The successor has no `evidence` commit with either fault point (`canonical`, `checkpoint`). The `checkpoint` case matches E31 (no `evidence_committed` event for an observation whose checkpoint failed), so it is not a finding.
- Instances: this one test. The E70 test (`:190-221`) keeps the direct `progress.record` check, as the instruction allows. The gap is only that the new test claims a replay that does not happen.

## Probes with no candidate

- **C1** (`task_reads.py:118-125`): the TR4 request time is the earliest owner `checked_at` when all owners are valid. Otherwise it is `None` and `compose_governed` withholds the read.
  - This matches `governed.py:111` and `graph_routes.py:100`. The router uses `result.request_time or self.clock()` (`router.py:137`).
  - In the S13 read code (`status.py`, `runnable.py` columns, `lineage/current.py`), no other database time is compared with the process clock.
  - The source-free and owner-withheld branches compare no clocks.
- **C1 class** (TR4 data read with no state check): the remaining S13 tests that assert only a status of 200 on TR4 (`test_task_status.py:539,563,622`, `test_task_recovery.py:209`) were not in the binding instruction. I found no real input that withholds them.
- **C3**: the `docs/local-review.md:650` rule matches `TASK_DISPLAY.task.progress = record({phase: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)})` and `status._progress`.
- **C10** (`_writer_sets`): every `.finish(` and `.mark(` writer in `src` uses the receiver `evidence`. The SQL writers `UPDATE … SET status='x'` and the parameterized `evidence.py:300,338` are covered through their callers. The run status values of `runner.py:140-143` are read. I found no missed writer at HEAD.
- **C7**: the `live` set counts only the events read while the process is still alive after the read returns, and it asserts a worker phase. This meets the instruction.
