# H5 review round 1 — Validator vote (blind third voter)

role: validator · model: claude-opus-5-5 · generation: e2a9d5268bbe4bb69365ac7159c90053 · dispatch_id: H5-r1-validate

## Activation

```
$ pwd
/Users/makinarocks/smi-h2/sources/validator/e2a9d5268bbe4bb69365ac7159c90053/tree
$ git rev-parse HEAD
eee2e0aabfe772b2b168809598ce4c25934adf91      (= pinned SHA)
$ git branch --show-current
                                              (empty: detached reader)
$ git diff --quiet 1f650077004685dcb560074916f577f69f9588e0 HEAD -- src tests tools docs pyproject.toml .github; echo $?
0                                             (product paths equal the code head 1f65007)
```

Environment facts used below:
- The tree is read-only (`-r--r--r-- pyproject.toml`, `dr-xr-xr-x src`).
- The tree has no `.venv` and no `tools/node_modules`.
- Interpreter: the role environment `…/environments/validator/e2a9…/bin/python3` (coverage 7.17.5, as printed by `dbtest_lock.sh --managed validator -- uv run --locked python -c …`).
- Database runs went only through `dbtest_lock.sh --managed validator`, serially, with no `-n`.
- The validator database role has no CREATEDB. Because of this, 12 child-run tests of `tests/test_h5_check_speed.py` fail here with the AC2 fixed message. This is an environmental fact and not a candidate. Those tests call only `checks.pytest_command`/`checks.worker_count`, and both are covered.
- Probes and copies are in the scratchpad: `/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-validator-e2a9d5268bbe4bb69365ac7159c90053-tree/ab7b3487-60ed-48a2-96bb-a86d372665e9/scratchpad`.
- Mistake: one probe line wrote a stray copy of `src/smi_monitoring/__init__.py` to `/tmp/x`. I removed it at once. Nothing was written inside the tree.

---

## C1 — coverage stage fails on the H5 range: **REAL, BLOCKER** (own_repro=true)

Reproduction. The run used the python stage's own flags and the environment shape that the outer `check.py` makes for the stage: `COVERAGE_FILE` and `MYPY_CACHE_DIR` both set, and `SMI_CHECK_BASE` set. It ran every test file that executes code of the real `tools/check.py`, in-process or in a recorder-wrapper child:
- `test_h5_static_tools`, `test_h5_check_speed`, `test_h1_integration`, `test_repository_checks`, `test_role_worktrees_entry`, `test_h3_docs_freshness`.

I found these files with `git grep -n -E "tools\.check\b|ROOT ?/ ?'tools/check.py'|…" -- tests tools src`. No other module imports `tools.check`, and the recorder runs the real `check.py` only through these wrappers.

```
dbtest_lock.sh --managed validator -- env COVERAGE_FILE=$S/c1/.coverage MYPY_CACHE_DIR=$S/c1/mypy SMI_CHECK_BASE=4a8935e… \
  uv run --locked python -m pytest -p xdist -p pytest_cov -p worker_databases -p no:cacheprovider -q --tb=line --maxfail=0 \
  --continue-on-collection-errors --cov --cov-report=xml:$S/c1/coverage.xml <the 6 files>
-> 22 failed, 399 passed in 200.30s   (10 = C2 PermissionError; 12 = no CREATEDB for the validator role, see above)
$ python -c "…subprocess.run(tools.check.coverage_command(Path('$S/c1/coverage.xml'), '4a8935e760c37ac2005bd8591c96e0d0d074f918'))"
exit 1
tools/check.py (89.2%): Missing lines 79,172,181,193,199,203,210
tools/h1/evidence.py (100%)
Total:   66 lines   Missing: 7 lines   Coverage: 89.39%
Failure. Coverage is below 90%.
```

New evidence on the conflicting measurement:
- L1's 90.91 % run set `COVERAGE_FILE` only (see its command in the candidate), not `MYPY_CACHE_DIR`. So `_environment` saw an absent key, and line 172 (`os.environ.pop`) ran.
- In the real stage, `main()` sets both keys before pytest starts (`tools/check.py:158`), and the recorder keeps them (`tools/h1/recording.py:214` strips only `OVERRIDES`). So line 172 is not reached.
- Coverage measures a subprocess only when `COVERAGE_PROCESS_CONFIG` is inherited (`coverage/patch.py:118`), so a child that has a fresh env adds nothing.
- The failing tests touch only line 101 (`imports_command`) or `pytest_command`, and both are covered.
- So L3's 89.39 % is the faithful figure.

