# H5 round 1 — hunt L3 (composition and regression)

Review tree: `/Users/makinarocks/smi-h2/sources/review/a9a3e09fa7644077879b5d17c0ca3c27/tree` (HEAD `eee2e0a`; `git diff 1f65007 HEAD -- src tools tests pyproject.toml docs .github` is empty, so the code equals the H5 code head `1f65007`).
Base: `4a8935e760c37ac2005bd8591c96e0d0d074f918`.
Interpreter for probes: `/Users/makinarocks/smi-h2/environments/review/a9a3e09fa7644077879b5d17c0ca3c27/bin/python` (`PY` below). All probe files are under `OUT/work-L3/`. Nothing was written in the source tree (`git status --short` empty after each probe).

Summary: 1 BLOCKER, 4 MINOR, 5 potential risks.

---

## H5-R1-L3-1 — The new `coverage` stage fails on H5's own change (89.39 % < 90 %)

- Class tag: composition-order (C2.4 bound) / behaviour-change (C6.1: the shared check and the record at the H5 head).
- Severity: BLOCKER (the check fails; AC8 threshold applied to the range that ships it; R23 "a valid record with the AC11 stage list" cannot be a success).
- Input: REAL. The tree at the review head, the ticket base, and the documented record command (`check_record.py --base <ticket base>`, also a CI pull-request comparison of the whole H5 range).
- File: `tools/check.py:79, 172, 181, 193, 199, 203, 210` (uncovered changed lines); threshold at `tools/check.py:24` and `:127-129`.

Expected: AC8 "diff-cover coverage.xml --compare-branch=<base> --fail-under=90 … Below 90 % the stage fails"; AC13 / R23: the full check and the record pass at the H5 head. The check record given to this review (`H5-full-suite.log`) never reached the coverage stage (the python stage failed on the known flake), and the summary says "The coverage stage did not run". So no run has shown the stage passing on this range.

Actual: against the ticket base the range has 66 measured changed lines (65 in `tools/check.py`, 1 in `tools/h1/evidence.py`). Seven lines of `tools/check.py` are executed by no test, so the best possible result is 59/66 = 89.39 %, and the real coverage stage command exits 1.

Why no other test can cover them (every test that imports or launches the real `tools/check.py`: `git grep -n "import tools.check\|from tools.check\|ROOT */ *'tools/check.py'" -- tests` gives `test_h1_integration.py:10,36`, `test_h3_docs_freshness.py:1162`, `test_h5_check_speed.py:30`, `test_h5_static_tools.py:22,158`, `test_repository_checks.py:12`, `test_role_worktrees_entry.py:24`):

| Line | Code | Why uncovered |
|---|---|---|
| 79 | `raise OSError('git is not on PATH')` | no test removes git |
| 172 | `os.environ.pop(key, None)` in `_environment` | inside the python stage the outer `check.py` has already set `MYPY_CACHE_DIR` and `COVERAGE_FILE`, so every in-process or child `main()` restores through the `else` branch (line 174) |
| 181 | `return code` after a failing lint | the only failing-stage tests fail `types` (`test_r10_a_failing_stage…`) and `docs` (`test_r84…`) |
| 193, 199 | node missing / `return 1` | every caller supplies a node |
| 203 | `return 1` for missing client tests | every caller has `tests/client/*.test.mjs` |
| 210 | `return code` for a failing `client_catalog`/`node` stage | no test fails these stages |

`test_h5_check_speed.py` uses only `checks.pytest_command` and `checks.worker_count`. The two recorder-wrapper tests (`test_h1_integration.py::test_R44_R57…`, `test_role_worktrees_entry.py`) stub every stage except `python` to exit 0 with a real node and a client test file; they add only line 224, which the probe below also covers.

