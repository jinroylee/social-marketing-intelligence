# H1 round 3, hunter L3 (composition and regression)

Review head `bfa2fa8` (non-scratch tree identical to the checked-out HEAD). Before-state for regressions is `4b9fcdf` (round-2 review head). The guard did not exist at `4403f6c`, so the before/after diff is 4b9fcdf vs bfa2fa8. Every probe ran the real `tools/check_test_integrity.py` (or `tools/h1/parser.mjs`, `tools/h1/syntax.py`) from detached worktrees (since removed) against synthetic Git repositories. No database test, no live call, no real trust store, no full-suite rerun.

Probes that found nothing (so the lead can discount them): 70 real history commits of `tests/` compared 4b9fcdf vs bfa2fa8 (only two diagnostics moved, both inside existing-test edits that are flagged either way); every pre-H1 `tests/**` file treated as a new file, identical output (6 lines both); 448 lexical-local controls (8 binder shapes x 25 baseline names x every real test file) clean; 1,500 stdlib and site-packages files plus 40 hand-written ES/Python syntax samples produced no traceback; 33 ES2022 syntax samples parse in both versions; R94, R97 and R98 controls behave as the contract says.

---

## H1-R3-L3-1  Exponential time in the Node name resolver
- Class: composition-order / hostile-input regression. Severity: MAJOR.
- Location: `tools/h1/js_names.mjs:43-45` (`name`): the `MemberExpression` branch evaluates `name(n.object)` twice (`name(n.object)?name(n.object)+...`). New in the 4b9fcdf..bfa2fa8 diff; the replaced code in `parser.mjs` called it once.
- Expected: AC6/Q10/R15 and N3: monitored input that is within the documented limits (8 MiB) gives a diagnostic or a bounded INPUT_INVALID, never an unbounded wait. Round-2 behaviour (single call) was linear.
- Actual: time doubles with every `.member` or literal `[0]` of a pure member chain. An 80-byte line stalls the guard (and therefore `tools/check.py`, which runs the guard first).
- Reproduction (`echo "const x = a.b.b...;" | node tools/h1/parser.mjs .mjs`, depth = number of `.b`):

```
depth=20 4b9fcdf 0.06s   bfa2fa8 0.26s
depth=24 4b9fcdf 0.08s   bfa2fa8 3.63s
depth=26 4b9fcdf 0.08s   bfa2fa8 15.36s
depth=28 4b9fcdf 0.07s   bfa2fa8 60.08s      (about x2 per level: depth 32 about 16 min, depth 40 about days)
```
  End to end through the guard (new file `tests/chain.test.mjs` containing `const x = a` + `.b`*24 + `;`):
```
4b9fcdf  exit 0  0.3 s
bfa2fa8  exit 0  4.5 s      (depth 28 about 60 s)
```
  The same blow-up applies to computed literal chains: `const z = a` + `[0]`*20 takes 0.32 s vs 0.06 s.
- Every instance of the class: only the Node `name` helper recurses twice. Python `Names.name` (`python_names.py:86-103`) calls its base once (probed: 200-deep attribute chain 0.01 s). Python alias chains of about 330 or more hops hit `RecursionError`, which `syntax()` maps to INPUT_INVALID; that is the documented result, so it is not a finding.

## H1-R3-L3-2  Assertion and exception-guard rule lost for receivers the new name resolver cannot spell
- Class: behaviour-change. Severity: MINOR (the edit is still refused as TEST_CHANGE, but under the wrong rule, and approvals are rule-scoped).
- Location: Python `tools/h1/python_names.py:103` (`return base + '.' + node.attr if base else ''`) consumed at `tools/h1/syntax.py:192-195` (`.raises`, `.assert*` by suffix); Node `tools/h1/js_names.mjs:43` (`'@local:'+n.name` for non-root identifiers) consumed at `parser.mjs` (`target === 'assert' || target.startsWith('assert.')`).
- Expected: R26/R27/R37 and AC2: removing or weakening an existing assertion or `raises`/`throws` is `ASSERTION_CHANGE` / `EXCEPTION_GUARD_CHANGE` (existing detection was not asked to shrink in round 2; the correction was about additive evasion and lexical locals).
- Actual: forms that 4b9fcdf classified are no longer recorded as assertions/raises:
  - Python: an assertion call whose receiver is a call, subscript-of-call or other non-name expression (old `name()` returned `'' + '.' + attr`, new returns `''`).
  - Node: `assert` bound inside a function (not at module level) from `require('assert')` (no `node:` prefix), from `await import(...)`, or received as a parameter (`function check(assert){...}`).
