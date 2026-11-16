# H1 review round 1 — merged candidates

Review head `eb4b625`, baseline `4403f6c`, range `git diff 4403f6c..eb4b625 -- . ':!.scratch'`. Decided list (`H1-decided.md`) is empty, so nothing was dropped on that ground.
Merged from `hunt-L1.md` .. `hunt-L4.md` (hunter finding IDs `H1-R1-L<n>-<k>` given per candidate). NO votes in this file.

Baseline check (all candidates): at `4403f6c` there is no `tools/h1/`, `tools/check_record.py`, `tools/check_test_integrity.py`, `tools/package.json`; `tools/check.py` has no guard, no `SMI_CHECK_BASE` (`git grep SMI_CHECK_BASE 4403f6c -- . ':!.scratch'` is empty) and runs pytest with `--maxfail=1`; the baseline workflow has no base variable. So every defect below lives in code or docs introduced by H1; **PRE-EXISTING count = 0**. Per-candidate notes say what was compared.

Summary table

| ID | Tag | Proposed severity | Lenses | PRE-EXISTING |
|---|---|---|---|---|
| C1 | spec-intent / behaviour-change / test-gap | MAJOR | L1-1, L2-1 | no |
| C2 | spec-intent / registry-drift / test-gap | MAJOR | L1-2, L2-2, L3-2, L4-1 | no |
| C3 | behaviour-change / registry-drift | MAJOR | L1-3, L2-4, L3-3, L4-2 | no |
| C4 | behaviour-change / composition-order | BLOCKER | L3-1 | no |
| C5 | hostile-input | MAJOR | L2-3 | no |
| C6 | spec-intent / behaviour-change | MINOR | L1-4 | no |
| C7 | spec-intent / test-gap | MINOR | L1-5, L2-8 | no |
| C8 | doc-drift | MINOR | L3-4, L4-3 | no |
| C9 | doc-drift | MINOR | L4-4 | no |
| C10 | behaviour-change | MINOR | L3-5 | no |
| C11 | text-matching / hostile-input | MINOR | L2-5 | no |
| C12 | hostile-input / boundary | MINOR | L2-6 | no |
| C13 | hostile-input / large input | MINOR | L2-7 | no |
| C14 | spec-intent / diagnostics | MINOR | L2-9 | no |

Counts: BLOCKER 1 (C4), MAJOR 4 (C1, C2, C3, C5), MINOR 9 (C6–C14). 14 candidates, 0 PRE-EXISTING.

---

## C1 — Additive statements replace, shadow or disable existing tests while the guard exits 0
- Lenses: L1 (H1-R1-L1-1), L2 (H1-R1-L2-1). Tag: spec-intent, behaviour-change, test-gap. Proposed severity: MAJOR.
- Location: `tools/h1/syntax.py:112-118` (`bindings`: top-level Def/Class/Import/Assign/AnnAssign only), `tools/h1/syntax.py:166-210` (`differences`), `tools/h1/parser.mjs:78-103` (JS bindings top-level declarations only; only `assert*`/`test*` member assignments are `!api:`).
- Expected: AC2 "Additive ordinary tests must not replace, shadow or disable existing tests or assertion bindings"; N3 "newly added code rebinding a known existing assertion/test binding requires approval"; R55 (duplicate test name that replaces an existing test -> exit 1 TEST_CHANGE); constraints 6 (`H1-constraints.md`: ordinary additions cannot replace existing tests or bindings); docs/development.md "Duplicate/rebound existing test/assertion bindings ... require review".
- Actual: a rebinding is detected only in the exact top-level statement spellings. Append-only edits that delete, un-collect, no-op or replace existing tests/helpers, or terminate the process, give guard exit 0, and the weakened suite passes where the base fails.
- PRE-EXISTING: no (guard is new code; baseline has no guard).
- Reproduction A (hunter L1), Python base `tests/test_a.py`:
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
  (`guard --base HEAD` = `python tools/check_test_integrity.py --repo <tmp repo> --base HEAD`.) Appending only `TestA.__test__ = False` also gives `exit=0` and `1 passed`. A second `def helper(self): return 2` inside the existing class also gives `exit=0`.
- Reproduction B (hunter L1; a failing suite turns green, append-only): base `tests/test_a.py` = `def test_a():\n    assert 1 == 2\n`; `tests/client/a.test.mjs` = node:test file with `assert.equal(1, 2)`. Append `\nimport os\nos._exit(0)\n` to the Python file and `\nprocess.exit(0);\n` to the mjs file:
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
  Prepending `process.exit(0);` is also accepted.
