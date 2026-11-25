# H5 review round 1 — candidates (merged by the review lead)

Reviewer: fallback lead (claude-fable-5-2). Lenses: L1 and L3 (harness lane). Review head: tree HEAD `eee2e0aabfe772b2b168809598ce4c25934adf91` (product paths equal to code head `1f65007`). Baseline: `4a8935e760c37ac2005bd8591c96e0d0d074f918`.
Sources: `hunt-L1.md` (5 findings, 4 potential risks), `hunt-L3.md` (5 findings, 5 potential risks). 10 findings merged into 8 candidates. This file holds NO votes.

| ID | Lens | Proposed severity | Input | PRE-EXISTING | Title |
|---|---|---|---|---|---|
| C1 | L3 | BLOCKER | REAL | no | The new coverage stage may fail on the H5 range itself (changed-line coverage at or below the 90 % threshold) |
| C2 | L1 | BLOCKER | REAL | yes | Ten new H5 tests (source_copy fixture) fail with PermissionError in a read-only reader tree |
| C3 | L1+L3 | MAJOR (L1) / MINOR (L3) | REAL | no | The converted template-depth test (AC3) passes when the reader reads nothing (count 0 at every depth) |
| C4 | L1 | MINOR | REAL | no | R10: a mypy configuration error does not fail the types stage for two reachable inputs |
| C5 | L1 | MINOR | SYNTHETIC | no | I5: the smi_campaigns.responses exception does not cover the smi_monitoring package module (__init__.py) |
| C6 | L1+L3 | MINOR | REAL | no | Stale or misleading prose about the shared check after the change (user guide stage list, dev-tool list, check.py synopsis, misplaced --parallel sentence) |
| C7 | L3 | MINOR | REAL | no | `--static --parallel` silently drops the explicit `--parallel` (exit 0, no python stage, no message) |
| C8 | L3 | MINOR | REAL | no | The documented direct python-stage command writes coverage data (.coverage) into the tree, and .gitignore does not ignore it |

## C1 — The new coverage stage may fail on the H5 range itself (changed-line coverage at or below the 90 % threshold)

- Lens(es): L3 (finding H5-R1-L3-1); L1 reported the same measurement as a potential risk with a different result
- Tag: composition-order / behaviour-change
- Proposed severity: BLOCKER (if the stage fails with the full suite); the two hunters measured different results, see "Conflicting measurement"
- file:line: tools/check.py:79, 172, 181, 193, 199, 203, 210; threshold tools/check.py:24, :127-129
- Input: REAL
- PRE-EXISTING: no
- Baseline check (lead): `git show 4a8935e:tools/check.py` has no coverage stage, no diff-cover call and no `--parallel` (only `--static` at line 39, 85). The stage and the uncovered lines are new in the range.
- Decided list: Not on the decided list. Decided point 2 covers only the 15-minute target; decided point 10 covers only the recorder guard exit.

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L3-1: H5-R1-L3-1 — The new `coverage` stage fails on H5's own change (89.39 % < 90 %)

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

#### Conflicting measurement (hunter L1, reported as a potential risk, verbatim)

1. **Changed-line coverage of the H5 diff has a margin of one line.** The coverage stage did not run in the check record (the python stage failed first). I measured it with the 14 test files above (serial, managed wrapper, real `--cov`) and the stage command against the ticket base: `tools/check.py (90.8%): Missing lines 79,181,193,199,203,210`, `Total: 66 lines, Missing: 6 lines, Coverage: 90.91%`, exit 0. With `tests/test_repository_checks.py` left out it is `89.39%`, exit 1 (line 220 is covered only by that file). The full suite can only add coverage, so this is not a failure today; one more uncovered changed line in `tools/check.py` fails the stage. Not measured: the stage against other bases (`HEAD~1` of each commit).

L1 probes (verbatim):

14. Managed wrapper run 3 (14 files with `--cov`, 12 min 52 s): `10 failed, 1564 passed`. Finding 1 and potential risk 1.
15. Coverage stage command in the tree against the ticket base with the XML of run 2 (89.39 %, exit 1) and of run 3 (90.91 %, exit 0).

Merge note (lead, facts only): the two measurements differ in one line, `tools/check.py:172`. L3 measured 7 missing lines (89.39 %, exit 1) with a non-database subset; L1 measured 6 missing lines (90.91 %, exit 0) with 14 test files through the managed wrapper. Neither hunter ran the full suite. The staged check record did not reach the coverage stage.


