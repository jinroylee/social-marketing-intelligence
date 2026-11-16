# H1 round 2, lens L1 (spec intent) - hunter findings

Head reviewed: `4b9fcdf` (cumulative `4403f6c..4b9fcdf`; correction diff `eb4b625..4b9fcdf -- . ':!.scratch'`).
Probe harness: synthetic temp git repos outside the repo, running `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>`. Reproducer used for the literal outputs below: `/private/tmp/claude-501/probes/repro.sh <path-in-repo> <base-file> <new-file>` (creates a repo whose base commit holds `<base-file>` at `<path-in-repo>`, then overwrites it with `<new-file>`, prints guard output and exit code). Input files: `/private/tmp/claude-501/probes/r/`. No database, no live provider, no tracked file touched, trust store untouched.

Control (a form the correction DOES catch, proves the harness works): added `import pytest` + `def test_b(): pytest.skip("x")` ->
```
"tests/test_a.py":9: SUPPRESSION_ADDED: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=1
```

## Findings

### H1-R2-L1-1 | spec-intent (sibling of decided H1-R1-C7; correction incomplete) | MINOR
- Location: `tools/h1/syntax.py:52-54` (star-import alias seeding is `node.module == 'pytest'` only), `tools/h1/syntax.py:67-69` (`unittest_classes` accepts only bases named `unittest.TestCase` or an in-file subclass of one), `tools/h1/syntax.py:151-152` (`.skipTest` only counted when the enclosing class is in that set).
- Expected: spec Requirement 1b / contract AC3 + R63: any added `skip`/`skipif`/`xfail` (statically recognized forms, "skipUnless, SkipTest, ... expectedFailure") fails SUPPRESSION_ADDED. The accepted C7 fix added `from pytest import *` and `self.skipTest` precisely so that alias spellings of the same skip cannot hide it.
- Actual: three sibling spellings of the same skip are still not recognized and the guard exits 0.
  1. `from unittest import *` then `@skip("x")` / `@expectedFailure` / `raise SkipTest("x")` (the correction handled the pytest star import only).
  2. `class T(unittest.IsolatedAsyncioTestCase): async def test_x(self): self.skipTest("x")` (also `unittest.case.TestCase` as base).
  3. `from _pytest.outcomes import skip` / `import _pytest.outcomes as o; o.skip(...)`, `raise Skipped(...)` (implementation module of the same pytest API; name does not start with `pytest.`/`unittest.`).
- Reproduction (literal):
  - 1: base `b.py` = `def test_a(): assert 1 == 1`; new = base + `from unittest import *` + `@skip("x") def test_b(): assert 0` ->
    ```
    comparison base=<BASE> head=working-tree-and-index
    exit=0
    ```
    (same exit 0 for `@expectedFailure` and `raise SkipTest("x")`).
  - 2: new = base + `import unittest` + `class T(unittest.IsolatedAsyncioTestCase): async def test_x(self): self.skipTest("x")` -> `exit=0` (the same code with `unittest.TestCase` as base gives `SUPPRESSION_ADDED`, exit 1).
  - 3: `from _pytest.outcomes import skip` + `def test_b(): skip("x")` -> `exit=0`.
- Instances of the class found: the three above. Checked and correctly caught (not instances): `from pytest import *` (skip/mark.xfail/xfail), `import unittest as ut`, `from unittest import TestCase`, subclass chains, `raise unittest.SkipTest`, `from unittest import SkipTest`, `pytest.importorskip`, `pytest.mark.xfail`, `self.subTest()` + `skipTest`. Not claimed: `importlib.import_module`/`getattr` forms (dynamic, outside Q03).
- New vs decided: C7 was accepted for `self.skipTest`, Node subtest `skip` and `from pytest import *`; these are other spellings reached by the same rule after the correction.

