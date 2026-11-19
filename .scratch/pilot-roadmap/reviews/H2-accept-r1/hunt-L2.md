# H2-accept-r1 hunt, lens L2 (hostile input)

Subject: `git diff 7238df5 HEAD -- tools tests` at 415e1c0. Probes ran in the session scratchpad
(`/private/tmp/claude-501/-Users-makinarocks-smi-h2-sources-review-197e8844d9ed4b0aac5b06416e1616d2-tree/16f1da47-60a1-4083-8728-3a07f63503ee/scratchpad/`)
with `uv 0.13.9` and `psycopg` installed from PyPI into a scratch venv (`uvv/`). The repo was only imported
(`sys.dont_write_bytecode=True`). No database test was run, so nothing went through `dbtest_lock.sh`.

## Findings

### S01-RK-L2-1 — MAJOR — hostile-input — `managed_environment` strips six named selection variables; other uv variables still reach the managed child and print before the runner's first frame

- Where: `tools/role_worktrees/runtime.py:14-16` (`SELECTIONS`) and `:19-22` (`managed_environment`). The same function feeds
  `Runtime.prepare` (`runtime.py:48`), `execution.run` (`execution.py:84`) and `reader_environment` (`runtime.py:25`).
  The new test `tests/test_role_worktrees_evidence.py::test_A6_managed_environment_drops_environment_selection` parametrizes exactly those six names, so nothing covers the rest.
- Expected: `H2-accept/accepted.md` H2-A6 correction instruction: "Managed children must not inherit the caller's virtual-environment
  selection (VIRTUAL_ENV **and any equivalent uv/venv selection variables**) — the role's own environment is selected by the tool",
  and "the documented acceptance invocation ... must yield evidence whose frames match the log". Contract AC18 and R70 require
  frames and log to agree (offset/size check unchanged).
- Actual: the denylist stops at `VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT`.
  Other uv variables that select the interpreter, project mode or lock behaviour (`UV_NO_MANAGED_PYTHON`, `UV_PYTHON_PREFERENCE`,
  `UV_MANAGED_PYTHON`, `UV_SYSTEM_PYTHON`, `UV_NO_PROJECT`, `UV_FROZEN`, `UV_CONFIG_FILE`, `UV_EXCLUDE_NEWER`, `UV_COMPILE_BYTECODE`)
  and `RUST_LOG` pass through. Each makes the child's `uv run --locked python ...` print to the same `stdout.log` before any runner byte
  is counted. That is the exact A6 mechanism (frame offsets no longer match the log, `RECORD_INVALID`). Two of them also fail the
  child (`UV_CONFIG_FILE` pointing at a missing file exits 2 even though `UV_NO_CONFIG=1` is set; `UV_EXCLUDE_NEWER` exits 1 with
  "lockfile needs to be updated"). Interpreter-selection variables that differ between `create` time and `run` time make `uv run`
  delete and recreate the role's pinned environment inside the managed run (`Removed virtual environment ... Creating virtual environment`).
