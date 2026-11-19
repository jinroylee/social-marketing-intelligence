# Hunt L2 (hostile input) - H2-A8 correction, `git diff 415e1c0 HEAD -- tools tests` (HEAD 503f88b)

Probes live in my scratch dir (`.../scratchpad/L2x`, `p1.py`, `p2.py`); nothing was written inside the repo. No database test was run.
Subject code: `tools/role_worktrees/runtime.py` `managed_environment` / `search_path`, callers `execution.py:76`, `runtime.py:49`, `runtime.py:69`.

Classes checked with no defect found (probe `p1.py`, literal results at the end):
trailing slash, doubled slash inside, `..` segment, relative VIRTUAL_ENV (`.venv` vs `.venv/bin`), empty PATH entries kept, whitespace-only PATH, role bin duplicate with trailing slash,
NFC/NFD and full-width entries (kept, not folded; no false removal), 200000-entry PATH (no problem), CONDA_PREFIX bin kept, absent/empty PATH left alone, VIRTUAL_ENV bin dropped when spelled identically.
Call sites: execution.run, reader_environment and Runtime.prepare all pass the role environment. The database lease helper (`database.py:138`) and the launch-failure/signal paths reuse the same `env`; `git grep` finds no other `env=` builder in tracked `tools/` (h1 `recording.py:214` inherits the child's already-managed PATH). No old-style call of `managed_environment` remains.
A6: the PATH change adds no output; Popen resolves bare argv[0] with `env['PATH']`, as the new run tests confirm. The overlap witness (`acceptance.py:role_pytest`) matches full `<environment>/bin/python* -m pytest`; sys.executable is the full path for a bare `python`, so it is unaffected.

---

## H2-R2-L2-1 - MINOR - hostile-input (path containing the PATH separator)

- file:line: `tools/role_worktrees/runtime.py:41-44` (`own=os.path.join(environment,'bin')` then `os.pathsep.join([own,*kept])`)
- expected: constraint 40 / R140: "the child's PATH has the role's environment `bin` directory first"; every bare `python`/`python3`/`pytest` runs from the role's environment.
- actual: the role bin is joined into PATH as one string. When the layout root contains `:` the string is split by the OS into two PATH entries and the role's `bin` is not an entry at all. `Config.load` -> `absolute()` (`model.py:123-128`) accepts `:` (it rejects only control characters, `..`, symlinks), and uv creates environments there (`uv venv a:b/venv` succeeds; only the stdlib `venv` refuses). Bare `python3` then resolves to a third interpreter that is neither the role's nor the caller's (before the fix it resolved to the caller's). No refusal, no warning.
- reproduction: `python3 $S/p2.py $S` (role environment `$S/a:b/venv`, caller env bin first, `/opt/homebrew/bin:/usr/bin:/bin` after):
  ```
  PATH = $S/a:b/venv/bin:/opt/homebrew/bin:/usr/bin:/bin
  bare python prefix: /opt/homebrew/opt/python@3.14/Frameworks/Python.framework/Versions/3.14
  expected role env : $S/a:b/venv
  no-colon control   : $S/ab/venv
  ```
  (With no interpreter on the remaining PATH, `python` is a launch failure: `FileNotFoundError: [Errno 2] No such file or directory: 'python'`.)
- instances: any layout root, any role (the same string is built in all three call sites). The preparation path (`uv sync` PATH) gets the same split string.
- note: not in the known-issue list (H2-AR1-C3 is about non-ASCII). Reachability is low (a directory name with `:`), hence MINOR.

## H2-R2-L2-2 - MINOR - hostile-input (inherited VIRTUAL_ENV that is a system prefix)

- file:line: `tools/role_worktrees/runtime.py:43-45`
- expected: constraint 40: "no removal of CONDA_PREFIX or system directories"; "other inherited entries keep their order" so git/uv/npm/ps stay resolvable.
- actual: the dropped set is `normpath(VIRTUAL_ENV/bin)` with no check that it is an environment. `VIRTUAL_ENV=/usr` (or `/`, `/opt/homebrew`) removes `/usr/bin` (`/bin`, `/opt/homebrew/bin`) from the child's PATH, so `git` stops resolving.
- reproduction (python3 inline, `managed_environment({'VIRTUAL_ENV':'/usr','PATH':'/c/.venv/bin:/usr/bin:/bin'},'/roles/env')`):
  ```
  /roles/env/bin:/c/.venv/bin:/bin
  FileNotFoundError: [Errno 2] No such file or directory: 'git'
  ```
  `p1.py` also shows `VE=/ -> '/roles/env/bin:/c/.venv/bin:/usr/bin'` and `VE=/opt/homebrew -> '/roles/env/bin:/usr/bin'`. Through `execution.run` this ends as a `launch_failure` result.
