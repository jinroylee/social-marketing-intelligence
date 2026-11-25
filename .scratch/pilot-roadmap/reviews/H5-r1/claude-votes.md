# H5 review round 1 — blind votes (fallback review lead, claude-fable-5-2)

Two fresh blind voters per candidate (C1-C8). Each vote below is the voter's own file, verbatim (`votes/<candidate>-<voter>.md`). Candidates are in `candidates.md`; this file is not an input to any hunter or voter.

## C1 — voter claude-1

# C1 — vote of claude-1

Vote: REAL
Severity: BLOCKER (REVIEW.md: "the check fails"; AC8 gate fails on the H5 range, so AC13 / R23 cannot pass with the ticket base)
own_repro: true (focused subset; the full suite and the recorder were not run, as the brief forbids)

## Evidence

1. Probe A, the environment shape of the real python stage (`tools/check.py:158` always sets `MYPY_CACHE_DIR` and `COVERAGE_FILE` before pytest starts). Run in the tree at HEAD `eee2e0a`, review interpreter, no database fixture used:
   `PYTHONDONTWRITEBYTECODE=1 COVERAGE_FILE=$W/a/.coverage MYPY_CACHE_DIR=$W/a/mypy RUFF_CACHE_DIR=$W/ruff $PY -m pytest -p no:cacheprovider -p pytest_cov -q --maxfail=0 --basetemp=$W/a/tmp tests/test_h5_static_tools.py "tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default" tests/test_repository_checks.py "tests/test_h3_docs_freshness.py::test_r84_shared_check_stages_are_unchanged_and_docs_failure_stops" $W/probe/test_probe_python_fail.py --cov --cov-report=xml:$W/a/coverage.xml`
   -> `10 failed, 40 passed in 12.44s` (the 10 are the import-linter tree-copy tests, `PermissionError` on the read-only copy; they call only `imports_command()`, line 101, covered elsewhere).
   Then `tools.check.coverage_command(xml, '4a8935e7…')` run as a child:
   '''
   tools/check.py (89.2%): Missing lines 79,172,181,193,199,203,210
   tools/h1/evidence.py (100%)
   Total:   66 lines
   Missing: 7 lines
   Coverage: 89.39%
   Failure. Coverage is below 90%.
   exit 1
   '''
2. Probe B, the same command with `MYPY_CACHE_DIR` unset (`env -u MYPY_CACHE_DIR`): `Missing lines 79,181,193,199,203,210`, `Coverage: 90.91%`, `exit 0`. This explains the L1 / L3 conflict: line 172 (`os.environ.pop`) runs only when a variable was unset before `main()`. L1's 14-file run was not started by `check.py`, so the variable was unset; inside the real check it is always set, so 172 is not reachable and A is the real shape.
3. No other test can reach line 172 or the six others: `git grep` for `tools.check` / `checks.` in `tests` gives only the files of probe A, `test_h5_check_speed.py` (only `pytest_command`, `worker_count`) and the two recorder-wrapper tests. Those two stub every stage except `python` to 0 and their child keeps both variables (`tools/h1/recording.py:20` `OVERRIDES` does not strip them; `tools/role_worktrees/runtime.py:12` also not). They add only line 224, which my stand-in `test_probe_python_fail.py` covers (in-process `main()`, python stage exit 1). No test uses `delenv` on either variable.
4. Reachability: the failure needs the ticket base as comparison base (`check_record.py --base <ticket base>`, or the CI pull-request comparison). With the default `HEAD~1` at this HEAD the stage passes: `No lines with coverage information in this diff.`, `exit 0` (probe C). The staged record never reached the coverage stage (`== python exit=1`), so no run shows the stage passing on the range.
5. Limits: margin is one line (60/66 = 90.91 % passes). The claim that the full suite adds no covered line rests on the grep in point 3, not on a full run. `git status --short` in the tree after the probes: empty.

Scratch: `OUT/work-votes/C1-claude-1/` (`a/`, `b/`, `probe/test_probe_python_fail.py`).

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C1 — voter claude-2

# C1 — vote of claude-2

Vote: REAL
Severity: BLOCKER (REVIEW.md: "the check fails"; AC8 gate fails on the H5 range itself, so R23/AC13 cannot hold at the H5 head). Input is real: the tree, the ticket base, the documented stage command.

Evidence (own reproduction, own_repro=true):
1. Probe `OUT/work-votes/C1-claude-2/probe/run.sh set`, run through `dbtest_lock.sh --managed review`. It sets `MYPY_CACHE_DIR` and `COVERAGE_FILE` as `tools/check.py:158` does for the python stage, runs pytest with `--cov` on every test that executes the real `tools/check.py` in a measured process (`tests/test_h5_static_tools.py`, `test_h1_integration.py::test_R38_R39…`, `tests/test_repository_checks.py`, `test_h3_docs_freshness.py::test_r84…`) plus my stand-in `probe/test_c1_probe.py` (real `checks.main([])` with the python stage returning 1, covers line 224), then runs `tools.check.coverage_command(xml, 4a8935e…)`:
   '''
   10 failed, 40 passed, 1 warning in 15.88s
   tools/check.py (89.2%): Missing lines 79,172,181,193,199,203,210
   tools/h1/evidence.py (100%)
   Total:   66 lines   Missing: 7 lines   Coverage: 89.39%
   Failure. Coverage is below 90%.
   exit 1
   '''
   (The 10 failures are the import-linter source-copy tests in this read-only tree; they use only `imports_command()`.)
