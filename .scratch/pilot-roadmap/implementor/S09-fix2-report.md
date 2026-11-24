# S09 round-2 correction report (S09-R2-C1, with the method change)

## Context

- Ticket: `S09-fix2`. Start head: `ad752da`. Ticket base: `1c48eadbc34189cbf865c9ba261a7db10a37949e`. Code head: `7dae98c`.
- Inputs:
  - `reviews/S09-r2/accepted.md`, the whole file;
  - section S09-R1-C4 of `reviews/S09-r1/accepted.md`.
  Nothing else under `reviews/` was read, and nothing under the holdout-reserved directory.
- S09-R2-C2 and S09-R2-C3 are known issues and are not corrected.
- Lessons applied:
  - IMPLEM-011 (series rule): step-back note and one total boundary instead of a third per-site branch.
  - IMPLEM-017: the call-site table below is also the class test.
  - IMPLEM-001: all earlier runtime tests pass unchanged.
  - IMPLEM-003: every run used the managed wrapper.
  - IMPLEM-012: finite deadlines and the test's own schema.

## Step-back note

- Commit `75c67f1`, `.scratch/pilot-roadmap/implementor/S09-stepback.md`, written before any code.
- Recommendation: one call boundary with a declared contract rule for each site, plus a class test that scans `runtime.py` for every owner call.
- Open point for a later decision: an `Exception` outside the AC7 kinds (for example `RuntimeError`) at a component call still makes the tick raise, as before. The suggestion is to classify it as `failing`.

## Commits

| Step | Commit | Content |
|---|---|---|
| Step-back note | `75c67f1` | `S09-stepback.md` |
| Failing regression | `6f7db23` `test(S09): failing regression for R2-C1` | `test_ac5_a_raised_run_due_counts_failed_and_the_tick_is_not_successful[OperationalError, OSError, EvidenceError]`, `test_ac5_a_run_due_skipped_by_backoff_makes_no_call_and_counts_none`, `test_r2_c1_class_the_call_site_table_covers_every_owner_call_in_runtime_py`, `test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule` (50 rows) |
| Fix | `7dae98c` `fix(S09): R2-C1 one call boundary decides failure counts for raised owner calls` | `src/smi_runtime/runtime.py`, `src/smi_runtime/AGENTS.md` (one sentence) |

## Failing, then passing

Before the fix, at `6f7db23` (`S09-fix2-evidence/r2-c1-before.log`): 6 failed, 49 passed. The backoff case and the source-scan test already passed. The class test fails only at the `polling.run_due` rows, the call site the finding names.

```text
FAILED test_ac5_a_raised_run_due_counts_failed_and_the_tick_is_not_successful[OperationalError]   assert (0, 0) == (1, 1)
FAILED test_ac5_a_raised_run_due_counts_failed_and_the_tick_is_not_successful[OSError]            assert (0, 0) == (1, 1)
FAILED test_ac5_a_raised_run_due_counts_failed_and_the_tick_is_not_successful[EvidenceError]      assert (0, 0) == (1, 1)
FAILED test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule[polling.run_due-OperationalError]   AssertionError: polling.run_due: AC5 (R2-C1)
FAILED test_r2_c1_class_…[polling.run_due-OSError]
FAILED test_r2_c1_class_…[polling.run_due-EvidenceError]
```

After the fix (`r2-c1-after.log`): `tests/test_runtime_*.py`, 308 passed, 0 failed. Every existing test passes unchanged, including:
- R53 and R54;
- the R1-C4 maintenance test;
- the G1-AC5 item tests;
- R9 and R61;
- the gate R64 tests.

## The boundary

- `CALL_RULES` in `runtime.py` declares a contract rule for each owner call site:
  - `COUNTS`: count one failure, then propagate to `_turn` for the AC7 state;
  - `ITEM`: count one failure and continue;
  - `NO_COUNT`: propagate and count nothing.
- `LocalRuntime._call(turn, site, function, …)` runs each component owner call. `LocalRuntime._account(turn, site, error)` is the one function that counts; `_call` uses it, and `_harvest` uses it for pool items (`run_one`).
- An undeclared site raises `KeyError` before the call.
- The per-site `turn.fail` branches for raises are removed: the `detect` try/except and the two `_maintain` except branches. The `turn.fail` calls that remain count returned statuses (a task outcome `failure`, a `run_due` status such as `ownership_lost`), not raises.
- AC7 state precedence, the backoff, the blocked-until-restart rule, the `ownership_lost` branch, `next_due` and `runnable` behaviour are unchanged.

### Call-site table

