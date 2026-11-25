# H5 review round 2 — Validator vote (blind third voter)

role: validator · generation: f41eaae7a4e34c4496524302d5c93006 · dispatch_id: H5-r2-validate

## Activation

```
$ pwd
/Users/makinarocks/smi-h2/sources/validator/f41eaae7a4e34c4496524302d5c93006/tree
$ git rev-parse HEAD
1de3732869a716864b6eff37875104ed90e2695e      (= pinned SHA)
$ git branch --show-current
(empty: detached HEAD)
```

Environment: the role's locked environment `/Users/makinarocks/smi-h2/environments/validator/f41eaae7a4e34c4496524302d5c93006` (`E`): mypy 2.4.1, coverage 7.17.5, pytest-cov 7.1.0, diff-cover 11.0.4. All probes ran in scratch Git repositories under the session scratchpad (`SC`), with no writes in the tree. No database was needed, so the wrapper was not used. The full suite, `-n` and the recorder were not run. Focused sanity run at the head: `E/bin/python -m pytest -p no:cacheprovider -q tests/test_h5_static_tools.py -k "r10_an_unknown_mypy or r10_an_invalid_mypy or r39 or r12_the_documented"` gave `5 passed, 56 deselected`.

Round-2 rule: only MAJOR and BLOCKER findings get corrections. All my votes are MINOR or PRODUCT DECISION, so the correction instructions below apply only if the tally or the owner accepts a finding for correction anyway.

---

## C1 — mypy overrides diagnostics do not fail the types stage

**Vote: REAL · MINOR · own_repro=true**

Evidence. I made a scratch repo for each case: `pyproject.toml`, and `src/m.py` = `VALUE = 1`, committed. Then I changed it to `VALUE: int = 2` and ran the real `tools.check.types_command('HEAD')` with `PYTHONPATH=$TREE`:

```
=== control        [tool.mypy] no_such_option = true
exit 2   stderr: pyproject.toml: [mypy]: Unrecognized option: no_such_option = True
=== ovr_unknown    [[tool.mypy.overrides]] module = "m"; no_such_option = true
exit 0   stderr: pyproject.toml: [module = "m"]:Unrecognized option: no_such_option = True
=== ovr_badchoice  [[tool.mypy.overrides]] module = "m"; follow_imports = "bogus"
exit 0   stderr: pyproject.toml: [module = "m"]:follow_imports: invalid choice 'bogus' (choose from ...)
=== ovr_nomodule   [tool.mypy] strict = true; [[tool.mypy.overrides]] ignore_errors = true
exit 0   stderr: pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.
$ git show 1f65007:tools/check.py | grep -n Unrecognized
43:    sys.exit(code or (2 if 'Unrecognized option' in err else 0))
```

The code at `tools/check.py:44` matches only `^[^\n]+: \[mypy\]: `. In mypy 2.4.1, `mypy/config_parser.py` writes every configuration diagnostic as `f"{file_read}: …"`: `[mypy]: ` at line 350, `get_prefix(...)` for per-module sections at line 360, and `f"{config_file}: {err}"` at line 276. The per-module and file-level forms are missed. For an unknown key in an overrides table this is a regression from `1f65007`: there, `'Unrecognized option' in err` matched it. The comment at `tools/check.py:42-43` says "the stage fails on any of them", which is not true.

Severity. R10 requires "`[tool.mypy]` with an unknown key … stage exits non-zero with the tool's message". The binding H5-R1-C4 addition requires "any mypy configuration diagnostic fails the types stage with exit 2". Both fail for the `[[tool.mypy.overrides]]` subtree of `[tool.mypy]`. The input is reachable by a user path (a developer edits `pyproject.toml`), but it is rare: the tree has no overrides table today, and mypy still reports type errors. This makes it MINOR ("wrong result on a rare reachable input"), the same severity as the parent H5-R1-C4.

