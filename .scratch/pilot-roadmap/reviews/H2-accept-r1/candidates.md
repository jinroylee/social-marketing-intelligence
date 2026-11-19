# H2-accept-r1 candidates (merged from hunt-L1..L4; no votes in this file)

Head 415e1c03ab4869731c4c2bfcf98908ca1f8b4efb. Subject: `git diff 7238df5 HEAD -- tools tests` (A1..A7). Baseline b662c7a.
Baseline check: `git ls-tree -r --name-only b662c7a -- tools | grep -c role_worktrees` prints `0`, and no `role_worktrees`/`foreign_advisory` test exists at b662c7a, so the whole tool is new and no candidate is PRE-EXISTING.
Decided list (H2-decided.md H2-R1..R4, known issues H2-R5-C1): no entry covers uv variables, PATH or `ps` locale; nothing was dropped as decided.
Hunt results: L1 1 finding (+2 potential risks), L2 2 findings, L3 1 finding, L4 NO CANDIDATES (+3 potential risks). Detail files: hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md.

## C1 - managed_environment removes a fixed list of six names; other uv/venv variables still reach managed children
- Lenses: L2 (S01-RK-L2-1, proposed MAJOR), L3 (S01-RK-L3-1, proposed MINOR), L4 (potential risk R1, no repro). Tag: hostile-input / behaviour-change. Proposed severity: MAJOR (L3 rated MINOR: the recorded attempt-5 run had none of these set).
- PRE-EXISTING: no (file absent at b662c7a).
- File:line: `tools/role_worktrees/runtime.py:13-26` (`OVERRIDES`, `SELECTIONS`, `managed_environment`); the same dict feeds `Runtime.prepare` (`runtime.py:47`), `reader_environment` (`runtime.py:27`) and `execution.run` (`execution.py:76`). Test `tests/test_role_worktrees_evidence.py::test_A6_managed_environment_drops_environment_selection` covers only the six names. `docs/development.md:472-473` says nothing is left for uv to report before the runner starts.
- Expected: accepted.md H2-A6: "Managed children must not inherit the caller's virtual-environment selection (VIRTUAL_ENV and any equivalent uv/venv selection variables) - the role's own environment is selected by the tool"; the documented acceptance invocation "must yield evidence whose frames match the log". Contract AC18: tests import application modules from the role's pinned source path.
- Actual: only VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT are dropped. Other uv variables inherited from the operator shell make uv print before the runner's first frame (RECORD_INVALID mechanism), fail the child, select a different environment, or change what is installed.
- Reproduction A (L2; real repo `reader_environment`, real uv 0.13.9; `uv run --locked python -c 'print("RUNNER-FIRST-FRAME")'` with the returned env while the caller has the variable set):
```
$ python3 -I .../scratchpad/envprobe.py
baseline                                 rc=0 pre-runner-lines=0
UV_FROZEN                                rc=0 pre-runner-lines=1 warning: Ignoring `UV_FROZEN` because `--locked` was provided
UV_NO_PROJECT                            rc=0 pre-runner-lines=1 warning: `--locked` has no effect when used alongside `--no-project`
UV_COMPILE_BYTECODE                      rc=0 pre-runner-lines=1 Bytecode compiled 0 files in 39ms
UV_NO_MANAGED_PYTHON                     rc=0 pre-runner-lines=3 Using CPython 3.14.0 interpreter at: /opt/homebrew/opt/python@3.14/bin | Removed virtual environment at: ... | Creating virtual environment at: ...
UV_PYTHON_PREFERENCE=only-system         rc=0 pre-runner-lines=3 Using CPython 3.14.0 interpreter at: ... | Removed virtual environment at: ... | Creating virtual environment at: ...
UV_CONFIG_FILE=missing                   rc=2 pre-runner-lines=1 error: failed to open file `/nonexistent.toml`: No such file or directory (os error 2)
UV_EXCLUDE_NEWER                         rc=1 pre-runner-lines=4 Resolving despite existing lockfile due to addition of global exclude ... | error: The lockfile at `uv.lock` needs to be updated, but `--locked` was provided.
RUST_LOG (uv=debug)                      rc=0 pre-runner-lines=14 DEBUG uv 0.13.9 (...)
VIRTUAL_ENV (stripped)                   rc=0 pre-runner-lines=0
```
  (UV_NO_SYNC, UV_ISOLATED, UV_OFFLINE, UV_LINK_MODE, UV_VERBOSE, UV_PYTHON_DOWNLOADS gave no output under uv 0.13.9 in this probe. Script: L2's scratchpad `envprobe.py`; the hunt-L2.md file has the context.)
- Reproduction B (L3; uv 0.9.10):
```
$ cd REPO && UV_ISOLATED=1 UV_NO_EDITABLE=1 UV_NO_DEV=1 UV_FROZEN=1 VIRTUAL_ENV=/x UV_PYTHON=/y \
    python3 -B -c "import os; from tools.role_worktrees.runtime import managed_environment as m; e=m(os.environ); print(sorted(k for k in e if k.startswith('UV_') or k in ('VIRTUAL_ENV','CONDA_PREFIX')))"
['UV_FROZEN', 'UV_ISOLATED', 'UV_NO_DEV', 'UV_NO_EDITABLE', 'UV_NO_ENV_FILE']
$ UV_PROJECT_ENVIRONMENT=<S>/e3 UV_CACHE_DIR=<S>/cache UV_NO_CONFIG=1 uv run --locked python -c "import sys;print(sys.prefix)"
<S>/e3
$ UV_ISOLATED=1 <same> uv run --locked python -c "import sys;print(sys.prefix)"
Installed 10 packages in 7ms
<S>/cache/builds-v0/.tmp5qazQ3
$ UV_NO_EDITABLE=1 UV_PROJECT_ENVIRONMENT=<S>/e1 uv sync --locked --no-config --project src ; <S>/e1/bin/python -c "import smi_review;print(smi_review.__file__)"
<S>/p2/e1/lib/python3.12/site-packages/smi_review/__init__.py     (default: <S>/p2/src/src/smi_review/__init__.py)
$ UV_FROZEN=1 UV_PROJECT_ENVIRONMENT=<S>/e4 uv sync --locked --no-config --project src
error: the argument '--locked' cannot be used with '--frozen'
$ UV_NO_DEV=1 ... uv sync --locked ... ; <S>/e2/bin/python -c "import pytest"
ModuleNotFoundError: No module named 'pytest'
```
- Instances: every uv variable not in the six, via `execution.run`, `Runtime.prepare` and `reader_environment`: UV_FROZEN, UV_NO_PROJECT, UV_COMPILE_BYTECODE, UV_NO_MANAGED_PYTHON, UV_MANAGED_PYTHON, UV_PYTHON_PREFERENCE, UV_SYSTEM_PYTHON, UV_CONFIG_FILE, UV_EXCLUDE_NEWER, UV_ISOLATED (uv 0.9.10), UV_NO_EDITABLE, UV_NO_DEV, UV_NO_GROUP, UV_NO_DEFAULT_GROUPS, UV_NO_BUILD, RUST_LOG.
- Open question for voters: does "equivalent uv/venv selection variables" mean only environment-selection names (the six), or every uv variable that changes output/selection? Do the variables need to be in the operator shell, and is that in scope?

## C2 - managed children keep the control checkout's venv through PATH
- Lens: L1 (S01-RK-L1-1, proposed MAJOR). Tag: spec-intent / behaviour-change. Proposed severity: MAJOR.
- PRE-EXISTING: no (file absent at b662c7a).
- File:line: `tools/role_worktrees/runtime.py:14-23` (`SELECTIONS`, `managed_environment` keeps `PATH`); used by `execution.py:76-80`, `runtime.py:47`.
- Expected: accepted.md H2-A6 (same sentence as C1: no inherited virtual-environment selection, "the role's own environment is selected by the tool"); contract AC18: "The environment used for tests imports application modules from that role's pinned source path."
- Actual: a caller started with `uv run` (the documented acceptance invocation, and `dbtest_lock.sh --managed`) has `<control>/.venv/bin` first on PATH. A managed `run -- python ...` or `-- pytest ...` resolves the bare command to the control checkout's interpreter and imports the control checkout's editable `src`, not the role's pinned source. No error or warning. `uv run --locked ...` is unaffected, so attempt 5 passes.
- Reproduction 1 (function level, no database):
```
cd /private/tmp && REPO=<tree> python3 -B <scratchpad>/path_probe.py
VIRTUAL_ENV in managed env: False
PATH first entry: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv
/Users/makinarocks/workspace/personal/social-marketing-intelligence/src/smi_ingestion/__init__.py
```
- Reproduction 2 (end to end through the wrapper, real managed review run):
```
PATH=/opt/miniconda3/bin:$PATH .scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -c "import sys,smi_ingestion,os;print('prefix',sys.prefix);print('module',smi_ingestion.__file__);print('VIRTUAL_ENV' in os.environ)"
stdout.log:
prefix /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv
module /Users/makinarocks/workspace/personal/social-marketing-intelligence/src/smi_ingestion/__init__.py
False
control (-- uv run --locked python -c ...):
prefix /Users/makinarocks/smi-h2/environments/review/197e8844d9ed4b0aac5b06416e1616d2
module /Users/makinarocks/smi-h2/sources/review/197e8844d9ed4b0aac5b06416e1616d2/tree/src/smi_ingestion/__init__.py
```
- Instances: every managed `run` whose command is not `uv run` or an explicit interpreter path (all roles); `Runtime.prepare` gets the same PATH (its import probe uses an explicit interpreter, so it is unaffected).
- Open question for voters: is PATH an "equivalent venv selection variable" under A6, or is a bare command resolved through the caller's PATH the caller's responsibility?

## C3 - overlap witness never matches when the role environment path has non-ASCII characters and `ps` runs in the C locale
- Lens: L2 (S01-RK-L2-2, proposed MINOR). Tag: text-unicode. Proposed severity: MINOR.
- PRE-EXISTING: no (`acceptance.py` absent at b662c7a).
- File:line: `tools/role_worktrees/acceptance.py:20-28` (`role_pytest`) fed by `acceptance.py:49-52` (`ps -p PID -o args=`, decoded UTF-8 with `errors='replace'`). The A3 tests (`tests/test_role_worktrees_accept.py::test_A3_*`) use ASCII temp paths only.
- Expected: accepted.md H2-A3: the witness must recognise the actual managed pytest process for each role (the interpreter of that role's environment under any of its names).
- Actual: macOS `ps` prints non-ASCII bytes as `M-` escapes in the C/POSIX locale (the witness inherits the caller's locale). A layout root with non-ASCII characters never matches, `overlap_witness` stays null, acceptance cannot complete (the A3 symptom). Under UTF-8 the match works only if the NFC/NFD form of `ps` output equals the recorded path.
- Reproduction (real `role_pytest`; child argv[0] `<dir>/환경é/bin/python3`, args `-m pytest`):
```
NFC default NFC match True  '...scratchpad/uni/환경é/bin/python3 -m pytest'
NFC default NFD match False '...scratchpad/uni/환경é/bin/python3 -m pytest'
NFC {'LC_ALL': 'C'} NFC match False 'cratchpad/uni/M-mM^YM^XM-jM-2M-=M-CM-)/bin/python3 -m pytest'
NFC {'LC_ALL': 'en_US.UTF-8'} NFC match True '...scratchpad/uni/환경é/bin/python3 -m pytest'
NFD {'LC_ALL': 'C'} NFD match False "-'M-aM^FM-<eM-LM^A/bin/python3 -m pytest"
NFD {'LC_ALL': 'en_US.UTF-8'} NFD match True '...scratchpad/uni/환경é/bin/python3 -m pytest'
```
  (columns: dir-name form, locale, recorded-path form, result.)
- Instances: the single `ps` call in `python_witness`.
- Open question for voters: is a non-ASCII layout root in scope for acceptance (the real layout is `/Users/makinarocks/smi-h2`, ASCII)?

## Not candidates (potential risks without reproduction; listed for the record)
- AC18/R67 contract text still says "prepared before freezing" and does not mention the post-freeze settle sync (L1 P1, L3, L4 R3, L2). All four lenses checked the behaviour: the sync writes nothing into the frozen source, `validate` and `dependency_signature` run after it, source stat hash unchanged, and AC18 holds. Wording gap only; no behaviour defect.
- `python_witness` takes the first matching pid; nested `sys.executable -m pytest` children of the suite now match `role_pytest` (L4 R2, L3). The main pytest is normally the lower pid and stays alive; no repro.
- `tests/foreign_advisory_support.py::overlap_two_runs` terminates backends by recorded pid filtered by `usename = current_user`; pid reuse could hit another role's backend, only on an already-failing path (L1 P2, L2). No repro.
- `foreign_waiters` closes psycopg connections that a thread may still be blocked in, failure path only (L2, L3).
- Remaining fixed 5 s/10 s waits in untouched-by-A4 tests and legacy unbounded `ThreadPoolExecutor` joins (L3). Same shape as A4, passed concurrently in the recorded runs; legacy joins are outside A7's scope.
- `Runtime.prepare` runs uv with the full inherited environment including the three role DB bindings; constraint 8 speaks of the managed child (L1 P1 note).
- `UV_PYTHON` dropped from prepare and run; an operator who relied on it gets `dependency_setup` (L2). Follows A6's instruction.

## Counts
Candidates: 3 (C1 MAJOR proposed, C2 MAJOR proposed, C3 MINOR proposed). PRE-EXISTING: 0.
