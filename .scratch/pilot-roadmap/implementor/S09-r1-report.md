# S09 round-1 implementation report: continuous local runtime

## Context

- Ticket: `S09-implement` (harness v2.1, steps 6–7), full lane.
- Ticket base: `1c48eadbc34189cbf865c9ba261a7db10a37949e` (contract-final). Code head: `2ae4954ed821dab26e2060f77b5b75a7c19565c3`.
- Inputs:
  - the spec `implementation-roadmap/specs/09-local-runtime.md`;
  - the contract `.scratch/pilot-roadmap/contracts/S09-contract.md` (17 ACs, R1–R68);
  - constraints 1–15 (`reviews/S09-constraints.md`);
  - the gate and r0 decisions (DECISION/RULE lines only).
- Lessons applied:
  - IMPLEM-002: before/after rows for the readiness, CLI, authority and maintenance callers (R36–R39).
  - IMPLEM-003: every evidence run used the managed wrapper.
  - IMPLEM-007: one real run of `uv run --locked smi-ingest migrate` and `smi-runtime tick|health|tic`, plus real `smi-runtime` subprocesses.
  - IMPLEM-008: maintenance against real imported datasets and real expired observations.
  - IMPLEM-010: argument and configuration refusals before any database or file access (R16, R41).
  - IMPLEM-012: process tests use only their own schema's sessions, with finite deadlines.
  - IMPLEM-014 and IMPLEM-016: docs and AGENTS.md are in the same commit set. The old "not installed" and "no daemon" sentences are rescoped (R32).
  - IMPLEM-015: one C3.7 row per stored progress field and shape (R24–R27, R67).
  - IMPLEM-017: the AC table below.
  - IMPLEM-018: no other language is read, and stored JSON is read as PostgreSQL text and JSON types.
  - IMPLEM-011: no second correction arose.

## Commits

| Commit | Content |
|---|---|
| `bc7d744` test(S09): contract rows for the continuous local runtime | All new test files and helpers, before any runtime code. At this commit the 10 test modules fail at collection with `ImportError: cannot import name 'runnable' from 'smi_tasks'` (checked in a temporary worktree at `bc7d744`; `S09-r1-evidence/test-first-collection.log`) |
| `f659d73` feat(S09): owner ports for the continuous runtime | `AcquisitionTasks.runnable`, `TaskAuthority.runtime_automations`, `RecentPolling.collected_windows`/`next_due`, `QuantitativeAlerts(automations=...)`/`requested`, keyword-only bounds for `expire`, `reconcile_orphans` and `KnowledgeStore.reconcile` |
| `cf5bf86` feat(S09): smi_runtime local runtime, runtime schema, smi-runtime CLI and [runtime] configuration | The `src/smi_runtime/` package, the `[runtime]` parsing, readiness, `PilotComposition.runtime()`, the `smi-ingest migrate` call and the `pyproject.toml` script/package |
| `0f1c272` docs(S09): … | docs/architecture, data-model, development, monitoring, tasks, user-guide; the new `src/smi_runtime/AGENTS.md` + `CLAUDE.md` symlink; 6 AGENTS.md updates |
| `1ee0afb` test(S09): the process-test child records its return code instead of exiting | The guard flags `sys.exit` in a tests file as TEST_CHANGE, so the child no longer exits itself |
| `2ae4954` test(S09): R15 a missed runtime day is not replayed | The row test that was missing at the first record |

No test file, helper or fixture that exists at the base was changed. No `tools/` file, `conftest.py` or CI file was changed.

## Files

- **New product files:** `src/smi_runtime/{__init__,__main__,cli,codes,runtime,settings,store}.py`, `src/smi_runtime/schema.sql`, `src/smi_runtime/AGENTS.md`, `src/smi_runtime/CLAUDE.md` (symlink), `src/smi_tasks/runnable.py`.
- **Changed product files:**
  - `src/smi_tasks/{contracts,store}.py`
  - `src/smi_monitoring/polling/store.py`, `src/smi_monitoring/alerts/store.py`
  - `src/smi_ingestion/{evidence,cli}.py`
  - `src/smi_knowledge/store.py`
  - `src/smi_review/configuration/{settings,readiness,composition}.py`
  - `pyproject.toml`
- **AGENTS.md:** tasks, schedules, polling, alerts, ingestion, configuration.
- **Docs:** `docs/{architecture,data-model,development,monitoring,tasks,user-guide}.md`.
- **New tests:** `tests/runtime_support.py`, `tests/runtime_child.py`, `tests/test_runtime_{runnable,tick,monitoring,maintenance,config,health,cli,process,acceptance,docs}.py`. 234 tests in total.
- **Diff from the base:** 1,657 changed lines in src, docs and pyproject; 2,470 test lines; about 4,100 in all. This is more than the 2,000-line risk tier.

## Per-AC evidence