## C2 — Ten new H5 tests (source_copy fixture) fail with PermissionError in a read-only reader tree

- Lens(es): L1 (finding H5-R1-L1-1); L3 listed the same observation as potential risk P5
- Tag: behaviour-change / test-gap
- Proposed severity: BLOCKER (L1) — L3 did not rate it (listed as an existing class)
- file:line: tests/test_h5_static_tools.py:349-354 (source_copy), :357-359 (append), :413-415
- Input: REAL
- PRE-EXISTING: yes for the class (the python stage already fails in a read-only reader at the baseline); the ten failing tests are NEW instances (the file does not exist at the baseline)
- Baseline check (lead): `git cat-file -e 4a8935e:tests/test_h5_static_tools.py` → not in the baseline (new file). The same pattern is at the baseline in other tests: `git grep -n "copytree\|shutil.copy" 4a8935e -- tests` → `tests/test_h3_registries.py:31, 33, 38, 341, 609, 1335`, `tests/test_h3_docs_freshness.py:1089` (copies that keep the 0444 mode and are then edited). L3 ran `tests/test_h3_registries.py` in this tree at the head: `266 failed, 106 passed` with `PermissionError` and missing-Acorn messages; the range changes only the timing test in that file.
- Decided list: Not on the decided list.

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L1-1: H5-R1-L1-1 — Ten new H5 tests fail in every read-only reader tree, so the python stage fails there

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

#### Same observation from hunter L3 (potential risk P5, verbatim)

- **P5 — Read-only managed sources.** In this managed review tree (files mode 0444) the `source_copy` fixture (`tests/test_h5_static_tools.py:350-354`, `shutil.copytree`/`shutil.copy` keep the modes) makes 10 new tests fail with `PermissionError` (R37, R38 ×2, R47, R48 ×3, R49 ×2, R10 imports). The existing H3 tests have the same property in this tree (`tests/test_h3_registries.py`: `266 failed, 106 passed`, with `PermissionError` and missing-Acorn messages), so this is an existing class and not an H5 regression; listed because R34 names review copies.


## C3 — The converted template-depth test (AC3) passes when the reader reads nothing (count 0 at every depth)

- Lens(es): L1 (finding H5-R1-L1-2) and L3 (finding H5-R1-L3-2)
- Tag: test-gap / spec-intent / behaviour-change
- Proposed severity: MAJOR (L1) / MINOR (L3)
- file:line: tests/test_h3_registries.py:1036-1048; second instance tests/test_h5_check_speed.py:363-372 (R35)
- Input: REAL (a tree without `npm ci --prefix tools`, such as this review tree)
- PRE-EXISTING: no
- Baseline check (lead): `git show 4a8935e:tests/test_h3_registries.py` lines 1036-1046: the baseline test calls `_string_facts(source)` (wall-time ratio), which raises when the reader replies with an error. The head test (lines 1036-1048) starts node itself and reads only the last word of stderr. `tests/test_h5_check_speed.py` is not in the baseline.
- Decided list: Not on the decided list (decided points 3 and 4 name other tests).

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L1-2: H5-R1-L1-2 — The converted template-depth test (AC3) passes when the reader reads nothing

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

#### Hunter finding H5-R1-L3-2: H5-R1-L3-2 — The converted template-depth test passes when the reader does not read at all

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


## C4 — R10: a mypy configuration error does not fail the types stage for two reachable inputs

- Lens(es): L1 (finding H5-R1-L1-3)
- Tag: spec-intent
- Proposed severity: MINOR
- file:line: tools/check.py:36-43 (_TYPES); tests/test_h5_static_tools.py:301-305
- Input: REAL
- PRE-EXISTING: no
- Baseline check (lead): `git show 4a8935e:tools/check.py` has no types stage and no mypy call; `git show 4a8935e:pyproject.toml` has no `[tool.mypy]`.
- Decided list: Not on the decided list.

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L1-3: H5-R1-L1-3 — R10: a mypy configuration error does not fail the types stage for two reachable inputs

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


## C5 — I5: the smi_campaigns.responses exception does not cover the smi_monitoring package module (__init__.py)