- Reproduction (real `managed_environment`/`reader_environment` from the repo, real uv; the role environment is synced under a clean caller
  environment exactly as `Runtime.prepare` does, then `uv run --locked python -c 'print("RUNNER-FIRST-FRAME")'` is run with the env that
  `reader_environment()` returns while the caller process has the variable set; "pre-runner lines" are all output lines except the child's own):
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
  (`UV_NO_SYNC`, `UV_ISOLATED`, `UV_OFFLINE`, `UV_LINK_MODE`, `UV_VERBOSE`, `UV_PYTHON_DOWNLOADS` produced no output; they are not part of the finding.)
  The probe sets the variable only at run time; `UV_FROZEN`, `UV_NO_PROJECT`, `UV_COMPILE_BYTECODE`, `UV_CONFIG_FILE`, `UV_EXCLUDE_NEWER` and `RUST_LOG`
  produce the same output when they are set at both create and run time.
- Instances of the class: every uv variable that is not in the six. Reachable by a plain `export` in the operator shell that starts
  `uv run --locked python tools/accept_role_worktrees.py ...` (the documented invocation).
- New versus decided: not on `H2-decided.md` or `H2-known-issues.md`. It is the part of H2-A6 ("any equivalent uv/venv selection variables") that the fix
  covers only by a fixed list.
- Note on severity: depends on whether the product owner treats an operator-shell uv variable as in scope; the acceptance run that produced
  `evidence.json` (complete: true) had none set.

### S01-RK-L2-2 — MINOR — text-unicode — overlap witness never matches when the environment path contains non-ASCII characters and `ps` runs in the C locale

- Where: `tools/role_worktrees/acceptance.py:20-28` (`role_pytest`) fed by `acceptance.py:49-52` (`ps -p PID -o args=`, decoded as UTF-8 with `errors='replace'`).
  The new A3 tests (`tests/test_role_worktrees_accept.py::test_A3_*`) use only ASCII temp paths.
- Expected: accepted.md H2-A3: "the witness must recognise the actual managed pytest process for each role (the interpreter of that role's environment under any of its names)".
- Actual: `role_pytest` compares `ps` text with the escaped literal environment path. macOS `ps` prints non-ASCII bytes as `M-` escapes when its locale is C/POSIX
  (the witness inherits the caller's locale, so an unset `LANG`/`LC_ALL=C` shell triggers it). A layout root such as `.../환경é/...` then never matches, `overlap_witness` stays null and
  acceptance cannot complete: the same visible symptom as H2-A3. Under a UTF-8 locale the match works, but only for the same Unicode normalization as the recorded path
  (an NFD vs NFC difference between `ps` output and `state['paths']['environment']` also gives no match; the kernel returns the bytes given to `exec`, so this needs the two components to normalize differently).
- Reproduction (the real `role_pytest`; a child started with argv[0] `<dir>/환경é/bin/python3`, args `-m pytest`; `ps -p PID -o args=` run with each locale):
  ```
  $ uvv/bin/python -I uni.py $PWD/uni     # prints: <form of dir name> <locale> <form of recorded path> match <role_pytest result> <tail of ps output>
  NFC default NFC match True  '...scratchpad/uni/환경é/bin/python3 -m pytest'
  NFC default NFD match False '...scratchpad/uni/환경é/bin/python3 -m pytest'
  NFC {'LC_ALL': 'C'} NFC match False 'cratchpad/uni/M-mM^YM^XM-jM-2M-=M-CM-)/bin/python3 -m pytest'
  NFC {'LC_ALL': 'en_US.UTF-8'} NFC match True '...scratchpad/uni/환경é/bin/python3 -m pytest'
  NFD {'LC_ALL': 'C'} NFD match False "-'M-aM^FM-<eM-LM^A/bin/python3 -m pytest"
  NFD {'LC_ALL': 'en_US.UTF-8'} NFD match True '...scratchpad/uni/환경é/bin/python3 -m pytest'
  ```
- Instances: the one `ps` call in `python_witness`. `acceptance.py` is new in this range (absent at `b662c7a`), so this is not pre-existing. No decided finding covers it
  (H2-R4/R5 are about argv and tracked-path text, not process listings).

## Probes that produced no finding

- (a) A1 helper launch: `lease()` now passes `-B` and drops `PYTHONPYCACHEPREFIX` (`database.py:131-138`); the helper's stdout/stderr go to a pipe and DEVNULL, so no other
  env redirect (UV_/RUFF_/PYTEST_ADDOPTS) can write into the run output before `output.mkdir`. `execution.run` still refuses a pre-existing run directory (`run_id_used`, `execution.py:79`).
- (a) `VIRTUAL_ENV` stripped (`pre-runner-lines=0`). A symlinked `UV_PROJECT_ENVIRONMENT` is kept verbatim in `sys.executable` and `ps` args, so the symlink case matches `role_pytest`.
- (b) Settle sync after freeze, on a copy of this repo's `pyproject.toml`/`uv.lock`/`src` (read-only via `chmod -R a-w`, real uv, editable install):
  without the settle the first `uv run --locked` prints `Building smi-ingestion ... Uninstalled 1 package ... Installed 1 package` (A6 premise confirmed);
  after one settle sync the next `uv run --locked python -c ...` prints only the child's output, also after `chmod 555` of the generation parent and after a repeat `chmod u-w pyproject.toml`.
  The stat hash (name, mtime, ctime, mode) of the whole frozen source tree was identical before and after the settle sync (`15bf50a0d87a` both times), nothing new appears in the tree, so the freeze promise
  (AC18: source unchanged, mutable state external) holds. A failing settle goes through the same `except` cleanup that unfreezes and removes the unpublished generation.
- (c) `role_pytest`: fullmatch with an escaped prefix; spaces, regex metacharacters and `-m pytest_stand_in`/`pytest.py`/other-role/outside-interpreter cases are refused by the
  committed A3 tests and my reading; `python3.` (no digits) and a name that is not an entry of the role's `bin` are refused. `ps` does not truncate args here (a 466 character argv came back whole with default width; the
  Homebrew framework Python re-execs under `Python.app`, which changes argv[0], and is an artefact of this machine's interpreter, not of the tool).
  The nested `sys.executable -m pytest` that the new A2 regression test starts shares the outer process group and also matches; `acceptance.accept` retries the witness every 50 ms until it succeeds, so a transient pick is retried.
- (c) `lock_probe` receipts: unchanged by this range (`database.py` diff is only the `lease` launch line).
- (d) All pg-probing tests changed in this range filter on the own database (`pid IN (SELECT pid FROM pg_stat_activity WHERE datname=current_database())` or `pg_locks.database=...`);
  the remaining `pg_blocking_pids(<own pid>)` probes in untouched tests (`test_assistant`, `test_semantic_alerts:214`, `test_monitoring_promotion`, `test_ranked_recommendations`) key on a pid and are not cluster-sensitive.
  `foreign_waiters` uses the two-int lock `(holder backend pid, key)` in `postgres`; the pid is unique among live backends, so two concurrent suites hold different locks; all waits are bounded
  (`connect_timeout`, `lock_timeout`, `ENTER/RELEASE/STEP/STOP_SECONDS`, `shutdown(wait=False)`). No `postgres`-database use was added elsewhere; no database is created or dropped.
- (e) The A4/A5 edits raised deadlines (5/8 s to 30 s) and added `and not mutation.done()` to the blocked-check loop; a mutation that finishes early now leaves `blocked` False and fails, so the property is not weaker.
  `test_R70_R116_acceptance_evaluator_uses_full_commands` now gives the stand-in `env=managed_environment(os.environ)`; the child assertion (no `PYTEST_ADDOPTS`... in `os.environ`) is unchanged and now checks the product function's output
  rather than the ambient runner. That is the hermetic form accepted for A2 and `test_R67_R114`/the A2 regression test still cover the redirect values.
- Evidence reviewed: `inputs/evidence.json` (complete true, 3112 passed and 49 node passed per role, `overlap_witness` present, frames start at the first check byte, log head is `comparison base=...`).

## POTENTIAL RISK (no literal reproduction)

- `tests/foreign_advisory_support.py::overlap_two_runs` terminates sessions by recorded pid with only `usename = current_user` as a guard. If all roles share one database user and a recorded pid were reused by another role's backend between recording and the kill, that backend would be terminated. Requires pid reuse within one test; not reproduced.
- `foreign_waiters` closes waiter connections (`ExitStack`) after `_stop` asserts "still running"; closing a psycopg connection that another thread is blocked in may itself block. Only on the already-failed path; not reproduced (the summary notes the same limit).
- `UV_PYTHON` is now dropped from prepare and run. An operator who relies on `UV_PYTHON` to pick a `requires-python`-compatible interpreter gets `dependency_setup` instead; this follows A6's instruction and is only noted.
- Not run: any PostgreSQL-backed test, the full suite, and a real `manage_role_worktrees.py run` (REPO read-only, no real layout allowed). The A7 old-versus-new behaviour is taken from `inputs/H2-accept-fix7-summary.md`.
