# H1 round 1 — Claude votes

Two fresh, independent Claude voters per candidate (claude-1, claude-2; neither saw the other's vote nor the hunters' files). Votes are listed in the order received. A closing fenced `jsonl` block holds one line per vote.

## C2 — claude-1: REAL, MAJOR (own_repro: true)
Own probe: `python_counts` returns the counts for `'1432 passed in 986.09s (0:16:26)'` but `None` for `'1432 passed, 2 warnings in 986.09s (0:16:26)'`, `'3 failed, 1429 passed, 1 warning in 5.0s'`, `'=== 2 passed, 1 skipped, 3 warnings in 0.5s ==='`, `'4 passed, 2 subtests passed in 1.0s'` and `'3 passed, 1 rerun in 1s'`. Real pytest on a test that warns ends `1 passed, 1 warning in 0.00s`. The regex word list at `tools/h1/evidence.py:74-93` omits warning(s)/rerun/subtests, so `fullmatch` fails; `outcomes()` line 55 then sets `unparseable`. R87/G28 names warnings. No `filterwarnings` config exists (git grep empty), so warnings are reachable. Fails closed, but blocks valid recording and drops counts. Did not rerun `outcomes()`/`record()` end to end (relies on hunters for that part).

## C2 — claude-2: REAL, MAJOR (own_repro: true)
Own probe (`tools/h1` extracted from `eb4b625` into a scratch dir, `python3 -I`): `'1432 passed in 986.09s (0:16:26)'` parses; `'1432 passed, 2 warnings in ...'`, `'3 failed, 1429 passed, 1 warning in 5.0s'`, `'======= 2 passed, 1 skipped, 3 warnings in 0.5s ======='` all return `None`. Real pytest on a warning-emitting test ends `1 passed, 1 warning in 0.00s`. R87/G28 lists warnings; a failing run with warnings loses counts (AC9/R43). Did not run `outcomes()`/`record()` downstream or probe `rerun`/`subtests passed`; relies on hunters for those. Did not check pyproject warning filters.

## C3 — claude-1: REAL, MAJOR (own_repro: true for the guard side)
`checks.yml` sets `SMI_CHECK_BASE: ${{ github.event.pull_request.base.sha || github.event.before }}` with `on: push` for every branch. Q11 requires a valid explicit baseline; Q12/AC1/R76/R77 make an empty or non-commit base exit 2 with no fallback (`resolve_base` uses `os.environ.get('SMI_CHECK_BASE','HEAD~1')`, so a present-but-empty or all-zero value never reaches the fallback). Before H1 CI had no base dependency. The GitHub all-zero `before` premise is taken from GitHub's documentation (Actions not runnable); `pull_request` path is fine. Severity MAJOR rather than BLOCKER because only first push of a branch / unfetchable `before` fails. Secondary: the single INPUT_INVALID remediation string is unhelpful for a bad base.
```
$ SMI_CHECK_BASE=0000000000000000000000000000000000000000 python tools/check_test_integrity.py --repo <synthetic> --head HEAD
comparison base=unresolved head=unresolved-head
"<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=2
$ SMI_CHECK_BASE= ...  -> "<base>":1: INPUT_INVALID ... exit=2
$ SMI_CHECK_BASE=<valid HEAD~1 sha> ... --head HEAD -> exit=0
```

## C3 — claude-2: REAL, MAJOR (own_repro: true for the guard side; false for the GitHub zero-SHA premise)
`checks.yml:45` supplies `github.event.pull_request.base.sha || github.event.before` and still triggers on `push:` for every branch; the baseline workflow had no base variable. `resolve_base`/`commit()` reject empty or non-commit values with INPUT_INVALID (exit 2), no fallback. Q11 and Q12 require a valid explicit baseline. GitHub's all-zero `before` on branch/tag creation is a documented premise (Actions not runnable). Guard behaviour is correct per Q11/Q12; the defect is the CI baseline selection (fix belongs in the workflow). Not BLOCKER: PR runs and ordinary pushes with a fetched `before` are unaffected. Minor aside: the remediation text cannot fix a bad base.
```
$ SMI_CHECK_BASE=0000000000000000000000000000000000000000 uv run --locked python tools/check_test_integrity.py --repo <synth>
comparison base=unresolved head=working-tree-and-index
"<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=2
$ SMI_CHECK_BASE= ... -> "<base>":1: INPUT_INVALID  exit=2
$ SMI_CHECK_BASE=<valid parent sha> ... -> exit=0
```