2. Same probe with `MYPY_CACHE_DIR` unset (`run.sh unset`): `Missing lines 79,181,193,199,203,210`, `Coverage: 90.91%`, `exit 0`. This reproduces hunter L1's number and explains the conflict: line 172 (`os.environ.pop`) runs only when a variable was absent before `_environment`. Inside the real python stage both variables are always set by the outer `check.py`, so L1's 90.91 % is an artefact of a shell without `MYPY_CACHE_DIR`; the stage itself gets 89.39 %.
3. Reading, for the tests I did not run: the two recorder-wrapper tests (`test_h1_integration.py::test_R44_R57…`, `test_role_worktrees_entry.py`) launch the child with `os.environ` minus `OVERRIDES` (`tools/h1/recording.py:20,214`), which does not contain `MYPY_CACHE_DIR` or `COVERAGE_FILE`, so their `main()` also restores through line 174. `git grep MYPY_CACHE_DIR -- tests` shows no test that removes it. The only failing-stage tests fail `types` (`test_h5_static_tools.py:132`) and `docs` (r84), so 181 and 210 stay uncovered; no test removes git, node or the client tests (79, 193, 199, 203).
4. Check record: `H5-full-suite.log` ends `== python exit=1`; no coverage stage ran, so nothing shows the gate passing on this range.

Limits, stated faithfully: I did not run the full suite or the recorder (forbidden). The two recorder-wrapper tests were replaced by an in-process stand-in, and "no other test covers the 7 lines" rests on `git grep` of the callers plus reading. The margin is one line (60/66 = 90.91 % would pass). The tree was left clean (`git status --short` empty).

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C2 — voter claude-1

# C2 — vote by claude-1

Vote: REAL
Severity: MINOR

