# S09 gate corrections report (holdout gate round 1)

## Context

- Ticket: `S09-gatefix`. Start head: `4bb8f75`. Ticket base: `1c48eadbc34189cbf865c9ba261a7db10a37949e`.
- Rulings: `.scratch/pilot-roadmap/answers/S09-gate-rulings.md` (control checkout), G1-R64 and G1-AC5.
- Coordinator correction to G1-AC5: item calls are only `run_one` and `QuantitativeAlerts.detect`. A maintenance stage exception stays a component exception (AC5 line 62, AC7). Maintenance behaviour is therefore unchanged apart from the G1-R64 cursor rule.
- G1-R28 needs no product change, and `smi_tasks/runnable.py` is unchanged.
- I did not read anything under the holdout-reserved directory.
- Lessons applied:
  - IMPLEM-001: every earlier S09 test ran again (239 passed).
  - IMPLEM-003: every run used the managed wrapper.
  - IMPLEM-007: real subprocesses for the process rows.
  - IMPLEM-011: I audited all item-call sites, not only `detect`.
  - IMPLEM-012: finite deadlines and the test's own schema.
  - IMPLEM-014: the docs and AGENTS.md sentences are in the fix commit.
  - IMPLEM-017: the correction-to-test table below.

## G1-R64: the maintenance cursor after the last dataset

- **Test commit:** `726fadd` `test(S09): failing regression for G1-R64`.
  - It corrects the R64 expectations in my own S09 test `test_r64_a_partially_purged_dataset_resumes_at_its_cursor`: run 2 cursor `None`, run 3 starts at D1.
  - It adds `test_g1_r64_only_the_last_dataset_returns_the_cursor_to_the_first`: a spent bound on a non-last dataset keeps the cursor there; on the last dataset it returns the cursor to the first dataset.
- **Failing output before the fix** (`S09-gatefix-evidence/g1-r64-before.log`):

```text
E       AssertionError: assert [(2, True, 'D... False, None)] == [(2, True, 'D... False, None)]
E         At index 1 diff: (2, True, 'D2') != (2, True, None)
E       AssertionError: assert [(2, 'D2'), (...'), (1, None)] == [(2, 'D2'), (...e), (1, None)]
E         At index 1 diff: (2, 'D3') != (2, None)
FAILED tests/test_runtime_maintenance.py::test_r64_a_partially_purged_dataset_resumes_at_its_cursor
FAILED tests/test_runtime_maintenance.py::test_g1_r64_only_the_last_dataset_returns_the_cursor_to_the_first
```

- **Fix commit:** `fa885a9` `fix(S09): G1-R64 a spent bound on the last dataset returns the maintenance cursor to the first dataset`. In `LocalRuntime._maintain`, when a `KnowledgeStore.reconcile` call uses exactly the remaining bound, the stored cursor is `None` if that dataset is the last one and that dataset otherwise.
- **After the fix:** `tests/test_runtime_maintenance.py`: 15 passed (`g1-r64-after.log`).
- **R64 now:**
  - run 1 purges 2 in D1, cursor D1;
  - run 2 purges 1 in D1 and 1 in D2, cursor back to the first dataset;
  - run 3 starts at D1. The calls are `[(D1,2), (D1,2), (D2,1), (D1,2), (D2,2)]`.
- **Docs:** no doc or AGENTS.md stated the old cursor rule, so none changed for G1-R64.

## G1-AC5: an exception from one item call fails only that item

- **Audit of item-call sites:**
  - `LocalRuntime._execute` (`run_one`, in the pool). It already caught `Exception`, but it reported the non-`EvidenceError` code `runtime_component_failed`. A clock error after the call could also leave the slot unreleased.
  - The volume loop around `QuantitativeAlerts.detect`. It caught only `EvidenceError`: a `RuntimeError` aborted the tick and an `OSError` marked the whole component `failing`.
  - There are no other item calls. The component calls (`ScheduledDiscovery.tick`, `runnable`, `run_due`, the candidate read, maintenance lock, stages and record writes) are unchanged and keep AC7.
- **Test commit:** `463037f` `test(S09): failing regression for G1-AC5`. It adds:
  - `test_g1_ac5_a_run_one_exception_fails_only_that_item[RuntimeError|OSError]`: one task raises and the other task must still complete;
  - `test_g1_ac5_a_detect_exception_fails_only_that_window_and_it_is_not_called_again[RuntimeError|OSError]`: three windows give two pairs, the first pair raises, the second pair must still be assessed, and the failed window is not called in the next tick.

  It also changes the expected code in my S09 health test from `runtime_component_failed` to `runtime_item_failed`.
- **Failing output before the fix** (`g1-ac5-before.log`, run at `463037f`):

