# H5 review round 1 — hunt, lens L1 (spec intent)

Review head: tree HEAD `eee2e0a` (product paths identical to code head `1f65007`; `git diff 1f65007 HEAD -- src tests tools docs pyproject.toml .github uv.lock` is empty).
Base: `4a8935e760c37ac2005bd8591c96e0d0d074f918`.
Probe scratch: `OUT/work-L1/` (OUT = `/Users/makinarocks/smi-h2/outputs/review/a9a3e09fa7644077879b5d17c0ca3c27/dispatches/H5-r1-review`).
`PY` below = the review environment interpreter (`environments/review/a9a3…/bin/python`), `TREE` = the source tree, `W` = `OUT/work-L1`.
Nothing was written inside the source tree. No `-n` pytest, no full suite, no full `tools/check.py`, no recorder run.

Summary: 5 findings (1 BLOCKER, 1 MAJOR, 3 MINOR) and 4 potential risks.

---

## H5-R1-L1-1 — Ten new H5 tests fail in every read-only reader tree, so the python stage fails there

- Class tag: behaviour-change / test-gap (catalog C7.6 holdout copy, C6.1 caller)
- Severity: BLOCKER (the check fails on a documented caller path). If the tally judges the reader path to be outside H5, it is MAJOR at least: wrong test result on a reachable, contract-covered input (R34, R25).
- Input: REAL. The input is this review tree itself, through the documented managed wrapper.
- Location: `tests/test_h5_static_tools.py:349-354` (`source_copy`), `:357-359` (`append`), `:413-415` (`test_r10_an_unknown_module_…`).

**Expected.**
- Contract R34 (C7.6): "A review or holdout copy of the tree after `uv sync --locked` and `npm ci --prefix tools --ignore-scripts`: every stage runs."
- Contract R25 (C6.1): the managed wrapper `dbtest_lock.sh --managed <role> -- uv run --locked pytest -q` "runs".
- `docs/development.md:738`: "Readers are detached at the selected full SHA and are read-only."
- `docs/development.md:677`: `tools/accept_role_worktrees.py` runs "the paired full check" in the review and validator readers; `tools/role_worktrees/acceptance.py:76` runs `tools/check.py` there and needs exit 0 and every `end` frame at 0 (`:93-96`).
- AC13: the python stage passes at the H5 head.

**Actual.** `source_copy` copies `src/` and `pyproject.toml` with `shutil.copytree` / `shutil.copy`. Both keep the file mode. In a reader tree the files are `0444`, so the copies are `0444` too, and the tests' own `write_text` on the copy raises `PermissionError`. Ten tests fail: R37, R38 (2), R47, R48 (3), R49 (2) and the import-linter R10 test. The full check in a reader therefore ends with `python exit=1`, and the acceptance run cannot complete. The check record in the inputs was made in the writable implementor tree, so it does not show this.

**Reproduction** (documented wrapper, this tree, serial, no `-n`):

```
cd TREE
PATH="$PATH:/opt/miniconda3/bin" …/dbtest_lock.sh --managed review -- env COVERAGE_FILE=W/selfcov/.coverage PYTHONDONTWRITEBYTECODE=1 \
  uv run --locked pytest -p xdist -p pytest_cov -p no:cacheprovider -q --tb=short --cov --cov-report=xml:W/selfcov/coverage.xml \
  tests/test_h5_static_tools.py tests/test_h1_integration.py \
  tests/test_h3_docs_freshness.py::test_r84_shared_check_stages_are_unchanged_and_docs_failure_stops
```

Literal output (tail):

