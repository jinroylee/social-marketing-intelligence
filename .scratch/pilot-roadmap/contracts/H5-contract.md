# H5 contract

Lane: harness (v2.1 §3.4) — harness ticket; changes tools/check.py, CI and protected configuration.

Status: draft for the plan gate. Source spec: `.scratch/pilot-roadmap/harness/tickets/H5-check-speed-static-tools.md`, cited below as "H5 §<section> <n>". Open product-owner questions Q1–Q10 are in `.scratch/pilot-roadmap/implementor/H5-plan-notes.md`. A criterion or row marked "(Qn)" states the recommended option of that question and changes if the answer differs. Review: lenses L1 and L3, at most 2 rounds, no holdout tests.

## Objective

Make the full check faster, then add standard static tools that fail on new problems only. Use the configuration of existing tools only. A requirement that needs a custom scanner, a parser, or more than configuration and a small fixture is recorded as a known limit. (H5 §Objective; header.)

## Definitions used by this contract

- **Full check:** `uv run --locked python tools/check.py` without `--static`.
- **Record:** `uv run --locked python tools/check_record.py --base REV`.
- **Base:** the comparison base that the guard resolves (explicit `--base`, then `SMI_CHECK_BASE`, then `HEAD~1`).
- **Changed lines and changed files:** lines and files that differ between the base and the working tree, Python files under `src/` and `tools/` only.
- **Worker:** one pytest-xdist worker process (`gw0`, `gw1`, …).
- **New dev dependencies:** `pytest-xdist`, `pytest-cov` (with `coverage`), `mypy`, `import-linter` and `diff-cover`, each with an exact version in `[dependency-groups].dev` and `uv.lock`.

## Acceptance criteria

1. **AC1 — Parallel full run.**
   - The python stage of the full check runs pytest with pytest-xdist (`-n` with the worker count of Q2) and keeps `--maxfail=0` and `--continue-on-collection-errors`. It never passes `--maxfail=1`.
   - Every collected test runs. The recorded `passed + failed + errors + skipped + xfailed + xpassed` equals the count of `pytest --collect-only -q` at the same head.
   - The recorder counts come from the xdist terminal summary.
   - [H5 §Check speed 1, 2.]
2. **AC2 — One database per worker (Q1).**
   - Each worker uses its own PostgreSQL database, derived from `SMI_TEST_DATABASE_URL` and named `<database>_<worker id>`. It is created at session start when absent and dropped at session end.
   - Advisory locks, `pg_locks` reads and test schemas of one worker are not visible in another worker's database.
   - Without xdist (`-n 0` or a plain `pytest` call), the tests use the configured database unchanged.
   - When the database cannot be created, the python stage fails once with the fixed message `Test PostgreSQL cannot create worker databases; grant CREATEDB or run without xdist.` It does not silently run serially.
   - [H5 §Check speed 1.]
3. **AC3 — Stable timing tests (Q8).**
   - `test_c5_doubling_the_base_chain_depth_keeps_time_bounded` measures a count of the walk's visited classes, not CPU or wall time. The count for depth 4000 is exactly 2 × the count for depth 2000 (± 2).
   - The other doubling tests that compare elapsed times (the list is in the notes, Q8) use the same kind of count or are documented as unchanged.
   - Each changed test passes 20 of 20 runs while the full xdist suite runs beside it.
   - [H5 §Check speed 3.]
4. **AC4 — Duration target.**
   - The implementation report states the duration of the record before H5 (the latest S09 full record, about 42 minutes) and after H5, on this machine, through the managed wrapper.
   - The target is ≤ 15 minutes. A result above the target is reported with the slowest 20 test durations (`--durations=20`); it is not a failure of the check.
   - [H5 §Check speed 4.]
5. **AC5 — Ruff rule sets with a baseline (Q3).**
   - `[tool.ruff.lint] select` is `["E9", "F", "B", "S", "UP", "SIM", "PERF"]`.
   - The existing violations are listed in `[tool.ruff.lint.per-file-ignores]`: one entry for each file that has violations at the H5 base, with the exact rule codes found there. No file-wide `noqa` is added.
   - `ruff check src tests tools` exits 0 at the H5 head. A new violation of a selected rule in a file without that code in its entry exits 1.
   - [H5 §Static tools 5.]
