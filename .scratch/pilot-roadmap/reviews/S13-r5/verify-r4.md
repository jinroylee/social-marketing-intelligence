# S13 round 5: verification of the round 4 corrections (verify-r4)

Source tree HEAD `248050a`, code head `7cc96c9`, round 4 code head `2ba4b00`. The tree was not written to (`git status --porcelain` is empty after all runs). Probes and copies are in `OUT/work/verify/{c1,c7,c8,c9,c10}/`. Every pytest ran through `dbtest_lock.sh --managed review`.

| Item | Verdict | Severity of any remainder |
|---|---|---|
| C1 | FIXED | MINOR remarks only (non-binding parts) |
| C3 | FIXED | none |
| C7 | FIXED | none |
| C8 | PARTIAL | MINOR (test only, synthetic gap) |
| C9 | FIXED | MINOR remark (exemptions are wider than needed) |
| C10 | FIXED | MINOR remark (read-only checkout) |

HEAD run of the new and changed tests:
```
pytest tests/test_task_reads_http.py::test_r4_c1_* tests/test_task_events.py::test_r4_c8_* tests/test_task_recovery.py::test_e35_* tests/test_task_docs.py::test_r4_c3_* tests/test_task_parity.py
-> 1 failed, 24 passed
FAILED tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast
E  PermissionError: [Errno 13] Permission denied: '.../test_r4_c10_the_code_maps_equa0/copy/src/smi_tasks/worker.py'
```
This failure comes from the environment: the review tree is read-only (`-r--r--r-- src/smi_tasks/worker.py`), and `shutil.copytree` (`tests/test_task_parity.py:548`) keeps that mode on the copy. Every assertion before the first mutation write passed (`writers == leaves` and the literal pins). The full-suite log for `7cc96c9` records the test as passing. See C10.

## C1: FIXED

Binding behaviour: a governed TR4 takes its request time from the owner transaction, so a database clock that leads the process clock keeps TR4 `governed`.

**Main instance.** `src/smi_review/task_reads.py:118-125` sets `request_time` to `min(utc(owner['checked_at']))` over `view['owners']` when every owner value is valid, and passes it to `compose_governed`. That is the same instant that `compose_governed` uses as `checked` (`src/smi_review/api/contracts.py:121`). The router uses `now = result.request_time or self.clock()` (`src/smi_review/api/router.py:137`). The envelope then compares `checked > now` and `deadline <= now` against database time only (`contracts.py:193,197`).

**Test fails on the round 4 code and passes at HEAD.** I copied `src` to `work/verify/c1/src_old`, put the `2ba4b00` version of `task_reads.py` in it, and put the copy first on `PYTHONPATH`:
```
=== variant old (module .../work/verify/c1/src_old/smi_review/task_reads.py)
E  AssertionError: {'selection': {'kind': 'task_lineage', 'task_id': '...'}, 'reason': 'unavailable'}
E  assert (200 == 200 and 'withheld' == 'governed'
1 failed
=== variant head (module .../tree/src/smi_review/task_reads.py)
1 passed
```

**Every `compose_governed` caller in `src`** (`git grep -n compose_governed -- src`). There are 4, and each passes an owner time:
- `decisions/governed.py:111` passes `request_time=view['checked_at']`.
- `graph_routes.py:100` passes `request_time=checked_at`, the owner `result['checked_at']`.
- `workspace.py:236` passes `request_time=checked_at`, the owner `result['checked_at']`.
- `task_reads.py:125` is the fixed call.

The class test `tests/test_task_reads_http.py:475` finds the same 4 calls and requires the `request_time` keyword on each. Only `task_reads.py` changed in S13 (`git diff --stat 4499aa6 7cc96c9` touches only `api/AGENTS.md` among the other files).

**Other cross-clock comparisons in the S13 read path.** I searched `smi_tasks/store.py`, `progress.py`, `status.py`, `lineage/*.py` and `task_reads.py` for `datetime.now`, `time.time` and `now`. The only process-clock use is `AcquisitionTasks.runnable` (`store.py:498`). That is worker eligibility, not a TR read. TR1 to TR3 are `source_free` `ApiRead`s, so the envelope makes no clock comparison for them.

**Owner-withheld `ApiRead` without `request_time`** (`task_reads.py:116-117`). The withheld envelope (`contracts.py:202-203`) compares no times. It only prints `checked_at` from the process clock. So there is no behaviour effect. The non-binding part of the instruction ("also carries an owner time") is not done: `current()` returns `{'outcome': 'withheld', 'reason'}` with no time, and its docstring was corrected to say so (`src/smi_tasks/lineage/current.py:92`). This is MINOR and cosmetic. The other callers do pass an owner time on their withheld branch (`workspace.py:230`, `governed.py:127,172`).

The invalid-owner branch sets `request_time=None`, and `compose_governed` withholds that read. No clock comparison decides the outcome.