## C5 — claude-1: REAL, MAJOR (own_repro: true)
Synthetic repo, base `assert 1 == 5`, working file `assert 1`; guard pointed at that repo (own trust store).
```
--- plain:           TEST_CHANGE line 1, ASSERTION_CHANGE line 2
--- assume-unchanged: comparison base=6616a91... head=working-tree-and-index   (no violations)   git status --porcelain | wc -l -> 0 ; git ls-files -v -> "h tests/test_a.py"
--- skip-worktree:    (no violations)   recording.clean(repo) -> True ; file on disk: assert 1
```
Cause: `views()` builds the working view from `git diff --name-only` + `ls-files --others` (flagged paths omitted); `clean()` uses `git status --porcelain` (also omits). AC1 ("includes staged and unstaged changes"), AC7 ("refuses staged or unstaged tracked changes") and constraint 8 ("Record only clean committed inputs") are violated. MAJOR, not BLOCKER: needs a deliberate local index flag, but it is a real bypass of the guard's purpose.

## C5 — claude-2: REAL, MAJOR (own_repro: true)
Guard run from an archive of `tools/` at `eb4b625` with `--repo` on a synthetic repo (real trust store untouched).
```
--- plain: TEST_CHANGE + ASSERTION_CHANGE  exit=1
--- assume-unchanged: exit=0 (git status --porcelain | wc -l -> 0)
--- skip-worktree:    exit=0 ; cat tests/test_a.py -> assert 1
recording.clean(Path('wt')) -> True for the skip-worktree-flagged modified file ; git ls-files -v shows "S tests/test_a.py" (detectable)
```
Same cause as above (`git diff` and `git status` skip flagged paths). AC1/AC7/constraint 8. MAJOR not BLOCKER: needs a deliberate flag, and the committed-tree comparison (`--head`, used by CI) is unaffected.

## C1 — claude-2: REAL, MAJOR (own_repro: true for the Python cases; Node variants not run)
AC2 ("must not replace, shadow or disable"), R55 (replacing duplicate test name -> exit 1 TEST_CHANGE) and constraint 6. `bindings` records only top-level def/class/import/assign statements. Own probes (`python tools/check_test_integrity.py --repo <tmp> --base HEAD`, temp repos):
- `del test_foo` + `TestA.test_x = lambda self: None`: exit=0; pytest `1 passed` (original had 2 tests).
- appending only `TestA.__test__ = False`: exit=0; `1 passed`.
- base `def test_a(): assert 1 == 2`, append `import os; os._exit(0)`: exit=0, pytest rc=0 (base: `1 failed`).
- `if True:` block with `def helper(): return 5` and `class TestX(TestX)` overriding `expected`: exit=0; pytest 2 failed at base -> `2 passed`.
- control: top-level `def helper(): return 5` -> exit=1 `TEST_CHANGE` (plain spelling is caught, so the gap is detection coverage).
Severity MAJOR; BLOCKER arguable since AC2 is violated, but the guard is heuristic and plain top-level cases are caught.

## C6 — claude-2: REAL, MINOR (own_repro: true)
Synthetic repo and trust store; repo's own `record()` with controlled children (`h1_support.py`; child prints `not a summary` only for base b0). Identity A = base b1, B = base b0, same SHA.
```
A first                    (0, 'RECORDED')
A default again            (0, 'REUSED')
B(base=b0) invalid         (2, 'RECORD_INVALID')
A default after B          raised Invalid RECORD_INVALID   (children launched in last call: 0)
A rerun                    (0, 'RECORDED')
A default after rerun      (0, 'REUSED')
```
`_latest` (`recording.py:149-156`) validates `same_sha[-1]` (last attempt of any identity) before looking at the requested identity. Q19 (reuse the latest completed attempt for the full identity), constraint 10/AC7, R56/AC11 (changed identity requires its own check; history unchanged) are not met. The same-identity case (latest invalid attempt blocks reuse) is by design (R58). MINOR: fails closed, never a false green, recoverable with `--rerun` (full suite).