6. **AC6 — Type checker on changed files (Q4).**
   - `mypy` (exact locked version), configured in `[tool.mypy]` with `follow_imports = "silent"` and `ignore_missing_imports = true`, runs on the changed Python files only.
   - It exits 0 when those files have no mypy error. One new error in a changed file fails the stage.
   - No changed Python file gives "no files" and exit 0.
   - A file that is unchanged is not checked.
   - [H5 §Static tools 6.]
7. **AC7 — Import contracts (Q10).**
   - `.importlinter` (or `[tool.importlinter]`) defines the contracts listed in Q10, taken from AGENTS.md dependency rules.
   - `lint-imports` exits 0 at the H5 head. An import that breaks a contract exits 1 and names the contract.
   - The entry-point modules `smi_ingestion.cli`, `smi_runtime.cli` and `smi_review.server` may import `smi_review.configuration`.
   - `smi_monitoring` may import `smi_campaigns.responses` only.
   - [H5 §Static tools 7.]
8. **AC8 — Changed-line coverage.**
   - The full run measures coverage with `pytest-cov` across workers, with coverage `patch = ["subprocess"]` so that subprocess CLI tests count.
   - It then runs `diff-cover coverage.xml --compare-branch=<base> --fail-under=90`. Below 90 % the stage fails and prints the uncovered changed lines. With no changed source line, diff-cover reports no lines and the stage passes.
   - `--static` skips coverage.
   - The coverage files are written under the run's temporary directory, not the tree.
   - [H5 §Static tools 8.]
9. **AC9 — Secret and dependency scans (Q6).**
   - `gitleaks` is not added: it does not install from `uv.lock`.
   - `pip-audit` is not added: it needs network access at run time.
   - `docs/development.md` records both as known limits with these reasons.
   - [H5 §Static tools 9.]
10. **AC10 — Locked installation, no run-time download.** `uv sync --locked` installs every new tool. No stage downloads a tool, a type stub or an advisory database at run time. The `tools/` npm lock is unchanged. [H5 §Static tools; header.]
11. **AC11 — Stages and record (Q7).**
    - The guard runs first, as before.
    - New static stages (`types`, `imports`) run after `lint`. `coverage` runs after `python`.
    - `tools/h1/evidence.py` `STAGES` lists the stages in the order `check.py` runs them. The record schema keeps `schema_version` 1, the python and node counts and `not_run` states.
    - `--static` runs every stage except `database`, `python` and `coverage`.
    - The same command runs locally and in CI. The CI job timeout is unchanged or shorter.
    - [H5 §Requirements; harness-v2 §6.]
12. **AC12 — Documentation.**
    - `docs/development.md` states the xdist run, the per-worker databases and CREATEDB, the rule sets and their baseline, mypy on changed files, the import contracts, the 90 % changed-line coverage, the stage list and the known limits (AC9; the coarse ruff baseline of Q3).
    - `tools/AGENTS.md` and `tools/h1/AGENTS.md` state the new stages.
    - The root `CLAUDE.md`/`AGENTS.md` check command stays valid.
    - [H5 §Requirements.]
