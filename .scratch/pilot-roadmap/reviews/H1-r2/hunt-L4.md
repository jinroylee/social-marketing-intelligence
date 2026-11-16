# H1 round 2 - hunter L4 (contracts and drift) findings

Review head 4b9fcdf (correction diff eb4b625..4b9fcdf, accepted classes across 4403f6c..4b9fcdf).
Probe method: synthetic git repos in a scratch directory; `tools.h1.guard.inspect(repo, base)` and `tools.h1.ci.select_base`
imported from the review head (read-only, PYTHONDONTWRITEBYTECODE=1). Nothing in the repository, trust store or database was touched.
Cross-module code-list check (rule IDs ASSERTION_CHANGE .. INPUT_INVALID, DIRTY_TREE, RECORD_INVALID, CHECK_FAILED, stage states,
schema versions): every emitter in tools/h1 and tools/check*.py is listed in docs/development.md and tools/AGENTS.md; no drift found.

## H1-R2-L4-1  [spec-intent / behaviour-change, C1 class]  MAJOR
Module-level `__test__ = False` added to an existing test file disables every test in that file and the guard exits 0.
- Expected: AC2 / accepted H1-R1-C1 - additive statements must not replace, shadow or disable existing tests. The correction
  handles `__test__` only for class bodies (tools/h1/syntax.py:133, `if node.id == '__test__' and scope`) and function/class
  attribute writes (`test_case.__test__=False`, `TestA.__test__=False` in tests/test_h1_corrections.py:179); the module scope
  was left out. docs/development.md:215 claims static module/class binding writes are covered.
- Actual (guard): exit 0, no violations for `__test__ = False`, `__test__: bool = False`, and `__test__, y = False, 1`
  appended to a file with two existing tests. Control: the same assignment inside an existing class is TEST_CHANGE.
- Actual (pytest, proves the effect): a file `def test_a(): assert 1 == 2` + `__test__ = False` beside a failing `test_b.py`
  gives `1 failed in 0.02s` (only test_b collected); test_a is silently not collected.
- Reproduction (probe /private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/04ac1723-8102-4e2c-8fdd-370b291f7d1c/scratchpad/probe/p6.py):
  ```
  module __test__ = False (appended) -> 0 []
  module __test__: bool = False -> 0 []
  module __test__ via tuple -> 0 []
  existing-class `__test__ = False` (p4.py) -> 1 [('tests/test_a.py', 2, 'TEST_CHANGE')]
  ```
- Instances of the class: module-level `__test__` only (function/class-attribute and class-body forms are caught).

## H1-R2-L4-2  [spec-intent, C7 class: unrecognised skip forms]  MINOR
The C7 correction recognises `self.skipTest` only in classes whose base resolves (by in-file name chain) to `unittest.TestCase`
(tools/h1/syntax.py:66-69, 151-152). Other ordinary forms of an added skip still exit 0 (spec Requirement 1b: "adds skip ...").
- Expected: added skip forms yield SUPPRESSION_ADDED (AC3, H1-R1-C7).
- Actual probes (new test file added beside an unrelated baseline test):
  ```
  unittest star skip                  from unittest import *; @skip("x")                    -> 0 []
  unittest star TestCase skipTest     from unittest import *; class T(TestCase): self.skipTest -> 0 []
  unittest.case.TestCase              class T(unittest.case.TestCase): self.skipTest("x")   -> 0 []
  IsolatedAsyncioTestCase             class T(unittest.IsolatedAsyncioTestCase): self.skipTest -> 0 []
  mixin in same file                  class M: self.skipTest(..); class T(M, unittest.TestCase) -> 0 []
  ```
  Controls that are caught: `class T(unittest.TestCase)`, `from unittest import TestCase as TC; class T(TC)` (SUPPRESSION_ADDED),
  `from pytest import *; skip()`, `raise SkipTest`.
- Node instance: `const {skip} = test; skip('x', ()=>{})` -> 0 [] (destructured alias; `it.skip`, `test.skip`, `t.skip()`,
  `{skip:true}`, namespace-import and `const t2 = test` aliases are caught). Computed `test['skip']` and `await import('node:test')`
  are dynamic and outside the documented static-alias scope, so not claimed.
- Severity MINOR: the repository itself uses neither unittest nor Node destructuring of node:test, so no current caller is affected.

## H1-R2-L4-3  [behaviour-change, existing callers / CI]  MINOR
`python -m tools.h1.ci` refuses (exit 2, step fails) for pushes that have no distinct fork, so CI now fails on events that passed
before H1 (workflow triggers on every `push`, including tags).
- Expected: before H1 the workflow ran `check.py` on any push; Q11/C3 asked CI to supply a valid comparison "where needed".
  docs/development.md:19 documents the refusal, so this is a documented design choice, but it changes behaviour for existing
  callers (tag pushes, new branches without their own commits, first push of the default branch).
