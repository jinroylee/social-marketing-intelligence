# H1 review round 2 — merged candidates

Review head `4b9fcdf`; round-2 scope: correction diff `eb4b625..4b9fcdf` (excluding `.scratch`) plus the accepted round-1 classes across `4403f6c..4b9fcdf`, plus the `tests/test_repository_checks.py` question in the handoff.
Merged from four lens hunts (L1–L4). No votes in this file.

**Baseline check (4403f6c).** `git ls-tree -r --name-only 4403f6c` contains no `tools/h1/`, no `tools/check_test_integrity.py` and no recorder: the guard, recorder and CI selector do not exist at the baseline. Every candidate about the guard's behaviour therefore concerns code introduced by H1 (round-1 `eb4b625` or the correction), so it is **not** PRE-EXISTING. The two candidates that concern files that exist at the baseline (C5: `tests/test_repository_checks.py`, C9: `.github/workflows/checks.yml` push behaviour) were compared directly with `git show 4403f6c:<path>` and are noted per candidate. PRE-EXISTING count: 0.

Decided list: no candidate repeats a decided claim; C1–C4 and C12 are residual or sibling forms of decided ACCEPTed claims (C7, C1, C1, C1, C6) and each states what is new. Nothing was dropped for being decided; findings the hunters themselves chose not to raise (guard flags marked pending approval; style) are not listed.

| ID | Lens(es) | Tag | Proposed severity | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L1, L2, L3, L4 | spec-intent / test-gap (sibling of decided H1-R1-C7) | MINOR | no |
| C2 | L1, L2 | spec-intent / hostile-input (residual of decided H1-R1-C1) | MAJOR | no |
| C3 | L4 | spec-intent / behaviour-change (residual of decided H1-R1-C1) | MAJOR | no |
| C4 | L3 (L2 note) | hostile-input (residual of decided H1-R1-C1) | MINOR | no |
| C5 | L1, L2, L3, L4 | behaviour-change / test-gap (handoff question) | MAJOR | no |
| C6 | L3, L4 | behaviour-change (false positive vs R94/B1) | MINOR | no |
| C7 | L2, L3 | behaviour-change (false positive, binding scope) | MINOR | no |
| C8 | L4 | behaviour-change (false positive, executed-statement rules) | MINOR | no |
| C9 | L3, L4 | behaviour-change (CI, existing callers) | MINOR | no |
| C10 | L2 | hostile-input / behaviour-change (new in correction) | MINOR | no |
| C11 | L2 | hostile-input (huge numbers, round-1 code) | MINOR | no |
| C12 | L3 | behaviour-change / spec ambiguity (sibling of decided H1-R1-C6) | MINOR | no |

Count: 12 candidates — MAJOR 3 (C2, C3, C5), MINOR 9; PRE-EXISTING 0.