| Site (runtime.py) | Component | Rule | Contract |
|---|---|---|---|
| `self.schedule.tick` | schedule | NO_COUNT | AC5: schedule failed stays 0 |
| `self.tasks.runnable` | tasks | NO_COUNT | no contract count rule |
| `self.worker_factory().run_one` (pool item) | tasks | ITEM | AC5 item (G1-AC5) |
| `self.polling.run_due` | polling | COUNTS | AC5 (S09-R2-C1) |
| `self.polling.next_due` | polling | NO_COUNT | no contract count rule |
| `self.polling.collected_windows` | volume | NO_COUNT | no contract count rule (candidate read) |
| `self.recent.read_topic` | volume | NO_COUNT | no contract count rule (candidate read) |
| `self.alerts.requested` | volume | NO_COUNT | no contract count rule (candidate read) |
| `self.alerts.detect` | volume | ITEM | AC5 item, AC8 |
| `self.store.last_maintenance` (via `_maintenance_last`) | maintenance | NO_COUNT | no contract count rule (record read) |
| maintenance lock (`_maintenance_lock`: `self.db.connect` + try-lock) | maintenance | NO_COUNT | no contract count rule (lock) |
| `self.evidence.expire` | maintenance | COUNTS | AC5 stage (S09-R1-C4) |
| `self.evidence.reconcile_orphans` | maintenance | COUNTS | AC5 stage (S09-R1-C4) |
| `self.evidence_sets.list_sets` | maintenance | COUNTS | AC5 stage, inside the knowledge stage (S09-R1-C4) |
| `self.knowledge.reconcile` | maintenance | COUNTS | AC5 stage (S09-R1-C4) |
| `self.store.record_maintenance` (via `_maintenance_record`) | maintenance | NO_COUNT | no contract count rule (record write) |
| `self.alerts.method_version` | volume | — | an attribute read, not a call |
| `self.store.migrate`, `insert_instance`, `heartbeat`, `record_tick`, `stop`, `health`; `self.db.connect` outside components | — | — | lifecycle and tick records, not component calls (outside AC5) |

The "no contract count rule" sites keep today's behaviour: the AC7 state, and `failed` 0.

### Class test

- **Source scan.** `test_r2_c1_class_the_call_site_table_covers_every_owner_call_in_runtime_py` scans `runtime.py` for every `self.<owner>.<name>` (owners: schedule, tasks, polling, recent, alerts, evidence, evidence_sets, knowledge, store, db) and every `self.worker_factory().<name>`. The set found must equal the test's table, so a new call site fails the test.
- **Table-driven rows.** `test_r2_c1_class_every_component_call_site_follows_its_declared_failure_rule` covers each component site × (`psycopg.OperationalError`, `OSError`, `EvidenceError`), plus `RuntimeError` for the two `ITEM` sites: 50 rows. It uses stub owners with one injected raise per row and asserts:
  - the component `failed`;
  - the tick `failed`;
  - the AC7 state (`blocked` or `failing`; `healthy` for items);
  - whether `last_successful_tick_at` was set.
- **Not covered:** `RuntimeError` at `COUNTS` and `NO_COUNT` sites is not in the table. It is not an AC7 kind and the tick raises, as before (step-back note, part 3).

## Counts and checks

- Runtime tests: 308 (253 + 55 new: 3 + 1 + 1 + 50).
- `ruff check src tests tools`: passed. `tools/check_docs.py`: passed.
- No owner module changed. The only product file is `src/smi_runtime/runtime.py`, so the owner test runs are the runtime tests (308 passed).
- Guard against `1c48ead` (`fix2-guard.log`): exit 1 with exactly the 8 expected `PROTECTED_CHANGE` lines:
  - `src/smi_ingestion/AGENTS.md`
  - `src/smi_monitoring/alerts/AGENTS.md`
  - `src/smi_monitoring/polling/AGENTS.md`
  - `src/smi_review/configuration/AGENTS.md`
  - `src/smi_runtime/AGENTS.md`
  - `src/smi_runtime/CLAUDE.md`
  - `src/smi_tasks/AGENTS.md`
  - `src/smi_tasks/schedules/AGENTS.md`

  No other diagnostic. I approved nothing.

## Record

- Run `implementor-20261125000102-89374` (`check_record.py --base 1c48ead… --label S09-r3`): wrapper exit 1, CHECK_FAILED.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/7dae98c0d2cc-1795532464106104000-2cc4e68469e34f3dadf0282a3a9eb07b.json`.
- Contents: `valid: true`, `exit_code: 1`, sha `7dae98c`, base `1c48ead`, `source_unchanged: true`, stages python and node `not_run`. The diagnostics are only the 8 `PROTECTED_CHANGE` lines.

## Full suite

Managed run `implementor-20261125000113-89805` at `7dae98c` (`uv run --locked pytest -q --tb=short`): wrapper exit 0, **4406 passed**, 0 failed, 0 errors, 0 skipped, in 2600.03 s (0:43:20). The total is 4351 + 55 new tests. No timing test failed, and there was no rerun. Log: `S09-fix2-evidence/full-suite.log`.

Evidence: `.scratch/pilot-roadmap/implementor/S09-fix2-evidence/`.
