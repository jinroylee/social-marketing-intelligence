# S09 round 1 — Validator blind third vote

role: validator · generation: 2186999cab0546a08ba7e4d1465579cb · dispatch_id: S09-r1-validate · model: claude-opus-5-5

## Activation

```text
$ pwd
/Users/makinarocks/smi-h2/sources/validator/2186999cab0546a08ba7e4d1465579cb/tree
$ git rev-parse HEAD
a9aa0c0b9a2758da377cc84a8099bc29b60d3234        (= pinned SHA)
$ git branch --show-current
                                                (empty: detached HEAD)
$ git diff 9ac635ee9d2c1e51e9c17da7227a153b3cf025ee HEAD --stat -- src tests docs tools pyproject.toml implementation-roadmap
                                                (empty: product files equal 9ac635e)
```

## Method

- I read the inputs listed in the request, the `src/smi_runtime/*` code and the owner code that the candidates name.
- Own probes: `probes/test_validator_probes.py` (next to this file). They use the tree's own fixtures (`tests/conftest.py` loaded as a plugin, `tests/runtime_support.py`, `test_runtime_maintenance.Lifecycle`, `test_runtime_monitoring.Monitoring`).
- Command (managed wrapper, validator database):
  `PATH="$PATH:/opt/miniconda3/bin" dbtest_lock.sh --managed validator -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<tree>/tests:<tree>/tests/support uv run --locked python -m pytest -q -s -p no:cacheprovider -p conftest --rootdir=<OUT>/probes --basetemp=<OUT>/probes/tmp <OUT>/probes/test_validator_probes.py`
- Runs: `validator-20261124221033-32219` (C1 to C4; C6 harvested too early) and `validator-20261124221105-32806` (corrected C6). In both runs, every probe assertion encodes the contract and fails at the review head.
- I did not rerun the full suite: the check records and `S09-full-suite.log` (4337 passed) are present, and no input contradicts them.
- I did not open any vote, hunt, candidate-C*, plan-gate, result file or isolated path.
- Severity rule I applied (REVIEW.md):
  - BLOCKER: the acceptance as specified (its rows or scenarios) or the shipped path in normal use fails.
  - MAJOR: a wrong result on a reachable, non-synthetic input that the contract covers, outside the specified scenarios.
  - MINOR: a rare input, synthetic-only input, or doc drift.

---

## C1 — explicit TickBounds.max_concurrency ignored — REAL, MAJOR (own_repro=true)

Evidence:
- `src/smi_runtime/runtime.py:300`: `free = self.settings.tick.max_concurrency - len(self._inflight)`. `_refill` receives `bounds`, but it uses `bounds` only for `max_tasks` and the deadline.
- `runtime.py:125`: the pool is sized once from `settings.tick.max_concurrency`.
- All three `_refill` calls (`runtime.py:197`, `:199` and `:292`) share this calculation.
- Probe `test_v_c1_explicit_tick_concurrency`: settings `max_concurrency=2`, `rt.tick(RUNTIME, TickBounds(3, 2, 1, 30))`, 2 queued tasks held in `run_one`:
  ```text
  V-C1 bounds.max_concurrency=1 settings.max_concurrency=2 peak=2 calls=2
  E       assert 2 <= 1
  ```

Severity: AC6 says "For each tick: It starts at most `max_tasks` `run_one` calls, with at most `max_concurrency` executing at once", and AC5 defines `LocalRuntime.tick(actor, TickBounds)`.
- The input is real, not synthetic: it is the documented public Python interface (contract AC5, Interfaces touched; `src/smi_runtime/AGENTS.md` lists `TickBounds`).
- No shipped caller passes a different bound: `cli.py:117` and `runtime.py:482` call `tick(self.actor)`, so `bounds = settings.tick`, and R4 passes.
- It is therefore a wrong result on a reachable covered input, not a failure of the specified acceptance path: MAJOR.

