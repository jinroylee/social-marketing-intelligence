# H5 review round 2 — blind votes (fallback review lead, Claude)

Two fresh blind voters per candidate (C1 to C4 of `candidates.md`). Each vote below is the voter's file, verbatim (`votes/<candidate>-<voter>.md`).

---

<!-- vote file: votes/C1-claude-1.md -->

# C1 — vote of claude-1

- **Vote:** REAL
- **Severity:** MINOR
- **Input:** real by user path (an edit of the `[tool.mypy]` subtree of `pyproject.toml`, the input kind of contract row R10). No file in the tree has a `[[tool.mypy.overrides]]` table today, so the input is rare.
- **own_repro:** true

## Evidence

- Requirement: contract R10 ("`[tool.mypy]` with an unknown key … stage exits non-zero with the tool's message"); binding addition of H5-R1-C4 ("any mypy configuration diagnostic fails the types stage with exit 2"); the comment at `tools/check.py:42-43` ("the stage fails on any of them").
- Code: `tools/check.py:44` tests `^[^\n]+: \[mypy\]: `. At `1f65007` line 43 tested `'Unrecognized option' in err`.
- Probe: `OUT/scratch-vote-C1-claude-1/probe.py`. Each case is a scratch Git repository (`pyproject.toml`, `src/m.py` committed, then `src/m.py` changed). It runs the real `tools.check._TYPES` child of the head (`head`) and the same text with the `1f65007` condition (`1f65007`).
  Command: `PYTHONDONTWRITEBYTECODE=1 <review env>/bin/python probe.py TREE OUT/scratch-vote-C1-claude-1`

```
top_unknown_key        head     rc=2 stderr='pyproject.toml: [mypy]: Unrecognized option: no_such_option = True'
top_unknown_key        1f65007  rc=2 stderr='pyproject.toml: [mypy]: Unrecognized option: no_such_option = True'
override_unknown_key   head     rc=0 stderr='pyproject.toml: [module = "m"]:Unrecognized option: no_such_option = True'
override_unknown_key   1f65007  rc=2 stderr='pyproject.toml: [module = "m"]:Unrecognized option: no_such_option = True'
override_bad_choice    head     rc=0 stderr='pyproject.toml: [module = "m"]:follow_imports: invalid choice \'bogus\' (choose from \'normal\', \'silent\', \'skip\', \'error\')'
override_bad_choice    1f65007  rc=0 stderr='pyproject.toml: [module = "m"]:follow_imports: invalid choice \'bogus\' (choose from \'normal\', \'silent\', \'skip\', \'error\')'
override_no_module     head     rc=0 stderr='pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.'
override_no_module     1f65007  rc=0 stderr='pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.'
```

- Result: the claim reproduces. An unknown key in an overrides table exits 2 at `1f65007` and 0 at the head (a regression in the C4 correction). An invalid value in an overrides table and an overrides table without `module` exit 0 at both heads. I did not probe the global-only flag and the invalid module pattern instances.
- Note for the tally: the head pattern is the exact pattern that the C4 correction instruction gave as the definition of a configuration diagnostic. The implementation obeys that line, but the pattern does not reach the binding behaviour ("any … diagnostic") and it removes a case that failed before. The lost case is a behaviour change that no requirement asked for.
- Severity MINOR: wrong result on a rare reachable input; mypy still prints its message, and no acceptance criterion fails on the tree as it is.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

<!-- vote file: votes/C1-claude-2.md -->

# C1 — vote of claude-2

Vote: REAL
Severity: MINOR
Input: real by user path (an edit of the `[tool.mypy]` subtree of `pyproject.toml`, the input kind of contract R10); no file in the tree has a `[[tool.mypy.overrides]]` table today, so the input is rare.
own_repro: true

