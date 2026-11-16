# H1 round 5 — accepted findings (binding)

Tally (tools/tally.py, reviews/H1-r5/tally.txt): C1 ACCEPT MAJOR; C2, C3, C4 ACCEPT MINOR (3 REAL each). C1's `suite` subclaim: in scope (Answerer, answers/H1-r5-decisions.md; row R110). Round 5 of 5: H1 is NEEDS ATTENTION; no correction runs until the product owner decides.

For each accepted finding: commit a failing regression test first, then the fix. Correction instructions are binding. Product decisions and the closed static-evasion scope (round-2 decisions, merged in the contract) are binding: implement detection only within that closed scope.

---

# C1 — MAJOR

## Finding (merged candidate)

**C1 — Round-4 exact test-definition set drops `suite` and the ES `default` spellings; skip/todo/only and duplicate-title additions accepted**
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

## Correction instruction

**CORRECTION INSTRUCTION:** restore one canonical recognized identity for the default test API across default-import, named-default-import, namespace `.default`, supported destructuring and simple aliases, so all existing suppression, duplicate-name, callback-context and suite consumers see it. Commit `test_named_and_namespace_default_test_identity_preserves_integrity` first: parameterize `import {default as T}` and `import * as nt`/`nt.default`; inputs add `.skip`, true/unknown options, or two literal-title `d` tests to a clean fixture; expect exit 1 with SUPPRESSION_ADDED for suppressions and TEST_CHANGE at both duplicate lines. Include nested `.describe`/`.it` cases and ordinary distinct-title/`{skip:false}` controls, which must remain clean. Limit changes to recognized identity normalization, its consumers and regression coverage; retain R108/R109 overload limits, lexical alias bounds, independent checks and mock controls. Do not restore the former arbitrary-node:test-member predicate, expand the API vocabulary to `suite` without a product decision, or change approval semantics.

**Binding override (Answerer, answers/H1-r5-decisions.md, C1-suite):** the instruction above says not to add `suite` without a product decision; that decision has now been made: `suite` is in scope as a finite alias of `describe` (row R110). Fix it in the same correction.

---

# C2 — MINOR

## Finding (merged candidate)

**C2 — Duplicate static Node test names detected only for string-literal titles; zero-substitution template titles not registered**
- Lens(es): L1 (H1-R5-L1-2). Tag: spec-intent. Proposed severity: MINOR.
- Location: `tools/h1/parser.mjs:125` (`if (n.arguments[0]?.type === 'Literal' && typeof n.arguments[0].value === 'string') result.tests.push(...)`); the new `literalMember()`/known-title classifier is not applied.
- Expected: AC2 / N3 "Detect duplicate static test definitions/names … including within newly added files"; contract closed scope item 3 (retained duplicate test rules); F2/item 1 treats a no-substitution template as a literal string for member names; N4 only excludes evaluating substitutions/concatenations.
- Actual: after the C1 (round-4) correction template titles are ordinary known titles (R108), so the previously refused (SUPPRESSION_ADDED) duplicates are now clean, while the same duplicates with string-literal titles are refused.
- Reproduction (verbatim, L1; base `import test from 'node:test'; test('k',()=>{})`):
  ```
  case                                                       head 7c72e7b                           aca807d
  add test('d',fn); test('d',fn)                             (1, [:3 TEST_CHANGE, :4 TEST_CHANGE])  same
  add test(`d`,fn); test(`d`,fn)                             (0, clean)                             (1, [:3,:4 SUPPRESSION_ADDED])
  add test(`k`,fn) duplicating the existing test('k')        (0, clean)                             (1, [:3 SUPPRESSION_ADDED])
  new file n.mjs with test(`d`) twice                        (0, clean)                             (1, [:2,:3 SUPPRESSION_ADDED])
  add test('k',fn) duplicating the existing test('k')        (1, [:2 TEST_CHANGE, :3 TEST_CHANGE])  same
  ```
- PRE-EXISTING: no.
- All instances: any `test`/`it`/`describe`/`context`/`t.test` call with a zero-substitution template title. Hunter caveat: node:test runs same-named tests, so practical harm is low; interpolated templates and `+` are correctly out of scope (N4).

## Correction instruction

**CORRECTION INSTRUCTION:** register zero-substitution template titles in the same scoped static-name domain as string titles, using their exact cooked string values while leaving structural comparison unchanged. Commit `test_static_template_test_titles_reject_duplicates` first: baseline `test('k',fn)`; append two `test(\`d\`,fn)` calls, append `test(\`k\`,fn)`, and add a new file with two identical template titles; expect exit 1 TEST_CHANGE for each duplicate occurrence, including the baseline occurrence for the mixed-title case. Add distinct-template and nested-region controls and cover the existing recognized test/subtest API forms. Keep scope to static literal names: no evaluation of substitutions, concatenations, title identifiers or generated loops; no Unicode normalization, broad AST rewriting, new API family or changes to unknown-options refusal.