Common probe method (used by hunters): synthetic git repos outside the repository; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base <BASE>` or `tools.h1.guard.inspect(repo, base)` imported from the review head; pytest 9.1.1; no database.

---

## C1 — Skip spellings still unrecognised after the C7 correction
- Lenses: L1, L2, L3, L4. Tag: spec-intent / test-gap. Proposed severity: MINOR. PRE-EXISTING: no (guard introduced by H1).
- Location: `tools/h1/syntax.py` — star-import alias seeding handles `pytest` only (~l.52-56); `unittest_classes` accepts only a base named `unittest.TestCase` or an in-file subclass of one (~l.66-69, `:421-425`); `.skipTest` counted only inside those classes (~l.151-152). Node: `tools/h1/parser.mjs` (destructured/computed `skip`).
- Expected: spec Requirement 1b / contract AC3 + R63: an added skip/skipif/xfail (statically recognised forms) fails SUPPRESSION_ADDED. Decided H1-R1-C7 accepted `self.skipTest`, Node subtest `{skip}`, `from pytest import *`; the correction covers those spellings only.
- Actual: sibling spellings of the same skip leave the guard at exit 0 with no SUPPRESSION_ADDED.
- Reproduction (base `def test_a(): assert 1 == 1`; candidate adds the lines shown; guard output literal):
  - `from unittest import *` then `@skip("x")` / `@expectedFailure` / `raise SkipTest("x")` →
    ```
    comparison base=<BASE> head=working-tree-and-index
    exit=0
    ```
  - `import unittest` + `class T(unittest.IsolatedAsyncioTestCase): async def test_x(self): self.skipTest("x")` → `exit=0` (same code with `unittest.TestCase` as base → `SUPPRESSION_ADDED`, exit 1). Also `class T(unittest.case.TestCase)`, `from unittest.case import TestCase as TC; class T(TC)`, `from unittest import IsolatedAsyncioTestCase`, and a mixin `class M: def t(self): self.skipTest("x")` / `class T(M, unittest.TestCase)` → `exit=0`.
  - `from _pytest.outcomes import skip` + `def test_b(): skip("x")`; `import _pytest.outcomes as o; o.skip(...)`; `raise Skipped(...)` → `exit=0`.
  - Node: `const {skip} = test; skip('x', ()=>{})`; `test['skip']('b', fn)`; `test('x', async ({test: sub}) => { await sub('c', {skip:true}, ...) })` → `exit=0`.
  - Runtime effect (pytest 9.1.1, scratch project): `1 failed, 3 skipped, 3 warnings` — the three tests are skipped (the one failure is the unrelated `FunctionTestCase` collected through the star import).
  - Controls that do fire: `class T(unittest.TestCase)`, `from unittest import TestCase`, `import unittest as ut`, `from unittest import skip as s`, `from pytest import *` with `skip`/`mark.skip`/`skipif`/`xfail`, `raise unittest.SkipTest`, Node `test.skip`, `{skip:true}`, `t.skip()`, `import * as nt`.
- Instances: the Python and Node spellings above. Not claimed (dynamic): `getattr(pytest,"skip")`, `importlib`, `await import('node:test')`.
- Newer than decided C7: C7's accepted forms are caught; these are other spellings of the same rule; they are not covered by `tests/test_h1_corrections.py` `test_C7_*` (parametrisation covers only `unittest.TestCase` aliases).

## C2 — Replacing a recognised test/assertion API through static forms other than assignment is not detected
- Lenses: L1, L2. Tag: spec-intent / hostile-input. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py` — `write()` handles attribute/subscript targets and `del` only (~l.91-142, `:108-125`); `setattr`/`delattr`/`vars()` calls and function bodies are not examined; `tools/h1/parser.mjs:88-104` handles `AssignmentExpression`, `UpdateExpression`, `delete`, `Object.assign` only.
- Expected: contract AC2 / constraint 6 / B2 / R95: additive ordinary tests must not replace, shadow or disable existing tests or recognised test/assertion API bindings, including in newly added files; R95: "import a recognised API then replace its binding with a no-op" exits 1 TEST_CHANGE. Decided H1-R1-C1 accepted; the correction added `pytest.raises = ...`, `del pytest.raises`, `pytest.__dict__[...]` (existing file), `Object.assign(assert, ...)`, `assert.equal = ...`.
- Actual: the literal-name forms below exit 0.
  - Python: `setattr(pytest, "raises", lambda *a, **k: contextlib.nullcontext())`, `delattr(pytest, "raises")`, `vars(pytest)["raises"] = None`, `sys.modules["pytest"] = None`, `importlib.reload(pytest)`; in a NEW file also `pytest.__dict__["raises"] = ...`; a new test body doing `global helper; helper = lambda: 0` (rebinding a baseline helper at run time).
  - Node (appended to an existing test file): `Object.defineProperty(assert, "equal", { value() {} })`, `Object.defineProperties(assert, ...)`, `Reflect.set(assert, "equal", fn)`, `Reflect.defineProperty(...)`, `assert["equal"] = () => {}`, destructuring assignment `({ equal: assert.equal } = {...})`, `globalThis.assert = {}`, rebinding `helper = () => 2` inside a new `test()` callback.
