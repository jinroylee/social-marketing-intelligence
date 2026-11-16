# H1 round 2 - lens L2 (hostile input) findings

Review head 4b9fcdf. All probes ran the real `tools.h1.guard.inspect` / `tools.h1.ci.select_base` / `tools.h1.common` code against throwaway repositories under a scratchpad directory (not in the repo). A detached worktree of eb4b625 was used for before/after comparison and removed. No tracked file was modified. No database tests were run.

Finding IDs use S01 for the H1 ticket slot: `H1-R2-L2-<n>`.

## H1-R2-L2-1  hostile-input / behaviour-change  MINOR  (new in correction eb4b625..4b9fcdf)
Sparse checkout (skip-worktree entries with absent working files) makes the guard report every monitored test outside the cone as deleted.
- Location: `tools/h1/git_inputs.py:71-75` (`flagged_paths`) and `tools/h1/git_inputs.py:90` (`changed += [... flagged_paths(repo) if monitored(path)]`), consumed by the `FileNotFoundError -> working.pop(path)` branch at `git_inputs.py:97-99`.
- Expected: AC1 / development.md - the working-tree comparison reflects what the candidate changed; a flagged entry should be read from the working file when it exists. A skip-worktree file that was never materialised is unchanged, not deleted. docs/development.md says the guard "reads monitored working files even when their Git index entries are assume-unchanged or skip-worktree".
- Actual: a file that is skip-worktree and absent from disk is treated as deleted, so TEST_CHANGE and ASSERTION_CHANGE are reported against a tree nobody edited. At eb4b625 the same input exits 0.
- Reproduction (literal output):
  ```
  repo: tests/test_a.py = "def test_a():\n    assert 1 == 1\n", docs/x.md = "x\n"; commit
  git sparse-checkout set --cone docs     # ls-files -v: "S tests/test_a.py"
  inspect(repo, HEAD) at 4b9fcdf -> (1, ['"tests/test_a.py":1: TEST_CHANGE: ...', '"tests/test_a.py":2: ASSERTION_CHANGE: ...'])
  same probe at eb4b625           -> (0, [])
  recording.clean(repo)           -> False  (DIRTY_TREE; intended by C5, but note sparse is a legitimate producer of the flag)
  ```
- All instances: the guard (`views`) for any sparse or partially materialised checkout; the recorder refusal of every skip-worktree entry also hits sparse checkouts (documented/intended by C5, so not raised).

## H1-R2-L2-2  hostile-input / test-gap (same class as decided H1-R1-C7, new forms)  MAJOR  (correction left residual instances)
Standard skip forms still bypass SUPPRESSION_ADDED after the C7 correction. The correction handled `self.skipTest` only when the base resolves to the literal name `unittest.TestCase`, and `from pytest import *` only for pytest. New evidence: these forms are not covered by `test_C7_*` (the parametrization at `tests/test_h1_corrections.py:331-336` covers only `unittest.TestCase` aliases), and every one of them really skips at runtime.
- Location: `tools/h1/syntax.py:~54-56` (star import handled for `pytest` only), `syntax.py:~67-69` (`unittest_classes` seeds only `name(base) == 'unittest.TestCase'`), `syntax.py:~151` (`.skipTest` only inside those classes).
- Expected: AC3 / spec 1b - added `skip`, `skipif`, `xfail` fail without approval; the C7 decision accepted all unrecognised standard skip forms.
- Actual, each added to `tests/test_zz.py` (new file) or appended to an existing test file; all exit 0, no violation:
  ```
  from unittest import *            ->  @skip("x") def test_f(): ...
  from unittest.case import TestCase as TC; class T(TC): def test_m(self): self.skipTest("x")
  import unittest.case; class T(unittest.case.TestCase): ... self.skipTest("x")
  class U(unittest.IsolatedAsyncioTestCase): async def test_n(self): self.skipTest("x")
  from unittest import IsolatedAsyncioTestCase; class U(IsolatedAsyncioTestCase): ... self.skipTest("x")
  ```
  Combined file probe: `case('combined skip forms (3 separate hits)', base, {'tests/test_u.py': src}) -> (0, [])`.
  Runtime effect (pytest 9.1.1 on the same file in a scratch project): `1 failed, 3 skipped, 3 warnings` - the three tests are skipped (the one failure is the unrelated collected `FunctionTestCase` from the star import).
  Controls that do fire: `class T(unittest.TestCase)`, `from unittest import TestCase`, `import unittest as ut; ut.TestCase`, mixin + TestCase, nested class, `from unittest import skip as s`, `from pytest import *` with `mark.skip`/`skipif`/`skip()`/`xfail()`/`importorskip()`.
