# S11 gate fix 2 report

Ticket base: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. Starting head: `6853126` (code head `5af9aef`). These are the two regressions that the acceptance tests found at `5af9aef`.

## Commits

- `b1bfd85` `test(S11): failing regression for GF6 and GF7`. This commit adds the new file `tests/test_source_selection_gatefix2.py`: 12 test functions, 114 tests.
- `5781c1e` `fix(S11): GF6 and GF7: list or object stored values never raise at a membership test`. Files: `src/smi_tasks/store.py`, `src/smi_tasks/worker.py` and `src/smi_ingestion/evidence.py`.

Failing first (run `implementor-20261130122308-23742`): 9 failed, 105 passed.

- `test_gf6_pin_member_list_or_object_reads_unreadable[list|object|deep_array-registry_version]`: `TypeError: unhashable type: 'list'` and `'dict'` at `src/smi_tasks/store.py:456`.
- `test_gf6_scope_route_list_or_object_ends_the_task_without_raising[list|object|deep_array]`: `TypeError` at `src/smi_tasks/worker.py:278`. This is the installed origin/route membership line.
- `test_gf7_each_checkpoint_selection_member_tamper_resumes_with_invalid_checkpoint[depth5000-omitted]` and `test_gf6_gf7_checkpoint_entry_list_or_object_resumes_with_invalid_checkpoint[deep_array-omitted]`: `'offline_input_unavailable' == 'invalid_discovery_checkpoint'`.
- `test_gf6_close_selection_ignores_an_unreadable_selection_without_raising`: `TypeError: unhashable type: 'list'` at `src/smi_ingestion/evidence.py:317`.

Passing after the fix (run `implementor-20261130122448-24288`): the new file plus `test_source_selection_gatefix.py`, `test_source_selection_tasks.py`, `test_source_selection_live.py`, `test_source_selection_history.py`, `test_keyword_discovery.py` and `test_tasks.py` gave 334 passed.

## GF6 (R35, R91, AC8)

**Fixed instances:**

1. `AcquisitionTasks._selection` (`store.py`): `pin['registry_version'] in capabilities.REGISTRY_VERSIONS` now runs only after `isinstance(…, str)`, and `pin['route']` must be a string. A list or object gives `{"status": "unreadable"}`.
2. `OfflineTaskWorker._run_one` attempt check (`worker.py`): a stored `scope.route` that is not a string ends the task with `task_configuration_changed` before the installed `row['scope']['route'] not in {…}` membership test. That test is in the base code and raised for such a value before S11 too. The fix covers it because the new check runs first.
3. `OfflineTaskWorker._refuse_before_dispatch`: `scope.get('route') in (ROUTE, LIVE_ROUTE)` now uses a tuple, which compares by equality, and the reference count reads only a list.
4. `EvidenceStore.close_selection`: also GF7, below.

**Instances checked, already safe.** Each has a test with a list, an object and a deep array:

- **Policy members.** `selection.validate_policy` compares with `!=` and checks `type(...) is str`, so a list or object gives `invalid_selection_policy`. Test: `test_gf6_policy_member_list_or_object_reads_unreadable`, 4 members × 3 values.
- **Pin `entry_digest` and `route`.** Equality and the regex run after the type checks. Test: `test_gf6_pin_member_list_or_object_reads_unreadable`.
- **Checkpoint `ranked` / `omitted` entries and omission reasons.** `run_selection` checks `_position` (int) and `isinstance(reason, str)` before the `set(ranked)` and `reason in OMISSION_REASONS` tests. Tests: `test_gf6_gf7_checkpoint_entry_list_or_object_resumes_with_invalid_checkpoint` and `test_gf6_omission_reason_list_or_object_reads_unreadable`.
- **Rank-input members.** `_rank_projection` checks types before the `u in _RANK_UNKNOWNS` test. Tests: `test_gf6_rank_input_member_list_or_object_is_null` and `test_gf6_unknowns_list_holding_a_list_or_object_is_null`.
- **Configuration values.**
  - `[sources].capability_registry` compares with `!=`, so a list or object gives `capability_registry_mismatch`. Test: `test_gf6_registry_key_list_or_object_is_a_mismatch`.
  - `[offline.selection]` values give `invalid_selection_policy`. Test: `test_gf6_selection_policy_list_or_object_values_are_invalid`, 7 keys × 3 values.
- **Capability route lookups.** `capabilities.entry` and `SourceCapabilities.read` check `isinstance(route, str)` before the dict test. Test: `test_gf6_capability_read_with_a_list_or_object_route_is_unknown`.
- **Not reachable with a list or object:**
  - The membership tests on dictionary keys (`'capability' in recorded`, `key in scope`, `'selection' in checkpoint`, `route in S02_ROUTES`): JSON object keys are always strings.
  - `capabilities.BASELINE_DIGESTS.get(...)` in `submit_scheduled` and `history._baseline_pin`: the adapter comes from a validated manifest, and the history route runs after the execution digest check.

## GF7 (R33, AC8)

- **Cause.** The gate fix 1 change `EvidenceStore.close_selection` caused it.
  - After the resumed run failed with `invalid_discovery_checkpoint`, the worker called `close_selection`. It built `{entry[0] for entry in saved['omitted'] …}`. A nested `omitted` entry is a list, so the set raised `TypeError`. The worker's catch-all maps that to `offline_input_unavailable`.
  - At `51484c8` there was no `close_selection`.
  - The per-member decoding in `run_selection` and the worker path were not the cause.
- **Fix.** `close_selection` changes the checkpoint only when every `ranked` item is an int and every `omitted` entry is `[int, str]`. Otherwise it leaves the selection as stored, and the resume refuses it as a checkpoint.
- **Class check.** `test_gf7_each_checkpoint_selection_member_tamper_resumes_with_invalid_checkpoint` runs each member (`policy_digest`, `ranked`, `omitted`) with each of the 13 C3.7 values. Every case resumes with `invalid_discovery_checkpoint`, and the task read gives `unreadable` (39 cases). The entry-level list, object and deep-array cases are in `test_gf6_gf7_checkpoint_entry_list_or_object_resumes_with_invalid_checkpoint`.

## Checks

- `uv run --locked python tools/check.py --static`: exit 0. The default base is the previous commit, so the guard compares one commit.
- The stages run separately also pass:
  - ruff: `All checks passed!`
  - mypy: 21 changed files, no issues
  - import-linter: 11 kept
  - `tools/check_docs.py`: freshness passed
  - client catalog: 117 keys
- **Record**: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/5781c1e95c98-1796009334921032000-7d54d114eed4448b852bbf1656128a90.json`.
  - Run `implementor-20261130122852-25280`, label `S11-gf2`, at code head `5781c1e`.
  - Exit 1, CHECK_FAILED, valid, `source_unchanged: true`. The python and node stages are `not_run`.
  - Diagnostics: 8 PROTECTED_CHANGE (the contract's AGENTS.md list) and `"tests/test_runtime_health.py":250: TEST_CHANGE`. There are no others.
- **Node**: 68 tests, 68 pass, 0 fail, 0 cancelled.
- **Full serial managed run**: run `implementor-20261130122906-25711` at code head `5781c1e`. 5458 passed, 0 failed, in 3297.11 s.

## Existing-test edits

None beyond the approved `tests/test_runtime_health.py` line.

## Lessons applied

- IMPLEM-001: the earlier gate rows were rerun in the 334-test run.
- IMPLEM-011: one total type boundary before each membership test, not one more variant.
- IMPLEM-015: list, object and deep-array literals for each boundary.
- IMPLEM-017: each instance maps to a named test.