Evidence:
- Requirement: accepted H5-R1-C4 binding addition: "any mypy configuration diagnostic fails the types stage with exit 2 and keeps the tool's message". Code comment `tools/check.py:42-43`: "the stage fails on any of them".
- Head condition `tools/check.py:44`: `re.search(r'^[^\n]+: \[mypy\]: ', err, re.MULTILINE)`. At `1f65007` it was `'Unrecognized option' in err`.
- Own probe `OUT/scratch-vote-C1-claude-2/probe.py` (`<review env>/bin/python probe.py TREE SCRATCH`). Each case is a scratch Git repository with `pyproject.toml` and `src/m.py` committed, then `src/m.py` changed. `head` = the real `tools.check.types_command('HEAD')`; `1f65007` = the same child text with only the line-44 condition put back. Literal output:
```
top_unknown     head     rc=2 stderr='pyproject.toml: [mypy]: Unrecognized option: no_such_option = True'
top_unknown     1f65007  rc=2 stderr='pyproject.toml: [mypy]: Unrecognized option: no_such_option = True'
ovr_unknown     head     rc=0 stderr='pyproject.toml: [module = "m"]:Unrecognized option: no_such_option = True'
ovr_unknown     1f65007  rc=2 stderr='pyproject.toml: [module = "m"]:Unrecognized option: no_such_option = True'
ovr_bad_choice  head     rc=0 stderr='pyproject.toml: [module = "m"]:follow_imports: invalid choice \'bogus\' (choose from \'normal\', \'silent\', \'skip\', \'error\')'
ovr_bad_choice  1f65007  rc=0 stderr='pyproject.toml: [module = "m"]:follow_imports: invalid choice \'bogus\' (choose from \'normal\', \'silent\', \'skip\', \'error\')'
ovr_no_module   head     rc=0 stderr='pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.'
ovr_no_module   1f65007  rc=0 stderr='pyproject.toml: toml config file contains a [[tool.mypy.overrides]] section, but no module to override was specified.'
ovr_valid       head     rc=0 stderr=''
ovr_valid       1f65007  rc=0 stderr=''
```
- Result: mypy configuration diagnostics of an overrides table leave the stage at exit 0 at the head. The unknown key in an overrides table changed from exit 2 (`1f65007`) to exit 0 (head): a regression made by the C4 correction. `ovr_valid` shows no false positive.
- Caveat: the C4 correction instruction also defines a configuration diagnostic as a line that matches `^[^\n]+: \[mypy\]: `, and the head has exactly that pattern. Thus the head follows the letter of the instruction. But the Answerer decision says "any" diagnostic, the code comment says "any of them", and no text asks to stop failing on the overrides unknown key. I read the pattern as an incomplete means, not as the intent.
- Severity: MINOR (rare reachable input; the tool's message is still printed; no acceptance criterion fails). I did not test the invalid-module-pattern and global-only-flag instances myself.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

<!-- vote file: votes/C2-claude-1.md -->

# C2 — vote of claude-1

- **Vote:** REAL
- **Severity:** MINOR (doc drift; side effect of a documented command; same class as accepted H5-R1-C8)
- **Input:** real (the `bash` block of `docs/development.md:170-173`, run as printed)
- **own_repro:** true

## Evidence

1. Docs against CI (tree at `1de3732`): `docs/development.md:168` says "The CI workflow has a separate step that runs pip-audit on the exact packages of `uv.lock`:" and prints a block that is not the CI step.
   ```
   $ git grep -n "locked-requirements" -- . ':!.scratch'
   .github/workflows/checks.yml:47:  uv export --locked --no-emit-project --format requirements-txt --output-file "$RUNNER_TEMP/locked-requirements.txt"
   .github/workflows/checks.yml:48:  uv run --locked pip-audit --disable-pip --require-hashes --requirement "$RUNNER_TEMP/locked-requirements.txt"
   docs/development.md:171:uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt
   docs/development.md:172:uv run --locked pip-audit --disable-pip --require-hashes --requirement locked-requirements.txt
   ```
2. Own probe: scratch Git repository (`scratch-vote-C2-claude-1/copy`) with the tree's `pyproject.toml`, `uv.lock`, `.gitignore`, `README.md` committed; line 171 run as printed (plus `--offline` and a scratch `UV_CACHE_DIR`):
   ```
   export rc=0
   Resolved 54 packages in 1ms
   $ git status --porcelain --untracked-files=all
   ?? locked-requirements.txt
   $ git check-ignore -v locked-requirements.txt ; echo "check-ignore rc=$?"
   check-ignore rc=1
   ```
   In TREE, `git check-ignore -v locked-requirements.txt` also gives rc=1. Line 172 (pip-audit) was not run: it needs the network.
3. Effect: `tools/h1/recording.py:38-55` (`clean`) returns False for an untracked path outside the output prefixes, and `record` (`:181`) then returns `2, 'DIRTY_TREE'`. I read this in the code; I did not run the recorder.
4. Requirement: R17/AC9 need the docs to name the command of the CI-only audit step; the printed command differs from the step in its output path. The H5-R1-C8 binding line ("leaves no non-ignored file in the tree") names the python-stage command only, so this is a second instance of the class, not a failed correction. `tools/AGENTS.md:5` ("Keep checks read-only") is about the check scripts and is weak support only.
5. Limit of the claim: the block describes a CI step, so a local run is a user choice; nothing in the shared check writes the file. This keeps the severity at MINOR. Not on the decided list (point 6 covers only "pip-audit runs in CI only"). Not PRE-EXISTING: the block is new in H5.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

<!-- vote file: votes/C2-claude-2.md -->

# C2 vote — voter claude-2

**Vote:** REAL
**Severity:** MINOR (doc drift; no acceptance criterion fails, no check fails)
**Input:** real (the `bash` block of `docs/development.md:170-173`, a tracked file; a developer who copies it is a documented user path)
**own_repro:** true

## Evidence

1. The docs present the block as the CI step ("The CI workflow has a separate step that runs pip-audit on the exact packages of `uv.lock`:"), but the printed commands are not the commands of the step (R17: the docs name the command):
   - `docs/development.md:171` `... --output-file locked-requirements.txt` (relative to the working directory)
   - `.github/workflows/checks.yml:47` `... --output-file "$RUNNER_TEMP/locked-requirements.txt"` (outside the checkout)
2. Own probe: scratch repository `OUT/scratch-vote-C2-claude-2/repo` with the tree's `pyproject.toml`, `uv.lock`, `.gitignore`, `README.md` committed; line 171 run verbatim (plus `--offline` and a scratch `UV_CACHE_DIR`):

   ```
   $ uv export --offline --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt >/dev/null; echo "export rc=$?"
   Resolved 54 packages in 1ms
   export rc=0
   $ git status --porcelain --untracked-files=all
   ?? locked-requirements.txt
   $ git check-ignore -v locked-requirements.txt; echo "check-ignore rc=$?"
   check-ignore rc=1
   ```

   The scratch repository uses the tree's `.gitignore`, so the file (1027 lines) stays untracked and not ignored. In TREE, `git check-ignore -v locked-requirements.txt` also gives rc=1.
3. Same class as accepted H5-R1-C8 (a printed docs command leaves a non-ignored file in the tree). The corrected block at `docs/development.md:94` now says "`.coverage` is not an ignored file" and keeps the data outside the tree; the audit block of the same H5 section does not.
4. Consequence read, not run: `tools/h1/recording.py:41` uses `status --porcelain=v1 -z --untracked-files=all`, so the left file makes the tree not clean for the recorder.

## Limits of this vote

- Line 172 (`pip-audit`) was not run: it needs the network.
- The requirement is weaker than in C8: the binding line of C8 names only the python-stage command, and `tools/AGENTS.md:5` ("Keep checks read-only") is about the check scripts, not about a docs block. The docs do not tell the reader to run the block locally. The finding stands on the mismatch between the printed commands and the CI step that the sentence describes, plus the side effect; this keeps it at MINOR.
- Not on the decided list (point 6 covers only that pip-audit is CI-only).

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

<!-- vote file: votes/C3-claude-1.md -->

# C3 — vote of claude-1

- **Vote:** REAL
- **Severity:** MINOR
- **Input:** real by user path, rare. No file in the tree is such a file today (every directory below `src/` and `tools/` with tracked `.py` files has an `__init__.py`; checked with `git ls-files`). The path is the documented one: a developer adds a directory of Python files without `__init__.py` and runs `tools/check.py`. If the input is judged synthetic, the severity is still MINOR.
- **own_repro:** true

## Evidence

Requirement (contract AC8): "Below 90 % the stage fails and prints the uncovered changed lines." / "With no changed source line, diff-cover reports no lines and the stage passes." The pass case is bound to "no changed source line". Here 40 changed executable source lines exist, none is executed, and the stage exits 0.
Cause: `pyproject.toml:230-234` has `source = ["src", "tools"]` and no `include_namespace_packages`; coverage 7.17.5 does not report never-imported files in directories without `__init__.py`.
`docs/development.md:164` ("When no changed line of `src/` or `tools/` has coverage information, the stage passes") describes the actual behaviour, so this is not doc drift; the gap is against AC8.

Probe (scratch repository under `scratch-vote-C3-claude-1/repo`; same `[tool.coverage.run]` without `patch`; base commit has `src/pkg/__init__.py`, `tools/keep.py`, `tests/test_a.py`; then untracked `tools/extra/run.py` and `src/newpkg/mod.py`, 20 assignment lines each): `python -m pytest -p no:cacheprovider -p pytest_cov -q --cov --cov-report=xml:<xml> tests`, then the command returned by the real `tools.check.coverage_command(<xml>, <base>)`. `Diff:` line removed.

```
=== A: no __init__.py (tools/extra/run.py, src/newpkg/mod.py)
pytest exit=0
filename="keep.py" filename="pkg/__init__.py"
diff-cover 11.0.4
No lines with coverage information in this diff.
coverage stage exit 0
=== B: with __init__.py
pytest exit=0
filename="keep.py" filename="extra/__init__.py" filename="extra/run.py" filename="newpkg/__init__.py" filename="newpkg/mod.py" filename="pkg/__init__.py"
Failure. Coverage is below 90%.
src/newpkg/mod.py (0.0%): Missing lines 1-20
tools/extra/run.py (0.0%): Missing lines 1-20
Total:   40 lines / Missing: 40 lines / Coverage: 0.0%
coverage stage exit 1
```

Both source roots behave the same. Not on the decided list. Not PRE-EXISTING (the stage is new in H5).

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}


