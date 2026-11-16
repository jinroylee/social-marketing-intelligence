# H1 round 5 — items for the Answerer

Tally (tools/tally.py): C1 ACCEPT MAJOR (3 REAL), C2–C4 ACCEPT MINOR (3 REAL each). One scope question remains inside C1.

## Item C1-suite — scope question (accepted candidate; the third vote reserves one subclaim)

Candidate text (from reviews/H1-r5/candidates.md):

## C1 — Round-4 exact test-definition set drops `suite` and the ES `default` spellings; skip/todo/only and duplicate-title additions accepted
- Lens(es): L1 (H1-R5-L1-1, MINOR proposed), L2 (H1-R5-L2-1, MAJOR proposed), L3 (H1-R5-L3-1, MAJOR proposed). Tags: behaviour-change (regression vs `aca807d`), spec-intent, test-gap. Proposed severity: MAJOR (hunters disagree MINOR/MAJOR).
- Location: `tools/h1/js_names.mjs:89` (`definitions = new Set(['test','it','describe','context'])`), `:102` (`testCall = n => definition(n) !== null`); consumer `tools/h1/parser.mjs:123-135` (options / `.skip|todo|only` inspected only when `isTest`), `parser.mjs` `region()`/`result.tests`.
- Expected: Spec requirement 1b (adding skip is refused); contract R101 ("Unapproved recognized suppressions give SUPPRESSION_ADDED"), R108/R109 (only mock APIs are to be excluded from the definition-options classifier), contract scope clause 2 (Node skip calls/options; supported named/default/namespace imports of recognized APIs); Q02/H1-R1-C1 (additive statements must not shadow existing tests). Caveats stated by hunters: `suite` is not in the contract's enumerated four-name list (`test/it/describe/context`) — it counts as a regression of behaviour enforced at `aca807d`; the `default` spellings are the ES spelling of the default import the contract lists as supported.
- Actual: before the correction `testCall` accepted any `node:test` API member; the correction replaced it with an exact name list. `suite` (a real `node:test` export, alias of `describe`; present in `Object.keys(require('node:test'))` on local Node 25.2.1), `import {default as T}`, `nt.default(...)`/`nt.default.skip|describe|it` are no longer test definitions, so added skip/todo/only and duplicate titles are accepted (exit 0) where `aca807d` exited 1.
- Reproductions (verbatim from hunters; each row adds one file to a clean base; NEW = `7c72e7b`, OLD = `aca807d`):
  ```
  L2 (probe t3.py / t8.py):
  import {suite} from 'node:test';suite.skip('a',()=>{});                          NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import {suite} from 'node:test';suite('a',{skip:true},()=>{});                  NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import test from 'node:test';test.suite.skip('a',()=>{});                        NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import test from 'node:test';test.suite('a',{skip:true},()=>{});                 NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import * as nt from 'node:test';nt.suite('a',{skip:true},()=>{});                NEW 0 []   OLD 1 SUPPRESSION_ADDED
  const {suite}=require('node:test');suite('a',{skip:true},()=>{});                NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import test from 'node:test';const {suite}=test;suite('a',{skip:true},()=>{});   NEW 0 []   OLD 1 SUPPRESSION_ADDED
  import {suite as describe} from 'node:test';describe('a',{skip:true},()=>{});    NEW 0 []   OLD 1 SUPPRESSION_ADDED
  control: import {describe as suite} from 'node:test';suite('a',{skip:true},()=>{});  refused at both heads
  head literal output:  suite.skip 0 []  /  suite-opts 0 []  /  test.suite.skip 0 []  /  test.suite-opts 0 []  /  cjs-suite 0 []
  aca807d literal output: suite.skip 1 [('SUPPRESSION_ADDED', 1)]  /  suite-opts 1 [...]  /  test.suite.skip 1 [...]  /  test.suite-opts 1 [...]  /  cjs-suite 1 [...]

  L3 (n8.py / n9.py; baseline has tests/keep.py; header import assert from 'node:assert'):
  import {default as T} from 'node:test'; T('a',{skip:true},fn)       NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import {default as T}; T.skip('a',fn)                              NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.default('a',{skip:true},fn)                     NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.default.skip('a',fn)                            NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.default.it('a',{skip:true})                     NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import {suite}; suite('a',{skip:true},fn)                          NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  import * as nt; nt.suite('a',{skip:true},fn)                       NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  test.suite('g',{skip:true},fn) | suite.skip('g',fn) | suite({skip:true},fn)   NEW 0 []   OLD 1 [SUPPRESSION_ADDED n.mjs:2]
  const {suite}=require('node:test'); suite('g',{todo:true},fn)      NEW 0 []   OLD 1 [SUPPRESSION_ADDED]
  control: import test from 'node:test'; test.test.skip / test('a',{skip:true},fn)    1 [SUPPRESSION_ADDED]  (both heads)
  Duplicate title (baseline defines titles a and b with assert.equal; candidate appends a second 'a', or a skipped 'c'):
  T / nt.default / suite  duplicate a      NEW 0 []                                    OLD 1 [TEST_CHANGE n.mjs:3, TEST_CHANGE n.mjs:5]
  T / nt.default / suite  add skipped c    NEW 0 []                                    OLD 1 [SUPPRESSION_ADDED n.mjs:5]
  test (control)          duplicate a      NEW 1 [TEST_CHANGE 3, TEST_CHANGE 5]        OLD same
  test (control)          add skipped c    NEW 1 [SUPPRESSION_ADDED 5]                 OLD same

  L1 (CLI-equivalent: synthetic repo, `uv run --locked python <tools>/check_test_integrity.py --repo <fixture> --base HEAD`; base `import test, {suite} from 'node:test'; test('x',()=>{});`):
  suite.skip('y',()=>{});            head (0, clean)   aca807d (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
  suite('y',{skip:true},()=>{});     head (0, clean)   aca807d (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
  test.suite.skip('y',()=>{});       head (0, clean)   aca807d (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
  ```