- Reproduction C (hunter L2): base
  ```
  def helper():
      return 1

  def test_a():
      assert helper() == 5          # fails at base

  class TestX:
      def expected(self):
          return 5
      def test_c(self):
          assert self.expected() == 6   # fails at base
  ```
  appended (all additive):
  ```
  if True:
      def helper():
          return 5
      class TestX(TestX):
          def expected(self):
              return 6
  ```
  ```
  guard (base..HEAD): comparison base=ac84078... head=c478771... ; guard exit=0
  pytest base:      FAILED tests/test_a.py::test_a - assert 1 == 5 ; FAILED tests/test_a.py::TestX::test_c - assert 5 == 6 ; 2 failed in 0.01s
  pytest candidate: .. [100%]  2 passed in 0.00s
  ```
- All instances (each a separate candidate = base + appended text; guard exit 0 in all):
  Python: `del <test>`; `<test|Class>.__test__ = False`; `TestA.test_x = lambda ...`; class-level helper/fixture shadowing (`def helper` inside the existing class); `if True:\n    def helper(): return 5`; `if True:\n    test_a = lambda: None`; `try:\n    from os import getcwd as test_a\nexcept ImportError:\n    pass`; `for test_a in [lambda: None]:\n    pass`; `with contextlib.nullcontext(lambda: 5) as helper:\n    pass`; `(helper := lambda: 5)`; `    def expected(self): return 6` appended inside existing `class TestX`; `    test_c = lambda self: None` inside `class TestX`; module-level `os._exit(0)`.
  Controls that are flagged (exit 1 TEST_CHANGE): top-level `def helper(): return 5`; top-level `test_a = lambda: None`.
  Node: `helper = () => 5;` appended after `function helper() { return 1; }` (base `tests/client/a.test.mjs`: `test('a', () => { assert.equal(helper(), 5); })`): guard exit 0, `node` base `ℹ pass 0 / ℹ fail 1`, candidate `ℹ pass 1 / ℹ fail 0`; `{ helper = () => 5; }` (block); `cfg.n = 5;` on an existing fixture object; `Object.assign(assert, {equal: () => {}})` (dynamic; listed for completeness); top-level `process.exit(0);` at start or end. (Direct `assert.equal = ...` and `a2 = assert; a2.equal = ...` are caught as TEST_CHANGE.)
- Note from hunters: tests did not catch it because `tests/test_h1_guard.py` R55 rows cover only a duplicate `def`, a re-import and a helper edit.

## C2 — pytest summary containing warnings (and `rerun`, `subtests passed`) is `unparseable`; a green run can never be a valid record
- Lenses: L1 (H1-R1-L1-2), L2 (H1-R1-L2-2), L3 (H1-R1-L3-2), L4 (H1-R1-L4-1). Tag: spec-intent, registry-drift, test-gap. Proposed severity: MAJOR.
- Location: `tools/h1/evidence.py:74-93` (`python_counts`; word list at line 81 `passed|failed|errors?|skipped|xfailed|xpassed|deselected`; returns `None` for any other token), consumed through `outcomes()` and `tools/h1/recording.py:245`.
- Expected: contract R87 / G28 ("Terminal output includes xpassed/deselected/cancelled, warnings, no tests, ANSI colors or nested fake summary text. Expected: Parse framed terminal summaries, ignore color for parsing only; supplemental counts per Q18"); AC9 / R43 ("A failed child keeps its actual exit code and available counts"; completed counts are integers).
- Actual: real pytest prints `N passed, M warnings in Xs`; `python_counts` returns `None`, Python stage state `unparseable`, all seven counts null, `valid=False`; `record()` returns `2 RECORD_INVALID` for an exit-0 green run. For a failing run with warnings the counts are lost although the record is "valid". No test mentions warnings (`git grep -i warning eb4b625 -- tests/test_h1_record.py tests/h1_support.py` is empty).
- PRE-EXISTING: no (no parser or recorder at baseline). The H1-evidence run (`1432 passed in 986.09s`) emitted no warnings, so the head's own run does not trigger it.
- Reproduction (hunters L1/L2/L3/L4, literal):
  ```
  $ cat test_w.py     # def test_a(): warnings.warn("careful", DeprecationWarning); assert True
  $ .venv/bin/python -m pytest -q --tb=short --maxfail=0 --continue-on-collection-errors -p no:cacheprovider 2>&1 | tail -2
  -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
  1 passed, 1 warning in 0.00s

  $ python -c 'from tools.h1.evidence import python_counts; ...'
  '1432 passed in 986.09s (0:16:26)' {'passed': 1432, 'failed': 0, 'errors': 0, 'skipped': 0, 'xfailed': 0, 'xpassed': 0, 'deselected': 0}
  '1432 passed, 2 warnings in 986.09s (0:16:26)' None
  '3 failed, 1429 passed, 1 warning in 5.0s' None
  '4 passed, 2 subtests passed in 1.0s' None
  '======= 2 passed, 1 skipped, 3 warnings in 0.5s =======' None
  '3 passed, 1 rerun in 1s' None

  $ (tools.h1.evidence.outcomes over a synthetic framed log with all seven stages, child exit 0)
  '1432 passed in 986.09s (0:16:26)\n' -> {'python': 'completed', 'node': 'completed'} valid= True 1432
  '1432 passed, 1 warning in 986.09s (0:16:26)\n' -> {'python': 'unparseable', 'node': 'completed'} valid= False None
  ```
  Literal `outcomes()` result (hunter L1/L4, python tail `1 passed, 1 warning in 0.00s`, child exit 0, Node 4/0): `({'python': {'passed': None, ... 'deselected': None}, 'node': {'pass': 4, 'fail': 0, 'cancelled': 0}}, {'python': 'unparseable', 'node': 'completed'}, False)`. With tail `1 failed, 4 passed, 3 warnings in 1.00s` and exit 1: counts all None, state `unparseable`, valid True.