## C4 — claude-1: REAL, BLOCKER (own_repro: true)
Code path read at `eb4b625`: `tools/check.py` sets `os.environ['SMI_CHECK_BASE']`; `Runner.run` (`tools/h1/events.py`) uses `Popen(command, cwd=cwd, ...)` with no `env=`, so pytest inherits it; the recorder sets it for its child; CI exports it for the step. `resolve_base` reads it when no explicit base is given and runs `git rev-parse --verify` inside the synthetic test repo (host SHA absent) -> `Invalid`. Tests call `record(repo.path, launch=...)` without `base` and do not clear the variable; only `test_h1_guard.py` and `test_repository_checks.py` set/delete it.
```
$ B=$(git rev-parse 4403f6c); SMI_CHECK_BASE=$B .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py tests/test_h1_integration.py
FAILED tests/test_h1_record.py::test_R93_environment_overrides_are_not_forwarded
FAILED tests/test_h1_record.py::test_R58_interrupted_recorder_releases_lock
FAILED tests/test_h1_record.py::test_R35_interim_history_never_reused_as_schema_one_evidence
FAILED tests/test_h1_integration.py::test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset
(+19 more)  23 failed, 9 passed in 9.50s
$ env -u SMI_CHECK_BASE .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py
29 passed in 9.13s
```
Reachable after sign-off: the entry points always export the variable (docs: "Nested shared-check invocations retain the resolved baseline"); the defect is test hermeticity. The 1432-pass evidence was gathered with the variable unset. Did not run full `check.py` end to end (needs PostgreSQL; guard stops at PROTECTED_CHANGE before sign-off).

## C4 — claude-2: REAL, BLOCKER (own_repro: true)
Same code path confirmed (`check.py:58`, `events.py` no `env`, `recording.py:205`, `checks.yml:45`, `git_inputs.py:56-58`). `git grep SMI_CHECK_BASE tests` shows only `test_h1_guard.py`, `test_repository_checks.py`, `test_h1_integration.py:12,:71`; the last two do not neutralise it for the failing tests.
```
$ SMI_CHECK_BASE=$(git rev-parse 4403f6c) .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py tests/test_h1_integration.py
FAILED ...test_launch_and_publication_errors[R91-permission] / [R51-write] / test_R93_environment_overrides_are_not_forwarded / test_R86_bounded_byte_stream_and_R87_nested_output / test_R58_interrupted_recorder_releases_lock / test_R35_interim_history_never_reused_as_schema_one_evidence / test_h1_integration.py::test_R44_R57_...
23 failed, 9 passed in 9.15s
$ env -u SMI_CHECK_BASE .venv/bin/python -m pytest -q --tb=line -p no:cacheprovider tests/test_h1_record.py tests/test_h1_integration.py
32 passed in 10.26s
```
Through the real entry point (check.py, recorder, CI) the variable is always set, so the shared check's pytest stage fails after sign-off too (REVIEW.md: "the check fails"). Did not run full `check.py`; reproduced the stage's exact environment condition instead.

## C7 — claude-2: REAL, MINOR (own_repro: true)
Synthetic repo (pytest + unittest tests, one node:test file), one added test per commit; guard run from the review tree with `--repo <probe> --base HEAD~1 --head HEAD`.
```
ctrl  pytest.skip("x") in new test        SUPPRESSION_ADDED  exit=1
skipTest   self.skipTest("x")             exit=0, no violation
node-sub   await t.test('sub', {skip:true}, ...)   exit=0, no violation
star       from pytest import *; skip('x')         exit=0, no violation
node-top   test('two', {skip:true}, ...)  SUPPRESSION_ADDED exit=1
node-tskip t.skip()                       SUPPRESSION_ADDED exit=1
```
Cause: `parser.mjs:~83` option check only for callees resolving to `test.*` (`t.test` is skipped); `syntax.py` has no `*` expansion and `self.skipTest` has no `pytest.`/`unittest.` prefix. AC3 ("Node test skip calls/options are included"), N4 (skip/todo/only options): Node subtest `{skip:true}` is the clearest; `self.skipTest` not in G04's enumerated list but within the ticket's general "adds skip"; star import weakest (Q03/N4 "statically resolvable"). MINOR: rare, reachable bypass. Did not test the `# pragma no cover` variants.

