# H5 contract

Lane: harness (v2.1 §3.4), decision H5-L.
- Review lenses: L1 and L3.
- At most 2 review rounds.
- No holdout tests.
- Close needs the product owner's sign-off.

The ticket changes tools/check.py, CI and protected configuration.

Status: plan-gate decisions merged.
- Source spec: `.scratch/pilot-roadmap/harness/tickets/H5-check-speed-static-tools.md`, cited below as "H5 §<section> <n>".
- Binding decisions: `.scratch/pilot-roadmap/reviews/H5-constraints.md` (H5-L, H5-Q1 to H5-Q10, H5-G-Q1 to H5-G-Q4, H5-A7-Q1 to H5-A7-Q4, H5-B4, H5-B6, H5-C5, H5-E, H5-LM, H5-N1).
- Gap table: `reviews/H5-gate/H5-contract-gaps.md` (G1–G7).
- Dependency statements are read at `27686fd`. Its `src/` and `docs/` are identical to the reviewed source `b41035f`.

## Objective

Make the full check faster, then add standard static tools that fail on new problems only. Use the configuration of existing tools only. A requirement that needs a custom scanner, a parser, or more than configuration and a small fixture is recorded as a known limit. (H5 §Objective; header.)

## Definitions used by this contract

- **Full check:** `uv run --locked python tools/check.py` without `--static`.
- **Record:** `uv run --locked python tools/check_record.py --base REV`.
- **Base:** the comparison base that the guard resolves: explicit `--base`, then `SMI_CHECK_BASE`, then `HEAD~1`.
- **Changed Python files** (H5-G-Q3, H5-G-Q4): Python files under `src/` and `tools/` that are one of the following:
  - added, modified, or the new path of a rename between the base and the working tree;
  - untracked and not ignored.

  Deleted paths are left out. Files under `tests/` are not changed Python files for the types stage.
- **Changed lines:** lines in changed Python files that differ from the base.
- **Worker:** one pytest-xdist worker process (`gw0`, `gw1`, …).
- **New dev dependencies:** `pytest-xdist`, `pytest-cov` (with `coverage`), `mypy`, `import-linter`, `diff-cover` and `pip-audit`. Each has an exact version in `[dependency-groups].dev` and in `uv.lock`.
- **Entry-point modules:**
  - the `[project.scripts]` targets `smi_ingestion.cli`, `smi_review.server` and `smi_runtime.cli`;
  - `smi_ingestion.__main__`, `smi_review.__main__` and `smi_runtime.__main__`.
- **Domain owners:** `smi_ingestion`, `smi_knowledge`, `smi_campaigns`, `smi_tasks`, `smi_monitoring`, `smi_costs`, `smi_assistant` and `smi_runtime`.

## Acceptance criteria

1. **AC1 — Parallel full run.**
   - The python stage of the full check runs pytest **serially** by default, with no `-n` (H5-N1). `tools/check.py --parallel` asks for a parallel stage: `-n min(3, max(1, cpu_count // 4)) --dist loadgroup` (H5-LM, H5-N1). There is no new variable (H5-Q2). The parallel mode is documented as needing a test PostgreSQL that runs natively. On this development machine AC1's parallel run is a documented known limit until the owner moves PostgreSQL out of the Docker Desktop forwarder.
     - It keeps `--maxfail=0` and `--continue-on-collection-errors`, and it never passes `--maxfail=1`.
   - Every collected item runs. In a run where no item has a setup error, `passed + failed + skipped + xfailed + xpassed` equals the item count of `pytest --collect-only -q` at the same head.
   - `errors` is the native count of error reports (collection, setup and teardown). It is not part of that item equation.
   - The recorder keeps each counter as the xdist terminal summary reports it, with no adjustment.
   - `failed > 0` or `errors > 0` fails the python stage.
   - [H5 §Check speed 1, 2; G4.]