**CORRECTION INSTRUCTION (C1)** — covers C1 only (no shared root cause with C2–C4).
- **Behaviour to reach (binding: R10, AC6, H5-R1-C4 (a)):**
  - The types stage exits 2 and keeps mypy's stderr text when mypy writes any configuration diagnostic. This includes the `[mypy]` prefix, the per-module prefix `<file>: [module = "…"]:` and file-level lines `<file>: <text>`, such as an overrides table without `module`.
  - mypy's own nonzero code still wins.
  - Instance A of AC6 is unchanged: with no changed file, mypy is not called.
  - Non-binding way: treat as a diagnostic any stderr line that starts with mypy's configuration file name followed by `: `, for example `^pyproject\.toml: ` or `^[^\n:]+\.(?:toml|ini|cfg): `. Also correct the comment at `tools/check.py:42-43`.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_r10_a_mypy_overrides_diagnostic_fails_the_types_stage`, parametrized as (`toml`, `message`):
  - `'[tool.mypy]\n[[tool.mypy.overrides]]\nmodule = "m"\nno_such_option = true\n'`, `'Unrecognized option: no_such_option'`
  - `'[tool.mypy]\n[[tool.mypy.overrides]]\nmodule = "m"\nfollow_imports = "bogus"\n'`, `'invalid choice'`
  - `'[tool.mypy]\nstrict = true\n[[tool.mypy.overrides]]\nignore_errors = true\n'`, `'no module to override'`
  - Input: `Repo(tmp_path / 'repo', {'pyproject.toml': toml, 'src/m.py': 'VALUE = 1\n'})`, then `repo.write('src/m.py', 'VALUE: int = 2\n')`, then `types_run(repo.path, repo.base)` (both helpers exist in that file).
  - Expected: `returncode == 2` and `message in stderr`. At the head all three cases give exit 0.
- **Scope limits:**
  - Only the `_TYPES` child text and its comment in `tools/check.py`, plus the new test.
  - Keep the two existing R10 tests passing.
  - No change to `[tool.mypy]` and no new variable.
  - The new lines of `tools/check.py` count for changed-line coverage: re-measure the coverage stage against `4a8935e760c37ac2005bd8591c96e0d0d074f918`. The result must be ≥ 90 %.
  - `tools/check.py` is a protected file: list the edit for owner sign-off.

---

## C2 — the documented audit commands write `locked-requirements.txt` into the tree and differ from CI

**Vote: REAL · MINOR · own_repro=true**

Evidence. The scratch copy holds the tree's `pyproject.toml`, `uv.lock`, `README.md` and `.gitignore`, committed. I ran the first documented line with `--offline` and the role's uv cache:

```
$ uv export --offline --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt
export rc=0
$ git status --porcelain --untracked-files=all
?? locked-requirements.txt                    (79536 bytes)
$ git check-ignore -v locked-requirements.txt   (in the tree and in the copy)
check-ignore rc=1
```

- `docs/development.md:171-172` writes and reads `locked-requirements.txt` relative to the cwd.
- `.github/workflows/checks.yml:47-48` uses `"$RUNNER_TEMP/locked-requirements.txt"`.
- The recorder refuses non-ignored untracked files (`docs/development.md:599`).
- The second line (pip-audit) was not run, because it needs the network.

Severity. AC9 requires "`docs/development.md` states the CI-only audit step and its failure rule", and R17 requires that the docs name "the command". The printed command is not the CI command, and it leaves a non-ignored file in the tree. This is the same class as the binding H5-R1-C8 line, "running the docs' printed stage command leaves no non-ignored file in the tree". The input is real (a developer copies the documented block), but the effect is a stray file and doc drift. This makes it MINOR.

