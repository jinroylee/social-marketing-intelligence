# S09 contract

Lane: full — size L; migration, automation authority and protected AGENTS.md files.

Status: plan-gate decisions applied (`.scratch/pilot-roadmap/answers/S09-ans-gate-decisions.md`, cards S09-L and S09-Q1 to S09-Q11, each option (a)). Gap-examination decisions: `.scratch/pilot-roadmap/answers/S09-r0-ans-decisions.md` (S09-G-Q1 to S09-G-Q3, each option (a)). Binding constraints 1–15: `.scratch/pilot-roadmap/reviews/S09-constraints.md`. Source spec: `implementation-roadmap/specs/09-local-runtime.md`, cited below as "S09 §<section>".

## Objective

The local pilot advances due discovery, executes admitted tasks and monitors topics without manual per-task commands. A supervised local process and a finite tick CLI use PostgreSQL as the durable work source. Each tick has configured task, time and concurrency budgets, fair ordering and not-before handling. One bounded lifecycle-maintenance component calls the existing expire, reconcile and reconcile-knowledge operations on a configured cadence, with a per-tick bound, and reports in health(). (S09 §User outcome; §Scope and non-goals.)

## Definitions used by this contract

- **Runtime automation**: the actor `ActorContext(workspace_id=local.workspace_id, actor_id=runtime.automation_id, kind='automation')`.
- **Component**: one of the closed names `schedule`, `tasks`, `polling`, `volume`, `maintenance`.
- **Instance**: one started runtime process. It has a UUID, one database session and one session advisory lock `runtime-instance:<workspace>:<instance UUID>`.
- **Interval**: the existing `defaults.runtime_interval_seconds`.
- **Retryable waiting code**: a code in the closed set W = `smi_ingestion.codes.PROVIDER_PENDING`, `provider_retry_not_due`, `live_discovery_disabled`, `live_operation_authorization_required`, `live_source_use_authorization_required`, `live_discovery_credentials_required`, `source_policy_disallows_discovery`, `live_discovery_cost_configuration_required`, `scheduled_daily_new_post_allowance_exhausted`, and every `smi_costs.codes` refusal reason that the worker records with `resumable: true`. `provider_operation_ambiguous` is not in W.
- **Standard configuration** for rows: a valid S02 file plus
  - `[runtime]`: `automation_id = "local-runtime"`, `components = ["schedule", "tasks", "polling", "volume", "maintenance"]`, `restart_policy = "on-failure"`, `max_backoff_seconds = 600`
  - `[runtime.tick]`: `max_tasks = 3`, `max_polls = 2`, `max_concurrency = 2`, `max_seconds = 30`
  - `[runtime.maintenance]`: `cadence_seconds = 3600`, `max_items = 10`
  - `defaults.runtime_interval_seconds = 60`, a simulated `brightdata_keyword` route, and an `x_recent` route in `provider` mode with a simulated HTTP transport at the trusted test seam.

## Acceptance criteria

1. **AC1 — Runtime configuration.** The pilot TOML accepts an optional `[runtime]` table. Its keys are exactly:
   - `automation_id`: text, under the S02 text rule.
   - `components`: a non-empty array of distinct component names.
   - `restart_policy`: `"on-failure"`, `"always"` or `"never"`.
   - `max_backoff_seconds`: an integer, 60–86400.
   - `[runtime.tick]`, with integers `max_tasks` 1–100, `max_polls` 1–50, `max_concurrency` 1–8 and `max_seconds` 1–3600.
   - `[runtime.maintenance]`, with integers `cadence_seconds` 60–86400 and `max_items` 1–10000.

   Every key is required and has no default.
   - `[runtime.maintenance]` is required when `maintenance` is in `components`, and is rejected when it is not.
   - A missing or wrong-typed integer gives `ConfigurationError('invalid_bound', '<dotted key>')`. A bad text gives `invalid_text`. An unknown key gives `unknown_key`. Unparseable TOML gives `configuration_unreadable`.
   - A bad component list gives `invalid_runtime_components`. A component name outside the closed list gives `runtime_component_uninstalled`. An `automation_id` equal to `local.actor_id`, `review.schedule_operator` or `review.monitoring_operator` gives `invalid_runtime_actor`.

   The runtime table enters the effective configuration digest. [S09 §Configuration or actual-evidence prerequisites; §Invariants and authorization.]
2. **AC2 — Blocked, not assumed.** Without `[runtime]`, `smi-runtime tick` and `smi-runtime run` exit 1 and print `{"status": "blocked", "code": "runtime_unconfigured"}`. They open no database connection and write nothing. Readiness `runtime` is `{"installed": true, "state": "blocked", "missing_prerequisites": ["runtime"]}`. With `[runtime]`, readiness `runtime` is `{"installed": true, "state": "configured", "automation_id": ..., "components": [...], "restart_policy": ...}`. This state claims no live readiness: route states stay as S02 reports them. [S09 §Configuration prerequisites; FR OFR-E03; PROP-29.]
3. **AC3 — Composition and authority.** `compose` constructs the runtime owners with the runtime automation in all of these:
   - `TaskAuthority.schedule_automations`
   - `RecentPolling(workers=...)`, beside the existing worker
   - the volume owner's automation set

   No other automation ID gains schedule, polling or detection authority. Human actors keep their installed authority. `ScheduledDiscovery.configure`, `RecentPolling.activate` and `deactivate` stay human-only. The runtime never converts a task origin, broadens a saved scope, or reads actor, origin, route or approval from stored payloads. [S09 §Invariants and authorization; §Owners.]
