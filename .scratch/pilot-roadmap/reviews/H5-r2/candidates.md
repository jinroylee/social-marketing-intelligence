# H5 review round 2 — candidates

Review head: tree `1de3732869a716864b6eff37875104ed90e2695e` (product files equal the code head `a22ed9e8db384429b816a57be612ac9196314618`).
Correction range: `1f650077004685dcb560074916f577f69f9588e0..a22ed9e`. Ticket baseline for PRE-EXISTING tags: `4a8935e760c37ac2005bd8591c96e0d0d074f918`.
Lane: harness (lenses L1 and L3). Hunt files: `hunt-L1.md` (4 findings), `hunt-L3.md` (2 findings).
Merge result: 6 hunter findings → 4 candidates. PRE-EXISTING: 0. Dropped as decided: 0. No votes in this file.

| ID | Hunter findings | Lens(es) | Class tag | Proposed severity | Input | PRE-EXISTING |
|----|-----------------|----------|-----------|-------------------|-------|--------------|
| C1 | H5-R2-L1-1, H5-R2-L3-1 | L1, L3 | spec-intent / behaviour-change (class of H5-R1-C4) | MINOR | real (user path) | no |
| C2 | H5-R2-L1-2, H5-R2-L3-2 | L1, L3 | doc-drift (class of H5-R1-C8) | MINOR | real | no |
| C3 | H5-R2-L1-3 | L1 | spec-intent | MINOR | real by user path (no such file in the tree today) | no |
| C4 | H5-R2-L1-4 | L1 | spec-intent | MINOR | real | no |

Baseline checks (review lead, `git show 4a8935e760c37ac2005bd8591c96e0d0d074f918:<path>`):

- C1: `tools/check.py` at the baseline has no mypy text (`grep -c -i mypy` → `0`): the types stage is new in H5. Not PRE-EXISTING.
- C2: `docs/development.md` at the baseline has no `locked-requirements` or `pip-audit` text (`0`), and `.github/workflows/checks.yml` has no `locked-requirements` (`0`). Not PRE-EXISTING.
- C3: `pyproject.toml` at the baseline has no `[tool.coverage…]` table and no `diff-cover` (`0`); `tools/check.py` has no coverage stage (`0`). Not PRE-EXISTING.
- C4: `tools/check.py` at the baseline has no `parallel` text (`0`). `tools/h1/recording.py` and `tools/check_record.py` are unchanged in `4a8935e..a22ed9e` (empty `git diff --stat`), but the claimed gap is between the H5 requirement and the H5 option, which do not exist at the baseline. Not PRE-EXISTING.

Decided list (`inputs/H5-decided.md`): C1, C2 and C3 are not on it. C4 touches decided points 1 and 2; it is kept because it brings new evidence (stated in C4).

---

## C1 — mypy configuration diagnostics of a `[[tool.mypy.overrides]]` table do not fail the types stage; one of them failed the stage before the C4 correction

- **Merged from:** H5-R2-L1-1 (L1), H5-R2-L3-1 (L3).
- **Class tag:** spec-intent; behaviour-change (regression in a correction); class of accepted H5-R1-C4.
- **Proposed severity:** MINOR (both hunters).
- **Input:** REAL by user path: an edit of the `[tool.mypy]` subtree of `pyproject.toml` (the same input kind as contract row R10 and as H5-R1-C4). No file in the tree has an overrides table today.
- **PRE-EXISTING:** no.
- **file:line:** `tools/check.py:44` (`_TYPES` child), comment at `tools/check.py:42-43`; tests `tests/test_h5_static_tools.py:389-396`.
- **Expected:**
  - Contract R10: "`pyproject.toml` `[tool.mypy]` with an unknown key … stage exits non-zero with the tool's message; no later stage runs".
  - Binding addition of H5-R1-C4 (`inputs/H5-r1-accepted.md`): "any mypy configuration diagnostic fails the types stage with exit 2 and keeps the tool's message; mypy's own nonzero exit code still wins".
  - The code comment at `tools/check.py:42-43`: "the stage fails on any of them".