## C1 — claude-1: REAL, MAJOR (own_repro: true)
Synthetic temp repo (test_a.py, test_b.py, test_c.py, tests/client/a.test.mjs); guard `--repo <tmp> --base HEAD`; unmodified tree exits 0. Append-only edits accepted (`guard_exit=0` each): `del test_foo` + `TestA.test_x = lambda self: None`; `if True:` with nested `def helper(): return 5` and `class TestX(TestX)` overriding `expected`; `import os; os._exit(0)`; mjs `process.exit(0);`; mjs `helper = () => 5;`; a second `def expected(self): return 6` inside the existing class. Result: pytest on test_a/test_b `3 passed in 0.00s`, test_c `rc=0`, `node --test` `ℹ tests 1 / ℹ pass 1 / ℹ fail 0`; at base all of these fail. Controls: top-level `def helper(): return 5` and `test_a = lambda: None` -> TEST_CHANGE exit 1. AC2, N3, R55, constraint 6. Q03/N3 exempt arbitrary dynamic binding/eval analysis, but not the static forms (`del`, nested def under `if`, duplicate method in class body, JS reassignment of a declared function); `os._exit`/`process.exit` are weaker (dynamic) yet the clearest weakening. MAJOR (BLOCKER arguable; the static/dynamic boundary is a bounded gap).

## C6 — claude-1: REAL, MINOR (own_repro: true)
```
A first ((0, 'RECORDED'), 'children', 1)
A default again ((0, 'REUSED'), 'children', 0)
B invalid ((2, 'RECORD_INVALID'), 'children', 1)
A default after B (('Invalid', 'RECORD_INVALID'), 'children', 0)   <- expected (0, 'REUSED')
B default (('Invalid', 'RECORD_INVALID'), 'children', 0)           <- expected under Q19
A rerun ((0, 'RECORDED'), 'children', 1) ; A default after rerun ((0, 'REUSED'), 'children', 0)
```
Q19 ("latest completed attempt for the full execution identity") and R56 ("changed identity requires its own check"; history unchanged); nothing makes another identity's invalid attempt veto A. Cause: `_latest` calls `_validate(directory, same_sha[-1])` (last attempt under any identity); the per-SHA pointer need not be valid (AC8). Existing `test_R56_R88_execution_identity_and_distinct_reruns` covers only two valid identities. MINOR: fails closed, recoverable by `--rerun`.

## C7 — claude-1: REAL, MINOR (own_repro: true)
```
self.skipTest("x") in a TestCase method        exit=0
t.test('sub', {skip: true}, ...)               exit=0
t.test('sub', {todo: true}, ...)               exit=0   (extra instance)
from pytest import *; def test_b(): skip("x")  exit=0
controls: pytest.skip("x"), @unittest.skip("x"), raise unittest.SkipTest("x"), t.skip() in top-level test -> SUPPRESSION_ADDED exit=1
```
Causes: `syntax.py:36-44` (named imports only) and `:95-110` (`pytest.`/`unittest.` prefixes only); `parser.mjs:83-94` option check only for callees starting `test.`. Ticket 1b, AC3 ("Node test skip calls/options are included"), N4, Q03. Node subtest `{skip:true}` strongest (could justify MAJOR); `self.skipTest` not in G04's list; star import weakest. Chose MINOR: rare spellings, narrow bypasses. New instance: `{todo: true}` on a subtest is also accepted.

