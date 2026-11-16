# H1 round 4 — Implementor question on C1 (for the Answerer)

## Question (verbatim)

H1 r4 C1 needs a binding overload interpretation before I edit the classifier (task_59c18d76a1e0 / ctx_366ddbb6b7dc). Contract-first commit f6d3b02 is complete and no tests/commands are running. Existing round-3 test_unnamed_node_test_options_require_approval requires SUPPRESSION_ADDED for an unresolved first argument in test(opts, ()=>{}), describe(opts, ()=>{}), it(opts, ()=>{}), and t.test(opts, ()=>{}). Round-4 C1's all-instances claim allows identifier/member/call titles such as test(c.name, fn), describe(g, fn), and test(makeTitle(), fn); these can have the same unresolved runtime type as an unknown options expression. The validator narrowed its demonstrated evidence to template/concat titles, literal-string loop variables, explicit argument-1 options and a declared function callback, but the accepted merged instruction still covers supported ordinary title/callback overloads and preserves earlier controls. Should the repair (A) retain refusal for ambiguous unresolved position-zero expressions and recognize only syntactically known titles/functions plus a precisely bounded set of lexical string/member/loop cases, or (B) treat ambiguous position-zero expressions as titles/callbacks and narrow the earlier unknown-options obligation to unambiguous options positions? Please pin the required boundary and permitted static title-binding analysis, especially member/call and loop/forEach titles, so I do not silently weaken round-3 tests or add general constant/helper inference. I can implement the clear C2/C3/C5/C7/C8 fixes after this decision, with their failing-first evidence and earlier regression checks as dispatched.

## Accepted candidate C1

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

## Validator vote on C1

## C1 — REAL, MAJOR

Evidence: `tools/h1/parser.mjs:32–35` mistakes a statically string-valued title for an options expression. AC2 permits independent ordinary additions; N4's unknown-options refusal does not turn a template title into options. Appending each input to `js` produced this literal output:

```text
C1 template [(3, 'SUPPRESSION_ADDED')] exit=1
C1 identifier [(3, 'SUPPRESSION_ADDED')] exit=1
C1 concat [(3, 'SUPPRESSION_ADDED')] exit=1
C1 explicit_false [(3, 'SUPPRESSION_ADDED')] exit=1
C1 callback_reference [(3, 'SUPPRESSION_ADDED')] exit=1
C1 literal_control [] exit=0
C1 skip_control [(3, 'SUPPRESSION_ADDED')] exit=1
```

Inputs respectively: ``test(`extra ${1}`,()=>{});``, `for (const n of ['x','y']) test(n,()=>{});`, `test('extra'+'case',()=>{});`, ``test(`extra`,{skip:false},()=>{});``, `function f(){}; test(f);`, `test('extra',()=>{});`, `test('extra',{skip:true},()=>{});`. The template-title and explicit-false cases establish the defect without requiring arbitrary runtime title inference. `own_repro=true`.

CORRECTION INSTRUCTION: Reach exit 0 for supported ordinary title/callback overloads while still identifying the actual options argument. Commit `test_node_template_titles_do_not_become_options` first: baseline `js`, append the two template-title cases above, expect no violations; parameterize named/default/namespace imports and subtest contexts. Include actual unknown-options and `{skip:true}` controls expecting SUPPRESSION_ADDED. Limit the fix to recognized Node call signatures and option-position selection; retain position-zero options detection, and do not claim arbitrary unknown expressions are statically safe or expand unrelated mock API policy.
