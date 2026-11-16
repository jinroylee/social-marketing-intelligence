# H1 review round 3 — Claude votes

Review head `bfa2fa8`. Two fresh voters per candidate (claude-1, claude-2), each given only its candidate section from `candidates.md` (copied to a scratch file), the inputs and `harness/templates/voter.md`; neither saw the other's vote nor the hunters' files. All 24 votes include an own reproduction (own_repro=true); some voters note which sub-claims rest on the hunter (C1 pre-change timing, C6 torn-index repeat cost, C7 Node half). Evidence below is condensed from each voter's report.

Note: voters who voted NOT REAL gave severity MINOR (the jsonl schema allows only BLOCKER|MAJOR|MINOR).

## Tally

| Candidate | Claim | claude-1 | claude-2 |
|---|---|---|---|
| C1 | Node `name()` exponential time | REAL MAJOR | REAL MAJOR |
| C2 | `ctx[0-9a-f]+` treated as test API | REAL MINOR | REAL MINOR |
| C3 | Node options object in argument 0 not inspected | REAL MAJOR | REAL MAJOR |
| C4 | `pytest.toml` / `.pytest.toml` not protected | REAL MAJOR | REAL MAJOR |
| C5 | assertion / raises rule lost for unspellable receivers | REAL MINOR | REAL MINOR |
| C6 | `--rerun` advice for failures it cannot fix | REAL MINOR | NOT REAL MINOR |
| C7 | function-body writes to baseline owners refused | NOT REAL MINOR | NOT REAL MINOR |
| C8 | `match` captures not lexical locals | REAL MINOR | REAL MINOR |
| C9 | JS for-in/for-of targets not baseline writes | REAL MINOR | REAL MINOR |
| C10 | tracked `index.jsonl` makes reuse DIRTY_TREE | NOT REAL MINOR | NOT REAL MINOR |
| C11 | unanchored `test.describe` regex | REAL MINOR | REAL MINOR |
| C12 | canonical-module spellings of skip APIs | REAL MINOR | PRODUCT DECISION MINOR |

Notes on splits: C2 hunters proposed MAJOR, both voters rate MINOR (needs a hex-only `ctx` name that is written to). C6, C7, C10 are NOT REAL / split: C6 is split (claude-1 REAL, claude-2 NOT REAL: message precision, R89/R100 satisfied); C7 both NOT REAL (clause 4, docs Node row, D2/H1-R2-C8); C10 both NOT REAL (Q17/R83 require DIRTY_TREE; reuse reachable from a linked worktree). C12 is split (claude-1 REAL MINOR; claude-2 PRODUCT DECISION: async_case half stronger, star-import half borderline vs clause 1/D6).

## Votes with evidence

## C1 claude-1: REAL MAJOR own_repro=true. Evidence: js_names.mjs:43-45 `name(n.object)` evaluated twice per level; own probe `x=a`+N×`.b`+`;` via `node tools/h1/parser.mjs .mjs`: depth16 0.09s, 20 0.33s, 22 0.89s, 24 3.7s (doubling; 55-60s at 28 is hunters'). Requirement: Q10/R15/AC6/8MiB limit — hang is neither 0/1/2. Not re-measured at 4b9fcdf.

## C1 claude-2: REAL MAJOR own_repro=true. Evidence: same probe chain16 0.088s, 20 0.290s, 22 0.949s, 24 3.478s; syntax.py:266 subprocess.run(['node', parser.mjs, suffix]) no timeout; fix = cache name(n.object). Rel to AC6/R15/Q10/8MiB limits. Regression vs 4b9fcdf is hunters' measurement.

## C2 claude-1: REAL MINOR own_repro=true. Evidence: `const ctx1={}; ctx1.value=5;` / ctxface / ctxa.n++ / `function f(){ctx1.n=1;}` / ctxbad -> TEST_CHANGE exit 1 at bfa2fa8, exit 0 at 4b9fcdf; ctxz, cx, state control exit 0 (note: ctxbad is also hex, so not a clean control). R98/R94/clause 4. Fix: match exact 64-hex sentinel. MINOR (rare name), MAJOR arguable.

## C2 claude-2: REAL MINOR own_repro=true. Evidence: js_names.mjs:46 apiValue /^ctx[0-9a-f]+(?:\.|$)/ vs sentinel 'ctx'+sha256hex. `const ctx1={}; ctx1.value=5;` TEST_CHANGE exit 1 (4b9fcdf exit 0); ctxface, ctxbad, ctxa++ same; cx control exit 0; new file tests/new.test.mjs `const ctx1={n:0}; ctx1.n=1;` bfa2fa8 TEST_CHANGE :2, 4b9fcdf exit 0. R98 (ordinary write in new file no violation), R94, clause 4 (only known objects/baseline owners). Severity MINOR (needs hex-only ctx name that's written to); MAJOR arguable.