4. **AC4 — runnable.** `AcquisitionTasks.runnable(actor, cursor, limit)`:
   - **Actor:** it first applies the installed workspace check: an actor of another workspace gets `EvidenceError('workspace_access_denied')`, and no task ID or count is returned. It then requires an automation actor in the configured runtime set, else `EvidenceError('runtime_actor_required')`. `limit` is 1–100, else `invalid_runnable_limit`.
   - **Returns:** `{"tasks": [{"task_id", "disposition"}], "cursor": str | null, "next_not_before": ISO-8601 UTC | null}`. Tasks are in `(submitted_at, id)` order, strictly after `cursor`.
   - **Cursor:** it encodes both `submitted_at` and `id`. Tasks with equal `submitted_at` are ordered by `id`, and following the cursors returns each eligible task exactly once.
   - **Page:** `limit` counts eligible tasks only. Excluded tasks never fill the page or hide a later eligible task.
   - **Dispositions:**
     - `start`: status `queued`.
     - `resume`: a nonterminal, non-waiting task that no live session holds.
     - `resume_wait`: status `waiting`; `progress.resumable` is JSON `true`; the waiting code is in W; and `progress.retry_not_before` is absent or a timezone-aware ISO-8601 instant at or before the trusted clock.
   - **Waiting code:** `progress.code` when that key is present, otherwise `progress.reason`. It must be a JSON string. When both keys are present with different values, or the waiting code is not a string, the task has reason `runtime_wait_unrecognized`. When `progress` is not a JSON object, the task has reason `runtime_wait_unreadable`.
   - **Never returned:** a task with an outcome (terminal), a task that a live session holds, a waiting task whose code is `provider_operation_ambiguous` or outside W, a task whose `resumable` is not JSON `true`, a task whose `progress` is not a JSON object, and a task whose `retry_not_before` is unreadable.
   - **`next_not_before`:** the earliest future readable `retry_not_before` among excluded waiting tasks.
   - **Reads only:** it does not change `recovery_count`. [S09 §Owners; §Failure and recovery.]
5. **AC5 — Tick.** `LocalRuntime.tick(actor, TickBounds)` first applies the installed workspace check (`workspace_access_denied`, with no work done). It then requires the runtime automation, else `runtime_actor_required`.
   - **Order:** it runs the enabled components in the fixed order `schedule`, `tasks`, `polling`, `volume`, `maintenance`. The `tasks` component submits its task executions to the pool and does not wait for them.
   - **Item calls and component calls:** an item call is one `run_one` (tasks), one `QuantitativeAlerts.detect` (volume) or one stage call (maintenance). A component call is `ScheduledDiscovery.tick` (schedule), `runnable` (tasks), each `run_due` (polling), the volume candidate read (volume) and the lock and record writes (maintenance). An exception from a component call sets the component state by AC7. An exception from an item call counts that item as `failed`. A maintenance stage exception is a component exception.
   - **Returns:** exactly the keys `attempted`, `busy`, `waiting`, `failed`, `next_due` and `components`. `components` maps each configured component to `{"state", "attempted", "busy", "waiting", "failed", "reason", "next_due"}`. The top-level counts are the sums.
   - **Counts per component:**
     - `schedule`: `attempted` is the number of created occurrences. `busy`, `waiting` and `failed` are 0.
     - `polling`: the runtime collects recent-X windows only through `RecentPolling.run_due`. When a live gate is absent, `run_due` returns `waiting` with the installed gate reason and collects nothing. Each `run_due` result is counted by status. `collected` and `duplicate` count as attempted, `busy` as busy, and `waiting`, `uncertain` and `discarded` as waiting. `ownership_lost` and a raised exception count as failed. `not_due` ends the polling loop without a count. There are at most `max_polls` calls.
     - `tasks`: each started `run_one` counts as attempted. A result whose `execution.state` is `running` under another session counts as busy. A waiting result counts as waiting. Outcome `failure` or a raised exception counts as failed. A task still executing from an earlier tick counts as busy.
     - `volume`: each `detect` call that returns an assessment (new or reopened) counts as attempted. A candidate window not reached before `max_seconds`, and a window collected in this tick that has no baseline, each count as waiting. A `detect` call that raises counts as failed. That window is not called again in this instance. `busy` is 0.
     - `maintenance`: a run that executes all three stages counts `attempted = 1`. A run that does not get the AC9 lock counts `busy = 1`. A run in which a stage raises counts `failed = 1`. A tick in which maintenance is not due counts 0 in all four.
   - **Component state** after the component's turn, in this precedence:
     1. `blocked`, with the `EvidenceError` code, when a component call raised `EvidenceError`.
     2. `failing`, with reason `runtime_component_failed`, when a component call raised `psycopg.OperationalError` or `OSError`.
     3. `busy`, when `busy > 0` and `attempted = 0`. The reason is `runtime_maintenance_busy` for maintenance and `null` otherwise.
     4. `waiting`, when `waiting > 0` and `attempted = 0`. The reason is the first waiting result's reason in this tick: the `run_due` reason, the task waiting code, or `volume_baseline_unavailable`.
     5. `healthy`, with reason `null` (or the code of the first failed item, when `failed > 0`).

     A component that is not in `components` is `disabled`. A component that has not had a turn is `never_run`.
   - **`next_due`:** the earliest of the next interval, `next_not_before`, the next maintenance cadence, the next activation `next_window_end`, and the schedule's next `daily_at` instant. [S09 §Owners; S09-A01.]