**Member expiry** (support validity expiry against a clock):
- `IngestedEvidence.validity` computes the member flags with the database time `checked_at = SELECT now()` (`src/smi_ingestion/support/reader.py:297,317-323`).
- `current()` adds a member `expires_at` to `expiries` only for a shown, usable member (`current.py:131-133`), that is, one whose policy permits display and retention at that call's database `checked_at`. Then `expires_at` is later than that call's `checked_at`, which is at or after the minimum.
- With several validity calls, the owner `checked_at` is the earliest call time (`current.py:137`). `request_time` is the minimum over owners, so every member expiry is later than `request_time`, and `deadline <= now` compares database expiries with a database time.
- The knowledge port is handled the same way (`current.py:143`).

No member or support expiry is compared with the process clock.

MINOR remarks (no finding):
- The class test checks only that the `request_time` keyword is present. `request_time=None` would pass.
- Not changed in this round, but outside the binding: a router clock that runs more than 300 s ahead of the database is the same S10 behaviour as in every other governed read.

## C3: FIXED

`docs/local-review.md:650` now says:
- `progress` shows the `task.lifecycle.*` text for the status fallback of an empty stored progress;
- an unknown code shows "the `unknown` entry of its first map (`task.phase.unknown` for `progress`), else `task.value.unknown`, never the code".

The old sentence is gone. This matches `catalogs.mjs:2242-2247`: the first map that has the code, else the `unknown` entry of the first map that has one, else `task.value.unknown`. It also matches `progress: record({phase: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)})` (`catalogs.mjs:2202`) and the `code` row at `docs/local-review.md:660`.

The instruction's "`task.code.unknown` for codes" is not in line 650. The facts list holds no `code` fact, and line 649 already names `task.code.unknown` for event codes, so nothing is missing.

`tests/test_task_docs.py:65` passes at HEAD. It pins the absence of the old sentence and the presence of the lifecycle fallback and the new sentence. No existing test changed.

## C7: FIXED

`tests/test_task_recovery.py:72-96` now:
- polls until the worker exits, with a 60 s `deadline` and no 6-read bound;
- counts an event as live only when `process.poll() is None` after the read returns;
- asserts `len(live) > 0` and that the live phases intersect `{'collecting', 'evidence_committed', 'canonical_committed'}`.

The union assertions (sequences 1 to 16, phase list) are unchanged. The removed `reads >= 2` check is replaced by the stronger `live` check, so no test was weakened.

I ran the near-miss on a copy. `work/verify/c7/test_c7_nearmiss.py` adds `process.wait(timeout=60)` before the poll loop (poll only after the worker exits). `test_c7_control.py` is an unchanged copy. Both ran with `-p conftest` and `PYTHONPATH=tree/tests:tree/src`:
```
>  process.wait(timeout=60)  # NEAR-MISS: poll only after the worker exits
>  assert len(live) > 0
E  assert 0 > 0
1 failed, 1 passed
```
The control passes and the near-miss fails.

## C8: PARTIAL (MINOR)

Binding (E70, S13-G5): "a test replays one committed observation through the worker path and checks the events". The instruction's input: "a successor `run_one` replays that observation (the run commit returns the existing observation)". The instruction also says: "If no public fault point gives this replay, say so in the report and keep the direct `progress.record` assertion only as a unit check beside it."

What the test does (`tests/test_task_events.py:224-254`, passes at HEAD):
1. It faults the first `canonical` commit. It checks that the commits end `['evidence', 'checkpoint', 'canonical']` and that the events are `accepted, collecting, evidence_committed`.
2. A successor run completes the task.
3. It asserts one `evidence_committed` and one `canonical_committed` for that observation, gapless sequences, and a total `evidence_committed` count of 1.

Expected vs actual:
- Expected: the successor goes through the run commit and gets the existing observation back (the `existing` branch of `EvidenceStore.save`, `src/smi_ingestion/evidence.py:193-199`), and the test checks that this replayed commit adds no `evidence_committed`.
- Actual: the successor never calls the save path for that observation. It reprocesses it as a pending observation (`src/smi_ingestion/runner.py:194-196`), and that path calls only `on_commit("canonical_committed", ...)`. So the "evidence_committed count 1" assertion holds by construction. The replayed-commit clause of E70 is still covered only by the direct `progress.record` unit check in the E70 test.

Reproduction (synthetic instrumentation on a copy `work/verify/c8/src_probe`, first on `PYTHONPATH`). It logs the `existing` return in `save` and each pending reprocess in `runner.py`:
```
1 passed, 1 warning in 1.14s
hits:
   1 pending_reprocessed
```
`save_returned_existing` has 0 hits.

Why no public fault point gives this replay: `save` inserts the observation and runs `UPDATE ingestion_runs SET ... records_used=records_used+1` in one transaction (`evidence.py` INSERT and UPDATE inside `save`). A rollback undoes both, and a commit advances `item_index`. A successor therefore never saves the same `(run_id, item_index)` again.

So the honest outcome under the instruction was the "say so" branch. The neutral summary does not state that, and the new test's name and docstring say "a replayed observation commit" or "replays that observation", which it does not exercise. I could not check the implementor report: it is in a forbidden path.