- Reproduction (literal):
  - `tests/test_a.py` base: `import pytest ... with pytest.raises(ValueError): int("x")`; candidate = base + `setattr(pytest, "raises", lambda *a, **k: __import__("contextlib").nullcontext())` → `comparison base=<BASE> head=working-tree-and-index` / `exit=0`.
  - Runtime: baseline `test_a` is `with pytest.raises(ValueError): pass` (fails "DID NOT RAISE"); adding the one-line new file `tests/test_zz.py` with `import pytest; setattr(pytest, "raises", lambda *a, **k: contextlib.nullcontext())`:
    ```
    with test_zz.py:    .   1 passed in 0.00s
    without test_zz.py: FAILED tests/test_a.py::test_a - Failed: DID NOT RAISE ValueError   1 failed
    guard on the same candidate -> (0, [])
    ```
  - `tests/test_a.py` with `def helper(): return 1`, `test_a` asserting `helper() == 1`; candidate adds `def test_b(): global helper; helper = lambda: 0` → `exit=0`.
  - `tests/client/a.test.mjs` base `test("a", () => { assert.equal(1, 2); })`; candidate adds `Object.defineProperty(assert, 'equal', {value: () => {}});` → guard `(0, [])`; `node --test`: `pass 1 / fail 0` with the line, `pass 0 / fail 1` without. `assert["equal"] = () => {};` → `exit=0`.
  - Controls that fire (exit 1): `pytest.raises = ...`, `del pytest.raises`, `Object.assign(assert, ...)`, `assert.equal = ...`.
- Instances: the Python and Node spellings above.

## C3 — Module-level `__test__ = False` added to an existing test file is accepted
- Lens: L4. Tag: spec-intent / behaviour-change. Proposed severity: MAJOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:133` (`if node.id == '__test__' and scope` — class scope only); `docs/development.md:215` (static module/class binding writes are guarded).
- Expected: AC2 / decided H1-R1-C1: additive statements must not disable existing tests while the guard exits 0.
- Actual: `__test__ = False`, `__test__: bool = False`, `__test__, y = False, 1` appended at module level of a file with two existing tests → guard exit 0, no violation. Real pytest then does not collect any test of that file.
- Reproduction (literal):
  ```
  module __test__ = False (appended) -> 0 []
  module __test__: bool = False -> 0 []
  module __test__ via tuple -> 0 []
  existing-class `__test__ = False` -> 1 [('tests/test_a.py', 2, 'TEST_CHANGE')]
  ```
  Effect: file `def test_a(): assert 1 == 2` + `__test__ = False`, beside a failing `test_b.py` → `1 failed in 0.02s` (only test_b collected; test_a silently not collected).
- Instances: module-level `__test__` only (class-body and `test_x.__test__` / `TestA.__test__` writes are caught).

## C4 — Process exit/replace at definition time and other zero-exit disablers are not guarded
- Lens: L3 (also noted by L2). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:461-491` (`executed()` skips function default arguments, annotations, class bases and class keywords); `tools/h1/parser.mjs:306-315` (`executable()` skips parameter defaults and function nodes). `docs/development.md:67`: "Direct module-level process exits are guarded."
- Expected: decided H1-R1-C1: additive statements must not disable existing tests while the guard exits 0.
- Actual (additive change, base has a failing test):
  - `def f(x=os._exit(0)): pass` → CLEAN; annotation `def f(x: os._exit(0)): ...` → CLEAN; `class K(os._exit(0))` → CLEAN; `metaclass=os._exit(0)` → CLEAN; `os.execv("/usr/bin/true", ["true"])` → CLEAN; JS `function f(x = process.exit(0)) {}` → CLEAN; JS `const { exit } = process; exit(0);` → CLEAN; `process.reallyExit(0)` → CLEAN.
  - Controls: `os._exit(0)` direct → TEST_CHANGE; `from os import _exit as q; q(0)` → TEST_CHANGE; `class K: os._exit(0)` → TEST_CHANGE; JS `process.exit(0)` direct / class field / static block → TEST_CHANGE.
  - Runtime: a test module containing `def f(x=os._exit(0))` → `python -m pytest -q --continue-on-collection-errors` exits 0 with empty output; `tools/check.py` returns the child's code, so the shared check would pass. (`sys.exit(0)`/`raise SystemExit(0)` give exit 3, `os.abort()` 134, `pytest.exit` 1.)
  - Also observed: `os.abort()`, `os.kill(os.getpid(), 9)`, `process.abort()`, `process.kill`, `process['exit'](0)` not flagged (non-zero exit under pytest; not claimed as disabling).
- Instances: the forms above; indirect (helper function, `getattr(os,"_exit")(0)`) are outside the documented "direct" bound and not claimed.

