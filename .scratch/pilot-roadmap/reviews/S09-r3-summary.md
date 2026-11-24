# S09 round 3: summary of changes since ad752da

Range `ad752da..7dae98c` (code head `7dae98c`). Finding S09-R2-C1.

## Files

- `src/smi_runtime/runtime.py`
- `src/smi_runtime/AGENTS.md`
- `tests/test_runtime_tick.py`
- `.scratch/pilot-roadmap/implementor/S09-stepback.md`

## Behaviour

- **New boundary:**
  - `CALL_RULES` maps each component owner call site to `COUNTS`, `ITEM` or `NO_COUNT`.
  - `LocalRuntime._call(turn, site, function, …)` runs each component owner call.
  - `LocalRuntime._account(turn, site, error)` counts a raised call by its rule. It is used by `_call`, and by `_harvest` for pool items.
  - An undeclared site raises `KeyError`.
- **Polling:** a raised `RecentPolling.run_due` (any `Exception`) now counts `failed = 1` for polling. The tick is then not successful (`last_successful_tick_at` is not updated). The component state and reason are unchanged (AC7). A tick that skips polling because of backoff or an earlier block counts 0.
- **Maintenance:**
  - The stages (`expire`, `reconcile_orphans`, `list_sets`, `reconcile`) are `COUNTS`.
  - The last-run read, the lock and the run record are `NO_COUNT`, through the new helpers `_maintenance_last`, `_maintenance_lock` and `_maintenance_record`.
  - The separate `except` branches in `_maintain` are removed. Counts and states are unchanged.
- **Items:** `run_one` and `detect` are `ITEM`. A failed detection is not called again in that instance. Counts and states are unchanged.
- **Other sites:** `schedule.tick`, `tasks.runnable`, `polling.next_due`, `polling.collected_windows`, `recent.read_topic` and `alerts.requested` are `NO_COUNT`. Their behaviour is unchanged.
- **`src/smi_runtime/AGENTS.md`:** one sentence on the boundary rule.

## Tests

- **New tests in `tests/test_runtime_tick.py`:**
  - `test_ac5_a_raised_run_due_counts_failed_and_the_tick_is_not_successful[OperationalError, OSError, EvidenceError]`
  - `test_ac5_a_run_due_skipped_by_backoff_makes_no_call_and_counts_none`
  - `test_r2_c1_class_the_call_site_table_covers_every_owner_call_in_runtime_py`
  - `test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule` (50 rows)
- **Counts:** runtime tests 308 passed. Existing tests unchanged.
- **Checks:**
  - guard: 8 `PROTECTED_CHANGE` lines only;
  - record `S09-r3` at `7dae98c`: valid, exit 1, stages not run;
  - full managed pytest run `implementor-20261125000113-89805` at `7dae98c`: 4406 passed, 0 failed.