- All instances: tokens `warning`, `warnings`, `rerun` (plugin), `N subtests passed` (pytest 9), in any combination with other terms; `python_counts` is the only Python parser.

## C3 — CI passes `github.event.before` as the guard base; first push of a branch (all-zero SHA) or empty value fails with INPUT_INVALID
- Lenses: L1 (H1-R1-L1-3), L2 (H1-R1-L2-4), L3 (H1-R1-L3-3), L4 (H1-R1-L4-2). Tag: behaviour-change, registry-drift. Proposed severity: MAJOR.
- Location: `.github/workflows/checks.yml:45` (`SMI_CHECK_BASE: ${{ github.event.pull_request.base.sha || github.event.before }}`; trigger `on: push:` unchanged for every branch, plus `pull_request`), consumer `tools/h1/git_inputs.py:56-58` (`resolve_base` / `commit`), remediation constant `tools/h1/common.py:11`.
- Expected: contract Q11 ("CI must fetch the comparison history and provide a valid explicit baseline where needed"), Q12 (present-but-empty base invalid), AC1 (invalid bases exit 2), R76; docs/development.md "CI fetches history and supplies its event baseline". Before H1, every push ran the checks with no base dependency.
- Actual: GitHub documents `github.event.before` as forty zeros for a push that creates a branch or tag (external premise; not reproducible locally and no hunter ran Actions); a force-push whose old tip is absent from the fetched history is also unresolvable. The guard returns exit 2 INPUT_INVALID with no fallback (by Q11/Q12), so the CI job fails before any other stage. Related: the single remediation string printed for INPUT_INVALID/APPROVAL_INVALID is "Restore the change or request exact product-owner approval; agents cannot grant it.", which cannot fix a bad baseline (AC6 asks for a remediation per violation).
- PRE-EXISTING: no (baseline workflow has no base variable; baseline CI ran `tools/check.py` for every push).
- Reproduction (guard side, literal; hunters L1–L4):
  ```
  $ SMI_CHECK_BASE=0000000000000000000000000000000000000000 uv run --locked python tools/check_test_integrity.py --head eb4b625
  comparison base=unresolved head=unresolved-head
  "<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
  exit=2
  $ SMI_CHECK_BASE= uv run --locked python tools/check_test_integrity.py
  comparison base=unresolved head=working-tree-and-index
  "<base>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
  exit=2
  $ tools/check_test_integrity.py --repo <synthetic>      # default HEAD~1, two commits
  comparison base=64b0c229e6675d8f5cf0aa9e4459116581e6ea77 head=working-tree-and-index
  exit=0
  ```
- All instances: new-branch push, tag push, force-push with unfetched `before`, any event where neither `pull_request.base.sha` nor `before` is non-empty.

