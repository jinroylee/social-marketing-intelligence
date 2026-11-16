# H1 round 2 - hunt L3 (composition and regression)

Review head 4b9fcdf. Probes ran in detached worktrees at 4b9fcdf and eb4b625 (removed afterwards) with synthetic repositories (`tests/h1_support.Repo` + `tools.h1.guard.inspect`). No tracked file was modified; no trust store written; no database test run. Probe script: `/tmp/l3probe/probe.py` (outside the repo, cases named below).

## Answer to the handoff question (tests/test_repository_checks.py)

The TEST_CHANGE diagnostics (lines 4, 5, 6, 13) and ASSERTION_CHANGE (lines 20-23) are correct diagnostics, and the change DOES weaken the existing test (finding H1-R2-L3-1). The assertion predicates and literals are unchanged (only the operand source changed from `subprocess.run` result to `capsys`); what is lost is the end-to-end coverage the test existed for.

## H1-R2-L3-1  MAJOR  behaviour-change / test-gap  (existing test weakened)

- Location: `tests/test_repository_checks.py:10-31` (`test_database_preflight_fails_once_without_credentials_or_test_tracebacks`); changed in 3f5452d, in range 4403f6c..4b9fcdf.
- Expected: constraint 6 / AC2: "Preserve test behavior unless explicitly approved". Baseline test (`git show 4403f6c:tests/test_repository_checks.py`) ran the real `python tools/check.py` as a subprocess (real lint, docs, node stages, real psycopg connect to 127.0.0.1:1) and asserted exit 1, exactly one "Test PostgreSQL is unavailable", no "Traceback", no secret across real stdout+stderr.
- Actual: the replacement calls `checks.main([])` in-process with `inspect`, `Runner.run`, `subprocess.run` (the global module attribute), `shutil.which` and `psycopg.connect` all stubbed. No real stage runs, no real entry point (script-mode `sys.path` bootstrap, argv parsing), no real connect, no real pytest stage. Nothing else in `tests/` runs `tools/check.py` end to end with an unavailable database (`tests/test_h1_integration.py` stubs `database_ready`).
- Reproduction (mutation: break the lint stage command, run the same test):
  - At 4b9fcdf, `tools/check.py` with `'-m', 'ruff', 'check'` replaced by `'-m', 'nonexistent_module', 'check'`: `pytest -q tests/test_repository_checks.py::test_database_preflight_fails_once_without_credentials_or_test_tracebacks` -> `1 passed in 0.03s`.
  - At 4403f6c, same mutation of the baseline `check.py` with the baseline test -> `FAILED ... tests/test_repository_checks.py:21: AssertionError`, `1 failed in 0.15s`.
- Other instances in the same file: none; the other tests in the file are unchanged. The changed test also needs exact approval in the sign-off (the guard reports it as expected).

## H1-R2-L3-2  MINOR  hostile-input (C1 class instance)  process exit at definition time not guarded

- Location: `tools/h1/syntax.py:461-491` (`executed()` skips function default arguments, annotations, class bases and class keywords); `tools/h1/parser.mjs:306-315` (`executable()` skips function parameter defaults and returns at function nodes). Doc claim: `docs/development.md:67` "Direct module-level process exits are guarded".
- Expected: C1 (decided ACCEPT): additive statements must not disable existing tests while the guard exits 0.
- Actual: module-level expressions that execute at import but sit in definition positions are not scanned. Runtime effect shown: a module containing `def f(x=os._exit(0)): pass` makes `python -m pytest` exit 0 with no output at all (tests never run); `tools/check.py` returns the child's code, so the shared check would pass.
- Reproduction (guard result, base = baseline with one failing test, additive change only):
  - `os-exit-default-arg` (`def f(x=os._exit(0))`) -> CLEAN; `os-exit-annotation` -> CLEAN; `os-exit-class-base` (`class K(os._exit(0))`) -> CLEAN; `os-exit-class-kw` (`metaclass=os._exit(0)`) -> CLEAN; `os-exec` (`os.execv("/usr/bin/true", ["true"])`, replaces the process, exit 0) -> CLEAN; JS `function f(x = process.exit(0)) {}` -> CLEAN; JS `const { exit } = process; exit(0);` -> CLEAN; `process.reallyExit(0)` -> CLEAN.
  - Controls: `os._exit(0)` direct -> TEST_CHANGE; alias `from os import _exit as q; q(0)` -> TEST_CHANGE; `class K: os._exit(0)` -> TEST_CHANGE; JS `process.exit(0)` direct, in class `extends`, static block, class field, computed key -> TEST_CHANGE.
  - Runtime: `def f(x=os._exit(0))` in a test module: `pytest -q --continue-on-collection-errors` -> exit 0, empty output. (`sys.exit(0)`/`raise SystemExit(0)` give exit 3, `os.abort()` 134, `pytest.exit` 1, so only `os._exit` and `os.exec*` are zero-exit disablers.)