Limit: I did not run the full suite (forbidden). The claim that no other test executes these 7 lines rests on the grep above.

Severity: BLOCKER — "the check fails". AC8 says "Below 90 % the stage fails". R23 (`tools/check_record.py --base REV` at the H5 head) needs "a valid record with the AC11 stage list". With the ticket base, which is the documented record of R23/R33, the coverage stage exits 1. The input is REAL: the H5 head with its own ticket base.

**CORRECTION INSTRUCTION (C1).**
- **Behaviour to reach (AC8, R5, R23, AC13; binding):**
  - The coverage stage command passes at the fixed head against `4a8935e760c37ac2005bd8591c96e0d0d074f918`.
  - `COVERAGE_FAIL_UNDER` stays 90 (AC8).
- **Failing check to show first:** the stage command above on the focused XML: 89.39 %, exit 1.
- **Then commit tests in `tests/test_h5_static_tools.py`** that execute the 7 lines through the existing helpers `recorded_main` and `checks`:
  - `test_changed_python_files_without_git_raises_oserror`:
    - `monkeypatch.setattr(checks.shutil, 'which', lambda n: None)`.
    - `checks.changed_python_files(tmp_path, 'HEAD')` raises `OSError` (line 79).
  - `test_environment_removes_a_key_that_was_absent`:
    - `monkeypatch.delenv('H5_PROBE', raising=False)`.
    - Inside `with checks._environment(H5_PROBE='x'):` the value is `'x'`.
    - Afterwards `'H5_PROBE' not in os.environ` (line 172).
  - `recorded_main(monkeypatch, [], fail='lint')` gives `code == 2` and stages `['lint']` (line 181).
  - `recorded_main(..., fail='client_catalog')` gives `code == 2` and stops before `node` (line 210).
  - A run with `checks.shutil.which` returning `None` for `node`: `main([])` gives 1, prints `Node.js 22 or newer is required`, and no later stage runs (lines 193, 199).
  - A run whose `checks.__file__` points to `tmp_path/'tools/check.py'`, with no `tests/client/*.test.mjs` there: 1 and `Client module tests are missing.` (line 203). The H1 wrappers already use the `c.__file__=…` technique.
  - Then re-measure: the stage must exit 0.
- **Scope limits:**
  - Tests only.
  - Do not lower the threshold. Do not exclude lines (`# pragma: no cover`, `exclude_lines`); non-binding, but an exclusion defeats AC8.
  - If `tools/check.py` changes at all, its new lines count too: re-measure.
  - Keep `recorded_main` unchanged.

---

## C2 — ten source_copy tests fail with PermissionError in a read-only tree: **REAL, MINOR** (own_repro=true)

Reproduction. In the same managed run as C1, the same 10 tests fail. Each one fails at its `append`/`write_text` on the copy:

```
E   PermissionError: [Errno 13] Permission denied: '…/test_r37_an_import_that_breaks0/copy/src/smi_costs/codes.py'
… test_r38 ×2, test_r47, test_r48 ×3, test_r49 ×2 …
E   PermissionError: [Errno 13] Permission denied: '…/test_r10_an_unknown_module_in_0/copy/pyproject.toml'
```

Cause: `tests/test_h5_static_tools.py:349-354`. `shutil.copytree`/`shutil.copy` keep the 0444 modes of the reader tree. `test_ac7_the_real_tree_keeps_all_eleven_contracts` writes nothing and passes.

PRE-EXISTING class, measured in this tree:

```
dbtest_lock.sh --managed validator -- uv run --locked python -m pytest -p no:cacheprovider -q --tb=line tests/test_h3_registries.py
266 failed, 106 passed, 1 warning in 5.23s
  (by error type: 220 shutil.Error copying read-only files, 2 PermissionError, the rest Acorn missing)
```

The range changes only the AC3 test in that file. So the full check in a read-only reader already fails at the base. H5 adds 10 instances but does not change the outcome of any check: the writable implementor tree and CI pass these tests.

Severity: MINOR. R34 says "every stage runs; no tool needs an untracked download", and that is still true: the stage runs. AC13 ("Every existing test passes") does not cover new tests. The input is REAL (a managed read-only reader), but the outcome of the reader check is already a failure at the base. The tally may weigh this as MAJOR if it reads R34 as "the tests pass in a review copy". I do not, because that row's expected output names only stages and downloads.