Reproduction (the same environment shape as the python stage: `COVERAGE_FILE` and `MYPY_CACHE_DIR` set, pytest-cov with the tree's `[tool.coverage.run]`). The run contains every test that executes the real `tools/check.py`, except the two recorder-wrapper tests (the recorder must not be run here); `OUT/work-L3/probe_cov/test_wrapper_probe.py` replaces them with the same wrapper child (real `tools.check.main()` in a child with a synthetic root, once with all stages 0 and once with `python` exit 1) and no recorder:

```
cd <tree> && PYTHONDONTWRITEBYTECODE=1 COVERAGE_FILE=$W/full/.coverage RUFF_CACHE_DIR=$W/ruff MYPY_CACHE_DIR=$W/full/mypy \
  $PY -m pytest -p no:cacheprovider -p pytest_cov -q --tb=short --maxfail=0 tests/test_h5_static_tools.py \
  "tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default" tests/test_repository_checks.py \
  "tests/test_h3_docs_freshness.py::test_r84_shared_check_stages_are_unchanged_and_docs_failure_stops" \
  $W/probe_cov/test_wrapper_probe.py --cov --cov-report=xml:$W/full/coverage.xml
-> 10 failed, 41 passed in 13.15s
```
(The 10 failures are the `source_copy` import-linter tests: this managed review tree is read-only and the fixture copies the modes, see potential risk P5. Those tests call only `checks.imports_command()`, line 101, which is covered.)

Then the real stage command (`tools.check.coverage_command(xml, base)`):
```
['…/work-L3/full/coverage.xml', '--compare-branch=4a8935e760c37ac2005bd8591c96e0d0d074f918', '--diff-range-notation=..', '--include-untracked', '--total-percent-float', '--fail-under=90']
exit 1
diff-cover 11.0.4
-------------
Diff Coverage
Diff: 4a8935e760c37ac2005bd8591c96e0d0d074f918..HEAD, staged, unstaged and untracked changes
-------------
tools/check.py (89.2%): Missing lines 79,172,181,193,199,203,210
tools/h1/evidence.py (100%)
-------------
Total:   66 lines
Missing: 7 lines
Coverage: 89.39%
-------------

Failure. Coverage is below 90%.
```
A first run without `test_repository_checks.py` and the wrapper probe gave 86.36 % (missing 79,172,181,193,199,203,210,220,224); the added tests cover 220 and 224 and nothing else can be added.

Limit of this reproduction (stated faithfully): the full suite was not run (forbidden here). The claim "no other test covers these seven lines" rests on the `git grep` list above and on reading those callers. One more covered line would give 60/66 = 90.91 % and pass, so the margin is exactly one line; line 172 is the decisive one and it is unreachable only because the outer check sets both variables.

Instances of the class: this is the only range to which the new gate applies at the head; all seven lines are listed.

---

## H5-R1-L3-2 — The converted template-depth test passes when the reader does not read at all

- Class tag: behaviour-change (C6.1; "tests that pass because they assert the implementation's own reading"); catalog C7.6 ("a fail-closed read error must not hide … results").
- Severity: MINOR.
- Input: REAL. This review copy of the tree has no `tools/node_modules` (the locked Acorn is missing), which is exactly the R34 / C7.6 situation. With Acorn installed the test measures real work (see control below).
- File: `tests/test_h3_registries.py:1036-1048` (`test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded`).

Expected: AC3 "change their measurement method only … the depths, the inputs and the functions under test stay unchanged"; the count at 16000 is 2 × the count at 8000. At the base the test called `_string_facts(source)` → `scan.js_facts`, which raises `JavaScriptReadError` when the reader replies with an error, so the test failed whenever the template was not read.

Actual: the new body starts `node --import <spy> h3_js_scan.mjs <tools>` itself, reads only the spy's step count from stderr and never looks at the reply. The reader exits 0 with an `{"error": …}` reply when it cannot read; the spy then prints `steps 0` for every depth and the assertion is `abs((0 - 0) - 2 * (0 - 0)) <= 2`, which passes. The test now passes with zero work at all three depths, while its unchanged siblings fail in the same tree.

Reproduction:
```
cd <tree> && PYTHONDONTWRITEBYTECODE=1 $PY -m pytest -p no:cacheprovider -q --tb=line \
  "tests/test_h3_registries.py::test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded" \
  "tests/test_h3_registries.py::test_h3r3_c4_nested_template_lexes_as_one_token" \
  "tests/test_h3_registries.py::test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion"
.FF                                                                      [100%]
E   h3_registry_scan.JavaScriptReadError: the locked Acorn 8.15.0 package is missing from …/tree/tools/node_modules; install it with npm ci --prefix tools --ignore-scripts
FAILED tests/test_h3_registries.py::test_h3r3_c4_nested_template_lexes_as_one_token
FAILED tests/test_h3_registries.py::test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion
2 failed, 1 passed in 0.55s
```
`OUT/work-L3/probe_c4.py` (the test's own command, printing the reply), with the tree's `tools` directory:
```
0 exit 0 stderr 'steps 0\n' stdout 184 '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is missing from …/tree/tools/node_modules"}}'
8000 exit 0 stderr 'steps 0\n' stdout 184 '{"error":{"kind":"acorn", …}}'
16000 exit 0 stderr 'steps 0\n' stdout 184 '{"error":{"kind":"acorn", …}}'
```
Control, same probe with a tools directory that has the locked Acorn (the control checkout's `tools`): `0 → steps 9`, `8000 → steps 40009`, `16000 → steps 80009`, replies are the string facts. So with Acorn the count is exact and doubles (80000 = 2 × 40000); the defect is only the missing check of the reply.

Other instance checked: `tests/test_h3_docs_freshness.py::test_c5_doubling_the_base_chain_depth_keeps_time_bounded` is not vacuous (`OUT/work-L3/probe_ac3.py` prints `c5 counts 4000 8000`).

---

## H5-R1-L3-3 — Stale prose about the shared check that the change leaves behind

- Class tag: doc-drift (C4.2, C4.3; stale prose only).
- Severity: MINOR.
- Input: REAL (tracked docs at the head).

Expected: AC12 / R18 / R19: docs show the stage list, the rule sets and the options of the code; sentences that state the old stage list or the old lint scope are rescoped or replaced.

Actual, every instance found (`git grep -n -i "correctness and syntax\|lint, doc\|ruff" -- '*.md'`, `git grep -n "check.py" -- '*.md'`):

1. `docs/user-guide.md:1445-1452` — "The shared local and CI command runs these checks: - Ruff lint for correctness and syntax - local documentation links - physical ERD table coverage - relative instruction symlinks - one sanitized PostgreSQL preflight - pytest". This is the same sentence that `docs/development.md:13-14` replaced ("It runs the Ruff lint for correctness and syntax" → rule sets `E9`, `F`, `B`, `S`, `UP`, `SIM`, `PERF`). The lint now also enforces the security, bugbear, upgrade, simplify and performance sets, and the list has no mypy, import-contract or changed-line coverage check. Unchanged from the base (`git show 4a8935e:docs/user-guide.md | grep -n "Ruff lint for correctness"` → `1447`).
2. `docs/user-guide.md:43` — "The development tools add pytest and Ruff." The dev group now also has coverage, diff-cover, import-linter, mypy, pip-audit, pytest-cov and pytest-xdist (`pyproject.toml:18-28`).
3. `docs/development.md:482` — "`uv run --locked python tools/check.py [--base REV] [--static]` first starts the same guard. Use the complete flag names." The synopsis omits the new `--parallel` option (`tools/check.py:136`).
4. `docs/development.md:25` — "…use `uv run --locked python tools/check.py --static`. `--parallel` asks for a parallel python stage (see …). It does not run the `database`, `python` and `coverage` stages." The inserted `--parallel` sentence now stands between `--static` and "It does not run…", so the paragraph says that `--parallel` does not run the python stage. The code runs all three stages with `--parallel` and skips them only with `--static` (`tools/check.py:211-225`).
5. `README.md:48` — "The shared local/CI checks include lint, documentation consistency and PostgreSQL tests…" (weak instance: "include" is not exhaustive; listed for completeness).

Reproduction (literal `git grep`/`sed` output at the head):
```
docs/user-guide.md:1447:- Ruff lint for correctness and syntax
docs/user-guide.md:43: … The development tools add pytest and Ruff. …
docs/development.md:482: `uv run --locked python tools/check.py [--base REV] [--static]` first starts the same guard.
docs/development.md:25: … `--parallel` asks for a parallel python stage (see [parallel tests](#parallel-tests-and-worker-databases)). It does not run the `database`, `python` and `coverage` stages. …
```
The docs stage does not catch these: `$PY tools/check_docs.py` → `Documentation freshness passed.` (exit 0).

---

## H5-R1-L3-4 — `--static --parallel` silently drops the explicit `--parallel`

- Class tag: composition-order (C2.1 explicit input dropped by another option).
- Severity: MINOR.
- Input: REAL (two documented options of `tools/check.py`, `docs/development.md:25`; any user can combine them).
- File: `tools/check.py:136, 211-212, 222`.

Expected: AC1 "`tools/check.py --parallel` asks for a parallel stage"; REVIEW.md "explicit user input silently dropped or overridden by derived or default behaviour"; an option pair that cannot both apply gives the named error (the parser already refuses other invalid input with exit 2 `INPUT_INVALID`, R9). Neither the contract nor the docs say that `--static` wins.

Actual: exit 0, no python stage, no message.

Reproduction (`OUT/work-L3/probe_static_parallel.py`: real `tools.check.main(['--static', '--parallel'])` with the guard result and `Runner.run` controlled, as `tests/test_h1_integration.py` does):
```
comparison base=b head=h
exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node']
```
No test covers the pair (`git grep -n "'--static', *'--parallel'\|'--parallel', *'--static'" -- tests` → no hit).

---

## H5-R1-L3-5 — The documented python-stage command writes coverage data into the tree, and Git does not ignore it

- Class tag: behaviour-change (C6.2 new side effect on an existing caller path).
- Severity: MINOR.
- Input: REAL (the command is printed as a `bash` block in `docs/development.md:93-95`).
- File: `docs/development.md:93-95`; `pyproject.toml` `[tool.coverage.run]`; `.gitignore`.

Expected: AC8 "The coverage files are written under the run's temporary directory, not in the tree"; `tools/AGENTS.md:3` "caches and coverage files stay in the temporary directory of the run"; `tools/AGENTS.md` "Keep checks read-only apart from normal tool caches and isolated test schemas".

Actual: that holds only inside `tools/check.py`, which sets `COVERAGE_FILE`. The docs give the stage as a direct command, `uv run --locked pytest -p xdist -p pytest_cov -p worker_databases -q --tb=short --maxfail=0 --continue-on-collection-errors --cov`. Run as printed, coverage writes `.coverage` (and, with `patch = ["subprocess"]`, `.coverage.*` child files before the combine) in the repository root. `.gitignore` was not changed by H5 and ignores neither, so the tree has a nonignored untracked file afterwards; `docs/development.md:597` says the recorder "rejects nonignored untracked files" (`DIRTY_TREE`).

Reproduction (the command itself was not run, because it would write in the read-only source tree; the two facts it depends on are shown):
```
cd <tree> && $PY -c "import os; os.environ.pop('COVERAGE_FILE', None); from coverage import Coverage; print('default data_file:', Coverage().config.data_file)"
default data_file: .coverage
git check-ignore -q .coverage; echo "exit=$?"
exit=1
git check-ignore -v .coverage .coverage.host.1.x coverage.xml .mypy_cache/x .import_linter_cache/x .ruff_cache/x .pytest_cache/x
.gitignore:4:.ruff_cache/	.ruff_cache/x
.gitignore:3:.pytest_cache/	.pytest_cache/x
```
The `DIRTY_TREE` consequence is read from the docs and `tools/h1/recording.py`, not run (the recorder must not be run here). Same class, same cause: a direct `mypy` or `lint-imports` call would leave `.mypy_cache/` or `.import_linter_cache/`; the docs print no such direct command, so these are not separate instances.

---

## POTENTIAL RISKS (no accepted reproduction; not findings)

- **P1 — The guard does not protect the new gate configuration.** `tools/h1/git_inputs.py:168` (`gate_config`) compares only `tool.pytest` and `tool.ruff`. Removing `[tool.mypy]`, `[tool.coverage.run]` and every `[tool.importlinter]` contract is not a `PROTECTED_CHANGE`. Probe: `sections kept: ['hatch', 'pytest', 'ruff'] | same gate config: True`. This agrees with `docs/development.md:583, 590` ("does not protect unrelated pyproject sections") and with the contract's protected-path list, so it is not a difference from a stated requirement; it is listed because "new violations fail" (spec, Static tools) can be undone without approval.
- **P2 — CI time.** `docs/development.md:452` and `.github/workflows/checks.yml` keep the 30-minute job limit; the python stage now also measures coverage (serial full run 3044.98 s on this machine, decided point 2) and the job has one more network step. Not measured on CI.
- **P3 — Worker database names near the 63-byte identifier limit.** `tests/worker_databases.py:63` builds `<database>_<worker id>`; for a configured database name of 60 bytes or more PostgreSQL truncates the identifier and `gw0`/`gw1` can resolve to one database, which each worker drops and recreates. Synthetic input (no such name in the tree) and parallel runs are forbidden here; not run.
- **P4 — Inherited coverage settings.** The recorder strips `PYTEST_ADDOPTS`, `PYTEST_PLUGINS` and `PYTEST_DISABLE_PLUGIN_AUTOLOAD` (`docs/development.md:615`) but no `COVERAGE_*` variable; an inherited `COVERAGE_RCFILE` could change the measured sources, and "no changed line has coverage information" passes the stage. Not probed; no documented caller sets it.
- **P5 — Read-only managed sources.** In this managed review tree (files mode 0444) the `source_copy` fixture (`tests/test_h5_static_tools.py:350-354`, `shutil.copytree`/`shutil.copy` keep the modes) makes 10 new tests fail with `PermissionError` (R37, R38 ×2, R47, R48 ×3, R49 ×2, R10 imports). The existing H3 tests have the same property in this tree (`tests/test_h3_registries.py`: `266 failed, 106 passed`, with `PermissionError` and missing-Acorn messages), so this is an existing class and not an H5 regression; listed because R34 names review copies.

Checked and found consistent (no finding): `STAGES` vs `tools/check.py` order vs `tools/AGENTS.md`, `tools/h1/AGENTS.md`, `docs/development.md:13-19`; the other consumers of the stage list and the pytest command (`tools/h1/recording.py`, `tools/role_worktrees/acceptance.py:20-28, 43-44, 62` — `role_pytest` still matches `… -m pytest -p xdist …`); `python_counts` on the pytest-cov output of the check record (the summary is still the last line); the edited base tests and helpers (only the listed lines differ); the lint, types, imports and docs stage commands at the head (all exit 0).

---

## Probes run

1. Read in full: the spec, contract, constraints, summary, decided list, full-suite log, `REVIEW.md`, edge-case catalog; `git diff 4a8935e 1f65007 -- src tests tools docs pyproject.toml .github` (all but the bulk of the 166 baseline entries and the two new test files, of which `test_h5_static_tools.py` was read in the parts used); `tools/check.py`, `tests/worker_databases.py`, `tools/h1/evidence.py`, `tools/h1/events.py`, parts of `tools/h1/recording.py`, `tools/h1/git_inputs.py`, `tools/role_worktrees/acceptance.py`.
2. `git grep` for stale prose: `xdist|in parallel|parallel`, `correctness and syntax|E9|lint, doc|ruff`, `check.py|tools/check`, `STAGES|client_catalog`, `MYPY_CACHE_DIR|COVERAGE_FILE`, `sparse` → finding 3; no un-updated stage simulator.
3. `OUT/work-L3/probe_ac3.py` — counts of both converted tests: `c5 counts 4000 8000`; `c4` → `steps 0` at depths 0, 8000, 16000 in this tree → finding 2.
4. `OUT/work-L3/probe_c4.py` — the reader's reply under the spy, with the tree's tools directory (error reply, `steps 0`) and with a tools directory that has Acorn (`steps 9 / 40009 / 80009`).
5. `pytest -p no:cacheprovider -q` on the three `test_h3r3_c4_*` tests → `2 failed, 1 passed` (finding 2).
6. `pytest … tests/test_h5_static_tools.py test_R38_R39 test_r84 --cov` (no database) → `10 failed, 37 passed`; diff-cover → 86.36 %.
7. The same plus `tests/test_repository_checks.py` and `OUT/work-L3/probe_cov/test_wrapper_probe.py` → `10 failed, 41 passed`; `tools.check.coverage_command` → exit 1, 89.39 % (finding 1).
8. A first form of probe 7 that also named `-p xdist -p worker_databases` and the whole `tests/test_h1_integration.py` (which contains a recorder-wrapper test) was DENIED by the permission system and did not run; it was replaced by probe 7 without the recorder test and without `-p xdist`.
9. `pytest -p no:cacheprovider -q tests/test_h3_registries.py` → `266 failed, 106 passed` (read-only tree and missing Acorn; P5).
10. `OUT/work-L3/probe_static_parallel.py` → `exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node']` (finding 4).
11. `gate_config` probe (P1); coverage default `data_file` and `git check-ignore` (finding 5).
12. Stage commands at the head with caches outside the tree: `ruff check --no-cache src tests tools` → `All checks passed!`; `types_command(base)` → `mypy 2.4.1: 2 changed Python files`, `Success: no issues found in 2 source files`, exit 0; `imports_command()` → `Contracts: 11 kept, 0 broken.`, exit 0; `tools/check_docs.py` → exit 0.
13. Not run (forbidden or not possible here): the full suite, the full `tools/check.py`, any `-n` run, `tests/test_h5_check_speed.py` (its tests start `-n` child runs and create databases), the recorder and the recorder-wrapper tests, any PostgreSQL test (no database connection was made), the direct `--cov` command of finding 5.