- **Actual:** the head condition is `re.search(r'^[^\n]+: \[mypy\]: ', err, re.MULTILINE)`. mypy writes diagnostics of a per-module section with the prefix `pyproject.toml: [module = "…"]:` and file-level diagnostics as `pyproject.toml: <text>`. Neither matches. The condition at `1f65007` was `'Unrecognized option' in err`, which matched an unknown key in every section; so an unknown key in an overrides table exited 2 at `1f65007` and exits 0 at the head.
- **Reproduction 1 (L3, verbatim).** Probe `OUT/scratch-L3/probe_types.py`, run as `OUT/scratch-L3/venv/bin/python OUT/scratch-L3/probe_types.py TREE OUT/scratch-L3`. For each case it makes a Git repository with `pyproject.toml` and `src/m.py`, changes `src/m.py`, and runs the real `_TYPES` child text of the head (`head`) and the same text with line 44's condition put back to the `1f65007` one (`1f65007`):

  ```
  override_unknown_key   head     rc=0 stderr='pyproject.toml: [module = "m"]:Unrecognized option: no_such_option = True'
  override_unknown_key   1f65007  rc=2 stderr='pyproject.toml: [module = "m"]:Unrecognized option: no_such_option = True'
  override_bad_bool      head     rc=0 stderr='pyproject.toml: [module = "m"]:ignore_missing_imports: Not a boolean: maybe'
  override_bad_bool      1f65007  rc=0 stderr='pyproject.toml: [module = "m"]:ignore_missing_imports: Not a boolean: maybe'
  override_global_only   head     rc=0 stderr='pyproject.toml: [module = "m"]: Per-module sections should only specify per-module flags (python_version)'
  override_global_only   1f65007  rc=0 stderr='pyproject.toml: [module = "m"]: Per-module sections should only specify per-module flags (python_version)'
  override_no_module     head     rc=0 stderr='pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.'
  override_no_module     1f65007  rc=0 stderr='pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.'
  top_unknown_key        head     rc=2 stderr='pyproject.toml: [mypy]: Unrecognized option: no_such_option = True'
  top_unknown_key        1f65007  rc=2 stderr='pyproject.toml: [mypy]: Unrecognized option: no_such_option = True'
  top_bad_choice         head     rc=2 stderr="pyproject.toml: [mypy]: follow_imports: invalid choice 'bogus' (choose from 'normal', 'silent', 'skip', 'error')"
  top_bad_choice         1f65007  rc=0 stderr="pyproject.toml: [mypy]: follow_imports: invalid choice 'bogus' (choose from 'normal', 'silent', 'skip', 'error')"
  ```

  Case input for `override_unknown_key`:

  ```toml
  [tool.mypy]
  [[tool.mypy.overrides]]
  module = "m"
  no_such_option = true
  ```

- **Reproduction 2 (L1, verbatim).** For each case: a scratch Git repository with `src/m.py` = `VALUE = 1` committed, then changed to `VALUE: int = 2`; the stage command is the real one, `tools.check.types_command('HEAD')`, run in the repository with `PYTHONPATH=$TREE` and `MYPY_CACHE_DIR=$SC/mypycache` (`SC` = `OUT/scratch-L1`):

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

- **All instances** (mypy configuration diagnostics that leave the types stage at exit 0 at the head):
  1. `[[tool.mypy.overrides]]` unknown key — exit 2 at `1f65007`, exit 0 at the head.
  2. `[[tool.mypy.overrides]]` invalid value (invalid choice, not a boolean) — exit 0 at both heads.
  3. `[[tool.mypy.overrides]]` with a global-only flag — exit 0 at both heads.
  4. `[[tool.mypy.overrides]]` with an invalid module pattern — exit 0 at the head.
  5. `[[tool.mypy.overrides]]` without `module` (file-level line) — exit 0 at both heads. L1 states that in this case mypy discards the whole `[tool.mypy]` table (`mypy/config_parser.py`, `_parse_individual_file` returns `None`).
  - Caught at the head: top-level `[tool.mypy]` unknown key, invalid choice, invalid boolean.
  - L1 states that a TOML syntax error cannot reach the types stage because the `lint` stage fails first.
