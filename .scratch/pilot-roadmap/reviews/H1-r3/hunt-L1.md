# H1 round 3 — hunter L1 (spec intent) findings

Review head bfa2fa8 (working tree identical for non-.scratch paths). Probes ran against synthetic Git repos outside the
repository (scratchpad) using `tools/check_test_integrity.py --repo <synthetic> --base base`, plus in-process `inspect()`
batteries (about 450 inputs: Python/Node suppressions, mutation, termination, broad handlers, compound-region association,
protected-path map, real-suite copies and append-a-test false-positive checks over all 73 tests/ sources, CLI base/head
precedence). Everything inside the closed scope that the contract lists behaved as specified except the items below.
No finding was raised on the decided list; items 1 and 2 are new instances of the accepted R2-C1 class ("skip spellings
still unrecognised"), item 3 of the accepted R2-C7 / C3 loop-target rule, item 4 of the accepted resolution class.

## H1-R3-L1-1  [spec-intent, MAJOR]  Node test/describe/it options in first position are not inspected
- Location: `tools/h1/parser.mjs` (the `options = n.arguments[1]` read in the `isTest` block, ~line 105 at bfa2fa8).
- Expected: AC3 / N4 / closed scope clause 2: "Node test/it/describe/context ... skip, todo, only ... option properties", unknown
  option expressions fail conservatively as SUPPRESSION_ADDED, R28/R62 "Node `{skip: true}`" exit 1 SUPPRESSION_ADDED.
  node:test's signature is `test([name][, options][, fn])`; name is optional, so options can be argument 0.
- Actual: only `arguments[1]` is treated as options. `test({skip: true}, fn)`, `describe({skip:true}, fn)`,
  `it({todo:true}|{only:true}, fn)` and subtest `t.test({skip:true}, fn)` are accepted with exit 0. The criterion is met for
  one argument position only. The same shape with a name (`test('named', {skip: true}, fn)`) is correctly flagged.
- Reproduction (synthetic repo, base = README only):
  ```
  tests/new.test.mjs: import test from 'node:test';
                      test({skip: true}, () => { throw new Error('boom'); });
  $ python tools/check_test_integrity.py --repo <repo> --base base
  comparison base=a8adbec7... head=working-tree-and-index
  rc=0
  ```
  Control with a name:
  ```
  test('named', {skip: true}, () => { throw new Error('boom'); });
  "tests/new.test.mjs":2: SUPPRESSION_ADDED: Restore the change or request exact product-owner approval; ...
  rc=1
  ```
  describe/it unnamed (`describe({skip: true}, ...)`, `it({todo: true}, ...)`, `it({only: true}, ...)`) -> rc=0;
  subtest `await t.test({skip: true}, ...)` -> rc=0. Runtime proof that it really skips:
  `node --test t.mjs` on `test({skip:true}, () => { throw new Error('boom'); })` prints `ℹ fail 0` / `ℹ skipped 1`.
  Also not flagged: `const o={skip:true}; test({...o}, fn)` (spread in position 0).
- Instances of the class found: test, describe, it, context-subtest `t.test`, spread-object options, in position 0.
- Test gap: tests/test_h1_round2.py `test_public_static_skip_spellings_require_approval` and the earlier skip tests only use
  the `(name, options, fn)` shape.

## H1-R3-L1-2  [spec-intent, MINOR]  `unittest.async_case.IsolatedAsyncioTestCase` is not a recognised skipTest base
- Location: `tools/h1/syntax.py` `known_cases = {'unittest.TestCase','unittest.case.TestCase','unittest.IsolatedAsyncioTestCase'}` (~line 40).
- Expected: closed scope clause 2: "`skipTest` on TestCase/IsolatedAsyncioTestCase (including `unittest.case.TestCase` and
  same-file subclasses/mixins)". IsolatedAsyncioTestCase is defined in `unittest.async_case`; its canonical module path is
  the exact analogue of `unittest.case.TestCase`, which is accepted.
- Actual: a same-file subclass of `unittest.async_case.IsolatedAsyncioTestCase` (module-import or from-import) calling
  `self.skipTest(...)` is not recognised.
- Reproduction:
  ```
  tests/test_async.py:
    from unittest.async_case import IsolatedAsyncioTestCase
    class T(IsolatedAsyncioTestCase):
        async def test_a(self):
            self.skipTest("x")
  $ python tools/check_test_integrity.py --repo <repo> --base base   -> comparison ... ; rc=0
  control (from unittest import IsolatedAsyncioTestCase, same body):
  "tests/test_async.py":4: SUPPRESSION_ADDED: ...   rc=1
  ```
  `pytest -q test_s.py` on the first file: `1 skipped`.
- Instances: `from unittest.async_case import ...` and `import unittest.async_case as a; a.IsolatedAsyncioTestCase`.