```text
tests/test_runtime_monitoring.py:210: RuntimeError: simulated owner defect          # detect RuntimeError aborts the tick
tests/test_runtime_monitoring.py:217: AssertionError: assert ('failing', 0...onent_failed') == ('healthy', 1..._item_failed')   # detect OSError
tests/test_runtime_tick.py:399: AssertionError: assert ('healthy', 0, None) == ('healthy', 1..._item_failed')   # run_one RuntimeError and OSError
4 failed
```

- **The `run_one` test, corrected in the fix commit:** the first version asserted on the second tick. The failure is harvested in the first tick (one slot, so the tick waits for the freed slot), so I moved the assertion to the first tick. Re-run against the pre-fix code at `463037f` in a temporary worktree (`g1-ac5-run-one-before.log`), the corrected test still fails for the defect:

```text
E   AssertionError: assert ('healthy', 1...onent_failed') == ('healthy', 1..._item_failed')
FAILED …test_runtime_tick.py::test_g1_ac5_a_run_one_exception_fails_only_that_item[RuntimeError]
FAILED …test_runtime_tick.py::test_g1_ac5_a_run_one_exception_fails_only_that_item[OSError]
```

- **Fix commit:** `05fd0e9` `fix(S09): G1-AC5 any exception from one run_one or detect fails only that item`.
  - New registered code `smi_runtime.codes.RUNTIME_ITEM_FAILED = 'runtime_item_failed'`, in `RUNTIME_CODES`.
  - `LocalRuntime._item_code(error)` gives the owner `EvidenceError` code, otherwise `runtime_item_failed`.
  - The `detect` loop catches `Exception`, counts the window `failed`, adds it to the windows not called again in this instance, and continues.
  - `_execute` reports `runtime_item_failed` and always releases its slot.
  - `docs/user-guide.md` §2.4 and `src/smi_runtime/AGENTS.md` state the item rule and the code.
- **After the fix:** the 4 regression cases and the health test pass (`g1-ac5-after.log`: 5 passed).

## Harness fix found during the checks

- **Symptom:** `test_r62_death_after_dispatch_before_a_durable_response_never_reissues` failed once in the full runtime run (`assert 1 == 0` on the observation count). A loop reproduced it in about 1 of 5 to 20 runs.
- **Diagnosis:** the child had sent itself SIGKILL (the marker existed, exit −9), yet the observation and its payload were committed with the run still `running`. `os.kill` delivery is asynchronous. The hook thread returned into the `evidence` transaction and committed before the process died. This is a defect in my test child (`tests/runtime_child.py`), not in the product.
- **Commit:** `9ac635e` `test(S09): the process-test child never returns after sending itself SIGKILL`. After it, R62 passed 15 of 15 times.

## Counts and checks

- `tests/test_runtime_*.py`: 239 passed (234 + 5 new). The managed-run log is `gatefix-runtime-tests.log`.
- `ruff check src tests tools`: passed. `tools/check_docs.py`: freshness and links passed.
- Guard against `1c48ead` (`gatefix-guard.log`): exit 1 with exactly the 8 expected `PROTECTED_CHANGE` lines:
  - `src/smi_ingestion/AGENTS.md`
  - `src/smi_monitoring/alerts/AGENTS.md`
  - `src/smi_monitoring/polling/AGENTS.md`
  - `src/smi_review/configuration/AGENTS.md`
  - `src/smi_runtime/AGENTS.md`
  - `src/smi_runtime/CLAUDE.md`
  - `src/smi_tasks/AGENTS.md`
  - `src/smi_tasks/schedules/AGENTS.md`

  No other diagnostic. I approved nothing.
- No existing base test file, `tools/` file, `conftest.py` or CI file was changed.

## Record

- Run `implementor-20261124204544-81632` (`check_record.py --base 1c48ead… --label S09-r1-gatefix`): wrapper exit 1, CHECK_FAILED.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/9ac635ee9d2c-1795520746018395000-8909d879969b4e87bc951f0cd71a0f70.json`.
- Contents: `valid: true`, `exit_code: 1`, sha `9ac635e`, base `1c48ead`, `source_unchanged: true`, stages python and node `not_run`. The diagnostics are only the 8 `PROTECTED_CHANGE` lines.

## Full suite

Managed run `implementor-20261124204554-82070` at `9ac635e` (`uv run --locked pytest -q --tb=short`): wrapper exit 0, **4337 passed**, 0 failed, 0 errors, 0 skipped, in 2582.97 s (0:43:02). The total is 4332 + 5 new tests. No timing test failed, and there was no rerun. Log: `S09-gatefix-evidence/full-suite.log`.

Evidence: `.scratch/pilot-roadmap/implementor/S09-gatefix-evidence/`.
