# H1 round 4 — merged candidates

Review head `aca807d` (product files unchanged since `54bf323`; HEAD is now `bf31598`, `.scratch`-only commits). Baseline `4403f6c`.
Source hunter files (full probe detail, verbatim outputs): `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md` in this directory.
8 candidates: 3 MAJOR, 5 MINOR (proposed). No votes in this file.

## Baseline check (step 2)
`git ls-tree -r 4403f6c` has no `tools/h1/**` and no `tools/check_test_integrity.py`: the guard is new in H1, so no guard defect can be present at the baseline. C8 is a doc claim that was true at the baseline (`git show 4403f6c:tools/check.py` line 62 has `--maxfail=1`; `git show 4403f6c:implementation-roadmap/gap-analysis.md` lines 29 and 48 state it), so it is not pre-existing either. **PRE-EXISTING: 0 of 8.**
Regression reference where relevant: round-3 head `bfa2fa8`.

## Decided-list screening
No candidate duplicates a decided entry. Closest relations (new evidence stated per candidate): C3 vs H1-R2-C4 (ACCEPT r2; new = regression introduced by the round-3 correction for some import spellings), C5 vs H1-R1-C7/H1-R2-C1 (skip/suppression spellings; new = comment-marker case/colon variants, not skip spellings), C6 vs H1-R3-C5 (rule-scoped diagnostics; new = generic TEST_CHANGE is emitted next to the specific rule and blocks specific-only approval), C8 vs H1-R1-C8 (docs/development.md, README, user-guide; new = `implementation-roadmap/gap-analysis.md` and its `.tmpl`). Nothing dropped.

---

## C1 — Node test title that is not a string literal is read as an options object; ordinary new tests refused SUPPRESSION_ADDED
- Lens(es): L2 (H1-R4-L2-1), L3 (H1-R4-L3-1). Tags: hostile-input, behaviour-change (regression vs `bfa2fa8`). Proposed severity: MAJOR.
- Location: `tools/h1/parser.mjs:32-36` (`testOptions`), used at `tools/h1/parser.mjs:121-122`; introduced by `91c96be` (round-3 C3 "inspect both recognized Node options positions").
- Expected: AC2 additive ordinary tests are allowed (exit 0); AC3/N4 flag skip/todo/only options whose value is not literal `false` and unknown option expressions. A title is not an options expression; an explicit `{skip:false}` in argument 1 must not be dropped. At `bfa2fa8` these inputs exit 0.
- Actual: `testOptions` returns argument 0 whenever it is not a function and not a string `Literal`; template-literal, concatenated, identifier, member, numeric titles and callbacks passed by reference become "unknown options" → SUPPRESSION_ADDED.
- Reproductions (verbatim from hunters):
  ```
  L2 probe (header: import test, {describe,it} from 'node:test'):
  template title        r3: []   r4: [('tests/a.test.mjs', 2, 'SUPPRESSION_ADDED')]
  identifier title      r3: []   r4: [('tests/a.test.mjs', 3, 'SUPPRESSION_ADDED')]
  member title in loop  r3: []   r4: [('tests/a.test.mjs', 2, 'SUPPRESSION_ADDED')]   (for (const c of [..]) { test(c.name, ()=>{}); })
  concat title / it identifier title / subtest template (await t.test(`sub`, ()=>{})) / describe template / mock.fn(impl ident.): r3: []  r4: SUPPRESSION_ADDED
  CLI (isolated repo; tests/d.test.mjs = import test from 'node:test'; for (const c of ['a','b']) test(c, () => {}); test(`tpl ${1}`, () => {});)
  r4: "tests/d.test.mjs":2: SUPPRESSION_ADDED ...   "tests/d.test.mjs":3: SUPPRESSION_ADDED ...   exit 1      r3: exit 0
  Real repo file: appending test(`another ${1}`, () => assert.ok(true)); to a copy of tests/client/api.test.mjs (line 27 already uses a template title)
  gives r3: []  r4: [('tests/client/api.test.mjs', 72, 'SUPPRESSION_ADDED')]; same test with a string-literal title gives [].
  L3 CLI: base `import {test} ...; test('existing', () => assert.equal(1, 1));`, candidate adds `for (const n of [1, 2]) test(`extra case ${n}`, () => assert.equal(n, n));`
  == bfa2fa8  exit=0
  == aca807d  "tests/client/new.test.mjs":4: SUPPRESSION_ADDED: Restore the change or request exact product-owner approval; agents cannot grant it.  exit=1
  Review lead's own repro at aca807d (isolated repo, base `import test from "node:test"; test("a", ()=>{});`, appended `for (const c of ["x","y"]) test(c, ()=>{});`):
  "tests/a.test.mjs":3: SUPPRESSION_ADDED: ...   rc=1
  ```