```
tests/test_h5_static_tools.py:407: in test_r49_schedules_may_import_task_modules_for_type_checking_only
tests/test_h5_static_tools.py:359: in append
E   PermissionError: [Errno 13] Permission denied: '/private/var/folders/…/pytest-851/test_r49_schedules_may_import_0/copy/src/smi_tasks/schedules/allowance.py'
…
E   PermissionError: [Errno 13] Permission denied: '/private/var/folders/…/pytest-851/test_r10_an_unknown_module_in_0/copy/pyproject.toml'
FAILED tests/test_h5_static_tools.py::test_r37_an_import_that_breaks_a_contract_fails_and_names_it
FAILED tests/test_h5_static_tools.py::test_r38_monitoring_may_import_only_the_shared_responses_transport[smi_campaigns.responses-expected0]
FAILED tests/test_h5_static_tools.py::test_r38_monitoring_may_import_only_the_shared_responses_transport[smi_campaigns.store-expected1]
FAILED tests/test_h5_static_tools.py::test_r47_ingestion_to_monitoring_checks_direct_imports_only
FAILED tests/test_h5_static_tools.py::test_r48_review_app_must_not_import_the_parser_or_cli_adapters[smi_review.configuration.simulation-expected0]
FAILED tests/test_h5_static_tools.py::test_r48_review_app_must_not_import_the_parser_or_cli_adapters[smi_review.configuration.settings-expected1]
FAILED tests/test_h5_static_tools.py::test_r48_review_app_must_not_import_the_parser_or_cli_adapters[smi_review.configuration.entrypoints-expected2]
FAILED tests/test_h5_static_tools.py::test_r49_schedules_may_import_task_modules_for_type_checking_only[from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from smi_tasks.store import AcquisitionTasks-expected0]
FAILED tests/test_h5_static_tools.py::test_r49_schedules_may_import_task_modules_for_type_checking_only[from smi_tasks.store import AcquisitionTasks-expected1]
FAILED tests/test_h5_static_tools.py::test_r10_an_unknown_module_in_the_import_contracts_fails_the_imports_stage
10 failed, 39 passed, 1 warning in 18.07s
```

Tree modes (`ls -l`): `-r--r--r-- pyproject.toml`, `-r--r--r-- src/smi_costs/codes.py`, `dr-xr-xr-x src`.

Minimal probe without pytest (same two calls as the fixture):

```
$ PY - <<'EOF'   # copytree(TREE/src) + copy(pyproject.toml) into W/ro/copy, then write_text on the copy
0o444 0o444
PermissionError 13
```

**All instances.** Every test that uses `source_copy` and then writes: the ten tests above. `test_ac7_the_real_tree_keeps_all_eleven_contracts` uses the fixture but does not write, and it passes. The other tests of `tests/test_h5_static_tools.py` and the 3 non-H5 tests in the run pass in the reader. A second, wider run in the same reader (14 test files that use `tools/check.py`: `test_h5_static_tools`, `test_h1_corrections`, `test_h1_guard`, `test_h1_integration`, `test_h1_record`, `test_h1_round2/3/4/6`, `test_h3_docs_freshness`, `test_repository_checks`, `test_role_worktrees`, `test_role_worktrees_entry`, `test_role_worktrees_evidence`) ended with `10 failed, 1564 passed, 1 warning in 771.98s`: the same ten tests and no other. So the failure is specific to the new H5 tests, not a general property of the reader. I did not run the rest of the suite in the reader.

---

## H5-R1-L1-2 — The converted template-depth test (AC3) passes when the reader reads nothing

- Class tag: test-gap / spec-intent ("tests that assert the implementation's own reading")
- Severity: MAJOR
- Input: REAL. A tree without `npm ci --prefix tools` (this review tree is one); the same holds for any reader error reply.
- Location: `tests/test_h3_registries.py:1036-1048`; second instance `tests/test_h5_check_speed.py:363-372` (R35).

**Expected.** AC3: the test "measures a deterministic count of the work units of the template read … The count at depth 16000 is 2 × the count at depth 8000 (± 2)", and "the depths, the inputs and the functions under test stay unchanged". R41 says the same. At the base the function under test was `_string_facts` → `scan.js_facts` (`tests/h3_registry_scan.py:442-469`), which raises `JavaScriptReadError` when the reader replies with an error.