---

<!-- vote file: votes/C3-claude-2.md -->

# C3 — vote by claude-2

Vote: REAL
Severity: MINOR
Input: real by user path (a developer adds a new directory with Python files under `src/` or `tools/` and no `__init__.py`, and no test imports it); rare. No directory in the tree is such a directory today (my check of every directory with tracked `.py` files under `src/` and `tools/`: none lacks `__init__.py`).
own_repro: true

Evidence
- Requirement: contract AC8 "Below 90 % the stage fails and prints the uncovered changed lines"; the only pass-without-measurement case in AC8 is "With no changed source line". Here 20 changed source lines exist under `tools/`, 0 are executed, and the stage exits 0.
- Cause: `pyproject.toml:230-234` `[tool.coverage.run]` has `source = ["src", "tools"]` and no `include_namespace_packages`; coverage 7.17.5 does not report a never-imported file in a directory without `__init__.py`, so `coverage.xml` has no entry and diff-cover has nothing to count. `docs/development.md:164` states the pass on "no coverage information", but does not say that new unexecuted code can be in that case.
- Probe: `scratch-vote-C3-claude-2/probe.sh A|B`. Scratch git repository with the tree's exact `[tool.coverage.run]` table (with `patch = ["subprocess"]`), base commit `src/pkg/__init__.py`, `tools/keep.py`, `tests/test_a.py`; then untracked `tools/extra/run.py` (20 assignments); `python -m pytest -p no:cacheprovider -q --cov --cov-report=xml:<xml> tests`; then the real `tools.check.coverage_command(<xml>, <base>)` from the review head. Literal output (stage arguments line removed):
```
=== A  (tools/extra/ without __init__.py)
pytest exit=0
filename="keep.py" filename="pkg/__init__.py"
diff-cover 11.0.4
Diff: db4c99a10cfc491405d9643f89aab1c804baefdb..HEAD, staged, unstaged and untracked changes
No lines with coverage information in this diff.
coverage stage exit 0
=== B  (same, with tools/extra/__init__.py)
pytest exit=0
filename="keep.py" filename="extra/__init__.py" filename="extra/run.py" filename="pkg/__init__.py"
diff-cover 11.0.4
Failure. Coverage is below 90%.
tools/extra/run.py (0.0%): Missing lines 1-20
Total:   20 lines
Missing: 20 lines
Coverage: 0.0%
coverage stage exit 1
```
- Severity: MINOR, a wrong result on a rare reachable input. Not MAJOR: the repository has no namespace-package directory, and a file that a test imports is measured in both layouts.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}