Evidence (own reproduction at the review head, in the read-only review tree):
1. Tree modes: `-r--r--r-- pyproject.toml`, `dr-xr-xr-x src`, `-r--r--r-- src/smi_costs/codes.py`.
2. Probe without pytest (the fixture's two calls, `shutil.copytree(src)` + `shutil.copy(pyproject.toml)` into my work directory, then `write_text` on the copies). Literal output:
   `0o444 PermissionError 13` (copy/pyproject.toml)
   `0o444 PermissionError 13` (copy/src/smi_costs/codes.py)
3. Focused run through the managed wrapper, serial, no `-n`:
   `dbtest_lock.sh --managed review -- env COVERAGE_FILE=<W>/cov/.coverage PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -q --tb=line --basetemp=<W>/bt tests/test_h5_static_tools.py -k "r37 or r38 or r47 or r48 or r49 or r10 or ac7"`
   Literal tail: `10 failed, 3 passed, 32 deselected, 1 warning in 3.42s`.
   The 10 FAILED ids are those of the candidate (R37, R38 x2, R47, R48 x3, R49 x2, R10 import contracts), each with
   `PermissionError: [Errno 13] Permission denied: '.../copy/src/...py'` or `.../copy/pyproject.toml` (tests/test_h5_static_tools.py:349-359, :413-415).
4. Reachable: docs/development.md:738 says readers are read-only; tools/role_worktrees/acceptance.py:76-96 runs `tools/check.py` there and needs exit 0 for every `end` frame.

Why MINOR and not higher:
- The class is pre-existing and the reader python stage already fails without H5. My run of
  `... pytest -p no:cacheprovider -q --tb=line tests/test_h3_registries.py -x --maxfail=3` in the same tree gave
  `3 failed, 3 passed` (e.g. `test_csrf_literal_added_to_a_copy_of_api_mjs_fails`; that file uses the same copy-then-append
  pattern at :31-44 and the range changes only 11/9 lines of its timing test). I did not run that file at the baseline revision
  (no checkout allowed), and I did not inspect the cause of each of those 3 failures beyond the shared pattern.
- So H5 adds ten instances to an already-failing reader stage; it does not turn a passing check into a failing one.
- The cited rows are weak support: R34 expects "every stage runs; no tool needs an untracked download" (it is about locked
  installation, AC10), R25 says the wrapper "runs". Neither says the tests pass with 0444 sources. AC13 is met in the
  writable tree (check record: 4469 passed, 1 unrelated failure).
- The result is wrong only in read-only reader copies, not in the writable tree or CI.

Not run: the full suite, the full check, any `-n` run, the recorder (forbidden by the brief). I rely on the hunter for the
14-file run that shows no other failure in those files.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 — voter claude-2

# C2 — vote of claude-2

Vote: REAL
Severity: MINOR

Evidence (own reproduction at the review head, read-only review tree, serial, no `-n`):

1. Tree modes: `-r--r--r-- pyproject.toml`, `dr-xr-xr-x src`, `-r--r--r-- src/smi_costs/codes.py`. `tests/test_h5_static_tools.py` is not in the baseline (`git cat-file -e 4a8935e…:tests/test_h5_static_tools.py` → exit 128).
2. Probe without pytest (the two calls of `source_copy`, `tests/test_h5_static_tools.py:349-354`, into work-votes/C2-claude-2/probe/copy, then `write_text`):
   `src/smi_costs/codes.py 0o444 PermissionError 13`
   `pyproject.toml 0o444 PermissionError 13`
3. Focused run: `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -q --tb=line --basetemp=<work>/bt` on test_ac7_the_real_tree…, test_r37…, test_r10_an_unknown_module…, test_r47…:
   `E   PermissionError: [Errno 13] Permission denied: '…/bt/test_r47_ingestion_to_monitori0/copy/src/smi_ingestion/evidence.py'`
   `FAILED …::test_r37_an_import_that_breaks_a_contract_fails_and_names_it`
   `FAILED …::test_r10_an_unknown_module_in_the_import_contracts_fails_the_imports_stage`
   `FAILED …::test_r47_ingestion_to_monitoring_checks_direct_imports_only`
   `3 failed, 1 passed, 1 warning in 1.24s`
   I ran 4 of the 11 `source_copy` tests. The other 7 failures (R38 ×2, R48 ×3, R49 ×2) I take from the hunter; they use the same `append` call.
4. Requirement: `docs/development.md:738` ("Readers … are read-only") and `:677` with `tools/role_worktrees/acceptance.py:76,93-96` (the paired full check runs in the review and validator readers and needs exit 0 with every `end` frame at 0). The new tests cannot pass there. Input is REAL (the documented reader tree).

Why MINOR and not MAJOR or BLOCKER:
- No acceptance criterion fails and the check record (writable tree) passes. Contract R34 says "every stage runs; no tool needs an untracked download" (AC10): it is about locked installation, and the python stage does run. AC13 covers existing tests; these are new.
- The class exists before H5, so H5 does not change the reader's python-stage result. Own probe, same wrapper: `tests/test_h3_registries.py::test_csrf_literal_added_to_a_copy_of_api_mjs_fails` → `PermissionError: [Errno 13] … /repo/src/smi_review/static/client/api.mjs` (baseline `copy_tree`, lines 25-39); with `--maxfail=3` that file gave `3 failed, 3 passed`. A second test failed for a different reason (Acorn missing from `tools/node_modules` in this tree).
- I did not run the whole `test_h3_registries.py` file or the full suite; the `266 failed` figure is the lead's, not mine.
- The effect is ten more failing tests of an existing class in the reader, with a one-line remedy in the fixture (make the copy writable).

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C3 — voter claude-1

# C3 — vote of claude-1

Vote: REAL
Severity: MINOR
own_repro: true

## Evidence

Requirement. Contract AC3: the two tests "change their measurement method only"; "the depths, the inputs and the functions under test stay unchanged". H5-Q8: "change only the measurement method". `docs/development.md:431` (head): a missing Acorn package "make[s] the test fail with an error ... They never give an empty result."

Baseline (`git show "4a8935e...:tests/test_h3_registries.py"` 1036-1046): `cost()` calls `_string_facts(source)` -> `scan.js_facts`, which raises `JavaScriptReadError` on an error reply.
Head (`tests/test_h3_registries.py:1036-1048`): `cost()` starts node itself, reads only `result.stderr.split()[-1]`, never reads stdout and has no lower bound on the count. Same in `tests/test_h5_check_speed.py:363-372` (R35).

Own probe (no pytest, no database; the test's own spy and command, plus stdout; this tree has no `tools/node_modules`):
`cd <tree> && PYTHONDONTWRITEBYTECODE=1 python3 OUT/work-votes/C3-claude-1/probe.py <tree>`
'''
0 exit 0 stderr 'steps 0\n' stdout '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is'
8000 exit 0 stderr 'steps 0\n' stdout '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is'
16000 exit 0 stderr 'steps 0\n' stdout '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is'
head assertion: True
R35 assertion: True
baseline path js_facts raises: JavaScriptReadError the locked Acorn 8.15.0 package is missing from /Users/makin
'''
So the head assertion `abs((0-0) - 2*(0-0)) <= 2` and the R35 equation `0 == 2*0` hold when the reader reads nothing, while the baseline call path (`scan.js_facts`) raises on the same reader. The claim reproduces as stated: the function under test is bypassed and the test cannot fail on an error reply.

Severity reasoning (MINOR, not MAJOR/BLOCKER):
- The input is real but rare: a tree without `npm ci --prefix tools --ignore-scripts`, which the docs and CI require (`docs/development.md:7`, `.github/workflows/checks.yml:42`). In that tree the unchanged sibling tests that call `_string_facts` fail, so the check as a whole still fails; nothing is hidden at suite level.
- In the supported setup the count is real and doubles; the AC3 numeric criterion itself is met. The defect is the missing guard (no check of the reply / no `count > 0`) plus the doc sentence at `docs/development.md:431` that this one test no longer honours.

Not run: I did not run the pytest tests themselves (no need for the managed database wrapper), and I did not run the Acorn-installed control; for the control counts (9 / 40009 / 80009) I rely on the hunters' output.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C3 — voter claude-2

# C3 — vote of claude-2

Vote: REAL
Severity: MINOR

Evidence (own reproduction at the review head; `tools/node_modules` is absent in this tree):

1. Count probe (`OUT/work-votes/C3-claude-2/probe.py`: the same spy and node command as the test, with stdout shown):
'''
$ PYTHONDONTWRITEBYTECODE=1 /opt/miniconda3/bin/python3 OUT/work-votes/C3-claude-2/probe.py
0 exit 0 stderr 'steps 0\n' stdout '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is'
8000 exit 0 stderr 'steps 0\n' stdout '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is'
16000 exit 0 stderr 'steps 0\n' stdout '{"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is'
assertion True
'''
2. The real tests through the managed wrapper (first attempt `busy`, second attempt ran):
'''
dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -q --tb=line \
  tests/test_h3_registries.py::test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded \
  tests/test_h3_registries.py::test_h3r3_c4_nested_template_lexes_as_one_token \
  tests/test_h5_check_speed.py::test_r35_the_converted_counts_are_deterministic
FAILED tests/test_h3_registries.py::test_h3r3_c4_nested_template_lexes_as_one_token
1 failed, 2 passed, 1 warning in 9.22s
'''
The sibling that still calls `_string_facts` fails on the reader error; the converted test and R35 pass on the same reader with 0 steps.

Requirement: contract AC3 — the test "measures a deterministic count of the work units of the template read" and "the depths, the inputs and the functions under test stay unchanged"; R41 the same. Baseline (`git show 4a8935e:tests/test_h3_registries.py` 1036-1046) called `_string_facts` -> `scan.js_facts`, which raises on an error reply. Head (`tests/test_h3_registries.py:1036-1048`, `tests/test_h5_check_speed.py:363-372`) starts node itself, never reads stdout, and has no lower bound on the count, so `abs((0-0) - 2*(0-0)) <= 2` and `0 == 2*0` pass with no template read. REVIEW.md class: "Tests that pass because they assert the implementation's own reading".

Severity reasoning: the input is REAL (this tree), but it is a rare condition: the supported check environment has `npm ci --prefix tools` (R34), and there the count is real. In the failing condition the unchanged sibling tests fail, so the stage does not go green. The loss is the fail-closed guard of this one test, not a failed acceptance criterion. Hence MINOR, not MAJOR.

Not run by me: the control with Acorn installed (counts 9 / 40009 / 80009); for that I rely on the hunters. A first probe attempt with `uv run` failed (it could not create `.venv` in the read-only tree; nothing was written), so the probe ran with the plain interpreter.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C4 — voter claude-1

# C4 vote, voter claude-1

Vote: PRODUCT DECISION
Severity (if real): MINOR

Evidence (own probe at the review head; own_repro=true):
- Probe: `git archive HEAD src tools pyproject.toml` into OUT/work-votes/C4-claude-1/copy, committed as base; each case edits the copy and runs `tools.check.types_command(BASE)` with the main checkout's interpreter (mypy 2.4.1). Literal output:
'''
== A: unknown key, only pyproject.toml changed          -> mypy 2.4.1: 0 changed Python files / exit 0
== B: follow_imports bogus + tools/check.py blank line  -> pyproject.toml: [mypy]: follow_imports: invalid choice 'bogus' (choose from 'normal', 'silent', 'skip', 'error') / Success: no issues found in 1 source file / exit 0
== C: ignore_missing_imports maybe + py change          -> pyproject.toml: [mypy]: ignore_missing_imports: Not a boolean: maybe / Success: no issues found in 1 source file / exit 0
== D control: unknown key + py change                   -> pyproject.toml: [mypy]: Unrecognized option: no_such_option = True / exit 2
== E control: clean config + py change                  -> Success: no issues found in 1 source file / exit 0
'''
- The behaviour is as the hunter claims; all three passing cases reproduce. Cause: tools/check.py:37 starts mypy only when files exist, and :43 detects only the text `Unrecognized option`.
- The requirement does not settle it:
  - Case A: R10 ("`[tool.mypy]` with an unknown key ... stage exits non-zero") and AC6 / R6 / H5-G-Q4 ("when no changed Python file remains the types stage passes and records a count of 0 files"; "does not call mypy") meet on this input and give opposite results. The code follows the binding constraint.
  - Cases B and C: R10 names only "an unknown key". A wrong value is in the row's class (C3.5 config errors) but not in its text.
- Reading 1: R10 states a class. Any mypy configuration error must fail the types stage, also when only pyproject.toml changes. Then A, B and C are defects, and tests/test_h5_static_tools.py:301-305 asserts the implementation's reading (it adds a src/m.py change to make mypy run).
- Reading 2: R10 covers the unknown key only when mypy runs; AC6 and H5-G-Q4 control the 0-file case. Then the code is correct and nothing is a finding.
- Severity MINOR in Reading 1: the input is real but rare (a wrong edit of `[tool.mypy]`). For B and C on the real pyproject.toml, test_ac6_the_mypy_configuration_is_the_contract_configuration (tests/test_h5_static_tools.py:308-310) pins the two values, so the python stage of a full check would fail (read from the test code; not run). `--static` runs have no such net.
- Not run: the full check, any pytest, any database test.

{"candidate":"C4","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C4 — voter claude-2

# C4 — vote by claude-2

Vote: PRODUCT DECISION
Severity (if it were real): MINOR

Evidence (own probe; the hunter's output reproduces exactly):
Setup: `git archive HEAD src tools pyproject.toml uv.lock README.md` into OUT/work-votes/C4-claude-2/copy, committed as BASE,
`uv sync --locked` in the copy; each case runs `subprocess.run(tools.check.types_command(BASE))` in the copy (mypy 2.4.1).
'''
== A: unknown key (no_such_option = true), only pyproject.toml changed
mypy 2.4.1: 0 changed Python files
exit 0
== B: unknown key + tools/check.py changed by one blank line (control)
pyproject.toml: [mypy]: Unrecognized option: no_such_option = True
exit 2
== C: follow_imports = "bogus" (+ changed tools/check.py)
pyproject.toml: [mypy]: follow_imports: invalid choice 'bogus' (choose from 'normal', 'silent', 'skip', 'error')
Success: no issues found in 1 source file
exit 0
== D: ignore_missing_imports = "maybe" (+ changed tools/check.py)
pyproject.toml: [mypy]: ignore_missing_imports: Not a boolean: maybe
Success: no issues found in 1 source file
exit 0
'''
The behaviour is as claimed (tools/check.py:37-43). Whether it differs from the contract is not settled:
- Case A: R10 ("[tool.mypy] with an unknown key -> stage exits non-zero") and AC6/R6/H5-G-Q4 ("when no changed Python
  file remains, the stage does not call mypy, passes and records 0 files") give opposite results for the same input.
  Reading 1: R10 holds for every commit, so a config-only commit must fail. Reading 2: AC6 wins and R10 applies only
  when mypy runs (the code and the R10 test follow this). Neither the contract nor the constraints rank the two rows.
- Cases C/D: R10's concrete input is "an unknown key" only. Reading 1: the row's class (C3.5 config errors) covers any
  mypy configuration error, so a wrong value must fail. Reading 2: only the unknown key is required; mypy's message is
  still printed and mypy falls back to stricter defaults (normal / false), so no error is hidden.
If the owner takes reading 1, the severity is MINOR: a rare reachable input (an invalid [tool.mypy] edit), the tool's
message is still shown in cases C/D, and case A fails at the next commit that changes a Python file.
All probes ran; none was skipped. No database test and no pytest was run.

{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C5 — voter claude-1

# C5 — vote of claude-1

Vote: REAL
Severity: MINOR (synthetic input: no file in the tree has this import; REVIEW.md caps it at MINOR)

Evidence (own reproduction, own_repro=true):
- Requirement: contract AC7, row I5: source `smi_monitoring`, exception "imports of `smi_campaigns.responses` and its submodules"; R38: "`smi_monitoring` importing `smi_campaigns.responses` ... passes". No text limits the exception to submodules of `smi_monitoring`.
- Head: `pyproject.toml:271` `ignore_imports = ["smi_monitoring.** -> smi_campaigns.responses", "smi_monitoring.** -> smi_campaigns.responses.**"]`. `smi_monitoring.**` matches descendants only, not the package module.
- Probe: copy of `src/` and `pyproject.toml` under `work-votes/C5-claude-1/copy`; the stage code of `tools/check.py` `_IMPORTS` (`lint_imports_command(['--no-cache'])`), import-linter 2.17 (the locked version, from the control checkout's environment), `PYTHONPATH=copy/src`, cwd `copy`.
'''
clean copy                                                        => exit 0  Contracts: 11 kept, 0 broken.
smi_monitoring/__init__.py += import smi_campaigns.responses      => exit 1
  I5 monitoring has no campaign dependency except the shared Responses transport BROKEN (2 ignored imports)
  Contracts: 10 kept, 1 broken.
  -   smi_monitoring -> smi_campaigns.responses (l.7)
__init__.py += from smi_campaigns import responses                => exit 1, same line
__init__.py += from smi_campaigns.responses import ResponsesRoute => exit 1, same line
smi_monitoring/store.py += from smi_campaigns import responses    => exit 0  Contracts: 11 kept, 0 broken.
smi_monitoring/store.py += from smi_campaigns import store as _cs => exit 1  -   smi_monitoring.store -> smi_campaigns.store (l.221)
control: __init__.py import + added pattern "smi_monitoring -> smi_campaigns.responses" => exit 0  Contracts: 11 kept, 0 broken.
'''
- The `__init__.py` probe gave the same result in 3 runs. The control shows that the missing root pattern is the cause.
- Reachability: the real imports today are in `smi_monitoring/semantic/method.py` and `semantic/store.py` (submodules), and they pass. The failure needs a new import in `src/smi_monitoring/__init__.py`, which no file has. Effect: a false failure of the imports stage on an allowed import (fail-closed); no forbidden import is let through.
- Probe note: one earlier batch of probes ran while the scratch copy was read-only and its file edits failed; its results (including one `exit 0` for the `__init__.py` case) are discarded. The tree was not written (`git status --short` empty).

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C5 — voter claude-2

# C5 — vote by claude-2

Vote: REAL
Severity: MINOR (synthetic input: no file in the tree has this import; REVIEW.md caps it at MINOR)

Evidence (own reproduction, own_repro=true):
- Requirement: contract AC7 row I5: source `smi_monitoring`, forbidden `smi_campaigns`, exception "imports of
  `smi_campaigns.responses` and its submodules". R38: "`smi_monitoring` importing `smi_campaigns.responses` ... passes".
  `docs/development.md:142` gives the same exception with no limit to submodules of `smi_monitoring`.
- Code at head, `pyproject.toml:271`: `ignore_imports = ["smi_monitoring.** -> smi_campaigns.responses",
  "smi_monitoring.** -> smi_campaigns.responses.**"]`. `smi_monitoring.**` matches descendants only, not the package
  module `smi_monitoring` (`src/smi_monitoring/__init__.py`), which is in `source_modules`.
- Probe: copy of `src/` and `pyproject.toml` under OUT/work-votes/C5-claude-2/copy (nothing written in the tree),
  `PYTHONPATH=<copy>/src`, import-linter 2.17 (the pinned version) from an isolated uv environment, the same call as
  `tools/check.py` `_IMPORTS` (`lint_imports_command(['--no-cache'])`). One appended line for each case; literal output:
'''
--- a: smi_monitoring/__init__.py += import smi_campaigns.responses
exit=1
I5 monitoring has no campaign dependency except the shared Responses transport BROKEN (2 ignored imports)
Contracts: 10 kept, 1 broken.
-   smi_monitoring -> smi_campaigns.responses (l.7)
--- g: smi_monitoring/store.py += from smi_campaigns import responses
exit=0
I5 ... KEPT (3 ignored imports)      Contracts: 11 kept, 0 broken.
--- g2: smi_monitoring/store.py += from smi_campaigns import store
exit=1
I5 ... BROKEN (2 ignored imports)    -   smi_monitoring.store -> smi_campaigns.store (l.221)
--- restored copy
exit=0   I5 ... KEPT (2 ignored imports)   Contracts: 11 kept, 0 broken.
'''
- Result: the allowed import fails I5 only when it is in the package module. The hunter's cases a, g and g2 reproduce.
- Reachability: today only `smi_monitoring.semantic.method` and `smi_monitoring.semantic.store` import
  `smi_campaigns.responses`; `src/smi_monitoring/__init__.py` has no such import. The input is synthetic, and the
  failure direction is a false alarm (an allowed import is rejected), not a missed violation.
- Note: my first probe run did not apply the edits (the copied files were read-only); I made the copy writable and
  ran the probes again. The output above is from the second run.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 — voter claude-1

# C6 — vote by claude-1

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour; REVIEW.md scale)

Evidence (own reproduction at the review head, tree HEAD eee2e0a; range head 1f65007):

1. `sed -n '25p' docs/development.md` →
   "... use `uv run --locked python tools/check.py --static`. `--parallel` asks for a parallel python stage (see ...). It does not run the `database`, `python` and `coverage` stages."
   "It" follows the `--parallel` sentence. The code runs all three stages with `--parallel`; only `static` returns early (`tools/check.py`: `if static: return 0` before the `database` event; `pytest_command(..., parallel=parallel)`).
   Probe (psycopg stubbed, because the system python has no psycopg; no database, no pytest run):
   `python3 -c "... check.pytest_command(root, Path('/x/coverage.xml'), parallel=True)[1:]"` →
   `['-m', 'pytest', '-p', 'xdist', '-p', 'pytest_cov', '-p', 'worker_databases', '-n', '3', '--dist', 'loadgroup', '-q', '--tb=short', '--maxfail=0', '--continue-on-collection-errors', '--cov', '--cov-report=xml:/x/coverage.xml']`
   The sentence is new in the range (not pre-existing).
2. `sed -n '1445,1452p' docs/user-guide.md` → "The shared local and CI command runs these checks: - Ruff lint for correctness and syntax - local documentation links - physical ERD table coverage - relative instruction symlinks - one sanitized PostgreSQL preflight - pytest".
   The head runs 10 stages (`types`, `imports`, `coverage` are missing from the list) and the lint selects `E9, F, B, S, UP, SIM, PERF`. `docs/development.md:13-20` was rescoped for the same sentence; the user guide was not.
   `git grep -n "mypy\|import-linter\|diff-cover\|--parallel" -- docs/user-guide.md README.md` → no output.
3. `sed -n '43p' docs/user-guide.md` → "The development tools add pytest and Ruff." `pyproject.toml:18-28` dev group at the head: coverage, diff-cover, import-linter, mypy, pip-audit, pytest, pytest-cov, pytest-xdist, ruff (baseline: pytest and ruff only).
4. `sed -n '482p' docs/development.md` → "`uv run --locked python tools/check.py [--base REV] [--static]` first starts the same guard." `tools/check.py:136` adds `--parallel`; the synopsis omits it.
5. `README.md:48` "checks include lint, documentation consistency and PostgreSQL tests": "include" is not exhaustive; I do not count this instance.

Requirement: contract R18 (docs show the same values as `pyproject.toml`, `check.py` and `STAGES`), R19 (sentences that state the old stage list are rescoped or replaced), AC12; REVIEW.md "Docs ... that state behaviour the code no longer has"; root CLAUDE.md "Keep `docs/` aligned with ... the current implementation".
`git diff --stat 4a8935e 1f65007 -- docs README.md` → only `docs/development.md` changed, so instances 2 and 3 became stale through the range (the text is unchanged, the check changed).
Not on the decided list. Input is REAL (tracked docs). Instance 1 is the strongest; instances 2 to 4 are stale lists or omissions.
Note: the first probe attempt failed with `ModuleNotFoundError: No module named 'psycopg'`; the rerun stubbed that module. No database test and no pytest were run.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 — voter claude-2

# C6 — vote by claude-2

Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"; input is real, tracked docs)

Evidence (own reproduction at the review head, read-only):

1. `sed -n 25p docs/development.md` →
   "To run the lint, type, import, documentation, catalog and Node module checks without PostgreSQL, use `uv run --locked python tools/check.py --static`. `--parallel` asks for a parallel python stage (see ...). It does not run the `database`, `python` and `coverage` stages."
   "It" follows the `--parallel` sentence. Code: `tools/check.py:211` `if static: return 0`; with `--parallel` the run continues to `database`, `python` (`pytest_command(..., parallel=parallel)`, line 224) and `coverage` (line 227). The sentence is new in the range (baseline has no `--parallel`). Contract R24 gives the skip to `--static` only; R19/AC12 require rescoped sentences in `docs/development.md`.
2. `sed -n 482p docs/development.md` → "`uv run --locked python tools/check.py [--base REV] [--static]` first starts the same guard." `grep -n add_argument tools/check.py` → 135 `--static`, 136 `--parallel`, 137 `--base`, 138 `--events-file`. The synopsis omits `--parallel` (baseline line 390 has the same text; the option is new). Contract R18: docs show the same values as `check.py`.
3. `sed -n 1445,1452p docs/user-guide.md` → "The shared local and CI command runs these checks: - Ruff lint for correctness and syntax - local documentation links - physical ERD table coverage - relative instruction symlinks - one sanitized PostgreSQL preflight - pytest". Head stage order is guard, lint, types, imports, docs, client_catalog, node, database, python, coverage, and lint selects E9, F, B, S, UP, SIM, PERF. The list has no types, imports or coverage stage. `git show '4a8935e...:docs/user-guide.md' | grep -n "Ruff lint for correctness"` → `1447` (text unchanged; the range changed the check). R19: "the old stage list ... rescoped or replaced".
4. `sed -n 43p docs/user-guide.md` → "The development tools add pytest and Ruff." `pyproject.toml` dev group at head: coverage, diff-cover, import-linter, mypy, pip-audit, pytest, pytest-cov, pytest-xdist, ruff (baseline: pytest, ruff only).
5. `README.md:48` "checks include lint, documentation consistency and PostgreSQL tests": "include" is not exhaustive; I do not count this instance.

`git diff --stat 4a8935e 1f65007 -- docs README.md` → only `docs/development.md` changed; `docs/user-guide.md` was not updated.

Notes on strength: instances 1 and 2 are in `docs/development.md`, the document AC12 names, and instance 1 was introduced by the range. Instances 3 and 4 are in `docs/user-guide.md`, which AC12 does not name; they fall under R19 ("the old stage list") and REVIEW.md ("Docs ... that state behaviour the code no longer has"). No acceptance criterion fails and no run result is wrong, so not above MINOR.

Probe that did not run: an import of `tools/check.py` to print `pytest_command(parallel=True)` failed with `ModuleNotFoundError: No module named 'psycopg'` (plain python3, no project environment). I did not retry it with uv; the code statements above are from reading `tools/check.py:114-122` and `:205-227`. No pytest and no database test was run.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C7 — voter claude-1

# C7 — vote of claude-1

Vote: PRODUCT DECISION
Severity: MINOR (the severity it would have if it were ruled a defect: a rare reachable pair of two documented options, no wrong check result, no criterion fails)

## Evidence

1. The behaviour is as the hunter states; I reproduced it at the review head (own_repro=true).
   Probe: `OUT/work-votes/C7-claude-1/probe.py`, run from the tree as
   `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /opt/miniconda3/bin/python3 <probe>`.
   It calls the real `tools.check.main(argv)` with `inspect`, `Runner.run`, the node lookup and `database_ready` replaced, as `tests/test_h1_integration.py` does.
   `uv run` was not usable (the tree has no `.venv` and is read-only), so the probe stubs the `psycopg` import; no database code runs.
   Literal output:
   '''
   ['--static', '--parallel'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node'] has -n: False stderr: ''
   ['--parallel', '--static'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node'] has -n: False stderr: ''
   ['--static'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node'] has -n: False stderr: ''
   ['--parallel'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node', 'python', 'coverage'] has -n: True stderr: ''
   '''
   Cause: `tools/check.py:211-212` returns 0 for `static` before line 222 reads `parallel`. `--parallel` is new in the range (the baseline parser has `--static`, `--base`, `--events-file` only).
2. No cited requirement states the expected result for the pair.
   - AC11 / R24: "`--static` runs every stage except `database`, `python` and `coverage`." The pair obeys this.
   - AC1 / H5-N1: "`tools/check.py --parallel` asks for a parallel stage: `-n ...`". It describes how the python stage runs, not that the stage must run.
   - R9 (`INPUT_INVALID`) covers abbreviated flags only. No contract row, constraint or decided point names the pair.
   - `docs/development.md:25` and `tools/AGENTS.md:3` describe each option alone; neither says which one wins.
   - REVIEW.md names "explicit user input silently dropped or overridden by derived or default behaviour". Here another explicit option, not a derived or default value, makes the option inapplicable.
3. The two readings:
   - (a) `--parallel` only modifies the python stage. With `--static` there is no python stage, so there is nothing to apply; exit 0 with the static stages is correct (AC11 holds), and the result of the check is not wrong.
   - (b) An explicit option that cannot apply must not be dropped silently: the pair must be refused (exit 2 `INPUT_INVALID`) or at least reported. Then the code is wrong and a test for the pair is missing.
   The spec, the contract and the constraints do not settle which reading is intended.

{"candidate":"C7","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C7 — voter claude-2

# C7 — vote of claude-2

Vote: NOT REAL
Severity (if it were real): MINOR

## Evidence
The behaviour is as the hunter describes, but the cited requirements do not make it a difference.
Own probe (`OUT/work-votes/C7-claude-2/probe.py`): the real `tools.check.main` at the review head, with `inspect`,
`Runner.run`, `database_ready` and the Node lookup controlled as in `tests/test_h1_integration.py`. `psycopg` is a stub
module: the tree has no `.venv` and `uv run --locked` could not create one (Permission denied); only `database_ready`
uses it, and the probe replaces that. `PYTHONDONTWRITEBYTECODE=1 /opt/miniconda3/bin/python3 <probe.py>` prints:
'''
['--static', '--parallel'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node'] has -n: no python stage
['--parallel', '--static'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node'] has -n: no python stage
['--parallel'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node', 'python', 'coverage'] has -n: True
['--static'] exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node'] has -n: no python stage
'''
- AC11 is unconditional: "`--static` runs every stage except `database`, `python` and `coverage`"; R24 gives the same
  list. The pair gives exactly that list, so the code does what AC11 requires.
- AC1 / H5-N1 define `--parallel` as the mode of the python stage ("asks for a parallel stage: `-n … --dist
  loadgroup`"), not as a request that the stage runs. Probe line 3 shows that it applies when the stage runs.
- No AC, edge-case row, constraint or doc sentence requires exit 2 `INPUT_INVALID` for the pair; R9 covers abbreviated
  flags only. The hunter's expected result is an inference, not a cited requirement.
- The REVIEW.md class is input "overridden by derived or default behaviour". Here a second explicit option, whose
  documented effect is to remove the stage (`docs/development.md:25`), makes the modifier moot.
- A message or refusal for the pair is an added diagnostic (REVIEW.md "Not a finding").
If the owner reads AC1 as "the pair must be refused", it is a rare input with no wrong result in the stages that
run: MINOR.

{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C8 — voter claude-1

# C8 — vote of claude-1

Vote: NOT REAL
Severity (if it were real): MINOR

Evidence:
1. The mechanism is true. Own probe in a scratch Git repository (OUT/work-votes/C8-claude-1/repo) with the tree's `.gitignore` and the verbatim `[tool.coverage.run]` block of `pyproject.toml:230-234`, `COVERAGE_FILE` unset:
   `$PY -m pytest -p xdist -p pytest_cov -p no:cacheprovider -q --tb=short --maxfail=0 --continue-on-collection-errors --cov`
   '''
   1 passed in 0.17s
   --- git status --porcelain
   ?? .coverage
   --- git check-ignore -v .coverage
   check-ignore exit=1
   '''
   In the review tree: `git check-ignore -v .coverage` -> exit 1. `tools/h1/recording.py:38-50` `clean()` returns False for a `??` path outside the output prefixes, so the recorder would return DIRTY_TREE (read, not run).
2. Probe limits: `-p worker_databases` was left out and the project interpreter of the control checkout was called directly (no `uv run`), so that nothing is written in the read-only tree and no database is touched. The documented command itself was not run in the tree.
3. The cited requirements do not cover the direct command. Each one is scoped to the `tools/check.py` run:
   - Contract AC8: "The full run measures coverage ... The coverage files are written under the run's temporary directory, not in the tree"; "Full check" is defined as `uv run --locked python tools/check.py`.
   - `tools/AGENTS.md:3`: "`check.py` runs ... caches and coverage files stay in the temporary directory of the run".
   - `docs/development.md:98` and `:164`: "The stage also writes the coverage XML into the temporary directory of the run"; "The coverage files stay in the temporary directory of the run".
   At the head these hold: `tools/check.py:158` sets `COVERAGE_FILE=<run>/.coverage`, and `tests/test_h5_static_tools.py:136` and `:334` pin it.
4. `docs/development.md:91-95` gives the block as a description of the stage ("It runs pytest ... with the options of this command"). No sentence states that the direct command leaves the tree clean, so no doc sentence misstates behaviour.
5. No existing caller changed. The baseline direct command `uv run --locked pytest -q --tb=short` is still at `docs/development.md:74` and has no `--cov`; the `--cov` block is a new, opt-in command. The class "existing callers whose behaviour changed" does not apply.
6. What stays is a usability gap: a reader who runs the printed block gets an untracked `.coverage` that Git does not ignore, and the recorder then refuses until the file is removed. A `.gitignore` entry or a doc note would remove it. By REVIEW.md that is a cleanup wish, not a difference from the spec, the contract or a documented interface. If the tally reads AC8 as covering every printed form of the stage command, the severity is MINOR (no acceptance criterion fails for the full check; the check does not fail).

{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C8 — voter claude-2

# C8 — vote by claude-2

Vote: REAL
Severity: MINOR

Evidence (own reproduction, own_repro=true):
- The claimed behaviour reproduces. I exported the review head (eee2e0a) with `git archive` into
  OUT/work-votes/C8-claude-2/copy, committed it in a new repository there (clean status), and ran the command of
  docs/development.md:93-95 as printed, limited to one test without a database, with COVERAGE_FILE unset
  and the venv outside the tree:
  `uv run --locked pytest -p xdist -p pytest_cov -p worker_databases -q --tb=short --maxfail=0 --continue-on-collection-errors --cov -p no:cacheprovider tests/test_h3_registries.py -k test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded`
  '''
  TOTAL                                                   18438  15563    16%
  1 passed, 371 deselected in 1.85s
  --- status:            (git status --porcelain)
  ?? .coverage
  -rw-r--r--@ 1 makinarocks  staff  69632 Nov 25 18:12 .coverage
  check-ignore exit=1    (git check-ignore -v .coverage)
  '''
- Cause: only tools/check.py:158 sets `COVERAGE_FILE=<temporary>/.coverage` and check.py:122 adds
  `--cov-report=xml:<temporary>/coverage.xml`; the printed command has neither. `.gitignore` has no `.coverage` entry
  and is unchanged in the range. The `--cov` block is new in the range (baseline line 74: `pytest -q --tb=short`).
- Consequence (read, not run): tools/h1/recording.py:42,180 calls `git status --porcelain=v1 --untracked-files=all`
  and returns `DIRTY_TREE`; docs/development.md:597 "It rejects nonignored untracked files".
- Why only MINOR: AC8 ("the full run ... coverage files are written under the run's temporary directory") and
  tools/AGENTS.md:3 are about the check.py run, and check.py obeys them; no acceptance criterion fails and the check
  does not fail. The difference is doc drift: docs/development.md:91-98 says the stage "runs pytest ... with the
  options of this command" and that coverage output goes to the temporary directory, but the printed block, run by
  a reader, writes a nonignored `.coverage` in the tree. The baseline direct command (line 74) is unchanged, so no
  existing caller changed behaviour.
- Not probed: the `.coverage.*` child files of `patch = ["subprocess"]` (my single test starts no subprocess), the
  full suite, and the recorder (not allowed to run).

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## Votes (jsonl)

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