**Actual.** The converted test no longer calls `_string_facts` / `scan.js_facts`. It starts `node --import <spy> h3_js_scan.mjs <tools>` itself and reads only the last word of stderr. It never reads stdout. The reader reports "Acorn missing" (and syntax errors) as a JSON error reply with exit 0, so `check=True` does not see it. The spy then prints `steps 0` for every depth, and the assertion becomes `abs((0 - 0) - 2 * (0 - 0)) <= 2`. The test passes without one template being read. The function under test changed, and the count has no lower bound. With Acorn present the count is real (9 + 5 × depth), so the defect is only the missing guard.

**Reproduction 1** (count probe, `W/probe_ac3b.py`: the same spy and command as the test, with stdout shown):

```
$ PY W/probe_ac3b.py TREE TREE/tools          # this tree: tools/node_modules is absent
0 (0, '0', '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is missing from /Users/…/tree/tools/node_modules …
1 (0, '0', '{"error":{"kind":"acorn", …
$ PY W/probe_ac3.py TREE                       # depths of the test
8000 (0, 0.05, 'steps 0\n')
16000 (0, 0.05, 'steps 0\n')
$ PY W/probe_ac3b.py TREE <control checkout>/tools   # Acorn installed, read-only use
0 (0, '9', '{"files":[{"strings":[[10,1,"`"],[25,1,"x"]], …
8000 (0, '40009', …)
16000 (0, '80009', …)
```

**Reproduction 2** (the real tests, managed wrapper, this tree):

```
…/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -q --tb=line \
  tests/test_h3_registries.py::test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded \
  tests/test_h3_registries.py::test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion \
  tests/test_h3_registries.py::test_h3r3_c4_nested_template_lexes_as_one_token \
  tests/test_h3_docs_freshness.py::test_c5_doubling_the_base_chain_depth_keeps_time_bounded \
  tests/test_h5_check_speed.py::test_r35_the_converted_counts_are_deterministic
.FF..                                                                    [100%]
E   h3_registry_scan.JavaScriptReadError: the locked Acorn 8.15.0 package is missing from …/tree/tools/node_modules; install it with npm ci --prefix tools --ignore-scripts
FAILED tests/test_h3_registries.py::test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion
FAILED tests/test_h3_registries.py::test_h3r3_c4_nested_template_lexes_as_one_token
2 failed, 3 passed, 1 warning in 1.84s
```

The two neighbour tests, which still call `_string_facts`, fail because the reader cannot read. The converted test (first `.`) and R35 (last `.`) pass on the same reader.

**All instances.**
1. `tests/test_h3_registries.py:1042-1048`: no check of the reply, no `count > 0`.
2. `tests/test_h5_check_speed.py:363-372` (R35): `counts[0] - steps(0) == 2 * (steps(20) - steps(0))` is `0 == 0` on the same reply.
3. Not an instance: `test_c5_doubling_the_base_chain_depth_keeps_time_bounded` counts `_base_infos` calls of the unchanged functions; R35 pins `visits(50) == 100`, so that count is not empty.

---

## H5-R1-L1-3 — R10: a mypy configuration error does not fail the types stage for two reachable inputs

- Class tag: spec-intent (criterion met for one input kind only; catalog C3.5 config errors)
- Severity: MINOR
- Input: REAL (a commit that edits only `pyproject.toml`; a wrong value for a key that the contract itself names).
- Location: `tools/check.py:36-43` (`_TYPES`); test `tests/test_h5_static_tools.py:301-305`.

**Expected.** R10: "`pyproject.toml` `[tool.mypy]` with an unknown key … stage exits non-zero with the tool's message; no later stage runs."

**Actual.**
1. The row's own input (only `pyproject.toml` changes) passes: with no changed Python file the stage never starts mypy, so the unknown key is not seen. The R10 test passes only because it also changes `src/m.py`. AC6 does say that mypy is not called with 0 files; the two rows meet on this input and the code follows AC6, silently.
2. With a changed Python file, the stage detects only the text `Unrecognized option`. A wrong value for `follow_imports` or `ignore_missing_imports` (the two keys AC6 fixes) gives a mypy configuration message on stderr and exit 0. mypy then runs with its default for that key, not with the contract value.

**Reproduction** (`W/copy` = `git archive HEAD src tools pyproject.toml`, committed as the base; the stage command is `tools.check.types_command(BASE)`):

```
== R10: unknown mypy key, no changed Python file        ([tool.mypy] gains: no_such_option = true)
 1 file changed, 1 insertion(+)