2. **AC2 — One database per worker (H5-Q1, H5-G-Q2).**
   - Each worker uses its own PostgreSQL database, derived from `SMI_TEST_DATABASE_URL` and named `<database>_<worker id>`. The worker creates it before its first test, and the xdist controller drops every worker database once at session end, after all workers are down (H5-E).
   - A `--parallel` run passes `--dist loadgroup` (the default stage is serial, H5-N1). The tests that start child runs with worker databases share one `xdist_group`, so the run creates or drops at most one database at a time (H5-E).
   - The plugin puts `tests/test_lock_coordination_isolation.py` and `tests/test_operational_reviews_isolation.py` into one `xdist_group` through `pytest_collection_modifyitems`, without editing them (H5-LM).
   - A database left over from an earlier run is dropped and created again.
   - Each worker takes advisory locks only in its own database.
   - Every lock observation that a test makes (`pg_locks` reads) is filtered to that worker's database.
   - The cluster-wide `pg_locks` view is not required to hide the locks of other workers.
   - Without xdist (`-n 0` or a plain `pytest` call), the tests use the configured database unchanged.
   - When the database cannot be created, the python stage fails once with the fixed message `Test PostgreSQL cannot create worker databases; grant CREATEDB or run without xdist.` It does not silently run serially.
   - [H5 §Check speed 1; G5.]
3. **AC3 — Stable timing tests (H5-Q8).**
   - Two tests change their measurement method only:
     - `tests/test_h3_docs_freshness.py::test_c5_doubling_the_base_chain_depth_keeps_time_bounded` measures a count of the walk's visited classes, not CPU time. The count at depth 4000 is 2 × the count at depth 2000 (± 2).
     - `tests/test_h3_registries.py::test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` measures a deterministic count of the work units of the template read (nodes or substitutions visited), not wall time. The count at depth 16000 is 2 × the count at depth 8000 (± 2).
   - In both tests the depths, the inputs and the functions under test stay unchanged.
   - These elapsed-time tests stay unchanged:
     - `tests/test_h3_docs_freshness.py::test_r52_run_time_is_linear_in_document_size`;
     - `tests/test_h3_registries.py::test_h3r2_c4_doubling_the_slot_value_depth_keeps_time_bounded`;
     - `tests/test_h3_registries.py::test_h3r4_c1_doubling_the_chain_depth_keeps_time_bounded`.
   - Each of the two changed tests passes 20 of 20 runs while the full xdist suite runs beside it.
   - Both edits are listed for owner sign-off at close.
   - [H5 §Check speed 3; G2.]
4. **AC4 — Duration target (H5-Q9).**
   - The implementation report states the record duration before H5 and after H5, on this machine, through the managed wrapper.
     - Before: the latest S09 full record, `27686fd`, `duration_s` 3630.0.
     - The orchestrator writes the metrics row.
   - The target is ≤ 15 minutes. With the serial stage (H5-N1), AC4 is a documented known limit on this machine until the owner moves PostgreSQL out of the Docker Desktop forwarder; the report states the measured times. A result above the target is reported with the slowest 20 test durations (`--durations=20`). It is not a failure of the check.
   - [H5 §Check speed 4.]
5. **AC5 — Ruff rule sets with a baseline (H5-Q3).**
   - `[tool.ruff.lint] select` is `["E9", "F", "B", "S", "UP", "SIM", "PERF"]`.
   - The existing violations are listed in `[tool.ruff.lint.per-file-ignores]`: one entry for each file that has violations at the H5 base, with the exact rule codes found there.
   - No source line changes, and no `noqa` is added.
   - One path-scoped entry `"tests/**/*.py" = ["S101", "S603"]` is added beside the baseline (H5-C5). Code under `src/` and `tools/` has no path-scoped entry.
   - `ruff check src tests tools` exits 0 at the H5 head. A new violation of a selected rule, in a file whose entry does not list that code, exits 1.
   - `docs/development.md` records the file-and-code granularity of the baseline as a known limit.
   - [H5 §Static tools 5.]