| AC | Tests (file: test) | Rows |
|---|---|---|
| AC1 configuration | config: `test_standard_runtime_table_loads…`, `test_runtime_table_enters_the_configuration_digest`, `test_r8_…`, `test_every_runtime_key_is_required`, `test_r11_…`, `test_r12_…`, `test_r17_…`, `test_r18_…`, `test_r19_…`, `test_r20_…`, `test_r21_…`, `test_r22_…`, `test_r23_…` (+variant), restart-policy tests | R8, R11, R12, R17–R23 |
| AC2 blocked | cli: `test_r41_missing_runtime_table_is_blocked…`, `test_r41_refusals_leave_the_database_unchanged`; config: `test_r36_readiness_runtime_projection`, `test_r36_full_readiness_keeps_routes_and_writes_nothing` | R36, R41 |
| AC3 composition/authority | config: `test_ac3_composed_runtime_grants_only_its_automation`, `test_ac3_unconfigured_runtime_is_refused_at_composition`, `test_r37_…`; monitoring: `test_volume_authority_is_only_the_configured_automation`; acceptance: `test_r38_…` | R37, R38 |
| AC4 runnable | runnable: R1, R10 (+cursor, actor variants), R14, the retryable-reason test, R24 (+4300-digit controls), R25, R26, R27, R28, R52, R58, R59 (+recoverable variant), R60, R67, read-only, R35 | R1, R10, R14, R24–R28, R35, R52, R58–R60, R67 |
| AC5 tick | tick: exact keys, R2, order, R3, R6, R7, R56, R58, not-started, R24 tick reason, state precedence, polling count by status, schedule counts; monitoring: R5, R57 | R2, R3, R5–R7, R24, R56–R58 |
| AC6 budgets/fairness | tick: R3, R4, R9, R61; acceptance: R48; runnable: R59 | R3, R4, R9, R48, R59, R61 |
| AC7 retry/backoff | tick: R42 (+cap variant), R53 (+OSError variant), R54; process: R62; acceptance: R49 | R42, R49, R52–R54, R62 |
| AC8 volume | monitoring: R55, R65, R66, the time-budget test, the owner-refusal test, authority | R55, R65, R66 |
| AC9 maintenance | maintenance: R50, R13, R63, R64 (+zero/wrap variant), R51, local failure, limit validation, limits + workspace filter, R39 | R13, R39, R50, R51, R63, R64 |
| AC10 instance/health | health: start/stop/lock, heartbeat/last tick, failed-tick, stale, R40 (+pre-migration), R29/R34, R68 (+20-limit variant), source-free; process: R44, R45 | R29, R34, R40, R44, R45, R68 |
| AC11 multi-runtime | process: R44, R62; maintenance: R51; runnable: R59 | R44, R51, R62 |
| AC12 restart/pause/config | acceptance: R49, R15; monitoring: R66; tick: R42 restart | R15, R49 |
| AC13 CLI/packaging | cli: R16 (13 argv cases + real process), configuration-error code, sanitized error, R40 help/import and health command, finite tick command, R43; docs: R46 (definitions + real start/SIGTERM) | R16, R40, R41, R43, R46 |
| AC14 schema | health: `test_ac14_schema_has_three_typed_tables_without_json_columns`, `test_ac14_migration_is_additive_and_repeatable`; cli: `test_ac14_smi_ingest_migrate_installs_the_runtime_tables_additively`; `tools/check_docs.py` (ERD coverage) | — |
| AC15 codes | health: R33 (registry, literal scan, unknown component rows), R29/R34 | R29, R33, R34 |
| AC16 docs | docs: R31, R32, `test_ac16_gap_sentence_agents_pair_and_erd`, R30; `tools/check_docs.py` (links, symlinks, freshness) | R30–R32 |
| AC17 verification | all of the above use real PostgreSQL and simulated external I/O; process tests use real subprocesses; this report | — |

Every row R1–R68 has at least one test. R15 was added in `2ae4954`, after the first record. Rows with input variants have parametrized or `variant` tests.

## Checks

- `ruff check src tests tools`: passed.
- `tools/check_docs.py`: links, ERD coverage and symlinks passed. Documentation freshness passed.
- New tests: 234 passed in the subset runs before the record. Existing suites run beside them: 1,273 + 709 passed, after one docs fix (see below).
- Real commands (IMPLEM-007), in a throwaway schema through the managed wrapper (`S09-r1-evidence/real-commands.log`): `smi-ingest migrate` exit 0, `smi-runtime tick` exit 0, `smi-runtime health` exit 0, `smi-runtime tic` exit 2 `invalid_arguments`.
- Guard against `1c48ead`: exit 1 with exactly 8 `PROTECTED_CHANGE` lines. They are `src/smi_ingestion/AGENTS.md`, `src/smi_monitoring/alerts/AGENTS.md`, `src/smi_monitoring/polling/AGENTS.md`, `src/smi_review/configuration/AGENTS.md`, `src/smi_runtime/AGENTS.md`, `src/smi_runtime/CLAUDE.md`, `src/smi_tasks/AGENTS.md` and `src/smi_tasks/schedules/AGENTS.md`. No other diagnostic remains. I approved nothing.