---

# C3 — MINOR

## Finding (merged candidate)

**C3 — `docs/development.md:190` says CI runs "without … npm dependencies" but CI now runs `npm ci`**
- Lens(es): L4 (H1-R5-L4-1). Tag: doc-drift. Proposed severity: MINOR.
- Location: `docs/development.md:190` vs `.github/workflows/checks.yml:42` (`- run: npm ci --prefix tools --ignore-scripts`), `tools/package.json`, `tools/package-lock.json`.
- Expected: CLAUDE.md "Keep `docs/` aligned with the current implementation"; contract AC12; catalog C4 row 1.
- Actual: line 190: "CI installs the same version with pinned setup-node v7.1.0, without package-manager caching or npm dependencies." H1 added the `npm ci` step (Acorn 8.15.0 is an npm dependency the guard needs). The same file states the opposite at lines 7, 17 and 212. The command block at lines 193–199 also omits the `npm ci` prerequisite the guard needs when Node test sources are in the diff.
- Reproduction (verbatim, L4):
  ```
  $ git show 4403f6c:docs/development.md | grep -c "without package-manager caching or npm dependencies"
  1
  $ git grep -n "without package-manager caching or npm dependencies" 7c72e7b -- docs/development.md | cut -c1-60
  7c72e7b:docs/development.md:190:The shared command now requires Node.js 22 or newer and runs the actual catalog checker …
  $ git grep -n "npm ci" 7c72e7b -- .github/workflows/checks.yml
  7c72e7b:.github/workflows/checks.yml:42:      - run: npm ci --prefix tools --ignore-scripts
  ```
- PRE-EXISTING: no (sentence true at 4403f6c, line 185 there; baseline workflow has no `npm`).
- All instances: `docs/development.md:190` only. `implementation-roadmap/gap-analysis.md:31` is false but pre-existing and not an H1 instance.

## Correction instruction

**CORRECTION INSTRUCTION:** state that CI disables package-manager caching and installs the locked tools-only npm parser dependency; add `npm ci --prefix tools --ignore-scripts` before the shared checks in this section's command sequence. Commit `test_client_verification_section_describes_parser_installation` first: input is the client-verification section plus tracked tools dependency/workflow declarations; expect the documented sequence to include the parser installation and the prose to acknowledge that dependency, without requiring exact sentence wording. Limit this to the H1 prerequisite drift and focused documentation coverage; retain the accurate no-build/CDN/font claim, existing Node version and timeout descriptions, and do not change CI/runtime behavior or unrelated pre-existing roadmap prose.

---

# C4 — MINOR

## Finding (merged candidate)

**C4 — Shared check and recorder read child output with `read(65536)`: output is withheld until 64 KiB or child exit**
- Lens(es): L4 (H1-R5-L4-2). Tag: behaviour-change. Proposed severity: MINOR.
- Location: `tools/h1/events.py:32-33` (`Runner.run`: `while chunk := process.stdout.read(65536): self.write(chunk)`); `tools/h1/recording.py:222` (same `read(65536)`).
- Expected: REVIEW.md "existing callers whose behaviour changed without the spec asking for it"; catalog C6 row 1. Baseline `tools/check.py` (`git show 4403f6c:tools/check.py` lines 36, 55) ran each stage via `subprocess.run(command, cwd=root, check=False)` with inherited stdio (live output). Contract N6 says "Stream log bytes"; AC6 preserves the nonzero guard result and its diagnostic. Neither asks the shared check to withhold output until the child exits.
- Actual: `BufferedReader.read(65536)` on a pipe blocks until 65536 bytes accumulate or EOF; a `pytest -q` run prints a few KB, so nothing reaches the terminal, CI log, or the recorder's log file until the stage exits. If killed first (20-minute CI timeout, cancelled job, SIGKILL), the child's partial output is lost. Stages now merge stderr into stdout (`stderr=subprocess.STDOUT`); pytest sees a pipe rather than the terminal. The recorder reads `check.py`'s stdout with the same call, stacking two delays.
- Reproduction (verbatim, L4; probes `p6.py`, `p10.py` call `tools.h1.events.Runner(None).run(...)` directly; scratch dir `/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/177303a4-eb1f-43bf-88e1-1ecf9caa6e7b/scratchpad/p/`):
  ```
  # child prints "line i" at t=0,1,2,3 s with flush; Runner.run copies to sys.stdout.buffer
  $ .venv/bin/python p6.py
  [+4.1s] b'line 0\nline 1\nline 2\nline 3\n'
  # child prints "progress i" every second for 30 s; runner killed after 5 s
  $ timeout -s KILL 5 .venv/bin/python p10.py; echo "exit=$?"
  exit=137      (nothing printed during the 5 seconds)
  ```
