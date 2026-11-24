# H5 plan notes (implementor reasoning, options and questions)

Contract: `.scratch/pilot-roadmap/contracts/H5-contract.md`, with 13 ACs and 38 rows (cap 40). Spec: `.scratch/pilot-roadmap/harness/tickets/H5-check-speed-static-tools.md`. The code was surveyed at `726d7f7` (read only).

## Lessons applied

- IMPLEM-003: new stages run through the shared `tools/check.py` and recorder entry points (R23, R25).
- IMPLEM-004: Q8 replaces time ratios with a count, so the doubling tests stay meaningful under parallel load.
- IMPLEM-007: one real record and one real `--static` run (R33).
- IMPLEM-009: xdist workers and coverage subprocesses inherit the recorder environment, with the overrides stripped (R30).
- IMPLEM-010: refusals before the first database or file write (R26, R27).
- IMPLEM-012: one database per worker, because advisory locks and `pg_locks` are database-wide (AC2).
- IMPLEM-014 and IMPLEM-016: docs and AGENTS.md in the same change; the old serial or stage-list sentences are rescoped (R19).
- IMPLEM-017: each AC maps to rows.
- IMPLEM-018: no reader of another language is built; the tools parse.

## Facts from the code

1. **Python stage:** `tools/check.py` runs `pytest -q --tb=short --maxfail=0 --continue-on-collection-errors` in one serial python stage. Lint is `ruff check src tests tools` with `select = ["E9", "F"]`.
2. **Locked tools:** `uv.lock` holds only `pytest` (9.1.1) and `ruff`. Every new tool is a new locked dev dependency.
3. **Pinned stage list:** `tools/h1/evidence.py` `STAGES = ('guard', 'lint', 'docs', 'client_catalog', 'node', 'database', 'python')`. The recorder rejects frames outside that exact order. The existing test `tests/test_h1_integration.py:19,22` pins the same list. A new stage therefore needs `STAGES` changed and an approved edit of that base test (Q7).
4. **Environment overrides:** the recorder strips `PYTEST_ADDOPTS`, `PYTEST_PLUGINS`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD`, `PYTHONPATH`, `PYTHONHOME`, `NODE_OPTIONS` and `NODE_PATH` (`tools/h1/recording.py:20`). Plugins should still be loaded explicitly with `-p` (R30).
5. **Shared database:** the `stack` fixture creates one schema per test in the single `SMI_TEST_DATABASE_URL` database. Advisory lock keys use the workspace `local` (for example `recent-poll:local:cushion` and `acquisition-execution:local:<task>`). Under xdist, tests in different schemas of one database would contend on those keys. Hence one database per worker (spec item 1, AC2), which needs CREATEDB (Q1). The machine has 12 CPUs.
6. **Timing tests:** two tests compare elapsed time:
   - `tests/test_h3_docs_freshness.py::test_c5_doubling_the_base_chain_depth_keeps_time_bounded` (`time.process_time`, ratio ≤ 3; failed once under load at the H3 record);
   - `tests/test_h3_registries.py::test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` (`time.perf_counter`, ratio ≤ 3, includes the node child).

   Both exist at the base, so editing them needs exact approval (TEST_CHANGE or ASSERTION_CHANGE).
7. **Imports today:**
   - `smi_monitoring` imports `smi_campaigns.responses` (the shared Responses transport, as `docs/architecture.md` states).
   - The entry points `smi_ingestion.cli` and `smi_runtime.cli` import `smi_review.configuration`.
   - No import found from `smi_costs`, `smi_campaigns`, `smi_assistant` or `smi_knowledge` into `smi_tasks`, from `smi_ingestion` into `smi_monitoring`, or from `smi_tasks` into `smi_review`.
   - `src/smi_runtime/AGENTS.md` says "this package imports no review code", but `smi_runtime/cli.py` does. That sentence needs a scope correction (entry point excepted) together with the contract (Q10).
8. **Ruff baseline:** ruff has no native baseline. The only configuration-level way to keep existing violations is `per-file-ignores` (or `--add-noqa`, which edits source and adds suppressions that the H1 guard reports in tests). A JSON-diff comparator would be a custom tool (Q3).
9. **Type checker:**
   - pyright on PyPI downloads its Node package at first run, which breaks "no download at run time".
   - mypy is pure Python and installs from the lock (Q4).
10. **Secret and dependency scans:**
    - gitleaks is a Go binary and does not install from `uv.lock`.
    - pip-audit installs from the lock, but it queries an online advisory service at run time (Q6).

## Questions for the product owner

**Q1. How are the per-worker databases created?**
- (a) A session fixture in `conftest.py` creates `<db>_<worker>` with `CREATE DATABASE` from the configured DSN, drops a stale one first and drops it at the end. This needs CREATEDB, which CI and the local compose role (superuser) have. If the role lacks it, the stage fails with a fixed message (AC2).
- (b) The operator pre-provisions N databases and lists them in one environment variable.
- (c) One database: mark the tests that use advisory locks or `pg_locks` with one `xdist_group` so that they run in one worker.
- **Recommendation: (a).** Follow-up: the managed wrapper's implementor role may need CREATEDB. The coordinator owns that tool; it is out of H5's scope.

**Q2. Worker count.**
- (a) `-n auto` (12 here, 4 on GitHub runners).
- (b) Fixed `-n 8`.
- (c) A configured `SMI_TEST_WORKERS`, default auto.
- **Recommendation: (a).** It adapts to the runner without a new configuration key.

**Q3. Ruff baseline mechanism.**
- (a) `per-file-ignores` with the exact codes of each file that has violations at the base. This is configuration only. Known limit: a new violation of an already-listed code in that file passes (R4).
- (b) `ruff check --add-noqa`: exact per line, but it edits many source lines and adds suppression comments in tests, which the guard reports and which need approval.
- (c) A small tracked script that diffs `ruff --output-format json` against a baseline file. This is exact, but it is a custom comparator that the spec excludes.
- **Recommendation: (a)**, recorded as a known limit.

**Q4. Type checker and "no new errors on changed files".**
- (a) mypy on the changed Python files only (`follow_imports = "silent"`), requiring zero errors in them. A touched file with old errors must be cleaned in that change.
- (b) mypy plus a third-party baseline package (`mypy-baseline`).
- (c) Compare mypy error counts between the base checkout and the head. That needs a second checkout and is slow.
- (d) pyright: rejected, because it downloads at run time.
- **Recommendation: (a).**

**Q5. Coverage measurement scope.**
- (a) `pytest-cov` in the full run only, with coverage `patch = ["subprocess"]` so that CLI subprocess tests count, and `diff-cover --fail-under=90` against the resolved base.
- (b) The same without subprocess patching. Lines that only subprocess tests cover would count as uncovered.
- (c) No coverage stage in the record; CI only.
- **Recommendation: (a).** Cost: coverage slows the run by about 20–40 %, which works against the 15-minute target.

**Q6. Secret and dependency scans.**
- (a) Leave out gitleaks (not lockable) and pip-audit (network at run time), and record both as known limits.
- (b) Add pip-audit as a CI-only step. This breaks the "same command locally and in CI" rule.
- (c) Add pip-audit to the shared check. An offline local run then fails.
- **Recommendation: (a).**

**Q7. How do new stages appear in the record?**
- (a) New `STAGES` entries (`types` and `imports` after `lint`, `coverage` after `python`), with an approved edit of the stage-list assertions in `tests/test_h1_integration.py`.
- (b) Keep the seven stages and run mypy and import-linter inside `lint` through a wrapper, and diff-cover inside `python`. The base test then needs no change, but diff-cover output after the pytest summary can break the "terminal summary" count rule.
- **Recommendation: (a).** Each tool gets its own frame and failure line.

**Q8. Stabilizing the timing tests.**
- (a) Count the work instead of timing it: wrap the walk's per-class step with a counting spy in the test and assert the 2× ratio. Apply this to the C5 test; for the C4 template test, count the parsed nodes the reader returns.
- (b) Keep the timing, take the minimum of more repetitions and loosen the bound (for example ≤ 4).
- (c) Run both timing tests serially in one xdist group. This does not remove load from the other workers.
- **Recommendation: (a)** for both tests, with the exact edits listed for approval. If only the spec-named test is wanted, the C4 test stays as it is and is watched.

**Q9. Duration and metrics.**
- (a) The implementor reports the before and after record durations (managed wrapper, this machine). The orchestrator writes the metrics row.
- (b) The implementor writes the metrics row.
- **Recommendation: (a).** The metrics file is a harness file owned by the orchestrator.

**Q10. Import-linter contracts (from AGENTS.md).**
- (a) Forbidden contracts:
  - `smi_costs` ↛ `smi_tasks` (accounting imports no task code);
  - `smi_ingestion` ↛ `smi_monitoring` (ingestion has no monitoring knowledge);
  - `smi_campaigns`, `smi_knowledge` and `smi_assistant` ↛ `smi_tasks` (tasks point toward them);
  - `smi_monitoring` ↛ `smi_campaigns` except `smi_campaigns.responses` (monitoring has no campaign dependency; shared transport allowed);
  - domain owners (`smi_ingestion`, `smi_knowledge`, `smi_campaigns`, `smi_tasks`, `smi_monitoring`, `smi_costs`, `smi_assistant`, `smi_runtime`) ↛ `smi_review`, with the entry points `smi_ingestion.cli` and `smi_runtime.cli` allowed to import `smi_review.configuration`.

  Also correct the `smi_runtime` AGENTS.md sentence to "imports no review code except its CLI entry point". This is a protected edit.
- (b) Only the contracts that need no exception.
- **Recommendation: (a).** It covers the stated rules, and the exceptions are explicit.

## Risks

- **CREATEDB:** under the managed wrapper role the per-worker databases may be refused (Q1). The 15-minute target cannot be met until that role has CREATEDB.
- **Coverage cost** may push the record above 15 minutes (Q5). The report then shows `--durations=20`.
- **Protected changes:** `tools/check.py`, `tools/h1/evidence.py`, `conftest.py`, `pyproject` ruff/pytest subtrees, CI, AGENTS.md, plus the approved base-test edits (Q7, Q8). Close needs sign-off.
- **Hidden shared state:** xdist can expose tests that depend on order or on shared process state, beyond advisory locks. These appear only in the first parallel run, and the fix is per test.
