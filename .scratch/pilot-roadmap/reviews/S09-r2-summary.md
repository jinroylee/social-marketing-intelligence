# S09 round 2: summary of changes since cad49c9

Range `cad49c9..1612303` (code head `1612303`). Findings S09-R1-C1 to S09-R1-C6.

## Files

- **Product:**
  - `src/smi_runtime/runtime.py`, `src/smi_runtime/codes.py`
  - `src/smi_monitoring/polling/store.py`
  - `src/smi_tasks/lineage/__init__.py`
- **AGENTS.md:** `src/smi_runtime/AGENTS.md`, `src/smi_monitoring/polling/AGENTS.md`, `src/smi_tasks/AGENTS.md`.
- **Docs:** `docs/architecture.md`, `docs/campaigns.md`, `docs/user-guide.md`, `docs/monitoring.md`, `docs/local-review.md`, `README.md`.
- **Tests:** `tests/test_runtime_tick.py`, `tests/test_runtime_maintenance.py`, `tests/test_runtime_monitoring.py`, `tests/test_runtime_docs.py`, `tests/test_runtime_health.py`.

## Behaviour

- **C1:**
  - Within one tick, every free-slot calculation uses that tick's `bounds.max_concurrency`.
  - `tick` raises `invalid_tick_bounds` before any work when `bounds.max_concurrency` is larger than the configured pool size.
- **C2:** after the maintenance lock is granted, the last successful run and the dataset cursor are read again. A run that is not due releases the lock, calls no stage and reports `next_due = last + cadence`.
- **C3:**
  - `RecentPolling.collected_windows(actor, after=None, limit=1000)` returns `{'windows', 'next'}`, a keyset page in `(window_end, window_id)` order. Each item has `previous_window_end`/`previous_window_id`, the same-activation collected predecessor.
  - The volume component follows `next` until `None` or `max_seconds`. Pairs require the predecessor end to equal D's end minus the pinned cadence.
  - The tasks component follows `runnable` pages until it has `max_tasks` candidates, reaches the end or reaches `max_seconds` (previously at most 50 pages).
- **C4:** a maintenance stage `EvidenceError` keeps the component `blocked` with its code and counts `failed = 1`. The tick is then not successful.
- **C5:** the architecture, campaigns, user-guide, README and local-review sentences describe the optional `smi-runtime run` process instead of an absent runtime. The email-transport and live-readiness qualifications stay.
- **C6:**
  - `smi_tasks.lineage.TASK_FAILURE_CODES` is public.
  - `smi_runtime.codes.ALERT_DETECT_REFUSAL_CODES` is added. `STORED_REASONS` includes both sets.
  - Every reported and stored component reason is a registered code. Unregistered codes become `runtime_item_failed` (an item), `runtime_component_failed` (a component call) or `runtime_wait_unrecognized` (a wait).

## Tests

- **New tests:**
  - `test_ac6_an_explicit_lower_tick_concurrency_bound_is_honoured`
  - `test_ac6_a_tick_concurrency_bound_above_the_pool_is_refused_before_any_work[3, 8]`
  - `test_r51_variant_a_run_completed_between_the_cadence_read_and_the_lock_is_not_repeated`
  - `test_ac8_windows_beyond_5000_saved_windows_are_still_detected`
  - `test_r1_c3_class_tasks_behind_more_than_fifty_pages_of_backoff_are_still_started`
  - `test_ac5_a_stage_evidence_error_counts_the_run_failed_and_the_tick_unsuccessful`
  - `test_no_active_doc_says_the_continuous_runtime_is_absent`
  - `test_ac10_a_real_task_failure_code_reads_back_in_health`
  - `test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`
  - `test_ac10_registered_owner_item_codes_read_back_unchanged[3]`
  - `test_ac15_unregistered_emitted_codes_are_stored_as_registered_codes_so_tick_and_health_agree`
- **Changed:** the tick-test polling stubs return the paged `collected_windows` shape.
- **Counts:** runtime tests 253. The subset with the touched owners passed 1097.
- **Checks:**
  - guard: 8 `PROTECTED_CHANGE` lines only;
  - record `S09-r2` at `1612303`: valid, exit 1, stages not run;
  - full managed pytest run `implementor-20261124223518-47377` at `1612303`: 4351 passed, 0 failed.
