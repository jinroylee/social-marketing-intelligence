# H1 round 4 — accepted findings (binding)

Vote result: 6 accepted — C1, C2, C3 MAJOR; C5, C7, C8 MINOR (C5 and C7 limited to the in-scope instances in the product decisions below). CLOSED: C4 out of scope; C6 intended behaviour (Answerer).

For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions and the closed static-evasion scope (round-2 decisions, merged in the contract) are binding: implement detection only within that closed scope.

---

# C1 — MAJOR

## Finding (merged candidate)

**C1 — Node test title that is not a string literal is read as an options object; ordinary new tests refused SUPPRESSION_ADDED**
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

## Correction instruction

CORRECTION INSTRUCTION: Reach exit 0 for supported ordinary title/callback overloads while still identifying the actual options argument. Commit `test_node_template_titles_do_not_become_options` first: baseline `js`, append the two template-title cases above, expect no violations; parameterize named/default/namespace imports and subtest contexts. Include actual unknown-options and `{skip:true}` controls expecting SUPPRESSION_ADDED. Limit the fix to recognized Node call signatures and option-position selection; retain position-zero options detection, and do not claim arbitrary unknown expressions are statically safe or expand unrelated mock API policy.

---

# C2 — MAJOR

## Finding (merged candidate)

**C2 — Default/`{test}`-import and CommonJS `describe`/`context` no longer recognised as suites; additive tests inside them refused TEST_CHANGE**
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

## Correction instruction

CORRECTION INSTRUCTION: Recognize the canonical describe/context suite identity for all explicitly supported import/destructuring forms. Commit `test_supported_node_suite_import_forms_allow_inner_additions` first, using the baseline/candidate above for default, named-test, CJS destructured/default/alias forms, and both describe/context; expect no violations. Retain the existing lookalike-suffix refusal and R96 suppression-associated-region tests: an inner addition under a suppression must still require SUPPRESSION_ADDED approval. Do not restore an unanchored textual suffix matcher.

---

# C3 — MAJOR

## Finding (merged candidate)

**C3 — `process.exit` inside an added describe/context callback is not detected for the same spellings (regression of H1-R2-C4)**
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

## Correction instruction

CORRECTION INSTRUCTION: Treat callbacks of every supported canonical describe/context binding consistently as collection sites. Commit `test_supported_suite_callbacks_reject_collection_termination` first: C2 import-style matrix, append the callback above, expect TEST_CHANGE and exit 1; parameterize `process.reallyExit` and the already-supported destructured exit alias. Keep a normal test callback containing an ordinary function-body exit as the scope control. Share the suite-identity correction with C2, but preserve separate regression coverage for this missed-refusal behavior; add no new termination API or interprocedural inference.

---

# C5 — MINOR

## Finding (merged candidate)

**C5 — Suppression-comment marker regex misses coverage.py-honoured spellings (and no-substitution template member names)**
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

## Correction instruction

CORRECTION INSTRUCTION: Make R64's embedded exact markers consistent across languages, without Unicode normalization. Commit `test_suppression_marker_embedded_after_cjk_comment_text` first: new ordinary Python and Node statements with `注type: ignore` and `注pragma: no cover` comments, expect SUPPRESSION_ADDED; quoted fixture text and longer non-marker words remain controls. Preserve suppression association and unchanged-region behavior. Limit accepted correction to the proven embedded-marker boundary; broaden case/colon variants or TemplateLiteral resolution only if separately established by the contract/product decision.

---

# C7 — MINOR

## Finding (merged candidate)

**C7 — Termination via lambda default nested in a function, bare `@sys.exit` decorator and `metaclass=sys.exit` not flagged although docs list those sites**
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

## Correction instruction

CORRECTION INSTRUCTION: Inspect nested lambda default expressions under the same conservative direct-call policy as nested def defaults. Commit `test_nested_lambda_default_termination_requires_approval` first: baseline/input above, expect TEST_CHANGE at line 4; include keyword-only lambda defaults and listed termination aliases, plus a lambda body `lambda: sys.exit()` as an ordinary-body control. Keep the direct nested-def and module-lambda controls passing. Limit correction to enumerated default/header sites; do not add helper-call analysis or assume this vote accepts implicit decorator/metaclass dispatch.

---

# C8 — MINOR

## Finding (merged candidate)

**C8 — Roadmap pages still state the shared check runs pytest with `--maxfail=1`**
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

## Correction instruction

CORRECTION INSTRUCTION: Accurately state the current full-check options in both the template and rendered roadmap, while retaining the inherited first-failure run as dated historical evidence. Commit `test_roadmap_current_check_description_matches_full_run` first: compare current-behavior prose in those two sources with the shared check's no-early-stop policy, expect no present-tense `runs pytest with --maxfail=1` claim; allow explicitly historical mentions. Limit edits to the two current-behavior statements and regeneration needed to keep template/output aligned; do not rewrite S01 history, counts, or implementation scope.