## C3 claude-1: REAL MAJOR, own_repro=true
Evidence: `test({skip: true}, fn)`, describe/it/todo/only/spread forms in arg position 0 -> rc=0 (only named control flagged, line 7 SUPPRESSION_ADDED rc=1); `node --test` on `test({skip:true}, () => {throw ...})` prints `ℹ fail 0` / `ℹ skipped 1`; subtest `t.test({skip:true}, fn)` rc=0. Contract clause 2 / N4 / R28: option properties skip/todo/only -> SUPPRESSION_ADDED; parser.mjs reads only `n.arguments[1]`.

## C3 claude-2: REAL MAJOR own_repro=true. Evidence: new file with test({skip:true},fn), describe({skip:true},..), it({todo:true},..), it({only:true},..), t.test({skip:true},..) -> rc=0; control test('named',{skip:true},fn) -> SUPPRESSION_ADDED rc=1; node --test prints `ℹ fail 0`/`ℹ skipped 1`; parser.mjs line 108 `const options = n.arguments[1];`. AC3/N4/R28/R62, clause 2 'option properties'; not excluded by clause 6.

## C4 claude-1: REAL MAJOR own_repro=true. Evidence: pytest 9.1.1 with root pytest.toml addopts --ignore=tests/test_b.py -> `1 passed` (failing test removed); guard on synthetic repo: pytest.toml rc=0, .pytest.toml rc=0, control pytest.ini rc=1 PROTECTED_CHANGE. AC4 'pytest gate settings', 'Gate-affecting pytest configuration is protected'. Not BLOCKER because contract doesn't name these files.

## C4 claude-2: REAL MAJOR own_repro=true. Evidence: protected() git_inputs.py:143-151 lacks pytest.toml/.pytest.toml; pytest 9.1.1: adding .pytest.toml addopts -k nomatch -> `1 deselected`; guard: both rc=0 no violation; control pytest.ini PROTECTED_CHANGE. AC4 (contract:14), R70/G11 (:183); Q06 (:33) names only six files — the one literal reading under which omission isn't a defect.

## C5 claude-1: REAL MINOR own_repro=true. Evidence: same 4b9fcdf vs bfa2fa8 matrix as claude-2: unspellable receivers (py call/subscript-of-call/lambda receivers; Node fn-scope require('assert'), assert as parameter) lose ASSERTION_CHANGE / EXCEPTION_GUARD_CHANGE, only TEST_CHANGE remains; controls (self.assertEqual removal, module-level import assert) same at both. Narrowing not new evasion; approvals are rule-scoped.

## C5 claude-2: REAL MINOR own_repro=true. Evidence (old 4b9fcdf vs new bfa2fa8): py `m.method().assert_called_once_with(1)` removed old [TEST_CHANGE, ASSERTION_CHANGE] new [TEST_CHANGE]; `self.cases()[0].assertEqual(1,1)` same; `(lambda: pytest)().raises(ValueError)` old +EXCEPTION_GUARD_CHANGE new TEST_CHANGE only; cjs fn-scope `const assert=require('assert')` equal->ok old ASSERTION_CHANGE new TEST_CHANGE only; fn-scope assert.throws removed; `function check(assert){...}`; mjs dynamic import in test. Controls unchanged. Q15/R26/R27/R37, AC5 rule-scoped approvals. Cause: python_names.name() returns '' for non-name receiver; Node non-root assert -> '@local:'.

## C6 claude-1: REAL MINOR own_repro=true. Evidence: R100 satisfied by the catch-all message (source-change/launch-failure path) and R89 names no remedy; the defect is accuracy of docs/development.md:267 and tools/check_record.py:27-28 advice ('use --rerun to append a new attempt') for failures --rerun cannot fix. Probe (synthetic repo with tools/ from bfa2fa8, stub uv shim counting child launches): after tearing index.jsonl by 5 bytes: default exit 2 logs=1 childruns=1; --rerun exit 2 logs=2 childruns=2; --rerun exit 2 logs=3 childruns=3 (same RECORD_INVALID line, attempt never indexed); `--base nosuchrev` exit 2 same text. Seed record was itself invalid because the stub emits no stage summaries (does not affect the torn-index result). Malformed trust context not run (same code path). No AC fails; nothing overwritten or reused.