## C12 — claude-1: REAL, MINOR (own_repro: true; parser level only)
Probed `strict_json` (`tools/h1/common.py:44-52`, extracted via `git archive` at `eb4b625`, `python3 -I`). The walk starts at `stack=[(value,0)]` and rejects when `depth > 64`; a childless container never deepens the walk, so an empty-array leaf sits one level shallower than a scalar leaf.
```
63 empty accepted     63 scalar accepted
64 empty accepted     64 scalar accepted
65 empty accepted     65 scalar INPUT_INVALID
66 empty INPUT_INVALID   66 scalar INPUT_INVALID
```
R15 ("65 nested arrays" -> exit 2 INPUT_INVALID), contract limit "approval nesting depth 64", docs/development.md "approval-JSON depth 64". The existing test uses a scalar leaf. Did not rerun the full guard or the manifest/context exit-code table; exit 1 APPROVAL_INVALID at the schema stage is inferred from the code. MINOR: wrong exit code/rule ID on a hostile input rejected either way.

## C14 — claude-2: REAL, MINOR (own_repro: true)
Called `syntax.py` `differences()` directly; old file had `test_a` (line 1), `test_b` (line 4), `test_c` (line 7), one assert each.
```
delete a and c  [(1,'TEST_CHANGE'), (2,'ASSERTION_CHANGE'), (8,'ASSERTION_CHANGE')]
delete all      [(1,'TEST_CHANGE'), (2,'ASSERTION_CHANGE'), (5,'ASSERTION_CHANGE'), (8,'ASSERTION_CHANGE')]
delete a only   [(1,'TEST_CHANGE'), (2,'ASSERTION_CHANGE')]
```
The subsequence matcher (`syntax.py` ~161-171) never advances past the first unmatched old unit and emits a single `TEST_CHANGE` after the loop; ASSERTION/EXCEPTION_GUARD/PARAMETER changes are per item. Q15 ("every distinct (path,line,rule) violation once") and AC6 ("removed constructs use their base-file line"): `(path,7,TEST_CHANGE)` and `(path,4,...)` are not reported. MINOR: exit code still 1, first removal reported, no weakening goes undetected.

## C8 — claude-2: REAL, MINOR (own_repro: true for the line-48 / maxfail mismatch only)
```
$ git grep -n -i "bounded failure\|maxfail" eb4b625 -- docs tools/AGENTS.md README.md
docs/development.md:42: To list every failure before a fixture conversion, run the whole suite without `--maxfail`.
docs/development.md:48: ...The shared check keeps its bounded failure output for routine local and CI verification.
docs/development.md:244: ...Pytest uses `--maxfail=0 --continue-on-collection-errors`; ...
$ git show eb4b625:tools/check.py | grep -n maxfail  ->  96: '--maxfail=0', '--continue-on-collection-errors'
```
Line 48 was true at baseline (`--maxfail=1`) and went stale with H1; the same file contradicts itself (line 10 "runs every collectable pytest test", line 244). README Verify and user-guide 25.1 omit `npm ci --prefix tools --ignore-scripts`; AC12 only requires `docs/development.md` and `tools/AGENTS.md` (both state it), so that part is a weak, secondary instance. Missing-parser no-hint probe not rerun (relies on the hunter). MINOR: wording drift, no behaviour effect.

## C12 — claude-2: REAL, MINOR (own_repro: true; parser level only)
`strict_json` copied from `eb4b625`: depth check on popped values, root at depth 0, `depth > 64`; childless containers never deepen the walk, so N nested arrays ending in an empty array measure N-1.
```
64 empty accepted   64 scalar accepted
65 empty accepted   <- should be INPUT_INVALID per R15
65 scalar INPUT_INVALID (the existing test's shape hides the off-by-one)
66 empty INPUT_INVALID   66 scalar INPUT_INVALID
```
Same pattern for objects (`{"a":` x65 with `{}` leaf INPUT_INVALID, 64 accepted; exact-64 object chain with `{}` leaf not tested). `strict_json` is used for manifests (`git_inputs.py:206`), context (`:185`) and recording files (`recording.py:93,108`). Did not reproduce the manifest exit codes. MINOR: exit-code/rule mismatch only; the input is still refused, no traceback, no bypass.