---

# Product decisions (binding; merge into the contract first)

# H1 round-4 intent decisions

Intent and scope only; apply correctness votes afterward. Counts: 1 out-of-scope item (C4), 2 partly in-scope items (C5, C7), 1 retained-policy clarification (C6), 0 escalations. D1–D7, E1–E5 and whole-region suppression association remain binding; no new reflective, interprocedural or implicit-call detection mechanism is authorized.

## C4 — exception-handler target binding

**DECISION: out of scope for H1's closed additive detector.** Clause 3 does not include Python `ExceptHandler.name`/`except* ... as NAME` as an additional binding form. Its absence does not become an H1 correctness requirement through general AC2 wording. This determines the scope of this round's candidate notwithstanding its two REAL votes; it does not reverse an earlier accepted finding.

**Contract text, append clause 6:** “New exception-handler target rebinding (`except`/`except* E as NAME`) is outside the closed additive-binding detector. Existing handler edits, broad-exception detection and other independently applicable rules remain guarded. This exclusion does not imply that the code is safe.”

**CONSTRAINT:** Do not add ExceptHandler.name detection to satisfy C4; retain all already-required binding forms and lexical-scope rules.

**Rationale:** D5/D6 explicitly made the otherwise-additive detector finite. Treating every statically expressible binding as implicitly covered would undo that decision and restart the open-ended discovery cycle. The exclusion is a documented limitation of the existing bounded scope, not permission to alter existing tests or bypass another rule.

## C5 — comment boundaries and constant template members

**DECISION: partly in scope.** Embedded exact markers immediately after CJK comment text are in scope under R64. A JavaScript template literal with zero substitutions is also in scope as a literal computed member; uppercase/colon-less coverage-marker dialects are outside the agreed marker set.

**Contract text, append AC3/R64 and closed-scope clause 1:**

> Detect the existing lowercase, colon-bearing `type: ignore` and `pragma: no cover` markers, including their already-approved spacing variants, embedded in actual comments after CJK or other non-ASCII prose. Do not require an ASCII separator before such an embedded marker or normalize Unicode. Preserve non-marker controls such as `type: ignored` and `pragma: no coverage`, and quoted fixture text. The required marker vocabulary does not expand to `pragma no cover`, uppercase/mixed-case pragma words or `type: IGNORE` based on another tool's exclusion dialect.
>
> Literal computed member names include a no-substitution JavaScript TemplateLiteral as well as an ordinary string literal, using its valid cooked string value without Unicode normalization. Apply this representation consistently to already-listed skip/context/termination/member operations. Templates with substitutions, concatenation and arbitrary constant folding remain outside this extension.

**CONSTRAINT:** Require SUPPRESSION_ADDED for added `注type: ignore`, `注pragma: no cover`, and recognized test/context skip members written with zero-substitution templates; require TEST_CHANGE for the corresponding listed process-exit member. Do not add a coverage.py compatibility dependency or new marker taxonomy.

**Rationale:** R64's embedded-marker rule should not change with the regex engine's Unicode word definition. A zero-substitution template is another literal string representation of the already-required member operation, not new dispatch analysis. Case/colon variants change the marker vocabulary and were not adopted in R64; the Validator's narrower boundary finding does not itself establish those variants as requirements.

## C6 — overlapping generic and specific rules

**DECISION: retain layered diagnostics and per-rule approval.** An existing executable-unit edit may yield TEST_CHANGE alongside ASSERTION_CHANGE, EXCEPTION_GUARD_CHANGE or PARAMETER_CHANGE. Approval must cover every emitted rule for the exact patch; a specific rule does not automatically authorize the structural rule.

**Contract text, append AC5/Q15:** “Rule IDs are not mutually exclusive. A specific diagnostic does not subsume TEST_CHANGE for the enclosing changed executable unit. Exact approval covers all applicable emitted rules; covering only one leaves the others refused. Deduplicate by path/line/rule, not by edit. R32's exact approval means coverage of every emitted rule for that file's approved patch.”

**Row clarification:** In R81, replace the expected-output cell with: “Exit 1; ASSERTION_CHANGE and SUPPRESSION_ADDED each appear once for the edited assertion, with TEST_CHANGE additionally permitted for its changed executable unit; order and deduplication follow Q15. Clearing the patch requires exact approval for all emitted rules.” In R60, read “or more-specific assertion rule” as allowing co-emission, not mandatory precedence.

**CONSTRAINT:** Preserve rule-specific coverage; do not auto-promote a specific-rule grant into TEST_CHANGE approval or introduce semantic change-subsumption analysis.

**Rationale:** The approval manifest already carries an explicit rule set and whole-file digests. Listing the rules actually reported is simpler and safer than proving that one diagnostic exhaustively accounts for every body change. This resolves ambiguous row wording; it grants no approval and removes no guard.