6. **AC6 — Type checker on changed files (H5-Q4, H5-G-Q3, H5-G-Q4).**
   - The `types` stage runs `mypy` on the changed Python files only.
     - `mypy` is installed from the lock file.
     - It is configured in `[tool.mypy]` with `follow_imports = "silent"` and `ignore_missing_imports = true`.
   - It exits 0 when those files have no mypy error. One error in a changed file fails the stage, also in an untracked file.
   - When no changed Python file remains, the stage does not call mypy, passes and records `0` files.
   - An unchanged file is not checked.
   - [H5 §Static tools 6; G6, G7.]
7. **AC7 — Import contracts (H5-Q10).**
   - The `imports` stage runs `lint-imports`. `.importlinter` (or `[tool.importlinter]`) defines exactly these forbidden contracts:

     | Contract | Source packages | Forbidden target | Named exceptions | Statement |
     |---|---|---|---|---|
     | I1 | `smi_costs` | `smi_tasks` | none | `src/smi_costs/AGENTS.md` ("Accounting imports no task code"); `docs/costs.md` |
     | I2 | `smi_campaigns` | `smi_tasks` | none | `src/smi_campaigns/AGENTS.md` ("Never import tasks into campaign core"); `src/smi_tasks/campaigns/AGENTS.md`; `docs/architecture.md` |
     | I3 | `smi_assistant` | `smi_tasks` | none | `src/smi_assistant/AGENTS.md` ("neither imports tasks"); `docs/architecture.md` |
     | I4 | `smi_knowledge` | `smi_tasks` | none | `docs/architecture.md` ("Tasks point toward campaigns and answers"); H5-Q10 (a) |
     | I5 | `smi_monitoring` | `smi_campaigns` | imports of `smi_campaigns.responses` and its submodules | `src/smi_monitoring/AGENTS.md`; `docs/monitoring.md`; `docs/architecture.md` (shared Responses port) |
     | I6 | `smi_runtime` | `smi_review` | `smi_runtime.cli` → `smi_review.configuration` and its submodules | `src/smi_runtime/AGENTS.md` (after the H5-Q10 sentence correction) |
     | I7 | the domain owners | `smi_review` | `smi_ingestion.cli` and `smi_runtime.cli` → `smi_review.configuration` and its submodules | `src/smi_review/configuration/AGENTS.md` ("domain stores … must not import"); H5-Q10 (a) |
     | I8 | `smi_review.configuration` | the entry-point modules | none | `docs/architecture.md` ("The module imports no CLI entry point") |
     | I9 | `smi_ingestion` (all modules, including `smi_ingestion.cli` and `smi_ingestion.__main__`) | `smi_monitoring` | none; direct imports only (`allow_indirect_imports = true`) | `docs/monitoring.md` ("Lower-level ingestion imports no monitoring schema, callback or private SQL"); `docs/architecture.md`; ADR 0022; H5-A7-Q1 |
     | I10 | `smi_review.app` | `smi_review.configuration.settings` (parser) and `smi_review.configuration.entrypoints` (CLI adapters) | none; other `smi_review.configuration` modules are not forbidden by this contract | `src/smi_review/configuration/AGENTS.md` ("`ReviewApp` must not import its parser or CLI adapters"); H5-A7-Q2 |
     | I11 | `smi_tasks.schedules` | every other `smi_tasks` module: `smi_tasks` (package root), `smi_tasks.contracts`, `smi_tasks.execution`, `smi_tasks.runnable`, `smi_tasks.store`, `smi_tasks.worker`, `smi_tasks.assistant`, `smi_tasks.campaigns`, `smi_tasks.discovery`, `smi_tasks.lineage`, `smi_tasks.notifications`, `smi_tasks.supplementation` | type-checking imports excluded | `src/smi_tasks/schedules/AGENTS.md` ("Keep runtime imports acyclic through injection/type-only task references"); H5-A7-Q3 |

   - **Indirect imports:** I9 checks direct imports only. Every other contract checks indirect imports too, which is the import-linter default.
   - **Exceptions:** the only ignored import edges are the two of H5-Q10:
     - the entry points to `smi_review.configuration` (I6, I7);
     - `smi_campaigns.responses` for monitoring (I5).

     They are written as `ignore_imports` entries.
   - **Type-checking imports:** they are excluded with import-linter's root option `exclude_type_checking_imports = true` (I11). That option applies to every contract.
     - At `27686fd` the only type-checking import in `src/` is `smi_tasks.schedules` → `smi_tasks`, so the other contracts have the same result with or without it.
     - A runtime import from `smi_tasks.schedules` into another `smi_tasks` module breaks I11.
   - **Not a contract (H5-A7-Q4, narrowing H5-Q10):** the `src/smi_tasks/AGENTS.md` statement "keep this public seam free of accounting imports" (`resolve_cost_attribution` in `smi_tasks.store`).
     - It stays a review rule, and no product module changes.
     - `docs/development.md` records that the import check does not enforce this statement.
   - **AGENTS.md correction:** the H5-Q10 correction of `src/smi_runtime/AGENTS.md` states that the package imports no review code except its CLI entry point's import of `smi_review.configuration`.
   - **Result:** at `27686fd` no contract I1–I11 has a breaking import chain. `lint-imports` exits 0 at the H5 head, and an import that breaks a contract exits 1 and names the contract.
   - [H5 §Static tools 7.]