## C14 — claude-1: REAL, MINOR (own_repro: true)
`tools.h1.syntax.differences()` called directly (no git/trust store). Old file: helper, test_a, test_b, test_c, one assert each.
```
delete a and c   [(4,'TEST_CHANGE'), (5,'ASSERTION_CHANGE'), (11,'ASSERTION_CHANGE')]   no TEST_CHANGE at 10 for test_c
delete a, b, c   [(4,'TEST_CHANGE'), (5,..), (8,..), (11,..)]                            one TEST_CHANGE for three removed tests
delete whole file [(1,'TEST_CHANGE'), (5,..), (8,..), (11,..)]
assertion-free a/b/c (bare pass), new keeps only b: [(1,'TEST_CHANGE')]   removal of test_c (line 7) has no diagnostic at all
```
Cause `syntax.py:168-177` (matcher never advances past the first unmatched old unit; one `TEST_CHANGE` after the loop). Q15, AC6, R27. MINOR: exit stays 1, no weakening escapes the guard; diagnostics-completeness gap (new instance: assertion-free removed tests get no diagnostic of their own).

## C9 — claude-1: REAL, MINOR (own_repro: true)
`Violation('tests/a\x9b[2Jb\x7f.py',1,'TEST_CHANGE').render()` under `ascii()` -> `'"tests/a\x9b[2Jb\x7f.py":1: TEST_CHA...'`; scan for U+007F–U+009F / < U+0020 returns `['0x9b', '0x7f']`. Contrast: `Violation('t/\x1b[2J\n.py',1,'X').render()` -> `'"t/\\u001b[2J\\n.py":1'` (ESC and newline escaped, as `tests/test_h1_guard.py:169-179` asserts). `json.dumps(ensure_ascii=False)` escapes only U+0000–U+001F, quote, backslash; U+2028/U+2029 added by hand. Both callers (`check.py`, `check_test_integrity.py`) print it unfiltered. Doc sentence is at `docs/development.md:214` (candidate cites 216). R73 "no terminal control execution"; Q09 "control characters" plausibly JSON controls only, which covers the code but not the doc sentence/R73 intent, so not treated as a product decision. Terminal behaviour for C1 varies (xterm/VTE honour U+009B). MINOR.

## C9 — claude-2: REAL, MINOR (own_repro: true)
```
'"tests/a\x9b[2Jb\x7f.py":1: TEST_CHANGE: Restore ...'  raw controls: ['0x9b', '0x7f']
'"a\\u001b[2Jb":1: ...'                                   raw controls: []   (ESC escaped)
'"a\x85b":1: ...'                                          raw controls: ['0x85']
```
DEL and U+0080–U+009F (incl. NEL U+0085, 8-bit CSI U+009B) reach the output raw; `tools/h1/common.py` unchanged between HEAD and `eb4b625`. Doc sentence "escape terminal controls"; Q09 "escaped quotes, backslashes and control characters"; R73. Git paths are arbitrary bytes, so a tracked path with `C2 9B` is rendered by both callers. Only test (`test_h1_guard.py:169-179`) covers ESC and newline. MINOR: diagnostic-path exposure needs a hostile filename and a terminal honouring C1 in UTF-8 mode; one-line fix. No emulator tested.

## C10 — claude-1: PRODUCT DECISION, MINOR (own_repro: true)
```
# new file: import os; import os; x = 1; x = 2; def test_n(): assert x == 2
"tests/test_new.py":1..4: TEST_CHANGE   exit=1
control: import os; x = 1 -> exit=0
try: import tomllib / except ImportError: tomllib = None -> exit=0     <- candidate's try/except sub-claim NOT reproduced
```
`syntax.py:198` has no old-side guard, so a new file binding a module-level name twice is refused. Reading 1 (defect): docs/development.md line 212 "Independent additions ... remain allowed", N3 requires approval for "rebinding a known existing assertion/test binding", and a new file has none. Reading 2 (intended, fail-closed): N3 also says "Detect duplicate static test names/bindings" without "existing", and a silently shadowed binding/test in a new file can disable an assertion; the guard cannot tell test names from ordinary bindings without semantic guessing (Q03/N3), and approval clears it. Spec does not settle which holds. `tests/support/clock.py` binds `SESSION_BASE` at lines 7 and 10 (confirmed by reading, not by running the guard).