6. **AC6 — Budgets and fairness.** For each tick:
   - It starts at most `max_tasks` `run_one` calls, with at most `max_concurrency` executing at once. Task executions run in a bounded worker pool, and the polling and schedule components do not wait for them.
   - At its turn, the `tasks` component starts as many `runnable` tasks as there are free slots, up to `max_tasks`. When a slot frees before `max_seconds`, the next runnable task starts, still up to `max_tasks` for the tick. No task waits in a pool queue.
   - It starts no new `run_one`, `run_due` or `detect` call after `max_seconds` of trusted monotonic time. Task submission comes before polling in each tick, so a slow `run_due` call does not stop task submission in that tick or in later ticks.
   - A task that is still executing occupies one pool slot across ticks. It does not stop polling, schedule ticks or heartbeats.
   - Polling fairness is the installed `run_due` order. [S09 §UI reads; S09-A03.]
7. **AC7 — Retry classification and backoff.** A task with disposition `resume_wait` is resumed at most once per due time. If the resume returns the same waiting code again, that task's next resume in this instance waits interval × 2^(n−1) seconds, capped at `max_backoff_seconds`, where n ≥ 1 is the number of consecutive same-code returns. Backoff state is held in memory per instance. A new instance has no backoff state and resumes each due task at once. A resume of a task that waits on a configuration gate makes no source dispatch while the gate is closed. A component call that raises `psycopg.OperationalError` or `OSError` makes the component `failing`, and its next call waits under the same capped exponential rule. A component call that raises `EvidenceError` makes the component `blocked` with that code, and it is not retried in this instance. The runtime never retries `provider_operation_ambiguous`, an uncertain or dispatched poll occurrence, or terminal work. [S09 §Failure and recovery.]
8. **AC8 — Volume handler.** On each tick, the volume component reads, through public owner reads, the saved windows D that have a baseline B and no volume result for `runtime-volume:<method>:<D>:<B>`.
   - **Baseline:** B is the saved window of the same topic and activation whose end is D's end minus the topic cadence. A window of an earlier activation is never a baseline.
   - **Calls:** in order of D's end, then D's ID, it calls `QuantitativeAlerts.detect(D, B, runtime automation, request_id="runtime-volume:<method>:<D>:<B>")` with the configured method version (v1), and stops at `max_seconds`.
   - **No baseline:** without B, it makes no call. A window collected in this tick without B gives reason `volume_baseline_unavailable`.
   - **Repeats and restarts:** a repeated call reopens the same assessment and creates no second assessment row. A window collected before a process death is handled by a later tick.
   - **Storage:** no runtime table records volume work. [S09 §Owners; §Failure and recovery.]
9. **AC9 — Maintenance.** The `maintenance` component runs when at least `cadence_seconds` have passed since the last successful maintenance run of the workspace.
   - **Lock:** it holds the session advisory try-lock `runtime-maintenance:<workspace>`. Without the lock it is `busy`, with reason `runtime_maintenance_busy`.
   - **Stages,** in this order. Each stage has its own bound of `max_items`, counted in items changed. One run can therefore change up to 3 × `max_items` items.
     1. `EvidenceStore.expire(limit=max_items, workspace_id=...)`: the unit is one expired observation.
     2. `EvidenceStore.reconcile_orphans(limit=max_items)`: the unit is one removed orphan file.
     3. `KnowledgeStore.reconcile(dataset_id, actor, limit=<remaining>)`: the unit is one purged interpretation. The workspace datasets come from `EvidenceSetReader.list_sets`, in dataset ID order. The stage starts at the stored dataset cursor and passes the stage's remaining bound to each call.
        - When a call uses the remaining bound, the run ends and the cursor stays at that dataset. The next run continues there.
        - When the stage reaches the last dataset with bound left, the cursor goes back to the first dataset.
        - A dataset with nothing to purge counts 0 items.
   - **Record:** each run writes one `runtime_maintenance_runs` row with `expired`, `removed_orphan_files`, `purged_interpretations`, `datasets_reconciled` and `remaining`. `remaining` is true when any stage changed exactly `max_items` items.
   - **Scope:** the `limit` and `workspace_id` parameters are optional and keyword-only. Without them, each operation behaves as installed. No new lifecycle rule is added. The existing CLI commands `expire`, `reconcile` and `reconcile-knowledge` pass no limit or workspace filter and give byte-identical output.
   - **Known gap:** task-built knowledge runs (`dataset_id` NULL) are not reconciled by reconcile-knowledge. [S09 §Scope; S09-A05.]