- **Tests:** `test_r10_an_unknown_mypy_option_fails_the_types_stage_with_its_message` and `test_r10_an_invalid_mypy_option_value_fails_the_types_stage` use only the top-level `[tool.mypy]` table.
- **Decided list:** not on it. H5-R1-C4 is the accepted parent; this is reported as a new finding in its correction (new: the before/after exit codes and the prefixes that the pattern does not match).

---

## C2 — the documented dependency-audit commands write `locked-requirements.txt` into the tree, and differ from the CI step they describe

- **Merged from:** H5-R2-L1-2 (L1), H5-R2-L3-2 (L3).
- **Class tag:** doc-drift; side effect of a documented command (class of accepted H5-R1-C8).
- **Proposed severity:** MINOR (both hunters).
- **Input:** REAL: the `bash` block of `docs/development.md`.
- **PRE-EXISTING:** no (H5 added the block).
- **file:line:** `docs/development.md:168-173` (commands at 171-172); `.github/workflows/checks.yml:47-48`.
- **Expected:**
  - AC9 / R17: `docs/development.md` states the CI-only audit step and its command. The docs sentence is "The CI workflow has a separate step that runs pip-audit on the exact packages of `uv.lock`:" followed by the block.
  - Binding line of H5-R1-C8, as a class (ticket scope (b): "files written into the tree by documented commands"): "running the docs' printed stage command leaves no non-ignored file in the tree".
  - `tools/AGENTS.md:5`: "Keep checks read-only apart from normal tool caches and isolated test schemas."
- **Actual:** the docs block writes the export to a path relative to the tree: `uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt`. `.gitignore` does not ignore the file, so it stays untracked. The CI step writes to `"$RUNNER_TEMP/locked-requirements.txt"`. L1 adds that a dirty tree makes the recorder refuse a record (`tools/h1/recording.py:38-42,181`, `status --porcelain --untracked-files=all`).
- **Reproduction 1 (L3, verbatim).** The command ran in a scratch copy that holds the tree's `pyproject.toml` and `uv.lock` under Git; `check-ignore` ran in the tree:

  ```
  $ git grep -n "locked-requirements" -- . ':!.scratch'
  .github/workflows/checks.yml:47:          uv export --locked --no-emit-project --format requirements-txt --output-file "$RUNNER_TEMP/locked-requirements.txt"
  .github/workflows/checks.yml:48:          uv run --locked pip-audit --disable-pip --require-hashes --requirement "$RUNNER_TEMP/locked-requirements.txt"
  docs/development.md:171:uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt
  docs/development.md:172:uv run --locked pip-audit --disable-pip --require-hashes --requirement locked-requirements.txt

  $ (in OUT/scratch-L3/export, a git repo with pyproject.toml and uv.lock added)
  $ uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt ; echo "export rc=$?"
  export rc=0
  $ git status --short
  A  pyproject.toml
  A  uv.lock
  ?? locked-requirements.txt

  $ (in TREE) git check-ignore -v locked-requirements.txt .coverage ; echo "check-ignore rc=$?"
  check-ignore rc=1
  ```

- **Reproduction 2 (L1, verbatim).**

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
- **All instances** (printed commands of the H5 docs that write a non-ignored file into the tree):
  1. `docs/development.md:171` — this candidate.
  2. `docs/development.md:94` (`-p worker_databases` block) — corrected by H5-R1-C8.
  - Checked with no write: `docs/development.md:76`, `:103`, `:161`, `:462`, `README.md:40`.
- **Decided list:** not on it. H5-R1-C8 named only the python-stage block; this is a second instance of the class.

---

## C3 — a new, never-imported Python file in a new directory without `__init__.py` passes the coverage stage at 0 % coverage

