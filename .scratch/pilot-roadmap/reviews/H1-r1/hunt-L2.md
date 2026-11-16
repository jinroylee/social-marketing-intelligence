# H1 review round 1 — hunt L2 (hostile input)

Review head eb4b625 (non-.scratch content identical in the working tree). Probes ran the real
`tools/check_test_integrity.py` / `tools/h1/*` against temporary Git repositories under the session
scratchpad (all deleted afterwards). The real trust store was never read or written; synthetic stores
were created only in the temporary repositories' own `.git/`. No database tests, no live provider calls.

Findings: 9 (4 MAJOR, 5 MINOR). IDs: H1-R1-L2-1 .. H1-R1-L2-9.

Helper used in the repro blocks below ("REAL" = repository root):
`python3 -I $REAL/tools/check_test_integrity.py --repo <tmp repo> --base <sha> [--head HEAD]`
(the remediation sentence after the rule ID is trimmed from output lines for readability).

---

## H1-R1-L2-1  [hostile-input / composition-order]  MAJOR
Additive code can shadow or replace existing tests and helpers; the guard exits 0.

- Location: `tools/h1/syntax.py:112-118` (`bindings` collects only `tree.body` Def/Class/Import/Assign/AnnAssign
  statements), `tools/h1/syntax.py:187-198` (rebinding check uses only those `bindings`), and for Node
  `tools/h1/parser.mjs:92-95` (bindings only for top-level declarations; only `assert*`/`test*` member assignments are `!api:`).
- Expected: AC2 "Additive ordinary tests must not replace, shadow or disable existing tests or assertion bindings";
  R55 ("separately add a duplicate test name that replaces an existing test" -> exit 1 TEST_CHANGE); N3 "Detect duplicate
  static test names/bindings and modifications of existing imports/helpers; newly added code rebinding a known existing
  assertion/test binding requires approval". The shipped docs say "Duplicate/rebound existing test/assertion bindings ...
  require review" (docs/development.md, H1 section).
- Actual: a rebinding is detected only when it is a top-level statement of the exact forms above. The same rebinding
  placed in an `if`/`try`/`for`/`with` block, via a walrus, via a class-body redefinition, or (Node) a plain assignment to an
  existing helper, produces no violation. Control cases (top-level `def helper` redefinition, top-level `test_a = lambda: None`)
  are flagged TEST_CHANGE, so only the spelling differs.

Reproduction (end-to-end, shows the guard result and that the weakened suite really passes):

    d=$(mktemp -d); cd $d; git init -q -b main; mkdir tests
    # tests/test_a.py (base)
    def helper():
        return 1

    def test_a():
        assert helper() == 5          # fails at base

    class TestX:
        def expected(self):
            return 5
        def test_c(self):
            assert self.expected() == 6   # fails at base
    # appended (candidate, all additive)
    if True:
        def helper():
            return 5
        class TestX(TestX):
            def expected(self):
                return 6
    python3 -I $REAL/tools/check_test_integrity.py --repo $d --base <base> --head HEAD
    pytest at base / at candidate

Literal output:

    --- guard (base..HEAD)
    comparison base=ac8407871f4dd0b4a0b22998b1c7d20549a23321 head=c478771efd7d6eb2aabfe36049d9c10d0c1991be
    guard exit=0
    --- pytest base
    FAILED tests/test_a.py::test_a - assert 1 == 5
    FAILED tests/test_a.py::TestX::test_c - assert 5 == 6
    2 failed in 0.01s
    --- pytest candidate
    ..                                                                       [100%]
    2 passed in 0.00s

Every instance found (base = the two-test file above; each row is a separate candidate = base + the appended text):

| Appended text | Guard result |
| --- | --- |
| `if True:\n    def helper(): return 5` | exit 0 (no output) |
| `if True:\n    test_a = lambda: None` (replaces `test_a`) | exit 0 |
| `try:\n    from os import getcwd as test_a\nexcept ImportError:\n    pass` | exit 0 |
| `for test_a in [lambda: None]:\n    pass` | exit 0 |
| `with contextlib.nullcontext(lambda: 5) as helper:\n    pass` | exit 0 |
| `(helper := lambda: 5)` | exit 0 |
| `    def expected(self): return 6` appended inside existing `class TestX` (class-level shadow) | exit 0 |
| `    test_c = lambda self: None` appended inside `class TestX` (replaces test) | exit 0 |
| control: top-level `def helper(): return 5` | exit 1, `TEST_CHANGE` lines 1 and 15 |
| control: top-level `test_a = lambda: None` | exit 1, `TEST_CHANGE` lines 5 and 15 |