- Reproduction (4b9fcdf vs bfa2fa8, synthetic base/candidate pairs, diagnostics trimmed):

```
[Py  m.method().assert_called_once_with(1) removed]
  4b9f: tests/test_a.py:4 TEST_CHANGE, tests/test_a.py:7 ASSERTION_CHANGE
  bfa2: tests/test_a.py:4 TEST_CHANGE
[Py  self.cases()[0].assertEqual(1,1) removed]      4b9f: TEST_CHANGE + ASSERTION_CHANGE   bfa2: TEST_CHANGE
[Py  (self or self).assertEqual(1,1) removed]       4b9f: TEST_CHANGE + ASSERTION_CHANGE   bfa2: TEST_CHANGE
[Py  (lambda: pytest)().raises(ValueError) removed] 4b9f: TEST_CHANGE + EXCEPTION_GUARD_CHANGE   bfa2: TEST_CHANGE
[cjs fn-scope  const assert=require('assert'); assert.equal(f(),1) -> assert.ok(f())]
  4b9f: TEST_CHANGE + ASSERTION_CHANGE      bfa2: TEST_CHANGE
[cjs fn-scope  require('assert'); assert.throws(()=>f()) -> f()]
  4b9f: TEST_CHANGE + EXCEPTION_GUARD_CHANGE   bfa2: TEST_CHANGE
[cjs  function check(assert){assert.equal(f(),1)} -> assert.ok(f())]
  4b9f: TEST_CHANGE + ASSERTION_CHANGE      bfa2: TEST_CHANGE
[mjs  const {default: assert} = await import('node:assert/strict') inside a test, equal -> ok]
  4b9f: TEST_CHANGE + ASSERTION_CHANGE      bfa2: TEST_CHANGE
```
  Controls that stayed the same: `self.assertEqual` removal, module-level `const assert = require('assert')`, function-scope `require('node:assert')`, `const {strict: assert} = require('node:assert')`.
- Why it matters: approvals name rules (AC5). A human shown only TEST_CHANGE can approve a weakened assertion without the ASSERTION_CHANGE row being surfaced or covered.
- Every instance: the two helper modules above (Python non-name receivers; Node non-root `assert` bindings and parameters). No such pattern exists in current `tests/**` (`git grep` of `)\.assert`, `require('assert')`), so exposure is for future tests.

## H1-R3-L3-3  `--rerun` advice is attached to failures `--rerun` cannot fix, and a torn index is never recovered by it
- Class: composition-order / doc-drift (explicit input `--rerun` versus validation order). Severity: MINOR.
- Location: `tools/check_record.py:27-28` (new text), `docs/development.md` "Corrupt or matching-invalid evidence yields RECORD_INVALID ... explicitly use `--rerun` to append a fresh attempt" (changed in this range), with `tools/h1/recording.py:196-215,256-260` (`--rerun` skips `_latest`, runs the child, and only afterwards calls `_index(directory)` inside the index lock).
- Expected: contract R100 requires `--rerun` guidance for the invalid-attempt recovery (source change, launch failure); AC11 says corrupt evidence is not silently overwritten or retested. The new message and the docs sentence promise that `--rerun` appends a fresh attempt for "corrupt or matching-invalid evidence".
- Actual: one catch-all message is printed for every `Invalid`/`OSError`/`ValueError`/`KeyError`/`TypeError`, including cases where `--rerun` repeats the same refusal. For a torn `index.jsonl` tail (R89 shape) each `--rerun` first runs a full check child, writes a log and attempt file, then raises RECORD_INVALID without indexing it, so the advertised remedy loops and spends a full run each time.
- Reproduction (synthetic repo, controlled child, `check_record.py` CLI; index tail torn by 5 bytes after a valid first record):

```
seed record (0, 'RECORDED')                         logs before 1
[]          exit 2 | check_record: RECORD_INVALID: Verify clean committed inputs, trusted context and immutable artifacts; after restoring inputs, use --rerun to append a new attempt. | logs 1
['--rerun'] exit 2 | (same line)                                               | logs 2
['--rerun'] exit 2 | (same line)                                               | logs 3
```
  Other cases printing the same advice where `--rerun` cannot help:
```
check_record.py --base nosuchrev          -> exit 2, same "use --rerun" text
malformed <git-common-dir>/h1-trust/context.json, default and --rerun -> exit 2, same text both times
```
  (A tampered log or latest pointer is recovered by `--rerun`; only the index-format failure, an invalid base and an invalid trust context are not.)
- Every instance: the single `except` in `tools/check_record.py`; the docs sentence in `docs/development.md` (reuse section).

## H1-R3-L3-4  Function-body writes through baseline owners are now refused in ordinary additive tests (Python and Node)
- Class: behaviour-change (possible spec over-reach; contract wording ambiguous, see below). Severity: MINOR.
- Location: Python `tools/h1/syntax.py:123-133` (`mutation`) and `:205-212` (called from the whole-tree `ast.walk`, so it includes function bodies); Node `tools/h1/parser.mjs:93` (`!write:` no longer requires `executed.has(n)`).
- Expected: closed scope clause 4 says recognised API mutation is inspected "also in added function bodies"; clause 5 says ordinary function-body behaviour is "not newly required"; R98 is stated for `os.environ` through a baseline import (its test is module level). H1-R2-C8 closed "writes through an imported module name are flagged in additive code" as intended, but that finding concerned module and class sites. Nothing in the contract or docs says an ordinary new test that assigns into a baseline module-level object is refused (docs row "Python mutation" does not mention function bodies; the Node row does).
- Actual: 4b9fcdf accepted these additive tests; bfa2fa8 refuses them with TEST_CHANGE (baseline `import os`, `CONFIG = {...}`, `def helper`):
```
def test_b():  os.environ["A"]="1"; assert os.environ["A"]     4b9f=0 bfa2=1 TEST_CHANGE
def test_c():  CONFIG["b"]=2; assert CONFIG                    4b9f=0 bfa2=1
def test_d():  sys.modules["fake"]=object()                    4b9f=0 bfa2=1
def test_e():  del CONFIG["a"]                                 4b9f=0 bfa2=1
def test_f():  setattr(helper,"x",1)                           4b9f=0 bfa2=1
def test_p():  helper.calls = 1                                4b9f=0 bfa2=1
Node (baseline const cfg/function helper/import json): test('x',()=>{ cfg.a = 1 }) -> 4b9f=0 bfa2=1
Controls unchanged: CONFIG.update(b=1), local dict writes, monkeypatch.setenv, new-owner writes -> 0
```
- Every instance: the five Python forms above plus the Node `Object.assign`, `Reflect.set`, literal-member and alias writes on baseline module-level owners from inside new function bodies. If the contract intends this, the docs row for Python mutation should say so; if it does not, the function-body arm should be limited to recognised API objects. I report it as a behaviour change the spec text does not clearly ask for.

## H1-R3-L3-5  Python `match` capture patterns are not lexical locals (new instance of accepted class H1-R2-C7)
- Class: behaviour-change (false positive for an independent local; same class as accepted H1-R2-C7, new binder). Severity: MINOR.
- Location: `tools/h1/python_names.py:177-181` (`_visit` declares only `ast.Name` Store/Del and `ExceptHandler.name`); `MatchAs`, `MatchStar` and `MatchMapping.rest` names are never declared, so they resolve to the module owner, then `syntax.py:123-133` records `!owner:<module name>|...`.
- Expected: contract clause 1 (respect lexical scopes) and the C7 correction: a function-local binding named like a baseline module name is not a baseline write; R94/R101 ordinary-addition controls exit 0.
- Reproduction (baseline module has `data = {"a": 1}`; candidate appends a test):

```
def test_m():
    match {"k": object()}:
        case {"k": data}:
            data.attr = 1            4b9f=0  bfa2=1  tests/test_a.py:9: TEST_CHANGE
def test_m2():
    match [1]:
        case [*data]:
            data[0] = 1              4b9f=0  bfa2=1  tests/test_a.py:9: TEST_CHANGE
```
  Control (class attribute named like baseline, written through its own class) exits 0 in both.
- Every instance: `MatchAs`, `MatchStar`, `MatchMapping(rest=...)` binders. The 448 other binder shapes probed (local assign, comprehension, lambda param, for, with, except-as, nested-def param, attribute write on local) are clean, as are the JS block/param/catch/for/switch/class/destructure locals (the only JS diagnostics came from my own mistaken probes that wrote through the first parameter of a `test()` callback, which is the test context and is refused by design).
