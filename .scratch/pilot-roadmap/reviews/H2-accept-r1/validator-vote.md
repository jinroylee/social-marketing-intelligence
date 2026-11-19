# H2-accept-r1 validator vote (blind third vote)

Head 415e1c03ab4869731c4c2bfcf98908ca1f8b4efb (detached), managed validator source, generation 10af1380c2064b2d81704a249a3b8340. Subject `git diff 7238df5 HEAD -- tools tests` (A1..A7). uv 0.9.10. Caller locale en_US.UTF-8.
I did not open claude-votes.md, hunt-*.md or any isolation-list path. Full suite not rerun (check records/attempt-5 evidence not contradicted).
Own managed runs (through dbtest_lock.sh --managed validator): validator-20261119205930-21319 (outer refusal, see C1), validator-20261119205942-21746 (child code 0).

## C1 — PRODUCT DECISION (MINOR if held in scope)
Evidence (own):
- `UV_FROZEN=1 dbtest_lock.sh --managed validator -- ...` → the wrapper's OUTER `uv run --locked python tools/manage_role_worktrees.py` fails first: `error: the argument '--locked' cannot be used with '--frozen'` (no run dir created). The documented acceptance invocation is also `uv run --locked ...`, so variables that conflict with `--locked` break the caller before the tool and cannot reach a managed child on that path.
- `RUST_LOG=uv=debug dbtest_lock.sh --managed validator -- sh -c '...; uv run --locked python -c "print(\"RUNNER-FIRST-FRAME\")..."'` → result.json `{'origin':'child','status':'child','code':0}`; stdout.log line 5 `DEBUG uv 0.9.10 (44f5a14f4 2025-11-17)`, 34 DEBUG lines, `RUNNER-FIRST-FRAME` only at line 37. For a check.py child this is pre-runner output, i.e. the A6 RECORD_INVALID mechanism.
- Code: runtime.py:12-23 drops exactly VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT; docs/development.md:472-474 lists the same six and says "nothing for uv to report before the runner".
Two readings of H2-A6 "VIRTUAL_ENV and any equivalent uv/venv selection variables":
- (a) Only the caller-injected environment/project/interpreter selection (what `uv run` from the control checkout supplies). Operator-shell uv options such as RUST_LOG, UV_COMPILE_BYTECODE, UV_NO_DEV and UV_EXCLUDE_NEWER are operator configuration that the outer `uv run` also honours. The six names (+PATH, see C2) are then sufficient and C1 is NOT REAL.
- (b) A managed child must be hermetic against every inherited uv variable that changes interpreter/environment selection, sync mode or pre-runner output. Then C1 is REAL, MINOR: the input (operator shell exporting such variables) is rare but reachable, as RUST_LOG shows.
Interpreter-selection names (UV_PYTHON_PREFERENCE, UV_MANAGED_PYTHON/UV_NO_MANAGED_PYTHON, UV_SYSTEM_PYTHON, UV_ISOLATED) are closest to "equivalent selection" under either reading. I did not reproduce them myself because they rebuild the role environment (L2's output shows "Removed virtual environment").
CORRECTION INSTRUCTION (if accepted):
- Behaviour: `managed_environment` removes every inherited `UV_*` variable and `RUST_LOG` that the tool does not set itself. The Answerer names any keep-list (e.g. index/auth/network variables needed by `Runtime.prepare` sync). The tool's own UV_PROJECT_ENVIRONMENT/UV_CACHE_DIR/UV_NO_CONFIG/UV_NO_ENV_FILE stay. Same dict feeds execution.run, Runtime.prepare and reader_environment.
- Regression first: `tests/test_role_worktrees_evidence.py::test_A6_managed_environment_drops_uv_behaviour_variables`, parametrized over UV_FROZEN, UV_NO_PROJECT, UV_COMPILE_BYTECODE, UV_NO_MANAGED_PYTHON, UV_PYTHON_PREFERENCE, UV_SYSTEM_PYTHON, UV_ISOLATED, UV_NO_EDITABLE, UV_NO_DEV, UV_EXCLUDE_NEWER, UV_CONFIG_FILE, RUST_LOG. Input: inherited env with that name set. Expected: the env passed to the controlled `launch` spy of `execution.run` and the env of `Runtime.prepare` (controlled subprocess spy) lack the name, and the tool-set UV_* values are present. Fails on the current head.
- Scope: runtime.py (+ docs/development.md:472-474 wording) and the new test only. Do not loosen tools/h1 evidence validation and do not change the A6 regression's existing assertions.

## C2 — REAL, MAJOR
Evidence (own):
- Function level (`cd /private/tmp; VIRTUAL_ENV=<control>/.venv PATH=<control>/.venv/bin:$PATH python3 -I -B c2probe.py <tree>`, using the real `managed_environment`):
  `VIRTUAL_ENV in managed env: False` / `PATH first entry: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin` / bare `python` → `sys.prefix .../social-marketing-intelligence/.venv`, `smi_ingestion` from `.../social-marketing-intelligence/src/smi_ingestion/__init__.py`.
- End to end (run validator-20261119205942-21746, documented wrapper, no PATH edits beyond adding /opt/miniconda3/bin for uv):
  `== bare python` → `prefix /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv`, `module /Users/makinarocks/workspace/personal/social-marketing-intelligence/src/smi_ingestion/__init__.py`
  `== uv run` → `prefix /Users/makinarocks/smi-h2/environments/validator/10af1380c2064b2d81704a249a3b8340`, `module .../sources/validator/10af1380c2064b2d81704a249a3b8340/tree/src/smi_ingestion/__init__.py`
Why REAL: `uv run` activates the control venv by setting VIRTUAL_ENV and prepending `<venv>/bin` to PATH. The tool strips VIRTUAL_ENV but keeps the PATH half of the same selection. H2-A6 says "the role's own environment is selected by the tool". AC18 says "The environment used for tests imports application modules from that role's pinned source path". A managed `run -- pytest ...` / `-- python -m pytest ...`, a normal reviewer/validator command through the activated wrapper, silently tests the control checkout's working tree, not the pinned SHA. No error or warning. Wrong result on a reachable, contract-covered input → MAJOR. Attempt 5 passes only because its command starts with `uv run --locked`.
CORRECTION INSTRUCTION:
- Behaviour: in managed execution (execution.run, reader_environment and Runtime.prepare via managed_environment), PATH entries that belong to the dropped caller selection (`<inherited VIRTUAL_ENV>/bin`, `<inherited CONDA_PREFIX>/bin`, compared after path normalization) are removed. The role environment's `bin` (state.paths.environment/bin) is put first, so bare `python`/`pytest` resolve to the role environment and import the pinned source. Other PATH entries keep their order (uv, git, npm, ps stay resolvable). Prepare's explicit-interpreter probe is unchanged.
- Regression first: `tests/test_role_worktrees_evidence.py::test_A6_managed_run_bare_python_uses_role_environment`. Input: inherited env {VIRTUAL_ENV=<tmp>/foreign/.venv, PATH=<tmp>/foreign/.venv/bin:/usr/bin:/bin} and a synthetic layout with environment <tmp>/env; run with a controlled pool and launch spy. Expected: the captured env has no VIRTUAL_ENV, no `<tmp>/foreign/.venv/bin` in PATH, PATH's first entry is `<tmp>/env/bin`, and `/usr/bin` and `/bin` keep their order. Fails on the current head (first entry is the foreign bin). Optional second case through a real interpreter: a stub `<tmp>/env/bin/python` script that prints a marker, resolved by `shutil.which('python', path=env['PATH'])`.
- Scope: runtime.py/execution.py PATH handling, the new test and docs/development.md:472 sentence. No change to the six SELECTIONS semantics, to h1 evidence or to other existing tests.

## C3 — REAL, MINOR
Evidence (own; real `role_pytest`, child started via `exec -a "<tmp>/uni/레이아웃é/env/bin/python3"` with `-m pytest` in its args; role env interpreter):
```
inherited True                 'chpad/uni/레이아웃é/env/bin/python3 ... -m pytest'
{'LC_ALL': 'C'} False          'M-lM^[M^CM-CM-)/env/bin/python3 ... -m pytest'
{'LC_ALL': 'en_US.UTF-8'} True 'chpad/uni/레이아웃é/env/bin/python3 ... -m pytest'
```
Contract R14 (AC14): "Destinations contain spaces, CJK and accented characters … Literal valid paths work." acceptance.py:49-52 runs `ps -p PID -o args=` with the caller's locale. Under C/POSIX, macOS `ps` escapes non-ASCII bytes, `role_pytest` never matches, `overlap_witness` stays null and acceptance cannot complete. The input is rare (the real layout is ASCII; operator locale is UTF-8) but it is covered by the contract and reachable → MINOR.
CORRECTION INSTRUCTION:
- Behaviour: `python_witness` obtains process args independently of the caller's locale. Run `ps` with an explicit UTF-8 LC_ALL/LC_CTYPE (verify that the locale exists on the host), or read argv bytes some other way. Then compare the raw bytes against `os.fsencode` of the recorded `<environment>/bin` prefix: exact bytes, no Unicode normalization, no `errors='replace'` match. All other witness conditions stay (same run_id, two groups, open python frames, live re-observation, name must exist in that bin).
- Regression first: `tests/test_role_worktrees_accept.py::test_A3_witness_matches_non_ascii_environment_under_c_locale`. Input: tmp `<tmp>/레이아웃é/env/bin/python3` (symlink to sys.executable); a real child whose ps args are `<that path> -m pytest ...` (e.g. via `exec -a` with a sleeping `-c`); monkeypatch os.environ LC_ALL=C; synthetic layout/ownership/events as in the existing A3 tests. Expected: `python_witness` returns that child's pid for the role. Null on the current head. Also keep an ASCII-path case and a foreign-interpreter negative case under LC_ALL=C.
- Scope: acceptance.py witness/ps call and the new test only.

```jsonl
{"candidate":"C1","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
