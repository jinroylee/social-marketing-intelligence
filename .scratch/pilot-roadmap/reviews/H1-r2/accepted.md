# H1 round 2 — accepted findings (binding)

Vote result: 7 accepted — C2, C3 MAJOR; C1, C4, C6, C7, C11 MINOR (C6 after the product decision below). REJECTED: C5, C10. CLOSED as intended behaviour (Answerer): C8, C9, C12 — do not change them.
For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions and the static-evasion scope below are binding: implement detection only within that closed scope.

---

# C2 — MAJOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION:** Refuse literal static writes/deletions of recognized assertion/test API members, including in new files, with `TEST_CHANGE`. First commit `test_literal_api_member_replacement_cannot_hide_failures` with Python literal `setattr`/`delattr`, `vars(pytest)['raises']`, `pytest.__dict__['raises']`, and Node computed assignment/definition/destructuring; expected exit 1 / `TEST_CHANGE`, plus controls for unrelated objects and exact approval. Keep the target set bounded to statically recognized owners and literal keys, preserve direct-write controls, and do not implement general reflection/runtime-effect analysis or indiscriminately reject ordinary reloads.

---

# C3 — MAJOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION:** Add module-level collection-control writes to the existing static disabling checks. First commit `test_added_module_test_false_cannot_disable_baseline_collection` with plain, annotated and tuple assignments in a module containing an existing failing test; expected exit 1 / `TEST_CHANGE`, with unchanged existing controls and ordinary new tests remaining clean. Cover exact approval and retain class/member handling; do not ban ordinary unrelated new constants or change pytest collection policy.

---

# C1 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION:** Reach exit 1 / `SUPPRESSION_ADDED` for standard public unittest skip APIs through these direct static forms and the specified Node literal-member/simple-alias forms. First commit `test_public_static_skip_spellings_require_approval`, parametrized with the async TestCase, `unittest.case` import/base, unittest star skip/expectedFailure, `test['skip']`, destructured `skip`, and destructured context subtest `{skip:true}`; expected is `SUPPRESSION_ADDED`, with quoted strings and ordinary tests still clean. Limit changes to bounded syntax/known public API resolution; do not execute source, import arbitrary inspected modules, or undertake dynamic alias inference; preserve exact approvals and decided whole-region association.

---

# C4 — MINOR

## Finding (merged candidate)

- Lens: L3 (also noted by L2). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- Location: `tools/h1/syntax.py:461-491` (`executed()` skips function default arguments, annotations, class bases and class keywords); `tools/h1/parser.mjs:306-315` (`executable()` skips parameter defaults and function nodes). `docs/development.md:67`: "Direct module-level process exits are guarded."
- Expected: decided H1-R1-C1: additive statements must not disable existing tests while the guard exits 0.
- Actual (additive change, base has a failing test):
  - `def f(x=os._exit(0)): pass` → CLEAN; annotation `def f(x: os._exit(0)): ...` → CLEAN; `class K(os._exit(0))` → CLEAN; `metaclass=os._exit(0)` → CLEAN; `os.execv("/usr/bin/true", ["true"])` → CLEAN; JS `function f(x = process.exit(0)) {}` → CLEAN; JS `const { exit } = process; exit(0);` → CLEAN; `process.reallyExit(0)` → CLEAN.
  - Controls: `os._exit(0)` direct → TEST_CHANGE; `from os import _exit as q; q(0)` → TEST_CHANGE; `class K: os._exit(0)` → TEST_CHANGE; JS `process.exit(0)` direct / class field / static block → TEST_CHANGE.
  - Runtime: a test module containing `def f(x=os._exit(0))` → `python -m pytest -q --continue-on-collection-errors` exits 0 with empty output; `tools/check.py` returns the child's code, so the shared check would pass. (`sys.exit(0)`/`raise SystemExit(0)` give exit 3, `os.abort()` 134, `pytest.exit` 1.)
  - Also observed: `os.abort()`, `os.kill(os.getpid(), 9)`, `process.abort()`, `process.kill`, `process['exit'](0)` not flagged (non-zero exit under pytest; not claimed as disabling).
- Instances: the forms above; indirect (helper function, `getattr(os,"_exit")(0)`) are outside the documented "direct" bound and not claimed.

## Correction instruction

