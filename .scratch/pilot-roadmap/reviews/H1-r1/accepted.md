# H1 round 1 — accepted findings (binding)

Vote result (harness v2 4.3): 13 accepted — C4 BLOCKER; C1, C2, C3, C5 MAJOR; C6–C12, C14 MINOR. C13 REJECTED (not to be changed). C10 accepted after the product decision below.
Fix every instance listed. For each finding: commit a failing regression test first, then the fix. The correction instruction under each finding (written by the Validator) is binding; product decisions are binding.

---

# C4 — BLOCKER

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: synthetic H1 tests remain isolated from a parent repository's valid exported baseline while production descendants retain their selected baseline. Commit first `test_h1_fixtures_survive_parent_repository_baseline`: launch the two representative existing record/integration tests in a subprocess with `SMI_CHECK_BASE` set to a valid commit absent from their synthetic repositories; expect both to pass, no database access. Then ensure the complete two focused files pass under that environment. Scope: explicit synthetic-repository bases or test-scoped environment isolation, preserving dedicated base-precedence tests. Do not remove production forwarding or neutralize `SMI_CHECK_BASE` globally to conceal the failures; retain all existing behavioral assertions.

---

# C1 — MAJOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: additive source cannot delete, shadow or disable existing statically identifiable tests, helpers or assertion/test bindings. Commit first `test_additions_cannot_disable_existing_static_bindings`, parameterized with conditional helper redefinition, `del test_case`, class-method shadowing, `TestA.test_x = lambda self: None`, `TestA.__test__ = False`, Node helper assignment and direct module-level exit; expected guard exit 1/`TEST_CHANGE`, retaining an independent new-test exit-0 control. Exercise Python `for`/`with`/assignment-expression binders and the analogous Node block assignment in the same regression matrix. Scope: static syntax/binding analysis in the existing Python/Acorn boundary; preserve exact-approval coverage and ordinary additions, and do not introduce execution, eval analysis or signing infrastructure.

---

# C2 — MAJOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: recognize mandatory pytest counts in framed terminal summaries containing warning counters, without discarding the mandatory counts or folding warnings into passes. Commit first `test_record_warning_summary_preserves_counts`, with successful `1 passed, 1 warning` and failed `1 failed, 4 passed, 3 warnings` framed children; expect respectively `(0, RECORDED)`/valid true/passed 1 and `(1, CHECK_FAILED)`/failed 1/passed 4, with explicit required zeroes. Include ANSI and plural-warning cases and preserve conflict rejection. Scope: terminal-summary parsing and its recorder tests; retain framing, supplemental count semantics and child exits. Extend known subtest/rerun grammar only with explicit fixtures; do not accept arbitrary text as success.

---

# C3 — MAJOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: CI selects and fetches a documented valid comparison commit for supported push/PR events, including new branches, and reports unavailable history actionably. Commit first `test_ci_baseline_selection_for_new_branch_push`: synthetic event has missing PR base, forty-zero `before`, a valid default-branch/fork baseline and candidate commit; expect the selected full baseline to resolve and the guard to compare that exact commit. Parameterize ordinary push and PR baselines to ensure they are preserved. Scope: explicit CI baseline selection/fetching and useful invalid-baseline remediation; keep guard exit 2 for invalid caller inputs, no guard fallback, no fabricated approval, no `--base HEAD` bypass. If an event has no available acceptable comparison commit, fail with that operational reason rather than silently clearing the window.

---

# C5 — MAJOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: flagged tracked files cannot hide different bytes/modes from the working comparison or clean-input eligibility. Commit first `test_index_flags_cannot_hide_working_test_edits`, parameterized over both flags with an assertion edit; expect exit 1/`ASSERTION_CHANGE`, `clean() is False`, and `record(...) == (2, DIRTY_TREE, None)` with zero launched children/no record directory. Retain a flagged-but-byte-identical control if supporting those flags. Scope: Git-input snapshot/cleanliness handling; inspect only monitored source for the guard, avoid secret-content inspection, and do not clear or mutate the user's index flags as a side effect. A documented sanitized refusal of unsupported flagged input is preferable to false clean success.

---

