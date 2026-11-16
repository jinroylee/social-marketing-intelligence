# H1 round 4 — hunt L2 (hostile input)

Review head `aca807d`; comparison tree `bfa2fa8` (round-3 head) extracted for differential probes. Probes live outside the repository in the scratchpad (`.../scratchpad/L2/`): `p.py` builds an isolated Git repo (base commit, candidate working tree) and calls `tools.h1.guard.inspect` of either a `bfa2fa8` ("r3") or `aca807d` ("r4") copy of `tools/`; `t2.py`, `t3.py`, `t5.py`, `t6.py`, `t9.py`, `t10.py`, `t11.py`, `t16.py` are the batteries cited below. The CLI repros use `tools/check_test_integrity.py --repo <tmp repo> --base <sha>` from the same copies.

Findings: 4 (H1-R4-L2-1 MAJOR, -2 MAJOR, -3 MAJOR, -4 MINOR). -1 to -3 are regressions or over-refusals introduced by the round-3 correction (differential r3 vs r4); -4 is an instance of an earlier accepted class.

---

## H1-R4-L2-1 — Node test titles that are not string literals (and `mock.*` calls) are read as options objects → ordinary tests refused as SUPPRESSION_ADDED
- Class: hostile-input / behaviour-change (false rule hit on a reachable ordinary input). Severity: MAJOR.
- Location: `tools/h1/parser.mjs:32-36` (`testOptions`) and its use at `tools/h1/parser.mjs:121-122`; introduced by `91c96be` (C3 "inspect both recognized Node options positions").
- Expected: N4 / AC3 — only `skip`/`todo`/`only` option properties whose value is not literal `false`, and *unknown option expressions*, are `SUPPRESSION_ADDED`. R36/R94 and AC2 — an additive ordinary test is allowed (exit 0). A title is not an options expression. Before the correction (`bfa2fa8`) `options` was always `arguments[1]`, so these inputs were clean.
- Actual: `testOptions` returns `arguments[0]` whenever it is not a function and not a *string* `Literal`. A template-literal title, an identifier/member title, a concatenated title (and `mock.fn(impl)` / `test(fn)` with an identifier) become "unknown options" and are reported `SUPPRESSION_ADDED`.
- Reproduction (probe `t2.py`, `t5.py`, `t9.py`; header `import test, {describe,it} from 'node:test'`):
  ```
  template title        r3: []   r4: [('tests/a.test.mjs', 2, 'SUPPRESSION_ADDED')]
  identifier title      r3: []   r4: [('tests/a.test.mjs', 3, 'SUPPRESSION_ADDED')]
  member title in loop  r3: []   r4: [('tests/a.test.mjs', 2, 'SUPPRESSION_ADDED')]   (for (const c of [..]) { test(c.name, ()=>{}); })
  concat title          r3: []   r4: [... 'SUPPRESSION_ADDED')]
  it identifier title   r3: []   r4: [... 'SUPPRESSION_ADDED')]
  subtest template      r3: []   r4: [... 'SUPPRESSION_ADDED')]   (await t.test(`sub`, ()=>{}))
  describe template     r3: []   r4: [... 'SUPPRESSION_ADDED')]
  mock.fn(impl ident.)  r3: []   r4: [('tests/a.test.mjs', 5, 'SUPPRESSION_ADDED')]
  ```
  CLI (isolated repo; file `tests/d.test.mjs` = `import test from 'node:test'; for (const c of ['a','b']) test(c, () => {}); test(\`tpl ${1}\`, () => {});`):
  ```
  r4: "tests/d.test.mjs":2: SUPPRESSION_ADDED ...   "tests/d.test.mjs":3: SUPPRESSION_ADDED ...   exit 1
  r3: exit 0
  ```
  Reachable in this repository: `tests/client/api.test.mjs:27` already uses a template-literal title. Appending `test(\`another ${1}\`, () => assert.ok(true));` to a copy of that real file as a candidate gives `r3: []  r4: [('tests/client/api.test.mjs', 72, 'SUPPRESSION_ADDED')]`; appending the same test with a string-literal title gives `[]` (probe `t3.py`).