**CORRECTION INSTRUCTION:** Include directly executed Python definition expressions in the existing static termination inspection and recognize direct process-replacement calls. First commit `test_definition_time_exit_cannot_turn_failing_pytest_green` with the default-argument, class-base and metaclass inputs above; expect `TEST_CHANGE` without running payloads during inspection, plus an isolated runtime subprocess showing the threat. Restrict traversal to actual definition-time expressions for the supported Python version and direct recognized process APIs; preserve function-body boundaries and do not require JS uncalled defaults, general call-graph analysis or dynamic helper evaluation.

---

# C6 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION:** Distinguish equivalent new recognized imports from actual API replacement rather than counting their occurrences alone. First commit `test_new_equivalent_api_imports_are_not_replacement` with `import unittest; import unittest.mock`, duplicate `import pytest`, and same-target conditional imports in a new file; expected clean exit 0, while `pytest = None`, API no-ops, duplicate tests and baseline-name rebinding still yield `TEST_CHANGE`. Limit the exception to statically equivalent imports introduced independently of baseline bindings; do not exempt all repeated API-name assignments or modify B2.

## Product decision (binding)

**DECISION: in scope; allow statically equivalent imports of an independently introduced API binding.** In a new file, `import pytest; import pytest`, `import unittest; import unittest.mock`, and conditional branches importing the same target are not API replacement. Adding another binding of a baseline name remains subject to the existing conservative rule.

**Contract text (append AC2/N3):** “For names absent from the baseline, repeated imports are allowed when they statically bind the same canonical module/API object to the same local name. A dotted import without `as` binds its top-level module; `import unittest.mock` therefore does not replace the `unittest` binding established by `import unittest`. This exception includes equivalent conditional imports but excludes arbitrary assignments, different import targets, replacement with None/no-ops and rebinding baseline names.”

**CONSTRAINT:** Permit only the stated static import equivalence; preserve API mutation, duplicate-test and baseline-binding refusals.

**Rationale:** Counting identical imports as replacement goes beyond protecting a test API's identity. Static import-target comparison is bounded and needs no runtime equivalence analysis. This narrows the ambiguity left by round-1 C10 without relaxing its baseline protection.

---

# C7 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION:** Respect comprehension and JavaScript lexical scopes in binding identity. First commit `test_independent_comprehension_and_lexical_loop_bindings_are_clean` using the two Python additions and separate Node `let i` loops above; expect exit 0, while modified existing parametrization and actual baseline module-name reassignment still fail. Keep Python module `for`/`with`, generator walrus writes to enclosing scope, and outer JS variable mutation guarded; do not globally ignore Store/update nodes or weaken whole-region suppression rules.

---

# C11 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION:** Give non-finite numeric AST values a lossless distinct representation before JSON serialization. First commit `test_node_infinite_numeric_literal_does_not_collide_with_null`, parametrized in both directions for null/1e999 assertions and with negative, finite and BigInt controls; expected `ASSERTION_CHANGE` for different values, formatting-only equivalent syntax still clean. Keep the existing ECMAScript grammar, exact strings/regex flags and byte/approval policy; do not normalize literals semantically or broaden supported source syntax.

---

# Product decisions and contract text (binding; merge into the contract first)

## Scope question — closed static-evasion boundary for rounds 3–5

**DECISION: in scope as the finite set below; new evasive mechanisms outside this set are out of scope for H1.** Apply the existing exact-syntax integrity rules to old code regardless of this list. The list bounds additional detection in otherwise additive code; it does not exempt edits/removals of existing assertions, tests, helpers or protected files. No accepted finding is reversed.

**Contract text (append AC2/AC3/N3/N4):**

