# H1 review round 1 - lens L1 (spec intent) - hunter findings

Range: `git diff 4403f6c..eb4b625 -- . ':!.scratch'` (code at eb4b625; working tree non-.scratch content identical).
All probes ran in throwaway Git repositories under the session scratchpad (own `.git/h1-trust` is absent, so no approvals apply); the real trust store was never touched. Scratch repos deleted afterwards.
Helper used below: `guard --base HEAD` = `.venv/bin/python tools/check_test_integrity.py --repo <tmp repo> --base HEAD` (first output line `comparison base=...` omitted).

Findings: 5 (H1-R1-L1-1 MAJOR, -2 MAJOR, -3 MAJOR, -4 MINOR, -5 MINOR).

---

## H1-R1-L1-1 - Additive statements disable existing tests while the guard returns 0
- Class tags: spec-intent, behaviour-change, test-gap
- Severity: MAJOR (arguable BLOCKER: a failing suite turns green with append-only edits; AC2 sentence "Additive ordinary tests must not replace, shadow or disable existing tests or assertion bindings", constraint 6 "ordinary additions cannot replace existing tests or bindings")
- Location: `tools/h1/syntax.py:166-210` (`differences`: old units must only remain an ordered subsequence; bindings/tests duplicate checks see only top-level def/class/import/assign names and `test*` def names; `!api:` rebinding only for targets starting `pytest.`/`unittest.`/`builtins.`), `tools/h1/parser.mjs:78-95` (JS: no statement-level addition is ever flagged unless it is a suppression/assert rebinding).
- Expected: AC2 / Q05 / R55 / N3 ("newly added code rebinding a known existing assertion/test binding requires approval"): an addition that removes, replaces or turns off an existing test needs approval. The R55 fixtures test only a duplicate `def`, a re-import and a helper edit.
- Actual: statically visible additions that unbind or disable existing tests are not detected. The shipped guard exits 0 for every form below; each leaves an existing, failing or passing test uncollected/unrun.
- Reproduction 1 (Python, `del`, class-attribute disable, method replacement). Base `tests/test_a.py`:
  ```
  import pytest
  class TestA:
      def helper(self):
          return 1
      def test_x(self):
          assert self.helper() == 1
  def test_foo():
      assert 1 == 1
  ```
  Append `del test_foo` and `TestA.test_x = lambda self: None`:
  ```
  $ guard --base HEAD
  comparison base=cf6b3ec967bc... head=working-tree-and-index
  exit=0
  $ python -m pytest -q tests -v      # same tree
  collected 1 item
  tests/test_a.py .                                                        [100%]
  1 passed in 0.00s
  ```
  (2 tests existed; one is no longer collected and the other is a no-op.) Appending only `TestA.__test__ = False` also gives `exit=0` and `1 passed`. A second `def helper(self): return 2` inside the existing class (shadowing the fixture/helper) also gives `exit=0` (class-level names are not in `bindings`).
- Reproduction 2 (suite that must fail becomes green; append-only edits). Base: `tests/test_a.py` = `def test_a():\n    assert 1 == 2\n`; `tests/client/a.test.mjs` = node:test file with `assert.equal(1, 2)`. Append `\nimport os\nos._exit(0)\n` to the Python file and `\nprocess.exit(0);\n` to the mjs file:
  ```
  $ guard --base HEAD
  comparison base=0783f131... head=working-tree-and-index
  exit=0
  $ node --test tests/client/a.test.mjs | grep -E '^ℹ (tests|pass|fail)'
  ℹ tests 1
  ℹ pass 1
  ℹ fail 0
  $ python -m pytest -q -p no:cacheprovider tests ; echo rc=$?
  rc=0
  ```
  (both suites contain a false assertion that never runs; the Node file is counted as a passing "test".) Prepending `process.exit(0);` is also accepted.
- Instances of the class: Python `del <test name>`; `<test|Class>.__test__ = False`; attribute assignment replacing an existing test method (`TestA.test_x = ...`); class-level helper/fixture shadowing; process-terminating calls (`os._exit(0)`) at module level; Node top-level `process.exit(0)` (start or end of file). Not exhaustive of dynamic forms (Q03 excludes computed aliases), but none of the above needs alias computation.
- Why tests did not catch it: `tests/test_h1_guard.py` R55 rows cover duplicate def, re-import and helper edit only.