- PRE-EXISTING: no (new code; baseline streamed live).
- All instances: `tools/h1/events.py:33`, `tools/h1/recording.py:222`. Hunter note: the final log and counts are complete when the run finishes; defect is delayed/lost progress and lost partial output on abnormal end; suggested fix `read1()`/`os.read`.

## Correction instruction

**CORRECTION INSTRUCTION:** forward available pipe bytes during execution at both reader layers and flush the recorder log as those bytes arrive; preserve byte identity, bounded memory, framing offsets and existing failure/count semantics. Commit `test_runner_forwards_flushed_output_before_child_exit` and `test_recorder_persists_flushed_output_before_child_exit` first: use a controlled child emitting a short non-newline binary payload, signaling readiness externally and waiting for explicit release; while it remains alive, expect that exact payload readable from the wrapper stdout and, for recording, from its log. Use bounded waits only to fail a deadlock and always release/clean up children; after completion, verify exact stored bytes/hash and frame offsets. Limit fixes to pipe reading/flush behavior and focused tests. Do not add inferred counts, synthetic success, a product output cap, arbitrary timeout changes, buffering environment overrides, or unrelated stderr-routing changes.


---

# Product decisions (binding; merge into the contract first)

## C1-suite

**DECISION: in scope; include the node:test export `suite` as a finite alias of the recognized `describe` API.** Apply the same supported overload, suppression, callback-context, title and structural comparison rules to both. The accepted ES default-spelling part of C1 remains independently required and is not reopened.

This explicitly revises the four-export vocabulary in the round-4 C1 decision/N4 and the closed-scope Node API list to include `suite`. It adds exactly one export alias, not a new resolution mechanism or permission to classify all node:test members as definitions. D1–D7, E1–E5 and F1–F5 otherwise remain unchanged.

### Contract changes — ready to paste

Replace the recognized API parenthesis in N4 with:

> (`test`, `it`, `describe`, `context`, `suite`, or recognized subtest `t.test`)

Append to N4 and closed-scope clause 2:

> Canonicalize the known node:test export `suite` to the same suite-definition category as `describe`. Recognize it through the already-supported named/aliased, namespace, default-export member, CJS/destructured and simple local-alias forms. Apply the same existing skip/todo/only member and option checks, supported callback-context inspection, duplicate-title rules and nested-definition comparison as for describe. Known literal computed member forms retain the established bounds. No unknown exports or arbitrary member chains are inferred from this addition. Hooks and mock APIs remain outside the test-definition overload classifier.
>
> An independent ordinary addition inside an existing suite follows exactly the same rules as inside describe: it is allowed when no other guard applies, while duplicate/shadowing changes, suppressions and changed existing executable structures require approval. Whole-region suppression association remains binding; a suppressed suite region receives no additive-body exemption.

Add R110 and extend AC12 retained-row coverage through R110:

| Row | Catalog class | Input | Expected output | AC |
| --- | --- | --- | --- | --- |
| R110 | C6 behaviour-change | Parameterize existing describe fixtures with the known suite export via named import, import alias, namespace/default member, CJS/destructuring and supported local aliases. Exercise skip/todo/only members/options, position-zero unknown options, supported callback-context suppressions, duplicate titles and an independent ordinary nested test; retain mock/hook and suppressed-region controls. | Same results as the corresponding describe fixtures: unapproved suppressions exit 1 SUPPRESSION_ADDED; duplicate/shadowing changes exit 1 TEST_CHANGE; independent ordinary additions exit 0 when no other rule applies. Mock/hooks gain no definition-options violation; changed suppressed regions remain refused under Q02. | AC2, AC3, N4 |

### CONSTRAINTS (neutral)

1. Include only the explicit suite-to-describe alias in the finite export vocabulary; preserve existing resolution and overload bounds.
2. Use describe-equivalent detection and additive-test behavior consistently for suite, including recognized callback contexts and duplicate titles.
3. Keep the accepted default-import spelling correction and all earlier accepted findings binding.
4. Do not restore a catch-all node:test namespace classifier, add new reflective resolution, or exempt suppressed regions.
5. This decision grants neither protected-change approval nor another correction/review round; the existing NEEDS ATTENTION human decision remains required.