- All instances: every non-string-literal first argument of a recognized test call (template literal, Identifier, MemberExpression, BinaryExpression, call) in `test/it/describe/context` and subtest `t.test`; `for`/`forEach`-generated tests (loop-variable titles) in all four import styles (named, default, namespace, CJS `require`; probe `t9.py` rows `title-*`, `for loop tests`, `forEach tests`). Related, present at both `bfa2fa8` and `aca807d` (same cause: any call under the `test` API namespace is treated as a test definition): `mock.method(obj, 'm')` and `mock.getter(obj, 'm')` (documented `node:test` mock API) → `SUPPRESSION_ADDED` in named/namespace/CJS styles (probe `t5.py`, `t9.py` row `mock.method`). Controls that stay clean: string-literal titles, `test('a', {skip:false}, fn)`, `mock.fn(()=>1)`, `mock.timers.enable({...})`.

## H1-R4-L2-2 — Default-import and CommonJS `describe`/`context` are no longer recognized as suites → additive tests inside them are refused as TEST_CHANGE
- Class: behaviour-change / registry-drift (regression of earlier accepted behaviour; Node binding forms listed in closed-scope clause 1). Severity: MAJOR.
- Location: `tools/h1/js_names.mjs:101` (`suiteCall` requires `value.members.length===1`), fed by `tools/h1/js_names.mjs:65-68` (`imported` gives members `['test']` for a default import or a bare `require('node:test')`, so `test.describe` resolves to members `['test','describe']`); consumers `tools/h1/parser.mjs:52` (`collect`) and `:72` (`executable`).
- Expected: Q04/AC2 — a new independent ordinary test is additive; R96 treats a describe construct as a compound region whose body is unit-wise additive. The previous matcher (`/test\.(describe|context)$/` on the resolved name) recognized these spellings.
- Actual: the describe/context statement is no longer split into shell + body units, so adding an `it`/`test` inside an existing suite changes an existing top-level unit.
- Reproduction (probe `t1.py`; CLI copies):
  ```
  base:      import test from 'node:test';  test.describe('s', ()=>{ test('a', ()=>{}); });
  candidate: same plus  test('b', ()=>{});  inside the callback
  r4: "tests/a.test.mjs":2: TEST_CHANGE ... exit 1        r3: exit 0
  base:      const {describe,it}=require('node:test'); describe('s', ()=>{ it('a', ()=>{}); });
  candidate: same plus  it('b', ()=>{});  inside the callback
  r4: "tests/c.test.cjs":2: TEST_CHANGE ... exit 1        r3: exit 0
  ```
  With a `// type: ignore[x]` on the describe (R96, probe `t6.py`) the extra `('tests/a.test.mjs', 3, 'TEST_CHANGE')` appears at r4 for `default+member`, `cjs-destructure`, `cjs-default`, `cjs-ns-alias` (`const nt=require('node:test'); nt.describe`) and `test.context`; named import, namespace import and aliased named import are unchanged.
- All instances: `import test from 'node:test'` then `test.describe/test.context`; `const test = require('node:test')` / `const nt = require('node:test')` then `.describe/.context`; `const {describe,it} = require('node:test')` (destructuring appends to the `['test']` member). Named ESM imports and namespace imports are correct.

## H1-R4-L2-3 — Same root cause as -2: `process.exit` inside an added describe/context callback is no longer detected for default-import and CommonJS spellings
- Class: hostile-input (static evasion inside the closed scope: clause 5 `process.exit`/definition-time termination) and regression of H1-R2-C4. Severity: MAJOR.
- Location: `tools/h1/parser.mjs:72-74` (`executable` descends suite callbacks only when `resolved.suiteCall(n.callee)`), `tools/h1/js_names.mjs:101`.
- Expected: contract closed scope clause 5 and R101/R98 — a listed termination site reachable at definition/collection time yields TEST_CHANGE. A describe callback runs while the file is collected.
- Actual: the callback body is not marked executable, so the listed call is ignored.
- Reproduction (probe `t16.py`; base has an existing describe, candidate appends `X('z', ()=>{ process.exit(0); });`):
  ```
  named            r3: [('tests/a.test.mjs', 4, 'TEST_CHANGE')]  r4: [('tests/a.test.mjs', 4, 'TEST_CHANGE')]
  default (test.describe)      r3: [('tests/a.test.mjs', 4, 'TEST_CHANGE')]  r4: []
  cjs-destructure (describe)   r3: [('tests/a.test.cjs', 4, 'TEST_CHANGE')]  r4: []
  cjs-default (test.describe)  r3: [('tests/a.test.cjs', 4, 'TEST_CHANGE')]  r4: []
  ```
  r4 exits 0 with no violation; the added file run exits the Node test process with code 0 before any test runs.
- All instances: the same spellings as -2 (default-import / `require` namespace / `require` destructured `describe` and `context`). `process.reallyExit` and destructured `exit` in these callbacks share the path.