Node instance (`tests/client/a.test.mjs` with `function helper() { return 1; }` and
`test('a', () => { assert.equal(helper(), 5); })`; candidate appends `helper = () => 5;`):

    --- guard
    comparison base=c492e13201fab5e928d0f69ba5cf088e7632e835 head=d79bc09d5e997c90f18b1f3601c7044ceeef3326
    guard exit=0
    --- node base
    ℹ pass 0
    ℹ fail 1
    --- node candidate
    ℹ pass 1
    ℹ fail 0

Other Node instances with exit 0: `{ helper = () => 5; }` (block), `cfg.n = 5;` on an existing fixture object,
`Object.assign(assert, {equal: () => {}})`. (Direct `assert.equal = ...` and `a2 = assert; a2.equal = ...` are caught as TEST_CHANGE.
`Object.assign` is dynamic and arguably out of scope; listed for completeness.)

---

## H1-R1-L2-2  [text-matching / hostile-input]  MAJOR
Pytest summary lines that include warnings are not recognized; every recorded run whose pytest stage emits one warning is invalid.

- Location: `tools/h1/evidence.py:84-97` (`python_counts`, regex alternatives `passed|failed|errors?|skipped|xfailed|xpassed|deselected` only).
- Expected: R87 ("Terminal output includes xpassed/deselected/cancelled, warnings, no tests, ANSI colors or nested fake summary text.
  Expected: Parse framed terminal summaries ... "); AC9 "A failed child keeps its actual exit code and available counts."
- Actual: real pytest prints `N passed, M warnings in Ts`; `python_counts` returns `None`, the stage state becomes `unparseable`,
  counts stay unknown and `valid` is false. A failed run with warnings also loses its counts. No test in `tests/test_h1_record.py`
  or `tests/h1_support.py` mentions warnings (`grep -n -i warn` returns nothing).

Reproduction:

    # real pytest summary format (repo venv, minimal test that emits one UserWarning)
    $ .venv/bin/python -m pytest -q --tb=short --maxfail=0 --continue-on-collection-errors -p no:cacheprovider | tail -1
    1 passed, 1 warning in 0.00s

    $ python3 -I -c "from tools.h1.evidence import python_counts; ..."
    '1432 passed in 986.09s (0:16:26)'                 {'passed': 1432, 'failed': 0, ... 'deselected': 0}
    '1430 passed, 2 warnings in 986.09s (0:16:26)'     None
    '5 passed, 1 warning in 1.0s'                      None
    '======= 2 passed, 1 skipped, 3 warnings in 0.5s =======' None

    # whole-run effect via evidence.outcomes() with framed stages guard..python and a python stage ending in the warning summary
    clean tail:      ({'python': 'completed',   'node': 'completed'}, True)
    warning tail:    ({'python': 'unparseable', 'node': 'completed'}, False)

Current head's own full run happens to emit no warnings (H1-evidence/H1-r1-pytest-final.log ends `1432 passed in 986.09s`), so the
defect appears only when any dependency or test emits a warning; the recorder then reports RECORD_INVALID although the child exited 0.
Same class: `N rerun`, and pytest's `N subtests passed` summary fragment are also unrecognized (`'3 passed, 1 rerun in 1s'` -> None).

---

## H1-R1-L2-3  [hostile-input]  MAJOR
Git index flags `assume-unchanged` / `skip-worktree` hide an edited test file from both the guard and the recorder's cleanliness check.

- Location: `tools/h1/git_inputs.py:62-79` (working view built from `git diff --name-only` + `ls-files --others`; neither lists flagged paths),
  `tools/h1/recording.py:37-52` (`clean()` uses `git status --porcelain`, which also omits them).
- Expected: AC1 "Without `--head`, comparison includes staged and unstaged changes"; R68; AC7 "refuses staged or unstaged tracked changes";
  constraint 8 "Record only clean committed inputs".
- Actual: after `git update-index --assume-unchanged tests/test_a.py` (or `--skip-worktree`) a weakened `assert 1 == 5` -> `assert 1`
  is invisible: the guard exits 0 with no violations, and `clean()` returns True, so the recorder would run and record the modified
  file as the committed SHA.

Reproduction:

    d=$(mktemp -d); cd $d; git init -q -b main; mkdir tests
    printf 'def test_a():\n    assert 1 == 5\n' > tests/test_a.py; git add -A; git commit -qm base
    printf 'def test_a():\n    assert 1\n' > tests/test_a.py
    python3 -I $REAL/tools/check_test_integrity.py --repo $d --base <base>      # plain
    git update-index --assume-unchanged tests/test_a.py
    python3 -I $REAL/tools/check_test_integrity.py --repo $d --base <base>      # flagged

Literal output:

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

Instances: guard working-tree view (`views`), recorder `clean()`; both flags. (`git ls-files -v` would expose the flagged paths.)

---

## H1-R1-L2-4  [hostile-input / boundary value]  MAJOR
CI passes the all-zero SHA as the guard base on the first push of any new branch (and any force-push whose old tip is unreachable); the guard then exits 2.

- Location: `.github/workflows/checks.yml` (`SMI_CHECK_BASE: ${{ github.event.pull_request.base.sha || github.event.before }}`, workflow runs on `push` and `pull_request`).
- Expected: Q11 "CI must fetch the comparison history and provide a valid explicit baseline where needed"; AC1 invalid bases are exit 2;
  docs: "CI fetches history and supplies its event baseline".
- Actual: for a `push` that creates a branch GitHub sets `github.event.before` to 40 zeros (documented GitHub event behaviour; I could not run
  Actions here, so the CI side is taken from that documentation and the guard side is reproduced). The guard has no zero-SHA handling and, by
  design (Q11/Q12), no fallback, so the job fails before any test runs. An empty value fails the same way.

Reproduction (guard side):

    $ SMI_CHECK_BASE=0000000000000000000000000000000000000000 uv run --locked python tools/check_test_integrity.py; echo "exit=$?"
    comparison base=unresolved head=working-tree-and-index
    "<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
    exit=2
    $ SMI_CHECK_BASE= uv run --locked python tools/check_test_integrity.py; echo "exit=$?"
    comparison base=unresolved head=working-tree-and-index
    "<base>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
    exit=2

---

## H1-R1-L2-5  [text-matching / hostile-input]  MINOR
Unchanged `# type: ignore` / `# pragma: no cover` comments are re-reported as `SUPPRESSION_ADDED` when an ordinary test is added inside the construct they annotate.

- Location: `tools/h1/syntax.py:128-137` (comment identity includes `_dump(associated)` of the whole enclosing statement) and
  `tools/h1/parser.mjs:100-103` (same for Node).
- Expected: AC3 "Existing unchanged constructs are not new additions"; Q02 "unchanged only when its comment text and associated statement/region
  are unchanged; line-number movement alone is allowed"; AC2 "Additive ordinary test definitions are allowed".
- Actual: a comment that is associated with a compound statement (class header, `describe(...)` block, or a standalone comment line inside a class)
  gets an identity containing the full body; adding a new method/`it` inside that block changes the identity and the untouched comment
  is flagged. The control (same change without the comment) is clean.

Reproduction (literal output):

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

---

## H1-R1-L2-6  [hostile-input / depth limit]  MINOR
Approval JSON whose innermost container is empty may nest one level deeper than the documented limit of 64.

- Location: `tools/h1/common.py:44-52` (depth is counted for values pushed onto the stack; a nested empty `[]` has no children, so the deepest container is never counted).
- Expected: R15 "Approval JSON contains 65 nested arrays -> Exit 2, INPUT_INVALID"; docs/development.md "approval-JSON depth 64".
- Actual: 65 nested arrays ending in an empty array pass the depth check; the file is then rejected by schema as APPROVAL_INVALID (exit 1) instead of INPUT_INVALID (exit 2). 66 is rejected. The existing test uses `b'['*65+b'0'+b']'*65`, which has a scalar leaf and so hides the off-by-one.

Reproduction (manifest `tools/check_approvals.json` bytes set to N nested empty arrays, referenced from a synthetic trust context):

    manifest-top-level-64-nested-empty-arrays: exit 1   "<approvals>":1: APPROVAL_INVALID
    manifest-top-level-65-nested-empty-arrays: exit 1   "<approvals>":1: APPROVAL_INVALID     <- expected exit 2 INPUT_INVALID
    manifest-top-level-66-nested-empty-arrays: exit 2   "<approvals>":1: INPUT_INVALID
    (context.json: {"schema_version":1,"approvals":[],"revoked":<N nested empty arrays>} -> N=64 exit 1 APPROVAL_INVALID, N=65 exit 2 INPUT_INVALID)

---

## H1-R1-L2-7  [hostile-input / large input]  MINOR
Inputs inside the documented 8 MiB limit make the guard run for minutes or use ~5 GB (comment association is quadratic; whole-AST dumps are memory heavy).

- Location: `tools/h1/syntax.py:126-138` (per comment: scans every statement, and `_dump`s every statement of the same scope to build the identity) and
  `tools/h1/parser.mjs:100-103` (same); memory in `tools/h1/syntax.py:77-110`.
- Expected: documented limits (8 MiB per file, 32 MiB total) are the accepted input envelope (docs/development.md); AC6 requires a result,
  not a hang. No numeric time/memory budget is stated, so this is reported with measurements only (REVIEW.md: no speculative performance claims).
- Actual (measured, guard `--head`/working mode with one modified test file):

| Input | Time | Peak RSS |
| --- | --- | --- |
| 500 lines `vN=1  # type: ignore` (11 KB) | 2.7 s | n/a |
| 1000 such lines (23 KB) | 10.2 s | n/a |
| 2500 such lines (59 KB) | 63.8 s | n/a |
| Node: 1000 lines `var vN = 1; // type: ignore` (30 KB) | 6.8 s | n/a |
| Node: 3000 such lines (92 KB) | 57.5 s | n/a |
| 2,097,142 lines `a=1` (8,388,600 bytes, under the 8 MiB limit) | 88.2 s | 4,837,523,456 bytes |
| 100,000 lines `vN=1` (0.9 MB) | 3.5 s | 417 MB |

Reproduction: `python3 p6.py 2500` style probe (base: `def test_a(): assert 1 == 1` plus N `vI=1  # type: ignore` lines; candidate adds `def test_b(): assert 1`).
A realistic suite has few such comments (only `tests/test_h1_guard.py` mentions them today), so impact is on hostile or generated files.

---

## H1-R1-L2-8  [hostile-input / alias resolution]  MINOR
`from pytest import *` makes `skip(...)` (and other suppression APIs) invisible to the suppression rule.

- Location: `tools/h1/syntax.py:36-44` (aliases resolved only for named imports; `*` is not expanded), `tools/h1/syntax.py:95-101`.
- Expected: AC3 / R28 / R63: added executable `skip` fails; Q03/N4 "statically resolvable import ... aliases". A star import of a known module is statically
  resolvable. (`from pytest import skip as s; s('x')`, `from pytest import mark; @mark.skip`, `import pytest as p` are all caught.)
- Actual:

      base: import pytest\n\ndef test_a(): assert 1 == 1
      candidate adds: from pytest import *\ndef test_b():\n    skip('x')
      --- star-import-skip: exit 0

Also (same family, lower value): `# pragma no cover` (no colon) and `# PRAGMA: NO COVER` are honored by coverage.py's default exclusion regex but not matched by the guard
(`--- pragma-nocolon: exit 0`, `--- pragma-upper: exit 0`); coverage is not configured in this repository, so this is context only.

---

## H1-R1-L2-9  [hostile-input / diagnostics completeness]  MINOR
Only the first removed existing unit is reported as TEST_CHANGE (Q15).
`differences()` reports `TEST_CHANGE` once per file for removed existing units (only the first unmatched old unit is reported), not once per removed construct.

- Location: `tools/h1/syntax.py:168-177`.
- Expected: Q15 "Report every distinct (path,line,rule) violation"; AC6 "Removed constructs use their base-file line".
- Actual: deleting `test_a` (line 1) and `test_c` (line 9) of a three-test file yields TEST_CHANGE only for line 1 (ASSERTION_CHANGE is reported for both):

      --- delete test_a and test_c: exit 1
      "tests/test_a.py":1: TEST_CHANGE
      "tests/test_a.py":2: ASSERTION_CHANGE
      "tests/test_a.py":10: ASSERTION_CHANGE
      --- delete whole file with 3 tests: exit 1
      "tests/test_a.py":1: TEST_CHANGE   (+ ASSERTION_CHANGE lines 2, 6, 10)

---

## Probes that produced no finding (for the NO-CANDIDATES record of the remaining classes)
Python: deep parentheses (1000) -> exit 2; 5000-digit int literal -> exit 2; 20000-term binop chain -> exit 2; NUL -> exit 2; Latin-1 cookie and BOM -> exit 0;
full-width/NFD identifiers (Python NFKC-normalizes identifiers, behaviour identical); CJK path and path with newline + ESC (JSON-escaped, no raw control char);
invalid-UTF-8 path bytes rendered as `\udcff`; `from pytest import skip as s`, `mark.skip`, `pytestmark`, `importorskip`, `xfail` markers, `except Exception/BaseException`,
tuple/nested-tuple/alias/builtins-alias/`except*` handlers, `Ｅxception` (normalized to Exception) all flagged; quoted `'# type: ignore'` strings and docstrings not flagged.
Node: `test.skip`, `{skip:true}`, `{'skip':..}`, computed keys, `t.skip()`, `it as zz` alias, namespace import, quoted `'test.skip(x)'` string (not flagged), BigInt, Korean titles,
`.mjs` BOM/CRLF, 3000-deep array -> exit 2, hashbang/ES2023 regex `v` flag/import attributes -> exit 2 (ES2022 limit, as documented).
CLI: `--ba`, `--stat`, `--he`, `--appr`, `check.py --stat` -> exit 2 INPUT_INVALID; `--base=`, `--base=-x`, `--head=`, `--head HEAD:tools`, `--head 'HEAD^{tree}'` -> exit 2.
Approval: NFC path approved as NFD -> not matched (as required by Q08/R73); NFC as NFC -> exit 0.
Also noted, not reported: `Node counts` regex `([\d.]+)` followed by `float()` can raise `ValueError` for `ℹ duration_ms 1.2.3`, but only Node's own final block can produce it.