---

<!-- vote file: votes/C4-claude-1.md -->

# C4 — vote of claude-1

- **Vote:** NOT REAL
- **Severity if accepted:** MINOR
- **Input:** real (`tools/check_record.py --base REV`, the contract's "Record")
- **own_repro:** true (the facts reproduce; the cited requirements do not make them a difference)

## Evidence

Probe at review head `1de3732` (import only; the recorder was not run), `E` = the review environment:

```
$ PYTHONDONTWRITEBYTECODE=1 $E/bin/python -c "from tools.h1 import recording; print('COMMAND =', recording.COMMAND); print('OVERRIDES =', sorted(recording.OVERRIDES))"
COMMAND = ['uv', 'run', '--locked', 'python', 'tools/check.py']
OVERRIDES = ['NODE_OPTIONS', 'NODE_PATH', 'PYTEST_ADDOPTS', 'PYTEST_DISABLE_PLUGIN_AUTOLOAD', 'PYTEST_PLUGINS', 'PYTHONHOME', 'PYTHONPATH']
$ git grep -n -c -i parallel -- tools/check_record.py tools/h1/recording.py     -> no output, rc=1
$ git diff --stat 4a8935e a22ed9e -- tools/h1/recording.py tools/check_record.py | wc -l   -> 0
$ sed -n 216p tools/h1/recording.py
        command = COMMAND + ['--base', selected, '--events-file', str(frames)]
```

The facts are true: a record always runs the serial python stage, and no doc sentence says so explicitly.
They are not a difference from the spec, the contract or a doc:

1. H5-N1 (binding, later than spec items 1 and 4) names the way to ask: "parallel stays available when asked
   for (tools/check.py --parallel, ...)". That path exists. No requirement says a record can be parallel.
2. H5-B6 and H5-Q7 forbid the change that the candidate implies: the recorder files change in "exactly the
   two stage-list lines" and "nothing else". H5-Q2 and H5-LM forbid a new variable. A `--parallel` recorder
   option cannot be delivered inside H5.
3. Contract row R1 and AC1: `tools/check.py --base X` (the record's command) "runs pytest serially (no `-n`,
   H5-N1)"; R23: the record has "python counts as AC1". The record does what the contract states.
4. Contract AC4 and decided points 1 and 2: the 15-minute target is a documented known limit with the serial
   stage; "It is not a failure of the check." The 3044.98 s in `H5-full-suite.log` is that decided limit.
5. Docs: `docs/development.md:18,91` say the `python` stage runs serially; `:99` says a parallel run is asked
   for with `tools/check.py --parallel`. No sentence says a record can be parallel, so no doc misstates
   behaviour (REVIEW.md: MINOR doc drift is drift "that misstates behaviour"). A missing extra sentence is
   an extra-documentation wish, not a finding.

The "new evidence" (the native-PostgreSQL remedy does not reach a record) is a design note for a later
ticket (change the default or the recorder after the owner moves PostgreSQL); it is not reachable wrong behaviour now.

{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

<!-- vote file: votes/C4-claude-2.md -->

# C4 — vote of claude-2

Vote: NOT REAL
Severity if accepted: MINOR
Input: real (`tools/check_record.py --base REV`, the contract's Record command)

Evidence
1. The facts in the candidate reproduce (own probe at the review head, import only, recorder not run):
   $ PYTHONDONTWRITEBYTECODE=1 $E/bin/python -c "import inspect; from tools.h1 import recording; print('COMMAND =', recording.COMMAND); src=inspect.getsource(recording); print('parallel in recording:', 'parallel' in src)"
   COMMAND = ['uv', 'run', '--locked', 'python', 'tools/check.py']
   parallel in recording: False
   $ grep -c -i parallel tools/check_record.py tools/h1/*.py      -> 0 for every file
   $ grep -n add_argument tools/check_record.py                   -> --repo, --base, --label, --rerun only
   $ git diff --stat 4a8935e a22ed9e -- tools/h1/recording.py tools/check_record.py | wc -l   -> 0
   recording.py:214-216 builds the child env from os.environ minus OVERRIDES and runs COMMAND + ['--base', sha, '--events-file', frames]: no path to --parallel.
2. No cited requirement says a record must be able to run in parallel:
   - H5-N1 (binding): "parallel stays available when asked for (tools/check.py --parallel, ...)". It names the one entry point, and that entry point exists (tools/check.py:139).
   - H5-B6 (binding): the Implementor "may change exactly the two stage-list lines ... changes nothing else in those files, keeps the recorder strict". A recorder --parallel option is forbidden in H5, so its absence is the required state.
   - Contract AC4: the 15-minute record target "is a documented known limit on this machine ... It is not a failure of the check." Decided points 1 and 2 cover the serial stage and the missed target (log: `1 failed, 4469 passed in 3044.98s`).
   - AC12 lists what docs/development.md must state; "a record cannot be parallel" is not in the list.
3. No document misstates behaviour. `git grep -n -i parallel -- docs tools/AGENTS.md` gives only lines that tie parallel to `tools/check.py --parallel`; docs/development.md:595 and tools/AGENTS.md:9 give the recorder synopsis `[--repo PATH] [--base REV] [--label TEXT] [--rerun]`, which equals the code. REVIEW.md counts docs that "state behaviour the code no longer has"; a missing sentence is not that.
4. What remains is a wish: after PostgreSQL moves, a later change must make the record parallel (default or option). That is follow-up scope for the owner, outside H5 by H5-B6, not a difference at this head.

own_repro: true (the facts reproduce; the requirement does not say what the candidate needs)

{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}


---

## Votes (jsonl)

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