- PRE-EXISTING: no (guard new in H1; regression vs `aca807d`).
- All instances: `import {suite}`, `nt.suite`, `test.suite`, `suite.skip|todo|only`, destructured/CJS `{suite}` (`const {suite}=require('node:test')`, `const {suite}=test`), `suite as describe` alias; `import {default as X}`, `nt.default(...)`, `nt.default.skip|describe|it`; options (`{skip:true}`, `{todo:'x'}`, `{only:true}`, `{['skip']:true}`, `{...o}`, options as argument 0, `undefined`), callback-context suppressions inside `suite(...)` (`t.skip()`, `t.todo()`, `t.runOnly()`, `t.test('s',{skip:true},fn)`, `t.test.skip`, destructured `{skip}=t`), aliasing/computed (`suite['skip']`, `const {skip:S}=suite`, `const A=suite; A.skip(...)`, `const A=suite.skip`), nested `suite.describe.skip`, `suite.it.skip`; duplicate-title and skipped-addition shadowing for `default`/`suite` spellings. Secondary instance identical at `aca807d` (NOT a regression, fail-closed false positive): an ordinary additive test inside an existing `suite(...)` is refused TEST_CHANGE (`suiteCall`, `js_names.mjs:178`, knows only `describe`/`context`); L2 probe `t12.py`: `add-inside-describe 0 []`, `add-inside-suite 1 [('TEST_CHANGE', 2)]`. Hooks (`before`/`after`) and `mock.*` also dropped out of the classifier but carry no skip option (mock drop is the intended R109 change). Not affected: directly imported `skip`/`todo`/`only` (aliased, namespaced, destructured), `test.describe.skip`, `it.skip`, `describe(...,{skip:true})`, `t.test.skip`. Tests `tests/test_h1_round4.py` STYLES / R108–R109 cases never use `{default as}`, `.default` or `suite`.


Validator scope note (verbatim):

**Scope qualification / PRODUCT DECISION on the `suite` subclaim:** the closed scope explicitly enumerates `test/it/describe/context`, not the exported name `suite`. Reading A treats `suite` as another spelling of the existing describe API and preserves the old refusal; reading B treats the four-name list as the complete export vocabulary and permits dropping it. The observed regression alone does not settle that intent, particularly because narrowing the former catch-all to exclude mock APIs was required. The default-spelling reproductions independently establish the REAL vote; this vote does not authorize adding `suite` to the finite API set.

Question: is `suite` (the `node:test` export alias of `describe`) inside the finite Node API set of the contract (R108–R109), so that added `suite.skip`/`suite.todo`/`suite.only`, suite callbacks and duplicate titles inside `suite` must be refused as for `describe`? The default-import spellings part of C1 is accepted regardless.
