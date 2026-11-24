# S09 round-1 corrections report (findings S09-R1-C1 to S09-R1-C6)

## Context

- Ticket: `S09-fix1`. Start head: `cad49c9`. Ticket base: `1c48eadbc34189cbf865c9ba261a7db10a37949e`. Code head: `1612303`.
- Input: `reviews/S09-r1/accepted.md` (6 findings, DECISION C1 (a)). Nothing else under `reviews/` and nothing under the holdout-reserved directory was read.
- Lessons applied:
  - IMPLEM-001: all earlier S09 tests ran again (253 runtime tests).
  - IMPLEM-002: the R51, R64 and AC8 rows keep their results.
  - IMPLEM-003: every run used the managed wrapper.
  - IMPLEM-011 and the series rule: C3 uses one paged owner read with owner-resolved predecessors, not a larger cap.
  - IMPLEM-012: finite deadlines and the test's own schema.
  - IMPLEM-014 and IMPLEM-016: the docs and AGENTS.md lines change with each fix.
  - IMPLEM-017: each finding maps to its tests.

## Findings

### S09-R1-C1: an explicit `TickBounds.max_concurrency` was ignored

- **Test commit:** `bd366fb`.
  - `test_ac6_an_explicit_lower_tick_concurrency_bound_is_honoured`: pool 2, `tick(RUNTIME, TickBounds(3, 2, 1, 30))`, peak 1, second task starts in the same tick, `attempted == 2`.
  - `test_ac6_a_tick_concurrency_bound_above_the_pool_is_refused_before_any_work[3, 8]`.
- **Before** (`r1-c1-before.log`):

```text
test_runtime_tick.py:426: AssertionError: assert 2 == 1          # two run_one calls at once
test_runtime_tick.py:445: Failed: DID NOT RAISE EvidenceError    # bound 3 and 8 above the pool of 2
```

- **Fix commit:** `c630a26`.
  - `_refill` computes free slots from the tick's `bounds.max_concurrency`. This covers the initial admission, the refills after each later component and the final blocking refill, which all go through `_refill`.
  - `tick` raises `invalid_tick_bounds` before any work when `bounds.max_concurrency` is larger than the configured pool size.
  - Executions still running from earlier ticks still occupy slots (`len(self._inflight)`).
- **After:** `tests/test_runtime_tick.py`: 40 passed.

### S09-R1-C2: maintenance cadence and cursor were read before the lock

- **Test commit:** `2493dad` `test_r51_variant_a_run_completed_between_the_cadence_read_and_the_lock_is_not_repeated`.
- **Before** (`r1-c2-before.log`): `AssertionError: assert 2 == 1`. Two maintenance runs happened at the same trusted time with cadence 3600.
- **Fix commit:** `36665d0`. After the lock is granted, `_maintenance` reads `last_maintenance` again under the lock. If the run is not due, it releases the lock (the lock connection closes in `finally`), calls no stage and reports `next_due = last + cadence`. Otherwise `_maintain` uses the cursor read under the lock. The pre-lock read stays as a fast path.
- **After:** `tests/test_runtime_maintenance.py`: 16 passed.

### S09-R1-C3: volume candidates were limited to the oldest 5000 collected windows

- **Test commit:** `6c00d1d` `test_ac8_windows_beyond_5000_saved_windows_are_still_detected`.
- **Adaptation of the test scenario, in the fix commit:**
  - The polling owner keeps at most 1000 attempts per topic (`monitoring_poll_occurrence_limit`). With 5000 older same-topic windows inserted before D, D itself can never be collected.
  - The final test therefore collects B and D first, then adds 5000 older same-topic, same-activation windows two cadences apart (so they form no pairs), then runs the volume component.
- **Before:** re-run against the pre-fix code at `6c00d1d` in a temporary worktree (`r1-c3-before.log`): `test_runtime_monitoring.py:256: assert 0 == 1` (`volume.attempted`). The pair (D, B) was never seen.
- **Fix commit:** `3b64997`.
  - `RecentPolling.collected_windows(actor, after=None, limit=1000)` is now a keyset page `{'windows', 'next'}` in `(window_end, window_id)` order.
  - Each item carries its same-activation collected predecessor (`previous_window_end`, `previous_window_id`). The owner's SQL resolves it with a `LATERAL` lookup, so a pair never depends on the page.
  - `_volume` follows `next` until `None` or `max_seconds`. It accepts B only when the predecessor's end equals D's end minus the pinned cadence, keeps `QuantitativeAlerts.requested` as the exclusion check, keeps the order and the exact request ID, and records nothing in a runtime table.
  - Docs: `docs/monitoring.md` (two sentences) and `src/smi_monitoring/polling/AGENTS.md`.
- **Class search (capped reads):**

