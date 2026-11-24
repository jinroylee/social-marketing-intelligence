# S09 step-back note: exception paths that do not count a failure (S09-R1-C4, S09-R2-C1)

## 1. What C4 (round 1) and C1 (round 2) have in common

Both are the same class in `src/smi_runtime/runtime.py`: a component call raises, and `_turn` sets the AC7 state (`blocked` or `failing`) without any failure count. `record_tick(successful=failed == 0)` then records a successful tick.

- In C4 the call was a maintenance stage. In C1 it is `RecentPolling.run_due`.
- Both cases arose because the decision "does this raise count one failure?" lived at each call site. Each `_<component>` method had to remember its own `turn.fail` in its own `except` branch.
- Maintenance got one in round 1. Polling never had one. The item calls (`run_one`, `detect`) got theirs in the gate round.

The rule existed only in the author's memory of each branch.

## 2. Can the per-call-site approach satisfy AC5 and AC10?

Not reliably. AC5 states which raises count failures per call kind, and AC10 makes `last_successful_tick_at` depend on the total. A per-site `try/except` has to be written at every new or moved call, and nothing checks that it was: a missing branch is silent and still gives a green tick, as both findings show. A third branch at a third site would leave the next site in the same state, and no test would list the sites.

## 3. Boundary design

- **One boundary.** Every owner call that a component makes goes through `LocalRuntime._call(turn, site, function, *args, **kwargs)`, with a site name from the declared table `CALL_RULES` in `runtime.py`. A site that is not in the table raises `KeyError` at the call, so an undeclared call cannot run silently.
  - **`COUNTS`:** any `Exception` counts one failure on the turn (the `EvidenceError` code, otherwise `runtime_component_failed`), then is re-raised unchanged. `_turn` keeps applying AC7: `blocked` for `EvidenceError`, `failing` plus backoff for `OperationalError`/`OSError`, and other exceptions propagate as before.
  - **`ITEM`:** any `Exception` counts one failure on the turn (the `EvidenceError` code, otherwise `runtime_item_failed`) and returns the sentinel `_ITEM_FAILED`. The tick continues (AC5 G1-AC5).
  - **`NO_COUNT`:** re-raise unchanged; no count (AC5 schedule rule, or no contract count rule).
- **`run_one`** runs in a pool thread with no turn. `_execute` keeps the outcome. `_harvest` applies the same table entry (`tasks.run_one`, `ITEM`) through `_account(turn, site, error)`, the same function that `_call` uses. So one function decides every count.
- **Maintenance:** stages call through `_call` with `COUNTS`. The local `turn.fail` branches in `_maintain` are removed; the `finally` still records the run. Counts and states equal round 1 (C4 test unchanged).
- **Call sites in `runtime.py`, with their contract rules:**

| Site name | Call | Rule | Contract |
|---|---|---|---|
| `schedule.tick` | `self.schedule.tick` | NO_COUNT | AC5 (schedule failed stays 0) |
| `tasks.runnable` | `self.tasks.runnable` | NO_COUNT | no contract count rule |
| `tasks.run_one` | `self.worker_factory().run_one` | ITEM | AC5 item, G1-AC5 |
| `polling.run_due` | `self.polling.run_due` | COUNTS | AC5, R2-C1 |
| `polling.next_due` | `self.polling.next_due` | NO_COUNT | no contract count rule |
| `polling.collected_windows` | `self.polling.collected_windows` | NO_COUNT | no contract count rule (volume candidate read) |
| `recent.read_topic` | `self.recent.read_topic` | NO_COUNT | no contract count rule (volume candidate read) |
| `alerts.requested` | `self.alerts.requested` | NO_COUNT | no contract count rule (volume candidate read) |
| `alerts.detect` | `self.alerts.detect` | ITEM | AC5 item, AC8 |
| `store.last_maintenance` | `self.store.last_maintenance` | NO_COUNT | no contract count rule (record read) |
| `evidence.expire` | `self.evidence.expire` | COUNTS | AC5 stage, R1-C4 |
| `evidence.reconcile_orphans` | `self.evidence.reconcile_orphans` | COUNTS | AC5 stage, R1-C4 |
| `evidence_sets.list_sets` | `self.evidence_sets.list_sets` | COUNTS | AC5 stage (inside the knowledge stage), R1-C4 |
| `knowledge.reconcile` | `self.knowledge.reconcile` | COUNTS | AC5 stage, R1-C4 |
| `store.record_maintenance` | `self.store.record_maintenance` | NO_COUNT | no contract count rule (record write) |
| `db.connect` (maintenance lock) | `self.db.connect` + `pg_try_advisory_lock` | NO_COUNT | no contract count rule (lock) |
| lifecycle and tick records | `self.store.migrate`, `insert_instance`, `heartbeat`, `record_tick`, `stop`, `health`, `self.db.connect` outside components | not a component call | outside AC5 (they raise to the caller) |

- **Non-AC7 exceptions.** For a `COUNTS` or `NO_COUNT` site, an `Exception` that is not an AC7 kind (for example `RuntimeError`) keeps today's behaviour: `_turn` does not catch it, and the tick raises. The CLI then reports `runtime_command_failed` (exit 1) and the service manager restarts the process.
  - With `COUNTS`, the failure is counted before the raise. The tick result is not returned, so that count is not observable.
  - The R2-C1 text says "any Exception" counts. For the three AC7 kinds this is observable and tested. For other kinds the tick does not return. Making it return would change the AC7 state rules, which this round excludes.
  - **Recommendation** for a later decision: classify any other `Exception` at a component call as `failing` (local, with backoff) so that the tick always returns.

## 4. Test plan

- **R2-C1 regression:** `test_ac5_a_raised_run_due_counts_failed_and_the_tick_is_not_successful`, parametrized over `OperationalError`, `OSError` and `EvidenceError('monitoring_poll_worker_required')`. It asserts:
  - polling `failed == 1` and top-level `failed == 1`;
  - the AC7 state and reason;
  - `last_successful_tick_at is None`.
- **Backoff case:** after an `OperationalError`, advance the clock 30 s and tick again. There must be no new `run_due` call, polling `failed == 0` and state `failing`.
- **Class test** (`test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule`):
  - A source scan of `runtime.py` for `self.<owner>.<method>(` and `self.worker_factory().<method>(` must equal the table keys, so an undeclared site fails the test.
  - For each component site × (`OperationalError`, `OSError`, `EvidenceError`, plus `RuntimeError` for `ITEM` sites), a runtime with stub owners raises at exactly that site. The test asserts the component `failed`, the tick `failed`, the state, and whether `last_successful_tick_at` was set, against the table's contract rule.
  - On the current head it fails at the `polling.run_due` rows (counted 0, tick successful).
- **Existing tests** pass unchanged: R53, R54, C4, the G1-AC5 item tests and the R9/R61 order tests.