CORRECTION INSTRUCTION:
- Behaviour (binding: AC5, AC6):
  - Inside one tick, every free-slot calculation uses the tick's `bounds.max_concurrency`. This covers the initial admission, the refills after each later component and the final blocking refill.
  - Running executions from earlier ticks still occupy slots (AC6 "occupies one pool slot across ticks").
  - Non-binding: the contract does not settle what happens when `bounds.max_concurrency` > the pool size fixed at `start()` (`settings.tick.max_concurrency`). Prefer `EvidenceError(codes.INVALID_TICK_BOUNDS)` (an existing code) over a silent cap, because REVIEW.md lists a silently overridden explicit input as a failure.
- Regression test first:
  - `tests/test_runtime_tick.py::test_ac6_an_explicit_lower_tick_concurrency_bound_is_honoured`.
  - Input: `settings(max_tasks=3, max_concurrency=2)`; 2 queued tasks held at `h.before_run`; `rt.tick(RUNTIME, TickBounds(3, 2, 1, 30))` in a thread.
  - Expected: peak concurrent `run_one` = 1; after the first held task is released, the second task starts in the same tick; `components.tasks.attempted == 2`.
- Scope: `src/smi_runtime/runtime.py` (`_refill`, and `tick` only if you add the validation). Do not change the pool lifecycle, `TickBounds` ranges, CLI or `run()`.

## C2 — stale maintenance cadence and cursor read before the lock — REAL, MINOR (own_repro=true)

Evidence:
- `runtime.py:416-418` read `last, cursor` and decide cadence before `pg_try_advisory_lock` (`runtime.py:425`). `_maintain` (`:432`) uses that pre-lock `cursor`, and the cadence is not checked again after the lock is granted.
- Probe `test_v_c2_stale_cadence_read_before_lock`: two started instances. Instance B's `store.last_maintenance` returns its real read and then lets instance A run one full tick before B continues. This is a deterministic stand-in for preemption between the read and the try-lock. Locks, records and the clock are real.
  ```text
  V-C2 a=1 b=1 b_state=healthy runs=2 same_clock=True
  E       AssertionError: assert 2 == 1
  ```

Severity: AC9 says "runs when at least `cadence_seconds` have passed since the last successful maintenance run of the workspace", and R51 says "two instances: one runs, the other `busy`".
- The input is real: two instances with the same configuration, as AC11 and R51 describe.
- But B must stay paused between one short read and one connection open for the whole of A's run. The ticks of independent processes do not align, so this is a rare timing.
- The effect is one extra bounded run of the idempotent existing operations, plus a cursor rewind. There is no data loss.
- A wrong result on a rare reachable input: MINOR.

CORRECTION INSTRUCTION:
- Behaviour (binding: AC9, R51):
  - After `pg_try_advisory_lock` is granted, read `last_maintenance` again while holding the lock.
  - If `last + cadence_seconds > now`, release the lock and make no stage call. Set the component's `next_due = last + cadence`, with counts 0, as for "not due".
  - Otherwise run `_maintain` with the cursor read under the lock.
  - The pre-lock read may stay as a fast path. Non-binding.
- Regression test first:
  - `tests/test_runtime_maintenance.py::test_r51_variant_a_run_completed_between_the_cadence_read_and_the_lock_is_not_repeated`.
  - Input: the `Lifecycle(knowledge=False)` runtimes a and b; wrap `b.store.last_maintenance` so that a tick of `a` completes after b's first read; then `b.tick`.
  - Expected: `len(life.runs()) == 1`; b's maintenance `attempted == 0`, `failed == 0`, `next_due == START + 3600 s`.
- Scope: `runtime.py` `_maintenance`/`_maintain` only. Do not change the lock name, the record schema or the stage bounds.

## C3 — volume candidates limited to the oldest 5000 collected windows — REAL, MAJOR (own_repro=true)

Evidence:
- `src/smi_monitoring/polling/store.py:111-113`: `... state='collected' ... ORDER BY window_end,window_id LIMIT %s` with `limit=5000`.
- `runtime.py:384` makes one call with no cursor. The baseline map (`:389`) and the pairs come only from that list.
- Probe `test_v_c3_volume_horizon`:
  - B is collected through `run_due` (simulated HTTP).
  - Then 5000 older collected occurrence and window rows are added, spaced 7 minutes apart so that none forms a 60-minute pair. This bulk seed stands in for history.
  - D is collected through `run_due` one cadence after B.
  ```text
  V-C3 saved_collected=5002 visible=5000 B_visible=False volume={'state': 'healthy', 'attempted': 0, 'waiting': 0} assessments=0
  E       assert 0 == 1
  ```