8. **AC8 — Changed-line coverage (H5-Q5).**
   - The full run measures coverage with `pytest-cov` across workers, with coverage `patch = ["subprocess"]` so that subprocess CLI tests count.
   - It then runs `diff-cover coverage.xml --compare-branch=<base> --fail-under=90`.
     - Below 90 % the stage fails and prints the uncovered changed lines.
     - With no changed source line, diff-cover reports no lines and the stage passes.
   - `--static` skips coverage.
   - The coverage files are written under the run's temporary directory, not in the tree.
   - [H5 §Static tools 8.]
9. **AC9 — Secret and dependency scans (H5-Q6).**
   - `gitleaks` is not added. `docs/development.md` records it as a known limit.
   - `pip-audit` audits the packages of `uv.lock` in a separate CI-only step of `.github/workflows/checks.yml`. A reported vulnerability fails that step and the CI job.
   - The shared check (`tools/check.py`, with or without `--static`) and the record run no `pip-audit` and make no audit network request.
   - `docs/development.md` states the CI-only audit step and its failure rule.
   - [H5 §Static tools 9; G1.]
10. **AC10 — Locked installation, no run-time download.**
    - `uv sync --locked` installs every new tool.
    - No stage of the shared check downloads a tool, a type stub or an advisory database at run time.
    - The only exception is the CI-only `pip-audit` step of AC9, which fetches advisory data in CI.
    - The `tools/` npm lock is unchanged.
    - [H5 §Static tools; header; G1.]
11. **AC11 — Stages and record (H5-Q7).**
    - The guard runs first, as before.
    - The new stages `types` and `imports` run after `lint`, and `coverage` runs after `python`.
    - `tools/h1/evidence.py` `STAGES` is `('guard', 'lint', 'types', 'imports', 'docs', 'client_catalog', 'node', 'database', 'python', 'coverage')`, the order that `check.py` runs them in.
    - The record schema keeps `schema_version` 1, the python and node counts and the `not_run` states.
    - `--static` runs every stage except `database`, `python` and `coverage`.
    - The same shared command runs locally and in CI. The CI-only `pip-audit` step of AC9 is outside that command.
    - The CI job timeout is unchanged or shorter.
    - [H5 §Requirements; harness-v2 §6.]
12. **AC12 — Documentation.**
    - `docs/development.md` states:
      - the xdist run, the per-worker databases and CREATEDB;
      - the rule sets and their baseline;
      - mypy on changed files, including untracked and deleted paths;
      - the import contracts, and that the `resolve_cost_attribution` seam statement is not enforced by the import check (H5-A7-Q4);
      - the 90 % changed-line coverage;
      - the stage list;
      - the CI-only dependency audit;
      - the known limits (gitleaks; the file-and-code ruff baseline).
    - `tools/AGENTS.md` and `tools/h1/AGENTS.md` state the new stages.
    - The root `CLAUDE.md`/`AGENTS.md` check command stays valid.
    - [H5 §Requirements.]