10. **AC10 — Instance, heartbeat and health.**
    - **Start:** the instance inserts one `runtime_instances` row and takes its session lock.
    - **Heartbeat:** it updates `heartbeat_at` at each tick and at most every interval while a pool task executes. A tick that ends with zero `failed` updates `last_successful_tick_at`.
    - **Stop:** a clean stop (SIGTERM, SIGINT or the end of the finite tick) waits for in-flight tasks, sets `stopped_at`, releases the lock and exits 0.
    - **`LocalRuntime.health(actor)`:** it requires an actor of the workspace (`workspace_access_denied` otherwise) and returns exactly `{"instances": [...], "maintenance": {...}, "next_due"}`.
      - **`instances`:** every running instance, then the newest non-running instances, up to 20 in total. Each is ordered by `started_at` descending, then ID.
      - **Each instance:** `{"instance_id", "automation_id", "configuration_digest", "state", "started_at", "heartbeat_at", "last_tick_at", "last_successful_tick_at", "stopped_at", "next_due", "components"}`. `components` has all five names, each `{"enabled", "state", "last_attempt_at", "last_success_at", "reason", "next_due"}`. The values come from that instance's own configuration and last turns. The instance `next_due` is the earliest `next_due` of its enabled components.
      - **`maintenance`:** the latest run counts and `remaining`.
      - **`next_due`:** the earliest `next_due` of all running instances, or `null` when no instance is running. No component map merges instances.
      - Instance `state` is `running` when its lock is held and `heartbeat_at` is within 3 × interval of the trusted clock. It is `stopped` when `stopped_at` is set. Otherwise it is `stale`.
      - Component `state` is one of `never_run`, `healthy`, `waiting`, `busy`, `failing`, `blocked` or `disabled` (AC5).
    - **Source-free:** health writes nothing and reads no source text, credential or payload. [S09 §Data migration; §UI reads; §Failure and recovery.]
11. **AC11 — Multi-runtime safety.** Two instances with the same configuration run at the same time with at most one effect per identity:
    - task execution uses the installed per-task session lock;
    - schedule ticks use the installed transaction lock;
    - polling uses the installed per-topic session lock;
    - maintenance uses the AC9 lock.

    - **Death after the observation commit:** that produces exactly one observation and one cost receipt for the identity, and the other instance completes the task after the session is released.
    - **Death after the dispatch commit but before any response observation or checkpoint commits:** the other instance resumes the task once. The task becomes `waiting` with reason `cost_operation_in_flight_or_uncertain` and `resumable: false`. No observation is saved. It is never in `runnable` again, and independent tasks still complete.
    - **No reissue:** no paid request is reissued in either case. [S09 §Invariants; §Failure and recovery; S09-A02.]
12. **AC12 — Restart, pause and configuration change.**
    - **Configuration:** a runtime reads the configuration once at start. A changed file takes effect only in a new instance, and the instance records the new configuration digest.
    - **Restart:** after restart, queued and recoverable tasks continue with their saved scope, accounting day and activation.
    - **Topic pause:** deactivating a topic stops its future poll occurrences.
    - **Schedule pause:** a schedule saved with zero keywords creates no new occurrences. Tasks already admitted still execute.
    - **Catch-up:** none beyond the installed current-day rule: `missed_days_not_replayed` is reported and earlier days create no occurrences.
    - **Review server:** stopping or restarting `smi-review` does not stop the runtime. [S09 §UI reads; §Failure and recovery; S09-A04.]
13. **AC13 — CLI and packaging.**
    - **Entry point:** `[project.scripts]` adds `smi-runtime = "smi_runtime.cli:main"`, with subcommands `run`, `tick` and `health`. Each requires `--config` and accepts the S02 `--dsn`/`--schema` overrides.
    - **Commands:**
      - `tick` runs one tick, waits for the tasks it started, stops cleanly and prints the AC5 result as JSON with exit 0.
      - `run` loops a tick every interval until a signal.
      - `health` prints AC10 health with exit 0.
    - **Errors:** invalid arguments, including abbreviated flags and abbreviated subcommands, give exit 2 and `{"status": "failed", "code": "invalid_arguments"}` before any file or database access. An unexpected error gives exit 1 and `{"status": "failed", "code": "runtime_command_failed"}` with no raw exception text.
    - **Service definition:** `docs/user-guide.md` gives one launchd and one systemd service definition. They run `uv run --locked smi-runtime run --config <path>`, and their restart settings correspond to each `restart_policy` value. A test checks that the command in each definition equals the tested command. [S09 §Scope; §Data migration.]
14. **AC14 — Schema.**
    - `src/smi_runtime/schema.sql` adds `runtime_instances`, `runtime_component_states` and `runtime_maintenance_runs`, with `CREATE TABLE IF NOT EXISTS`.
    - The tables use typed columns and no JSON columns. They store no source text, credential, DSN or payload.
    - `smi-ingest migrate` installs them additively. `docs/data-model.md` lists each table. Owner work and lock tables are unchanged. [S09 §Data migration.]