- Note: indirect forms (helper function called at module level, `getattr(os, "_exit")(0)`) are outside the documented "direct" bound and not claimed here. `monkeypatch.setattr(pytest, "raises", ...)` inside a new autouse fixture is also CLEAN (probe `autouse-fixture-monkeypatch-raises`); I judge it outside A4's static bound and do not raise it separately.

## H1-R2-L3-3  MINOR  hostile-input (C7 class instance)  more unrecognised skip forms

- Location: `tools/h1/syntax.py:421-425` (`unittest_classes` accepts only bases named `unittest.TestCase` or a class defined in the same file) and `:50-56` (star import handled for `pytest` only).
- Expected: requirement 1b (adds skip) and C7 (decided ACCEPT: Python `self.skipTest`, `from pytest import *` forms).
- Actual (additive change to existing file, guard result):
  - `class T(unittest.IsolatedAsyncioTestCase): async def test_n(self): self.skipTest("x")` -> CLEAN (while the same with `unittest.TestCase` -> SUPPRESSION_ADDED).
  - mixin class `class M: def test_n(self): self.skipTest("x")` -> CLEAN.
  - `from unittest import *` then `@skip("x")` -> CLEAN (while `from pytest import *` and `from unittest import skip` -> SUPPRESSION_ADDED).
- Other forms checked and recognised: `unittest.skip/skipIf/expectedFailure`, `raise unittest.SkipTest`, aliases, `pytest.param(marks=...)`, `importorskip`, `pytest.xfail`, `m.skip` alias, subTest/nested helper `self.skipTest` on a `TestCase`, and all tested Node option/context/describe/it forms. JS `const { skip } = test; skip(...)` is CLEAN but destructuring is outside the "simple alias" bound; not claimed.

## H1-R2-L3-4  MINOR  spec-intent / behaviour-change  re-importing a recognised API name is refused in new files (R94/B1)

- Location: `tools/h1/syntax.py:446-451` (`bind`: `if value in api_names and seen[qualified]: bindings.append('!api:...')`).
- Expected: B1/R94: "repeated ordinary bindings introduced independently ... are not rejected solely for their count"; R94 exits 0 for `import os` twice. R95 refuses only replacing an API binding with a no-op.
- Actual: any second binding of a name imported from `pytest`/`unittest` is TEST_CHANGE, even a plain re-import with no replacement.
- Reproduction (new file `tests/test_b.py`, base has only `tests/test_a.py`):
  - `import unittest\nimport unittest.mock\n` + one test -> `TEST_CHANGE` at line 2 (at eb4b625: TEST_CHANGE at lines 1 and 2, so the correction did not resolve it).
  - `import pytest\nimport pytest\n` -> TEST_CHANGE line 2.
  - `if sys.version_info >= (3, 11): import unittest else: import unittest` -> TEST_CHANGE (CLEAN at eb4b625, so this form regressed in the correction).
  - Control: `import os` twice -> CLEAN (per R94). `try: import pytest / except ImportError: pytest = None` -> TEST_CHANGE (this one is a genuine replacement and is correctly refused).
- `import unittest` + `import unittest.mock` is the common unittest.mock pattern, so this is reachable.

## H1-R2-L3-5  MINOR  behaviour-change  non-binding or loop-target names counted as rebinding of baseline names

