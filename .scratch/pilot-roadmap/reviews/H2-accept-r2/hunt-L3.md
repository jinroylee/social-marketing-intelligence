NO CANDIDATES

Lens L3, subject H2-A8 (contract R140, constraint 40), diff `git diff 415e1c0 HEAD -- tools tests` (HEAD 503f88b, code commits b20ecdb test, d6bfaa4 fix).

## Probes run (all in a scratch copy made with `git archive HEAD`; nothing written in the repo)

1. All callers of the changed signature. `git grep -n "managed_environment\|reader_environment" -- . ':!.scratch'` shows the three product call sites (execution.py:76 `execution.run`, runtime.py:49 `reader_environment`, runtime.py:69 `Runtime.prepare`) and test call sites only; all pass the role environment. No other product code builds a child environment the old way: `database.lease` (database.py:138) starts `sys.executable -B` (absolute path) with the already-managed `env`; acceptance.py children go through `execution.run` (command `uv run --locked python tools/check.py`); the `ps`, `git` and `node` helpers run without a managed PATH and never did. `tools/h1/recording.py:221` is a separate H1 path, unchanged and out of scope. The launch-failure, signal and lease paths in `execution.run` all use the same `env`.
2. `search_path` edge probe (literal output, `role=/r/env`):
   - `/c/.venv/bin:/usr/bin` with VIRTUAL_ENV `/c/.venv` -> `/r/env/bin:/usr/bin`
   - `/c/.venv//bin`, `/c/.venv/bin/`, `/c/x/../.venv/bin`, and a relative `.venv/bin` with relative VIRTUAL_ENV `.venv` are dropped
   - `:/c/.venv/bin::/usr/bin:` -> `/r/env/bin:::/usr/bin:` (empty entries kept, order kept)
   - `/r/env/bin:/usr/bin:/r/env/bin` -> `/r/env/bin:/usr/bin` (duplicates of the role bin collapse)
   - role environment given as `Path`: works; trailing slash on the environment: works
   - CONDA_PREFIX bin kept; VIRTUAL_ENV absent from the result; PATH absent or empty is left as is (also pinned by the new tests)
3. Mutation check of the new tests: in a scratch copy I removed the PATH line from `managed_environment` (old behaviour, same signature) and ran `pytest tests/test_role_worktrees_evidence.py -k A8`: `14 failed, 3 passed`. All bare `python`/`python3` runs for the three roles (with and without inherited VIRTUAL_ENV), the uv-shaped child, and the four PATH unit tests fail on the old behaviour; the 3 passing are the explicit-interpreter run and the two absent/empty PATH cases, which are meant to be unchanged. On HEAD the same selection: `17 passed`.
4. Existing tests: the diff to tests that existed at base changes only two call sites (tests/test_role_worktrees.py:565 and tests/test_role_worktrees_evidence.py:112) by adding the new argument; no assertion was removed or weakened. The H2 check record for b6f8137 reports both stages completed and valid.
5. A6 / witness / receipts: the PATH change prints nothing, adds no output before the first frame, and does not change `sys.executable`, the interpreter path pattern the overlap witness matches (`<environment>/bin/python -m pytest`, acceptance.py:22), or the helper/receipt protocol (the lease helper is started by absolute `sys.executable`). The uv-shaped test (A8 `uv_shaped_child_keeps_framed_evidence...`) passes `tools.h1.evidence.outcomes` on the log and frames.

## POTENTIAL RISKS (not candidates; no spec-violating behaviour reproduced)

POTENTIAL RISK H2-R2-L3-P1 (low): the inherited VIRTUAL_ENV bin is matched by `os.path.normpath` only, not by symlink resolution. Probe (`managed_environment` with a symlinked spelling of the same directory):

```
VIRTUAL_ENV=<d>/link/.venv, PATH=<d>/real/.venv/bin:/usr/bin  -> /r/e/bin:<d>/real/.venv/bin:/usr/bin
VIRTUAL_ENV=<d>/real/.venv, PATH=<d>/link/.venv/bin:/usr/bin  -> /r/e/bin:<d>/link/.venv/bin:/usr/bin
```

(`<d>/link` is a symlink to `<d>/real`.) The control venv bin then stays on PATH behind the role bin. Bare `python`, `python3` and any tool the role environment also provides still resolve to the role's environment, so R140's import result holds; only a tool present in the control environment and absent from the role's would resolve to the control one. `uv run` sets VIRTUAL_ENV and PATH from one spelling, so the documented invocation does not hit this. Constraint 40 says "after path normalization", which `normpath` meets; the same holds for case differences on a case-insensitive volume. Reported for the record only.

POTENTIAL RISK H2-R2-L3-P2 (low, test coverage): the committed A8 tests parametrize bare `python` and `python3` only (tests/test_role_worktrees_evidence.py, `test_A8_managed_run_bare_python_uses_role_environment`). Contract R140 also lists bare `pytest` and a real `uv run --locked python -c`; the committed tests cover `uv run` only through a Python stand-in script (UV_BARE_STAGE) and never run bare `pytest` (the test role environments are built `with_pip=False`, so pytest is not installed in them). The fix summary says these two forms were checked end to end outside the suite. Because bare `pytest` and bare `python` share the same PATH lookup, a regression in one is unlikely to leave the other unchanged-correct, so this is a coverage note, not a failing behaviour. I did not rerun the end-to-end forms (no `uv` on this host's PATH, and no database run was needed).
