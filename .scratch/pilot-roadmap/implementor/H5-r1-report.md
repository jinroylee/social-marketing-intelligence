# H5 round 1 implementation report

Status: **implementation committed; after the CREATEDB grant every new row passes, but the one full parallel run is not green: 562 test errors and failures, 560 of them from client connection resets that PostgreSQL never logged. Decision needed (see the last section).**

## Context

- Ticket: `H5-implement`, harness lane (lenses L1 and L3, no holdout, at most 2 rounds).
- Ticket base: `4a8935e760c37ac2005bd8591c96e0d0d074f918`. Branch `integration/pilot-roadmap`, not pushed.
- Inputs:
  - the spec `harness/tickets/H5-check-speed-static-tools.md`;
  - the contract `contracts/H5-contract.md` (13 ACs, 49 rows, I1–I11);
  - `reviews/H5-constraints.md` (now 22 lines, with H5-B4, H5-B6 and H5-C5 added).
- Decisions applied in this ticket: H5-B4, H5-B6 and H5-C5 (answers H5-r2 and H5-r3), and the Q-D answer (R48 uses `simulation`).
- **Prerequisite:** after the second owner grant, `pg_roles` shows `rolcreatedb True` for `current_user` and `session_user` (run `implementor-20261125132039-49038`, booleans only). After the first grant it still showed False (run `implementor-20261125130413-43303`).
- Lessons applied:
  - IMPLEM-003: new stages run through `tools/check.py`, and the managed wrapper runs all tests.
  - IMPLEM-007: real tool runs, a real pip-audit and a real refusal.
  - IMPLEM-009: child pytest runs get a cleaned environment and their own coverage file.
  - IMPLEM-010: the guard refusal creates no run directory (R27).
  - IMPLEM-012: per-database lock observations (R44), and a finite deadline for every child.
  - IMPLEM-013: direct base comparisons.
  - IMPLEM-014: docs and AGENTS.md change in the same commit set.
  - IMPLEM-017: each row maps to a test.
  - IMPLEM-018: no reader of another language was built; the tools parse.

## Commits

| Commit | Content |
|---|---|
| `1c1953f` build(H5) | The dev group pins and `uv.lock`. |
| `ab7322d` test(H5): failing regression | `tests/test_h5_check_speed.py`, `tests/test_h5_static_tools.py`, and the approved base-test lines. |
| `16048be` feat(H5) | `tools/check.py`, `tools/h1/evidence.py`, `tests/worker_databases.py`, the pyproject tool configuration and CI. |
| `926ab86` docs(H5) | `docs/development.md`, `tools/AGENTS.md`, `tools/h1/AGENTS.md`, `src/smi_runtime/AGENTS.md`. |
| `bc86978` chore(scratch) | Contract R48 and AC5 (H5-C5); constraints H5-B4, H5-B6 and H5-C5. |
| `d881b59` fix(H5) | The plugin is loaded explicitly only when the checked tree has `tests/worker_databases.py` (base test R44_R57). The docs step stays item 3 (base test r56). |
| `d3d860b` fix(H5) | The refusal prints its message one time (`pytest.UsageError`). |
| `9703c64` fix(H5) | The CREATEDB check moves to `pytest_sessionstart(tryfirst)`. At `pytest_configure` xdist has not yet registered `dsession`. |
| (this commit) chore(scratch) | This report, the neutral summary and the evidence. |

Code head: `9703c64`.

### Failing, then passing

- **Before:** at `ab7322d`, with the implementation files reverted to the base, the run gave 51 failed, 165 passed and 1 collection error (`H5-r1-evidence/before.log`).
  - The failures are the new rows, the edited base expectations, and the `test_h1_record` tests. Those fail because `h1_support` now emits ten stages and the base `STAGES` has seven.
  - The collection error is `tests/test_h5_check_speed.py`, because `worker_databases` is missing.
  - The two converted AC3 tests already passed before the fix, because they change only the measurement method.
- **After:** at `9703c64` the run gave **1584 passed, 0 failed** (`H5-r1-evidence/after-no-new-database.log`). It covered:
  - `tests/test_h5_static_tools.py` (44 tests);
  - the rows of `tests/test_h5_check_speed.py` that create no database (R1, AC2 derivation, R14 ×2, R25/R28, R35);
  - all of `tests/test_h1_integration.py`, `test_h3_docs_freshness.py`, `test_h3_registries.py`, `test_h1_round6.py`, `test_h1_record.py`, `test_h1_corrections.py` and `test_h1_round2/3/4.py`.
- The 1 warning is pytest's `Unknown config option: cache_dir`, caused by `-p no:cacheprovider` in that command.

## Files

- **Product:** none under `src/` except `src/smi_runtime/AGENTS.md` (the H5-Q10 sentence).
- **Check and record:** `tools/check.py`, `tools/h1/evidence.py`.
- **Configuration:**
  - `pyproject.toml`: the dev group, `[tool.pytest.ini_options]`, `[tool.ruff.lint]` with its per-file-ignores, `[tool.mypy]`, `[tool.coverage.run]` and `[tool.importlinter]`;
  - `uv.lock`;
  - `.github/workflows/checks.yml`.
