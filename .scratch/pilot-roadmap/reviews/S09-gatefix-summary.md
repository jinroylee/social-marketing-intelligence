# S09 gate corrections: summary of changes since 4bb8f75

Range `4bb8f75..9ac635e` (code head `9ac635e`). Rulings G1-R64 and G1-AC5 (`answers/S09-gate-rulings.md`). Item calls are `run_one` and `QuantitativeAlerts.detect`.

## Files

- `src/smi_runtime/runtime.py`
- `src/smi_runtime/codes.py`
- `src/smi_runtime/AGENTS.md`
- `docs/user-guide.md`
- `tests/test_runtime_maintenance.py`
- `tests/test_runtime_tick.py`
- `tests/test_runtime_monitoring.py`
- `tests/test_runtime_health.py`
- `tests/runtime_child.py`

## Behaviour

- **Maintenance cursor (G1-R64):** when a `KnowledgeStore.reconcile` call uses exactly the remaining stage bound, the stored dataset cursor is `None` (the next run starts at the first dataset) if that dataset is the last one. Otherwise the cursor is that dataset. Other maintenance behaviour is unchanged.
- **Item exceptions (G1-AC5):**
  - Any `Exception` from one `run_one` or one `QuantitativeAlerts.detect` counts that item as `failed`, and the tick continues with the other items.
  - The component reason is the item's `EvidenceError` code, otherwise the new registered code `runtime_item_failed`.
  - A window whose `detect` raised is not called again in that instance.
  - Component-call exceptions are unchanged (AC7).
- **Slot release:** the task pool execution always releases its slot, also when the clock read after the call fails.
- **Docs:** `docs/user-guide.md` §2.4 and `src/smi_runtime/AGENTS.md` state the item-call rule and `runtime_item_failed`.

## Tests

- R64 expectations were changed to the ruling.
- New tests:
  - `test_g1_r64_only_the_last_dataset_returns_the_cursor_to_the_first`;
  - `test_g1_ac5_a_run_one_exception_fails_only_that_item[RuntimeError|OSError]`;
  - `test_g1_ac5_a_detect_exception_fails_only_that_window_and_it_is_not_called_again[RuntimeError|OSError]`.
- The health test expects `runtime_item_failed` for a crashing task.
- `tests/runtime_child.py` blocks after sending itself SIGKILL.
- `tests/test_runtime_*.py`: 239 passed.
- Checks:
  - guard: 8 `PROTECTED_CHANGE` lines only;
  - record `S09-r1-gatefix` at `9ac635e`: valid, exit 1, stages not run;
  - full managed pytest run `implementor-20261124204554-82070` at `9ac635e`: 4337 passed, 0 failed.