15. **AC15 — Codes.** `src/smi_runtime/codes.py` is the single registry of runtime reason and state strings. Emitters and consumers import its constants. A stored state or reason that is not in the registry reads as `unrecognized` with reason `runtime_reason_unrecognized`, and does not raise. [S09 §Owners.]
16. **AC16 — Documentation.**
    - **New files:** `src/smi_runtime/AGENTS.md`, with a sibling relative `CLAUDE.md` symlink.
    - **Updated docs:**
      - `docs/tasks.md`: runnable, the dispositions, W and the backoff. It also records the gap "task-built knowledge runs (dataset_id NULL) are not reconciled by reconcile-knowledge".
      - `docs/monitoring.md`: runtime polling and the volume handler.
      - `docs/architecture.md`: the module and its dependencies.
      - `docs/development.md`: the `[runtime]` table, its bounds and the readiness `runtime` projection. It states that each maintenance stage has its own `max_items` bound, counted in items changed, and that one run can change up to 3 × `max_items` items. This replaces "Continuous runtime is not installed" and "kept for S09".
      - `docs/user-guide.md`: start, stop, health and the service definitions.
      - `docs/data-model.md`: the runtime tables.
    - **AGENTS.md:** the tasks, schedules, polling, alerts, ingestion and configuration AGENTS.md files state the new automation authority and the limit parameters. [S09 §Data migration and documentation.]