- **Test plugin (new):** `tests/worker_databases.py`.
- **New tests:** `tests/test_h5_check_speed.py`, `tests/test_h5_static_tools.py`.
- **Docs:** `docs/development.md`, `tools/AGENTS.md`, `tools/h1/AGENTS.md`, `src/smi_runtime/AGENTS.md`. The CLAUDE.md symlinks are unchanged.

## Edits to existing tests, helpers and protected files (for owner sign-off)

| File | Lines at the code head | Edit | Reason and decision |
|---|---|---|---|
| `tests/test_h1_integration.py` | 19 | The static stage list gains `types` and `imports`. | AC11; H5-Q7 |
| `tests/test_h1_integration.py` | 22 | The full stage list gains `types`, `imports` and `coverage`. | AC11; H5-Q7 |
| `tests/test_h1_integration.py` | 23 | `command=dict(v for v in calls if not isinstance(v,str))['python']` replaces `calls[-1][1]`. | `coverage` now follows `python`; H5-G-Q1 |
| `tests/test_h3_docs_freshness.py` | 1164 | `STAGES` becomes the 10-stage tuple. | H5-G-Q1 |
| `tests/test_h3_docs_freshness.py` | 1174 | `seen` gains `('types', 'b')` and `('imports', checks.imports_command()[-1])`. | H5-G-Q1 |
| `tests/test_h3_docs_freshness.py` | 1468–1478 | C5 counts `_base_infos` calls (`abs(count(4000) − 2·count(2000)) ≤ 2`) instead of CPU time. | AC3; H5-Q8 |
| `tests/test_h3_registries.py` | 1036–1048 (was 1036–1046) | The template test counts the reader's worker-thread Array `pop` steps through a `node --import` data-URL spy, minus a depth-0 read. It replaces wall time. | AC3; H5-Q8. Interpretation accepted. |
| `tests/h1_support.py` | 94 | `child_script` emits the 10-stage tuple. | H5-B6 |
| `tests/test_h1_round6.py` | 247 | The fake check loop emits the 10-stage tuple. | H5-B6 |
| `pyproject.toml` | the tool.pytest and tool.ruff subtrees | `pythonpath`/`addopts` (H5-B4); `select`, the 166 base entries and the `tests/**/*.py` entry (H5-Q3, H5-C5) | listed for sign-off |
| `tools/check.py`, `tools/h1/evidence.py`, `.github/workflows/checks.yml`, `tools/AGENTS.md`, `tools/h1/AGENTS.md`, `src/smi_runtime/AGENTS.md` | whole file | as in the contract | protected |

### Guard at the code head against the base

`check_test_integrity.py --base 4a8935e… --head 9703c64` (`H5-r1-evidence/guard.log`): exit 1.
- **PROTECTED_CHANGE (7):**
  - `.github/workflows/checks.yml`
  - `pyproject.toml`
  - `src/smi_runtime/AGENTS.md`
  - `tools/AGENTS.md`
  - `tools/check.py`
  - `tools/h1/AGENTS.md`
  - `tools/h1/evidence.py`
- **TEST_CHANGE and ASSERTION_CHANGE:** only at the approved lines above:
  - `tests/h1_support.py:87`
  - `tests/test_h1_integration.py:9, 19, 22`
  - `tests/test_h1_round6.py:237`
  - `tests/test_h3_docs_freshness.py:1160, 1164, 1174, 1468, 1478`
  - `tests/test_h3_registries.py:1036, 1046`
- There are no other rules. I approved nothing.

## Per-AC evidence

| AC | Tests (tests/…) | Real-run evidence |
|---|---|---|
| AC1 | `test_h5_check_speed.py::test_r1_…`, `test_r2_…`, `test_r43_…`, `test_r16_…`, `test_r30_…`, `test_r32_…`; `test_h1_integration.py::test_R38_R39_…` | `speed-database-rows.log` (15 passed); the full run is not green (see above) |
| AC2 | `test_ac2_the_worker_database_derives…`, `test_r14_…` (×2), `test_r25_r28_…`, `test_r25_with_xdist…`, `test_r7_…`, `test_r15_…`, `test_r44_…` | `real-createdb-refusal.log`; `speed-database-rows.log` (real worker databases) |
| AC3 | the converted `test_c5_doubling…` (R36) and `test_h3r3_c4_doubling…` (R41); `test_r35_the_converted_counts_are_deterministic` | 20 of 20 under load for both tests (`ac3-20-of-20-under-load.log`) |
| AC4 | — | before: 3630.0 s (S09 record) and 2600 s (serial pytest); after: 368.67 s for the parallel python stage, not green |
| AC5 | `test_h5_static_tools.py::test_ac5_…`, `test_r3_…`, `test_r4_…`, `test_r11_…` | `ruff.log`: All checks passed |
| AC6 | `test_r45_…`, `test_r46_…`, `test_r6_…`, `test_r8_…`, `test_r13_…`, `test_r10_an_unknown_mypy_option…`, `test_ac6_…` | `types-imports.log`: 2 changed files, no issues |
| AC7 | `test_ac7_…`, `test_r37_…`, `test_r38_…`, `test_r47_…`, `test_r48_…` (simulation, settings, entrypoints), `test_r49_…`, `test_r10_an_unknown_module…` | `types-imports.log`: 11 kept, 0 broken |
| AC8 | `test_r5_…` (899 → exit 1, 900 → exit 0), `test_ac8_…`, `test_r12_…`, `test_r26_…` | not run: the coverage stage did not start after the failed python stage |
| AC9, AC10 | `test_r39_…`, `test_r40_…`, `test_r33_r34_…`, `test_r31_…` | `pip-audit-lock.log`: no known vulnerabilities, exit 0; `pip-audit-vulnerable.log`: `requests==2.19.1`, exit 1 |
| AC11 | `test_r24_…`, `test_r20_…` (×2), `test_r1_r21_…`, `test_r10_a_failing_stage…`, `test_r22_…`, `test_r23_…`, `test_r27_…`, `test_r9_…`, `test_r29_…` | `holdout-copy-static-stages.log` |
| AC12 | `test_r17_…`, `test_r18_…`, `test_r19_…`; base `test_r56_…` | `check_docs.log`: passed |
| AC13 | all of the above | not met yet: the full parallel run has 562 errors and failures (connection resets) |