- PRE-EXISTING: no (guard new in H1; regression relative to `bfa2fa8`).
- All instances: every non-string-literal first argument of `test/it/describe/context` and subtest `t.test` (template literal with or without substitutions, `'a'+'b'`, `1`, Identifier, MemberExpression, call); `for`/`forEach`-generated tests in named/default/namespace/CJS import styles; `test(f)` callback by reference; dropped explicit options `test(`n`, {skip:false}, fn)`, `it(`z`, {skip:false}, fn)`, `t.test(`z`, {skip:false}, fn)`. Related sub-instance present at BOTH `bfa2fa8` and `aca807d` (same cause, any call under the `test` API namespace treated as a test definition): `mock.method(obj,'m')`, `mock.getter(obj,'m')` → SUPPRESSION_ADDED in named/namespace/CJS styles. Controls clean: string-literal titles, `test('a',{skip:false},fn)`, `mock.fn(()=>1)`, `mock.timers.enable({...})`; still correctly flagged: `test('n',{skip:true},fn)`.

## C2 — Default/`{test}`-import and CommonJS `describe`/`context` no longer recognised as suites; additive tests inside them refused TEST_CHANGE
- Lens(es): L2 (H1-R4-L2-2), L3 (H1-R4-L3-2). Tags: behaviour-change, registry-drift (regression vs `bfa2fa8`; accepted R96/C11 behaviour). Proposed severity: MAJOR.
- Location: `tools/h1/js_names.mjs:101` (`suiteCall` requires `value.members.length===1`) with `tools/h1/js_names.mjs:65-68` (`imported` gives default import, `{test}` import and every `require('node:test')` the members `['test']`, so `test.describe` resolves to `['test','describe']`); consumers `tools/h1/parser.mjs:52` (`collect`) and `:72` (`executable`); introduced by `e53c665` (round-3 C11).
- Expected: Q04/AC2/R96 — an independent test added inside an existing describe construct is additive (describe is split into shell + body units). At `bfa2fa8` the matcher `test\.(describe|context)$` matched these spellings and exit was 0. C11 asked only to stop lookalike names matching.
- Actual: describe body treated as one opaque unit; adding a test inside changes it → TEST_CHANGE.
- Reproductions:
  ```
  base:      import test from 'node:test';  test.describe('s', ()=>{ test('a', ()=>{}); });
  candidate: same plus test('b', ()=>{}); inside the callback
  r4: "tests/a.test.mjs":2: TEST_CHANGE ... exit 1        r3: exit 0
  base:      const {describe,it}=require('node:test'); describe('s', ()=>{ it('a', ()=>{}); });
  candidate: same plus it('b', ()=>{}); inside the callback
  r4: "tests/c.test.cjs":2: TEST_CHANGE ... exit 1        r3: exit 0
  L3: base `import {test} from 'node:test'; test.describe('group', () => { test('a', () => {}); });` + test('b') inside:
  == bfa2fa8 exit=0   == aca807d "tests/client/g.test.mjs":2: TEST_CHANGE: ...  exit=1
  With `// type: ignore[x]` on the describe (R96): extra ('tests/a.test.mjs', 3, 'TEST_CHANGE') appears at r4 for default+member, cjs-destructure,
  cjs-default, cjs-ns-alias (const nt=require('node:test'); nt.describe), test.context; named, namespace and aliased named imports unchanged.
  ```
- PRE-EXISTING: no.
- All instances: `import test from 'node:test'` then `test.describe`/`test.context`; `import {test} from 'node:test'` then `test.describe`; `const test = require('node:test')` / `const nt = require(...)` then `.describe/.context`; `const {describe,it}=require('node:test')` (`.cjs` and `.js`), `const {describe:d,it}=require(...)`; `const test=require('node:test'); const {describe,it}=test;`; `import test from 'node:test'; const {it,describe}=test;`. Controls fine: `import {describe,it}`, `import {context as describe}`, `import * as nt`.

## C3 — `process.exit` inside an added describe/context callback is not detected for the same spellings (regression of H1-R2-C4)
- Lens(es): L2 (H1-R4-L2-3). Tags: hostile-input (closed-scope clause 5), behaviour-change (regression vs `bfa2fa8`). Proposed severity: MAJOR.
- Same root cause as C2: `tools/h1/parser.mjs:72-74` (`executable` descends suite callbacks only when `resolved.suiteCall(n.callee)`) with `tools/h1/js_names.mjs:101`. Kept separate because the symptom is a missed detection (false negative) rather than an over-refusal.
- Expected: contract closed scope clause 5 and R98/R101 — a listed termination site reachable at definition/collection time → TEST_CHANGE; a describe callback runs at collection. New evidence vs H1-R2-C4 (ACCEPT r2): the round-3 head detected these spellings; the round-3 correction removed detection.
- Actual: callback body not marked executable; listed call ignored; exit 0.
- Reproduction (base has an existing describe; candidate appends `X('z', ()=>{ process.exit(0); });`):
  ```
  named                        r3: [('tests/a.test.mjs', 4, 'TEST_CHANGE')]  r4: [('tests/a.test.mjs', 4, 'TEST_CHANGE')]
  default (test.describe)      r3: [('tests/a.test.mjs', 4, 'TEST_CHANGE')]  r4: []
  cjs-destructure (describe)   r3: [('tests/a.test.cjs', 4, 'TEST_CHANGE')]  r4: []
  cjs-default (test.describe)  r3: [('tests/a.test.cjs', 4, 'TEST_CHANGE')]  r4: []
  ```
  r4 exits 0 with no violation.
- PRE-EXISTING: no.
- All instances: the C2 spellings for `describe` and `context`; `process.reallyExit` and destructured `exit` in these callbacks share the path.

## C4 — Module-level `except E as NAME` rebinding a baseline name is accepted without TEST_CHANGE
- Lens(es): L1 (H1-R4-L1-1). Tags: spec-intent, test-gap. Proposed severity: MINOR. Scope risk: closed-scope clause 3 does not list except-as; the voters decide whether AC2's general rebinding wording covers it.
- Location: `tools/h1/syntax.py:150-170` (`executed()` binds Name Store, import and match-capture names but has no `ast.ExceptHandler.name` branch); `tools/h1/python_names.py:229` only records it as a lexical declaration; `tools/h1/syntax.py:238` handles the handler only for broad-type detection.
- Expected: AC2/N3 — added code that rebinds a baseline binding needs approval; the sibling forms (loop, with, walrus, import-as, match capture, annotated) are refused.
- Actual: exit 0, no violation, for `pytest`, `CONFIG`, `helper` and `except*`.
- Reproduction (base = `import pytest / CONFIG={'a':1} / def helper() / def test_a()`; candidate appends; `python tools/check_test_integrity.py --repo D --base B`):
  ```
  append: try:\n    raise ValueError\nexcept ValueError as pytest:\n    pass      -> exit 0 (no output)
  append: try:\n    pass\nexcept ValueError as CONFIG:\n    pass                      -> exit 0
  append: try:\n    raise ValueError\nexcept ValueError as helper:\n    pass     -> exit 0
  append: try:\n    raise ValueError\nexcept* ValueError as helper:\n    pass    -> exit 0
  controls (same base): `for pytest in []: pass`, `(pytest:=1)`, `with nullcontext() as pytest: pass`, `match 1:\n case pytest:`, `type helper = int`, `import os.path as helper` -> exit 1 TEST_CHANGE each
  Review lead's own repro at aca807d: base `import pytest\nCONFIG={"a":1}\ndef helper(): pass\ndef test_a(): assert 1==1`, appended the first block: rc=0, only "comparison base=... head=working-tree-and-index".
  ```
- PRE-EXISTING: no.
- All instances: Python `ExceptHandler.name` at module/class/conditional level (the four probes). Node `catch (x)` parameters are block-local and clean. (L3 listed except-as replacement of recognised APIs among same-at-both-commits probes without stating its result; no conflicting output was recorded.)

## C5 — Suppression-comment marker regex misses coverage.py-honoured spellings (and no-substitution template member names)
- Lens(es): L2 (H1-R4-L2-4). Tags: text-unicode. Proposed severity: MINOR. Scope-borderline: the spec spells the marker `pragma: no cover`; this is a missed-match instance of R64 ("whitespace/embedded variants"), not a new mechanism.
- Location: `tools/h1/syntax.py:243` and `tools/h1/parser.mjs:130` (`\b(?:pragma\s*:\s*no\s*cover|type\s*:\s*ignore)\b`, case-sensitive, colon required).
- Expected: AC3/R64 — added `pragma: no cover` comments (with whitespace variants) are SUPPRESSION_ADDED. coverage.py's default exclusion pattern is `#\s*(pragma|PRAGMA)[:\s]?\s*(no|NO)\s*(cover|COVER)`.
- Actual (candidate line `x = 1  <comment>` added to a clean file, r4):
  ```
  '# pragma: no cover'  -> SUPPRESSION_ADDED        '# pragma: nocover' -> SUPPRESSION_ADDED
  '# pragma no cover'   -> []                        '# PRAGMA: NO COVER' -> []
  '# pragma: NO COVER'  -> []                        '# pragma: no coverage' -> []
  '# type: IGNORE' -> [] (type checkers are case-sensitive)  '# type: ignored' -> [] (correct)
  ```
  The three empty rows `pragma no cover`, `PRAGMA: NO COVER`, `pragma: NO COVER` are honoured by coverage.py. `\b` differs between engines next to CJK (Python `re` treats CJK letters as word characters, JS does not): `# 注type: ignore` is `[]` in Python files.