1. **Resolution:** support direct imported names, `as` aliases, simple same-file assignment aliases, literal member/subscript names, known pytest/unittest star imports, and Node namespace/named/destructured bindings of recognized APIs and test contexts. Respect lexical scopes (including Python comprehension and JS block-local names). Resolve same-file unittest inheritance/mixins for `skipTest`; do not execute imports or infer arbitrary third-party exports.
2. **Suppressions:** retain comment rules and `except`/`except*` broad-handler forms already enumerated in the contract. Python API set: pytest `skip`, `importorskip`, `xfail`, `mark.skip`, `mark.skipif`, `mark.xfail`, `pytestmark`, and `param(..., marks=...)`; unittest `skip`, `skipIf`, `skipUnless`, `expectedFailure`, `SkipTest` and `skipTest` on TestCase/IsolatedAsyncioTestCase (including `unittest.case.TestCase` and same-file subclasses/mixins); `_pytest.outcomes.skip`, `Skipped` and `xfail`. Node set remains test/it/describe/context `skip`, `todo`, `only`, option properties, and context `skip`, `todo`, `runOnly`, including destructured subtest callbacks and literal computed members. No new semantic skip taxonomy is required.
3. **Bindings/collection:** retain existing static assignment, annotated/augmented/destructuring assignment, update/delete, named-expression, loop/with target, conditional definition, duplicate test/class-member and fixture-owner write rules. Include module/class/test `__test__` changes disabling baseline tests, and explicit `global`/`nonlocal` writes to baseline bindings from added function bodies. A new unrelated local binding is not a baseline write. Preserve C6's equivalent-import exception.
4. **API/object mutation:** for known assertion/test objects or baseline owners, cover direct attribute and literal subscript writes/deletes, `__dict__` writes, literal-name `setattr`/`delattr`, and `vars(owner)[literal]` writes. Also cover literal recognized-module entries in `sys.modules`, `importlib.reload(known_test_module)`, and JS `Object.assign`, `Object.defineProperty` and literal computed-member writes on recognized test/assertion objects. These specifically enumerated operations remain in scope even though they are calls; inspect recognized API mutation also in added function bodies. Do not infer whether the replacement value is harmless.
5. **Termination/replacement:** detect direct `sys.exit`, `os._exit`, `raise SystemExit`, and os `execl`, `execle`, `execlp`, `execlpe`, `execv`, `execve`, `execvp`, `execvpe`; Node `process.exit` and `process.reallyExit`, including literal computed access and static destructured aliases. Inspect module/class conditional branches, decorators, bases/metaclass expressions, annotations, defaults and class fields/static blocks; include the accepted JS parameter-default case conservatively. Do not evaluate conditions or model annotation/default execution timing to exempt these sites. Ordinary function-body termination without such a listed definition/default site is not newly required by H1.
6. **Excluded new mechanisms:** arbitrary eval/exec/generated code, computed nonliteral names, `getattr`-based indirect dispatch, runtime imports, helper-call/interprocedural effect inference, external inheritance/module resolution, arbitrary monkeypatch frameworks, import hooks, bytecode manipulation, and additional process-signal/crash APIs (`abort`, `kill`) are outside this additive-evasion detector. Unsupported source grammar still fails INPUT_INVALID; supported but out-of-scope dynamic behavior must not be represented as statically proved safe. Document the limitation rather than adding a new mechanism each round.

**CONSTRAINT:** Review omissions and regressions within this closed list and accepted reproductions; ledger new outside-list mechanisms as out of scope, not new H1 blockers. Existing test-edit/protected-file rules remain binding.

**Rationale:** Accepted findings already name finite syntactic families, including particular reflective operations; “all static evasion” has no useful finite completion criterion. This preserves those findings while excluding an unbounded Python/JavaScript security analyzer. The guard remains a conservative review trigger, not proof that additive code cannot undermine tests.

## Rows ready to paste

Append after R96 and extend AC12 row coverage through R101. Controls assume no other violation and no approval.

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R97 | C6 | In new files: duplicate pytest import; unittest then unittest.mock; if/else same-target imports. Controls: pytest=None, different-module alias replacing pytest, duplicate tests, extra binding of a baseline name. | Equivalent new imports exit 0; controls exit 1 TEST_CHANGE. | AC2 |
| R98 | C6 | New __main__ conditional containing sys.exit; added os.environ literal write through baseline os import; same ordinary write in a new file. | First two exit 1 TEST_CHANGE; third has no baseline-mutation violation unless another listed rule applies. | AC2 |
| R99 | C2 | Creation/tag/default-branch first push with absent/zero before and fork equal candidate, including root commit; control with valid distinct fork. | Equal/missing window: exit 2 operational comparison-history error, no invented base; distinct valid fork: select that documented comparison and run checks. | AC1 |
| R100 | C6 | Record source-change/launch-failure invalid attempt; restore inputs; default request; explicit rerun; subsequent default. | Default returns 2 RECORD_INVALID with --rerun guidance and zero new children; explicit rerun appends immutable attempt; later default reuses newest valid evidence. Different identities and valid failed attempts retain their existing behavior. | AC7, AC11 |
| R101 | C5 | Parameterize the accepted round-1 C1/C7 and round-2 C1–C4 reproductions over the enumerated static forms above, with independent ordinary-addition controls. | Unapproved recognized suppressions give SUPPRESSION_ADDED; recognized disabling/replacement writes and termination sites give TEST_CHANGE; controls exit 0. New mechanisms outside the closed list impose no additional detection requirement. | AC2, AC3 |

C8, C9, C12 decisions (intended behaviour, keep): see the same rows above if any; otherwise no code change.