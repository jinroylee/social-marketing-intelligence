# S09 round 1: summary of changes since 1c48ead

Range `1c48ead..2ae4954` (code head `2ae4954`). Contract `.scratch/pilot-roadmap/contracts/S09-contract.md` (AC1–AC17, R1–R68); constraints 1–15.

## Files

- **New:**
  - `src/smi_runtime/__init__.py`, `__main__.py`, `cli.py`, `codes.py`, `runtime.py`, `settings.py`, `store.py`, `schema.sql`, `AGENTS.md`, `CLAUDE.md` (symlink to `AGENTS.md`)
  - `src/smi_tasks/runnable.py`
- **Changed:**
  - `src/smi_tasks/contracts.py`, `src/smi_tasks/store.py`
  - `src/smi_monitoring/polling/store.py`, `src/smi_monitoring/alerts/store.py`
  - `src/smi_ingestion/evidence.py`, `src/smi_ingestion/cli.py`
  - `src/smi_knowledge/store.py`
  - `src/smi_review/configuration/settings.py`, `readiness.py`, `composition.py`
  - `pyproject.toml`
- **AGENTS.md changed:** `src/smi_tasks/`, `src/smi_tasks/schedules/`, `src/smi_monitoring/polling/`, `src/smi_monitoring/alerts/`, `src/smi_ingestion/`, `src/smi_review/configuration/`.
- **Docs changed:** `docs/architecture.md`, `docs/data-model.md`, `docs/development.md`, `docs/monitoring.md`, `docs/tasks.md`, `docs/user-guide.md`.
- **Tests (new):** `tests/runtime_support.py`, `tests/runtime_child.py`, `tests/test_runtime_acceptance.py`, `test_runtime_cli.py`, `test_runtime_config.py`, `test_runtime_docs.py`, `test_runtime_health.py`, `test_runtime_maintenance.py`, `test_runtime_monitoring.py`, `test_runtime_process.py`, `test_runtime_runnable.py`, `test_runtime_tick.py`. No existing test file changed.

## Behaviour

- **Configuration:**
  - An optional `[runtime]` table with `automation_id`, `components`, `restart_policy`, `max_backoff_seconds`, `[runtime.tick]` (`max_tasks`, `max_polls`, `max_concurrency`, `max_seconds`) and `[runtime.maintenance]` (`cadence_seconds`, `max_items`).
  - All keys are required. Errors: `invalid_bound`, `invalid_text`, `unknown_key`, `invalid_table`, `invalid_runtime_components`, `runtime_component_uninstalled`, `invalid_runtime_actor` (`automation_id` equal to `local.actor_id`), `configuration_unreadable`.
  - The table is in the configuration digest.
- **Readiness `runtime`:** `{"installed": true, "state": "blocked", "missing_prerequisites": ["runtime"]}` without the table; `{"installed": true, "state": "configured", "automation_id", "components", "restart_policy"}` with it. Previously it was `{"installed": false, "reason": "continuous_runtime_uninstalled"}`.
- **Composition:** `PilotComposition.runtime()` builds a `LocalRuntime` whose own owner instances give the runtime automation:
  - `TaskAuthority.schedule_automations` and `runtime_automations`;
  - `RecentPolling` workers, beside the existing worker;
  - `QuantitativeAlerts(automations=...)`.

  Without `[runtime]` it raises `runtime_unconfigured`. The review app's owners are unchanged.
- **`AcquisitionTasks.runnable(actor, cursor, limit, *, now=None, diagnostics=False)`:**
  - Checks: the workspace check, then `runtime_actor_required`, `invalid_runnable_limit` (1–100), `invalid_runnable_cursor`.
  - Returns `{"tasks": [{"task_id", "disposition"}], "cursor", "next_not_before"}` (+ `excluded` counts with diagnostics), in `(submitted_at, id)` order. Dispositions are `start`, `resume` and `resume_wait`.
  - Excludes terminal tasks, tasks that a live session holds, ambiguous or already-dispatched cost waits, codes outside the retryable set (`runtime_wait_unrecognized`) and unreadable progress or not-before values (`runtime_wait_unreadable`).
  - Reads progress through PostgreSQL text and JSON types and writes nothing.