17. **AC17 — Verification.** Public operations are verified with real PostgreSQL and simulated external I/O. A02 uses real `smi-runtime` subprocesses and a real process kill. No live provider call is made, and no live readiness is claimed. Existing tests pass unmodified. The final implementation report records the gap "task-built knowledge runs (dataset_id NULL) are not reconciled by reconcile-knowledge". [S09 §Completion evidence.]

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R1 | C2.1 explicit filter + derived scope | 5 queued tasks T1–T5 (submitted in order); `runnable(limit=2, cursor=<after T2>)` | `tasks` = T3, T4 with `start`; `cursor` after T4; T1, T2 never returned | AC4 |
| R2 | C2.1 | Explicit `components = ["tasks"]` with an active due topic and a due schedule | `run_due` and `ScheduledDiscovery.tick` are not called; `components` has only `tasks` | AC5 |
| R3 | C2.2 cap + window | 5 eligible tasks, `max_tasks = 3` | tick 1 `tasks.attempted = 3` (T1–T3); tick 2 attempts T4, T5 | AC6 |
| R4 | C2.2 | `max_tasks = 3`, `max_concurrency = 2`, each task held at `on_execution` | at most 2 executions at once; the third starts after one ends | AC6 |
| R5 | C2.2 | `max_polls = 2`, 3 due topics | 2 `run_due` calls; the third topic is polled in the next tick (installed order) | AC5, AC6 |
| R6 | C2.3 metamorphic | Same database state; components with and without `volume` | `schedule`, `polling` and `tasks` counts are equal in both runs | AC5 |
| R7 | C2.3 | Same eligible tasks, plus one `provider_operation_ambiguous` task | the counts of the other tasks are unchanged; zero `run_one` calls for the ambiguous task | AC4, AC6 |
| R8 | C2.4 bound exceeded | `max_tasks = 101`; `max_tasks = 0`; `max_concurrency = 9` | `invalid_bound` with `runtime.tick.max_tasks` (both); `runtime.tick.max_concurrency` | AC1 |
| R9 | C2.4 | `max_seconds = 1`, `max_concurrency = 1`, 3 queued tasks; the first task's collector sleeps 5 s; the controlled monotonic clock passes 1 s before the polling turn; 2 due topics | tick 1: `tasks.attempted = 1` and no `run_due` call; tick 2 (the task still executing): `tasks.busy = 1` and the `run_due` calls are made | AC6 |
| R10 | C2.4 | `runnable(limit=0)`; `runnable(limit=101)` | `invalid_runnable_limit` | AC4 |
| R11 | C2.5 partial configuration | `maintenance` in `components` without `[runtime.maintenance]`; `[runtime.maintenance]` without `maintenance` | `invalid_runtime_components` (both) | AC1 |
| R12 | C2.5 | `[runtime]` without `[runtime.tick]` | `invalid_table` with `runtime.tick` | AC1 |
| R13 | C2.2 | Maintenance `max_items = 2`; 5 expired observations; no orphan file; no withdrawn dataset | runs 1–3 expire 2, 2, 1; `remaining` true, true, false | AC9 |
| R14 | C2.6 literal vs derived | Waiting `provider_pending` task with `retry_not_before` = clock + 300 s | not in `tasks`; `next_not_before` = that instant; at clock + 300 s, disposition `resume_wait` | AC4, AC5 |
| R15 | C2.6 | Runtime absent for all of day D; first tick on D+1 after `daily_at` | only D+1 occurrences; `missed_days_not_replayed = 1`; no D occurrence | AC12 |
| R16 | C3.2 abbreviated flags | `smi-runtime tick --conf f.toml`; `smi-runtime ti --config f.toml` | exit 2, `{"status": "failed", "code": "invalid_arguments"}`; no database connection | AC13 |
| R17 | C3.5 | `[runtime.tick]` with `max_task = 3` (unknown key) | `unknown_key` with `runtime.tick` | AC1 |
| R18 | C3.5 | The `automation_id` key appears twice in `[runtime]` | `configuration_unreadable` | AC1 |
| R19 | C3.5 | `components = []`; `["tasks", "tasks"]`; `["tasks", 1]`; `["delivery"]`; `["Tasks"]` | `invalid_runtime_components` ×3; `runtime_component_uninstalled` ×2 | AC1 |
| R20 | C3.5 wrong type | `max_seconds = "60"`; `max_seconds = true`; `max_seconds = 1.5` | `invalid_bound` with `runtime.tick.max_seconds` (all three) | AC1 |
| R21 | C3.3 large integers | `max_tasks` = an integer of 5000 digits; `max_tasks = 9223372036854775808` | `configuration_unreadable`; `invalid_bound` | AC1 |
| R22 | C3.1 deep nesting | `[runtime.tick]` holding an inline table nested 10,000 levels deep | `configuration_unreadable` (the S02 bounded parser diagnostic); no traceback | AC1 |
| R23 | C3.5 | `automation_id` = `local.actor_id`; = `review.schedule_operator`; = `"  "` | `invalid_runtime_actor` ×2; `invalid_text` | AC1, AC3 |
| R24 | C3.7 stored JSON | Waiting task with `progress.retry_not_before` set by SQL to each of: `"9999-12-31T23:59:59-05:00"`, `"0001-01-01T00:00:00+05:00"`, an integer of 5000 digits (both signs), `10**400`, `1e400`, `true`, nesting depth 10,000; control: `"2026-01-01T00:00:00+00:00"` and an integer of exactly 4300 digits | the read returns without raising; each tampered task is not in `tasks` and is not counted in `next_not_before`; tick component `tasks` reason `runtime_wait_unreadable`; the past-ISO control is `resume_wait`; the 4300-digit control is excluded as unreadable | AC4 |
| R25 | C3.7 | `progress.resumable` set to `"true"`, `1`, `null` or absent; control `true` | excluded ×4; control `resume_wait` | AC4 |
| R26 | C3.7 | `progress.code` set to `"provider_pending "`, `"PROVIDER_PENDING"`, `5`, or nesting depth 5,000 | excluded; reason `runtime_wait_unrecognized` | AC4 |
| R27 | C3.9 near-miss predicate | Waiting `provider_operation_ambiguous` with `resumable: true` (tampered); control `provider_pending` | excluded; control `resume_wait` | AC4, AC7 |
| R28 | C3.6 large input | 10,000 queued tasks; `runnable(limit=100)` | 100 tasks and a cursor; one query; tick attempts ≤ `max_tasks` | AC4 |
| R29 | C3.7 | `runtime_component_states.state` set by SQL to `"exploded"`; `reason` to `"x"` | `health()` returns; that component of that instance is `unrecognized` with reason `runtime_reason_unrecognized` | AC10, AC15 |
| R30 | C4.1 | Each changed public behaviour (AC1–AC13) | the named document from AC16 states it in the new text; review reads each changed sentence | AC16 |
| R31 | C4.2 | Bounds, component names, dispositions, instance and component states, W | `docs/development.md` and `docs/tasks.md` show the same values as `settings.py` and `codes.py` (docs freshness check) | AC16 |
| R32 | C4.3 | `docs/development.md` sentence "Continuous runtime is not installed"; readiness `runtime` example | the sentence is removed; the example shows the AC2 shapes | AC2, AC16 |
| R33 | C5.1 | Each new runtime code and state | registry constants only; every emitter (tick, health, CLI) and consumer (readiness, CLI, docs) uses them; a registry test lists them | AC15 |
| R34 | C5.2 unknown code | A component `reason` stored by SQL as a registry code vs as `"retry_later"` (not in the registry) | unknown → `unrecognized` / `runtime_reason_unrecognized`, not dropped | AC15 |
| R35 | C5.1 | Waiting codes in W come from three owners (ingestion, keyword adapter, costs) | W is built from those owners' registry constants; a new owner code is not in W until it is added by name | AC4, AC7 |
| R36 | C6.1 caller | `readiness()` before and after | before `{"installed": false, "reason": "continuous_runtime_uninstalled"}`; after the AC2 shapes; route sections unchanged | AC2 |
| R37 | C6.1 | Human schedule operator `POST /schedules/tick`; automation `local-other` calls `ScheduledDiscovery.tick` | unchanged; `schedule_tick_authority_required` | AC3 |
| R38 | C6.1 | `smi-ingest run-x-due --once` with the existing worker | unchanged result and authority | AC3 |
| R39 | C6.1 | `smi-ingest expire`, `reconcile`, `reconcile-knowledge <id>` on the same state as before | byte-identical JSON output and effects | AC9 |
| R40 | C6.2 no writes on read | `health()`, `smi-runtime health`, `smi-runtime --help`, `import smi_runtime`, readiness | zero rows written; no directory created (the evidence directory does not appear) | AC10, AC13 |
| R41 | C6.3 refusal | `smi-runtime tick` with `runtime_unconfigured`, with an invalid argument plus an unreachable DSN | exit 1 / exit 2 (`invalid_arguments`); zero runtime rows; no evidence directory; no migration | AC2, AC13 |
| R42 | C6.1 | A gate-waiting task (`live_discovery_disabled`) over 10 ticks of 60 s, `max_backoff_seconds = 600` | `run_one` at ticks 0, 1, 3, 7; `recovery_count` = 4 (resume times 0, 60, 180, 420 s); zero provider requests; after a restart at 480 s, the new instance resumes it at once | AC7 |
| R43 | C7.1 | `uv run --locked smi-runtime tick --config f.toml` from the control checkout, with a foreign `VIRTUAL_ENV` and a foreign `bin` first on PATH | the project interpreter runs; exit 0; AC5 JSON | AC13 |
| R44 | C7.5 real launch | Two real `smi-runtime run` subprocesses; SIGKILL one inside the task `before_commit` effect boundary (trusted test seam) | 1 observation and 1 cost receipt; the other instance completes the task; the killed instance reads `stale`; its lock is absent from `pg_locks` | AC10, AC11 |
| R45 | C7.5 | SIGTERM to `smi-runtime run` while a task executes | the task finishes; `stopped_at` is set; exit 0; health `stopped` | AC10 |
| R46 | C7.3 | The documented service definitions | the `ProgramArguments` / `ExecStart` argv in `docs/user-guide.md` equals the argv that a test runs; the restart keys map to each `restart_policy` value | AC13 |
| R47 | S09-A01 | Standard configuration; one due keyword (simulated route); one active topic with a due window (simulated HTTP, Q1); 3 ticks | the task reaches `completed` with outcome `usable_update` via `AcquisitionTasks.read`; `execution_actor` = `local-runtime`; the topic window is collected via `RecentPolling.read` and `read_window`; health `healthy` | AC5, AC8 |
| R48 | S09-A03 | A slow source task (5 s collector) plus a `provider_operation_ambiguous` task, a due topic and a second queued task | the second task completes, the poll collects and the heartbeat advances within `max_seconds`; the ambiguous task stays `waiting` with zero resumes | AC6, AC7 |
| R49 | S09-A04 | Restart with changed `max_tasks`; deactivate a topic; save the schedule with zero keywords; a poll occurrence left `dispatched` | the new digest is recorded; the queued scheduled task keeps its `accounting_day` and scope and completes; no new poll occurrence for the paused topic; no new schedule occurrence; the dispatched occurrence becomes `uncertain` with no HTTP request | AC12, AC7 |
| R50 | S09-A05 | One observation past `expires_at` with a payload file; one dataset whose source policy is withdrawn with 1 interpretation | one maintenance run: the payload file is removed and the observation purged; `purged_interpretations = 1`; health `maintenance` shows the counts and `remaining: false` | AC9, AC10 |
| R51 | C2.2 | Maintenance `cadence_seconds = 3600`; a second tick 60 s later; two instances in the same tick | second tick: `maintenance` not run (`next_due` = +3600 s); two instances: one runs, the other `busy` with `runtime_maintenance_busy` | AC9, AC11 |
| R52 | C2.1 | A failed task; a `completed` task; an `uncertain` poll occurrence | never in `runnable`; never redispatched | AC4, AC7 |
| R53 | C2.4 | Component `polling` raises `psycopg.OperationalError` three times | `failing`; next calls at +60, +120, +240 s; `tasks` component keeps running each tick | AC7 |
| R54 | C2.4 | Component `polling` raises `EvidenceError('monitoring_poll_worker_required')` | `blocked` with that reason; not called again in this instance | AC7 |
| R55 | C2.1 | Volume: collected window D with baseline B; repeated tick; D without B | one assessment with request ID `runtime-volume:distinct-post-volume-v1:<D>:<B>`; the repeat reopens it; without B, no call and `volume_baseline_unavailable` | AC8 |
| R56 | C2.1 | `tick` and `health` called by the human `local.actor_id` | `runtime_actor_required` for `tick`; `health` returns | AC5, AC10 |
| R57 | C6.1 | Standard configuration with `x_recent.mode = "simulated"`; one active topic with a due window | `polling` state `waiting` with the installed gate reason `live_x_disabled`; no window is saved; no HTTP request | AC5 |
| R58 | C2.1 (G1) | Runtime and tasks in workspace A; `runnable` and `tick` called with `ActorContext("B", "local-runtime", "automation")` | `EvidenceError('workspace_access_denied')` for both; no task ID, count or cursor returned; no `run_one`, `run_due` or schedule tick | AC4, AC5 |
| R59 | C2.2 (G2) | In submission order: T1 held by another live session; T2 waiting `provider_operation_ambiguous`; T3 waiting with `retry_not_before` = clock + 1 day; T4 queued; `runnable(limit=2)`; then 3 ticks | `tasks` = [T4 `start`]; `next_not_before` = T3's instant; T4 is executed in the first tick; T1, T2, T3 are not resumed and their rows are unchanged | AC4, AC6 |
| R60 | C2.2 (G3) | Queued tasks A < B < C (by ID) with equal `submitted_at`; `runnable(limit=1)` followed by each returned cursor | A, then B, then C, each exactly once; the fourth call returns `tasks: []` and `cursor: null` | AC4 |
| R61 | C2.2 (G4) | `max_seconds = 1`, `max_polls = 1`; one fast queued task; every due topic's simulated HTTP takes 5 s; 3 ticks | the fast task is submitted in tick 1 and completes; each tick makes exactly 1 `run_due` call; the heartbeat advances every tick | AC5, AC6 |
| R62 | C7.5 (G5) | Provider-mode keyword task with simulated HTTP; SIGKILL its `smi-runtime run` after the dispatch commit and the provider response, before any response observation or checkpoint commits; start a second instance with one more queued task | 1 dispatch for the identity (no second HTTP request); 0 observations; the task is `waiting` with reason `cost_operation_in_flight_or_uncertain` and `resumable: false`; it is never in `runnable` again; the other queued task completes | AC7, AC11 |
| R63 | C2.2 (G6) | `max_items = 2`; 2 new expired observations before each run; 1 old orphan file; 1 withdrawn-source dataset with 1 interpretation; 2 runs | each run: `expired = 2`; run 1: `removed_orphan_files = 1`, `purged_interpretations = 1`; run 2: both 0; `remaining` true in both runs (the expiry stage changed 2) | AC9 |
| R64 | C2.2 (G6) | `max_items = 2`; datasets D1 < D2; D1 has 3 purgeable interpretations, D2 has 1; no expiry or orphan work; 2 runs | run 1: `purged_interpretations = 2` (D1), `remaining: true`, cursor at D1; run 2: `purged_interpretations = 2` (1 from D1, 1 from D2), cursor back to D1 | AC9 |
| R65 | C7.5 (G7) | Baseline B exists; window D is collected; the process is killed after polling commits D and advances `next_window_end`, before the volume component runs; restart with `volume` enabled | no second HTTP request for D; the first tick after restart makes one `detect(D, B)` call with request ID `runtime-volume:distinct-post-volume-v1:<D>:<B>`; a further tick makes no new assessment | AC8 |
| R66 | C2.1 (G8) | Collect B; deactivate the topic; reactivate the unchanged topic so D's end is one cadence after B; collect D | no `detect` call; volume `waiting` with reason `volume_baseline_unavailable`; D keeps its new activation | AC8 |
| R67 | C3.7 (G9) | A waiting task with `progress` set by SQL to `[]`; another with `null`; another with `{"resumable": true, "reason": <5000-digit integer>}` and no `code`; another with `{"resumable": true, "code": "provider_pending", "reason": "live_discovery_disabled"}`; one valid queued task | the read returns without raising; the first two have reason `runtime_wait_unreadable`, the last two `runtime_wait_unrecognized`; none is in `tasks` or resumed; the queued task is `start`, runs, and its progress is written normally | AC4 |
| R68 | new (G10) | Instance A running with `components = ["tasks"]`; newer instance B running with `components = ["polling"]`; both locks and heartbeats valid; A's next due 10:05, B's next due 10:02 | `instances` lists B then A, each `running` with its own components (A: `tasks` enabled, `polling` `disabled`; B: the reverse); top-level `next_due` = 10:02; no merged component map | AC10 |