## C4 — `tools/check.py`, the recorder and CI export `SMI_CHECK_BASE` into the pytest stage; 23 new H1 tests then fail
- Lens: L3 (H1-R1-L3-1). Tag: behaviour-change, composition-order. Proposed severity: BLOCKER.
- Location: `tools/check.py:58` (`os.environ['SMI_CHECK_BASE'] = result.base`), `tools/h1/events.py:31` (`Popen(command, cwd=cwd, ...)` inherits the environment), `tools/h1/recording.py:205` (`env['SMI_CHECK_BASE'] = selected`), `.github/workflows/checks.yml:45` (CI exports it for the whole step); failing tests `tests/test_h1_record.py` (22) and `tests/test_h1_integration.py::test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset`, which call `record(repo.path, launch=...)` without `base`, so `resolve_base` (`tools/h1/git_inputs.py:56`) resolves `SMI_CHECK_BASE` inside a synthetic repository that does not contain the host SHA.
- Expected: AC6/AC9/R38 and docs/development.md ("Nested shared-check invocations retain the resolved baseline"; the python stage runs every collectable test): the guarded shared check, the recorded full run and CI complete the pytest stage green when the tree is approved and healthy. The 1432-pass evidence in `H1-evidence` came from pytest run directly (variable unset); the interim recorder stopped at the guard, so no run through the real entry point has executed the new tests with the variable that entry point itself sets.
- Actual: with the variable set to a real commit SHA of this repository, the H1 tests fail with `tools.h1.common.Invalid` from `resolve_base`; a green `tools/check.py` / `tools/check_record.py` run is not achievable even after product-owner approval (recorded run ends CHECK_FAILED with python failures; CI fails).
- PRE-EXISTING: no (`SMI_CHECK_BASE` and the tests are introduced by H1).
- Reproduction (literal, hunter L3):
  ```
  $ B=$(git rev-parse 4403f6c)    # 4403f6cf6310de88da5a727e5bdeee3afec0cfc2
  $ SMI_CHECK_BASE=$B .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py tests/test_h1_integration.py
  FAILED tests/test_h1_record.py::test_R18_R22_R43_record_fields_hash_and_label
  FAILED tests/test_h1_record.py::test_R43_R82_failed_child_counts_and_exit
  FAILED tests/test_h1_record.py::test_R46_R34_guard_failure_not_run_and_unknown_diagnostic
  FAILED tests/test_h1_record.py::test_R48_R92_changed_source_and_R56_trust
  FAILED tests/test_h1_record.py::test_R50_R58_R90_latest_failure_reuse_and_concurrency
  FAILED tests/test_h1_record.py::test_R93_environment_overrides_are_not_forwarded
  FAILED tests/test_h1_record.py::test_R58_interrupted_recorder_releases_lock
  FAILED tests/test_h1_integration.py::test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset
  (+15 more in the same two files)
  23 failed, 9 passed in 9.84s

  $ env -u SMI_CHECK_BASE .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py
  29 passed in 9.13s

  $ SMI_CHECK_BASE=$B .venv/bin/python -m pytest -q --tb=short -p no:cacheprovider tests/test_h1_record.py::test_R93_environment_overrides_are_not_forwarded
  tests/test_h1_record.py:250: in test_R93_environment_overrides_are_not_forwarded
      code,_,path=record(repo.path,launch=launched())
  tools/h1/recording.py:177: in record
      selected = resolve_base(repo, base)
  tools/h1/git_inputs.py:58: in resolve_base
      return commit(repo, selected)
  E   tools.h1.common.Invalid
  1 failed in 0.35s
  ```
- All instances: every `tests/test_h1_record.py` test calling `record(...)` without an explicit base (22 fail; 37 call sites; the 7 passing ones do not resolve a default base), plus `tests/test_h1_integration.py:56`. `tests/test_h1_guard.py` and `tests/test_repository_checks.py` are not affected (they set or delete the variable).

