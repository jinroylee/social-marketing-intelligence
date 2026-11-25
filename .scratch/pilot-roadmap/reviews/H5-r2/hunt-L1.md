# H5 round 2 — hunt L1 (spec intent)

Review head: tree `1de3732` (product files = `a22ed9e8db384429b816a57be612ac9196314618`). Ticket base `4a8935e760c37ac2005bd8591c96e0d0d074f918`. Correction range `1f65007..a22ed9e`.

4 candidates, all MINOR. No MAJOR or BLOCKER candidate found.

Probe conventions: `E=/Users/makinarocks/smi-h2/environments/review/68325c1f0eb147c8be8ab071c441e137` (the review role's locked environment), `TREE` = the read-only tree, `SC` = `OUT/scratch-L1`. Every probe ran with `PYTHONDONTWRITEBYTECODE=1`; all scratch repositories are under `SC`.

---

## H5-R2-L1-1 — mypy configuration diagnostics of a `[[tool.mypy.overrides]]` table do not fail the types stage

- **Class tag:** spec-intent (C3.5 config errors; class of H5-R1-C4). **Severity: MINOR.**
- **Input: REAL** (user path: an edit of `[tool.mypy]` in `pyproject.toml`, the same input kind as R10 and as accepted H5-R1-C4; no file in the tree has an overrides table today).
- **Not a re-report of C4:** C4 covered diagnostics of the top-level `[tool.mypy]` table (`Unrecognized option`, `invalid choice`, `Not a boolean`). New: the correction's pattern only matches the literal prefix `: [mypy]: `; mypy 2.4.1 prints per-module and file-level configuration diagnostics with other prefixes.
- **file:line:** `tools/check.py:44` (`re.search(r'^[^\n]+: \[mypy\]: ', err, re.MULTILINE)`).
- **Expected:** Contract R10 (`pyproject.toml` `[tool.mypy]` with an unknown key → "stage exits non-zero with the tool's message; no later stage runs"); binding addition of H5-R1-C4, Answerer decision (a): "**any** mypy configuration diagnostic fails the types stage with exit 2 and keeps the tool's message".
- **Actual:** five kinds of mypy configuration diagnostic leave the stage at exit 0. In the fourth kind mypy discards the whole `[tool.mypy]` table (`_parse_individual_file` returns `None`), so the stage passes with none of the contract configuration applied.
- **Reproduction** (for each case: a scratch Git repo with `src/m.py` = `VALUE = 1` committed, then changed to `VALUE: int = 2`; the stage command is the real one, `tools.check.types_command('HEAD')`, run in the repo with `PYTHONPATH=$TREE` and `MYPY_CACHE_DIR=$SC/mypycache`):

```
=== control                       [tool.mypy] no_such_option = true
exit 2
stderr: pyproject.toml: [mypy]: Unrecognized option: no_such_option = True

=== override-unknown-key          [[tool.mypy.overrides]] module = "pkg.*"; no_such_option = true
exit 0
stdout: mypy 2.4.1: 1 changed Python files
Success: no issues found in 1 source file
stderr: pyproject.toml: [module = "pkg.*"]:Unrecognized option: no_such_option = True

=== override-bad-value            [[tool.mypy.overrides]] module = "pkg.*"; follow_imports = "bogus"
exit 0
stderr: pyproject.toml: [module = "pkg.*"]:follow_imports: invalid choice 'bogus' (choose from 'normal', 'silent', 'skip', 'error')

=== override-no-module            [tool.mypy] strict = true; [[tool.mypy.overrides]] ignore_errors = true
exit 0
stderr: pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.

=== override-global-only          [[tool.mypy.overrides]] module = "pkg.*"; python_version = "3.12"
exit 0
stderr: pyproject.toml: [module = "pkg.*"]: Per-module sections should only specify per-module flags (python_version)

=== override-bad-pattern          [[tool.mypy.overrides]] module = "pk*g.x"; ignore_errors = true
exit 0
stderr: pyproject.toml: [module = "pk*g.x"]: Patterns must be fully-qualified module names, optionally with '*' in some components (e.g spam.*.eggs.*)
```

- **All instances found** (mypy 2.4.1 `mypy/config_parser.py`): per-module section diagnostics of `parse_section` (prefix `pyproject.toml: [module = "…"]:`), the two "Per-module sections should …" lines, the "Patterns must be fully-qualified" line, and the file-level `f"{config_file}: {err}"` line for `ConfigTOMLValueError` (lines 276, 365–396). A TOML syntax error has the same file-level form but cannot reach the types stage, because ruff fails the `lint` stage first.
- **Test gap:** `tests/test_h5_static_tools.py:389-396` parametrizes only top-level `[tool.mypy]` keys, so it asserts the pattern's reading, not "any configuration diagnostic".

---

## H5-R2-L1-2 — the documented dependency-audit command writes `locked-requirements.txt` into the tree

- **Class tag:** behaviour-change / doc drift (class of H5-R1-C8: files written into the tree by documented commands). **Severity: MINOR.**
- **Input: REAL** (the `bash` block of `docs/development.md`, added by H5).
- **Not a re-report of C8:** C8 named only the python-stage command (`.coverage`). This is a second documented H5 command with the same effect, not corrected in round 2.
- **file:line:** `docs/development.md:171-172`; compare `.github/workflows/checks.yml:47-48`.
- **Expected:** AC9 / R17 (`docs/development.md` names the CI-only audit step's command); binding line of H5-R1-C8 ("running the docs' printed stage command leaves no non-ignored file in the tree"); `tools/AGENTS.md` ("Keep checks read-only apart from normal tool caches").
- **Actual:** the docs print `--output-file locked-requirements.txt` (a path relative to the tree) and present the block as the CI step. The CI step writes to `"$RUNNER_TEMP/locked-requirements.txt"`. The file is not ignored, so after the documented command the tree is dirty; `tools/h1/recording.py:38-42,181` (`clean`, `status --porcelain --untracked-files=all`) then refuses a record.
- **Reproduction:**

```
$ cd $TREE; grep -n "locked-requirements" docs/development.md .github/workflows/checks.yml
docs/development.md:171:uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt
docs/development.md:172:uv run --locked pip-audit --disable-pip --require-hashes --requirement locked-requirements.txt
.github/workflows/checks.yml:47:          uv export --locked --no-emit-project --format requirements-txt --output-file "$RUNNER_TEMP/locked-requirements.txt"
.github/workflows/checks.yml:48:          uv run --locked pip-audit --disable-pip --require-hashes --requirement "$RUNNER_TEMP/locked-requirements.txt"
$ git check-ignore -v locked-requirements.txt; echo "check-ignore exit=$?"
check-ignore exit=1
```

In a scratch copy (`$SC/audit-copy`: the tree's `pyproject.toml`, `uv.lock`, `README.md`, `.gitignore`, committed), the first documented line run verbatim (plus `--offline`, `UV_CACHE_DIR=$SC/uvcache`):

```
export exit=0
Resolved 54 packages in 1ms
$ git status --porcelain
?? locked-requirements.txt
```

The second documented line (`pip-audit`) was not run: it needs the network.
- **All instances found:** this one block. The other H5 `bash` blocks write nothing into the tree: the python-stage command (corrected, `docs/development.md:94`), and the `diff-cover` line (`:161`, reads only).

---

## H5-R2-L1-3 — a new, unexecuted Python file in a new directory without `__init__.py` passes the coverage stage at 0 % coverage

- **Class tag:** spec-intent (C2.5 partial configuration; AC8 met for one input kind only). **Severity: MINOR.**
- **Input: REAL by user path** (a developer adds a new directory with Python files under `tools/` or `src/` and no `__init__.py`). No file in the tree is such a file today: every directory with tracked `.py` files under `src/` and `tools/` has an `__init__.py` (checked with `git ls-files`). If the voters read this as synthetic, MINOR still applies.
- **file:line:** `pyproject.toml:230-234` (`[tool.coverage.run]` `source = ["src", "tools"]`, no `include_namespace_packages`); `docs/development.md:164`.
- **Expected:** spec §Static tools 8 ("Coverage of changed lines (diff-cover): 90 % or more"); AC8 ("Below 90 % the stage fails and prints the uncovered changed lines"); the changed-file definition counts every Python file under `src/` and `tools/`, also untracked (H5-G-Q3), and the stage passes `--include-untracked`.
- **Actual:** coverage reports never-imported files only in directories that have an `__init__.py` (coverage 7.17.5, `find_python_files`, default `include_namespace_packages = false`). A new unexecuted file in a new plain directory gets no entry in `coverage.xml`; diff-cover prints `No lines with coverage information in this diff.` and the stage exits 0. The same 20 lines in a directory with an `__init__.py` fail at 0.0 %. The docs sentence at `:164` ("When no changed line of `src/` or `tools/` has coverage information, the stage passes") states the docs-only case, not this one.
- **Reproduction** (scratch repo: `[tool.coverage.run] source = ["src", "tools"]`, `relative_files = true`; `src/pkg/__init__.py`, `tools/keep.py`, `tests/test_a.py` committed as base; then untracked `tools/extra/run.py` with 20 assignment lines; `python -m pytest -p no:cacheprovider -p pytest_cov -q --cov --cov-report=xml:<xml> tests`, then the real `tools.check.coverage_command(<xml>, <base>)`). `patch = ["subprocess"]` was left out of the scratch configuration so that the probe writes nothing into the environment; it does not change which files are reported.

```
=== A: new directory tools/extra/ WITHOUT __init__.py, 20 new unexecuted lines
pytest exit=0
filename="keep.py" filename="pkg/__init__.py"
diff-cover 11.0.4
-------------
Diff Coverage
Diff: 6daf4b48542a75a79b00abcd9c20e71e87a08508..HEAD, staged, unstaged and untracked changes
-------------
No lines with coverage information in this diff.
-------------
coverage stage exit 0

=== B: same WITH __init__.py
pytest exit=0
filename="keep.py" filename="extra/__init__.py" filename="extra/run.py" filename="pkg/__init__.py"
diff-cover 11.0.4
-------------
Diff Coverage
Diff: 65ea8037b595a55290ab3d19e525a6d773d65fe6..HEAD, staged, unstaged and untracked changes
-------------
tools/extra/run.py (0.0%): Missing lines 1-20
-------------
Total:   20 lines
Missing: 20 lines
Coverage: 0.0%
-------------
Failure. Coverage is below 90%.
coverage stage exit 1
```

- **All instances found:** both source roots (`src`, `tools`) behave the same; only directories below the root are affected (files directly in `tools/` are reported). A configuration-only remedy exists (`[tool.coverage.report] include_namespace_packages = true`); not verified against the full suite.
- **Test gap:** `tests/test_h5_static_tools.py` rows R5, R6 and R8 feed diff-cover a hand-written Cobertura file (`cobertura()`, lines 71-81), so no test runs the real coverage measurement on a changed file that no test imports.

---

## H5-R2-L1-4 — the record has no path to a parallel python stage, so the known-limit remedy cannot bring a record to the 15-minute target

- **Class tag:** spec-intent (requirement partly done). **Severity: MINOR.**
- **Input: REAL** (`tools/check_record.py --base REV`, the contract's definition of "Record").
- **Touches decided points 1 and 2.** What is new: the decided points and the docs give the machine (Docker Desktop forwarder) as the reason and a native test PostgreSQL as the remedy. The code shows that the remedy does not reach the record: the recorder's command is fixed and has no `--parallel`, and `check_record.py` accepts no such option. After the PostgreSQL move, a record is still the serial run (3044.98 s in `H5-full-suite.log`, against the 900 s target).
- **file:line:** `tools/h1/recording.py:18` and `:216`; `tools/check_record.py:17-20`; `docs/development.md:99`.
- **Expected:** spec §Check speed 1 and 4 ("Run pytest in parallel … Target: a full check **record** in 15 minutes or less"); AC4 ("known limit on this machine **until** the owner moves PostgreSQL out of the Docker Desktop forwarder"); H5-N1 ("parallel stays available when asked for").
- **Actual:** parallel can be asked for only through a direct `tools/check.py --parallel`. The record always runs `uv run --locked python tools/check.py --base <sha> --events-file <frames>`. Neither `docs/development.md` nor `tools/AGENTS.md` says that a record cannot be parallel.
- **Reproduction** (import only; the recorder was not run):

```
$ cd $TREE; $E/bin/python -c "import inspect; from tools.h1 import recording; print('COMMAND =', recording.COMMAND); print('record', inspect.signature(recording.record))"
COMMAND = ['uv', 'run', '--locked', 'python', 'tools/check.py']
record (repo, *, base=None, label='', rerun=False, launch=<class 'subprocess.Popen'>)
$ sed -n 216p tools/h1/recording.py
        command = COMMAND + ['--base', selected, '--events-file', str(frames)]
$ grep -n "add_argument" tools/check_record.py
17:    parser.add_argument('--repo', type=Path, default=Path.cwd())
18:    parser.add_argument('--base')
19:    parser.add_argument('--label', default='')
20:    parser.add_argument('--rerun', action='store_true')
$ git diff --stat 4a8935e a22ed9e -- tools/h1/recording.py tools/check_record.py     (empty: unchanged by H5)
```

- **Note for the voters:** H5-B6 limits recorder edits to the stage list, so the smallest correction is a docs sentence (the record is always serial; the 15-minute target needs a later recorder change). Reject this if decided points 1–2 are read to cover the record path too.

---

## Probes that found nothing

1. **Static stages at the head, read-only tree, base `4a8935e`:** `ruff check src tests tools` → `All checks passed!`; `types_command` → `mypy 2.4.1: 2 changed Python files`, `Success`, exit 0; `imports_command` → `Contracts: 11 kept, 0 broken.`, exit 0; `tools/check_docs.py` → both lines passed, exit 0.
2. **Correction tests** (managed review wrapper, run `review-20261125184908-89545`): `tests/test_h5_static_tools.py` and `test_r41_the_template_count_fails_on_a_reader_error_reply` → 62 passed. `tests/test_h3_registries.py::test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` failed in this reader with `the locked Acorn 8.15.0 package is missing from …/tree/tools/node_modules`: the reader has no `npm ci` (R34 requires it), and this is the C3 correction working (before it, the test passed on the error reply). Not a finding.
3. **C5 class (exceptions that miss package modules):** I6/I7 exception sources `smi_runtime.cli` and `smi_ingestion.cli` are plain modules, not packages; I11's forbidden list equals the 12 real `smi_tasks` modules and subpackages; I5 now has both the package and the `.**` forms. No miss.
4. **C7 (option parsing):** `--static --parallel` in either order exits 2 with `INPUT_INVALID` before the guard (tests pass); docs and `tools/AGENTS.md` state it.
5. **C6 class (stale prose):** `git grep` for `check.py`, `ruff`, `serial`, `parallel` over `docs/`, `AGENTS.md` files and `tools/h1/AGENTS.md`: stage lists and option synopsis agree with `check.py` and `STAGES`. `README.md` was left out (round-1 scope line).
6. **Coverage data location:** coverage 7.17.5 serializes `data_file` as an absolute path into `COVERAGE_PROCESS_CONFIG`, so subprocess data stays beside `COVERAGE_FILE`.
7. **Worker DSN form:** no test or product code parses `SMI_TEST_DATABASE_URL` as a URL, so the plugin's key-value conninfo for workers breaks no reader (`git grep urlsplit|urlparse|postgresql://`).
8. **Changed-file list:** the base that reaches `types` and `coverage` is the guard's resolved commit (`resolve_base` → `commit`); deleted, renamed and untracked paths behave as the contract's definition says (tests R13, R45, R46 pass).