## Record

- **First record (superseded):** run `implementor-20261124192756-58922` at `1ee0afb`. CHECK_FAILED, exit 1, the same 8 lines. Record: `…/check-records/1ee0afb53ac5-1795516078039727000-cd7bf510c8a64d67a7592a0baa1b7375.json`.
- **Final record:** run `implementor-20261124192856-59774` (`check_record.py --base 1c48ead… --label S09-r1`). Wrapper exit 1, CHECK_FAILED.
  - Path: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2ae4954ed821-1795516138769094000-7b2e4eac1a784d75afe292972b066726.json`
  - Contents: `valid: true`, `exit_code: 1`, sha `2ae4954`, base `1c48ead`, `source_unchanged: true`, stages python and node `not_run`.
  - Diagnostics: only the 8 expected `PROTECTED_CHANGE` lines.

## Full suite

Managed run `implementor-20261124192912-60228` at `2ae4954` (`uv run --locked pytest -q --tb=short`): wrapper exit 0, **4332 passed**, 0 failed, 0 errors, 0 skipped, in 2487.72 s (0:41:27). The total is 4,098 (the H3 final record) + 234 new S09 tests. No timing test failed. Log: `S09-r1-evidence/full-suite.log`.

## Known limits and notes for review

- **Q4 gap:** task-built knowledge runs (dataset_id NULL) are not reconciled by reconcile-knowledge. The gap is recorded in docs/tasks.md and in `src/smi_runtime/AGENTS.md`. The follow-up ticket "Reconcile task-built knowledge runs (dataset_id NULL) after source withdrawal or expiry" is to be filed in the local tracker.
- **R64 cursor value differs from the AC9 rule.**
  - The AC9 rule says that when a call uses the remaining bound, the run ends and the cursor stays at that dataset. I implemented this rule.
  - With D1 = 3 and D2 = 1 purgeable and `max_items = 2`:
    - run 1 purges 2 from D1 (cursor D1);
    - run 2 purges 1 from D1 and 1 from D2 (cursor D2, because the D2 call used the remaining bound of 1);
    - run 3 finds nothing and wraps the cursor to null.
  - The R64 text says run 2 ends with "cursor back to D1". That value does not follow from AC9 for this input. The purged counts in R64 hold. Test: `test_r64_a_partially_purged_dataset_resumes_at_its_cursor`. This needs a contract ruling if the reviewers read R64 literally.
- **R23 operators:** `review.schedule_operator` and `review.monitoring_operator` are booleans, and the human who holds those roles is `local.actor_id`. The rule is therefore implemented as: `automation_id` must differ from `local.actor_id`. Both R23 inputs give `invalid_runtime_actor` (test `test_r23_variant_the_named_human_operator_cannot_be_the_runtime`).
- **AC5 and R24 reason:** when waiting tasks are excluded as unreadable or unrecognized and the tasks component is otherwise healthy, its `reason` is that exclusion code (R24: `runtime_wait_unreadable`). AC5 otherwise states `null` for a healthy component.
- **Component `next_due`:** a component reports its own next due time when it has one (for example maintenance at last success + cadence, per R51). Otherwise it reports the next interval. The tick and instance `next_due` take the earliest.
- **Volume budget:** Q2's "within the tick bound" is applied as `runtime.tick.max_seconds`. Volume calls have no count bound.
- **W for keyword gates:** the keyword adapter has no registry module, so `smi_tasks/runnable.py` names its gate strings once. R35 compares them with the adapter's actual `unavailable_reason()` output and source.
- **Unregistered reasons:** a component reason outside `smi_runtime.codes.STORED_REASONS` reads as `unrecognized` in health (AC15). An unregistered owner failure code of a task item is therefore shown as `unrecognized` after it is stored.
- **R44 cost receipt:** the offline fixture route of that test has no metered binding. The test asserts at most one cost operation for the task, together with exactly one observation and one attempt with one recovery.
- **R43:** the test runs the installed `smi-runtime` console script with a foreign `VIRTUAL_ENV` and foreign shims first on PATH. The `uv run --locked smi-runtime …` form ran once for real in the evidence run, not inside pytest.
- **`KnowledgeStore.reconcile(limit=...)`** is documented in docs/tasks.md and in the runtime AGENTS.md. `src/smi_knowledge/AGENTS.md` is not in the contract's list of 6 and is unchanged.
- **A docs regression was fixed before the record:** `test_s19_regression_docs` pins the exact heading list of `docs/monitoring.md`. The runtime polling text is therefore a bold paragraph inside "Gated periodic live recent X", not a new heading.
- **Risk tier:** a migration (3 tables), automation authority, 8 protected paths, and a diff of more than 2,000 lines including tests.
- No live provider call was made, and no live readiness is claimed.

Evidence logs: `.scratch/pilot-roadmap/implementor/S09-r1-evidence/`.