13. **AC13 — Regression.**
    - Every existing test passes, apart from the approved edits listed under Risk flags.
    - No product module under `src/` changes behaviour. There are no `src/` changes apart from type-only annotations needed for AC6 on files that H5 itself changes, and there should be none.
    - [H5 §Out of scope.]

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R1 | C2.1 explicit + derived | `tools/check.py --base X` with a full run | pytest runs serially (no `-n`, H5-N1) and keeps `--maxfail=0 --continue-on-collection-errors`; diff-cover and mypy use base X, not `HEAD~1` | AC1, AC6, AC8 |
| R2 | C2.2 cap + window | 1 test fails, 1 module has a collection error, among ~4400 tests under xdist | all other items run; `errors` = 1 for the collection error; `passed + failed + skipped + xfailed + xpassed` equals the `--collect-only` item count without the uncollectable module; exit 1 | AC1 |
| R3 | C2.3 metamorphic | Add one new ruff B-violation to a baselined file whose entry lacks `B` | lint fails (exit 1); removing it passes again | AC5 |
| R4 | C2.3 | Add one S-violation to a file whose per-file entry already lists that S code | lint passes (the documented file-and-code baseline limit) | AC5 |
| R5 | C2.4 bound | Changed lines covered at 89.9 % vs 90.0 % | stage fails at 89.9 %; passes at 90.0 % | AC8 |
| R6 | C2.5 partial config | No changed Python file (docs-only change) | types: mypy not called, `0` files recorded, exit 0; coverage: no lines, exit 0 | AC6, AC8 |
| R7 | C2.4 | `-n` worker count larger than the test count (a filtered parallel run) | the run completes; unused workers create no database | AC1, AC2 |
| R8 | C2.1 | A changed file under `tests/` only | mypy checks no test file (`0` files); diff-cover counts only `src/` and `tools/` lines | AC6, AC8 |
| R9 | C3.2 abbreviated flags | `tools/check.py --stat` | exit 2 `INPUT_INVALID` (unchanged) | AC11 |
| R10 | C3.5 config errors | `pyproject.toml` `[tool.mypy]` with an unknown key; `.importlinter` with an unknown module | stage exits non-zero with the tool's message; no later stage runs | AC6, AC7 |
| R11 | C3.5 | `[tool.ruff.lint.per-file-ignores]` names a file that no longer exists | ruff exits 0 (ruff ignores it); the docs freshness check does not flag the entry | AC5 |
| R12 | C3.6 large input | The full suite (~4400 tests) under coverage | coverage combine completes; `coverage.xml` is written in the run's temp directory; nothing in the tree | AC8 |
| R13 | C3.4 paths | Base given as a 40-hex SHA that is not an ancestor | diff-cover and mypy use the direct base diff (no merge-base); unchanged guard rules | AC6, AC8 |
| R14 | C3.5 | `SMI_TEST_DATABASE_URL` names a database whose role lacks CREATEDB | the python stage fails once with the AC2 fixed message; the DSN is not printed | AC2 |
| R15 | C3.5 | A worker database exists from an interrupted earlier run | it is dropped and recreated before use; no stale schema is visible | AC2 |
| R16 | C3.9 near-miss | A test file named `test_*.py` vs a helper `*_support.py` under xdist | helpers are imported, not collected; counts unchanged | AC1 |
| R17 | C4.1 | Each new stage and tool, and the CI-only audit step | `docs/development.md` names the command, its configuration file and its failure rule | AC9, AC12 |
| R18 | C4.2 | Rule sets, threshold 90, stage order, worker count | docs show the same values as `pyproject.toml`, `check.py` and `STAGES` | AC12 |
| R19 | C4.3 | Sentences that state "pytest runs serially", the old stage list, or "this package imports no review code" (`src/smi_runtime/AGENTS.md`) | rescoped or replaced | AC7, AC12 |
| R20 | C5.1 | `STAGES` in `tools/h1/evidence.py` vs the stage order in `check.py` vs docs | one order, as in AC11; a record with stages out of order is `RECORD_INVALID` (unchanged rule) | AC11 |
| R21 | C5.3 shared flags | mypy, diff-cover and the guard each need the base | one resolved base (`SMI_CHECK_BASE` set by the guard) feeds all three | AC6, AC8, AC11 |
| R22 | C5.2 unknown | A record frame with an unknown stage name | `RECORD_INVALID` (unchanged) | AC11 |
| R23 | C6.1 caller | `tools/check_record.py --base REV` at the H5 head | a valid record with the AC11 stage list; python counts as AC1 | AC1, AC11 |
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
| R35 | C2.3 | Each of the two AC3 tests under full xdist load, 20 repetitions | 20 of 20 pass (count-based) | AC3 |
| R36 | C2.4 | Doubling depth 2000 → 4000 in the C5 walk | visited-class count at 4000 = 2 × count at 2000 (± 2); no time measurement | AC3 |
| R37 | C3.5 | An import that breaks a contract (`smi_costs` importing `smi_tasks`) | `lint-imports` exit 1 naming contract I1 | AC7 |
| R38 | C3.9 near-miss | `smi_monitoring` importing `smi_campaigns.responses` vs `smi_campaigns.store` | the first passes; the second fails contract I5 | AC7 |
| R39 | C6.1 caller | CI installs the locked dev tools; `uv.lock` pins a package version with a reported vulnerability | the CI-only `pip-audit` step exits non-zero and the CI job fails; `tools/check.py` itself passes | AC9, AC10 |
| R40 | C6.2 | `tools/check.py` and `tools/check_record.py` on a machine with no network access | no stage runs `pip-audit` or requests advisory data; the exit is as for a networked run | AC9, AC10 |
| R41 | C2.4 | Doubling depth 8000 → 16000 in `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` | work-unit count at 16000 = 2 × count at 8000 (± 2); no wall-time measurement; depths and inputs unchanged | AC3 |
| R42 | C6.1 | `tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default` and `tests/test_h3_docs_freshness.py::test_r84_shared_check_stages_are_unchanged_and_docs_failure_stops` at the H5 head | both pass with only the expectation lines listed under Risk flags changed; the guard reports exactly those lines for sign-off | AC11, AC13 |
| R43 | C5.1 | One collected test with a passing body and a fixture that raises `RuntimeError` after `yield` (teardown) | the item runs; record `passed` = 1, `errors` = 1, as pytest reports them; the python stage fails (exit 1) | AC1 |
| R44 | C6.1 | `gw0` holds an advisory lock; a test in `gw1` reads `pg_locks` filtered to its own database | `gw1` observes no lock of `gw0`; an unfiltered cluster-wide read is not asserted | AC2 |
| R45 | C3.9 near-miss | Untracked `tools/h5_probe.py` containing `value: int = "bad"`; then `tools/check.py --static` against the unchanged base | the types stage checks that file, reports the error and exits 1 | AC6 |
| R46 | C3.4 paths | Delete tracked `tools/benchmark_retrieval.py` with no other Python change; then `tools/check.py --static` | the deleted path is not passed to mypy; types passes, records `0` files, exit 0 | AC6 |
| R47 | C3.9 near-miss | The existing indirect chain `smi_ingestion.cli → smi_runtime → smi_runtime.runtime → smi_monitoring.polling.codes` vs a new direct `from smi_monitoring.recent import codes` in `smi_ingestion.evidence` | the first passes I9 (direct only); the second fails I9; `lint-imports` exit 1 naming I9 | AC7 |
| R48 | C3.9 near-miss | `smi_review.app` importing `smi_review.configuration.simulation` vs `smi_review.configuration.settings` (or `.entrypoints`) | the first passes I10; the second fails I10; exit 1 naming I10 | AC7 |
| R49 | C3.9 near-miss | In `smi_tasks.schedules`, `from smi_tasks.store import AcquisitionTasks` under `if TYPE_CHECKING:` vs at module level | the first passes I11; the second fails I11; exit 1 naming I11 | AC7 |