- Reproduction (synthetic origin + clone, main at HEAD == origin/main; /...scratchpad/probe/ci1.py):
  ```
  tag push at main tip      -> REFUSED: No distinct fork comparison commit is available; provide the intended event history.
  new branch no new commits -> REFUSED: (same)
  absent before key         -> REFUSED: (same)
  ```
  tools/h1/ci.py:64 (`if fork == candidate: raise BaselineUnavailable`).
- Note: an empty comparison window would be a vacuously clean guard run; the refusal turns it into a red CI job.

## H1-R2-L4-4  [behaviour-change, false positives on ordinary additions]  MINOR
The new "executed statements" binding rules flag ordinary additive code the docs and R94/R95 describe as allowed.
- (a) New file with the standard runner idiom: `import sys; import pytest; def test_n(): ...; if __name__ == "__main__": sys.exit(pytest.main([__file__]))`
  -> `1 [('tests/test_new.py', 8, 'TEST_CHANGE')]`. docs/development.md:215 says only "direct module-level process exits" are guarded;
  this exit is conditional and never runs under pytest. Cause: tools/h1/syntax.py `executed()` descends into `if`, then
  `!terminate:sys.exit` (syntax.py:140) is counted against an empty baseline (syntax.py:269).
- (b) Existing file that already has `import os`, adding `os.environ['X']='1'` at module level -> `1 [('tests/test_a.py', 6, 'TEST_CHANGE')]`
  (`!write:os.environ` with owner `os` from the baseline import). docs/development.md:215 lists "class/fixture member writes", not
  writes through an imported module name. In a NEW file the same statement is clean (exit 0), so the result depends on the baseline.
- (c) Existing file with `import os`, adding a second `import os` -> TEST_CHANGE at lines 1 and 6 (the baseline line is reported). This
  is consistent with "rebinding a baseline name", listed for completeness only.
- Severity MINOR (conservative false positive requiring approval, no weakened test).

## Question from the handoff: tests/test_repository_checks.py (TEST_CHANGE lines 4,5,6,13; ASSERTION_CHANGE 20-23)
Decision: the changes do NOT weaken the assertions; they narrow integration realism. No finding raised.
- Lines 4-6 are the removed `import os/subprocess/sys`; they are unused after the rewrite. Line 13 is the rewritten test body/signature.
- Lines 20-23: all four original predicates remain with equal strength over the same observed channels: exit code == 1 (`result.returncode`
  -> `code`), exactly one "Test PostgreSQL is unavailable" in stderr (`result.stderr` -> `result.err`), no "Traceback", secret absent. The
  guard flags them because the dumped AST of the operands changed, not because a check was dropped. Test name unchanged.
- Coverage reduced: the old test ran the real `python tools/check.py` subprocess (script-mode entry, real ruff/docs/Node stages, real psycopg
  failure). The new test calls `checks.main([])` in-process with `inspect`, `Runner.run`, `subprocess.run`, `shutil.which` and `psycopg.connect`
  stubbed (the secret is now injected as the exception text, which is a stronger leak check than libpq's real message). It still fails if
  pytest were started after a failed preflight (stubbed `Runner.run` would return 0 and break `code == 1`) or if the message printed twice.
  Rationale for the rewrite is consistent with the accepted C4 (inherited SMI_CHECK_BASE makes the real subprocess run hit the guard first).
  The change still needs the exact human approval the guard demands; no semantic regression found.

## Probes that found nothing (for the record)
- docs/development.md, README.md, docs/user-guide.md, tools/AGENTS.md, tools/h1/AGENTS.md versus code: bases precedence (--base, SMI_CHECK_BASE,
  HEAD~1), `Nested invocations retain the resolved baseline` (check.py:58 exports it), pytest options `--maxfail=0 --continue-on-collection-errors`
  (check.py last stage), CI selector behaviours (ci.py), flagged-index handling (git_inputs.flagged_paths, recording.clean), limits 8 MiB/32 MiB/depth 64
  (strict_json probe: 64 nested arrays/objects ok, 65 INPUT_INVALID, empty-array tail now consistent), Acorn 8.15.0 in tools/package.json and lock,
  tools/h1/CLAUDE.md and tools/CLAUDE.md are symlinks to the same AGENTS.md blob.
- Rule/emitter registry (grep of rule literals in tools/): no emitter or consumer lists a code the others do not know.
- Guard control probes: duplicate test, API rebinding, class/function attribute writes, `del`, reorder, removal of units behave per R94-R96.
- Node suppression probes: `{skip:true}`, shorthand, string key, `skip: expr`, `t.skip()`, nested `t.test` with skip, describe/it/namespace aliases,
  `.only`, module `process.exit` (TEST_CHANGE) all flagged; `{skip:false}` and plain `t.test` clean.
- Violation.render: DEL/C1 (incl. U+009B) now escaped; INPUT_INVALID remediation text differs from other rules, no consumer depends on the text.