- **C1 not applicable:** the runtime does not match, normalize or index human text.
- **C3.4 not applicable:** the runtime adds no file path input; S02 path rules are unchanged.
- **C3.8 not applicable:** the runtime reads no other language.
- **C5.3 not applicable:** no test helper or second check reads a runtime grammar.
- **C7.2 not applicable:** the runtime exports no environment variable to children.
- **C7.4 not applicable:** no framed runner reads runtime output.
- **C7.6 not applicable:** the runtime needs no untracked tool dependency.

## Interfaces touched

- **New module `src/smi_runtime/`:**
  - `LocalRuntime` (`tick`, `health`), `TickBounds` and the components
  - `codes.py`, `cli.py`, `schema.sql`, `AGENTS.md` and its `CLAUDE.md` symlink
- **`smi_tasks`:**
  - `AcquisitionTasks.runnable`
  - `TaskAuthority.schedule_automations` composition
- **`smi_monitoring`:**
  - the `RecentPolling` workers set
  - the `QuantitativeAlerts` automation authority
- **Maintenance operations:**
  - `smi_ingestion.EvidenceStore.expire(limit=, workspace_id=)` and `reconcile_orphans(limit=)`
  - `smi_knowledge.KnowledgeStore.reconcile(..., limit=)`
- **`smi_review.configuration`:**
  - `[runtime]` settings and the digest
  - composition
  - the readiness `runtime` projection
