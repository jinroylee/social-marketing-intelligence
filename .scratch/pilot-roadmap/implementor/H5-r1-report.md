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

## Diagnostic (coordinator decision: (d), then (c)) — blocked

- **Docker (read-only):**
  - `docker info`: 12 CPUs and 8217165824 bytes (7.65 GiB) of memory for the Docker Desktop VM, shared by 4 PostgreSQL containers.
  - The SMI container `postgres:16` has no CPU or memory limit and `ShmSize` 67108864 (64 MiB). It uses 3.27 GiB at idle, and its port is 127.0.0.1:6543 → 5432.
  - The host has 12 CPUs and 36 GiB.
- **Blocker:** the wrapper refuses new managed runs with `{"status": "active_or_stale", "code": 1}`.
  - The cause is my earlier heavy probe (`diagnostic/churn2.py`, run `implementor-20261125133304-51933`). It hung after a child process failed to connect, and I stopped its Python process tree.
  - `/Users/makinarocks/smi-h2/leases/implementor.active.json` still names that run, with process groups 52023 and 52026.
  - Group 52026 is gone. Group 52023 is still alive: `tools/role_worktrees/database.py` from the control checkout, with ppid 1.
  - Under docs/development.md "H2 stale ownership and source drift", the coordinator verifies and stops the recorded groups, including the database helper, and removes the stale record. I changed neither.
- **Not started yet:** the three short diagnostic runs (`-n 4`, `-n 6` and `-n 12`, with the `diagnostic/driver.py` sampler and the `diagnostic/h5_diag_plugin.py` event recorder) and the full run.