**CORRECTION INSTRUCTION (C2)** — covers C2 only. It is a second instance of the H5-R1-C8 class: H5-R1-C8 corrected `docs/development.md:94`, and the candidate lists no other printed command that writes into the tree.
- **Behaviour to reach (binding: AC9, R17, and the H5-R1-C8 class line):** the printed audit block writes the export outside the tree and matches the CI step in all other respects. Non-binding form:
  ```bash
  requirements="$(mktemp -d)/locked-requirements.txt"
  uv export --locked --no-emit-project --format requirements-txt --output-file "$requirements"
  uv run --locked pip-audit --disable-pip --require-hashes --requirement "$requirements"
  ```
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_r17_the_documented_audit_commands_write_outside_the_tree`.
  - Read the `bash` blocks of `docs/development.md` (the same `re.findall(r'```bash\n(.*?)```', …)` used by `test_r12_the_documented_python_stage_command_keeps_coverage_out_of_the_tree`) and select the block that contains `pip-audit`.
  - Assert that its `--output-file` argument and its `--requirement` argument are the same value, and that this value does not start with a relative path such as `locked-requirements.txt`. For example, assert that `re.search(r'--output-file\s+locked-requirements\.txt', block) is None` and that the path contains `mktemp -d` or `$`.
  - At the head the test fails on `--output-file locked-requirements.txt`.
- **Scope limits:**
  - `docs/development.md` and this test only.
  - Do not edit `.gitignore` (a monitored configuration surface) or `.github/workflows/checks.yml`.
  - `test_r17_the_docs_name_each_command_configuration_and_failure_rule` (`'pip-audit --disable-pip --require-hashes'`), `test_r39_…` and `tools/check_docs.py` must still pass.
  - Do not run the commands inside a reader tree.

---

## C3 — a never-imported file in a new directory without `__init__.py` passes coverage at 0 %

**Vote: REAL · MINOR · own_repro=true**

Evidence. The scratch repo has `[tool.coverage.run] source = ["src", "tools"]`, `patch = ["subprocess"]` and `relative_files = true` (the head values). `src/pkg/__init__.py`, `tools/keep.py` and `tests/test_a.py` are committed. Then I added untracked `tools/extra/run.py` (20 assignments), ran `pytest -p pytest_cov --cov --cov-report=xml:…`, and ran the real `tools.check.coverage_command(xml, base)`:

```
=== noinit  filename="keep.py" filename="pkg/__init__.py"
No lines with coverage information in this diff.        coverage stage exit 0
=== init    (+ tools/extra/__init__.py)  filename=... "extra/run.py" ...
tools/extra/run.py (0.0%): Missing lines 1-20 · Failure. Coverage is below 90%.   coverage stage exit 1
=== noinit + [tool.coverage.report] include_namespace_packages = true
filename="keep.py" filename="extra/run.py" filename="pkg/__init__.py"
tools/extra/run.py (0.0%): Missing lines 1-20           coverage stage exit 1
```

Note: in coverage 7.17.5 the option is read from the `report` section (`coverage/config.py:444`, `"report:include_namespace_packages"`). It has no effect under `[tool.coverage.run]`: I checked this, and the noinit result was unchanged. Today every directory with tracked `.py` files under `src/` and `tools/` has an `__init__.py` (my loop over `git ls-files 'src/*.py' 'tools/*.py'` printed none), and `tools/node_modules` holds only acorn, with no `.py` files.

Severity. AC8 requires "Below 90 % the stage fails and prints the uncovered changed lines". With 20 changed, uncovered source lines the stage passes. AC8's pass case ("With no changed source line, diff-cover reports no lines and the stage passes") does not apply, because the lines are changed source lines. The input is reachable by a user path (a developer adds a new script directory without `__init__.py`), but no file in the tree has this form today. This makes it MINOR (a rare reachable input).

**CORRECTION INSTRUCTION (C3)** — covers C3 only.
- **Behaviour to reach (binding: AC8, R5, H5-G-Q3):** a changed Python file under `src/` or `tools/` that no test executes is reported with its uncovered lines and counts toward the 90 % threshold, also in a directory without `__init__.py`. This is configuration only (spec: "Use configuration of existing tools only"). Non-binding but verified way: add `[tool.coverage.report]` with `include_namespace_packages = true` to `pyproject.toml`. Do not add it under `[tool.coverage.run]`, where it has no effect.
- **Failing regression test first:** `tests/test_h5_static_tools.py::test_r5_an_unimported_file_in_a_directory_without_init_counts_as_uncovered`.
  - Input: `Repo(tmp_path / 'repo', {...})` with a `pyproject.toml` whose `[tool.coverage.*]` tables are copied from the tree's `PYPROJECT['tool']['coverage']`, plus `src/pkg/__init__.py`, `tools/keep.py` and `tests/test_a.py` (`def test_a(): assert True`).
  - Then `repo.write('tools/extra/run.py', 20 assignment lines)` with no `__init__.py`.
  - Run `sys.executable -m pytest -p no:cacheprovider -p pytest_cov -q --cov --cov-report=xml:<tmp>/coverage.xml tests` in the repo, with `COVERAGE_FILE` in `tmp_path`.
  - Then run `coverage_run(repo.path, xml, repo.base)`.
  - Expected: `returncode == 1` and `'tools/extra/run.py'` in stdout. At the head it gives exit 0 and `No lines with coverage information`.
- **Scope limits:**
  - `pyproject.toml` `[tool.coverage…]` only, plus the new test. Optionally update the sentence at `docs/development.md:164` to say that new files in directories without `__init__.py` are counted.
  - Do not change `COVERAGE_FAIL_UNDER`, `source`, `patch` or `tools/check.py`.
  - `pyproject.toml` is on the sign-off list. Re-run `test_ac8_coverage_configuration_counts_subprocesses_and_skips_static` and `test_r8_…`.
  - Non-binding check: after the change, the real coverage XML of the full run must not gain unparseable files (there is no `.py` under `tools/node_modules` today).

---

## C4 — a record cannot run the python stage in parallel, and the docs do not say so

**Vote: PRODUCT DECISION · MINOR if accepted · own_repro=true**

Evidence (import and read only; the recorder was not run):

```
tools/h1/recording.py:18   COMMAND = ['uv', 'run', '--locked', 'python', 'tools/check.py']
tools/h1/recording.py:216  command = COMMAND + ['--base', selected, '--events-file', str(frames)]
tools/check_record.py:17-20 add_argument: --repo, --base, --label, --rerun   (no --parallel)
$ git diff --stat 4a8935e a22ed9e -- tools/h1/recording.py tools/check_record.py   → empty, rc=0
docs/development.md:99  "A parallel run needs a test PostgreSQL that runs natively … documented known limit"
docs/development.md:595 synopsis: check_record.py [--repo PATH] [--base REV] [--label TEXT] [--rerun]
```

The claim reproduces: a record always runs the serial python stage. It does not contradict a binding row:
- AC1 and H5-N1 make serial the default, with parallel only through `tools/check.py --parallel`.
- R23 asks only for "a valid record with the AC11 stage list".
- H5-B6 permits recorder edits to "exactly the two stage-list lines".
- Decided points 1 and 2 already cover the serial default and the AC4 known limit.
- No document claims that a record can run in parallel: the recorder synopsis has no such option.

The new fact is that the AC4 wording "known limit … until the owner moves PostgreSQL out of the Docker Desktop forwarder" implies that native PostgreSQL lifts the limit, but a record stays serial even then. The constraints do not settle which reading the owner intends:
- **(a)** A record is always the serial check. AC4 stays a known limit after the PostgreSQL move until a later ticket adds a parallel record. Only a docs sentence is needed.
- **(b)** A record must be able to run in parallel once PostgreSQL is native. This needs a recorder option (`--parallel` passed through to `tools/check.py`), which is outside H5-B6 and needs a separate ticket with owner sign-off.

Severity if accepted: doc drift on a real path (`tools/check_record.py --base REV`), with no wrong check result. This makes it MINOR.

**CORRECTION INSTRUCTION (C4)** — covers C4 only.
- **Reading (a)** (the only one that fits H5-B6):
  - **Behaviour:** `docs/development.md` (the parallel-tests section near line 99 or the "Recorded full run" section near line 595) states that `tools/check_record.py` always runs the serial python stage, and that AC4's 15-minute target for a record therefore stays a known limit until the recorder can ask for `--parallel`.
  - **Failing regression test first:** `tests/test_h5_static_tools.py::test_r23_the_docs_state_that_a_record_runs_the_serial_python_stage`. It asserts that `DEVELOPMENT` contains a sentence that names `check_record.py` together with `serial`. Non-binding exact text. The test fails at the head.
  - **Scope:** docs and this test only. No change to `tools/check_record.py` or `tools/h1/recording.py` (H5-B6, protected). `tools/check_docs.py` must pass.
- **Reading (b):** no correction in H5. Record a follow-up ticket for a recorder `--parallel` pass-through (owner sign-off, protected H1 files).

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