- **CLI and packaging:** `pyproject.toml` `[project.scripts]` adds `smi-runtime`; `smi-ingest migrate` installs the runtime schema.
- **Tables:** `runtime_instances`, `runtime_component_states`, `runtime_maintenance_runs`.
- **Docs:** as in AC16.
- **No `/api/v1` route is added or changed.**

## Out of scope

- Notification delivery and inbox reconciliation (S29).
- The health screen (S16).
- Metric methods other than volume v1.
- Controversy or semantic detection by the runtime.
- Live-provider enablement and live acceptance.
- A broker, workflow engine or microservice.
- Leases or takeover of a paused but connected session.
- A schedule pause flag (pause is the installed zero-keyword configuration).
- Changes to owner lock or work tables.
- New lifecycle rules.
- Reconciliation of task-built knowledge runs (`dataset_id` NULL). Follow-up ticket: "Reconcile task-built knowledge runs (dataset_id NULL) after source withdrawal or expiry", to be filed in the local tracker.

## Risk flags

- **Migration/DDL:** yes. Three new runtime tables.
- **Auth, secrets, credentials or live provider:** yes, authorization. The runtime automation gains schedule-tick, polling-worker and volume-detection authority. There is no change to secrets, credentials or live-provider gates.
- **Public `/api/v1` change:** no.
- **tools/check.py, CI, agent configuration or protected files:** yes, protected files. There is a new `src/smi_runtime/AGENTS.md` and `CLAUDE.md`, and the tasks, schedules, polling, alerts, ingestion and configuration AGENTS.md files are updated. There is no change to `tools/check.py`, CI or the guard.
- **Expected product diff size:** about 1,800–2,600 changed lines including tests. This can be more than 2,000.