## C5 — `git update-index --assume-unchanged` / `--skip-worktree` hide a weakened test from the guard and from the recorder's clean check
- Lens: L2 (H1-R1-L2-3). Tag: hostile-input. Proposed severity: MAJOR.
- Location: `tools/h1/git_inputs.py:62-79` (working view from `git diff --name-only` + `ls-files --others`; flagged paths are listed by neither), `tools/h1/recording.py:37-52` (`clean()` uses `git status --porcelain`, which also omits them).
- Expected: AC1 "Without `--head`, comparison includes staged and unstaged changes"; R68; AC7 "refuses staged or unstaged tracked changes"; constraint 8 "Record only clean committed inputs".
- Actual: after `git update-index --assume-unchanged tests/test_a.py` (or `--skip-worktree`) a weakened `assert 1 == 5` -> `assert 1` is invisible: the guard exits 0 with no violations and `clean()` returns True, so the recorder would record the modified file as the committed SHA.
- PRE-EXISTING: no (guard and recorder are new; no `clean()` at baseline).
- Reproduction (literal, hunter L2):
  ```
  d=$(mktemp -d); cd $d; git init -q -b main; mkdir tests
  printf 'def test_a():\n    assert 1 == 5\n' > tests/test_a.py; git add -A; git commit -qm base
  printf 'def test_a():\n    assert 1\n' > tests/test_a.py
  python3 -I $REAL/tools/check_test_integrity.py --repo $d --base <base>      # plain
  git update-index --assume-unchanged tests/test_a.py
  python3 -I $REAL/tools/check_test_integrity.py --repo $d --base <base>      # flagged

  --- plain weakened working tree
  comparison base=42a73d1ea23b00c3686706bb58945535a93afc26 head=working-tree-and-index
  "tests/test_a.py":1: TEST_CHANGE
  "tests/test_a.py":2: ASSERTION_CHANGE
  --- assume-unchanged weakened
  comparison base=42a73d1ea23b00c3686706bb58945535a93afc26 head=working-tree-and-index
  exit=0
  git status --porcelain | wc -l  ->  0
  --- skip-worktree weakened          (after --no-assume-unchanged; --skip-worktree)
  comparison base=42a73d1ea23b00c3686706bb58945535a93afc26 head=working-tree-and-index
  exit=0

  # recorder cleanliness
  clean (plain modified): False
  clean (assume-unchanged modified): True
  file content on disk: def test_a():\n    assert 1
  ```
  (`$REAL` = repository root; remediation text trimmed from output lines.)
- All instances: guard working-tree view, recorder `clean()`; both flags. (`git ls-files -v` would expose flagged paths.)

## C6 — An invalid attempt for a different execution identity at the same SHA blocks default reuse of a valid record
- Lens: L1 (H1-R1-L1-4). Tag: spec-intent, behaviour-change. Proposed severity: MINOR.
- Location: `tools/h1/recording.py:149-156` (`_latest` validates `same_sha[-1]`, the last attempt of any identity for that SHA, before matching the requested identity; `_validate` raises on any `valid == false`).
- Expected: Q19 "Reuse the latest completed attempt for the full execution identity"; R56 "changed valid execution identity requires its own check ... Historical record unchanged".
- Actual: after a valid green record for identity A (SHA S, base b1), one invalid attempt for the same SHA under identity B (base b2) makes the default request for identity A raise (`Invalid`, surfaced as `RECORD_INVALID` exit 2) with zero children launched; only `--rerun` (full suite) restores it.
- PRE-EXISTING: no (recorder is new).
- Reproduction (literal; controlled child via `tests/h1_support.py`, synthetic repo; child prints `not a summary` only for base b2):
  ```
  A (base=HEAD~1) first  : (0, 'RECORDED')
  A default again        : (0, 'REUSED')
  B (base=HEAD~2) invalid: (2, 'RECORD_INVALID')
  A default after B      : Invalid children launched: 0
  ```
  Expected last line: `(0, 'REUSED')`.

## C7 — Some added skip/suppression forms are not recognised (Python `self.skipTest`, Node subtest `{skip: true}`, `from pytest import *` then `skip(...)`)
- Lenses: L1 (H1-R1-L1-5), L2 (H1-R1-L2-8). Tag: spec-intent, test-gap. Proposed severity: MINOR.
- Location: `tools/h1/syntax.py:36-44` (aliases resolved only for named imports; `*` not expanded), `tools/h1/syntax.py:95-110` (recognised names `skip, skipif, xfail, importorskip, skipIf, skipUnless, SkipTest, expectedFailure`, only with `pytest.`/`unittest.` prefixes), `tools/h1/parser.mjs:83-94` (option check only for calls whose name resolves to `test.*`; subtest `t.test(...)` resolves to `t.test`).
- Expected: AC3 "Added executable `skip` ... Node test skip calls/options are included"; N4 "skip/todo/only option properties"; R28 / R63; Q03/N4 "statically resolvable import ... aliases" (a star import of a known module is statically resolvable).
- Actual (each is an added test, base otherwise unchanged; guard exit 0):
  ```
  # Python, new test in a unittest.TestCase subclass:  self.skipTest("x")
  exit=0
  # Node, new test:  test('two', async (t) => { await t.test('sub', {skip: true}, () => { assert.equal(1, 2); }); });
  exit=0
  # base: import pytest\n\ndef test_a(): assert 1 == 1 ; candidate adds: from pytest import *\ndef test_b():\n    skip('x')
  --- star-import-skip: exit 0
  ```
  Same-shaped `test.skip(...)`, `{skip:true}` on a top-level `test`, `t.skip()`, `pytest.skip(...)`, `@unittest.skip`, `from pytest import skip as s; s('x')`, `from pytest import mark; @mark.skip`, `import pytest as p` are all flagged `SUPPRESSION_ADDED` (exit 1).