- **C1 not applicable:** no human text is matched, normalized or indexed.
- **C3.1, C3.3 and C3.7 not applicable:** H5 adds no parser or stored-JSON reader of its own.
- **C3.8 not applicable:** the tools read other languages themselves; H5 builds no reader.

## Interfaces touched

- **`tools/check.py`:** stages, the pytest command, coverage and diff-cover, mypy on changed files, lint-imports.
- **`tools/h1/evidence.py`:** `STAGES`.
- **`tests/conftest.py`:** the per-worker database fixture.
- **`pyproject.toml`:** `[dependency-groups].dev`, `[tool.ruff.lint]` and its per-file-ignores, `[tool.mypy]`, `[tool.coverage.*]`, and `[tool.importlinter]` or `.importlinter`.
- **`uv.lock`.**
- **CI:** `.github/workflows/checks.yml`, for the CI-only `pip-audit` step and any timeout change.
- **Docs:** `docs/development.md`, `tools/AGENTS.md`, `tools/h1/AGENTS.md`, `src/smi_runtime/AGENTS.md` (H5-Q10 sentence).
- **Tests:** the two AC3 timing tests; the expectation lines of the two stage tests (R42).
- **No product interface, `/api/v1`, table or migration.**

## Out of scope

- Mutation testing (H6).
- The Hypothesis strategy library (H4).
- New product behaviour.
- Any custom scanner, parser or baseline comparator.
- `gitleaks` (known limit, AC9).
- `pip-audit` in the shared check or the record (CI-only step, AC9).
- Fixing existing ruff or mypy findings beyond the baseline.
- Changing the managed wrapper `dbtest_lock.sh` (control-checkout harness tool).