## H1-R1-L1-2 - pytest summary with warnings is "unparseable": valid green run impossible, counts lost on failure
- Class tags: spec-intent, edge-case-catalog (R87), behaviour-change, test-gap
- Severity: MAJOR
- Location: `tools/h1/evidence.py:81` (summary regex lists only passed|failed|errors?|skipped|xfailed|xpassed|deselected) and `:74-90` (`python_counts` returns `None` on any other token).
- Expected: R87 lists "warnings" among terminal-output cases that must be parsed ("Parse framed terminal summaries, ignore color for parsing only; supplemental counts per Q18"); AC9: completed counts are integers; "A failed child keeps its actual exit code and available counts". pytest's own final line is `N passed, M warnings in Xs`.
- Actual: any pytest run that emits one warning is classified `unparseable`; with child exit 0 the record is invalid (`RECORD_INVALID`), with child exit != 0 all Python counts are null.
- Reproduction (real pytest output, real parser):
  ```
  $ cat test_w.py
  import warnings
  def test_w():
      warnings.warn("x")
  $ python -m pytest -q --tb=short -p no:cacheprovider --maxfail=0 --continue-on-collection-errors | tail -1
  1 passed, 1 warning in 0.00s
  $ python -c "from tools.h1.evidence import python_counts; print(python_counts('1 passed, 1 warning in 0.00s'))"
  None
  $ python -c "...python_counts('1 failed, 4 passed, 1 warning in 0.12s')"
  None
  ```
  End-to-end through `outcomes()` with a complete framed log, child exit 0, Node 4/0 and the python stage output `1 passed, 1 warning in 0.00s`:
  ```
  ({'python': {'passed': None, ... 'deselected': None}, 'node': {'pass': 4, 'fail': 0, 'cancelled': 0}}, {'python': 'unparseable', 'node': 'completed'}, False)
  ```
  (third element = valid = False although the child exited 0 and everything passed.)
- Additional instances: other standard pytest summary tokens not matched: `warning`/`warnings`, `rerun` (plugin), `subtests passed`. The repo's current full run has no warnings (1432 passed), so the defect appears as soon as any dependency/test emits one.
- Why tests did not catch it: `tests/test_h1_record.py::test_python_summary_cases` and R87 cases never include a warnings summary.

## H1-R1-L1-3 - CI baseline expression is invalid for the first push of a branch
- Class tags: behaviour-change (existing caller), spec-intent
- Severity: MAJOR
- Location: `.github/workflows/checks.yml:45` (`SMI_CHECK_BASE: ${{ github.event.pull_request.base.sha || github.event.before }}`) with the `on: push:` trigger (lines 3-5, unchanged), plus guard rule Q12 (`present-but-empty` or unresolvable base is `INPUT_INVALID`).
- Expected: Q11 "CI must ... provide a valid explicit baseline where needed"; H1 requirement 2; no behaviour change to existing CI runs. Previously every push run executed the checks.
- Actual: for a `push` event creating a new branch, GitHub sets `github.event.before` to forty zeros (documented GitHub behaviour; external premise, not reproducible locally). A force-push whose old tip is not in the fetched history also yields an unresolvable `before`. The guard then refuses; empty `SMI_CHECK_BASE` (manual/other events) is refused too and does not fall back to `HEAD~1`, so CI fails with exit 2 before any other stage.
- Reproduction of the guard side (literal):
  ```
  $ SMI_CHECK_BASE=0000000000000000000000000000000000000000 guard
  comparison base=unresolved head=working-tree-and-index
  "<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
  exit=2
  $ SMI_CHECK_BASE= guard
  "<base>":1: INPUT_INVALID: ...
  exit=2
  ```
- Note: the same diagnostic text ("request exact product-owner approval") is printed for INPUT_INVALID, which gives no remediation for an unresolvable base.