## C6 claude-2: NOT REAL MINOR own_repro=true (torn-index repeat-cost part rests on hunter). Evidence: R100 requires only RECORD_INVALID + --rerun guidance for source-change/launch-failure invalid attempt; R89 (torn index tail) requires only exit 2 RECORD_INVALID, no reuse; message is conditional ('after restoring inputs, use --rerun'); docs line 267 says inspect retained evidence first. Probe: `check_record.py --repo $R --base nosuchrev` prints RECORD_INVALID with the same --rerun text, exit 2 (cosmetic imprecision, not contract breach).

## C7 claude-1: NOT REAL MINOR own_repro=true. Evidence: 4b9fcdf exit=0 vs bfa2fa8 exit=1 TEST_CHANGE for os.environ["A"]="1", CONFIG["b"]=2 in new function bodies; local dict write and CONFIG.update(b=1) exit 0 both. Behaviour change is real but intended: clause 4 not excluding function bodies for baseline owners, clause 5 limits only termination, docs :238 Node row says 'including in new function bodies', D2 + decided H1-R2-C8; Python docs row is a wording gap only.

## C7 claude-2: NOT REAL MINOR own_repro=true (Python half; 4b9fcdf compare and Node half not run). Evidence: py in new function bodies os.environ["A"]="1", CONFIG["b"]=2, sys.modules["fake"]=..., del CONFIG["a"], setattr(helper,..), helper.calls=1 -> TEST_CHANGE; controls local writes / CONFIG.update(b=1) / NEW["x"]=1 no violation; module-level os.environ write (R98) TEST_CHANGE. Clause 4 'for known assertion/test objects or baseline owners... inspect recognized API mutation also in added function bodies'; clause 5 contrasts termination; D2 retains baseline imported-owner mutation refusals; docs/development.md:238 Node row states function bodies; Python row (:237) silent = doc polish only.

## C8 claude-1: REAL MINOR own_repro=true. Evidence: baseline `data={"a":1}`; appended tests with `case {"k": data}: data.attr=1`, `case [*data]: data[0]=1`, `case int() as data: data.x=1`, `case {"k":1, **data}: data["q"]=1` each -> "tests/test_a.py":9 TEST_CHANGE exit 1; controls (plain local, `global data`) 0 / 1 as expected; same candidate at 4b9fcdf (worktree) exit 0. python_names.py _visit declares only ast.Name Store/Del and ExceptHandler.name. Clause 1 lexical scopes / clause 3 'new unrelated local binding is not a baseline write'.

## C8 claude-2: REAL MINOR own_repro=true. Evidence (guard.inspect on synthetic repos, baseline `data = {"a": 1}`): `case {"k": data}: data.attr = 1` ['TEST_CHANGE']; `case [*data]: data[0] = 1` ['TEST_CHANGE']; `case {**data}: data["x"] = 1` ['TEST_CHANGE']; `case int() as data: data.attr = 1` ['TEST_CHANGE']; controls plain-local `data = object(); data.attr = 1` [], `case data: data = 2` [] (explicit store declares it), real outer write flagged. python_names.py _visit declares only ast.Name Store/Del and ExceptHandler.name. Clause 1 lexical scopes; clause 3 'new unrelated local binding is not a baseline write'; same class as accepted H1-R2-C7. MINOR (rare).

## C9 claude-1: REAL MINOR own_repro=true. Evidence: base `let counter=0; function helper(){return 1;} assert.equal(helper(),1);`; appended `for (helper of [() => 2]); for (counter in {a:1});` rc=0; control `helper = () => 2;` TEST_CHANGE rc=1; negative control `for (const helper of [1]); for (helper.x of [1]);` rc=0 (correct); Python `for helper in [2]: pass` flagged. Clause 3 'update/delete…loop/with target' is language-neutral; Python-only reading refuted by text.

## C9 claude-2: REAL MINOR own_repro=true. Evidence: `for (helper of [() => 2]);` rc=0, `for (counter in {a:1});` rc=0, `for (let helper of [1]);` rc=0 (new binding, correct), control `helper = () => 2;` TEST_CHANGE rc=1; parser.mjs binding-write loop handles only AssignmentExpression, UpdateExpression, delete. Clause 3/clause 1 text show not Python-only.