| Place | Bound | Decision |
|---|---|---|
| `RecentPolling.collected_windows` + `_volume` | `LIMIT 5000`, one call | Fixed (above) |
| `_tasks` candidate loop | at most 50 `runnable` pages (5000 tasks) | Fixed. Test commit `fb8a1e2` `test_r1_c3_class_tasks_behind_more_than_fifty_pages_of_backoff_are_still_started`, before: `assert [] == ['00000000-…13ed']` (the 5101st task, behind 5100 backoff-held tasks, never started). Fix commit `6850b74`: the loop follows pages until enough candidates, the end, or `max_seconds` |
| `AcquisitionTasks.runnable` scan | batches of 500, follows to the end; `next_not_before` reads all waiting rows | Not capped. Unchanged |
| `RuntimeStore.health` | reads all instances, then shows running instances plus up to 20 | Contract rule (AC10). Unchanged |
| `EvidenceSetReader.list_sets` in `_maintain` | unbounded list | Not capped. Unchanged |
| `RecentMonitoring.read_topic` (cadence lookup) | all revisions; the latest 100 windows are not used | Revisions are not capped. Unchanged |
| `RecentPolling.run_due` | `LIMIT 50` due activations for each call | Installed owner fairness, called up to `max_polls` times. Unchanged |
| `RecentPolling.read` | the latest 100 occurrences | Presentation read, not used by the runtime for decisions. Unchanged |
| `QuantitativeAlerts.requested` | the IDs of one page | Bounded by the page. Unchanged |

### S09-R1-C4: a maintenance stage EvidenceError left `failed = 0`

- **Test commit:** `7da31f9` `test_ac5_a_stage_evidence_error_counts_the_run_failed_and_the_tick_unsuccessful`.
- **Before** (`r1-c4-before.log`): `assert ('blocked', 'workspace_access_denied', 0) == ('blocked', 'workspace_access_denied', 1)`.
- **Fix commit:** `eae49f0`. The `_maintain` EvidenceError branch now calls `turn.fail(error.code)` before re-raising. The component stays `blocked` with the code (the blocked-until-restart rule is unchanged), maintenance counts `failed = 1`, and the tick is not successful (`last_successful_tick_at` stays `None`). The run row keeps `succeeded = false`.
- **After:** `tests/test_runtime_maintenance.py`: 17 passed.

### S09-R1-C5: active docs said the runtime was absent

- **Test commit:** `170a0c7` `test_no_active_doc_says_the_continuous_runtime_is_absent`.
- **Before** (`r1-c5-before.log`): `AssertionError: docs/architecture.md … 'Runtime sup…uninstalled.' not in …`.
- **Docs commit:** `cd22c43`.
  - `docs/architecture.md`: the optional `smi-runtime run`, supervised by the documented launchd or systemd definitions; email transport stays uninstalled.
  - `docs/campaigns.md`: the runtime ticks schedules and executes admitted tasks; a hosted scheduler or dispatcher stays future work.
  - `docs/user-guide.md`: live X polling runs continuously only through the runtime (section 2.4), and its default gates stay closed. The live-readiness and use-rights qualifications are kept.
- **Class search** (`git grep -i -E "daemon|scheduler|dispatcher|supervis|continuous …|cron"` over `docs/`, `README.md`, `GLOSSARY.md` and `POPOSAL.md`, excluding ADRs):

| Hit | Decision |
|---|---|
| `docs/architecture.md:44` "Runtime supervision … stay uninstalled" | Reworded |
| `docs/campaigns.md:446` "Continuous deployment of a scheduler or dispatcher stays future work" | Reworded (hosted scheduler stays future) |
| `docs/user-guide.md:990` "this guide supplies no continuous process" | Reworded |
| `README.md:31` "Keyword due ticks and recent-X polling are operations that you start separately" | Reworded (or the optional runtime). The Compose sentence stays true |
| `docs/local-review.md:293` "No daemon, provider activation or external cron is configured" | Reworded (the review server starts none; the runtime can tick) |
| `docs/local-review.md:356` "no daemon is enabled" (fixture review demo) | Kept: true for the review server |
| `docs/user-guide.md:874` "The offline route enables no daemon" | Kept: true (the runtime never polls the offline route) |
| `docs/functional-requirements.md:39` "continuous deployment of workers and the scheduler" (future column) | Kept: hosted deployment remains future |
| `docs/roadmap.md:80`, `POPOSAL.md:176` (managed queue and scheduler, target architecture) | Kept: target or planning text |
| `docs/costs.md`, `docs/data-model.md` "dispatcher" (the actor that dispatched a cost or poll) | Not this class |
| `implementation-roadmap/` | Out of scope (not changed) |

### S09-R1-C6: owner item failure codes read as "unrecognized" in health

- **Test commit:** `109a121`.
  - `test_ac10_a_real_task_failure_code_reads_back_in_health`: the installed `input_changed` path of `tests/test_tasks.py:134`.
  - `test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`.
  - `test_ac10_registered_owner_item_codes_read_back_unchanged[input_changed, detection_request_conflict, invalid_monitoring_window_id]`.
  - `test_ac15_unregistered_emitted_codes_are_stored_as_registered_codes_so_tick_and_health_agree`.
