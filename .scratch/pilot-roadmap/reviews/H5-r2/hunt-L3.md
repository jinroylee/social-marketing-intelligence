# H5 round 2 — hunt L3 (composition and regression)

Head under review: a22ed9e (tree HEAD 1de3732). Correction diff: 1f65007..a22ed9e. Ticket base: 4a8935e.
Two findings, both MINOR. Probe list at the end.

---

## H5-R2-L3-1 — the C4 correction drops a failure that 1f65007 had: an unknown key in `[[tool.mypy.overrides]]` now passes the types stage

- **Class tag:** behaviour-change (regression in a correction; catalog C3.5 config errors).
- **Severity:** MINOR (rare reachable input; same input family and severity as accepted H5-R1-C4).
- **Input:** REAL. A `pyproject.toml` edit in the `[tool.mypy]` subtree is a user path (the same path as C4). The tree's own
  `pyproject.toml` has no `overrides` table today.
- **Location:** `tools/check.py:44` (the `_TYPES` child), comment at `tools/check.py:42-43`.
- **Expected:**
  - Contract R10: "`pyproject.toml` `[tool.mypy]` with an unknown key ... stage exits non-zero with the tool's message; no later stage runs".
  - Binding addition of H5-R1-C4 (Answerer decision (a)): "any mypy configuration diagnostic fails the types stage with exit 2 and
    keeps the tool's message".
  - The code comment at `tools/check.py:42-43` says "the stage fails on any of them".
  - Regression rule of this lens: a correction must not remove a failure that the earlier head gave.
- **Actual:** the new test is `re.search(r'^[^\n]+: \[mypy\]: ', err, re.MULTILINE)`. mypy writes the diagnostics of a per-module
  section with the section name `[module = "m"]`, not `[mypy]`. The old test (`'Unrecognized option' in err`) matched an unknown
  key in every section. The new test matches only the top-level `[mypy]` section. So an unknown key in an overrides table exited 2
  at 1f65007 and exits 0 at a22ed9e. The stage is green with a configuration that mypy rejected.
- **Reproduction:** probe `OUT/scratch-L3/probe_types.py` (run as
  `OUT/scratch-L3/venv/bin/python OUT/scratch-L3/probe_types.py TREE OUT/scratch-L3`). For each case it makes a Git repository with
  `pyproject.toml` and `src/m.py`, changes `src/m.py`, and runs the real `_TYPES` child text of the head (`head`) and the same text
  with line 44's condition put back to the 1f65007 one (`1f65007`). Literal output:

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

  Case input for the regression line (`override_unknown_key`):

  ```toml
  [tool.mypy]
  [[tool.mypy.overrides]]
  module = "m"
  no_such_option = true
  ```