## C7 — nested lambda defaults versus implicit invocations

**DECISION: partly in scope.** Explicit listed termination calls in lambda default expressions, including keyword-only defaults nested inside functions, are in scope just as def defaults are. Bare `@sys.exit` and `metaclass=sys.exit` require implicit invocation inference and are outside the required detector; their explicit-call counterparts remain in scope.

**Contract text, append clause 5:** “Listed default-expression sites include def and lambda positional/keyword-only defaults at any nesting level. Inspect explicit calls to listed termination APIs there without deciding when the enclosing function runs. A lambda body remains ordinary function-body code, not a default site. Decorator/metaclass/annotation/base inspection requires the already-listed explicit call or raise syntax; a bare API reference is not an inferred call.”

**CONSTRAINT:** Require TEST_CHANGE for nested lambda defaults containing listed explicit termination calls; do not add implicit decorator/metaclass dispatch, ordinary lambda-body termination or helper-call inference.

**Rationale:** Missing a lambda default is a gap in an existing syntactic site, demonstrated by the equivalent nested-def and module-lambda controls. Inferring the language's invocation of a bare callable is a different mechanism. Restricting C7 to the Validator's stronger instance preserves the closed scope.

## Rows ready to paste

Add R104–R107; extend AC12 retained-row coverage through R107. Existing R32/R60/R81 receive only the clarifications above.

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R104 | C6 | Add `try: raise ValueError` / `except ValueError as helper: pass` or its except* form to a baseline with helper; use a narrow exception and no other guarded edit. | No new exception-target-binding violation is required; candidate is outside the additive detector's closed list. Existing independently applicable rules remain effective. | AC2 |
| R105 | C1 | Add exact markers after CJK comment text in Python/Node; add recognized test/context skip or process exit through a zero-substitution template member. Controls: quoted fixtures, longer non-marker words, uppercase/colon-less marker dialects and templates with substitutions. | Required markers/skip members: exit 1 SUPPRESSION_ADDED; listed exit member: exit 1 TEST_CHANGE. Controls impose no new detection requirement and remain subject to other rules. | AC3, N3 |
| R106 | C5 | Change one assertion in an existing test; provide exact synthetic approval first for ASSERTION_CHANGE only, then TEST_CHANGE only, then both. Repeat for an exception-expectation or parametrization edit and its corresponding specific rule. | Single-rule approval leaves the other emitted rule and exit 1; exact coverage of both clears these violations. Additional unapproved rules remain refused. | AC2, AC5 |
| R107 | C6 | Add a nested lambda whose positional or keyword-only default calls sys.exit or its supported alias; controls use a nested def default, module lambda default, ordinary lambda body, bare @sys.exit and bare metaclass=sys.exit. | Lambda/def explicit-call defaults: exit 1 TEST_CHANGE. Ordinary body and bare callable references impose no new termination-detection requirement. Explicit @sys.exit() and metaclass=sys.exit() remain refused. | AC2 |

## CONSTRAINTS (neutral) — additions only

1. Treat C4 exception-target detection as outside the closed additive list; do not generalize AC2 to reopen unlisted mechanisms.
2. Apply R64 consistently to embedded exact markers and recognize zero-substitution template member strings for existing operations; do not expand marker vocabulary or constant evaluation.
3. Preserve overlapping rule diagnostics and require exact approval for every emitted rule.
4. Include nested lambda defaults under explicit-call termination inspection; exclude implicit decorator/metaclass invocation inference.
5. Preserve prior accepted findings, D1–D7, E1–E5 and Q02; no decision grants protected-file approval.

## ESCALATE: none

No spec requirement changes. Only this report was written; no tests, benchmarks, credential-file reads or environment-value output were performed.
## How these decisions apply to this round

- **C5 — accepted (MINOR), scoped:** only the in-scope instances in the C5 decision — exact lowercase colon-bearing markers embedded after CJK/non-ASCII comment text, and zero-substitution template literals as literal computed member names for the already-listed operations. Uppercase or colon-less marker dialects, templates with substitutions, concatenation and constant folding are out of scope: do not implement them. Where the correction instruction below is broader, the decision wins.
- **C7 — accepted (MINOR), scoped:** only explicit listed termination calls inside def/lambda positional and keyword-only defaults at any nesting level. Bare `@sys.exit` and `metaclass=sys.exit` are out of scope; explicit-call forms stay refused.
- **C4 — CLOSED, out of scope** for the closed additive detector. Do not add exception-handler target detection. Merge the clause-6 text and row R104.
- **C6 — CLOSED as intended** (layered diagnostics, per-rule approval). No runtime change. Merge the AC5/Q15 text and the R81/R60 clarifications; add R106 regression coverage (a test that passes on the current head is fine).
- Merge rows R104–R107 and extend AC12 retained-row coverage through R107.