### H1-R2-L1-2 | spec-intent / hostile-input (residual of decided H1-R1-C1; correction incomplete) | MINOR
- Location: `tools/h1/syntax.py:91-142` (`executed()` does not descend into function bodies and `write()` only handles attribute/subscript targets and `del`; `setattr`/`delattr` calls are not examined); `tools/h1/parser.mjs:88-103` (only `AssignmentExpression`, `UpdateExpression`, `delete` and `Object.assign` are treated as API/binding writes).
- Expected: contract AC2 / constraint 6 / B2: additive ordinary tests must not replace, shadow or disable existing tests or recognized test/assertion API bindings; R95 "import a recognized assertion/test API then replace its binding with a no-op" exits 1 TEST_CHANGE. The correction added static handling for assignment, `del`, `__dict__[...]` and `Object.assign(assert, ...)`.
- Actual: the same replacement through other statically visible forms (literal API name, recognized API object, no alias computation) exits 0:
  - Python: `setattr(pytest, "raises", lambda *a, **k: contextlib.nullcontext())` and `delattr(pytest, "raises")` at module level (the equivalent `pytest.raises = ...`, `del pytest.raises`, `pytest.__dict__["raises"] = ...` exit 1).
  - Python: a newly added test body that does `global helper; helper = lambda: 0` rebinds a baseline module helper at run time (function bodies are never scanned; module-level `helper = ...` exits 1 TEST_CHANGE).
  - Node: `Object.defineProperty(assert, "equal", { value() {} })`, `Object.defineProperties(assert, ...)`, `Reflect.set(assert, "equal", fn)`, `Reflect.defineProperty(...)`, `assert["equal"] = () => {}` (computed literal key), destructuring assignment `({ equal: assert.equal } = {...})`, and a rebinding `helper = () => 2` inside a new `test(...)` callback (the identical effect via `Object.assign(assert, ...)` and `assert.equal = ...` exits 1).
- Reproduction (literal, each with the stated base file and exit):
  - `tests/test_a.py`: base `import pytest ... with pytest.raises(ValueError): int("x")`; new = base + `setattr(pytest, "raises", lambda *a, **k: __import__("contextlib").nullcontext())` -> `comparison base=<BASE> head=working-tree-and-index` / `exit=0`.
  - `tests/test_a.py`: base with `def helper(): return 1` and `test_a` asserting `helper() == 1`; new adds `def test_b(): global helper; helper = lambda: 0` -> `exit=0`.
  - `tests/client/a.test.mjs`: base `test("a", () => { assert.equal(1, 1); })`; new adds `Object.defineProperty(assert, "equal", { value() {} });` -> `exit=0`; adding `assert["equal"] = () => {};` -> `exit=0`.
- Instances: the seven Node/Python spellings above. All are static, literal-name forms of the exact operation the correction chose to cover; none requires runtime alias computation (so they are not the "arbitrary dynamic" analysis that B5 excludes). If the product owner treats these as intentionally out of scope (B5), this should be closed with that statement and the documentation sentence "known assertion API replacement" kept as is.
- New vs decided: C1 was accepted; the fix covers a subset of forms. These forms are demonstrated residuals after the fix, not the original reproduction.

## Handoff question: do the TEST_CHANGE (lines 4, 5, 6, 13) and ASSERTION_CHANGE (lines 20-23) diagnostics on `tests/test_repository_checks.py` weaken existing tests?