- Under this condition the runtime calls `detect` for no new pair after the cutoff, on any later tick or after a restart. It reports `healthy`, so health does not show the stall.

Severity: AC8 says "On each tick, the volume component reads ... the saved windows D that have a baseline B and no volume result", and constraint 14 says "find saved windows that have a baseline but no volume result".
- The input is real, not synthetic: `MAX_WINDOWS = 1000` per topic and `MAX_TOPICS = 50` (`src/smi_monitoring/recent/store.py:21-22`). With 6 or more topics, normal continuous polling saves more than 5000 collected windows in a few weeks. Expiry frees observations but not windows.
- The bulk seed only shortens the time needed to reach that state.
- R55, R65 and R66 pass, and the failure appears only after accumulated history. This is a wrong result on a reachable covered input: MAJOR.

CORRECTION INSTRUCTION:
- Behaviour (binding: AC8, constraint 14):
  - The volume candidate read sees every saved D that has a same-activation baseline B (end = D.end − topic cadence) and no assessment for `runtime-volume:<method>:<D>:<B>`, independent of how many collected windows exist in the workspace.
  - Calls stay in order of D's end, then D's ID, stop at `max_seconds`, and use the exact request ID.
  - No runtime table records volume work (AC8 Storage, constraint 14).
  - Owners keep their SQL. A polling-owner read change belongs in `src/smi_monitoring/polling/store.py` and its AGENTS.md.
  - Non-binding design: a keyset-paged polling-owner read (`after=(window_end, window_id)`) that the runtime follows until it has pending pairs or reaches the deadline, with the baseline resolved by an owner query rather than inside one page. Alternatively, an owner read that returns (D, B) pairs. Keep `QuantitativeAlerts.requested` as the exclusion check.
  - Update `docs/monitoring.md` when `collected_windows` changes its signature or meaning.
- Regression test first:
  - `tests/test_runtime_monitoring.py::test_ac8_windows_beyond_5000_saved_windows_are_still_detected`.
  - Input: the `Monitoring` fixture; collect B through the runtime; add 5000 older collected windows of the same topic that form no pairs; collect D one cadence after B.
  - Expected: that tick's `volume.attempted == 1`; one assessment `(D, B)` with request ID `runtime-volume:distinct-post-volume-v1:<D>:<B>`; a further tick makes no new assessment.
- Scope: the polling-owner read, `runtime.py` `_volume`, and the docs and AGENTS.md lines that describe them. Do not add a table or change alert detection rules or the request-ID format.

## C4 — maintenance stage EvidenceError leaves failed = 0 — REAL, MINOR (own_repro=true)

Evidence:
- `runtime.py:462-463`: `except EvidenceError: raise` (no `turn.fail`). The `_LOCAL_FAILURES` branch (`:464-466`) does count `failed`.
- `_turn` (`:225-227`) then returns `BLOCKED` with `failed = 0`. `tick` records `successful=failed == 0` (`:212`).
- Probe `test_v_c4_maintenance_evidence_error_count`: `evidence = Spy(expire=EvidenceError('workspace_access_denied'), reconcile_orphans=0)`.
  ```text
  V-C4 component={'state': 'blocked', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': 'workspace_access_denied', 'next_due': None} run_succeeded=False last_successful_tick_at=2026-10-28T10:00:00+00:00
  E       assert 0 == 1
  ```

Severity: AC5 says "A run in which a stage raises counts `failed = 1`", and AC10 says "A tick that ends with zero `failed` updates `last_successful_tick_at`".
- The input is synthetic. For the composed runtime, the stage owners' `EvidenceError` codes are not reachable: `workspace_access_denied` (same workspace) and `invalid_maintenance_limit` (bound already validated). I found no reachable code.
- Synthetic-only: MINOR.
- The decided list keeps "stage exception = component exception (AC7)". This candidate does not reopen that point. The count is a separate explicit AC5 sentence.