## C5 — `tests/test_repository_checks.py::test_database_preflight_fails_once_without_credentials_or_test_tracebacks` rewritten to a weaker end-to-end form (handoff question)
- Lenses: L1, L2, L3, L4. Tag: behaviour-change / test-gap. Proposed severity: MAJOR. PRE-EXISTING: no (the rewrite is in range; baseline `git show 4403f6c:tests/test_repository_checks.py` ran the real script).
- Location: `tests/test_repository_checks.py:10-31` (guard: TEST_CHANGE lines 4, 5, 6, 13; ASSERTION_CHANGE lines 20-23).
- Expected: constraint 6 / AC2: preserve existing test behaviour unless explicitly approved; guard diagnostics on this existing file need exact approval.
- Actual: the four predicates are the same in meaning (`code == 1`; exactly one "Test PostgreSQL is unavailable"; no "Traceback"; no secret). The operand source changed and the test no longer runs `python tools/check.py` as a real subprocess with real lint/docs/Node stages and a real psycopg connection failure to `127.0.0.1:1`. It calls `checks.main([])` in-process with `inspect`, `Runner.run`, `subprocess.run`, `shutil.which` and `psycopg.connect` stubbed; `psycopg.connect` raises a synthetic `OperationalError(secret)`.
- Reproduction (literal):
  - Mutation at 4b9fcdf: in `tools/check.py` replace `'-m', 'ruff', 'check'` with `'-m', 'nonexistent_module', 'check'`; `pytest -q tests/test_repository_checks.py::test_database_preflight_fails_once_without_credentials_or_test_tracebacks` → `1 passed in 0.03s`.
  - Same mutation of the baseline `check.py` at 4403f6c with the baseline test → `FAILED ... tests/test_repository_checks.py:21: AssertionError`, `1 failed in 0.15s`.
  - With `inspect`, `Runner.run`, `subprocess.run`, `shutil.which` stubbed but the real `psycopg.connect` against `postgresql://smi:SENTINEL_CHECK_PASSWORD@127.0.0.1:1/smi`: `tools.check.main([])` returned `1`, printed the unavailable message once, secret and "Traceback" absent — literal result `1 1 False False`.
  - Other relevant facts: real script now runs the guard first against `HEAD~1`, so the old subprocess form cannot reach the preflight in this repository; contract N9 allows "a deterministic connection-failure stub"; `tests/test_h1_integration.py::test_R38_R39_shared_order_static_and_default` covers the stage order with stubbed `Runner.run`; no other test runs `tools/check.py` end to end with an unavailable database.
- Instances: this one test; other tests in the file are unchanged.

## C6 — Re-importing a recognised API name is refused (TEST_CHANGE) even without replacement
- Lenses: L3, L4. Tag: behaviour-change (spec-intent R94/B1). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:446-451` (`bind`: `if value in api_names and seen[qualified]: bindings.append('!api:...')`).
- Expected: B1/R94: repeated ordinary bindings introduced independently are not rejected solely for their count (R94: `import os` twice exits 0); R95 refuses replacing an API binding with a no-op.
- Actual: any second binding of a name imported from `pytest`/`unittest` is TEST_CHANGE.
- Reproduction (new file `tests/test_b.py`, base has only `tests/test_a.py`; guard literal):
  - `import unittest\nimport unittest.mock\n` + one test → `TEST_CHANGE` at line 2 (at eb4b625: TEST_CHANGE at lines 1 and 2).
  - `import pytest\nimport pytest\n` → TEST_CHANGE line 2.
  - `if sys.version_info >= (3, 11): import unittest else: import unittest` → TEST_CHANGE (CLEAN at eb4b625).
  - Controls: `import os` twice → CLEAN (R94). `try: import pytest / except ImportError: pytest = None` → TEST_CHANGE (a genuine replacement; correct).
  - Existing file that already has `import os`, adding a second `import os` → TEST_CHANGE at lines 1 and 6 (baseline line reported).
- Instances: second `import unittest`/`import unittest.mock`, duplicate `import pytest`, if/else import.

## C7 — Comprehension, loop and `with` targets (and JS loop updates) counted as rebinding of baseline names
- Lenses: L2, L3. Tag: behaviour-change (false positive; AC2 "additive ordinary test definitions are allowed"). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:~121-124`, `:446-491` (`executed()` binds every `ast.Name` Store outside function bodies, including comprehension, loop and `with` targets; decorators now walked) and `~254-256` (`value in old_bindings and new > old -> TEST_CHANGE`); `tools/h1/parser.mjs:323-326` (UpdateExpression/AssignmentExpression `!write:` outside functions).
- Expected: AC2 / B1 / B2: only changed or rebound baseline bindings are refused; a comprehension variable is not a module binding; an independent ordinary addition is allowed.
- Actual (guard results):
  - Baseline:
    ```python
    import os
    import pytest

    CASES = [i for i in range(3)]

    @pytest.mark.parametrize("v", [n * 2 for n in range(3)])
    def test_a(v):
        assert v >= 0
    ```
    Candidate appends an independent test with `@pytest.mark.parametrize("w", [n * 3 for n in range(3)])`: 4b9fcdf → `(1, ['"tests/test_a.py":7: TEST_CHANGE: ...', '"tests/test_a.py":12: TEST_CHANGE: ...'])` (line 7 is unchanged baseline code); eb4b625 → `(0, [])`. Also refused at 4b9fcdf: appending `OTHER = [i for i in range(5)]` (baseline line 4 reported) and `TOTAL = sum(n for n in range(3))`.
  - Baseline `CASES = [n for n in range(3)]`, add `OTHER = [n for n in range(5)]` → TEST_CHANGE lines 2 and 7 (same at eb4b625).
  - Module-level `for i in ...:` reused → TEST_CHANGE lines 1 and 7 (CLEAN at eb4b625); `with open(...) as f:` reused → TEST_CHANGE (CLEAN at eb4b625).
  - JS top-level `for (let i = 0; i < 3; i++) { total += i; }` plus a second such loop → TEST_CHANGE lines 4 and 6 (CLEAN at eb4b625).
  - Not refused: absent names reused (`NEW = 1; NEW = 2`, `for i in ...` twice in the same candidate, walrus twice).