Conclusion: no finding. Compared `4403f6c:tests/test_repository_checks.py` with `4b9fcdf`.
- Lines 4, 5, 6: removal of `import os`, `import subprocess`, `import sys`; they were used only by the removed subprocess invocation (Ruff F401 otherwise). Line 13: signature gains `monkeypatch, capsys`, the replacement mechanism. These are the intended executable-structure changes of one rewritten test.
- Lines 20-23: the four assertions are retained one-to-one with identical meaning: `returncode == 1` -> `code == 1`; `stderr.count("Test PostgreSQL is unavailable") == 1`; `"Traceback" not in out+err`; `secret not in out+err`. None is dropped, loosened or turned into a truthiness test. The secret check is stronger than before: the stub raises `psycopg.OperationalError(secret)`, so the message itself carries the canary, whereas the old unreachable-port connection never contained it.
- What is narrower: the old test ran `tools/check.py` as a real subprocess through real lint/docs/Node stages and a real refused connection. The new test runs `checks.main([])` in-process with `inspect`, `Runner.run`, `subprocess.run`, `shutil.which` and `psycopg.connect` stubbed. Contract N9 expressly allows "a deterministic connection-failure stub", the same stage order is covered by `tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default`, and the old form could no longer reach the preflight once the guard runs first (it would stop at PROTECTED_CHANGE). I also ran the real `database_ready()` with an unreachable DSN carrying a sentinel password: it prints the single sanitized message and returns False, so the real exception type is still handled. Residual (not a finding): only the shared check itself exercises `tools/check.py` as a script (the `sys.path` bootstrap).
- The diagnostics are therefore expected approval-requiring reports on an existing protected-class file; the product owner still has to approve that file explicitly.

## Probes that found nothing (areas covered)
- Correction diff, CI selection (`tools/h1/ci.py`, `.github/workflows/checks.yml`): PR base, push before, zero/absent before with default branch fork, missing default branch, `-x` branch name, nonexistent branch, uppercase/short/integer/tree/missing-object before, `pull_request: null`, unsupported events (`pull_request_target`, `workflow_dispatch`) all select the documented commit or refuse with an operational message (synthetic origin repo; no crash, no fallback to HEAD). Policy note, not a defect: a tag or branch created at a commit already on the default branch refuses (candidate-equal fork), which docs/development.md states.
- `flagged_paths` (assume-unchanged / skip-worktree) for modify, delete, new-staged-then-flagged, flagged protected file and flagged fixture: guard reports the working-tree change in every case; recorder `clean()` refuses.
- `strict_json` depth: containers counted for 63/64/65/66 nesting of arrays, empty arrays, empty dicts, scalars at the leaf: 64 accepted, 65 rejected, consistent with the documented limit.
- Diagnostic escaping: DEL, C1 range (incl. U+009B, U+0085), ESC, lone surrogate, literal backslash text all escaped/unambiguous.
- C14 (all removed units reported): delete several tests/class, swap order, dedent method out of class: every removed unit reported.
- False-positive sweep of the new binding/unit logic on the real corpus: all 224 repository Python files `syntax()` without crash and `differences(x, x)` is empty; appending an ordinary function test, a class-based test, or prepending a helper to every `tests/**/*.py` produced zero violations; appending ordinary and subtest `test(...)` to every `tests/**/*.mjs` produced zero violations.
- Skip/suppression forms caught as required: Node `{skip}`/`{todo}`/string option/computed key/spread/variable options, `t.skip()`, `t.todo()`, `describe`/`it`/`suite` forms, `import * as nt`, aliased `skip`; Python pytest/unittest decorators, `pytest.param(marks=...)`, `importorskip`, `xfail`.
- Evidence grammar: pytest 9.1.1 real summary with failing/skipped/passed subtests (`2 failed, 1 passed, 1 skipped, 2 subtests passed in 0.04s`) is covered by the accepted `subtests passed` token; no additional token needed for that run.
- Check record `harness/check-records/802f7793712b.json`: log SHA-256 matches `48e23a1b...`; log shows the comparison line (`base=4403f6cf...`) and the expected PROTECTED_CHANGE set; the same set is reproduced by `uv run --locked python tools/check_test_integrity.py --base 4403f6c --head 4b9fcdf` (20 protected paths plus the eight `tests/test_repository_checks.py` diagnostics; no unexpected extra path).
- Docs (`docs/development.md`, README, `docs/user-guide.md`, `tools/h1/AGENTS.md`): statements checked against code for index-flag handling, CI selection, escaping, empty-container depth, `--maxfail=0`, base precedence; no drift found.