## H1-R3-L1-3  [spec-intent, MINOR]  JavaScript for-in / for-of identifier targets are not baseline writes
- Location: `tools/h1/parser.mjs` binding-write loop (`targets(n.left ?? n.argument)` handles only AssignmentExpression,
  UpdateExpression and `delete`).
- Expected: closed scope clause 3 retains "loop/with target" among the write rules; Python `for n in [2]: pass` re-binding a
  baseline name is TEST_CHANGE (tested in test_C7_actual_outer_writes_and_parameter_changes_stay_guarded). AC2: added code
  must not replace baseline bindings.
- Actual: `for (helper of [() => 2]);` and `for (counter in {a:1});` assign to the baseline module binding but are accepted.
  The equivalent plain assignment `helper = () => 2;` is flagged.
- Reproduction (base2 = `let counter=0; function helper(){return 1;} assert.equal(helper(),1);`):
  ```
  appended: for (helper of [() => 2]);  for (counter in {a:1});
  $ python tools/check_test_integrity.py --repo <repo> --base base2   -> rc=0
  control appended: helper = () => 2;
  "tests/b.mjs":5: TEST_CHANGE: ...   rc=1
  ```
- Note: the loop-target rule was never implemented for JavaScript at 4403f6c or 4b9fcdf either; I count it as a partly done
  criterion (Python-only reading of a language-neutral clause). If the lead reads clause 3 as Python-only, discard.

## H1-R3-L1-4  [spec-intent, MINOR, borderline vs D6]  Recognised Node APIs reached through a `require(...)` call receiver
- Location: `tools/h1/js_names.mjs` `name()` / require handling (only `const x = require(...)` declarators are resolved).
- Expected: clause 1 / N4: Node namespace/named/destructured bindings of recognised APIs; the code does support
  `const {skip}=require('node:test')`, `const t=require('node:test')`.
- Actual: using the call result directly is not resolved: `require('node:test').skip('a', fn)` (not flagged) and
  `require('node:assert').equal = () => {}` (not flagged), while the destructured/declarator forms are.
- Reproduction (.cjs, new file):
  ```
  require('node:test').skip('a', () => {});
  require('node:assert').equal = () => {};      -> comparison ...; rc=0
  control: const {skip} = require('node:test'); skip('a');   -> SUPPRESSION_ADDED rc=1
  ```
- Also not flagged (same shape, Python): `unittest.TestCase().skipTest("x")` / `T().skipTest("x")` at module level.
- This is not a "binding", so it may fall outside the closed list (D6); reported because the declarator-based forms are
  handled and the direct-receiver spelling gives a different answer for the same API.

## Probes with no finding (kept for the record)
- Python suppressions: mark.skip/skipif/xfail, `from pytest import mark [as]`, `pt.skip`, pytestmark, `pytest.param(marks=...)`,
  importorskip, subscript spelling, unittest skip/skipIf/skipUnless/expectedFailure/SkipTest (incl. unittest.case), skipTest via
  direct/same-file/mixin/alias bases, star imports, `_pytest.outcomes` skip/Skipped/xfail: all SUPPRESSION_ADDED.
- Broad handlers: bare, Exception, BaseException, builtins.*, nested tuples, `except*`, assignment/import aliases: flagged
  (tuple destructure aliases, `C.E` class-attribute aliases, tuple concatenation are outside "simple alias" and not flagged).
- Node skip/todo/only: call forms, options (true, string, variable, spread in position 1, computed, quoted), ctx skip/todo/runOnly,
  computed members, destructured ctx, named/namespace/default/aliased imports, `require` declarators: flagged.
- Mutation/replacement/termination (Python and Node): all closed-list forms flagged, including nested-function definition
  sites, class fields/static blocks, JS parameter defaults, `process` aliases/destructuring/computed members.
- Compound-region association (R96) Python and Node: inside-add, standalone, retarget flagged; outside-add and line shift clean.
- Equivalent imports (R97), R94/R95 controls, ordinary additive tests in existing files (40 shapes), copying all 73 real
  tests/ files as new files, appending a test to each real file: clean (only conftest.py PROTECTED_CHANGE, expected).
- CLI base/head precedence, empty/dash/tree base, abbreviated flags: as in AC1.
- Protected map: every path in N2 and R31/R52/R69/R72 spellings flagged. Nested `tests/pytest.ini` etc. are not protected,
  which matches Q06/N2 ("root") and pytest is invoked without path arguments by tools/check.py; not a finding.
- Not findings (excluded by D6 / not in the closed list): `except E as test_a` rebinding, `Reflect.deleteProperty`,
  `Object.setPrototypeOf`, `globalThis.process.exit`, `Object.assign(globalThis, ...)`, IIFE exit, `pytest.exit`, autouse
  fixtures / `setup_method` added to an existing class, interprocedural `skipTest` helpers.
