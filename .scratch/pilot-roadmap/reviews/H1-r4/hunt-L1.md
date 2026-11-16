# H1 round 4 - lens L1 (spec intent) hunt

Review head aca807d. One candidate finding; borderline against the closed scope (see "Scope note").

## H1-R4-L1-1 - module-level `except ... as NAME` rebinds a baseline name without TEST_CHANGE

- Tags: spec-intent, test-gap. Severity: MINOR.
- Location: `tools/h1/syntax.py:150-170` (the `executed()` walk binds `ast.Name` Store, import and match-capture
  names but has no `ast.ExceptHandler.name` branch; `tools/h1/python_names.py:229` only records it as a lexical
  declaration, `tools/h1/syntax.py:238` handles the handler only for broad-type detection).
- Expected: AC2 / N3 "added code that rebinds a baseline binding" needs approval (TEST_CHANGE); a recognized
  test/assertion API is protected even without a baseline binding. A module-level `except E as pytest:` rebinds
  the module name `pytest` (and unbinds it after the handler), exactly like the already-refused loop, with, walrus,
  import-as, match-capture and annotated forms.
- Actual: exit 0, no violation. Same for baseline helper `helper`, baseline `CONFIG`, and `except*`.
- Reproduction (isolated repo; base = `import pytest / CONFIG={'a':1} / def helper() / def test_a()`; candidate
  appends the shown block; command `python tools/check_test_integrity.py --repo D --base B`):

```
append: try:\n    raise ValueError\nexcept ValueError as pytest:\n    pass      -> exit 0 (no output)
append: try:\n    pass\nexcept ValueError as CONFIG:\n    pass                      -> exit 0
append: try:\n    raise ValueError\nexcept ValueError as helper:\n    pass      -> exit 0
append: try:\n    raise ValueError\nexcept* ValueError as helper:\n    pass     -> exit 0
controls (same base):  `for pytest in []: pass`, `(pytest:=1)`, `with nullcontext() as pytest: pass`,
  `match 1:\n case pytest:`, `type helper = int`, `import os.path as helper`  -> exit 1 TEST_CHANGE each
```
- All instances in the class: Python `ExceptHandler.name` at module/class/conditional level (4 probes above).
  Node `catch (x)` parameters are block-local and correctly clean.
- Scope note: closed-scope clause 3 enumerates assignment/loop/with/walrus/import/match forms and does not list
  except-as; if the review lead reads that list as exhaustive for new mechanisms, this is out of scope. It is
  reported because AC2's general rebinding wording covers it and the sibling forms are refused.

## Probes that found nothing (all outputs as expected)

Run through isolated repos with the standalone guard (probe harness in my scratchpad, repo untouched):
- R103 and E3: 19 forms - `unittest.async_case` named/alias/dotted/`from unittest import async_case`, direct
  `unittest.IsolatedAsyncioTestCase`, `_pytest.outcomes` star (skip, raise Skipped, xfail), module/alias/`from _pytest import outcomes`,
  `unittest.case` star (skip, skipIf, expectedFailure, SkipTest, TestCase.skipTest), `import unittest.case`, `from unittest import case`:
  each SUPPRESSION_ADDED; quoted string and unrelated local `skip` stay exit 0.
- R102 Python (8 write forms: environ item, CONFIG item/del, setattr/delattr, attr write, vars(), `__dict__`): TEST_CHANGE;
  controls (CONFIG.update, local owner, parameter, lambda param, comprehension target, match captures incl. `**rest`/`*rest`/`as`): exit 0;
  module-level match capture, `global` write, closure write, `sys.modules`, `pytest.skip=` write: refused.
- R102 Node (cfg.a=, cfg['a']=, delete, helper.x=, counter++/=, Object.assign/defineProperty on baseline owners): TEST_CHANGE;
  local, block-local, new-owner and for-of-local controls exit 0; for-of/for-in/for-init writes to baseline names refused; local `const` loop target clean.
- Node callback contexts: `t.skip/todo/runOnly`, renamed param, nested subtest, destructured `{test}`, describe/it callbacks,
  namespace/default imports of node:test, `nt.describe.skip`, options in argument 0 and 1: SUPPRESSION_ADDED;
  `{skip:false}`, ordinary subtest, `ctx<hex>`-named plain object, unrelated `t`, lookalike `mytest.describe`: clean.
- Expectation classification (round-3 correction): assertEqual->assertTrue, removed assertion, removed `pytest.raises` via alias,
  local alias, parameter/subscript/call receivers, `raises` receiver `d.get().raises`: ASSERTION_CHANGE / EXCEPTION_GUARD_CHANGE
  reported alongside TEST_CHANGE with base-file lines.
- R94/R95/R97/R98: duplicate imports, `x=1;x=2`, ImportError fallback, `unittest`+`unittest.mock`, if/else same-target imports exit 0;
  `pytest=None`, alias replacement, duplicate tests, import of different target, `import unittest.mock as unittest`, `__main__` `sys.exit`: TEST_CHANGE.
- Prior accepted classes (R2-C2/C3/C4): rebinding `pytest` via def/class/for/with/walrus/del/import-as/augassign/annotated/tuple/match,
  `importlib.reload`, `sys.modules`, `__test__` module/class/test/setattr, sys.exit/_exit/SystemExit/execv at module, conditional, decorator,
  default, base, annotation sites, Node process.exit/reallyExit/class field/static block: all refused.
- Suppression/broad forms: `# type:ignore[...]`, `#pragma:no cover`, nested tuple except, `E=Exception` alias, star `pytest` mark/skip/skipif, `pytestmark`: flagged; quoted string clean.
- Focused suites at head: `pytest tests/test_h1_guard.py test_h1_round2.py test_h1_round3.py test_h1_corrections.py`
  (no DB, caches disabled) -> 553 passed in 156 s.
- Reviewed the recorder correction (`RerunAvailable`, index-lock validation before launch, `check_record.py` guidance, `pytest.toml`
  protection in `git_inputs.py:148`, docs/development.md edits) against R100, R42 and N5/Q16: directory creation still follows the dirty-tree
  refusal, guidance is printed only for intact-index invalid attempts; no discrepancy found.