CORRECTION INSTRUCTION:
- Behaviour (binding: AC5, AC7, AC10):
  - A stage `EvidenceError` keeps the component `blocked` with its code, as decided.
  - It also counts `failed = 1` for maintenance.
  - The tick therefore reports `failed ≥ 1` and does not update `last_successful_tick_at`.
  - The `runtime_maintenance_runs` row stays `succeeded=false`.
- Regression test first:
  - `tests/test_runtime_maintenance.py::test_ac5_a_stage_evidence_error_counts_the_run_failed_and_the_tick_unsuccessful`.
  - Input: the `Lifecycle(knowledge=False)` runtime with `evidence=Spy(expire=EvidenceError('workspace_access_denied'), reconcile_orphans=0)`.
  - Expected: maintenance `state == 'blocked'`, `reason == 'workspace_access_denied'`, `failed == 1`; tick `failed == 1`; health instance `last_successful_tick_at is None`; one run row with `succeeded is False`.
- Scope: the `_maintain` exception branch only. Do not change the blocked-until-restart rule or the local-failure backoff.

## C5 — active docs still say that the runtime is absent — REAL, MINOR (own_repro=true)

Evidence: `git grep -n -i -E 'Runtime supervision and email transport stay uninstalled|Continuous deployment of a scheduler or dispatcher stays future work|this guide supplies no continuous process' -- docs` finds 3 lines:

```text
docs/architecture.md:44:... Runtime supervision and email transport stay uninstalled.
docs/campaigns.md:446:... Continuous deployment of a scheduler or dispatcher stays future work. ...
docs/user-guide.md:990:... There is no `smi-review --live-x` flag, and this guide supplies no continuous process.
```

- All 3 clauses are present at base `1c48ead` and unchanged in the range.
- They now contradict `docs/architecture.md:24` ("The optional `smi-runtime run` process calls these same public operations continuously ... A service manager (launchd or systemd ...) restarts the process") and `docs/user-guide.md:984` ("The continuous runtime can make the same call").
- Other hits I checked and do not count:
  - `docs/architecture.md:46`: "no polling loop" describes only the OperatorCommands facade.
  - `docs/roadmap.md:47`: hosted-service operation.
  - `docs/user-guide.md:874` and `docs/local-review.md:356`: the offline route and fixture enable no daemon.
  - `docs/local-review.md:293`: "No daemon ... is configured" for the review POSTs. This is still true by default. Non-binding: it could mention that the runtime is optional.

Severity: AC16 says "Updated docs ... `docs/architecture.md`: the module and its dependencies; `docs/user-guide.md`: start, stop, health and the service definitions", and R30 says "the named document from AC16 states it in the new text". The input is real (tracked operator docs). This is doc drift that misstates behaviour: MINOR.

CORRECTION INSTRUCTION:
- Behaviour (binding: AC16, R30):
  - Reword the 3 clauses so that they state the shipped behaviour:
    - the optional `smi-runtime run` process supervised by the documented launchd/systemd definitions (§2.4);
    - schedule ticks and task execution through the runtime;
    - the live-X section: polling runs continuously only through the runtime, and the default gates stay closed.
  - Keep the true qualifications: email transport is uninstalled; live readiness, use rights and commercial terms are not verified.
  - Use ASD-STE100 style like the surrounding text.
- Regression test first:
  - `tests/test_runtime_docs.py::test_no_active_doc_says_the_continuous_runtime_is_absent`.
  - Input: the text of `docs/architecture.md`, `docs/campaigns.md` and `docs/user-guide.md`.
  - Expected: none of the 3 quoted phrases occurs.
- Scope: these 3 sentences and the new test. Do not change planning snapshots or `implementation-roadmap/`.

## C6 — owner item failure codes read as unrecognized in health — REAL, MAJOR (own_repro=true)

