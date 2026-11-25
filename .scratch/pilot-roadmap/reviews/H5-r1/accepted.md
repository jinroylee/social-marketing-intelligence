# H5 round 1: accepted findings (binding corrections)

Tally: reviews/H5-r1/tally.txt. Reviewer: fallback (Claude Fable 5.2 medium). Code head under review: 1f65007 (ticket base 4a8935e). Round 1 of at most 2 (harness lane): ALL accepted findings are corrected, including MINOR ones. The binding lines of each finding are binding; lines marked non-binding are suggestions you may replace. No shared root cause between the findings; C5's test needs C2's fixture fix. Order: C2 first (fixture), then C1, C3, C4, C5, C6, C7, C8 (C4 and C7 per the Answerer decision below).

## H5-R1-C1 — coverage stage fails on the H5 range: **REAL, BLOCKER** (own_repro=true) (severity BLOCKER)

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

## H5-R1-C2 — ten source_copy tests fail with PermissionError in a read-only tree: **REAL, MINOR** (own_repro=true) (severity MINOR)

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

## H5-R1-C3 — converted template-depth test passes when the reader reads nothing: **REAL, MINOR** (own_repro=true) (severity MINOR)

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

## H5-R1-C5 — I5 exception does not cover `smi_monitoring/__init__.py`: **REAL, MINOR** (own_repro=true) (severity MINOR)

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

## H5-R1-C6 — stale or misleading prose about the shared check: **REAL, MINOR** (own_repro=true) (severity MINOR)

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

## H5-R1-C8 — documented direct python-stage command leaves `.coverage` in the tree: **REAL, MINOR** (own_repro=true) (severity MINOR)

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

## H5-R1-C4 — invalid mypy configuration values do not fail the types stage: **REAL, MINOR** (own_repro=true) (severity MINOR; Answerer decision H5-R1-C4 (a))

Binding addition: the Answerer decided (a): any mypy configuration diagnostic fails the types stage with exit 2 and keeps the tool's message; mypy's own nonzero exit code still wins.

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

## H5-R1-C7 — `--static --parallel` drops `--parallel` silently: **PRODUCT DECISION** (own_repro=true; severity MINOR if accepted) (severity MINOR; Answerer decision H5-R1-C7 (a))

Binding addition: the Answerer decided (a): refuse `--static` with `--parallel` as invalid input (exit 2, the fixed INPUT_INVALID line, before the guard and any stage), and state in the docs that the two options cannot be combined. The correction instruction for 'reading (b)' below is the one to follow.

**CORRECTION INSTRUCTION (C7), only if the owner chooses reading (b):**
- **Behaviour:** `tools/check.py --static --parallel` exits 2 with `Parser.error`'s fixed `INPUT_INVALID` line (`tools/check_test_integrity.py:14-15`) before the guard runs. Use an argparse mutually exclusive group on the existing `Parser`.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_static_with_parallel_is_refused_as_invalid_input`.
  - Run `subprocess.run([sys.executable, str(ROOT/'tools/check.py'), '--static', '--parallel'], cwd=ROOT, capture_output=True, text=True)`, in the pattern of the existing `--stat` test at line 158.
  - Expected: `returncode == 2` and `INPUT_INVALID` in the output.
- **Scope:** the parser in `main` only. Document the refusal in `docs/development.md` and `tools/AGENTS.md`.
- **Reading (a)** needs at most a docs sentence that `--parallel` has no effect with `--static` (non-binding).

## Class and scope notes (coordinator)

- C8: use the docs variant (show the command with COVERAGE_FILE outside the tree); do NOT edit .gitignore (monitored configuration surface).
- Every new or changed line of tools/check.py counts for the C1 coverage measurement: re-measure with the stage command against 4a8935e760c37ac2005bd8591c96e0d0d074f918 after ALL corrections (C4 and C7 add lines to tools/check.py; their regression tests must cover them). The result must be at or above 90 percent.
- Do not run the recorder (blocked by the guard until the owner's approval); do not run the full suite; do not run parallel pytest.