# C6 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: an unrelated, intact invalid attempt does not make valid matching evidence ineligible. Commit first `test_invalid_other_identity_does_not_block_matching_reuse`, using the A/A/B/A sequence above; expect the final `(0, REUSED)` with zero new children and unchanged historical bytes. Include a latest failed attempt for A to retain failure propagation. Scope: distinguish artifact integrity from reuse eligibility while validating index/latest links and hashes; do not ignore corruption or search backward for an older success of the requested identity.

---

# C7 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: statically identified unittest skip methods and Node context subtest options receive `SUPPRESSION_ADDED`; known wildcard pytest suppression names cannot pass silently. Commit first `test_added_standard_skip_forms_are_guarded` with the three inputs above; expect exit 1/`SUPPRESSION_ADDED` for recognized standard forms, plus Node `{skip:false}` exit-0 and quoted-text controls. Resolve wildcard pytest names within the documented static bound or explicitly fail unsupported ambiguity closed with exit 2 rather than treating it as ordinary code. Scope: recognized APIs and simple aliases/context parameters; no execution or general runtime alias analysis. Coverage pragma spellings mentioned only as hunter context are not needed for acceptance.

---

# C8 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: verification docs accurately describe complete started pytest stages and the tools-only npm prerequisite; missing parser installation has actionable remediation. Commit first `test_missing_acorn_reports_install_remediation`, exporting the guard without node_modules and inspecting valid changed Node source; expect exit 2/`INPUT_INVALID` and the install command `npm ci --prefix tools --ignore-scripts`, with no raw source/exception leakage. Scope: parser-unavailable diagnosis and the affected verification prose/snippets; preserve fail-closed behavior, avoid runtime downloads, and do not replace semantic documentation checks with exact prose equality.

---

# C9 — MINOR

## Finding (merged candidate)

- Lens: L4 (H1-R1-L4-4). Tag: doc-drift. Proposed severity: MINOR.
- Location: `tools/h1/common.py:27-29` (`Violation.render`: `json.dumps(..., ensure_ascii=False)` plus replacements for U+2028/U+2029); callers `tools/check.py:52-53`, `tools/check_test_integrity.py:30-31`.
- Expected: `docs/development.md:216` ("Diagnostic paths are JSON quoted, retain exact Unicode/Git spelling and escape terminal controls"); contract Q09 ("escaped quotes, backslashes and control characters"), R73 ("no terminal control execution").
- Actual: JSON controls U+0000–U+001F, quote, backslash and U+2028/U+2029 are escaped; U+007F and U+0080–U+009F (including 8-bit CSI U+009B) reach the terminal raw. Only ESC U+001B is covered by tests.
- PRE-EXISTING: no (new renderer and new doc sentence).
- Reproduction (literal, shown through `unicode_escape`): `Violation('tests/a\x9b[2Jb\x7f.py', 1, 'TEST_CHANGE').render()` ->
  `"tests/a\x9b[2Jb\x7f.py":1: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.` (`\x9b` and `\x7f` are raw characters in the output).
- All instances: DEL (U+007F), U+0080–U+009F.

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: diagnostics preserve readable ordinary Unicode while escaping C0, DEL, C1 and U+2028/U+2029. Commit first `test_diagnostic_paths_escape_del_and_c1_controls`, parameterizing U+007F and U+0080–U+009F in path names; expect no literal control code points, stable escaped spellings and unchanged Korean/ordinary Unicode. Scope: shared diagnostic rendering and its callers' existing output path; retain exact Git spelling for approval matching and avoid changing actual paths or source bytes.

---

# C10 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION, only if the product owner chooses to accept this candidate.** Reach: benign repeated local constants/import fallback names in wholly new ordinary test/helper code are permitted, while duplicate test definitions and rebinding preexisting/assertion/test APIs still fail. Commit first `test_new_helper_can_rebind_ordinary_local_names` with the new-file constant example, duplicate ordinary import and `try: import tomllib / except ImportError: tomllib=None`; expect exit 0. Include duplicate-test-name and existing-helper-rebinding refusal controls. Scope: explicitly clarify N3's binding policy before implementation, then adjust only the duplicate-binding checks; do not exempt new suppressions/broad handlers or weaken C1's existing-binding protection.

## Product decision (binding)