### Other evidence

- **Real refusal on this binding (R14):**
  - The run was `uv run --locked pytest -q -n 2 <node>` through the wrapper (`real-createdb-refusal.log`, run `implementor-20261125120912-6274`).
  - It printed `ERROR: Test PostgreSQL cannot create worker databases; grant CREATEDB or run without xdist.` exactly once. No worker started, wrapper exit 4, and no connection detail was printed.
- **Holdout copy (R34):**
  - A fresh `git clone` at `9703c64`, then `uv sync --locked` and `npm ci --prefix tools --ignore-scripts`.
  - lint, types, imports, docs, client_catalog and node each exited 0.
  - `git status` was clean afterwards (`holdout-copy-static-stages.log`).

## Runs after the CREATEDB grant

- **Database rows:** all of `tests/test_h5_check_speed.py` gives **15 passed** (`speed-database-rows.log`). This covers R2, R7, R15, R16, R25, R30, R32, R43 and R44 with real worker databases.
  - The first attempt failed R32. The test looked for the start-up text `created: 2/2 workers`, but xdist prints `bringing up nodes...` in `-q` mode.
  - Commit `18d3f8e` makes R32 check that the xdist start-up line and the pytest-cov `Coverage XML written` line lie between the python stage's start and end frame offsets.
- **AC3, 20 of 20 under load** (`ac3-20-of-20-under-load.log`, `ac3-repetitions.log`, script `ac3-under-load.sh`):
  - It was one wrapper command. A parallel `-n auto` subset (runtime tick, maintenance and monitoring, H1 record, H3 registries and H3 docs freshness) ran in the background and gave **868 passed in 55.72 s**.
  - Meanwhile both converted tests ran 20 times. **20 of 20 runs passed for both tests**, and the load was running during every repetition.
  - A first attempt that repeated the node IDs inside one xdist run collected nothing: xdist drops duplicate node IDs. That attempt counts for nothing.