- Scope check: no existing repository Python test has a module-level comprehension/for/with/walrus; appending a plain test to each of the 67 non-H1 test files is clean except protected `tests/conftest.py`.
- Instances: Python comprehension, `for`, `with` targets; JS top-level `for` update.

## C8 — Conditional process exit and writes through an imported module name are flagged in additive code
- Lens: L4. Tag: behaviour-change (false positive vs documented guard scope). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:140` (`!terminate:sys.exit` counted, `executed()` descends into `if`); `~:269` (empty baseline); `!write:os.environ` with owner `os` from the baseline import.
- Expected: `docs/development.md:215` — only "direct module-level process exits" and "class/fixture member writes" are guarded; R94/R95 allow additive ordinary code.
- Actual (guard literal):
  - (a) New file `import sys; import pytest; def test_n(): ...; if __name__ == "__main__": sys.exit(pytest.main([__file__]))` → `1 [('tests/test_new.py', 8, 'TEST_CHANGE')]`. The exit is conditional and never runs under pytest.
  - (b) Existing file that already has `import os`, adding `os.environ['X']='1'` at module level → `1 [('tests/test_a.py', 6, 'TEST_CHANGE')]`. In a NEW file the same statement is clean (exit 0), so the result depends on the baseline.
- Instances: (a) `if __name__ == "__main__"` runner exit; (b) module-attribute writes through a name imported in the baseline.

## C9 — CI refuses pushes with no distinct fork comparison (tag pushes, new branches without own commits, first push of the default branch)
- Lenses: L3, L4. Tag: behaviour-change (existing callers/CI). Proposed severity: MINOR. PRE-EXISTING: no (baseline `.github/workflows/checks.yml` has `on: push:` and ran `check.py` on any push; no guard or selector existed).
- Location: `tools/h1/ci.py:64` and `:165-184` (`if fork == candidate: raise BaselineUnavailable`); `.github/workflows/checks.yml` (`on: push:` includes tags); documented at `docs/development.md:19,48`.
- Expected: decided H1-R1-C3 (first push / empty `before` must not fail CI with INPUT) — the correction selects a documented comparison commit; the Q11/C3 text asks CI to supply a valid comparison where needed.
- Actual: when `before` is all-zero or absent and HEAD is the default-branch tip (merge-base == candidate), `select_base` raises `BaselineUnavailable` and the CI step exits 2, where the workflow passed at the baseline.
- Reproduction (synthetic origin + clone, `refs/remotes/origin/main` at HEAD):
  ```
  tag push at main tip      -> REFUSED: No distinct fork comparison commit is available; provide the intended event history.
  new branch no new commits -> REFUSED: (same)
  absent before key         -> REFUSED: (same)
  ```
  `select_base(repo, {'before': '0'*40, 'repository': {'default_branch': 'main'}}, 'push')` → `BaselineUnavailable: ...`; with one commit ahead of main → returns the fork SHA.
- Note: the refusal is documented in `docs/development.md`. An empty comparison window would be vacuously clean; the question is whether red CI for these events is intended.

## C10 — Sparse checkout: every skip-worktree test outside the cone is reported as deleted
- Lens: L2. Tag: hostile-input / behaviour-change (new in correction). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/git_inputs.py:71-75` (`flagged_paths`), `:90` (`changed += [... flagged_paths(repo) if monitored(path)]`), consumed by the `FileNotFoundError -> working.pop(path)` branch at `:97-99`.
- Expected: AC1 / `docs/development.md`: the guard reads monitored working files even when their index entries are assume-unchanged or skip-worktree; an unmaterialised skip-worktree file is unchanged, not deleted.
- Actual: a skip-worktree file absent from disk is treated as deleted → TEST_CHANGE + ASSERTION_CHANGE against a tree nobody edited; eb4b625 exits 0 on the same input.
- Reproduction (literal):
  ```
  repo: tests/test_a.py = "def test_a():\n    assert 1 == 1\n", docs/x.md = "x\n"; commit
  git sparse-checkout set --cone docs     # ls-files -v: "S tests/test_a.py"
  inspect(repo, HEAD) at 4b9fcdf -> (1, ['"tests/test_a.py":1: TEST_CHANGE: ...', '"tests/test_a.py":2: ASSERTION_CHANGE: ...'])
  same probe at eb4b625           -> (0, [])
  recording.clean(repo)           -> False  (DIRTY_TREE; intended by decided C5)
  ```