- **Before** (`r1-c6-before.log`; the adjusted agreement test re-run at `109a121` in `r1-c6-before-adjusted.log`):

```text
assert ('unrecognized', 'runtime_reason_unrecognized') == ('healthy', 'input_changed')
AttributeError: module 'smi_tasks.lineage' has no attribute 'TASK_FAILURE_CODES'
assert ('unrecognized', 'runtime_reason_unrecognized') == ('healthy', 'detection_request_conflict')
assert ('unrecognized', 'runtime_reason_unrecognized') == ('healthy', 'invalid_monitoring_window_id')
assert 'owner_code_not_in_any_registry' == 'runtime_reason_unrecognized'   # tick reason != health reason
```

- **Fix commit:** `1612303`.
  1. `smi_tasks.lineage.TASK_FAILURE_CODES` is public; the private alias `_FAILURE_CODES` and the `unclassified_failure` projection are unchanged.
  2. `smi_runtime.codes.ALERT_DETECT_REFUSAL_CODES` holds `detection_request_conflict`, `monitoring_assessment_limit`, `monitoring_detection_request_limit`, `invalid_detection_request`, `invalid_monitoring_window_id`, `monitoring_assessment_not_found` and `volume_threshold_unconfigured`. `monitoring_operator_required` was already in `RECENT_X_CODES`.
  3. `STORED_REASONS` includes both sets.
  4. `_finish` maps every reported reason outside `STORED_REASONS` to a registered fallback: `runtime_item_failed` for an item, `runtime_component_failed` for a component call or busy, and `runtime_wait_unrecognized` for a wait. Tick and health therefore always agree. Health keeps `runtime_reason_unrecognized` for values that are really unknown (R29 and R34 unchanged).
  5. Docs: `src/smi_runtime/AGENTS.md`, `src/smi_tasks/AGENTS.md` and `docs/user-guide.md` §2.4.

  The agreement test was adjusted in the fix commit to harvest the failed item in a second tick; the adjusted test fails on the pre-fix code as shown.
- **Class search (emitter/consumer disagreement):**

| Reason source | Status |
|---|---|
| blocked (component `EvidenceError`) | normalized |
| failing | registered |
| busy | registered |
| waiting (`run_due` reasons, task waiting codes, `volume_baseline_unavailable`) | normalized |
| failed item (task failure codes, `run_one` exceptions, `detect` codes) | normalized |
| tasks note | registered |
| CLI `EvidenceError` output | already maps unregistered codes to `runtime_command_failed` |

- **After:** `tests/test_runtime_health.py`: 24 passed.

## Counts and checks

- Runtime tests: 253 (234 at S09-r1, +5 at gatefix, +14 here).
- **Subset run** (managed run, `fix1-subset.log`): 1097 passed, 0 failed. It covered `tests/test_runtime_*.py` and the suites of the touched owners and docs: test_tasks, test_task_lineage, test_live_recent, test_recent_monitoring, test_s19_regression_docs, test_h3_docs_freshness, test_h3_registries and test_repository_checks.
- `ruff check src tests tools`: passed. `tools/check_docs.py`: passed.
- **Guard against `1c48ead`** (`fix1-guard.log`): exit 1 with exactly the 8 expected `PROTECTED_CHANGE` lines:
  - `src/smi_ingestion/AGENTS.md`
  - `src/smi_monitoring/alerts/AGENTS.md`
  - `src/smi_monitoring/polling/AGENTS.md`
  - `src/smi_review/configuration/AGENTS.md`
  - `src/smi_runtime/AGENTS.md`
  - `src/smi_runtime/CLAUDE.md`
  - `src/smi_tasks/AGENTS.md`
  - `src/smi_tasks/schedules/AGENTS.md`

  No other diagnostic. The AGENTS.md files changed here (polling, runtime, tasks) are already in the 8. I approved nothing.
- No base test, `tools/`, `conftest.py` or CI file was changed.

## Record

- Run `implementor-20261124223507-46949` (`check_record.py --base 1c48ead… --label S09-r2`): wrapper exit 1, CHECK_FAILED.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/1612303086be-1795527309325515000-82bfe3d898454edeb9dee949243c98bc.json`.
- Contents: `valid: true`, `exit_code: 1`, sha `1612303`, base `1c48ead`, `source_unchanged: true`, stages python and node `not_run`. The diagnostics are only the 8 `PROTECTED_CHANGE` lines.

## Full suite

Managed run `implementor-20261124223518-47377` at `1612303` (`uv run --locked pytest -q --tb=short`): wrapper exit 0, **4351 passed**, 0 failed, 0 errors, 0 skipped, in 2599.28 s (0:43:19). The total is 4337 + 14 new tests. No timing test failed, and there was no rerun. Log: `S09-fix1-evidence/full-suite.log`.

Evidence: `.scratch/pilot-roadmap/implementor/S09-fix1-evidence/`.