- PRE-EXISTING: no.
- All instances: `self.skipTest(...)`; Node `t.test('sub', {skip:true}, ...)`; `from pytest import *` + `skip(...)`. (Hunter L2 also noted `# pragma no cover` without colon and `# PRAGMA: NO COVER` are honoured by coverage.py's default regex but not matched by the guard; coverage is not configured in this repository — context only, not a claim.)

## C8 — Documentation drift: `docs/development.md:48` "bounded failure output", and README / user-guide omit the guard prerequisites
- Lenses: L3 (H1-R1-L3-4), L4 (H1-R1-L4-3). Tag: doc-drift. Proposed severity: MINOR.
- Location: `docs/development.md:48` ("The shared check keeps its bounded failure output for routine local and CI verification."); `README.md:30-34` (Verify) and `docs/user-guide.md:1010-1015` (25.1); `docs/development.md:14` (CI paragraph "invokes this same command").
- Expected: docs match code (CLAUDE.md; REVIEW.md docs-drift class); AC12 requires the docs to state the command prerequisite (`npm ci --prefix tools --ignore-scripts`, base requirement).
- Actual: `tools/check.py:95-96` now runs pytest with `--maxfail=0 --continue-on-collection-errors` and `docs/development.md:10` says it "runs every collectable pytest test", contradicting line 48. README Verify / user-guide 25.1 list `uv sync --locked`, `check.py --static`, `check.py` without the guard, the `npm ci` prerequisite or the base requirement (a single-commit or shallow clone now exits 2). `development.md:14` does not mention that the workflow also runs `npm ci --prefix tools` and sets `SMI_CHECK_BASE` (the H1 section covers it).
- PRE-EXISTING: no — at baseline `tools/check.py` used `--maxfail=1` (`git show 4403f6c:tools/check.py` line 62), so line 48 was true at baseline and became stale with H1; `tools/package.json` and the guard did not exist at baseline.
- Reproduction (literal):
  ```
  $ git show eb4b625:docs/development.md | grep -n "bounded failure output"
  48:Retain every failing node ID and classify it as clock-aging or another defect. The shared check keeps its bounded failure output for routine local and CI verification.
  $ git show eb4b625:tools/check.py | grep -n maxfail
  96:        '--maxfail=0', '--continue-on-collection-errors'], cwd=root))
  ```
  Missing-parser case (hunter L4; temporary clone of the review head, no `tools/node_modules`, one commit appending a comment to `tests/client/api.test.mjs`):
  ```
  $ python3 tools/check_test_integrity.py --base HEAD~1 --head HEAD
  comparison base=eb4b625963974724f7671c232400782df043c35f head=3702badb9386f181059236e8ce885726f205415e
  "tests/client/api.test.mjs":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
  exit=2
  ```
  The diagnostic does not mention the missing parser install.
- All instances: `docs/development.md:48`; `README.md` Verify; `docs/user-guide.md` 25.1; `docs/development.md:14`; the unhinted INPUT_INVALID for a missing parser.

## C9 — Docs say diagnostics "escape terminal controls"; DEL and C1 controls (incl. U+009B) are emitted raw
- Lens: L4 (H1-R1-L4-4). Tag: doc-drift. Proposed severity: MINOR.
- Location: `tools/h1/common.py:27-29` (`Violation.render`: `json.dumps(..., ensure_ascii=False)` plus replacements for U+2028/U+2029); callers `tools/check.py:52-53`, `tools/check_test_integrity.py:30-31`.
- Expected: `docs/development.md:216` ("Diagnostic paths are JSON quoted, retain exact Unicode/Git spelling and escape terminal controls"); contract Q09 ("escaped quotes, backslashes and control characters"), R73 ("no terminal control execution").
- Actual: JSON controls U+0000–U+001F, quote, backslash and U+2028/U+2029 are escaped; U+007F and U+0080–U+009F (including 8-bit CSI U+009B) reach the terminal raw. Only ESC U+001B is covered by tests.
- PRE-EXISTING: no (new renderer and new doc sentence).
- Reproduction (literal, shown through `unicode_escape`): `Violation('tests/a\x9b[2Jb\x7f.py', 1, 'TEST_CHANGE').render()` ->
  `"tests/a\x9b[2Jb\x7f.py":1: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.` (`\x9b` and `\x7f` are raw characters in the output).
- All instances: DEL (U+007F), U+0080–U+009F.

## C10 — Rebinding a module-level name in a brand-new test file is reported TEST_CHANGE
- Lens: L3 (H1-R1-L3-5). Tag: behaviour-change. Proposed severity: MINOR.
- Location: `tools/h1/syntax.py:198` (`new_bindings[value] > max(1, old_bindings[value])` also applies when the old side is empty).
- Expected: docs/development.md ("Independent additions ... remain allowed"); contract syntax section: "newly added code rebinding a known existing assertion/test binding requires approval" — a new file has no existing binding.
- Actual: a new test or helper file that assigns or imports the same module-level name twice is refused; `tests/support/clock.py` (existing, binds `SESSION_BASE` at lines 7 and 10) is the only current file with the pattern, so copying, moving or splitting it hits the rule.
- PRE-EXISTING: no (guard is new).
- Reproduction (literal, synthetic repo with `tests/test_new.py` added):
  ```
  import os
  import os
  try:
      import tomllib
  except ImportError:
      tomllib = None
  x = 1
  x = 2
  def test_n():
      assert x == 2

  $ tools/check_test_integrity.py --repo . --base base
  "tests/test_new.py":1: TEST_CHANGE: ...
  "tests/test_new.py":2: TEST_CHANGE: ...
  "tests/test_new.py":8: TEST_CHANGE: ...
  "tests/test_new.py":9: TEST_CHANGE: ...
  exit=1

  $ (differences(EMPTY, syntax(f)) over every tracked tests/ source file)
  71 1
  ('tests/support/clock.py', [(7, 'TEST_CHANGE'), (10, 'TEST_CHANGE')])    # SESSION_BASE bound at lines 7 and 10
  ```
- All instances: any new file or added module-level constant assigned twice, duplicate imports, `try/except ImportError` fallback rebinding as shown.

## C11 — Unchanged `# type: ignore` / `# pragma: no cover` comments are re-flagged SUPPRESSION_ADDED when an ordinary test is added inside the construct they annotate
- Lens: L2 (H1-R1-L2-5). Tag: text-matching, hostile-input. Proposed severity: MINOR.
- Location: `tools/h1/syntax.py:128-137` (comment identity includes `_dump(associated)` of the whole enclosing statement) and `tools/h1/parser.mjs:100-103`.
- Expected: AC3 "Existing unchanged constructs are not new additions"; Q02 "unchanged only when its comment text and associated statement/region are unchanged; line-number movement alone is allowed"; AC2 "Additive ordinary test definitions are allowed".
- Actual: a comment associated with a compound statement (class header, `describe(...)` block, standalone comment inside a class) gets an identity containing the full body; adding a new method/`it` inside the block changes the identity and the untouched comment is flagged. The control without the comment is clean.
- PRE-EXISTING: no.
- Reproduction (literal):
  ```
  base: class TestX(Base):  # type: ignore[misc]\n    def test_a(self): assert 1 == 1     ; candidate adds `def test_b(self): assert 2 == 2` in the class
  --- class-line-ignore + new method: exit 1
  "tests/test_a.py":1: SUPPRESSION_ADDED
  --- control: class w/o comment + new method: exit 0
  --- standalone-pragma-in-class + new method: exit 1      (standalone `    # pragma: no cover` line inside the class)
  "tests/test_a.py":4: SUPPRESSION_ADDED
  --- trailing-ignore-in-function + new top-level test: exit 0

  Node: describe('grp', () => { // type: ignore  ... it('a') });  candidate adds it('b') inside describe
  --- js describe-line comment + new it: exit 1
  "tests/client/a.test.mjs":3: SUPPRESSION_ADDED
  --- js control: new top-level it: exit 0
  ```
- All instances: Python class header comment, standalone comment in class; Node `describe` header comment.

## C12 — Approval-JSON nesting of 65 arrays ending in an empty array exits 1 APPROVAL_INVALID instead of 2 INPUT_INVALID
- Lens: L2 (H1-R1-L2-6). Tag: hostile-input, boundary value. Proposed severity: MINOR.
- Location: `tools/h1/common.py:44-52` (depth counted for values pushed on the stack; a nested empty `[]` has no children so the deepest container is never counted).
- Expected: R15 "Approval JSON contains 65 nested arrays -> Exit 2, INPUT_INVALID"; docs/development.md "approval-JSON depth 64".
- Actual: 65 nested arrays ending in an empty array pass the depth check and are then rejected by schema as APPROVAL_INVALID (exit 1); 66 is rejected correctly. The existing test uses `b'['*65+b'0'+b']'*65` (scalar leaf), which hides the off-by-one.
- PRE-EXISTING: no.
- Reproduction (literal; manifest `tools/check_approvals.json` bytes set to N nested empty arrays, referenced from a synthetic trust context):
  ```
  manifest-top-level-64-nested-empty-arrays: exit 1   "<approvals>":1: APPROVAL_INVALID
  manifest-top-level-65-nested-empty-arrays: exit 1   "<approvals>":1: APPROVAL_INVALID     <- expected exit 2 INPUT_INVALID
  manifest-top-level-66-nested-empty-arrays: exit 2   "<approvals>":1: INPUT_INVALID
  (context.json: {"schema_version":1,"approvals":[],"revoked":<N nested empty arrays>} -> N=64 exit 1 APPROVAL_INVALID, N=65 exit 2 INPUT_INVALID)
  ```
- All instances: nested empty arrays in the approval manifest (top level); the context-file `revoked` field behaves as specified.

## C13 — Inputs inside the documented 8 MiB limit take minutes / ~5 GB (quadratic comment association; whole-AST dumps)
- Lens: L2 (H1-R1-L2-7). Tag: hostile-input, large input. Proposed severity: MINOR.
- Location: `tools/h1/syntax.py:126-138` (per comment scans every statement and `_dump`s every statement of the same scope), `tools/h1/parser.mjs:100-103`, memory in `tools/h1/syntax.py:77-110`.
- Expected: documented limits (8 MiB per file, 32 MiB total) are the accepted envelope (docs/development.md); AC6 requires a result, not a hang. No numeric time or memory budget is stated in the spec/contract (hunter reports measurements only).
- Actual (measured, guard in working mode with one modified test file):

  | Input | Time | Peak RSS |
  | --- | --- | --- |
  | 500 lines `vN=1  # type: ignore` (11 KB) | 2.7 s | n/a |
  | 1000 such lines (23 KB) | 10.2 s | n/a |
  | 2500 such lines (59 KB) | 63.8 s | n/a |
  | Node: 1000 lines `var vN = 1; // type: ignore` (30 KB) | 6.8 s | n/a |
  | Node: 3000 such lines (92 KB) | 57.5 s | n/a |
  | 2,097,142 lines `a=1` (8,388,600 bytes, under the 8 MiB limit) | 88.2 s | 4,837,523,456 bytes |
  | 100,000 lines `vN=1` (0.9 MB) | 3.5 s | 417 MB |

  Probe shape: base `def test_a(): assert 1 == 1` plus N `vI=1  # type: ignore` lines; candidate adds `def test_b(): assert 1`.
- PRE-EXISTING: no.
- All instances: Python comment association; Node comment association; large-file AST memory.

## C14 — Only the first removed existing unit is reported as TEST_CHANGE (Q15)
- Lens: L2 (H1-R1-L2-9). Tag: spec-intent, diagnostics completeness. Proposed severity: MINOR.
- Location: `tools/h1/syntax.py:168-177`.
- Expected: Q15 "Report every distinct (path,line,rule) violation"; AC6 "Removed constructs use their base-file line".
- Actual: `differences()` reports `TEST_CHANGE` once per file for removed existing units (only the first unmatched old unit), not once per removed construct; `ASSERTION_CHANGE` is reported for each.
- PRE-EXISTING: no.
- Reproduction (literal):
  ```
  --- delete test_a and test_c: exit 1
  "tests/test_a.py":1: TEST_CHANGE
  "tests/test_a.py":2: ASSERTION_CHANGE
  "tests/test_a.py":10: ASSERTION_CHANGE
  --- delete whole file with 3 tests: exit 1
  "tests/test_a.py":1: TEST_CHANGE   (+ ASSERTION_CHANGE lines 2, 6, 10)
  ```
- All instances: any file where more than one existing test is removed.

---

## Notes
- Hunters' no-finding probes are in each `hunt-L<n>.md`. L1 reported no weakening in the `tests/test_repository_checks.py` changes (the four original assertions retained; stub seam as permitted by N9).
- No candidate was dropped as decided; no candidate was merged away without a surviving instance (L2-8's pragma-variant remark is kept as context in C7; L3-1 stands alone).