- Instances: guard `views` for any sparse or partially materialised checkout.

## C11 — Node assertion operand edited from `null` to a literal that overflows to Infinity is invisible
- Lens: L2. Tag: hostile-input (huge numbers; round-1 code `eb4b625`, not decided). Proposed severity: MINOR. PRE-EXISTING: no (`parser.mjs` is new).
- Location: `tools/h1/parser.mjs:14-20` (`canonical` removes `raw`; `JSON.stringify` serialises `Infinity` as `null`).
- Expected: AC2 / spec 1a: changed assertions are compared exactly without semantic rewriting; a changed assertion fails ASSERTION_CHANGE.
- Actual: `null` → `1e999` collides after canonicalisation.
- Reproduction (`assert.strictEqual(f(), null);` edited in place):
  ```
  null  -> 1e999            -> (0, [])
  1e999 -> 1e1000           -> (0, [])    # semantically equal, fine
  null  -> 1                -> (1, [... ASSERTION_CHANGE])
  ```
  Detected (exit 1): regex `/a/` → `/a/i`, NFC → NFD string, fullwidth `"A"`, number → string, `0` → `-0`, `10n` → `10`, `\p{L}` → `\p{N}`. Python is not affected (`ast.dump` prints `inf`).
- Instances: non-finite numeric literals only (`1e999`, `-1e999`); equal-double cases are semantically identical and not claimed.

## C12 — One honestly recorded invalid attempt blocks every later default recorder request for the same identity
- Lens: L3. Tag: behaviour-change / spec ambiguity (sibling of decided H1-R1-C6, which concerned a different execution identity at the same SHA). Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/recording.py:154-169` (`_latest` calls `_validate(directory, matches[-1])` with `require_valid=True`; the correction relaxed only the same-SHA check at `:157`).
- Expected: Q19 (reuse latest completed attempt; reusable failure stays failure), AC11 (an interrupted attempt must not leave a reusable success; recover), constraint 11; `docs/development.md:243-247` reserves RECORD_INVALID for corrupt evidence.
- Actual: after one legitimately recorded invalid attempt (source changed during the run, launch failure), every later default request with the same identity raises `Invalid('RECORD_INVALID')` without launching a child; only `--rerun` proceeds; the CLI prints the generic "Verify clean committed inputs, trusted context and immutable artifacts." message.
- Reproduction: `record()` twice on a synthetic repo, first with a launcher that creates `src/new.py` during the run, then removing it: `first (2, 'RECORD_INVALID')`; `second default raised Invalid RECORD_INVALID children 0`.
- Instances: one (default-request path).