- Node instances of the same class: `test['skip']('b', fn)` (computed literal member) -> exit 0; `test('x', async ({test: sub}) => { await sub('c', {skip:true}, ...) })` (destructured subtest function) -> exit 0. Controls that fire: `test.skip`, `{skip: true}`, `{skip: 'why'}`, `{['skip']: true}`, `t.skip()`, `t.todo()`, `ctx.test(.., {skip:true})` with any param name, `describe.skip`, `describe(.., {skip:true})`, `import * as nt` / default import forms, aliases of `test.skip` through a variable.
- Not raised (judged outside the static contract): `getattr(pytest, "skip")(...)`, Django/other framework TestCase bases, `# pragma no cover` without a colon or uppercase (coverage is not a project dependency).

## H1-R2-L2-3  hostile-input / spec-intent (same class as decided H1-R1-C1, new forms)  MAJOR  (residual instances after the C1 correction)
Replacement of a recognised test or assertion API through static literal forms other than a plain attribute assignment is not detected, so an existing test is weakened with exit 0. Plain forms (`pytest.raises = ...`, `assert.equal = ...`, `Object.assign(assert, ...)`, `del`, `__dict__` in an existing file) are detected.
- Location: `tools/h1/syntax.py:~108-125` (`write` handles Attribute/Subscript targets only; calls to `setattr`/`vars` are not looked at); `tools/h1/syntax.py:~262-270` (the `!write:` rule needs the root name to be an existing owner, so a new file has no owners); `tools/h1/parser.mjs:~100-104` (only `Object.assign` is treated as an owner write; `Object.defineProperty`, `Reflect.set`, computed-literal assignment are not).
- Expected: contract AC2 - "Additive ordinary tests must not replace, shadow or disable existing tests or assertion bindings ... including within newly added files"; Q03 treats statically resolvable aliases as in scope.
- Actual (all exit 0, no violation):
  - Python, new file `tests/test_zz.py`: `import pytest; setattr(pytest, "raises", lambda *a, **k: contextlib.nullcontext())`; also `pytest.__dict__["raises"] = ...` (new file only), `vars(pytest)["raises"] = None`, `sys.modules["pytest"] = None`, `importlib.reload(pytest)`.
  - Python, appended to an existing file (without repeating the import): `setattr(pytest, "raises", ...)`, `vars(pytest)["raises"] = None`, `sys.modules["pytest"] = None`.
  - Node, appended to an existing test file: `Object.defineProperty(assert, 'equal', {value: () => {}});`, `Reflect.set(assert, 'equal', () => {});`, `assert['equal'] = () => {};`, `globalThis.assert = {};`. (New Node files do not affect other files because node --test isolates files; the existing-file case does.)
- Runtime effect, literal output. Python: baseline `test_a` is `with pytest.raises(ValueError): pass` (fails: "DID NOT RAISE"); adding the one-line new file `tests/test_zz.py` makes it pass:
  ```
  with test_zz.py:    .   1 passed in 0.00s
  without test_zz.py: FAILED tests/test_a.py::test_a - Failed: DID NOT RAISE ValueError   1 failed
  guard on the same candidate -> (0, [])
  ```
  Node: appended `Object.defineProperty(assert, 'equal', {value: () => {}})` to a file whose test runs `assert.equal(1, 2)`: `node --test` -> `pass 1 / fail 0`; without the line -> `pass 0 / fail 1`; guard -> `(0, [])`.
