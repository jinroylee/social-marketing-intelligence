# H5 round 1: summary of changes since 4a8935e

Range: `4a8935e..` the H5-r1 report commit. Ticket base: `4a8935e760c37ac2005bd8591c96e0d0d074f918`.

## Files

- **Build:** `pyproject.toml` (dev group), `uv.lock`.
- **Check and record:** `tools/check.py`, `tools/h1/evidence.py`.
- **Test plugin (new):** `tests/worker_databases.py`.
- **Configuration:** `pyproject.toml`:
  - `[tool.pytest.ini_options]` `pythonpath` and `addopts`;
  - `[tool.ruff.lint]` `select` and `per-file-ignores`;
  - `[tool.mypy]`, `[tool.coverage.run]`, `[tool.importlinter]`.
- **CI:** `.github/workflows/checks.yml`.
- **Docs:** `docs/development.md`, `tools/AGENTS.md`, `tools/h1/AGENTS.md`, `src/smi_runtime/AGENTS.md`. The CLAUDE.md symlinks are unchanged.
- **New tests:** `tests/test_h5_check_speed.py`, `tests/test_h5_static_tools.py`.
- **Edited base tests and helpers:**
  - `tests/test_h1_integration.py` lines 19, 22 and 23;
  - `tests/test_h3_docs_freshness.py` lines 1164, 1174 and 1468–1478;
  - `tests/test_h3_registries.py` lines 1036–1048;
  - `tests/h1_support.py` line 94;
  - `tests/test_h1_round6.py` line 247.
- **Scratch:** the contract (R48 and AC5), `reviews/H5-constraints.md` (H5-B4, H5-B6 and H5-C5), the report and the evidence.

## Behaviour

### Dev dependencies

These are added with exact versions:
- coverage 7.17.5
- diff-cover 11.0.4
- import-linter 2.17
- mypy 2.4.1
- pip-audit 2.10.1
- pytest-cov 7.1.0
- pytest-xdist 3.8.0

### `tools/check.py` stage order

`guard`, `lint`, `types`, `imports`, `docs`, `client_catalog`, `node`, `database`, `python`, `coverage`.
- `--static` stops after `node`.
- The first nonzero stage ends the run.

### Stages

- **`lint`:** `ruff check src tests tools`, with `select = ["E9", "F", "B", "S", "UP", "SIM", "PERF"]`.
  - There are 166 per-file entries with the exact codes of each file at the base.
  - One entry, `"tests/**/*.py" = ["S101", "S603"]`, covers the test files.
- **`types`:** mypy (`follow_imports = "silent"`, `ignore_missing_imports = true`) on the changed Python files under `src/` and `tools/`.
  - Changed files are added, modified and renamed files against the base (direct diff), plus untracked files that Git does not ignore. Deleted paths are left out.
  - With no file, mypy is not started and the stage prints `0 changed Python files`.
  - The stage exits 2 when mypy prints `Unrecognized option`.
  - It prints the mypy version.
- **`imports`:** import-linter with contracts I1–I11, `--no-cache`, and `exclude_type_checking_imports = true`.
  - I9 checks direct imports only.
  - The stage prints the import-linter version.
- **`python`:** `pytest -p xdist -p pytest_cov -p worker_databases -n auto --dist loadgroup -q --tb=short --maxfail=0 --continue-on-collection-errors --cov --cov-report=xml:<run>/coverage.xml`.
- **`coverage`:** `diff-cover <run>/coverage.xml --compare-branch=<base> --diff-range-notation=.. --include-untracked --total-percent-float --fail-under=90`. It prints the diff-cover version.
- **Run directory:** the run uses a temporary directory, created after the guard passes and removed at the end. It holds `MYPY_CACHE_DIR` and `COVERAGE_FILE`, which are restored after the run.

### Record

`tools/h1/evidence.py` `STAGES` lists the ten stages. A success needs all ten stages in order.

### `tests/worker_databases.py`

- In an xdist worker it sets `SMI_TEST_DATABASE_URL` to `<database>_<worker id>` before `conftest.py` is imported.
- It drops a stale database of that name and creates it before the worker's first test.
- The xdist controller drops every started worker's database once in `pytest_sessionfinish`, after all workers are down. When that fails, it prints `Test PostgreSQL worker databases could not be dropped; the next run drops and recreates them.`
- On the controller, when xdist distributes tests and the role has neither CREATEDB nor superuser, the run exits once with `Test PostgreSQL cannot create worker databases; grant CREATEDB or run without xdist.`
- A child process that inherits `SMI_TEST_WORKER_DATABASE` keeps the inherited database.
- Without xdist nothing changes.

### Other

- **Coverage:** `[tool.coverage.run]` has `source = ["src", "tools"]`, `patch = ["subprocess"]` and `relative_files = true`.
- **CI:** a step "Audit locked Python dependencies" runs `uv export --locked --no-emit-project --format requirements-txt` and `uv run --locked pip-audit --disable-pip --require-hashes --requirement`. The job timeout is unchanged (30).
- **AC3 tests:**
  - `test_c5_doubling_the_base_chain_depth_keeps_time_bounded` counts `_base_infos` calls.
  - `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` counts Array `pop` steps in the reader's Node worker, minus a depth-0 read.
- **Docs:** `docs/development.md` has a new section, "Parallel tests and static tools". The stage list and two sentences are rescoped.

## Tests

- `tests/test_h5_check_speed.py`: the R1, R2, R7, R14, R15, R16, R25, R28, R30, R32, R35, R43 and R44 rows, plus AC2 derivation tests.
- `tests/test_h5_static_tools.py`: the R1, R3–R6, R8–R13, R17–R24, R26, R27, R29, R31, R33, R34 and R37–R49 rows, plus AC5–AC8 configuration tests.
- R36 and R41 are the converted base tests. R42 is the two edited base stage tests.
- Decision (e):
  - `test_ac2_worker_databases_are_dropped_once_by_the_controller_after_all_workers`, `test_r1_the_stage_runs_one_xdist_group_on_one_worker` and `test_the_database_creating_child_tests_share_one_xdist_group`.
  - The child-run tests carry `xdist_group('h5_child_databases')`.
  - The contract (AC2) and constraint H5-E are updated.

## Later runs

- **Leftovers:** the 14 leftover worker databases were listed, found unused and dropped (0 remain).
- **Docs:** docs/development.md states that the parallel run on this machine uses a disposable test server with fsync, synchronous_commit and full_page_writes off, a larger max_wal_size and a longer checkpoint_timeout.
- **Third full parallel run** (with those settings): 3755 passed, 43 failed, 704 errors in 374.61 s.
- **Decision (l) + (m):**
  - `worker_count()` is `min(3, max(1, cpu_count // 4))`, and the python stage uses `-n <worker_count()>`.
  - The plugin marks the two isolation modules with `xdist_group('isolation_modules')` in `pytest_collection_modifyitems`.
  - Docs, contract AC1/AC2 and constraint H5-LM are updated.
- **Fourth full parallel run** (3 workers): 4101 passed, 7 failed, 375 errors in 758.20 s.
- **Owner decision (n1):**
  - The python stage runs serially by default (no `-n`).
  - `tools/check.py --parallel` adds `-n <min(3, max(1, cpu_count // 4))> --dist loadgroup`.
  - Contract AC1/AC2/AC4/R1/R7, docs, tools/AGENTS.md and constraint H5-N1 are updated.
- **Full serial run** (python stage with coverage): 4469 passed, 1 failed (`tests/test_h1_round6.py::test_runner_forwards_flushed_output_before_child_exit`; it passed when rerun alone), 0 errors, in 3044.98 s. The coverage stage did not run.