13. **AC13 — Regression.**
    - Every existing test passes, apart from the approved edits that the risk flags list.
    - No product module under `src/` changes behaviour. The only `src/` changes are type-only annotations needed for AC6 on files that H5 itself changes; there should be none.
    - [H5 §Out of scope.]

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R1 | C2.1 explicit + derived | `tools/check.py --base X` with a full run | pytest gets `-n` and keeps `--maxfail=0 --continue-on-collection-errors`; diff-cover and mypy use base X, not `HEAD~1` | AC1, AC6, AC8 |
| R2 | C2.2 cap + window | 1 test fails, 1 has a collection error, among ~4300 tests under xdist | all other tests run; the record counts equal `--collect-only` minus the uncollectable module; exit 1 | AC1 |
| R3 | C2.3 metamorphic | Add one new ruff B-violation to a baselined file whose entry lacks `B` | lint fails (exit 1); removing it passes again | AC5 |
| R4 | C2.3 | Add one S-violation to a file whose per-file entry already lists that S code | lint passes (the documented coarse baseline limit) | AC5 |
| R5 | C2.4 bound | Changed lines covered at 89.9 % vs 90.0 % | stage fails at 89.9 %; passes at 90.0 % | AC8 |
| R6 | C2.5 partial config | No changed Python file (docs-only change) | types: "no changed Python files", exit 0; coverage: no lines, exit 0 | AC6, AC8 |
| R7 | C2.4 | `-n` worker count larger than the test count (a filtered run) | the run completes; unused workers create no database | AC1, AC2 |
| R8 | C2.1 | A changed file under `tests/` only | mypy checks no test file; diff-cover counts only `src/` and `tools/` lines | AC6, AC8 |
| R9 | C3.2 abbreviated flags | `tools/check.py --stat` | exit 2 `INPUT_INVALID` (unchanged) | AC11 |
| R10 | C3.5 config errors | `pyproject.toml` `[tool.mypy]` with an unknown key; `.importlinter` with an unknown module | stage exits non-zero with the tool's message; no later stage runs | AC6, AC7 |
| R11 | C3.5 | `[tool.ruff.lint.per-file-ignores]` names a file that no longer exists | ruff exits 0 (ruff ignores it); the docs freshness check does not flag the entry | AC5 |
| R12 | C3.6 large input | The full suite (~4300 tests) under coverage | coverage combine completes; `coverage.xml` is written in the run's temp directory; nothing in the tree | AC8 |
| R13 | C3.4 paths | Base given as a 40-hex SHA that is not an ancestor | diff-cover and mypy use the direct base diff (no merge-base); unchanged guard rules | AC6, AC8 |
| R14 | C3.5 | `SMI_TEST_DATABASE_URL` names a database whose role lacks CREATEDB | the python stage fails once with the AC2 fixed message; the DSN is not printed | AC2 |
| R15 | C3.5 | A worker database exists from an interrupted earlier run | it is dropped and recreated before use; no stale schema is visible | AC2 |
| R16 | C3.9 near-miss | A test file named `test_*.py` vs a helper `*_support.py` under xdist | helpers are imported, not collected; counts unchanged | AC1 |
| R17 | C4.1 | Each new stage and tool | `docs/development.md` names the command, its configuration file and its failure rule | AC12 |
| R18 | C4.2 | Rule sets, threshold 90, stage order, worker count | docs show the same values as `pyproject.toml`, `check.py` and `STAGES` | AC12 |
| R19 | C4.3 | Sentences that state "pytest runs serially" or the old stage list | rescoped or replaced | AC12 |
| R20 | C5.1 | `STAGES` in `tools/h1/evidence.py` vs the stage order in `check.py` vs docs | one order; a record with stages out of order is `RECORD_INVALID` (unchanged rule) | AC11 |
| R21 | C5.3 shared flags | mypy, diff-cover and the guard each need the base | one resolved base (`SMI_CHECK_BASE` set by the guard) feeds all three | AC6, AC8, AC11 |
| R22 | C5.2 unknown | A record frame with an unknown stage name | `RECORD_INVALID` (unchanged) | AC11 |
| R23 | C6.1 caller | `tools/check_record.py --base REV` at the H5 head | a valid record with the new stage list; python counts as AC1 | AC1, AC11 |
| R24 | C6.1 | `tools/check.py --static` | runs guard, lint, types, imports, docs, client_catalog, node; no database, python or coverage | AC11 |
| R25 | C6.1 | The managed wrapper `dbtest_lock.sh --managed implementor -- uv run --locked pytest -q` | runs; uses per-worker databases when xdist is active, or the bound database when it is not | AC2 |
| R26 | C6.2 no writes on read | `--static` and a guard failure | create no database, no coverage file and no `.mypy_cache` outside the configured cache directory | AC8, AC11 |
| R27 | C6.3 refusal | Guard diagnostics present | exit 1 before lint; no worker database created; no coverage file | AC11 |
| R28 | C6.1 | Existing serial callers: `uv run --locked pytest -q tests/test_x.py` | unchanged behaviour and database (no xdist unless requested) | AC2 |
| R29 | C7.1 | Full check with a foreign `VIRTUAL_ENV` and a foreign `bin` first on PATH | every stage uses the project interpreter (`sys.executable -m …`); exit as for the clean run | AC1, AC6, AC7 |
| R30 | C7.2 exported variables | The recorder strips `PYTEST_ADDOPTS`, `PYTEST_PLUGINS` and `PYTEST_DISABLE_PLUGIN_AUTOLOAD`; a caller sets `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` for a direct `check.py` run | xdist and pytest-cov load through explicit `-p xdist -p pytest_cov`; the run completes | AC1, AC8 |
| R31 | C7.3 real names | The installed tools' console entries (`lint-imports`, `diff-cover`, `mypy`) | invoked as `sys.executable -m <module>` where a module form exists; the versions are printed once in the stage log | AC10 |
| R32 | C7.4 output before framing | xdist start-up lines (`created: N/N workers`) and coverage warnings | stay inside the python or coverage stage frames; the record log accounting is valid | AC1, AC11 |
| R33 | C7.5 real launch | One real full record and one real `--static` run at the H5 head through the managed wrapper | kept as evidence with durations | AC4 |
| R34 | C7.6 holdout copy | A review or holdout copy of the tree after `uv sync --locked` and `npm ci --prefix tools --ignore-scripts` | every stage runs; no tool needs an untracked download | AC10 |
| R35 | C2.3 | Timing test under full xdist load, 20 repetitions | 20 of 20 pass (count-based) | AC3 |
| R36 | C2.4 | Doubling depth 2000 → 4000 in the C5 walk | visited-class count ratio = 2 (± 2 classes); no time measurement | AC3 |
| R37 | C3.5 | An import that breaks a contract (`smi_costs` importing `smi_tasks`) | `lint-imports` exit 1 naming the contract | AC7 |
| R38 | C3.9 near-miss | `smi_monitoring` importing `smi_campaigns.responses` vs `smi_campaigns.store` | the first passes; the second fails its contract | AC7 |