- **`LocalRuntime`:**
  - Methods: `start`, `tick`, `wait`, `stop`, `health` and `run`.
  - Order: a tick runs `schedule`, `tasks`, `polling`, `volume`, `maintenance`.
  - Tasks run in a thread pool of `max_concurrency` slots, up to `max_tasks` per tick, with no new start after `max_seconds`.
  - Result: `attempted`, `busy`, `waiting`, `failed`, `next_due`, and per-component `state`, counts, `reason` and `next_due`.
  - Backoff and failures:
    - Task backoff is interval × 2^(n−1), capped at `max_backoff_seconds`, held in memory per instance.
    - `psycopg.OperationalError` and `OSError` give `failing`, with the same backoff.
    - `EvidenceError` gives `blocked` for the instance.
- **Polling component:** calls `run_due` up to `max_polls` times. New `RecentPolling.collected_windows(actor, limit=5000)` and `next_due(actor)` are source-free reads.
- **Volume component:**
  - For each collected window with a same-activation window one cadence earlier, it calls `QuantitativeAlerts.detect` with request ID `runtime-volume:<method>:<D>:<B>`, unless `QuantitativeAlerts.requested` reports it.
  - Without a baseline it makes no call (`volume_baseline_unavailable` for a window collected in that tick).
- **Maintenance component:**
  - Runs once per `cadence_seconds` under the `runtime-maintenance:<workspace>` try-lock (`runtime_maintenance_busy`).
  - Calls `EvidenceStore.expire(limit, workspace_id)`, `reconcile_orphans(limit)` and `KnowledgeStore.reconcile(dataset, actor, include_synthetic=True, limit)`, each bounded by `max_items` changed items, with a stored dataset cursor.
  - Records one `runtime_maintenance_runs` row per run.
- **Owner bounds:** the new `limit` and `workspace_id` keyword arguments are optional (`invalid_maintenance_limit` for non-positive or non-integer values). Without them, behaviour equals the base.
- **Schema:** `runtime_instances`, `runtime_component_states` and `runtime_maintenance_runs` (no JSON columns), installed by `smi-ingest migrate`.
- **Health:** `{"instances", "maintenance", "next_due"}`, with per-instance components.
  - Instance states: `running` (lock held and heartbeat within 3 × interval), `stopped` and `stale`.
  - Stored states or reasons outside the registry read as `unrecognized` / `runtime_reason_unrecognized`.
- **CLI:** `smi-runtime run|tick|health --config PATH [--dsn] [--schema]` (also `python -m smi_runtime`).
  - Exact flags and subcommands only. An argument error gives exit 2 `invalid_arguments`.
  - A missing `[runtime]` gives exit 1 `{"status": "blocked", "code": "runtime_unconfigured"}`. A configuration error gives exit 1 with its code. Other errors give exit 1 `runtime_command_failed`.
  - `run` stops on SIGTERM or SIGINT, finishes in-flight tasks, prints `{"status": "stopped"}` and exits 0.
- **Docs:**
  - The `[runtime]` table and the readiness projection.
  - Task eligibility, the retryable set, backoff and the gap "task-built knowledge runs (dataset_id NULL) are not reconciled by reconcile-knowledge".
  - Runtime polling and volume, the runtime ERD and the module table.
  - The operator section 2.4 with launchd and systemd definitions.
  - Earlier "no continuous runtime" and "no daemon" sentences are reworded.

## Tests

- 234 new tests in 10 files. Each of R1–R68 has at least one test.
- **Real-process tests:** two `smi-runtime run` processes with a kill at the `completion` boundary (R44); SIGTERM during execution (R45); a kill after dispatch before the response checkpoint (R62); the documented service command started and stopped (R46).
- **Checks:** `ruff` passed. `tools/check_docs.py` passed.
- **Guard against `1c48ead`:** 8 `PROTECTED_CHANGE` lines and no other diagnostic.
- **Record `S09-r1`:** at `2ae4954`, run `implementor-20261124192856-59774`: valid, exit 1, CHECK_FAILED, stages not run.
- **Full managed pytest run:** run `implementor-20261124192912-60228` at `2ae4954`: 4332 passed, 0 failed, 0 errors, 0 skipped.