- Lens(es): L1 (finding H5-R1-L1-4)
- Tag: spec-intent
- Proposed severity: MINOR (synthetic input: MINOR at most)
- file:line: pyproject.toml, import-linter contract I5 `ignore_imports`
- Input: SYNTHETIC (no file in the tree has this import)
- PRE-EXISTING: no
- Baseline check (lead): `git show 4a8935e:pyproject.toml | grep -c importlinter` → 0. The contracts are new in the range.
- Decided list: Not on the decided list. Decided point 7 covers I9, I10, I11 and the smi_tasks seam, not the I5 exception pattern.

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L1-4: H5-R1-L1-4 — I5: the `smi_campaigns.responses` exception does not cover the `smi_monitoring` package module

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


## C6 — Stale or misleading prose about the shared check after the change (user guide stage list, dev-tool list, check.py synopsis, misplaced --parallel sentence)

- Lens(es): L3 (finding H5-R1-L3-3) and L1 (finding H5-R1-L1-5; the same as L3 instance 4)
- Tag: doc-drift
- Proposed severity: MINOR
- file:line: docs/user-guide.md:1445-1452; docs/user-guide.md:43; docs/development.md:482; docs/development.md:25; README.md:48 (weak)
- Input: REAL (tracked docs)
- PRE-EXISTING: no
- Baseline check (lead): The user-guide sentences are textually unchanged from the baseline (`git show 4a8935e:docs/user-guide.md` lines 43 and 1447), where they described the 7-stage check of that time; the range changed the check, not these sentences. The synopsis `[--base REV] [--static]` is at baseline `docs/development.md:390`, where `--parallel` did not exist. The `--parallel` sentence at `docs/development.md:25` is new in the range.
- Decided list: Not on the decided list.

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L3-3: H5-R1-L3-3 — Stale prose about the shared check that the change leaves behind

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

#### Hunter finding H5-R1-L1-5: H5-R1-L1-5 — docs/development.md: the `--static` sentence now reads as a statement about `--parallel`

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


## C7 — `--static --parallel` silently drops the explicit `--parallel` (exit 0, no python stage, no message)

- Lens(es): L3 (finding H5-R1-L3-4)
- Tag: composition-order
- Proposed severity: MINOR
- file:line: tools/check.py:136, 211-212, 222
- Input: REAL (two documented options)
- PRE-EXISTING: no
- Baseline check (lead): `git show 4a8935e:tools/check.py` has `--static` only (line 39); `--parallel` is new in the range.
- Decided list: Not on the decided list. Decided point 1 says `--parallel` is opt-in; it does not settle the pair with `--static`.

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L3-4: H5-R1-L3-4 — `--static --parallel` silently drops the explicit `--parallel`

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


## C8 — The documented direct python-stage command writes coverage data (.coverage) into the tree, and .gitignore does not ignore it

- Lens(es): L3 (finding H5-R1-L3-5)
- Tag: behaviour-change
- Proposed severity: MINOR
- file:line: docs/development.md:93-95; pyproject.toml [tool.coverage.run]; .gitignore
- Input: REAL (command printed in the docs); the command itself was not run by the hunter
- PRE-EXISTING: no
- Baseline check (lead): At the baseline the documented direct command is `uv run --locked pytest -q --tb=short` (`git show 4a8935e:docs/development.md` line 74), without `--cov`. The `--cov` command at head line 94 is new in the range. `.gitignore` is unchanged in the range.
- Decided list: Not on the decided list.

Expected, actual, reproduction(s) and all instances are in the hunter finding(s) below, verbatim.

#### Hunter finding H5-R1-L3-5: H5-R1-L3-5 — The documented python-stage command writes coverage data into the tree, and Git does not ignore it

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


## Not candidates: potential risks (no reproduction; cannot be accepted)

- L1 risks 2-4 and L3 risks P1-P4: see the "POTENTIAL RISKS" sections of `hunt-L1.md` and `hunt-L3.md` (guard does not protect the new gate configuration; CI 30-minute limit not measured; pip-audit step not run; worker database names near the 63-byte limit; inherited COVERAGE_* variables; parallel mode and the plugin reviewed by reading only, because `-n` runs are forbidden here). L1 risk 1 is merged into C1; L3 P5 is merged into C2.

## Dropped

None. No candidate is on the decided list.