In scope: ordinary repeated constants/imports in independent new code are allowed; duplicate tests and replacement of recognized test/assertion bindings remain guarded.

### Contract changes — ready to paste

In AC2/N3, replace “Detect duplicate static test names/bindings and modifications of existing imports/helpers; newly added code rebinding a known existing assertion/test binding requires approval” with:

> Detect duplicate static test definitions/names and shadowing or replacement of recognized test/assertion API bindings, including within newly added files. Preserve approval requirements for modifications of existing imports/helpers and added code that rebinds a baseline binding. A previously absent ordinary constant or ordinary import name may be assigned/imported repeatedly in independent new code without triggering TEST_CHANGE solely for repetition; this applies to new files and independently added names in existing files. Ordinary import fallback through `except ImportError` is allowed when no other rule applies. Do not infer a blanket exemption for new files: suppression, broad-handler, protected-path and test/assertion-binding rules still apply.

Add these rows and extend AC12's retained-row coverage through R95:

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| R94 | C6 behaviour-change | Add a new ordinary test/helper file containing `import os` twice, `x = 1` then `x = 2`, a `try: import tomllib` / `except ImportError: tomllib = None` fallback, and `def test_n(): assert x == 2`; also test the three ordinary-binding patterns separately. | Exit 0 with no violations, assuming no other guarded changes. Ordinary repetition alone produces no TEST_CHANGE. | AC2, AC3 |
| R95 | C6 behaviour-change | Controls: add duplicate `def test_n` definitions in a new file; import a recognized assertion/test API then replace its binding with a no-op; append `x = 2` to an existing helper whose baseline binds `x = 1`; separately add `pytest.skip()` or `except Exception` in a new file. | Each unapproved binding/test control exits 1 TEST_CHANGE; suppression and broad-handler controls exit 1 SUPPRESSION_ADDED and BROAD_EXCEPT_ADDED respectively. | AC2, AC3 |

---

# C11 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION, conditional on an explicit product-policy revision accepting the candidate.** First define header-only association versus whole-region association in Q02. If header-only association is chosen, commit `test_header_suppression_survives_independent_body_test_addition`: unchanged class/describe header suppression plus one independent new method/it should produce exit 0; moving the suppression onto another header/statement must still produce `SUPPRESSION_ADDED`, and existing-body edits must remain guarded. Scope: association policy and those fixtures only; do not silently narrow the currently approved suppression region or change protected contract text without authorization.

## Note

Accepted by vote (2 REAL, 1 NOT REAL). The correction instruction above is conditional on a product-policy revision of Q02's suppression association. If fixing C11 requires changing an approved contract rule (Q02 or its rows), do not change that rule: fix the rest and return SPEC CONFLICT for C11 with the conflicting text.

---

# C12 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: count container nesting consistently, including empty leaf containers; 65 nested arrays fail the depth limit. Commit first `test_approval_depth_counts_empty_containers`, covering empty/nonempty arrays and mixed object/array leaves at 64/65/66; expect the 65/66 depth cases exit 2/`INPUT_INVALID`, while a 64-level schema-invalid manifest remains exit 1/`APPROVAL_INVALID`. Scope: bounded metadata-depth validation, retaining strict JSON/schema handling and synthetic trust fixtures; no limit increase or approval-policy bypass.

---

# C14 — MINOR

## Finding (merged candidate)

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

## Correction instruction

**CORRECTION INSTRUCTION.** Reach: report each distinct removed/changed existing test unit on its base line, with complete assertion diagnostics, exact sorting and deduplication. Commit first `test_multiple_removed_tests_report_each_base_definition`, using the three-test fixture above; retaining only the middle test must include `TEST_CHANGE` at 1 and 7 plus assertion changes at 2 and 8. Empty/deleted file must include all three definition lines and all three assertion lines. Include independent-addition and reorder controls to preserve the ordered-structure policy. Scope: complete difference reporting; no relaxation of approval checks, no duplicate diagnostics and no invented candidate-file line numbers for removed units.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"NOT REAL","severity":"NONE","own_repro":true}
{"candidate":"C12","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"validator","vote":"NOT REAL","severity":"NONE","own_repro":true}
{"candidate":"C14","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
