# S11 gate fix 2 summary (neutral)

Range: `6853126..HEAD`. Commits: `b1bfd85` (tests), `5781c1e` (fix).

## Changes

- `src/smi_tasks/store.py`: in `AcquisitionTasks._selection`, the pin check requires `registry_version` and `route` to be strings before the membership and equality tests. Other values give `{"status": "unreadable"}`.
- `src/smi_tasks/worker.py`:
  - In `OfflineTaskWorker._run_one`, a stored scope that is not an object, or a `scope.route` that is not a string, ends the task with `task_configuration_changed`. This check runs before the route membership test.
  - In `OfflineTaskWorker._refuse_before_dispatch`, the route test uses a tuple, and the reference count reads only a list.
- `src/smi_ingestion/evidence.py`: `EvidenceStore.close_selection` changes the checkpoint only when every `ranked` item is an int and every `omitted` entry is `[int, str]`. Otherwise the stored selection stays unchanged.

## Tests

- New `tests/test_source_selection_gatefix2.py`, 12 test functions, 114 tests. Values are a list, an object and an array nested 5,000 deep, unless stated otherwise. It covers:
  - the pin members `registry_version`, `route` and `entry_digest`;
  - the four selection-policy members;
  - the scope route;
  - each checkpoint selection member (`policy_digest`, `ranked`, `omitted`) with each of the 13 C3.7 tamper values (39 cases);
  - the `ranked` and `omitted` entries, and the omission reason;
  - `close_selection` with an unreadable `omitted`;
  - the rank-input members, and an `unknowns` list that holds a list or an object;
  - the `[sources].capability_registry` value and the seven `[offline.selection]` keys;
  - `capabilities.entry` and `SourceCapabilities.read` with a list or object route.
- No existing test changed beyond the approved `tests/test_runtime_health.py` line.

## Checks

- `tools/check.py --static`: exit 0.
- Record: `5781c1e95c98-1796009334921032000-7d54d114eed4448b852bbf1656128a90.json`, exit 1. It reports the 8 PROTECTED_CHANGE lines and `tests/test_runtime_health.py` TEST_CHANGE.
- Full serial managed run `implementor-20261130122906-25711`: 5458 passed, 0 failed.
- Node: 68 of 68.