## Risk flags

- **Migration/DDL:** no product DDL. The tests create and drop per-worker databases, which needs CREATEDB (H5-Q1).
- **Auth, secrets, credentials or live provider:** no.
- **Public `/api/v1` change:** no.
- **tools/check.py, CI, agent configuration or protected files:** yes. Protected paths:
  - `tools/check.py`
  - `tools/h1/evidence.py`
  - `conftest.py`
  - the `tool.pytest` and `tool.ruff` subtrees of `pyproject.toml`
  - `.github/workflows/checks.yml`
  - `tools/AGENTS.md`, `tools/h1/AGENTS.md`, `src/smi_runtime/AGENTS.md`

  Close needs the product owner's sign-off.
- **Base-test edits for sign-off** (H5-Q7, H5-Q8, H5-G-Q1). Each one is listed at close with file, lines and reason. Nothing else in these tests changes.

  | File | Lines at `27686fd` | Edit | Decision |
  |---|---|---|---|
  | `tests/test_h1_integration.py` | 19 | static stage array gains `types` and `imports` after `lint` | H5-Q7 |
  | `tests/test_h1_integration.py` | 22 | full stage array becomes the AC11 order, including `coverage` | H5-Q7 |
  | `tests/test_h1_integration.py` | 23 | the pytest command is selected by the stage name `python`, not by `calls[-1]` | H5-G-Q1 |
  | `tests/test_h3_docs_freshness.py` | 1164 | `STAGES` tuple becomes the AC11 order | H5-G-Q1 |
  | `tests/test_h3_docs_freshness.py` | 1174 | `seen` list gains the `types` and `imports` entries between `lint` and `docs` | H5-G-Q1 |
  | `tests/test_h3_docs_freshness.py` | 1468–1478 | measurement method of `test_c5_doubling_the_base_chain_depth_keeps_time_bounded` (AC3) | H5-Q8 |
  | `tests/test_h3_registries.py` | 1036–1046 | measurement method of `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` (AC3) | H5-Q8 |
- **Expected diff size:**
  - about 300–600 lines of tool configuration, check code and docs, plus about 100–200 test lines;
  - `uv.lock` grows by the new tools and their dependencies;
  - the ruff per-file-ignores list can be long.