- **From:** H5-R2-L1-3 (L1).
- **Class tag:** spec-intent (AC8 met for one input kind only).
- **Proposed severity:** MINOR.
- **Input:** REAL by user path per the hunter (a developer adds a directory with Python files under `src/` or `tools/` and no `__init__.py`). No file in the tree is such a file today: every directory with tracked `.py` files under `src/` and `tools/` has an `__init__.py`. The voters decide whether the input is real or synthetic.
- **PRE-EXISTING:** no (the coverage stage and `[tool.coverage.run]` are new in H5).
- **file:line:** `pyproject.toml:230-234` (`[tool.coverage.run]`, `source = ["src", "tools"]`, no `include_namespace_packages`); `docs/development.md:164`.
- **Expected:**
  - Spec, static tools item 8: "Coverage of changed lines (diff-cover): 90 % or more".
  - AC8: "Below 90 % the stage fails and prints the uncovered changed lines".
  - H5-G-Q3: the changed-file list counts new untracked Python files under `src/` and `tools/`; the stage passes `--include-untracked`.
- **Actual:** coverage reports never-imported files only in directories that have an `__init__.py` (coverage 7.17.5, default `include_namespace_packages = false`). A new unexecuted file in a new plain directory gets no entry in `coverage.xml`; diff-cover prints `No lines with coverage information in this diff.` and the stage exits 0. The same 20 lines in a directory with an `__init__.py` fail at 0.0 %. The docs sentence at `docs/development.md:164` is "When no changed line of `src/` or `tools/` has coverage information, the stage passes."
- **Reproduction (L1, verbatim).** Scratch repository: `[tool.coverage.run] source = ["src", "tools"]`, `relative_files = true`; `src/pkg/__init__.py`, `tools/keep.py`, `tests/test_a.py` committed as base; then untracked `tools/extra/run.py` with 20 assignment lines; `python -m pytest -p no:cacheprovider -p pytest_cov -q --cov --cov-report=xml:<xml> tests`, then the real `tools.check.coverage_command(<xml>, <base>)`. `patch = ["subprocess"]` was left out of the scratch configuration.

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

- **All instances:** both source roots (`src`, `tools`) behave the same; only directories below the root are affected (files directly in `tools/` are reported).
- **Tests:** `tests/test_h5_static_tools.py` rows R5, R6 and R8 feed diff-cover a hand-written Cobertura file (`cobertura()`, lines 71-81); no test runs the real coverage measurement on a changed file that no test imports.
- **Decided list:** not on it.

---

## C4 — a record cannot run the python stage in parallel, and the docs do not say so

- **From:** H5-R2-L1-4 (L1).
- **Class tag:** spec-intent (requirement partly done).
- **Proposed severity:** MINOR.
- **Input:** REAL: `tools/check_record.py --base REV` (the contract's "Record").
- **PRE-EXISTING:** no (see the baseline note above: the recorder files are unchanged by H5; the requirement and `--parallel` are new in H5).
- **file:line:** `tools/h1/recording.py:18` and `:216`; `tools/check_record.py:17-20`; `docs/development.md:99`.
- **Expected:**
  - Spec, check speed items 1 and 4: "Run pytest in parallel … Target: a full check record in 15 minutes or less".
  - AC4: "known limit on this machine until the owner moves PostgreSQL out of the Docker Desktop forwarder".
  - H5-N1: "parallel stays available when asked for".
- **Actual:** parallel can be asked for only through a direct `tools/check.py --parallel`. The record always runs `uv run --locked python tools/check.py --base <sha> --events-file <frames>`; `tools/check_record.py` has no `--parallel` option. Neither `docs/development.md` nor `tools/AGENTS.md` says that a record cannot be parallel. The staged log (`inputs/H5-full-suite.log`) shows the serial python stage at 3044.98 s against the 900 s target.
- **Reproduction (L1, verbatim; import only, the recorder was not run).** `E` = the review role's locked environment:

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

- **All instances:** this one path (the recorder command).
- **Decided list:** touches decided points 1 (parallel is not the default; `--parallel` is opt-in) and 2 (AC1 and AC4 are a documented known limit on this machine). Kept, not dropped, because of new evidence: the decided points and the docs give a native test PostgreSQL as the remedy, and the reproduction shows that the recorder's fixed command has no path to `--parallel`, so the remedy does not reach a record; the docs do not state this. Constraint H5-B6 limits recorder edits in H5 to the stage list.