- Also noted but not claimed as new: module-level process termination forms other than `sys.exit`/`os._exit`/`exit`/`quit`/`process.exit` (`os.abort()`, `os.kill(os.getpid(), 9)`, `process.abort()`, `process.kill`, `process.reallyExit`, `const {exit} = process; exit(0)`, `process['exit'](0)`) are not flagged. I checked that `pytest.exit` and `raise SystemExit` at import turn into a collection error (exit 2) under the pinned pytest, so only the signal/abort forms stay unrecorded as green; they are not claimed as disabling.

## H1-R2-L2-4  hostile-input / behaviour-change  MINOR  (new in correction)
Independent additive tests are refused when they reuse a comprehension, generator or other expression-local variable that a baseline decorator or module-level expression also uses. The refusal also names baseline lines the candidate did not touch.
- Location: `tools/h1/syntax.py:~121-124` (`executed()` binds every `ast.Name` Store, including comprehension targets, as a module binding; decorators are now walked) and `syntax.py:~254-256` (`value in old_bindings and new > old -> TEST_CHANGE` flags every occurrence).
- Expected: contract AC2 - "Additive ordinary test definitions are allowed when AC3 passes"; a comprehension variable is not a module or class binding, and a previously present ordinary name reused only locally is not a rebinding of an assertion API.
- Reproduction. Baseline:
  ```python
  import os
  import pytest

  CASES = [i for i in range(3)]

  @pytest.mark.parametrize("v", [n * 2 for n in range(3)])
  def test_a(v):
      assert v >= 0
  ```
  Candidate: append an independent test with `@pytest.mark.parametrize("w", [n * 3 for n in range(3)])`.
  ```
  4b9fcdf -> (1, ['"tests/test_a.py":7: TEST_CHANGE: ...', '"tests/test_a.py":12: TEST_CHANGE: ...'])   # line 7 is unchanged baseline code
  eb4b625 -> (0, [])
  ```
  Also refused at 4b9fcdf: appending `OTHER = [i for i in range(5)]` (line 4 of baseline reported) and `TOTAL = sum(n for n in range(3))`. Not refused: absent names reused repeatedly (`NEW = 1; NEW = 2`, `for i in ...` twice, walrus twice), so the C10 control still passes.
- Severity note: no existing H1 repo test uses a module-level or decorator comprehension (`git grep`), so impact in this repository is limited today.

## H1-R2-L2-5  hostile-input (huge numbers)  MINOR  (round-1 code, not decided)
In Node sources an assertion operand edited from `null` to a numeric literal that overflows to Infinity is canonically identical, so the edit is invisible.
- Location: `tools/h1/parser.mjs:14-20` (`canonical` removes `raw`; `JSON.stringify` serialises `Infinity` as `null`).
- Expected: AC2 - changed assertions are compared exactly without semantic rewriting; spec 1a - a weakened or changed assertion fails.
- Reproduction (`assert.strictEqual(f(), null);` edited in place):
  ```
  null  -> 1e999            -> (0, [])
  1e999 -> 1e1000           -> (0, [])    # semantically equal, fine
  null  -> 1             -> (1, [... ASSERTION_CHANGE])
  ```
  Separate probes that are detected (exit 1): regex `/a/` -> `/a/i`, NFC -> NFD string, fullwidth `"A"`, number -> string, `0` -> `-0`, `10n` -> `10`, `\p{L}` -> `\p{N}`. Python is not affected (`ast.dump` prints `inf` for overflow and the dump differs from `None`).
- Only the non-finite-number collision is a defect; the equal-double cases (`9007199254740993` vs `...992`) are semantically identical and are not claimed.

