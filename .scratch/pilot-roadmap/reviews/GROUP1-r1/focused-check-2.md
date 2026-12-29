# G1-C2 focused check: Validator vote

NO FINDINGS

Step 0: pwd `/Users/makinarocks/smi-h2/sources/validator/b94b639ad05049a6855dc1215a907347/tree`; HEAD `1aca4862dd66a16174258c94b88db0c29b28e2e7` (equals the pinned SHA); `git branch --show-current` is empty (detached HEAD).

## Checks by reading

1. Scope. `git diff bfbf766d 1aca4862` changes one file, `tests/test_discovery_rows.py`, by two added lines (451-452). An AST comparison shows one changed top-level node (the e70 test), and its six `assert` statements are identical, old and new. No limit or deadline changed (`age > 6`, `age <= 6.5`, interval 2, 0.2 s poll).
2. No product fault is newly hidden.
   - No first tick: `until` raises `AssertionError: timed out waiting for a tick`.
   - Late first tick: the wait has the 90 s `DEADLINE` (`tests/test_runtime_process.py:19,42`). The old test had no limit at all on the first tick of the third instance.
   - Late stale state: the SIGSTOP loop is unchanged, and it reads the state and heartbeat again on each pass. It does not use the earlier `third` value for the age.
   - The last comparison uses a later read of the third instance than before, so `latest > third` is not weaker.
3. The wait ends, and it reads the compared values. `third` is assigned again from the health read, so `last_tick_at` and `next_due` at the end come from that read.
   - `last_tick_at` is not empty by the condition. It never returns to null: only `record_tick` writes it (`src/smi_runtime/store.py:98`).
   - `next_due`: `record_tick` writes the instance row and the component rows in one connection block, so in one transaction. `health` reads the instance row first and the component rows after it. A visible tick thus implies visible component due times. `_finish` gives each component that is not blocked a due time (`src/smi_runtime/runtime.py`).
   - `latest` has the same tick condition, and the test asserts that its `next_due` is not None.
   - Limit of this statement: `next_due` can still be null if the `tasks` component is BLOCKED by an `EvidenceError`. That is a product fault state, not a timing state. The old test had the same property. Not a finding.
4. Signals and cleanup. SIGSTOP stays directly before the inner `try`, and SIGCONT stays in its `finally`. The new wait is inside the outer `try`, before SIGSTOP, so a timeout reaches the `finally` that stops every process. No runtime child process was left after the runs.

`ruff check` on the file: passed.

## Test runs (Python 3.13.9, environment `OUT/venv313`, managed wrapper, one after the other)

Test ID: `tests/test_discovery_rows.py::test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart`

| Run | Result | Log |
| --- | --- | --- |
| 1 | 1 passed in 9.09 s, exit 0 | `run1.log` |
| 2 | 1 passed in 8.53 s, exit 0 | `run2.log` |
| 3 | 1 passed in 8.61 s, exit 0 | `run3.log` |

The original failure depends on timing and I did not force it. The conclusion that it cannot occur again comes from the wait condition, not from the three passes.