## H1-R4-L2-4 — Comment-marker recognition misses real suppression spellings and case variants
- Class: text-unicode (case folding / token spelling). Severity: MINOR. Scope note: the spec text spells the marker `pragma: no cover`; this is a missed-match instance of R64 ("whitespace/embedded variants"), not a new mechanism.
- Location: `tools/h1/syntax.py:243` and `tools/h1/parser.mjs:130` (`\b(?:pragma\s*:\s*no\s*cover|type\s*:\s*ignore)\b`, case-sensitive, colon required).
- Expected: AC3/R64 — added actual `pragma: no cover` comments (whitespace variants) are `SUPPRESSION_ADDED`. Coverage.py's default exclusion pattern is `#\s*(pragma|PRAGMA)[:\s]?\s*(no|NO)\s*(cover|COVER)` (colon optional, all-lower or all-upper words).
- Actual (probe `t14.py`, candidate line `x = 1  <comment>` added to a clean file; r4 result):
  ```
  '# pragma: no cover'  -> SUPPRESSION_ADDED        '# pragma: nocover' -> SUPPRESSION_ADDED
  '# pragma no cover'   -> []                        '# PRAGMA: NO COVER' -> []
  '# pragma: NO COVER'  -> []                        '# pragma: no coverage' -> []
  '# type: IGNORE' -> [] (type checkers are case-sensitive; listed for completeness)  '# type: ignored' -> [] (correct)
  ```
  The first three empty rows are comments that coverage.py honours as exclusions. The `\b` also behaves differently in the two engines for CJK-adjacent text (Python `re` treats CJK letters as word characters, JavaScript `\b` does not): `# 注type: ignore` is `[]` in Python files; the JS regex would match the same comment text (no repository-visible consequence found beyond the inconsistency).
- Same class, JS side: a no-substitution template literal used as a literal member name is not resolved, so `test[\`skip\`]('x', ()=>{})`, `t[\`skip\`]()` and `process[\`exit\`](0)` return `[]` (probe `t13.py`), whereas `test['skip']` is detected. Scope caveat: report only if the review lead treats a no-substitution template literal as a "literal computed member" (closed-scope clause 1/2); otherwise ignore this sentence.

---

## Probes run with no finding (for the record)
- Hostile Python (`pyfuzz.py`, 44 snippets): PEP 695 type params, all `match` pattern kinds and capture scopes (module/class/function, `global`/`nonlocal`), walrus in comprehensions/lambdas, `except*`, star-import tables, relative imports, alias cycles, 300-long alias chains, 4300-digit and 5000-digit integer subscripts, 800-long attribute chain, Unicode (full-width) identifiers: no non-`INPUT_INVALID` exception; r3/r4 differential over 64 benign/malicious Python additions (`t11.py`) differs only in the intended C8/C12 directions (new star tables, async-case bases, match-capture rebinding of a baseline name).
- Hostile JS (`corpus.py`, 46 snippets incl. optional chaining, private fields, `import.meta`, top-level await, labels, bigint/regex, getters/setters, destructuring holes, `require` forms, escapes in identifiers, tagged templates): no analyzer crash (only my own invalid inputs failed). Hashbang in `.mjs` is `INPUT_INVALID` (ES2023 syntax; contract-consistent).
- Depth/size (`t7.py`, `t8.py`): JS/Python deep nesting, long member/call chains, huge integers fail as `INPUT_INVALID` without traceback; thresholds (Python `elif` chain ~400, JS binary chain ~3000) are contract-endorsed recursion refusals (R15/R75). No timing finding raised (H1-R1-C13 rejected).
- Differential JS suppression/mutation corpus (`t10.py`, 40 forms × 5 import styles): r4 detects every form r3 detected; the only differences are the intended C3 (`test({skip:true}, fn)`) and C9 (`for (assert of ..)`) additions.
- Lone-surrogate, BOM and U+2028 inputs in Python and JS (`t13.py`): no crash; diagnostics unchanged between r3 and r4.
- CLI flags (`--rep`, `--re`, `--ba`, `--base` empty/missing, `--head`, `--approval-ref`) for guard and recorder: exit 2 `INPUT_INVALID` as required; `pytest.toml`/`.pytest.toml`/`PYTEST.TOML` protected (root files per N2); `gate_config` covers `[tool.pytest]` and `[tool.ruff]` wholesale.
- Not raised (decided or intended): writes to a test-context parameter's own members (`t.shared = 1`) are still TEST_CHANGE at r3 and r4 (H1-R3-C2 scope question, left to the review lead); R102 baseline-owner writes in added bodies (H1-R3-C7, intended).