## Question named in the handoff: tests/test_repository_checks.py (TEST_CHANGE lines 4, 5, 6, 13; ASSERTION_CHANGE lines 20-23)
Decision: yes, the rewrite weakens the existing test, in coverage rather than in assertion text, and part of that weakening was not necessary.
- The four assertions keep the same strength (`code == 1`, one "Test PostgreSQL is unavailable" in stderr, no "Traceback", no secret). The removed imports (`os`, `subprocess`, `sys`) and the new signature `(monkeypatch, capsys)` are consequences of the rewrite. No assertion was removed or relaxed.
- What was lost: (1) the original ran `python tools/check.py` as a real child process with the real environment and real stages before the preflight, and was the only test that runs the script as an entry point; the replacement calls `checks.main([])` in-process with `inspect`, `Runner.run`, `subprocess.run` and `shutil.which` stubbed, so the "no traceback anywhere" assertion can no longer see lint, docs, Node or guard stage output, and `tests/test_h1_integration.py` also stubs `Runner.run`; (2) the original drove a real psycopg connection failure to `127.0.0.1:1`; the replacement stubs `psycopg.connect` to raise a synthetic `OperationalError(secret)`, so the real library failure shape is not exercised.
- Necessity: a rewrite of the subprocess form was needed (the real script now runs the guard first against `HEAD~1`, so the old end-to-end form cannot reach the preflight in this repository). The `psycopg.connect` stub was not needed. Probe: with `inspect`, `Runner.run`, `subprocess.run`, `shutil.which` stubbed but the real `psycopg.connect` against `postgresql://smi:SENTINEL_CHECK_PASSWORD@127.0.0.1:1/smi`, `tools.check.main([])` returned `1`, printed the unavailable message once, and neither the secret nor "Traceback" appeared (literal result: `1 1 False False`).
- This is a candidate for the product owner's explicit approval together with the other guard diagnostics; the guard's TEST_CHANGE/ASSERTION_CHANGE output is correct for it.

## Probes run with no defect (hostile-input classes covered)
- CI selection (`tools.h1.ci.select_base`): uppercase/short/non-string SHAs, `pull_request: null`, `base: []`, non-dict event, all-zero/absent/empty/41-char `before`, `default_branch` of `@{-1}`, `-x`, `a..b`, CJK, 100000 characters, `refs/heads/main`, `workflow_dispatch`, tag at default-branch tip (documented refusal), detached/missing origin ref - all refuse with `BaselineUnavailable` text or return the right commit. Only a `default_branch` containing NUL raises an unhandled `ValueError` (not reachable from a GitHub-validated event; not claimed).
- Diagnostic path escaping: C0/DEL/C1 (0x7f-0x9f), U+2028/2029, lone surrogate, quotes/backslashes, CJK, NBSP, BOM, bidi override all render as documented (bidi/ZW characters stay literal, which docs do not promise to escape).
- Approval-JSON depth: arrays and objects of depth 63/64 accepted, 65/66/100000 rejected as Invalid.
- Pytest summary grammar with warnings, reruns, subtests and xfail/xpass (pytest 9.1.1 live output `2 failed, 1 passed, 1 skipped, 1 xfailed, 1 xpassed, 1 warning, 1 subtests passed`) parses; subtests are not double-counted.
- Absent-name rebinding in new and existing files (`NEW`, imports, loop, with, walrus, star-unpack, class attributes), method/fixture additions to existing classes, additive `if __name__` code: all accepted as the C10 contract says.
- `check_test_integrity.py --ba HEAD`, `check.py --sta`, `--bogus`: exit 2 INPUT_INVALID (abbreviations rejected).
- Suppression comment variants: `# pragma: no cover`, `pragma:nocover`, `#type:ignore[x]`, trailing text before the pragma, `except` tuples with aliases, `except*` are detected. Not flagged and judged out of contract: `# pragma no cover`, `# PRAGMA: NO COVER`, `# noqa`, `# pyright: ignore`, `contextlib.suppress(Exception)`.
- Unicode: NFC/NFD and full-width differences in string literals are reported as assertion changes in both languages; identifier normalisation by Python's parser means NFC/NFD identifier renames are semantically identical and not reported.
- Quadratic cost in `differences` for very large new files (owners set rebuilt per binding) was not measured against a stated budget (decided H1-R1-C13 REJECT, no new evidence).