- JS side, same class (report only if a no-substitution template literal counts as a literal computed member, closed-scope clause 1/2): ``test[`skip`]('x', ()=>{})``, ``t[`skip`]()``, ``process[`exit`](0)`` → `[]`, whereas `test['skip']` is detected.
- PRE-EXISTING: no.
- All instances: the three Python/JS comment spellings above; the three template-literal member forms.

## C6 — Generic `TEST_CHANGE` is emitted next to the specific assertion/exception/parameter rule, so a specific-only approval does not clear the change
- Lens(es): L4 (H1-R4-L4-2). Tags: registry-drift. Proposed severity: MINOR. The hunter notes the contract is ambiguous (AC2 says body edits require approval; R60 says "TEST_CHANGE (or more-specific assertion rule)").
- Location: `tools/h1/syntax.py:differences()` emits the unit-level TEST_CHANGE plus the structural rule; `tools/h1/guard.py:60-61` requires a separate grant per rule.
- Expected (contract): R01–R07, R26, R37 expect `ASSERTION_CHANGE`; R27 `EXCEPTION_GUARD_CHANGE`/`PARAMETER_CHANGE`/`TEST_CHANGE` "respectively"; R60 "Exit 1 TEST_CHANGE (or more-specific assertion rule)"; R32 (as replaced by N1) an exact approval covering the one changed assertion gives exit 0; AC5 approvals apply only to exact covered changes and "may cover any listed rule"; R81 expects exactly two diagnostics (ASSERTION_CHANGE and SUPPRESSION_ADDED once each).
- Actual: three diagnostics for R81; an approval covering only ASSERTION_CHANGE still fails with TEST_CHANGE.
- Reproduction (`tests/h1_support.py::Repo`, `PYTHONDONTWRITEBYTECODE=1`, synthetic repo `tests/test_case.py = "def test_case():\n    assert x == 1\n"`; probe `.../scratchpad/l4/appr.py`):
  ```
  unapproved                     [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')]     # assert x == 1 -> assert x == 2
  ASSERTION_CHANGE-only approval [(1, 'TEST_CHANGE')]                              # still refused
  raises removed                 [(2, 'TEST_CHANGE'), (3, 'EXCEPTION_GUARD_CHANGE')]
  param narrowed                 [(2, 'PARAMETER_CHANGE'), (3, 'TEST_CHANGE')]
  CLI, `assert 1 == 1` -> `assert 1`, --base HEAD~1 --head HEAD:
  "tests/test_a.py":1: TEST_CHANGE: ...
  "tests/test_a.py":2: ASSERTION_CHANGE: ...
  rc=1
  ```
  `tests/test_h1_guard.py` checks only set inclusion and its approval helper defaults to `rules=RULES`, so no test exercises a rule-specific approval.
