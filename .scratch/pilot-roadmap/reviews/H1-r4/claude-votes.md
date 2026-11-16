# H1 round 4 — blind Claude votes

Two fresh voters per candidate (claude-1, claude-2), blind to each other and to hunter debates. Each vote file is reproduced below; per-vote files are in `votes/`.

## C1 — claude-1

### C1 vote (claude-1)

Vote: REAL. Severity: MAJOR. own_repro=true

Cause (tools/h1/parser.mjs:32-36, used at :121-122): testOptions() returns argument 0 whenever it is not a
function and not a string Literal, so a template/identifier/member/concat title is classified as an
"unknown-options" expression -> SUPPRESSION_ADDED. A title is not an options object; with such a title the
real options argument (arg 1) is also never inspected.

Own repro (isolated repo; base `import test from "node:test"; test("a", ()=>{});`, candidate appends
`for (const c of ["x","y"]) test(c, ()=>{});`, test(`tpl ${1}`, ()=>{}); test(`n`, {skip:false}, ()=>{});`),
`python3 tools/check_test_integrity.py --base HEAD~1 --head HEAD --repo <repo>`:
- review head (bf31598 working tree, product files = aca807d):
  "tests/a.test.mjs":3: SUPPRESSION_ADDED ...   ":4: SUPPRESSION_ADDED ...   ":5: SUPPRESSION_ADDED ...   (exit 1)
- round-3 head bfa2fa8 (worktree, tools/node_modules symlinked): only the "comparison base=.. head=.." line, exit 0
- control at both heads: appended test(`n`, {skip:true}, ()=>{}) -> ":6: SUPPRESSION_ADDED" (still correctly flagged).

Requirement: H1 AC2 (additive ordinary tests allowed, exit 0) vs AC3/N4 (flag skip/todo/only not literal false,
unknown options expressions). A computed/loop-generated title is an ordinary additive test, not an options
expression; r3 accepted it, r4 refuses it with a message telling the agent to seek product-owner approval.
Reachable on common Node idioms (for/forEach-generated tests, template-literal titles; the repo's own
tests/client/api.test.mjs already uses a template title). Regression from the round-3 C3 correction (91c96be).
Not PRODUCT DECISION: spec says ordinary additive tests pass; only options position 0 vs 1 depends on arg shape.

jsonl:

## C1 — claude-2

### C1 vote (claude-2)

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence (isolated repos, base `import test from "node:test"; test("a",()=>{});`, `check_test_integrity.py --base HEAD`; round-3 = detached worktree bfa2fa8, removed afterwards):
- Appended `test(`tpl ${1}`, ()=>{});`            bfa2fa8 rc=0   review head: "tests/a.test.mjs":3: SUPPRESSION_ADDED rc=1
- Appended `for (const c of ["x","y"]) test(c, ()=>{});`   bfa2fa8 rc=0   head: :3 SUPPRESSION_ADDED
- Appended `test("a"+"b", ()=>{});`                 bfa2fa8 rc=0   head: :3 SUPPRESSION_ADDED
- Appended `test(`n`, {skip:false}, ()=>{});`       bfa2fa8 rc=0   head: :3 SUPPRESSION_ADDED (explicit literal-false options ignored)
- Control: appended `test("b", ()=>{});`            head rc=0 (string-literal titles clean)
- Real file: HEAD copy of tests/client/api.test.mjs (line 27 already uses a template-literal title) plus appended
  `test(`another ${1}`, () => assert.ok(true));`    bfa2fa8 rc=0   head: "tests/api.test.mjs":72: SUPPRESSION_ADDED rc=1
- Cause: tools/h1/parser.mjs:32-36 `testOptions` returns argument 0 whenever it is not a function or string Literal, so line 121-122 emits unknown-options.

Judgement: the r3 fix (91c96be) is right to inspect argument 0 when it could be an options object (probe: `const o={skip:true}; test(o, fn)` passes at bfa2fa8, is flagged at head;
contract line 72 "Unknown option expressions fail conservatively", H1-R3-C3). So Identifier/MemberExpression/call titles being flagged is the contract's conservative rule,
arguably tolerable (generated tests via `for` are a policy question). But TemplateLiteral, `+`-concatenation and non-object literals can never be an options object, and the
repo's own tests already use template titles (tests/client/api.test.mjs:27, freshness.test.mjs:57). Refusing them breaks AC2 (additive ordinary test, exit 0) and
R08/R36-style additive tests, and `test(`n`,{skip:false},fn)` is refused although AC3 says literal false is not a suppression. Regression vs bfa2fa8, reachable, no pre-existing cause.
The fix is to treat arg 0 as options only if it is an Object/Identifier/Member/Call/etc. that can be an object, not Template/Binary/non-object Literal.
Not a duplicate of H1-R3-C3 (that is the opposite direction: missing detection).


## C2 — claude-1

### C2 vote (claude-1)
Vote: REAL. Severity: MAJOR. own_repro=true

Evidence (own probe repo outside the repo; `python3 tools/check_test_integrity.py --repo <probe> --base HEAD~1 --head HEAD`; r4 = checked-out HEAD, r3 = worktree at bfa2fa8 with tools/node_modules symlinked):
- Base/candidate pairs adding an independent `test('b')`/`it('b')` inside an existing describe:
  - tests/a.test.mjs: `import test from 'node:test'; test.describe('s', ...)`
  - tests/c.test.cjs: `const {describe,it}=require('node:test'); describe('s', ...)`
  - tests/n.test.mjs: `import {test} from 'node:test'; test.describe('s', ...)`
  - tests/ok.test.mjs (control): `import {describe,it} from 'node:test'`
- r4 output: `"tests/a.test.mjs":2: TEST_CHANGE`, `"tests/c.test.cjs":2: TEST_CHANGE`, `"tests/n.test.mjs":2: TEST_CHANGE`; control ok.test.mjs not flagged; exit 1.
- r3 (bfa2fa8) output: no TEST_CHANGE for any file; exit 0.
- R96 variant (`// type: ignore[x]` above `test.describe`, add `test('b')` inside): r4 emits SUPPRESSION_ADDED (line 2) + extra TEST_CHANGE (line 3); r3 emits only SUPPRESSION_ADDED (line 2).
- Cause: js_names.mjs `suiteCall` requires `value.members.length===1`, but `imported()` gives default import, `{test}` import and every `require('node:test')` the members `['test']`, so `test.describe` resolves to `['test','describe']` and is not a suite.
- Reachability: `node -e "const t=require('node:test');console.log(typeof t.describe)"` prints `function`, so `test.describe` is a real node:test spelling.
- Requirement: contract Q04 ("A new independent ordinary test definition is additive"), AC2, R96 (Node describe construct treated as a region with inside-addition behaviour) and line 72 (describe/context recognised). Legitimate additions are refused with TEST_CHANGE where r3 accepted them: a false-positive refusal of accepted behaviour, regression from round-3 C11, reachable. Wrong result on a reachable covered input -> MAJOR.


## C2 — claude-2

### C2 vote (claude-2)

Vote: REAL. Severity: MAJOR (REVIEW.md: wrong result on a reachable input the contract covers). own_repro=true.

Evidence
- Code: tools/h1/js_names.mjs `imported()` returns ref('api','test',[member??'test']) for node:test, so default import / `{test}` import / every require('node:test') give members ['test']; `test.describe` -> ['test','describe'] (length 2). `suiteCall` requires members.length===1, so these are not suites. parser.mjs `collect` then keeps the describe as one opaque unit.
- Spec: contract Q04/AC2 ("a new independent ordinary test definition is additive") and R96 treat a Node describe construct as split shell+body. Contract line 72 lists describe/context as recognised node:test forms.
- Probe (own, via tests/h1_support.Repo + tools.h1.guard.inspect; base = file with one test in describe, candidate = adds a second test inside the callback). Compared HEAD (product files == aca807d) against git worktree at bfa2fa8 (node_modules symlinked, removed afterwards):
  case                                   bfa2fa8        HEAD
  import test; test.describe             exit 0 []      exit 1 TEST_CHANGE
  import {test}; test.describe           exit 0 []      exit 1 TEST_CHANGE
  const {describe,it}=require (.cjs)     exit 0 []      exit 1 TEST_CHANGE
  const nt=require; nt.describe          exit 0 []      exit 1 TEST_CHANGE
  control import {describe,it}           exit 0 []      exit 0 []
  control import * as nt                 exit 0 []      exit 0 []
- Direction: over-refusal (false TEST_CHANGE on a purely additive test), not a missed suppression; SUPPRESSION_ADDED for the R96 case was not tested by me (relying on the hunter for that detail). Regression is introduced by e53c665 (C11) which narrowed the matcher to length===1 without handling the default/require member shape.
- Reachable: default import and CommonJS destructuring are the standard Node test spellings; node:test exposes describe on the default export.


## C3 — claude-1

### C3 vote (claude-1)
Vote: REAL. Severity: MAJOR. own_repro=true

Evidence:
- Root cause confirmed: tools/h1/js_names.mjs:101 `suiteCall` requires `base==='test' && members.length===1`. A default import / `require('node:test')` binding resolves to `test` + members ['test'] (imported(): `member ?? 'test'`), so `test.describe` has members ['test','describe'] (length 2) and is not a suite call; parser.mjs:72 `executable()` then never descends into the callback, so `executed.has(n)` is false for `process.exit` there (parser.mjs:~84). Named-import `describe` (members ['describe']) and `import * as t` still work.
- Probe (own): base has an existing describe; candidate appends `X('z',()=>{ process.exit(0); });`. Ran tools.h1.syntax.syntax + differences on both sides, at HEAD (r4 product code) and at a detached bfa2fa8 worktree (removed afterwards; acorn via symlink to tools/node_modules):
  r4:  named.mjs [!terminate line 3] [(3,'TEST_CHANGE')]
       default.mjs (test.describe)        [] []
       cjsd.cjs (const {describe}=require) [] []
       cjsdef.cjs (test.describe)          [] []
       default-ctx.mjs (test.context)      [] []
       ns.mjs (import * as t; t.describe)  [!terminate line 3] [(3,'TEST_CHANGE')]
  r3:  all six rows [!terminate line 3] [(3,'TEST_CHANGE')]
- So the round-3 head detected all spellings; round-4 loses detection for default-import/require-default `test.describe|context` and for destructured `describe` from require (cjsd). Regression vs accepted H1-R2-C4 / R101 (termination site in a collection-time describe callback -> TEST_CHANGE); `import test from 'node:test'; test.describe(...)` is the canonical node:test spelling, so reachable. Contract closed-scope clause 5 lists process.exit; R101 requires recognized termination sites to give TEST_CHANGE; named-import detection retained shows intent.
- Same root cause as C2 (over-refusal side); fixing suiteCall to accept the default-import `test.test.describe` identity (or normalising the default member) should fix both.
- Instances: describe and context; process.reallyExit and destructured exit in these callbacks share the path (same executed.has gate).


## C3 — claude-2

### C3 vote (claude-2)

Vote: REAL. Severity: MAJOR. own_repro=true.

Evidence
- Probe: scratchpad c3v/probe.py using tests/h1_support.Repo + tools.h1.guard.inspect; base has an existing describe, candidate appends `X('z',()=>{ process.exit(0); });`. Compared review head (checkout) with a detached worktree at bfa2fa8 (tools/node_modules symlinked, worktree removed afterwards).
- Output (exit_code, violations) r3 -> r4:
  named describe (mjs)      1 TEST_CHANGE -> 1 TEST_CHANGE
  named context (mjs)       1 TEST_CHANGE -> 1 TEST_CHANGE
  default test.describe mjs 1 TEST_CHANGE -> 0 []
  cjs destructured describe 1 TEST_CHANGE -> 0 []
  cjs default test.describe 1 TEST_CHANGE -> 0 []
  control: top-level process.exit(0)       1 TEST_CHANGE -> 1 TEST_CHANGE
  control: function f(){process.exit(0);}  0 [] -> 0 [] (ordinary function body, correctly not required)
- Cause: tools/h1/parser.mjs:72-74 `executable` descends a suite callback only if resolved.suiteCall(callee); tools/h1/js_names.mjs:101 suiteCall requires `value.members.length===1`, so `test.describe` (members ['test','describe'] via default import / require default) and the cjs destructured spelling resolve as non-suite; the callback body is never added to `executed`, so parser.mjs:~131 `executed.has(n)` drops the !terminate binding.
- Requirement: contract closed scope clause 5 (Node process.exit/reallyExit termination sites at definition time; ordinary function-body termination is not required) and R101 (termination sites -> TEST_CHANGE). A describe callback runs synchronously at collection, so it is a definition-time site; r3 detected it and H1-R2-C4 was ACCEPTed. Not a product-intent question; a failing Node suite can be made to exit 0 by one added describe.
- Regression vs bfa2fa8, reachable via the common `import test from 'node:test'; test.describe(...)` and cjs forms. Named-import mjs spelling still detected, so MAJOR rather than BLOCKER.


## C4 — claude-1

### C4 vote (claude-1)

Vote: REAL. Severity: MINOR. own_repro: true.

Reasoning
- AC2 (contract line 12) says "Preserve approval requirements for ... added code that rebinds a baseline binding"; N3 clause 3 lists
  binding forms as "retain existing", but the code already refuses non-listed static binding forms (match capture H1-R3-C8, type alias,
  import-as). `except E as NAME` is the one static Python binding form `executed()` (tools/h1/syntax.py:150-170) omits; no ExceptHandler.name
  branch. Clause 6 excludes dynamic/indirect mechanisms, not a plain syntactic binding, so this is not an excluded new mechanism.
- Not a regression: identical result (rc=0, no violation) at round-3 head bfa2fa8 and at the review head, so the hunter's PRE-EXISTING: no
  is not borne out as a regression, but the gap is within the AC2 wording either way.
- Impact is limited: Python unbinds the `as` name when the handler ends, so the baseline name is deleted rather than silently weakened
  (tests using it fail loudly with NameError). Hence MINOR, not MAJOR.

Own reproduction (base: import pytest / CONFIG={"a":1} / def helper() / def test_a(): assert 1==1; appended text; tools/check_test_integrity.py --repo D --base B at HEAD bf31598 product files = aca807d)
  except ValueError as pytest          -> only "comparison base=... head=working-tree-and-index", rc 0, no violation
  except ValueError as CONFIG          -> same, no violation
  except ValueError as helper          -> same, no violation
  except* ValueError as helper         -> same, no violation
  in-function `except ... as pytest`   -> no violation (correct, local)
  controls: `for pytest in []: pass`   -> TEST_CHANGE (lines 1, 10)
            `import os.path as helper` -> TEST_CHANGE (lines 4, 10)
  round-3 head bfa2fa8, `except ValueError as helper` -> rc=0, no violation (same as now)


## C4 — claude-2

### C4 vote (claude-2)
Vote: REAL. Severity: MINOR. own_repro=true.

Evidence (review head, product files at bf31598 == aca807d; isolated git repo, base `import pytest / CONFIG={"a":1} / def helper() / def test_a(): assert 1 == 1`; run `python tools/check_test_integrity.py --repo D --base base2` with the block appended to tests/test_x.py):
- `try: raise ValueError / except ValueError as pytest: pass`  -> only "comparison base=... head=working-tree-and-index", no violation
- `except ValueError as CONFIG` -> same, no violation
- `except* ValueError as helper` -> same, no violation
- controls: `for pytest in []: pass` -> TEST_CHANGE (lines 1,5); `with open("x") as helper: pass` -> TEST_CHANGE (3,5); `import os.path as helper` -> TEST_CHANGE (3,5)
- `except ValueError as newname` (absent name) -> clean, as expected.

Reasoning: AC2 / N3 say "added code that rebinds a baseline binding" requires approval, stated generally (no form list). Closed-scope clause 3 says "retain existing ... rules" and lists forms, but it is not an exclusion: clause 6's excluded list (eval/exec, computed names, getattr, interprocedural, hooks, abort/kill) names no static binding statement. `except ... as NAME` is an ordinary static Python binding statement, handled by the same walker as every other (def/class/import/walrus/loop/with/match) and it genuinely rebinds the name (and unbinds it at handler end). The omission is an inconsistency in `executed()` (tools/h1/syntax.py ~150-170: no ExceptHandler.name branch), not a new dynamic mechanism, so D5/D6 do not exclude it. Reachability is real but evasion value is low (name is deleted at handler exit), hence MINOR. Alternative reading (clause 3 list is exhaustive, so except-as is out of scope) would make it NOT REAL; I judge AC2's general wording controls.


## C5 — claude-1

### C5 vote (claude-1)
Vote: PRODUCT DECISION (severity if adopted: MINOR). own_repro=true

Own probe (tools.h1.syntax.syntax at HEAD, product files = aca807d; line `x = 1  <comment>` added after a clean test; node parser for JS):
  '# pragma: no cover' -> 1 suppression    '# pragma: nocover' -> 1    '#pragma:no cover' -> 1    '# type:ignore[x]' -> 1
  '# pragma no cover' -> []   '# PRAGMA: NO COVER' -> []   '# pragma: NO COVER' -> []
  '# type: IGNORE' -> []   '# type: ignored' -> []   '# 注type: ignore' -> []
  JS: test['skip']('x',()=>{}) -> [['test.skip',2]];  test[`skip`](...) -> [];  process[`exit`](0) -> [] (process['exit'](0) -> !terminate:process.exit)
All reported outputs reproduce exactly as claimed.

Why not REAL: neither requirement text settles it.
- Comments: ticket Req 1b and AC3/R29 name the marker as `pragma: no cover` / `type: ignore`; R64 asks for "whitespace/embedded variants", with examples #pragma:no cover, # type:ignore[...], embedded after other text (all detected). Colon-less `pragma no cover` and upper-case spellings are coverage.py behaviour, not stated in the spec or contract; type checkers are case-sensitive so `type: IGNORE` is correctly clean. The CJK `\b` divergence is a non-case (`注type` is not the marker).
- Template literals: closed scope clause 2/4/5 say "literal computed members"/"literal computed access". Reading A: any statically known string (a no-substitution template is one) -> real gap, trivial bypass of Node skip/exit detection. Reading B: ESTree `Literal` only (parser.mjs:84 `literal()` is exactly that) -> intended; clause 6 says to document limits rather than extend mechanisms. Nothing in the repo documents either reading.
Two readings: (1) the guard should honour coverage.py's pragma regex and treat static template strings as literals; (2) the guard implements the spec's spelling and ESTree Literal, and the rest is an undocumented limitation. If (1) is chosen, the fix is small (case-insensitive optional-colon regex in syntax.py:243 and parser.mjs:130; accept TemplateLiteral with no expressions in literal()).

## C5 — claude-2

### C5 vote (claude-2)
Vote: REAL. Severity: MINOR. own_repro: true.

Probe (scratch repo, base commit with tests/test_x.py + tests/x.test.mjs; one added line per case; guard run as
`python3 -I tools/check_test_integrity.py --base HEAD~1 --head HEAD`, review head product files):
  Python, added `x = 1  <comment>` inside a new helper:
    '# pragma: no cover'  -> SUPPRESSION_ADDED      '# pragma: nocover' -> SUPPRESSION_ADDED
    '# type: ignore'      -> SUPPRESSION_ADDED
    '# pragma no cover'   -> clean                   '# PRAGMA: NO COVER' -> clean
    '# pragma: NO COVER'  -> clean                   '# type: IGNORE'     -> clean (type checkers are case-sensitive; not a defect)
  Node, added line after `test('a',()=>{})`:
    test['skip']('x',()=>{})   -> SUPPRESSION_ADDED
    test[`skip`]("x",()=>{})   -> clean
    process['exit'](0)         -> TEST_CHANGE
    process[`exit`](0)         -> clean
Cause: tools/h1/syntax.py:243 / tools/h1/parser.mjs:130 regex requires lowercase and a colon; parser.mjs:84 `literal()`
accepts only ESTree Literal, so a no-substitution TemplateLiteral (statically known string) is not treated as literal.

Assessment: the three coverage.py-honoured comment spellings (default exclusion regex accepts [:\s]? and case variants)
actually exclude lines from coverage, so the "add pragma: no cover" evasion (ticket 1b, AC3, R64 "whitespace/embedded
variants") passes silently. The template-literal member forms are statically resolvable and the closed scope says
"literal computed members"; `test['skip']` is detected, `test[`skip`]` is not, with no documented limitation
(docs/development.md and tools/AGENTS.md do not mention it). Reachable only via deliberate evasion, narrow, no data loss,
so MINOR. Caveat: the colon-less/case spellings are outside the ticket's literal marker text, which makes this
borderline; the template-literal half is the stronger part. `# type: IGNORE` and the CJK `\b` point are not defects.


## C6 — claude-1

### C6 vote (claude-1)

Vote: NOT REAL (severity n/a; if upheld at all, MINOR). own_repro=true

Evidence
- Reproduced the mechanics at review head with tests/h1_support.py::Repo (base `assert x == 1` -> `assert x == 2`):
  unapproved            [(1,'TEST_CHANGE'),(2,'ASSERTION_CHANGE')]
  ASSERTION_CHANGE-only [(1,'TEST_CHANGE')]
  both rules approved   []
  TEST_CHANGE-only      [(2,'ASSERTION_CHANGE')]
  R81 shape (`assert x  # type: ignore`): [(1,'TEST_CHANGE'),(2,'ASSERTION_CHANGE'),(2,'SUPPRESSION_ADDED')]
  So the behaviour is as described; the question is whether it contradicts a requirement. It does not.
- AC2 (contract): "Existing executable test-body or test-helper edits also require approval." An edited assertion is an
  edit of an existing test body, so a unit-level TEST_CHANGE is required by AC2 independently of the assertion rule.
- R60: "Exit 1 TEST_CHANGE (or more-specific assertion rule)" explicitly accepts TEST_CHANGE for a modification.
- R26/R37 require ASSERTION_CHANGE/EXCEPTION_GUARD_CHANGE to be emitted: it is. R27 "respectively" requires the named
  rule: it is emitted. Nothing in the contract, ticket or constraints says the rules are mutually exclusive.
- R81 "ASSERTION_CHANGE and SUPPRESSION_ADDED once each" is about no duplicates per rule (test is named
  ..._R81_duplicates); each appears once. An additional TEST_CHANGE does not contradict it.
- AC5/Q14: an approval entry carries a `rules` list and "may cover any listed rule"; the owner grants each rule the change
  triggers. R32 (as replaced by N1) is satisfied: an approval covering the changed assertion (with its rules) gives exit 0.
  Requiring all emitted rules to be covered is the exact-scope behaviour AC5 asks for ("Approval applies only to its exact covered changes").
- REVIEW.md "Not a finding": extra diagnostics.
- Residual: the guard-test helper defaults to all RULES; a rule-specific approval test is absent. That is a test-depth
  observation, not a behaviour difference from a requirement. A reading where ASSERTION_CHANGE alone should clear an
  assertion edit would be a new requirement, not a documented one.


## C6 — claude-2

### C6 vote (claude-2)

Vote: PRODUCT DECISION. Severity if the stricter reading were chosen: MINOR. own_repro=true.

Reproduction at the review head (tests/h1_support.py::Repo, python3 -I, PYTHONDONTWRITEBYTECODE=1, synthetic repo; probe outside the repo):
```
assert edit            [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')]
ASSERT-only approval   [(1, 'TEST_CHANGE')]
TEST-only approval     [(2, 'ASSERTION_CHANGE')]
raises removed         [(2, 'TEST_CHANGE'), (3, 'EXCEPTION_GUARD_CHANGE')]
EXC-only approval      [(2, 'TEST_CHANGE')]
param narrowed         [(2, 'PARAMETER_CHANGE'), (3, 'TEST_CHANGE')]
PARAM-only approval    [(3, 'TEST_CHANGE')]
R81 (assert x == 2  # type: ignore) [(1,'TEST_CHANGE'), (2,'ASSERTION_CHANGE'), (2,'SUPPRESSION_ADDED')]
```
The claimed behaviour is reproduced: the unit-level TEST_CHANGE (syntax.py:319-346, from the ordered-unit comparison) is emitted
next to the specific rule, and grants are per rule (guard.py:60-61), so a specific-only approval does not clear the change.

Why this is not settled by the spec/contract:
- AC2 says existing executable test-body edits "also require approval", and R14 expects TEST_CHANGE for a body edit inside an existing
  test. An assertion edit is both a body edit and an assertion change, so emitting both is consistent with AC2/R14.
- R26/R27/R37 say the guard "emits" the specific rule; they do not say it is the only diagnostic. R60 says "TEST_CHANGE (or
  more-specific assertion rule)", i.e. either label is acceptable. R81 says each of the two rules appears "once each", which holds
  (TEST_CHANGE is a third rule, not a duplicate). No row requires exactly N diagnostics.
- AC5: approval "may cover any listed rule" and is bound to exact path, digests and "listed rules" (docs/development.md:253); the
  tooling's own approval helper defaults to all RULES. The new R32 text ("approval covering the one changed assertion gives exit 0")
  does not say whether covering means all rules emitted for the change or only the most specific one.
Reading A (layered rules; the approver lists every rule the guard reports; fail-closed; current behaviour) is within the text.
Reading B (one diagnostic or one covering rule per change; a specific-only approval must clear it) is also plausible from R32/R60.
No documented requirement is violated on Reading A; the cost is extra approval burden, never a bypass.
Not escalated to REAL because no cited row states B and the failure direction is refusal, not acceptance.

## C7 — claude-1

### C7 vote (claude-1)
Vote: PRODUCT DECISION. Severity if resolved as a gap: MINOR. own_repro=true.

Own repro at review head (throwaway git repos, base has `import os/sys/pytest` + passing test; `uv run --locked python tools/check_test_integrity.py --base B --head HEAD --repo R`):
- d11 `def f():\n    g = lambda x=sys.exit(): 1`  -> only `comparison ...`, rc=0 (not flagged)
- e1  `@sys.exit\ndef f(): pass`                  -> rc=0 (not flagged)
- e2  `class K(metaclass=sys.exit): pass`         -> rc=0 (not flagged)
- controls: d1 nested `def inner(x=sys.exit())` rc=1 TEST_CHANGE :11; d10 module `lambda x=sys.exit()` rc=1 :10;
  e3 `@sys.exit()` rc=1; e4 `metaclass=sys.exit()` rc=1; e5 `class K(sys.exit())` rc=1.
Cause: tools/h1/syntax.py `executed` recognises termination only on ast.Call; the function-nested pass re-walks only def/class headers (`headers()`), not Lambda args.

Why not plain REAL: contract clause 5 / docs/development.md:241 list "decorators, bases/metaclasses, annotations/defaults ... nested in functions" but never name lambdas, and "detect direct sys.exit" is call-shaped; bare `@sys.exit` / `metaclass=sys.exit` is implicit invocation by the language, a new mechanism under D5/D6/E2 (closed scope; no new mechanisms from a new evasion example). Nothing in the spec/constraints settles which reading is intended.
Why not NOT REAL: docs say defaults nested in functions are inspected, and the module-level lambda default is flagged while the same default nested in a function is not (inconsistent with nested def defaults); behaviour is reachable.
Readings: (A) listed sites are syntactic positions: any termination reference/call there counts (lambda defaults, bare decorator, metaclass=) -> code gap, MINOR. (B) listed sites are def/class headers with explicit call expressions only -> code correct, doc should say "call expressions in def/class headers", doc-drift MINOR at most.


## C7 — claude-2

### C7 vote (claude-2)

Vote: REAL. Severity: MINOR (edge of closed scope; low practical reach).

Evidence (own reproduction at checked-out HEAD, product files = review head; temp git repo with base test file importing os/sys/pytest, one passing test; candidate appends the snippet; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base HEAD`):
  d11  def f():\n    g = lambda x=sys.exit(): 1   -> only `comparison ...`, no violation (NOT flagged)
  d10  module-level g = lambda x=sys.exit(): 1   -> "tests/test_case.py":9: TEST_CHANGE (control flagged)
  d1   def f():\n    def inner(x=sys.exit()): pass -> TEST_CHANGE line 10 (control flagged)
  e1   @sys.exit\ndef f(): pass                  -> NOT flagged
  e1c  @sys.exit()\ndef f(): pass                -> TEST_CHANGE line 9 (call form flagged)
  e2   class K(metaclass=sys.exit): pass         -> NOT flagged
  e2c  class K(metaclass=sys.exit()): pass       -> TEST_CHANGE line 9 (call form flagged)
Cause: tools/h1/syntax.py `executed` recognises termination only on ast.Call nodes; bare `@sys.exit` / `metaclass=sys.exit` (which still terminate at definition: sys.exit(f) / sys.exit(name,bases,ns)) are ast.Attribute, and function bodies are not walked, so a lambda default nested in a function is never reached while a nested def's headers are (via the headers() loop).
Requirement: contract clause 5 lists decorators, bases/metaclass expressions and defaults as inspected sites; docs/development.md line 241 says "including the listed sites nested in functions". d11 is inconsistent with d1/d10 on a listed default site; e1/e2 are the same listed sites with the termination name referenced rather than called.
Caveats: lambda is not a def/class header, so d11 sits on the boundary of "ordinary function-body" (exempt per clause 5); e1/e2 could be read as a non-call mechanism excluded by D6/E2. Strongest part is d11 (listed default site, same lexical form flagged at module level and in nested defs); e1/e2 weaker. Fix is either small (flag bare termination names in decorator/metaclass/default sites; walk lambda defaults in function bodies) or a doc clarification that only call expressions count.


## C8 — claude-1

### C8 vote (claude-1)
Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour")
own_repro: true

Evidence:
- `git grep -n maxfail -- implementation-roadmap/gap-analysis.md tools/check.py` at the review head (product files identical to aca807d):
  - gap-analysis.md:29: "[tools/check.py](../tools/check.py) runs pytest with `--maxfail=1`; ..."
  - gap-analysis.md:48: "The shared check runs pytest with `--maxfail=1`. As historical planning evidence, ..."
  - tools/check.py:96: `'--maxfail=0', '--continue-on-collection-errors'], cwd=root))`
- Same text at implementation-roadmap/source/gap-analysis.md.tmpl:29 and :48 (git grep hit).
- The "Historical planning evidence" qualifier in both rows attaches to the inherited run's results (51 passed / 1 failed, stop at first failure), not to the present-tense claim about what tools/check.py runs. Row 29 sentence 1 and row 48 sentence 1 are unqualified present tense, and they are now false.
- Spec AC10/Requirement 4 removed --maxfail=1 from the recorded run; docs/development.md was updated (line 275 states --maxfail=0), the roadmap pages were not. The doc was true at baseline 4403f6c, so the drift is introduced by H1 (not pre-existing).
- Unaffected: plan.json, specs/01-*.md, implementation-sequence.md only mention "without --maxfail" as S01 scope.
- Fix: reword to the past ("previously ran with --maxfail=1; the shared check now uses --maxfail=0 --continue-on-collection-errors") in gap-analysis.md and the .tmpl.


## C8 — claude-2

### C8 vote (claude-2)

Vote: REAL. Severity: MINOR. own_repro: true.

Evidence (own probe at checked-out HEAD bf31598; product files same as review head aca807d):
$ git grep -n maxfail -- implementation-roadmap/gap-analysis.md tools/check.py
implementation-roadmap/gap-analysis.md:29:| Test baseline | [tools/check.py](../tools/check.py) runs pytest with `--maxfail=1`; ...
implementation-roadmap/gap-analysis.md:48:The shared check runs pytest with `--maxfail=1`. As historical planning evidence, the inherited run stopped ...
tools/check.py:96:        '--maxfail=0', '--continue-on-collection-errors'], cwd=root))
- Same two sentences in implementation-roadmap/source/gap-analysis.md.tmpl:29 and :48 (git grep).
- Spec Requirement 4 and contract AC10 forbid --maxfail=1; docs/development.md was updated (line 275 states --maxfail=0). The roadmap's "historical planning evidence" qualifier covers the inherited run's counts (51 passed / 1 failed), not the present-tense claim about what tools/check.py runs, so it does not excuse the drift.
- Introduced by H1 (baseline 4403f6c tools/check.py had --maxfail=1). Reachable by any reader; CLAUDE.md requires docs aligned with current implementation.
- Impact is documentation only (no behaviour/gate effect), hence MINOR. Fix: reword rows to "inherited run used --maxfail=1" in both gap-analysis.md and the .tmpl (the .tmpl is the generator source).


## Final votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