- **Recorder** (once), `check_record.py --base 4a8935e… --label H5-r1`, run `implementor-20261125132357-54650`:
  - Wrapper exit 1, `CHECK_FAILED`.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/75a0848cf588-1795580639859446000-f66e1e356ccc4b3996f0befca9f10d7e.json`.
  - `valid` true, `exit_code` 1, sha `75a0848`, `source_unchanged` true, `duration_s` 2.74; the python and node stages are `not_run`.
  - The guard stopped the run, as expected: the 7 PROTECTED_CHANGE lines and the approved test lines above, which are not approved yet. Log: `recorder.log`.
- **The one full managed pytest run** (run `implementor-20261125132422-55238`; script `full-run.py`; logs `full-run.log`, `full-run.stdout.log`, `full-run-failures.txt`):
  - It ran the python stage command of `tools/check.py` (`-p xdist -p pytest_cov -p worker_databases -n auto … --cov`), then would have run the coverage stage.
  - Python stage: **3934 passed, 19 failed, 543 errors in 368.67 s (6:08)**, exit 1. The coverage stage did not run.
  - 560 of the errors and failures are `psycopg.OperationalError: connection failed: connection to server at "127.0.0.1", port 6543 failed: server closed the connection unexpectedly`.
  - They came in two bursts, at about 48–56 % and 94–100 % of the progress output, across 40+ test modules.
  - The PostgreSQL log for the run window (`postgres-log-during-full-run.txt`, values masked) has no crash, no `too many clients` and no matching FATAL. Its only FATAL lines are a test's deliberate wrong password and one forced termination.
  - The log does show long checkpoints during the run (`write=27.463 s` from 04:29:46 to 04:30:28 UTC, and `sync=12.272 s` at 04:26), on the Docker Desktop container `postgres:16` with `max_connections` 100.
  - The remaining failures are load timing (`run A did not enter within 10s`) or follow from the same connection failures (an HTTP 503).
- **Probes:**
  - A connection-churn probe with 6, 12 and 24 threads (3,600 connections) had no failure.
  - A heavier probe went above `max_connections`. The server logged that as `too many clients`, which is not the failure the full run had, so it is not evidence either way.
  - It is not established whether the resets come from the Docker Desktop port forwarding under heavy I/O, or from something else.

## Speed numbers

- **Before:** S09 final record `27686fd`, serial, `duration_s` 3630.0 (about 60.5 min). Earlier serial managed run: 2600 s (43:20).
- **After (parallel, not green):** the python stage of the full run took 368.67 s (6:08) with `-n auto` (12 workers) and coverage. This is not a valid green time, because 562 tests errored or failed, many of them fast.
- **Serial at the H5 head:** not measured. The one full run per ticket was the parallel stage command, and the serial reference is the S09 run above.

## Record

See "Runs after the CREATEDB grant": `CHECK_FAILED` at the guard (valid, exit 1). A green record needs the owner's approval of the protected changes, and a green parallel python stage.

## Known limits

- **Ruff baseline:** file-and-code granularity (H5-Q3). The `tests/**/*.py` entry allows S101 and S603 in every test file (H5-C5).
- **gitleaks:** not added (H5-Q6). **pip-audit:** CI only.
- **mypy:** unknown configuration keys only warn. The types stage turns `Unrecognized option` into exit 2 (R10; accepted interpretation).
- **The `resolve_cost_attribution` seam statement:** not enforced by the import check (H5-A7-Q4).
- **Parallel runs need CREATEDB** on the test role.

## Interpretations (accepted or to be reviewed)

1. **R10, mypy:** accepted.
2. **R41:** the depth-0 read is subtracted; accepted.
3. **Explicit plugin flag (new in this round, for review):** `tools/check.py` passes `-p worker_databases` only when the checked tree has `tests/worker_databases.py`. In the real repository it always does. The pyproject `addopts` loads it in any case.
4. **CREATEDB check (new in this round, for review):** it runs at session start, not at configuration. It prints once, through `pytest.UsageError` (exit 4).

## Decision needed

The parallel full run is not green because of connection resets that the server never logged. I used the one full run of this ticket, and I did not rerun it. Options:
- (a) Rerun the parallel full run once, to see whether the resets repeat.
- (b) Give the local PostgreSQL more resources, or run it outside Docker Desktop (owner infrastructure), then rerun.
- (c) Derive a lower worker count from the CPU count (for example half), still with no new variable (H5-Q2), then rerun.
- (d) Investigate the port forwarding first, with a bounded diagnostic that stays below `max_connections`.

## Diagnostic (coordinator decision: (d), then (c))

### Setup

- **Docker (read-only):**
  - The Docker Desktop VM has 12 CPUs and 7.65 GiB of memory, shared by 4 PostgreSQL containers.
  - The SMI `postgres:16` container on 127.0.0.1:6543 has no CPU or memory limit, a 64 MiB `/dev/shm`, and `max_connections` 100.
  - The host has 12 CPUs and 36 GiB, ephemeral ports 49152–65535, and a TCP MSL of 15 s.
- **Tools:** `diagnostic/driver.py` samples, every second:
  - `pg_stat_activity` (total sessions, worker sessions, peak sessions per worker database, the number of worker databases);
  - `docker stats`;
  - the host TCP states on port 6543.

  `diagnostic/h5_diag_plugin.py` records each test report with its wall time, worker and whether it is a connection reset.
- **First lease:** the first lease (my over-limit probe `churn2.py`) was recovered by the coordinator.

### Run 1: `-n 4`, the whole suite (`diagnostic/run-n4-full-suite/`)

- **Scope:** this was meant to be a subset. A zsh no-match error in the cleanup command left the module list unset, so the whole suite ran.
- **Result:** 4202 passed, 7 failed, 266 errors in 607 s.
  - Peak sessions were 17 (at most 8 in worker databases, at most 5 per worker), far below `max_connections` 100.
  - Container memory stayed at 3.27–3.54 GiB of 7.65 GiB.
- **Reset timing:** the resets come in instants, not spread out.
  - There were 134 reports at 332.5 s and 406 at 607 s (the end of the run). These counts include the controller's copies.
  - All 4 workers, each with its own database, reset in the same second.
- **Server log:** nothing at those instants (05:02:05 and 05:06:39 UTC).
  - A WAL checkpoint ran from 05:01:41 to 05:06:29, with a 46.4 s write. That covers the first instant and ends 10 s before the second.
  - Worker-database creates and drops of child runs at 208–222 s caused no reset.
- **Conclusion:** the resets do **not** depend on the worker count (4 workers also reset) or on the number of connections.

### Run 2: `-n 6`, the subset of errored modules plus `tests/test_h5_check_speed.py` (`diagnostic/run-n6-subset/`)

- **Earlier attempt:** a first attempt collected no tests (zsh does not split `$M`), so it does not count.
- **What happened:**
  - About 50 s after the start, 5 workers ran child-run tests of `test_h5_check_speed.py` at the same time. Each child creates and drops worker databases, and the server logged two `terminating connection due to administrator command` lines (`DROP DATABASE … WITH (FORCE)` in the children) at 05:12:54 UTC.
  - Reset reports followed (28), and then **every worker blocked**: 6–8 s of CPU in 25 minutes and no further report.
  - The server log has only two more test errors (05:13:09 and 05:13:11) and then nothing until a timed checkpoint at 05:17:37.
- **Ending:** the driver's `timeout 1500` ended the wrapper, not the run. I stopped my own run's process group (61732).
- **New lease:** the database helper (PID 61730, ppid 1) is still alive, and `/Users/makinarocks/smi-h2/leases/implementor.active.json` names run `implementor-20261125141233-61633` with groups [61730, 61732]. Group 61732 is now empty. This is the same situation as before, and recovery is the coordinator's.
- **Run 3** (`-n 12`) was not done.

### Findings

1. The resets do not track the worker count. They happen at `-n 4` and at `-n 12`, with at most 17 sessions.
2. They are invisible to PostgreSQL, simultaneous across all worker databases, and come with the client's `server closed the connection unexpectedly`. This points at the host-to-container forwarding path, not at the server or at one database.
3. They line up with heavy write phases inside the Docker VM:
   - long checkpoints: a 46 s write at `-n 4`; 27 s and 12 s at `-n 12`;
   - the end of a run, when every worker drops its database and each `DROP DATABASE` forces an immediate checkpoint;
   - mid-run bursts of child-run database creates and drops (`-n 6`).

   At `-n 6` this ended in a stall in which nothing was forwarded any more.
4. **Contributors in my code:**
   - `tests/worker_databases.py` drops each worker's database at the end of that worker, while other workers still run. Each drop forces an immediate checkpoint.
   - The child-run tests of `tests/test_h5_check_speed.py` (R2, R7, R15, R16, R25, R30, R32, R43, R44) each create and drop 1–2 databases while the suite runs.
5. Connections not closed or pool size per worker: not a cause. At most 5 sessions per worker.

### Not done

Because (1) shows the resets do not track the worker count, I did not apply option (c). I made no code change and no full run.

## Decision (e) applied, and the second full parallel run

### Code

Fix commit `8adc0db`, after the failing regression `96c0398`:
- `tests/worker_databases.py`:
  - Workers only create their database.
  - The xdist controller remembers each started worker (`pytest_testnodeready`) and drops every worker database once in `pytest_sessionfinish`, after all workers are down. If that drop fails, it prints the fixed line `Test PostgreSQL worker databases could not be dropped; the next run drops and recreates them.`
- `tools/check.py`: the python stage adds `--dist loadgroup`.
- `tests/test_h5_check_speed.py`:
  - The 9 database-creating child-run tests and the 2 new tests carry `xdist_group('h5_child_databases')`.
  - The tests that count child databases first drop leftovers in their own `<database>_gw*` namespace.
- Docs, contract AC2 and constraint H5-E are updated.

### New tests

- `test_ac2_worker_databases_are_dropped_once_by_the_controller_after_all_workers`
- `test_r1_the_stage_runs_one_xdist_group_on_one_worker`
- `test_the_database_creating_child_tests_share_one_xdist_group`
- `test_r1_…` now also checks `--dist loadgroup`.

Before the fix, 3 failed: `decision-e-before.log`. The controller-drop test showed "… was dropped while this worker still runs". After the fix, `test_h5_check_speed.py`, `test_h5_static_tools.py`, `test_h1_integration.py` and r56 gave **66 passed** (`decision-e-after.log`).

### Full parallel run 2

- **Command:** run `implementor-20261125144556-80521`, script `full-run.py` with a 1500 s limit over its own process group. It ended by itself, the wrapper exited normally, and no lease or helper remained.
- **Result:** **3769 passed, 25 failed, 706 errors in 361.06 s (6:01)**, exit 1. The coverage stage did not run. Logs: `full-run-2.stdout.log`, `full-run-2-failures.txt`.
- **Failure types:** 729 failure lines are `server closed the connection unexpectedly`. The rest are their effects: a 10 s entry deadline, a `database_error` status, and a child exit.
- **Bursts, from the progress output:** about 6–11 %, 54–63 % and 96–100 %. The server log (`postgres-log-full-run-2.txt`) shows the I/O behind each one:
  - **Start:** 05:46:10–05:46:52 UTC, a chain of about 12 back-to-back `immediate force wait` checkpoints, each writing 2,600–11,900 buffers with a 0.5–3.8 s sync. These are the workers' `DROP DATABASE … WITH (FORCE)` of the leftover databases of the earlier killed runs, before their `CREATE`.
  - **Middle:** the child-run group's create and drop (FORCE terminations at 05:48:41 and 05:48:42).
  - **End:** a WAL checkpoint from 05:51:20 to 05:52:00 (write 23.2 s, sync 16.3 s) while workers still ran. The controller's final drop then also hit a reset and printed its fixed line, so **14 worker databases remain** (`<database>_gw*`). The next parallel run drops them at its start again.
- **Server settings:** `shared_buffers` 128MB, `max_wal_size` 1GB, `fsync` on, `max_connections` 100. These are defaults in the Docker Desktop container.

### Conclusion

The change removed the mid-run drops that my code added. The resets still follow checkpoint I/O in the Docker Desktop VM: start-up drops of leftover databases, the child group, and WAL checkpoints with tens of seconds of write and sync. The serial runs never reset (S09: 4406 passed).

On this machine, a green parallel run needs an infrastructure change, which is the owner's:
- PostgreSQL settings for the test server, for example `fsync=off`, `synchronous_commit=off`, `full_page_writes=off` and a larger `max_wal_size` (all only for the disposable test server);
- or more Docker Desktop disk and CPU;
- or PostgreSQL outside Docker Desktop.

AC4 (≤ 15 minutes) is not shown: 6:01, but not green.

## Leftover worker databases (decision (h))

Listed before the drop (names only; pattern `^<database>(_gw<n>)+$`), each with its session count:

- `smi_h2_implementor_gw0`: 0 sessions
- `smi_h2_implementor_gw0_gw0`: 0 sessions
- `smi_h2_implementor_gw0_gw1`: 0 sessions
- `smi_h2_implementor_gw1`: 0 sessions
- `smi_h2_implementor_gw10`: 0 sessions
- `smi_h2_implementor_gw11`: 0 sessions
- `smi_h2_implementor_gw2`: 0 sessions
- `smi_h2_implementor_gw3`: 0 sessions
- `smi_h2_implementor_gw4`: 0 sessions
- `smi_h2_implementor_gw5`: 0 sessions
- `smi_h2_implementor_gw6`: 0 sessions
- `smi_h2_implementor_gw7`: 0 sessions
- `smi_h2_implementor_gw8`: 0 sessions
- `smi_h2_implementor_gw9`: 0 sessions

After that, one bounded command through the managed wrapper, with nothing else running, did the following:
- re-checked each name for sessions (there were none);
- ran `DROP DATABASE IF EXISTS` for each, without FORCE, with `lock_timeout` 10 s and `statement_timeout` 120 s;
- listed again: **REMAINING 0**.

All 14 were dropped. No other database was touched, and no lease remained.

## Tuned test server, and the third full parallel run

### Settings

Read with SHOW: `fsync` off, `synchronous_commit` off, `full_page_writes` off, `max_wal_size` 8GB, `checkpoint_timeout` 30min, `shared_buffers` 128MB, `max_connections` 100. Leftover worker databases before the run: 0.

### Run

- **Command:** run `implementor-20261125150417-81134`, `full-run.py` with the 1500 s limit over its process group. It ended by itself, the wrapper exited normally, and no lease or helper remained.
- **Result:** **3755 passed, 43 failed, 704 errors in 374.61 s (6:14)**, exit 1. The coverage stage did not run. Logs: `full-run-3.*`, `postgres-log-full-run-3.txt`.

### Failure types

- 731 failure lines are `server closed the connection unexpectedly`. PostgreSQL logged nothing for them.
- 12 failures are the existing test `tests/test_role_worktrees_round1.py::test_metadata_fifo_refused_promptly[*]`: its child process timed out under the CPU load ("metadata open blocked on a special file"). This is a load-timing failure, not a reset.
- The remaining failures follow from the resets, or are load deadlines (`run A did not enter within 10s`).

### Findings

1. **The checkpoint hypothesis is refuted.** With fsync off, every checkpoint now syncs in about 0.001 s. The start-up chain of immediate checkpoints (06:04:58–06:05:16 UTC) is short.
2. **The reset bursts recur at the same progress positions.** Run 2 had them at about 6–11 %, 54–63 % and 96–100 %. Run 3 has them at about 6–11 %, 54–63 % and 95–100 %. That makes the trigger depend on the order of the tests rather than on I/O: probably specific tests that run just before each burst. The `-n 4` run had its bursts at other positions (its order differs).
3. **The tests in flight at a burst are not known.** The diagnostic plugin recorded only finished reports.

### Options

- **(i)** One instrumented full run that records each test's start and end per worker, to name the tests in flight at the first reset of each burst. Then a targeted fix or decision.
- **(ii)** Accept the parallel run as a known limit on this machine for now. AC1/AC4 stay unmet here, and the shared check would need a decision about its default.
- **(iii)** The load-timing failures (`test_metadata_fifo_refused_promptly`, the A5/A7 isolation deadlines) also need a decision. They are existing tests, so they need owner approval to change, or a lower worker count.

## Step 0 and the instrumented full parallel run (decision (i))

### Step 0: read-only search (`git grep` over tracked tests, helpers, `tools/` and `src/`)

The search covered backend termination and cancellation, `pg_reload_conf`, `ALTER SYSTEM`, `pg_ctl`, `docker`, `socat`, port blocking, process kills, socket patches and bad ports.

| Found | What it does to connections | Window |
|---|---|---|
| `tests/foreign_advisory_support.py:88,149` (used by `test_lock_coordination_isolation.py` and `test_operational_reviews_isolation.py`) | `pg_cancel_backend`/`pg_terminate_backend` only for its own waiter PIDs, and only `usename = current_user`. Waiters connect to the `postgres` database. | 54–63 % |
| `tests/test_live_recent.py:205,482` | `pg_terminate_backend` of one known backend PID. | 54–63 % |
| `tests/test_alert_investigations.py:57`, `test_monitoring_promotion.py:34`, `test_recent_monitoring.py:28`, `test_h3_docs_freshness.py:1069` | Patch `socket.socket.connect` (loopback only, or refuse) in their own process. | various |
| `tests/test_pilot_configuration.py:199,732,820`, `test_operator_commands.py:350`, `test_repository_checks.py:15`, `test_runtime_cli.py:63` | Bad port `127.0.0.1:1`, not port 6543. | 54–63 % (configuration), others |
| `tests/runtime_child.py:40`, `test_runtime_process.py`, `test_task_concurrency.py`, `test_h1_round3/6.py`, role worktree tests | Kill their own child processes. | various, `test_task_concurrency` at 96–100 % |

No tracked test, helper or tool reloads the server, changes server settings, uses Docker, a proxy or port blocking, or terminates sessions of other databases or roles.

### Instrumented run

- **Run:** implementor-20261125151352-80301, script `instrumented/instrumented-run.py` with the 1500 s group limit, and plugin `instrumented/h5_trace_plugin.py` recording each test's start and end per worker.
- **Samplers:** `pg_stat_activity` every 0.25 s, and the host TCP states on port 6543 every 0.5 s.
- **Result:** **3769 passed, 28 failed, 705 errors in 331.88 s.** It ended by itself, and no lease or helper remained.
- **Files:** `instrumented/run/` and `instrumented/analysis.txt`.

### Bursts

Four bursts of `server closed the connection unexpectedly`, at 52.8–58.8 s (186 reports), 156.2–159.2 s (320), 166.3 s (2) and 329.0–329.6 s (220).

| Burst | Tests in flight at the first reset (12 workers) |
|---|---|
| 52.8 s | 8 × `test_client_foundation.py` (HTTP write security, retry kinds, bounds), 3 × `test_completion_inbox.py`, and on gw0 the H5 child-group test `test_ac2_worker_databases_are_dropped_once_by_the_controller_after_all_workers` |
| 156.2 s | 8 × `test_lock_coordination_isolation.py::test_A5_*` (foreign waiters), 3 × `test_monitoring_planning.py`, 1 × `test_live_recent.py` |
| 166.3 s | 10 × `test_role_worktrees.py` projection and path tests, 1 × `test_operational_reviews_isolation.py::test_A7_…`, 1 × `test_monitoring_planning.py` |
| 329.0 s | 7 × `test_s19_r2_fixes.py` / `test_s19_r1_proofs.py`, `test_s19_live_windows.py`, `test_schedule_allowance.py`, `test_s07_r1_fixes.py`, `test_runtime_monitoring.py` (saturated windows) |

### What the samples show

1. **No single test or module is in flight at every burst.** The H5 tests are in flight only in the first burst, on one worker.
2. **Connection churn on port 6543 is very high.** The host shows up to **10,844 TIME_WAIT** sockets to 127.0.0.1:6543 (about 7,000–10,800 during the busy phases; ephemeral range 49152–65535, MSL 15 s, so TIME_WAIT lasts 30 s). That is roughly 300–360 new connections per second at 12 workers. The cause is the existing code's one-connection-per-operation pattern: the `stack` fixture, `Database` and the owners open a new connection for each operation.
3. **Peak database sessions are only 62**, below `max_connections` 100. At the A5 burst there were 54–56 sessions and about 100–112 established TCP connections.
4. **Each burst is a 0.5–6 s window** in which new connection attempts are accepted and closed before PostgreSQL sees them (no server log entry). Established counts drop at the same moment, but my one long-lived sampler connection survived every burst. This fits the Docker Desktop forwarder failing to open new forwarded flows under this churn, for example a port or state table inside the VM, and then recovering as connections expire.
5. **The position in the run repeats** because the churn profile follows the test order.

### Conclusion

- **No H5 test causes it.** There is nothing in my code to fix.
- **No single existing test causes it either.** The trigger is the aggregate connection churn of the whole suite at 12 workers through Docker Desktop's port forwarding. At `-n 4` it also happened, just less often.
- **The A5 isolation tests make one burst worse:** 8 of them in parallel, each with foreign waiters, give the session peak of 62.

### Load-timing failures (separate, not changed)

- `tests/test_role_worktrees_round1.py::test_metadata_fifo_refused_promptly[*]`: its child times out under the CPU load. That was 12 parameter cases in run 3 and 1 in this run.
- `tests/test_lock_coordination_isolation.py::test_A5_*`, `tests/test_operational_reviews_isolation.py::test_A7_*` and `run A did not enter within 10s`: 10 s deadlines under load. Some of these also coincide with the resets.

## Decision (l) + (m), the last experiment

### Code

Fix commit `2384dff`, after the failing regression `8ee0ccf`:
- `tools/check.py` `worker_count()` is `min(3, max(1, cpu_count // 4))`; there is no new variable, and a direct pytest call can still give `-n`. On this machine it gives 3.
- `tests/worker_databases.py` `pytest_collection_modifyitems` (tryfirst) marks every item of `tests/test_lock_coordination_isolation.py` and `tests/test_operational_reviews_isolation.py` with `xdist_group('isolation_modules')`. No existing test is edited.
- Docs, contract AC1/AC2 and constraint H5-LM are updated.

New tests:
- `test_ac1_the_worker_count_is_a_quarter_of_the_cpus_between_one_and_three[*]` (8 cases)
- `test_ac1_the_isolation_modules_run_on_one_worker`

Before the fix, 10 failed (`decision-lm-before.log`). After the fix, 76 passed (`decision-lm-after.log`).

### Full parallel run 4

- **Run:** implementor-20261125152454-79304 with 3 workers, `full-run.py` with the 1500 s group limit and the per-test trace. It ended by itself; no lease or helper remained.
- **Result:** **4101 passed, 7 failed, 375 errors in 758.20 s (12:38)**, exit 1. The coverage stage did not run. Files: `run4/`.
- **Failure types:** 379 failure lines are the same `server closed the connection unexpectedly`.
- **Bursts:** 2 instead of 3–4: at 444.1 s (211 reports, about 56–62 %) and at 749.4 s (168 reports, about 96–100 %).
- **Tests in flight on all 3 workers:**

| Burst | Tests in flight |
|---|---|
| 444.1 s | `test_pilot_configuration.py::test_catalog_default_change_preserves_older_brief_and_new_form_defaults`, `test_operator_commands.py::test_command_created_model_controls_enable_shipped_three_journeys`, `test_pilot_configuration.py::test_shipped_file_server_runs_three_simulated_journeys_with_exact_support` |
| 749.4 s | `test_schedules.py::test_ten_keywords_are_bounded_and_unconfigured_labels_cannot_forge_schedule_authority`, `test_schedule_allowance.py::test_initial_fifty_is_one_total_across_ten_registered_keywords`, `test_schedules.py::test_scheduled_worker_uses_shared_cost_guard_and_never_reissues_an_uncertain_dispatch` |

  These are long journey tests with many operations. The 7 failed tests are exactly those 6 in-flight tests plus `test_h1_round6.py::test_runner_forwards_flushed_output_before_child_exit`.
- **Load-timing failures:** none of the A5/A7 isolation tests failed: the group worked. `test_metadata_fifo_refused_promptly` did not fail at 3 workers.

### Conclusion

At 3 workers the forwarding resets are fewer but not gone. The run is not green. AC4 is not judged; the parallel time 12:38 is not a valid green time. By the coordinator's plan, the next step is option (n).

docs/development.md records the finding:
- the host-to-container forwarding resets at about 300 new connections per second;
- the serial run avoids them;
- a low worker count reduces them, but here 3 workers still lost connections twice;
- running the test PostgreSQL natively is the known remedy;
- the test-server tuning is optional advice only.

## Owner decision (n1): a serial default, with parallel on request

### Code

- **Serial default:** `c7f19e4`/`5ded654` (failing regression) and `430e504` (fix). The python stage of `tools/check.py` runs serially by default.
- **Parallel on request:** `41b19c1` (failing regression) and `1f65007` (fix). `tools/check.py --parallel` asks for a parallel stage: `-n <worker_count()> --dist loadgroup`, with `worker_count()` = min(3, max(1, cpu_count // 4)) and no new variable.
- **Unchanged:**
  - pytest-xdist and the worker database plugin stay loaded;
  - the parallel-mode tests stay (plugin, per-worker databases, the CREATEDB refusal, the xdist groups), and they use real child runs with `-n`;
  - the check passes its own stages serially.
- **Decisions and docs:** contract AC1, AC2, AC4 and R1/R7, docs/development.md, tools/AGENTS.md and the H5-N1 constraint line are updated. After the fix, 80 tests passed (`decision-n1-owner-after.log`).

### The one full managed run (serial python stage, then the coverage stage)

- **Run:** implementor-20261125154905-87322, `full-run.py`.
  - The run started before the owner's text arrived, with a 5400 s whole-group limit instead of 4500 s. It took 3046 s, inside both.
  - The serial command is identical at the code head; `--parallel` changes only the opt-in path.
- **Result:** **4469 passed, 1 failed, 0 errors in 3044.98 s (50:44)**, exit 1. There was no connection reset. Files: `run5/`.
- **The one failure:** the existing base test `tests/test_h1_round6.py::test_runner_forwards_flushed_output_before_child_exit`.
  - Error: `ValueError: invalid literal for int() with base 10: ''` at line 198.
  - Cause: the producer child creates the ready file before it writes its PID (lines 180–184), and the parent reads as soon as the file exists (lines 193–198). Coverage's subprocess measurement makes children start more slowly, which widens that window.
  - It is a race in the base test, and I did not edit it.
- **Rerun:** that test alone, with the stage's own options (serial, `--cov`), passed (`run5/rerun-h1-round6.log`, run implementor-20261125164121-13705).
- **Coverage stage:** it did not run, because the stage stops after a failed python stage, and the coverage data of the run was in its removed temporary directory. So the changed-line coverage of H5 is **not measured** yet.

### Speed

| Run | Time | Result |
|---|---|---|
| Before H5: S09 serial full pytest | 2600 s | green |
| Before H5: S09 record (serial) | 3630 s | green |
| H5 serial python stage, with coverage | 3045 s (50:44) | 1 base-test race |
| H5 parallel, 12 workers | 361–375 s | resets |
| H5 parallel, 3 workers | 758 s | resets |

AC4 (≤ 15 minutes) is not met here. It is a documented known limit (H5-N1).

### Known limits

- **Parallel mode:** off by default on this machine. Docker Desktop forwarding resets at about 300 new connections per second; the remedy is a native test PostgreSQL. `--parallel` stays available.
- **Load-timing tests under parallel load:** the A5/A7 isolation 10 s deadlines, and `test_metadata_fifo_refused_promptly` at 12 workers.
- **Ready-file race:** `test_runner_forwards_flushed_output_before_child_exit` reads its ready file before the PID is written. It is a base-test race made more likely by coverage's subprocess start-up.
- **Others:** the ruff file-and-code baseline, gitleaks not added, pip-audit in CI only, and the `resolve_cost_attribution` seam statement not enforced.