Severity: MINOR. The test is test-only, the gap is synthetic, and there is no product instance. A fix is to rename or redocument the test as "a successor after a committed observation", and to state that the save replay has no public fault point.

## C9: FIXED (with a MINOR remark)

`tests/client/tasks.test.mjs:629-695` adds the `R4-C9` test:
- `CODE_UNION` holds every code of every `TASK_DISPLAY` map plus the `TASK_STATUS_TEXT` and `TASK_OUTCOME_TEXT` keys (the `events[].status` and `events[].outcome` wire values).
- In every baseline and every leaf render in EN and KO, `codeTokens` finds no union token in any element's `ownText`. It does not subtract the expected text.
- For every code of every map, the EN and KO texts do not equal the code and do not contain it as a word.

The only change to existing tests is the import line. No assertion was removed.

Mutations on a copy (`work/verify/c9`, with `tests/client` and `src/smi_review/static` copied):
```
control                      : R4-C9 pass 1 fail 0   (whole file: tests 23 pass 23 fail 0)
M4 KO capture_stale='capture_stale' (catalogs.mjs:1091):
                               fail 1  actual: [ 'ko: capture_stale -> capture_stale' ]
M3 timeline row also shows String(event.status) raw (tasks.mjs eventRow):
                               fail 1  actual: [ 'collecting in <SPAN> "collecting"', 'collecting in <SPAN> "collecting"' ]
```
Both required mutations fail the new test.

MINOR remark (synthetic, no product instance). `CODE_WORDS` (`tasks.test.mjs:633-650`) exempts 16 codes from the token check on every element, not only inside the catalog text that holds the word. Two code leaves have no non-exempt code, so the R4-C9 walk cannot see a raw display of them:
- `task.failure.phase`: `collection`, `ingestion`, `interpretation`, `publication`;
- `task.historical_coverage.market_coverage`: `unknown`.

Mutation M5 on the copy adds a `<p>` with the raw `task.failure.phase` to the T1 summary:
- the R4-C9 test alone gives `✔ R4-C9 ... pass 1 fail 0`;
- the whole file gives `✖ every coded leaf of T1 and the inspector renders through the catalog in EN and KO (TASK_DISPLAY walk)`, `pass 22 fail 1`.

So the older walk still catches M5, and the suite does not miss it. The instruction allows the exemption list as non-binding.

## C10: FIXED (with a MINOR remark)

`tests/test_task_parity.py:437-570` adds the `_writer_sets` `ast` reader. It reads:
- the `evidence.finish` and `evidence.mark` literal arguments, including the literals that a name argument is assigned in its function;
- `UPDATE ingestion_runs|source_observations ... SET status='x'`;
- the `schema.sql` defaults and the `discovery_history` decision CHECK;
- the `enforcement` dict values in `allowance.py`;
- the `decide` decision and reason assignments;
- the `_stages` values and the `execution.state` values of `store.py`.

The R3 owner test and `test_c12` now use these sets. The `test_r4_c10` test asserts `writers == leaves` and pins the independent literal sets. Its removed lines are the R3 literal pins: the `CHECK (decision IN ('retrieve','skip'))` and `'enforcement': 'atomic_unique_new_posts'` substring checks, and the typed `{'running', ...}` and `{'pending', ...}` sets. Each is replaced by a writer read plus an equal literal pin in `test_r4_c10`, so no test was weakened. `assert len(discovery) == 11` stays.

Real writers checked by hand (`git grep -n "\.finish(\|\.mark(" -- src`):
- `runner.py:147` (`status` is assigned `"completed"`/`"partial"`/`"waiting"` at `:140-144`);
- `promotion/store.py:101` (`'completed' if applied else 'partial'`);
- `worker.py:353`;
- `runner.py:72`;
- SQL writers at `canonical.py:32,100,145` and `evidence_sets/store.py:105,106`.

All are covered. The HEAD sets equal the schema leaves.

Mutations on a writable copy (`work/verify/c10/src`, with `_value_leaves` and `_writer_sets` taken from the test file by `ast`):
```
HEAD run_status ['completed','partial','running','waiting'] observation_status ['applied','pending','quarantined','skipped'] enforcement ['atomic_unique_new_posts'] decision ['retrieve','skip'] reason (11) stage (10) execution (5)
MUT run_status smi_tasks/worker.py added: ['failed'] detected            (evidence.finish(run_id, 'failed'))
MUT enforcement smi_tasks/schedules/allowance.py added: ['best_effort'] detected   (second 'enforcement' literal)
MUT observation_status smi_ingestion/canonical.py added: ['rejected'] detected
MUT decision smi_tasks/discovery/schema.sql added: ['defer'] detected
MUT run_status smi_ingestion/runner.py added: ['stalled'] detected
```
Both mutations that the instruction names are detected, and three more are detected too.

MINOR remark (environment): the test's own mutation step writes to a `shutil.copytree` copy, which keeps the read-only mode of a read-only checkout. So `test_r4_c10` fails with `PermissionError` in this review tree (output above), although every product assertion passes. Copying with `copy_function=shutil.copyfile`, or making the copy writable, would avoid this. This is not a product issue.