Evidence:
- `runtime.py:340-341` and `:355` forward the owner's `failure.code` and item `EvidenceError` codes as the component reason. `store.py:131-134` maps any reason outside `codes.STORED_REASONS` to `unrecognized` / `runtime_reason_unrecognized`.
- `codes.py:106-107`: `STORED_REASONS` contains no task failure code from `smi_tasks/lineage/__init__.py:17` `_FAILURE_CODES` (27 codes, which match the candidate's list).
- It also contains none of the alert `detect` codes in `src/smi_monitoring/alerts/store.py`: `detection_request_conflict`, `monitoring_assessment_limit`, `monitoring_detection_request_limit`, `invalid_detection_request`, `invalid_monitoring_window_id`. `unsupported_volume_method_version` is a constructor check, not a `detect` code.
- Probe `test_v_c6_task_failure_code_in_health`:
  - A normally submitted task, with the local manifest changed before execution (the installed path in `tests/test_tasks.py:134`).
  - tick, `rt.wait()`, tick, then health.
  ```text
  V-C6 task outcome=failure failure={'phase': 'collection', 'code': 'input_changed'} first_attempted=1
  V-C6 tick=(healthy,1,input_changed) health=(unrecognized,runtime_reason_unrecognized)
  E       AssertionError: assert 'runtime_reason_unrecognized' == 'input_changed'
  ```

Severity: AC10 says "The values come from that instance's own configuration and last turns", and AC15/R33 say "every emitter (tick, health, CLI) and consumer ... uses them".
- The input is real (an installed task failure path), and any failed task reaches it.
- Health reports the failure as stored-data tampering, but the tick JSON (AC5) is correct and no data is lost.
- A wrong result on a reachable covered input: MAJOR.

CORRECTION INSTRUCTION (one root cause for the class: the registry has no owner item codes, so the emitter and the consumer disagree):
- Behaviour (binding: AC5 "the code of the first failed item"; AC10; AC15; R33):
  - Every reason that tick stores reads back unchanged in health. This holds for every installed task failure code and every `QuantitativeAlerts.detect` refusal code.
  - Owner codes come from owner-exported constants, not literals in the runtime (AC15 "Emitters and consumers import its constants"; `src/smi_runtime/AGENTS.md`).
  - Layers:
    - (1) The task owner exports its failure-code set as a public constant. Today `_FAILURE_CODES` is private in `smi_tasks.lineage`. Its projection still maps unknown codes to `unclassified_failure`.
    - (2) The alert refusal codes are added to `codes.py`, following the existing `OWNER_REFUSAL_CODES` pattern, because alerts has no registry module.
    - (3) `STORED_REASONS` includes both.
    - (4) Health keeps `runtime_reason_unrecognized` for really unknown stored values (R29, R34 unchanged).
  - Non-binding: at emit time, map an item code outside `STORED_REASONS` (`run_one` can return arbitrary collector codes) to `codes.RUNTIME_ITEM_FAILED`, so that the stored reason is always registered.
  - Update `src/smi_runtime/AGENTS.md` and the registry test.
- Regression tests first:
  - `tests/test_runtime_health.py::test_ac10_a_real_task_failure_code_reads_back_in_health`.
    - Input: queued task; manifest changed to the `tiktok-web` route as in `tests/test_tasks.py:134`; tick, `wait()`, tick.
    - Expected: health `tasks` state `healthy`, reason `input_changed`, equal to the tick component reason.
  - A registry test asserting that each task failure code and each listed alert `detect` code is in `codes.STORED_REASONS`.
- Scope: `src/smi_runtime/codes.py`, a public export in `smi_tasks` (`lineage/__init__.py` or `contracts.py`), optionally the emit mapping in `runtime.py` `_harvest`/`_item_code`, the registry and health tests, and AGENTS.md. Do not change the unknown-value mapping, schema or owner failure semantics.

## Root causes

- Each candidate has a separate root cause. C1 (wrong bound source), C2 (check before lock), C3 (capped unpaged read), C4 (missing count) and C5 (stale text) share no layer.
- C6 is one class: task failure codes and alert detect codes. One instruction covers it.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
```