- **All instances of the class (mypy configuration diagnostics that leave the types stage at exit 0 at the head):**
  1. `[[tool.mypy.overrides]]` unknown key — **regression** (rc 2 at 1f65007, rc 0 at head).
  2. `[[tool.mypy.overrides]]` invalid boolean value — not caught (also not caught before; the C4 decision "any configuration
     diagnostic" is not reached).
  3. `[[tool.mypy.overrides]]` with a global-only flag ("Per-module sections should only specify per-module flags") — not caught, as before.
  4. `[[tool.mypy.overrides]]` without `module` ("no module to override was specified") — not caught, as before.
  - Top-level `[tool.mypy]` unknown key, invalid choice and invalid boolean are caught (the C4 tests cover exactly these).
- **Why the tests did not see it:** `test_r10_an_unknown_mypy_option_fails_the_types_stage_with_its_message` and
  `test_r10_an_invalid_mypy_option_value_fails_the_types_stage` use only the top-level `[tool.mypy]` table. The correction
  instruction itself gave the `[mypy]` pattern, so the code follows the instruction's example but not its binding sentence.
- **Note on the decided list:** not on it. H5-R1-C4 is the accepted parent; this is a defect in its correction (new evidence: the
  before/after exit codes above).

---

## H5-R2-L3-2 — the documented dependency-audit commands write `locked-requirements.txt` into the tree (C8 class), and they are not the CI step's commands

- **Class tag:** doc-drift (stale/misstating prose) + behaviour side effect of a documented command (class of accepted H5-R1-C8).
- **Severity:** MINOR.
- **Input:** REAL. The command is printed in a `bash` block of `docs/development.md`.
- **Location:** `docs/development.md:168-173` (block lines 171-172). CI: `.github/workflows/checks.yml:47-48`.
- **Expected:**
  - Binding behaviour of H5-R1-C8 as a class (task scope (b): "files written into the tree by documented commands"): running a
    printed command of the docs leaves no non-ignored file in the tree. `tools/AGENTS.md:5`: "Keep checks read-only apart from
    normal tool caches and isolated test schemas."
  - AC9 / R17: the docs state the CI-only audit step (its command). The docs sentence is "The CI workflow has a separate step that
    runs pip-audit on the exact packages of `uv.lock`:" followed by the block.
- **Actual:**
  - The docs block writes the export to a relative path:
    `uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt`.
    From the repository root (where every other printed command runs) this creates `locked-requirements.txt` in the tree.
    `.gitignore` does not ignore it, so it stays as an untracked file.
  - The CI step does not do that: it writes to `"$RUNNER_TEMP/locked-requirements.txt"`. The docs present the block as the CI
    step, but the commands differ in the one point that keeps the tree clean.
  - The C8 correction fixed only the `-p worker_databases` block; this second instance of the same class, added by H5 in the same
    section, stayed. (The block does not exist at the ticket base: `git show 4a8935e:docs/development.md | grep -c locked-requirements` gives `0`.)
- **Reproduction** (the tree is read-only for me, so the command ran in a scratch copy that holds the tree's `pyproject.toml`
  and `uv.lock` under Git; `check-ignore` ran in the tree):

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
- **All instances of the class in the range (printed commands of H5 docs that write a non-ignored file into the tree):**
  1. `docs/development.md:171` — this finding.
  2. `docs/development.md:94` (`-p worker_databases` block) — corrected by C8 (`COVERAGE_FILE="$(mktemp -d)/.coverage"`); the
     regression test `test_r12_the_documented_python_stage_command_keeps_coverage_out_of_the_tree` passes.
  - Checked and clean: `docs/development.md:76` (`pytest -q --tb=short`, no `--cov`), `:103` (`pytest -n 3`, no `--cov`), `:161`
    (`diff-cover coverage.xml ...`, reads only), `:462` and `README.md:40` (`check.py --static`, caches in the run's temp directory).
- **Note on the decided list:** not on it. H5-R1-C8 named only the python-stage block.

---

## Probes that found nothing (for the record)

- **C7 composition:** `tools/check.py` callers of `--static` / `--parallel`: `tools/h1/recording.py:18` (`COMMAND` has neither),
  `.github/workflows/checks.yml` (neither), docs (`--static` alone, `--parallel` alone). No caller passes the pair. `Parser.error`
  gives the fixed `INPUT_INVALID` line for the argparse mutual-exclusion error; both orders are refused before `inspect`
  (`test_static_with_parallel_*` pass). `--stat` still exits 2 (R9 test passes).
- **C5 class:** I6/I7 ignore sources `smi_runtime.cli` and `smi_ingestion.cli` are plain modules (`cli.py`), so no package-module
  gap; targets list `smi_review.configuration` and `.**`. I11 lists `smi_tasks.schedules` and `.**`. I5 now lists all four pairs;
  `test_r38` 4 cases pass.
- **C2 class:** `git grep` of `shutil.copy|copytree` in `tests/test_h5_*.py` and `tests/worker_databases.py`: only `copy_sources`.
  This reader tree is really read-only (`-r--r--r-- tools/check.py`, `dr-xr-xr-x tests`).
- **Focused run in this read-only tree** (managed wrapper, review role, serial, `-p no:cacheprovider`):
  `tests/test_h5_static_tools.py` (all), `test_h5_check_speed.py::test_r41_…`, `::test_r35_…`,
  `test_h3_registries.py::test_h3r3_c4_…` → `2 failed, 62 passed`. The 2 failures (`test_r35_…`, `test_h3r3_c4_…`) are the reader
  error reply "the locked Acorn 8.15.0 package is missing from …/tools/node_modules": this tree has no `npm ci` (prerequisite of
  R34), and failing there is the behaviour that C3 asked for. Not a finding.
- **Stale prose:** `git grep` in `docs/development.md`, `docs/user-guide.md`, `tools/AGENTS.md`, `tools/h1/AGENTS.md`,
  `src/smi_runtime/AGENTS.md` for the old stage list, `-n auto`, `Unrecognized option`, stage counts, pending/future H5 wording:
  no stale sentence beyond the two findings. The `README.md:47` check sentence is the decided C6 scope limit ("Leave README.md").
- **Stage list and options in docs vs code:** `docs/development.md:12-25, 91-101, 484`, `docs/user-guide.md:1445-1457`,
  `tools/AGENTS.md:3` agree with `tools/check.py` (order, `--static` skips, `--parallel` flags, worker formula, 90 %).
- **Changed-file list (`changed_python_files`)**, `pytest_command`, `coverage_command`, `_environment`: unchanged by the
  correction diff; read against the contract (R1, R6, R8, R13, R45, R46) with no new difference.
- Not run (limits): the full suite, parallel pytest, the recorder, any documented command inside the tree.