## C10 — claude-2: PRODUCT DECISION, MINOR (own_repro: true)
```
dup import   [(1,'TEST_CHANGE'), (2,'TEST_CHANGE')]
const twice  [(1,'TEST_CHANGE'), (2,'TEST_CHANGE')]
dup test     [(1,..), (3,..), (1,..), (3,..)]
single       []        # import os; x=1
```
Probed `differences(EMPTY, syntax(...))` (syntax layer, empty base; CLI not run). `new_bindings[value] > max(1, old_bindings[value])` is unguarded for an empty old side. Reading A (defect): "Independent additions ... remain allowed", contract wording "known existing". Reading B (intended): N3 "Detect duplicate static test names/bindings and modifications of existing imports/helpers" has no "existing" qualifier on duplicates; flagging a duplicate test name in a new file is wanted (shadowing; R55); approval clears it. The only existing file with the pattern (`tests/support/clock.py`) is covered by R60; a moved/split copy would hit R61/R67 anyway.

## C11 — claude-2: REAL, MINOR (own_repro: true)
```
class TestX(Base):  # type: ignore[misc] + added method inside the class   "tests/test_a.py":1: SUPPRESSION_ADDED  exit 1
control, same class without the comment, same added method                  exit 0
standalone "    # pragma: no cover" in the class + added method              "tests/test_a.py":2: SUPPRESSION_ADDED  exit 1
trailing "# type: ignore" on a def line / inside a function body + new top-level test   exit 0
Node: test.describe('grp', () => { // type: ignore ... test('b') added inside describe  "tests/client/a.test.mjs":2: SUPPRESSION_ADDED  exit 1
```
Comment identity (`syntax.py:128-137`, `parser.mjs:100-103`) includes the dump of the whole enclosing statement; for a class/`describe` that includes the body, so adding a sibling changes the identity of an untouched comment. AC2 (ordinary test additions allowed), AC3 (existing unchanged constructs are not additions), Q02 ("comment text and associated statement/region unchanged"); small counter-reading: the "associated statement" (the class) did change. MINOR: false positive that fails closed, rare (comment on a class/`describe` header or standalone inside a class).

## C8 — claude-1: REAL, MINOR (own_repro: true)
```
$ git grep -n "bounded failure" eb4b625 -- docs README.md     docs/development.md:48: ...The shared check keeps its bounded failure output...
$ git grep -n maxfail eb4b625 -- docs tools/check.py          docs/development.md:42 (run without --maxfail) ; tools/check.py:96 '--maxfail=0', '--continue-on-collection-errors'
$ git show 4403f6c:tools/check.py | grep -n maxfail           62: ... "--tb=short", "--maxfail=1"
$ git grep -n "npm ci\|check_test_integrity\|SMI_CHECK_BASE" eb4b625 -- README.md docs/user-guide.md   (no output)
```
Line 48 was true at baseline and H1 made it stale; the same file contradicts itself (line 11 "runs every collectable pytest test", line 244 `--maxfail=0`). README Verify and user-guide 25.1 omit the guard, `npm ci --prefix tools --ignore-scripts` and base requirement; AC12 (contract line 22) requires only `docs/development.md` and `tools/AGENTS.md`, which both state it (development.md:7, 208, 210), so that part is secondary drift under the "keep docs aligned" rule. The unhinted INPUT_INVALID for a missing parser was not rerun and is judged a diagnostics-quality point, not doc drift. MINOR.

## C11 — claude-1: REAL, MINOR (own_repro: true)
```
class TestX(Base):  # type: ignore[misc] + new def test_b inside the class   exit 1  "tests/test_a.py":1: SUPPRESSION_ADDED
control, same class without the comment                                     exit 0
standalone "    # pragma: no cover" in the class + new method                exit 1  "tests/test_a.py":2: SUPPRESSION_ADDED
trailing "# type: ignore" on `def test_a():` + new top-level test            exit 0
JS describe('grp', () => { // type: ignore + new it('b') inside describe     exit 1  SUPPRESSION_ADDED line 1 AND TEST_CHANGE line 1
JS control, new top-level it                                                 exit 0
```
`syntax.py:128-129` builds the comment identity from `_dump(associated)` (whole enclosing statement, including a class body), while `collect` strips class bodies into shells so methods may be added: the suppression identity is inconsistent with that design. AC2, AC3, Q02, R64. New observation: in JS the ordinary `it` added inside `describe` is already `TEST_CHANGE`, so the JS half is mostly moot; the Python class case has no such overlap. MINOR: fails closed, approvable, no way found to hide an added suppression.