- PRE-EXISTING: no.
- All instances: assertion edit, `pytest.raises` removal, parametrize narrowing, R81 type-ignore + weakened assertion.

## C7 — Termination via lambda default nested in a function, bare `@sys.exit` decorator and `metaclass=sys.exit` not flagged although docs list those sites
- Lens(es): L4 (H1-R4-L4-3). Tags: doc-drift / registry-drift. Proposed severity: MINOR, low confidence, edge of the closed scope.
- Location: `tools/h1/syntax.py:executed` (termination recognised only on `ast.Call` nodes; `headers()` covers only def and class headers).
- Expected: contract clause 5 ("Detect direct sys.exit, os._exit, raise SystemExit, os.exec* ... Inspect module/class conditional branches, decorators, bases/metaclass expressions, annotations, defaults and class fields/static blocks"); `docs/development.md` termination row ("...bases/metaclasses, annotations/defaults and class fields/static blocks are inspected conservatively, including the listed sites nested in functions").
- Actual (base has `import os/sys/pytest` and a passing test; guard prints only `comparison ...`, rc 0):
  ```
  d11: def f():\n    g = lambda x=sys.exit(): 1    -> not flagged
  e1:  @sys.exit\ndef f(): pass                  -> not flagged
  e2:  class K(metaclass=sys.exit): pass          -> not flagged
  controls flagged: d1 `def f():\n    def inner(x=sys.exit()): pass` TEST_CHANGE line 8;  d10 module-level `lambda x=sys.exit(): 1` TEST_CHANGE line 7
  ```