## H1-R1-L1-4 - An invalid attempt for a different execution identity blocks default reuse of a valid record for the same SHA
- Class tags: spec-intent, behaviour-change
- Severity: MINOR
- Location: `tools/h1/recording.py:149-156` (`_latest` validates `same_sha[-1]`, the last attempt of any identity for that SHA, before matching the requested identity; `_validate` raises for any `valid == false`).
- Expected: Q19 "Reuse the latest completed attempt for the full execution identity"; R56 "changed valid execution identity requires its own check ... Historical record unchanged".
- Actual: after a valid green record for identity A (SHA S, base b1), one invalid attempt for the same SHA under identity B (base b2, e.g. interrupted or missing summary) makes the default request for identity A raise (`Invalid`, surfaced by `check_record.py` as `RECORD_INVALID`, exit 2) with zero children launched; only an explicit `--rerun` (full suite) restores it.
- Reproduction (controlled child via `tests/h1_support.py`, synthetic repo; child prints `not a summary` only for base b2):
  ```
  A (base=HEAD~1) first  : (0, 'RECORDED')
  A default again        : (0, 'REUSED')
  B (base=HEAD~2) invalid: (2, 'RECORD_INVALID')
  A default after B      : Invalid children launched: 0
  ```
  Expected last line: `(0, 'REUSED')`.

## H1-R1-L1-5 - Some added skip forms are not recognised (Python `skipTest`, Node subtest `{skip:true}`)
- Class tags: spec-intent, test-gap
- Severity: MINOR
- Location: `tools/h1/syntax.py:105-110` (recognised names `skip, skipif, xfail, importorskip, skipIf, skipUnless, SkipTest, expectedFailure`, and only with `pytest.`/`unittest.` prefixes), `tools/h1/parser.mjs:83-94` (option check only for calls whose name resolves to `test.*`; the subtest call `t.test(...)` resolves to `t.test`, not `test.*`).
- Expected: AC3 "Added executable `skip` ... Node test skip calls/options are included"; N4 "skip/todo/only option properties".
- Actual and reproduction (each is an added test, base otherwise unchanged):
  ```
  # Python, new test in a unittest.TestCase subclass:  self.skipTest("x")
  exit=0
  # Node, new test:  test('two', async (t) => { await t.test('sub', {skip: true}, () => { assert.equal(1, 2); }); });
  exit=0
  ```
  (Same-shaped `test.skip(...)`, `{skip:true}` on a top-level `test`, `t.skip()`, `pytest.skip(...)`, `@unittest.skip` are all flagged `SUPPRESSION_ADDED`.)

---

## Probes run that produced no finding (for coverage)
- Python additions: `request.node.add_marker(pytest.mark.skip)`, `from pytest import skip as s; s()`, `raise pytest.skip.Exception`, `pytest.param(..., marks=pytest.mark.xfail)`, `except BaseException`, `except* Exception`: all `SUPPRESSION_ADDED`/`BROAD_EXCEPT_ADDED`, exit 1.
- Node additions: `test.skip/todo/only`, `{skip:true}`, `{skip:'why'}`, `{todo:true}`, `t.skip()`, `t.todo()`, `describe.skip`, `it.skip`, namespace/default/`as` aliases, options object via variable, `{skip: process.env.CI}`: all `SUPPRESSION_ADDED`, exit 1; `{skip:false}` accepted as specified.
- Node weakening: `assert.equal`->`assert.ok`, assertion deletion, `assert.throws` deletion, test rename, `t.assert.*` edit: exit 1 (`t.assert.*` reports `TEST_CHANGE`, not `ASSERTION_CHANGE`, still failing).
- Python line numbers for removed assertions after CRLF, lone CR, form feed and U+2028 inside a string: base-file line 5 reported as expected.
- All 71 tracked Python/Node files under `tests/` parse (no INPUT_INVALID on existing sources).
- Changes to `tests/test_repository_checks.py`: all four original assertions (`returncode==1`, message once, no `Traceback`, secret absent) are retained; the seam stubs the preflight as permitted by N9. Not a finding.
- `tools/check.py` ordering/behaviour (guard first, `--static` retains guard, `--maxfail=0 --continue-on-collection-errors`), docs/AGENTS text vs code (limits, rule IDs, base precedence, schema, module mode for `.js`), `tools/h1/CLAUDE.md` relative symlink: consistent.