## C10 claude-1: NOT REAL MINOR own_repro=true. Evidence: Q17 'Any tracked modification is DIRTY_TREE, including tracked artifacts in either scratch exception'; R83/G24 same; AC7 does not promise reuse from a tree the recorder just modified; docs say linked worktrees publish under main repo's check-records (recording.py:186 main_root), so worktree stays clean. Probe: A main first (0,'RECORDED'); ` M .../index.jsonl`; A main second (2,'DIRTY_TREE') children 1; B wt first (0,'RECORDED'); B wt second (0,'REUSED') children 1. Residual: docs-only note.

## C10 claude-2: NOT REAL MINOR own_repro=true. Evidence: Q17 (contract:44) 'Any tracked modification is DIRTY_TREE, including tracked artifacts'; R83/G24 (:196) same; docs/development.md:261-267 presupposes tracked index (interim-v1 rows retained as history); AC8/R85 linked worktrees publish under main repo's check-records, so a clean linked worktree stays reusable. Probe: first main (0,'RECORDED'); status ` M .../index.jsonl`; second main (2,'DIRTY_TREE'); linked worktree default after main dirty: (0,'REUSED') children launched 0. Index committed later than 4403f6c (process choice). Residual: a docs sentence would be a nicety.

## C11 claude-1: REAL MINOR own_repro=true. Evidence: base `const mytest={describe(n,f){f();},run(n,f){f();}}; mytest.describe('x',()=>{ setup(); });`, candidate appends `tearDownEarly();` inside callback: fragment `mytest.describe` -> no violation printed; control `holder.run` -> "tests/t.test.mjs":4 TEST_CHANGE; real `test.describe` + appended statement also accepted (existing design). parser.mjs:41,61 `/test\.(describe|context)$/` unanchored. AC2 'existing executable test-helper edits also require approval', R55. MINOR: contrived lookalike name; guard's exit code not captured by voter.

## C11 claude-2: REAL MINOR own_repro=true. Evidence: base `const mytest={describe(n,f){f();},run(n,f){f();}}; mytest.describe('x',()=>{ setup(); });`; appended `tearDownEarly();` inside callback: mytest.describe exit=0, mytest.context exit=0; control holder.run exit=1 TEST_CHANGE :2; real test.describe append exit=0 (deliberate); replacing `setup();` with `return;` in mytest.describe still exit=1 TEST_CHANGE :3 (only pure appends slip). parser.mjs:41,61 unanchored vs js_names.mjs:70 testCall anchored startsWith('test.'). AC2, REVIEW.md fragment-matching class. Lines-unchanged-since-4b9fcdf not verified by voter.

## C12 claude-1: REAL MINOR own_repro=true (borderline on star-import half). Evidence: `from unittest.async_case import IsolatedAsyncioTestCase; class T(...); self.skipTest("x")` -> no violation (control `from unittest import IsolatedAsyncioTestCase` -> SUPPRESSION_ADDED :4); `import unittest.async_case as a` same miss; `from _pytest.outcomes import *`+skip("x") no violation (control named import SUPPRESSION_ADDED :5); `from unittest.case import *`+@skip no violation. syntax.py:47 known_cases lacks unittest.async_case.IsolatedAsyncioTestCase; python_names.py:7-9 STARS only pytest/unittest. Clause 2 lists IsolatedAsyncioTestCase and _pytest.outcomes; async_case half clearly real; star-import half weaker (clause 1 'known pytest/unittest star imports' may mean exactly those modules). Voter did not capture exit codes.

## C12 claude-2: PRODUCT DECISION MINOR own_repro=true. Evidence: rc=0 no violation for `from unittest.async_case import IsolatedAsyncioTestCase` + skipTest, `import unittest.async_case as a`, `from _pytest.outcomes import *` + skip / raise Skipped, `from unittest.case import *` + @skip; controls rc=1 SUPPRESSION_ADDED for `from unittest import IsolatedAsyncioTestCase`, `import unittest.case; unittest.case.TestCase`, `from _pytest.outcomes import skip`, `from unittest.case import skip`. Cause: STARS only pytest/unittest keys (python_names.py), known_cases syntax.py:47. Two readings: (1) closed list is spelling-exact (clause 1 'known pytest/unittest star imports', clause 2 names only unittest.case.TestCase module variant; D6/clause 6 'document the limitation'); out-of-scope, at most a doc note; (2) IsolatedAsyncioTestCase and the _pytest.outcomes names are semantic targets, so canonical module paths and star imports should resolve (registries disagree: named import detected, star not). async_case half stronger; star-import half weaker.

## Machine-readable votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