- Caveat: under D6/E2 a new mechanism is not required; if "decorators/metaclass" means call expressions only, the doc should say so. JS equivalents all passed.
- PRE-EXISTING: no.
- All instances: d11, e1, e2.

## C8 — Roadmap pages still state the shared check runs pytest with `--maxfail=1`
- Lens(es): L4 (H1-R4-L4-1). Tags: doc-drift. Proposed severity: MINOR.
- Location: `implementation-roadmap/gap-analysis.md:29` and `:48`; same text in `implementation-roadmap/source/gap-analysis.md.tmpl:29` and `:48`.
- Expected: spec Requirement 4 / AC10 removed `--maxfail=1`; `docs/development.md:52` was updated. Present-tense statements about the shared check must match `tools/check.py:95-96` (`--maxfail=0 --continue-on-collection-errors`). The rows say "Historical planning evidence" only about the inherited run's results, not about what `tools/check.py` runs.
- Reproduction:
  ```
  $ git grep -n -e '--maxfail=1' -- implementation-roadmap/gap-analysis.md tools/check.py
  implementation-roadmap/gap-analysis.md:29:| Test baseline | [tools/check.py](../tools/check.py) runs pytest with `--maxfail=1`; ...
  implementation-roadmap/gap-analysis.md:48:The shared check runs pytest with `--maxfail=1`. As historical planning evidence, ...
  $ git grep -n -e 'maxfail' tools/check.py
  tools/check.py:96:        '--maxfail=0', '--continue-on-collection-errors'], cwd=root))
  ```
  Baseline: `git show 4403f6c:tools/check.py` line 62 had `--maxfail=1`, so the doc was true then.
- PRE-EXISTING: no (doc true at the baseline; drift introduced by H1).
- All instances: `gap-analysis.md:29`, `:48`; `source/gap-analysis.md.tmpl:29`, `:48`. `plan.json` and `specs/01-stable-verification-clock.md` describe the S01 scope and are unaffected.

---

## Summary table
| ID | Lens | Tag | Proposed severity | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L2, L3 | hostile-input / behaviour-change | MAJOR | no |
| C2 | L2, L3 | behaviour-change / registry-drift | MAJOR | no |
| C3 | L2 | hostile-input / regression of H1-R2-C4 | MAJOR | no |
| C4 | L1 | spec-intent / test-gap | MINOR | no |
| C5 | L2 | text-unicode | MINOR | no |
| C6 | L4 | registry-drift | MINOR | no |
| C7 | L4 | doc-drift / registry-drift | MINOR | no |
| C8 | L4 | doc-drift | MINOR | no |