- instances: the three call sites; any VIRTUAL_ENV value that equals the parent of a real system `bin`.
- note: contrived input; the literal contract wording ("no entry for the inherited VIRTUAL_ENV's bin") and the "no removal of system directories" sentence conflict here; I report it only as the hostile-input edge.

## H2-R2-L2-3 - MINOR - hostile-input (normalization is lexical only)

- file:line: `tools/role_worktrees/runtime.py:44-45` (`os.path.normpath` only)
- expected: accepted.md H2-A8 and constraint 40: "no entry for the `bin` directory of the inherited VIRTUAL_ENV (compare after path normalization)"; R140: "no control-checkout ... import".
- actual: entries that name the same directory with a different spelling are kept: symlinked parent (`/tmp` vs `/private/tmp`), doubled leading slash (`//x`, which `normpath` keeps), letter case on this case-insensitive macOS volume, NFC vs NFD names. A caller-only executable then still resolves to the control checkout's environment (bare `python`/`python3`/`pytest` stay shadowed by the role bin that is now first, so only names absent from the role environment leak).
- reproduction (`$S/L2x`, `linkdir -> real`, executable `caller-only-tool` only in the caller's `.venv/bin`):
  ```
  VIRTUAL_ENV $S/linkdir/.venv | PATH entry $S/linkdir/.venv
    child PATH -> $S/ab/venv/bin:/usr/bin:/bin
    caller-only-tool -> FileNotFoundError
  VIRTUAL_ENV $S/linkdir/.venv | PATH entry $S/real/.venv
    child PATH -> $S/ab/venv/bin:$S/real/.venv/bin:/usr/bin:/bin
    caller-only-tool -> control-checkout-tool
  VIRTUAL_ENV /c/.venv | PATH entry /$S/real/.venv      (leading '//')
    child PATH -> $S/ab/venv/bin:/$S/real/.venv/bin:/usr/bin:/bin
    caller-only-tool -> control-checkout-tool
  ```
  and `p1.py`: `symlink spelled differently -> '/roles/env/bin:/private/tmp/v/bin:/usr/bin'`, `case -> '/roles/env/bin:/C/.VENV/bin:/usr/bin'`, `unicode NFD vs NFC -> '/roles/env/bin:/c/café/bin:/usr/bin'`.
- instances: all three call sites. In the documented `uv run` invocation uv builds PATH and VIRTUAL_ENV from the same string (checked with uv 0.9.10 through a symlinked directory: both canonical `/private/...`), so the mismatch needs an operator-set VIRTUAL_ENV; reachability low.

## H2-R2-L2-4 - POTENTIAL RISK (test gap, no failing behaviour shown) - tests do not cover all R140 forms

- file:line: `tests/test_role_worktrees_evidence.py:190-245`
- expected: R140 runs, per role: bare `python -c`, bare `pytest` on one test (same two values), the explicit interpreter, and `uv run --locked python -c` with the same report.
- actual: no new test runs a bare `pytest` (the test environments are built with `with_pip=False`, so no `pytest` entry exists; `grep` of the A8 tests for a bare `pytest` command returns nothing, exit 1) and none runs `uv run --locked python -c`; the uv form is a stand-in script that runs a bare `python` stage. `test_A8_explicit_role_interpreter_still_uses_role_environment` passes on the old code (it is a guard, not a regression test). Cross-role leakage is not asserted (each case checks only the run's own role). The other new cases fail on the pre-fix head (signature change plus caller-bin-first PATH), and no existing H2 test was weakened (the only edits are the new second argument at `test_role_worktrees.py:565` and `test_role_worktrees_evidence.py:112`).
- reproduction: `git grep -n "A8" tests` lists 9 tests, none with `pytest`/`uv run --locked python -c`; `sed -n '/H2-A8/,$p' tests/test_role_worktrees_evidence.py | grep -n "'pytest'"` -> exit 1.

---

## Probe output used above (`python3 $S/p1.py`, trimmed to the label and child PATH)

```
VE=/usr -> '/roles/env/bin:/c/.venv/bin:/bin:/usr/local/bin'
VE=/ -> '/roles/env/bin:/c/.venv/bin:/usr/bin'
VE=/opt/homebrew -> '/roles/env/bin:/usr/bin'
VE relative .venv -> '/roles/env/bin:/usr/bin'
VE trailing // -> '/roles/env/bin:/usr/bin'
VE .. -> '/roles/env/bin:/usr/bin'
symlink spelled differently -> '/roles/env/bin:/private/tmp/v/bin:/usr/bin'
case -> '/roles/env/bin:/C/.VENV/bin:/usr/bin'
empty entry -> '/roles/env/bin:::/usr/bin:'
whitespace PATH -> '/roles/env/bin:   '
unicode NFD vs NFC -> '/roles/env/bin:/c/café/bin:/usr/bin'
fullwidth -> '/roles/env/bin:/c/ｖ/bin:/usr/bin'
role bin dup + trailing slash -> '/roles/env/bin:/usr/bin'
```