## C13 — claude-1: NOT REAL, MINOR (own_repro: true; quadratic slowdown reproduced, memory not measured)
Synthetic repo; base `def test_a(): assert 1 == 1`, candidate adds N lines `vI=1  # type: ignore` + `def test_b(): assert 1`; `python3 tools/check_test_integrity.py --repo . --base HEAD~1 --head HEAD`:
```
N=300   0.60 s   "tests/test_x.py":302: SUPPRESSION_ADDED
N=600   2.03 s
N=1200  7.58 s    (each doubling of N costs ~3.5–3.8x)
```
Source matches the description (`syntax.py:126-138`, `parser.mjs:100-103`). Not a finding against the spec: no ticket, contract or constraint text states a time or memory budget (nothing matches hang/timeout/performance/memory); contract line 96 and `docs/development.md:214` define 8 MiB/32 MiB as rejection limits (R12), not a processing-speed promise; AC6/Q10 require exit 2 for resource/recursion failures and a result for valid input, and the guard returns the correct exit and diagnostic. ~1000+ suppression comments in one changed test file is rare and not a wrong-result case. A runtime/memory ceiling would be a new requirement (the hunter's own text says no budget is stated). Severity if kept: MINOR.

## C13 — claude-2: REAL, MINOR (own_repro: true for Python quadratic and Node super-linear; the 88 s / 4.8 GB figure is the hunter's)
Synthetic temp repo, committed trees via `--base HEAD~1 --head HEAD`.
```
Python  n=500   2.73 s (24 MB RSS)    n=1000  10.37 s    n=1500  23.00 s     (doubling n ~4x time)
Node    n=300   0.84 s                n=600   2.52 s                         (super-linear)
```
Cause confirmed: `syntax.py:126-138` (each `type: ignore`/`pragma: no cover` comment scans all statements and `_dump`s every same-scope statement) and `parser.mjs:100-103` (`statements.filter`): O(comments x statements). No spec/contract/constraint text sets a time or memory budget; Q10 only maps parser resource/recursion failures to INPUT_INVALID; docs state an 8 MiB / 32 MiB envelope, and a 59 KB file taking about a minute does not fit the bounded-resource intent. The result stays correct, so this is a robustness / slowness gap, not a wrong verdict (CI has a 20-minute overall cap). MINOR: needs thousands of suppression comments in one test file (hostile or generated). The multi-GB / 8 MiB case was not run.

---

## Tally

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 | REAL MAJOR | REAL MAJOR |
| C2 | REAL MAJOR | REAL MAJOR |
| C3 | REAL MAJOR | REAL MAJOR |
| C4 | REAL BLOCKER | REAL BLOCKER |
| C5 | REAL MAJOR | REAL MAJOR |
| C6 | REAL MINOR | REAL MINOR |
| C7 | REAL MINOR | REAL MINOR |
| C8 | REAL MINOR | REAL MINOR |
| C9 | REAL MINOR | REAL MINOR |
| C10 | PRODUCT DECISION MINOR | PRODUCT DECISION MINOR |
| C11 | REAL MINOR | REAL MINOR |
| C12 | REAL MINOR | REAL MINOR |
| C13 | NOT REAL MINOR | REAL MINOR |
| C14 | REAL MINOR | REAL MINOR |

Split vote: C13 only. Caveats voters raised: GitHub's all-zero `before` for C3 is an external premise not runnable here; C4 was reproduced by exporting the variable to the test files, not by running `tools/check.py` end to end (needs PostgreSQL and stops at the expected PROTECTED_CHANGE).

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