exit 0
mypy 2.4.1: 0 changed Python files

== follow_imports = "bogus"   (tools/check.py also changed by one blank line)
exit 0
mypy 2.4.1: 1 changed Python files
Success: no issues found in 1 source file
pyproject.toml: [mypy]: follow_imports: invalid choice 'bogus' (choose from 'normal', 'silent', 'skip', 'error')

== ignore_missing_imports = "maybe"
exit 0
mypy 2.4.1: 1 changed Python files
Success: no issues found in 1 source file
pyproject.toml: [mypy]: ignore_missing_imports: Not a boolean: maybe

== control: no_such_option = true with a changed Python file
exit 2
pyproject.toml: [mypy]: Unrecognized option: no_such_option = True
```

**All instances.** The three passing cases above. The import-linter half of R10 (unknown module) exits 1 in every case that I tried.

---

## H5-R1-L1-4 — I5: the `smi_campaigns.responses` exception does not cover the `smi_monitoring` package module

- Class tag: spec-intent (near-miss, catalog C3.9)
- Severity: MINOR
- Input: SYNTHETIC (no file in the tree has this import today; it needs a new import in `src/smi_monitoring/__init__.py`).
- Location: `pyproject.toml` contract I5, `ignore_imports = ["smi_monitoring.** -> smi_campaigns.responses", "smi_monitoring.** -> smi_campaigns.responses.**"]`.

**Expected.** AC7 table, I5: source `smi_monitoring`, exception "imports of `smi_campaigns.responses` and its submodules". `docs/development.md` (import table): "I5 | `smi_monitoring` | `smi_campaigns` | imports of `smi_campaigns.responses`". R38: such an import "passes".

**Actual.** `smi_monitoring.**` matches only descendants. An import of `smi_campaigns.responses` in `smi_monitoring/__init__.py` breaks I5.

**Reproduction** (`W/copy`, the stage command `tools.check.imports_command()` with `PYTHONPATH=W/copy/src`):

```
a  :: smi_monitoring/__init__.py += import smi_campaigns.responses        => exit 1 ['I5']
g  :: smi_monitoring/store.py    += from smi_campaigns import responses    => exit 0 []
g2 :: smi_monitoring/store.py    += from smi_campaigns import store        => exit 1 ['I5']
```

**All instances.** Only I5. The I6 and I7 exceptions name single modules (`smi_runtime.cli`, `smi_ingestion.cli`) and behave as the contract says (probes b, c2, l, m in "Probes run").

---

## H5-R1-L1-5 — docs/development.md: the `--static` sentence now reads as a statement about `--parallel`

- Class tag: behaviour-change (doc drift, catalog C4.3)
- Severity: MINOR
- Input: REAL (tracked doc).
- Location: `docs/development.md:25`.

**Expected.** AC12 and R19: sentences about the check are rescoped so that they state the real behaviour. `--parallel` runs the `database`, `python` and `coverage` stages (`tools/check.py:120`, `:211-225`); only `--static` skips them.

**Actual.** The new `--parallel` sentence was put between the `--static` sentence and its continuation:

```
$ grep -n "asks for a parallel python stage" docs/development.md
25:To run the lint, type, import, documentation, catalog and Node module checks without PostgreSQL, use `uv run --locked python tools/check.py --static`. `--parallel` asks for a parallel python stage (see [parallel tests](#parallel-tests-and-worker-databases)). It does not run the `database`, `python` and `coverage` stages. The test prerequisites are deliberate. …
```

"It" now refers to `--parallel`: the text says that the option which asks for a parallel python stage does not run the python stage.

**All instances.** This sentence only. `tools/AGENTS.md:3` states both options correctly.

---

## POTENTIAL RISKS (no reproduction; cannot be accepted as findings)

1. **Changed-line coverage of the H5 diff has a margin of one line.** The coverage stage did not run in the check record (the python stage failed first). I measured it with the 14 test files above (serial, managed wrapper, real `--cov`) and the stage command against the ticket base: `tools/check.py (90.8%): Missing lines 79,181,193,199,203,210`, `Total: 66 lines, Missing: 6 lines, Coverage: 90.91%`, exit 0. With `tests/test_repository_checks.py` left out it is `89.39%`, exit 1 (line 220 is covered only by that file). The full suite can only add coverage, so this is not a failure today; one more uncovered changed line in `tools/check.py` fails the stage. Not measured: the stage against other bases (`HEAD~1` of each commit).
2. **CI duration.** The python stage is serial with coverage and took 3044.98 s in the check record on this machine; `.github/workflows/checks.yml` keeps `timeout-minutes: 30`. I have no CI measurement, before or after H5, so no claim.
3. **pip-audit step never executed here.** The export half works offline (53 pinned packages with the project left out). The `pip-audit --disable-pip --require-hashes` half needs the network and was not run; R39's exit code is unverified by me and by the tests (`test_r39_…` reads the workflow text only).
4. **Parallel mode and the plugin (`tests/worker_databases.py`) were reviewed by reading only.** The task forbids every `-n` run, so I ran none of the R2, R7, R14, R15, R25 (xdist), R30, R32, R43, R44 child tests. Note for the voters: `test_r14_without_createdb_…` replaces `role_can_create` with a stub and uses an unreachable DSN; the real refusal on a real role without CREATEDB is covered only by the separate SQL test `test_r14_the_privilege_check_reads_the_role_…`.

---

## Checked and found consistent (no finding)

- AC5: ruff with the seven rule sets and no ignores at the base gives 166 files with violations; the 166 per-file entries have exactly those codes (test files minus `S101`/`S603`). 0 mismatches. `ruff check src tests tools` exits 0 at the head.
- AC6 / R45 / R46 / renames: the real `tools/check.py --static` in a work copy exits 1 in `types` for an untracked `tools/h5_probe.py`; a deleted `tools/benchmark_retrieval.py` gives `0 changed Python files`; a renamed file is listed by its new path. All 189 Python files of `src/` and `tools/` given to mypy at once produce only ordinary type errors (164 errors in 30 files), no duplicate-module or package-base failure. At the H5 base the stage checks 2 files and passes.
- AC7: `lint-imports` at the head: 11 kept, 0 broken. Sixteen near-miss edits break the expected contracts (I1–I4 indirect, I6/I7 non-CLI modules and `__main__`, I8, I9 direct, I10 direct and through `smi_review.configuration`, I11 module-level, relative, function-level and package-root imports).
- AC8: a real `coverage.xml` made with the project's `[tool.coverage.run]` (`<source>src</source>`, `filename="pkg/m.py"`) is matched by the stage command (30.0 %, exit 1, missing lines printed; a changed test file is not counted). Subprocess lines are measured (`tools/check.py:229` hit through the R9 child).
- AC9 / R39: `uv export --locked --no-emit-project --format requirements-txt` lists 53 of the 54 lock packages; the missing one is the project itself. pip-audit was not run (network).
- AC11: stage order in `check.py`, `STAGES`, docs and both AGENTS.md files agree. `--para` exits 2 `INPUT_INVALID`. `tools/role_worktrees/acceptance.py` matches the new pytest command.
- AC2 lock observations: the unfiltered `pg_locks` reads in the two isolation modules are deliberate "any database" probes with `>=` assertions; not a finding.

---

## Probes run

All commands ran with `PYTHONDONTWRITEBYTECODE=1`; pytest always with `-p no:cacheprovider`; database tests only through `dbtest_lock.sh --managed review`, one at a time, never with `-n`.

1. Read in full: spec, contract, constraints, summary, decided list, check log, REVIEW.md; `tools/check.py`, `tests/worker_databases.py`, `tools/h1/evidence.py`, both H5 test files, the range diff of `docs/`, `pyproject.toml`, CI, AGENTS.md files and the five edited base tests. (The edge-case catalog was not opened; the contract rows cite its classes.)
2. `git diff --stat` of the range; `git diff 1f65007 HEAD -- <product paths>`: empty.
3. Types stage command at the ticket base in the tree: `mypy 2.4.1: 2 changed Python files`, `Success`, exit 0.
4. Imports stage command in the tree: `Contracts: 11 kept, 0 broken.`, exit 0.
5. `ruff check --no-cache src tests tools` in the tree: `All checks passed!`.
6. Ruff baseline exactness: `git archive` of the base into `W/base`, `ruff check --isolated --select E9,F,B,S,UP,SIM,PERF --output-format json`, compared with the entries: 166 files, 166 entries, 0 mismatches.
7. Real coverage XML through the coverage stage in a mini repository (`W/cov`): 30.0 %, exit 1, changed test file not counted.
8. Types stage in `W/copy`: unknown key with no Python change (exit 0); `follow_imports = "bogus"` (exit 0); `ignore_missing_imports = "maybe"` (exit 0); unknown key with a Python change (exit 2); unknown key in an override (exit 2); all 189 files changed (exit 1, 164 errors in 30 files, no fatal error). Finding 3.
9. Real `tools/check.py --static --base` in a full work copy `W/copy2`: R45 (exit 1 in `types`), R46 (`0 changed Python files`, imports kept; the run then stopped in `docs` only because the copy leaves out `examples/`, `.scratch/` and other paths), `--static --parallel` (same), `--para` (exit 2 `INPUT_INVALID`); `changed_python_files` after `git mv`: new path only.
10. Import near-miss edits in `W/copy` (22 runs): a `['I5']`, b `['I6','I7']`, c `I10` (+I7), c2 `['I6','I7']`, d `['I8']`, e `['I9']`, f `['I2','I3','I4']`, g kept, g2 `['I5']`, h/h2/h3/k `['I11']`, i/j `['I10']`, l `['I6','I7']`, m `['I7']`. Finding 4 is probe a. (In the first 16 runs my parser missed names followed by "(N ignored imports)"; a, b, c2 and g2 were run again with a correct parser.)
11. AC3 counts: `W/probe_ac3.py`, `W/probe_ac3b.py` (with and without Acorn). Finding 2.
12. Managed wrapper run 1 (5 tests, AC3): `2 failed, 3 passed`. Finding 2.
13. Managed wrapper run 2 (49 tests with `--cov`): `10 failed, 39 passed`. Finding 1.
14. Managed wrapper run 3 (14 files with `--cov`, 12 min 52 s): `10 failed, 1564 passed`. Finding 1 and potential risk 1.
15. Coverage stage command in the tree against the ticket base with the XML of run 2 (89.39 %, exit 1) and of run 3 (90.91 %, exit 0).
16. `shutil.copytree`/`copy` mode probe in `W/ro` (removed afterwards).
17. `uv export --locked --no-emit-project --format requirements-txt --output-file W/locked-requirements.txt`: exit 0, 53 of 54 lock packages.
18. `git grep` for `pg_locks`, old stage lists, `-n auto`, `maxfail`, `role_pytest`, check command mentions in docs.
19. Looked for the coverage XML named in the check log (`…/smi-h5-full-k591ap01/`): the directory no longer exists.

Not run, by the task's limits: any `-n` pytest (so no test of `tests/test_h5_check_speed.py` that starts an xdist child), the full suite, the full `tools/check.py` in the tree, the recorder, pip-audit.
After all probes `git status --short` in the tree is empty.
