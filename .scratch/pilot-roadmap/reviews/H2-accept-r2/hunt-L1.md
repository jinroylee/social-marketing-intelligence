# Hunt L1 (spec intent), H2-accept-r2, subject H2-A8 / R140 / constraint 40

Range: `git diff 415e1c0 HEAD -- tools tests` at 503f88b. Two candidates, both low. Everything else in classes (a) to (e) matched the spec (probes at the end).

## H2-R2-L1-1  test-gap  LOW  tests/test_role_worktrees_evidence.py:196-246

Expected: R140 and constraint 40 list, for each of implementor, review and validator, these managed run forms: bare `python`, bare `pytest` on one test (reporting prefix and module path), the explicit role interpreter, and `uv run --locked python -c`. The acceptance text asks for `python`, `python3` and `pytest`.
Actual: the A8 tests cover bare `python` and `python3` (3 roles), `python` with no inherited VIRTUAL_ENV (3 roles), the explicit interpreter (review only) and a `uv run`-shaped stand-in (review only, a stub script, not uv). No test runs a bare `pytest` child, in any role. No test runs the real `uv run --locked` form.
Reproduction:
  $ git grep -n "pytest" -- tests/test_role_worktrees_evidence.py | sed -n '/A8/,$p'   (A8 section lines 133-285)
  $ grep -n "pytest'\|'pytest\|\"pytest" tests/test_role_worktrees_evidence.py
  (literal output: empty; no command list in the file names `pytest` as a bare child)
  A8 test names (grep "A8" | grep "def test"): lines 199, 205, 210, 222, 248, 255, 261, 267, 271; none runs `pytest`.
Impact: the code path is the same PATH rule for every bare name, so the behaviour is very likely right (the fix summary reports a manual end-to-end run with bare pytest). The row's `pytest` form is only proven by hand, not by a test. A change that broke only console-script resolution (for example a role environment without a `bin/pytest`) would pass the suite.
Instances: bare `pytest` (all roles); real `uv run --locked python -c` (all roles); explicit interpreter for implementor and validator; stand-in only for review.

## H2-R2-L1-2  POTENTIAL RISK  LOW  tools/role_worktrees/runtime.py:40-47 (search_path)

Expected: constraint 40, "compare after path normalization", names trailing slash, symlinks, relative or empty entries, duplicates.
Actual: the comparison is `os.path.normpath` only. It handles trailing slash, `.`/`..` and duplicates. It does not handle a symlinked spelling of the same directory, a leading double slash, or a relative entry against an absolute VIRTUAL_ENV. In those cases the caller's venv bin stays on PATH, after the role's bin. Because the role's bin is first, bare `python` and `pytest` still resolve to the role's environment; only a tool missing from the role environment could resolve to the caller's.
Reproduction (probe calls `search_path(path, '/role/env', virtual_env)`):
  '/a/.venv/bin:/usr/bin' with '/a/.venv/'                    -> /role/env/bin:/usr/bin
  '/a/.venv/bin/:/usr/bin' with '/a/.venv'                    -> /role/env/bin:/usr/bin
  '/a/.venv/bin:/usr/bin:/a/.venv/bin' with '/a/.venv'        -> /role/env/bin:/usr/bin
  '//a/.venv/bin:/usr/bin' with '/a/.venv'                    -> /role/env/bin://a/.venv/bin:/usr/bin   (not removed)
  '.venv/bin:/usr/bin' with '/abs/.venv'                      -> /role/env/bin:.venv/bin:/usr/bin       (not removed)
  '/A/.venv/bin:/usr/bin' with '/a/.venv'                     -> /role/env/bin:/A/.venv/bin:/usr/bin    (not removed)
With real uv 0.x on this host, `uv run` sets VIRTUAL_ENV and the first PATH entry from the same canonical string (also from a symlinked cwd and with UV_PROJECT_ENVIRONMENT=.venv2), so the documented invocation is matched. This is a risk only for hand-activated or unusual spellings; no failing real scenario was found, so it is a POTENTIAL RISK.

## Probes run with no candidate

- (a) Order and content of PATH: role bin first, VIRTUAL_ENV bin removed (trailing slash, `./`, duplicates, role-bin copies), CONDA_PREFIX bin and other entries kept in order, empty entries kept, absent and empty PATH left alone (code reading of runtime.py:19-47, probe above, tests lines 248-269). VIRTUAL_ENV, CONDA_PREFIX and the four UV selection names stay removed (SELECTIONS unchanged).
- (b) Call sites: execution.run (VIRTUAL_ENV survives database.environment, so the removal sees the inherited value), reader_environment and Runtime.prepare all pass the role environment. The other launches are: the database lease helper (absolute `sys.executable`, env derived from the managed env), `ps` calls in acceptance and execution (no managed env), tools/h1/recording.py (runs inside the child and inherits the managed PATH) and the launch-failure and signal paths (reuse the same `env`). `git grep managed_environment` shows no other builder. pyproject dev dependencies (pytest, ruff) ship no `uv`, `npm`, `git` or `node` in the role bin, so role-first PATH does not shadow tools that prepare needs.
- (c) A6: nothing is printed by the PATH change; the uv-shaped stand-in test checks `outcomes` on the log and frames. The overlap witness matches `<environment>/bin/python* -m pytest` by full path and is unchanged. The lock-probe receipt path is unchanged.
- (d) Existing H2 tests: the only edits to existing tests are the new second argument at tests/test_role_worktrees.py:565 and tests/test_role_worktrees_evidence.py:112; no assertion was weakened. The new bare python and python3 tests use real venvs with a caller-side `.pth` to a separate `smi_ingestion`, so they fail on the old PATH handling.
- (e) No regression found in earlier decided classes (A6 selection removal, evidence validity, credential binding).