- Location: `tools/h1/syntax.py:446-491` (`executed()` binds every `ast.Name` Store reachable outside function bodies, including comprehension and loop/with targets); `tools/h1/parser.mjs:323-326` (UpdateExpression/AssignmentExpression `!write:` outside functions).
- Expected: AC2 "Additive ordinary test definitions are allowed"; B1 (independent ordinary bindings may repeat); B2 refuses only changed or rebound baseline bindings. A comprehension variable (Python 3 comprehension scope) is not a module binding.
- Actual (existing file with a baseline module-level construct, then an additive construct reusing the same local name; each also adds an ordinary new test):
  - Python comprehension variable: baseline `CASES = [n for n in range(3)]`, add `OTHER = [n for n in range(5)]` -> TEST_CHANGE at lines 2 and 7 (same at eb4b625).
  - Python module-level `for i in ...:` reused -> TEST_CHANGE lines 1 and 7 (CLEAN at eb4b625, i.e. new in the correction); `with open(...) as f:` reused -> TEST_CHANGE (CLEAN at eb4b625).
  - JS top-level `for (let i = 0; i < 3; i++) { total += i; }` plus a second such loop -> TEST_CHANGE lines 4 and 6 (CLEAN at eb4b625).
- Scope check: appending a plain ordinary test to each of the 67 existing non-H1 test files at 4b9fcdf yields no violation except protected `tests/conftest.py`; none of the 61 existing Python tests has a module-level comprehension/for/with/walrus, so the practical rate in this repository is low. Fail-closed (remediation: request approval), hence MINOR.

## H1-R2-L3-6  MINOR (low confidence)  behaviour-change  CI refuses tag pushes / branch creation without new commits

- Location: `tools/h1/ci.py:165-184`; `.github/workflows/checks.yml:43-46`; documented at `docs/development.md:48`.
- Expected: C3 (decided ACCEPT) fixed first-push-of-branch failure. Baseline workflow (4403f6c) passed on any push (no guard existed); the workflow still triggers on every `push` (tags included).
- Actual: a push where `before` is all-zero (new tag, or new branch) whose HEAD is the default-branch tip (merge-base == candidate) raises `BaselineUnavailable`, CI exits 2.
- Reproduction: synthetic repo with `refs/remotes/origin/main` at HEAD: `select_base(repo, {'before': '0'*40, 'repository': {'default_branch': 'main'}}, 'push')` -> `BaselineUnavailable: No distinct fork comparison commit is available; provide the intended event history.` With one commit ahead of main -> returns the fork SHA. Event names other than push/pull_request (not triggered by this workflow) -> BaselineUnavailable.
- This is documented, intentional refusal (not a silent substitution); reported only because a release-tag push on a default-branch commit now fails CI where it passed at baseline. Decide whether that is acceptable; no new evidence against the C3 decision itself.

## H1-R2-L3-7  MINOR (low confidence, spec ambiguity)  an honestly recorded invalid attempt blocks default requests for the same identity

- Location: `tools/h1/recording.py:154-169` (`_latest` calls `_validate(directory, matches[-1])` with `require_valid=True`); the correction relaxed only the same-SHA check (`:157`).
- Expected: Q19 (reuse latest completed attempt; reusable failure stays failure), AC11 (interrupted attempt must not leave a reusable success; "recover"), constraint 11. Docs (`docs/development.md:243-247`) reserve RECORD_INVALID for corrupt evidence.
- Actual: after one legitimately recorded invalid attempt (source changed during the run, launch failure), every later default request with the same identity raises `Invalid('RECORD_INVALID')` without launching a child; only `--rerun` proceeds. The CLI prints the generic "Verify clean committed inputs, trusted context and immutable artifacts." message.
- Reproduction (`record()` twice on a synthetic repo, first with a launcher that creates `src/new.py` during the run, then removing it): `first (2, 'RECORD_INVALID')`; `second default raised Invalid RECORD_INVALID children 0`.
- This is the same-identity sibling of decided C6; whether a non-corrupt invalid attempt should be retried or only refused is not stated by the contract, hence low confidence.

## Probes run (all synthetic, read-only)

Correction-diff composition: guard views with assume-unchanged/skip-worktree (read of `flagged_paths`), ordered-subsequence unit matching (remove two tests, reorder, rename in class, insert between, format-only, add method to class) - all behaved as specified; `differences()` binding/!write/!terminate/!api cases (py: 40+, js: 30+ named cases in `/tmp/l3probe/probe.py`); suppression-form sweep (py 20 forms, js 17 forms); `ci.select_base` for PR/push/new branch/tag/uppercase SHA/other events; recorder double-attempt probe; evidence summary regex reading (static); `Violation.render` control escaping (static, matches doc after fix); docs claims vs code for development.md, README, user-guide, tools/h1/AGENTS.md (no further drift found beyond what is listed). Not rerun: full suite (used check record 802f7793712b).