**CORRECTION INSTRUCTION (C2).**
- **Behaviour to reach (R34; binding only for the new H5 tests):**
  - The `source_copy` copy is owner-writable whatever the source modes are, so the 10 tests pass in a read-only reader.
  - Copy without modes (`shutil.copytree(…, copy_function=shutil.copyfile)` and `shutil.copyfile` for `pyproject.toml`), or add `S_IWUSR` to every copied path afterwards.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_source_copy_is_writable_from_a_read_only_tree`.
  - Input: a `tmp_path` tree with `src/pkg/m.py` and `pyproject.toml` at 0o444, and directories at 0o555.
  - Call the copy logic of the fixture, factored as a plain function `copy_sources(root, target)` that the fixture calls.
  - Expected: `os.access(target/'src/pkg/m.py', os.W_OK)` and `os.access(target/'pyproject.toml', os.W_OK)` are true, and `append` succeeds.
  - Restore the modes in teardown so that `tmp_path` cleanup works.
- **Scope limits:**
  - Only the fixture in `tests/test_h5_static_tools.py`.
  - Do not edit `tests/test_h3_registries.py` or `tests/test_h3_docs_freshness.py`: the pre-existing class is out of scope (non-binding follow-up).
  - Do not change the tree's permissions.

---

## C3 — converted template-depth test passes when the reader reads nothing: **REAL, MINOR** (own_repro=true)

My probe ran the test's own spy and command, printing the reply (`$S/c3probe.py`):

```
tools = tree/tools (no node_modules):
0     exit 0 stderr 'steps 0\n' stdout {"error":{"kind":"acorn","message":"the locked Acorn 8.15.0 package is missing from …
8000  exit 0 stderr 'steps 0\n' stdout {"error":{"kind":"acorn", …
16000 exit 0 stderr 'steps 0\n' stdout {"error":{"kind":"acorn", …
tools = an empty directory: the same three error replies, steps 0
control, tools = control checkout tools (Acorn present): 0 -> steps 9, 8000 -> steps 40009, 16000 -> steps 80009, replies are string facts
```

So the assertion at `tests/test_h3_registries.py:1048` becomes `abs((0-0) - 2*(0-0)) <= 2`, and the test passes with no read. The same defect is in R35 (`tests/test_h5_check_speed.py:363-372`, `0 == 2*0`).

At the base, the test called `_string_facts` → `scan.js_facts`, which raises `JavaScriptReadError` on an error reply (`tests/h3_registry_scan.py:461-466`). The converted test bypasses that function. This goes against AC3: "the depths, the inputs and the functions under test stay unchanged", and the count must be of "the work units of the template read".

Severity: MINOR. The input is REAL (a tree without the locked Acorn, like this one, or any reader error reply). The wrong result is a vacuous pass. Today it comes together with failures of the sibling tests that still call `_string_facts`, so the suite outcome does not change. A reader regression that refuses only very deep templates would be hidden, but that input is synthetic today.

**CORRECTION INSTRUCTION (C3).**
- **Behaviour to reach (AC3, R41; binding):**
  - In `cost()`, parse `result.stdout` as JSON and fail on an `error` reply. Use `scan.JavaScriptReadError`, or assert there is no `'error'` key.
  - Assert that the reply holds the expected facts, the same facts `_string_facts(_c4_nested_template(depth))` returns: `[(1, '`'), (1, 'x')]`.
  - Assert `cost(8000) - base > 0`.
  - Apply the same reply check and the `> 0` check to `steps()` in R35.
- **Failing regression test first:** `tests/test_h5_check_speed.py::test_r41_the_template_count_fails_on_a_reader_error_reply`.
  - `import test_h3_registries as registries`.
  - `monkeypatch.setattr(registries.scan, 'JS_TOOLS', tmp_path)` (an empty directory, so the reader gives the Acorn error reply).
  - Expected: `registries.test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded()` raises (`AssertionError` or `scan.JavaScriptReadError`). At the head it returns normally, so the test fails.
- **Scope limits:**
  - Edit only the approved lines 1036–1048 of `tests/test_h3_registries.py` (H5-Q8 sign-off list) and R35 in `tests/test_h5_check_speed.py`.
  - Keep the depths, the inputs and the spy.
  - No change to `tests/h3_registry_scan.py` or `tools/h3_js_scan.mjs`.

---

## C4 — invalid mypy configuration values do not fail the types stage: **REAL, MINOR** (own_repro=true)

Setup: a writable copy (`git archive HEAD src tools pyproject.toml`, committed as the base) and the real `tools.check.types_command(BASE)`.

```
== A unknown key in [tool.mypy], only pyproject.toml changed      -> exit 0  "mypy 2.4.1: 0 changed Python files"
== B follow_imports = "bogus", tools/check.py changed (blank line) -> exit 0  "Success: no issues found in 1 source file"
     stderr: pyproject.toml: [mypy]: follow_imports: invalid choice 'bogus' (choose from 'normal', 'silent', 'skip', 'error')
== C ignore_missing_imports = "maybe", tools/check.py changed     -> exit 0
     stderr: pyproject.toml: [mypy]: ignore_missing_imports: Not a boolean: maybe
== D control: unknown key + changed file                          -> exit 2  "Unrecognized option: no_such_option = True"
== extra (new): follow_imports = "bogus", tools/benchmark_retrieval.py changed -> exit 1, "Found 66 errors in 11 files (checked 1 source file)"
```

The extra case is new evidence. With an invalid value, mypy falls back to its default `follow_imports = normal`. It then fails the stage on errors in 11 unchanged files, which breaks AC6 "An unchanged file is not checked". The cause is the same: `tools/check.py:43` detects only `Unrecognized option`.

Instance A is not a defect in my vote. AC6 says without ambiguity "When no changed Python file remains, the stage does not call mypy, passes and records 0 files" (also R6). That governs the docs-only input.

Severity: MINOR. R10 says "`[tool.mypy]` with an unknown key … stage exits non-zero with the tool's message", and its catalog class is C3.5 "config errors". A wrong value for the two keys that AC6 fixes is a REAL but rare input: an edit to `pyproject.toml`.

**CORRECTION INSTRUCTION (C4).**
- **Behaviour to reach (R10, AC6; binding):**
  - When mypy runs and writes any configuration diagnostic to stderr, the types stage exits 2 and keeps the tool's message. A configuration diagnostic is a line that matches `^[^\n]+: \[mypy\]: ` (for example `pyproject.toml: [mypy]: …`). This covers `Unrecognized option`, `invalid choice` and `Not a boolean`.
  - mypy's own nonzero code still wins.
  - Instance A stays as AC6 says: no mypy call.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_r10_an_invalid_mypy_option_value_fails_the_types_stage`.
  - Parametrize over `('follow_imports = "bogus"', 'invalid choice')` and `('ignore_missing_imports = "maybe"', 'Not a boolean')`.
  - Input: `Repo(tmp_path/'repo', {'pyproject.toml': '[tool.mypy]\n' + line + '\n', 'src/m.py': 'VALUE = 1\n'})`, then `repo.write('src/m.py', 'VALUE: int = 2\n')`, then `types_run(repo.path, repo.base)`.
  - Expected: `returncode == 2` and the text in `stderr`.
- **Scope limits:**
  - Only the `_TYPES` child text in `tools/check.py` and the new test. Its new lines must be covered (see C1).
  - No change to `[tool.mypy]` and no new variable.

---

## C5 — I5 exception does not cover `smi_monitoring/__init__.py`: **REAL, MINOR** (own_repro=true)

Setup: a writable copy of `src` and `pyproject.toml`, `PYTHONPATH=copy/src`, and the real `tools.check.imports_command()`.

```
== control                                                      exit 0 []
== a: smi_monitoring/__init__.py += import smi_campaigns.responses   exit 1 ['I5']
== b: smi_monitoring/store.py    += import smi_campaigns.responses   exit 0 []
```

The contract is at `pyproject.toml:271`: `ignore_imports = ["smi_monitoring.** -> smi_campaigns.responses", "smi_monitoring.** -> smi_campaigns.responses.**"]`. `**` does not match the package root. AC7 I5 says: source `smi_monitoring`, exception "imports of `smi_campaigns.responses` and its submodules". The same holds for R38. No module in the tree has this import today (`git grep smi_campaigns -- src/smi_monitoring/__init__.py` gives no hit).

Severity: MINOR. The input is SYNTHETIC, so MINOR at most (REVIEW.md): the import is not in the tree.

**CORRECTION INSTRUCTION (C5).**
- **Behaviour to reach (AC7 I5, R38; binding):**
  - An import of `smi_campaigns.responses` or of its submodules from any module of `smi_monitoring`, including the package module, keeps I5.
  - Add the two ignore entries `"smi_monitoring -> smi_campaigns.responses"` and `"smi_monitoring -> smi_campaigns.responses.**"` to the I5 `ignore_imports`.
  - Any other `smi_campaigns` target still breaks I5.
- **Failing regression test first:** extend `test_r38_monitoring_may_import_only_the_shared_responses_transport` with a module parameter.
  - New case: module `smi_monitoring/__init__.py`, target `smi_campaigns.responses`, expected `[]` and exit 0. It fails at the head with `['I5']`.
  - Keep `smi_monitoring/__init__.py` → `smi_campaigns.store` expected `['I5']`.
  - It uses `source_copy`, so it needs the C2 fixture fix to pass in reader trees.
- **Scope limits:** only the I5 `ignore_imports` in `[tool.importlinter]`. No other contract, no product module, and the "exactly the two named exceptions" rule of AC7 stays true.

---

## C6 — stale or misleading prose about the shared check: **REAL, MINOR** (own_repro=true)

```
docs/user-guide.md:1445-1452  "The shared local and CI command runs these checks: - Ruff lint for correctness and syntax - local documentation links
                               - physical ERD table coverage - relative instruction symlinks - one sanitized PostgreSQL preflight - pytest"
docs/user-guide.md:43         "The development tools add pytest and Ruff."
docs/development.md:482       "`uv run --locked python tools/check.py [--base REV] [--static]` first starts the same guard."   (no --parallel; tools/check.py:136)
docs/development.md:25        "… use `uv run --locked python tools/check.py --static`. `--parallel` asks for a parallel python stage (see …).
                               It does not run the `database`, `python` and `coverage` stages."   ("It" now reads as --parallel)
$ git diff 4a8935e 1f65007 -- docs/user-guide.md README.md | wc -l  ->  0
```

The code: `--static` alone skips the three stages (`tools/check.py:211-212`), and `--parallel` runs them. I confirmed this with `main(['--parallel'])`: the stages run through `database`, `python` and `coverage`.

Severity: MINOR, doc drift that misstates behaviour. R19 says "Sentences that state … the old stage list … rescoped or replaced". R18/AC12 say the docs show the stage list and the options of the code. The input is REAL (tracked docs). I exclude `README.md:48`: "include" is not an exhaustive list.

**CORRECTION INSTRUCTION (C6).**
- **Behaviour to reach (AC12, R18, R19; binding):**
  - `docs/user-guide.md:1445-1452` states the current 10-stage list with the 7 rule sets, or refers to the stage list in `docs/development.md`.
  - `docs/user-guide.md:43` names the dev tools of `[dependency-groups].dev`, or says "pytest, Ruff and the static tools of the check".
  - The `docs/development.md:482` synopsis is `[--base REV] [--static] [--parallel]`.
  - In `docs/development.md:25`, the `--static` sentence is directly followed by its continuation, for example "`--static` does not run the `database`, `python` and `coverage` stages.", and the `--parallel` sentence comes after it.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_r19_docs_state_the_current_check_and_options`.
  - Assert that `docs/user-guide.md` does not contain `Ruff lint for correctness and syntax` and does not contain `The development tools add pytest and Ruff.`.
  - Assert that `docs/development.md` contains `[--static] [--parallel]`.
  - Assert that the text right after the `--parallel` sentence on the `--static` line does not start with `It does not run`.
- **Scope limits:**
  - Docs and this test only. `tools/check_docs.py` must still pass.
  - Leave `README.md`.
  - The user guide is human documentation: write it in ASD-STE100 style (non-binding repository convention).

---

## C7 — `--static --parallel` drops `--parallel` silently: **PRODUCT DECISION** (own_repro=true; severity MINOR if accepted)

```
main(['--static','--parallel'])  -> exit 0 stages ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node']
main(['--parallel'])             -> exit 0 stages [... 'node', 'database', 'python', 'coverage']
```

I checked this with `inspect`, `Runner.run`, `which`, `subprocess.run` and `database_ready` controlled, as `tests/test_h1_integration.py` does.

The behaviour reproduces, but the contract does not settle the pair:
- **Reading (a): correct as is.** AC1 defines `--parallel` only as an argument of the python stage ("`tools/check.py --parallel` asks for a parallel stage"). AC11/R24 define `--static` exactly ("runs every stage except `database`, `python` and `coverage`"). The observed output meets both, and no row asks for a refusal.
- **Reading (b): REVIEW.md's "explicit user input silently dropped".** The pair is contradictory input and must be refused like other invalid input (R9, exit 2 `INPUT_INVALID`).

Which reading applies is intent. Neither the constraints (H5-N1 says only "parallel stays available when asked for") nor the decided list decide it.

**CORRECTION INSTRUCTION (C7), only if the owner chooses reading (b):**
- **Behaviour:** `tools/check.py --static --parallel` exits 2 with `Parser.error`'s fixed `INPUT_INVALID` line (`tools/check_test_integrity.py:14-15`) before the guard runs. Use an argparse mutually exclusive group on the existing `Parser`.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_static_with_parallel_is_refused_as_invalid_input`.
  - Run `subprocess.run([sys.executable, str(ROOT/'tools/check.py'), '--static', '--parallel'], cwd=ROOT, capture_output=True, text=True)`, in the pattern of the existing `--stat` test at line 158.
  - Expected: `returncode == 2` and `INPUT_INVALID` in the output.
- **Scope:** the parser in `main` only. Document the refusal in `docs/development.md` and `tools/AGENTS.md`.
- **Reading (a)** needs at most a docs sentence that `--parallel` has no effect with `--static` (non-binding).

---

## C8 — documented direct python-stage command leaves `.coverage` in the tree: **REAL, MINOR** (own_repro=true)

Setup: a minimal scratch project with the tree's `[tool.coverage.run]` (`source = ["src","tools"]`, `patch = ["subprocess"]`, `relative_files = true`), a copy of the tree's `.gitignore`, and one test that starts a subprocess.

```
$ env -u COVERAGE_FILE python -m pytest -p pytest_cov -p no:cacheprovider -q --cov
1 passed in 0.12s
$ ls -a        ->  .coverage  .git  .gitignore  pyproject.toml  src  tests  tools
$ git status --porcelain --untracked-files=all | grep -i cov   ->  ?? .coverage
$ (tree) git check-ignore -v .coverage .coverage.host.1 coverage.xml; echo $?   ->  1   (none ignored)
```

The command that `docs/development.md:93-95` prints is `uv run --locked pytest -p xdist -p pytest_cov -p worker_databases -q --tb=short --maxfail=0 --continue-on-collection-errors --cov`. Run from the repository root, it writes `.coverage` there. A non-ignored untracked file makes the recorder refuse with `DIRTY_TREE` (`tools/h1/recording.py:182,197`; `docs/development.md` "rejects nonignored untracked files").

Severity: MINOR. AC8 and R12 say "The coverage files are written under the run's temporary directory, not in the tree" and "nothing in the tree". `tools/AGENTS.md` says "coverage files stay in the temporary directory of the run". The input is REAL (a documented command), but the consequence comes only on the rare path of a direct run followed by a record.

**CORRECTION INSTRUCTION (C8).**
- **Behaviour to reach (AC8, R12; binding):** running the docs' printed stage command leaves no non-ignored file in the tree. Either:
  - show the command with `COVERAGE_FILE` set to a temporary path (for example `COVERAGE_FILE="$(mktemp -d)/.coverage" uv run --locked pytest …`); or
  - add `.coverage` and `.coverage.*` to `.gitignore`. Non-binding: `.gitignore` is a monitored configuration surface (`tools/h1/git_inputs.py:148`) and needs owner sign-off.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_r12_the_documented_python_stage_command_keeps_coverage_out_of_the_tree`.
  - Read the `bash` block of `docs/development.md` that contains `-p worker_databases`.
  - Assert that it sets `COVERAGE_FILE` outside the tree; or, for the `.gitignore` variant, assert that `git check-ignore .coverage .coverage.x` exits 0 at `ROOT`.
- **Scope limits:**
  - Docs, plus optionally `.gitignore`.
  - No change to `tools/check.py` (inside the check, `COVERAGE_FILE` is already set at `tools/check.py:158`).
  - Do not run the command inside a reader tree.

---

## Root causes

There is no shared root cause between the candidates. C5's regression test depends on C2's fixture fix to pass in read-only readers.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