- **C1 not applicable:** no human text is matched, normalized or indexed.
- **C3.1, C3.3 and C3.7 not applicable:** H5 adds no parser or stored-JSON reader of its own.
- **C3.8 not applicable:** the tools read other languages themselves; H5 builds no reader.

## Interfaces touched

- **`tools/check.py`:** stages, the pytest command, coverage and diff-cover, mypy on changed files, lint-imports.
- **`tools/h1/evidence.py`:** `STAGES`.
- **`tests/conftest.py`:** the per-worker database fixture.
- **`pyproject.toml`:** `[dependency-groups].dev`, `[tool.ruff.lint]` and its per-file-ignores, `[tool.mypy]`, `[tool.coverage.*]`, `[tool.importlinter]` or `.importlinter`.
- **`uv.lock`.**
- **CI:** `.github/workflows/checks.yml`, if a step or the timeout changes.
- **Docs:** `docs/development.md`, `tools/AGENTS.md`, `tools/h1/AGENTS.md`.
- **Tests:** the timing tests of Q8; the existing test that pins the stage list (`tests/test_h1_integration.py`, Q7).
- **No product interface, `/api/v1`, table or migration.**

## Out of scope

- Mutation testing (H6).
- The Hypothesis strategy library (H4).
- New product behaviour.
- Any custom scanner, parser or baseline comparator.
- `gitleaks`, `pip-audit` (AC9).
- Fixing existing ruff or mypy findings beyond the baseline.
- Changing the managed wrapper `dbtest_lock.sh` (control-checkout harness tool).

## Risk flags

- **Migration/DDL:** no product DDL. The tests create and drop per-worker databases (CREATEDB needed, Q1).
- **Auth, secrets, credentials or live provider:** no.
- **Public `/api/v1` change:** no.
- **tools/check.py, CI, agent configuration or protected files:** yes. Protected paths:
  - `tools/check.py`
  - `tools/h1/evidence.py`
  - `conftest.py`
  - the `tool.pytest` and `tool.ruff` subtrees of `pyproject.toml`
  - possibly `.github/workflows/checks.yml`
  - `tools/AGENTS.md`, `tools/h1/AGENTS.md`

  The base tests that need exact approval are the timing tests (Q8) and `tests/test_h1_integration.py`, which pins the stage list (Q7). Close needs the product owner's sign-off.
- **Expected diff size:** about 300–600 lines of tool configuration, check code and docs, plus about 100–200 test lines. `uv.lock` grows by the new tools and their dependencies. The ruff per-file-ignores list can be long.
