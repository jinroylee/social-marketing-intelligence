# H1 round 5 hunt, lens L2 (hostile input)

Review head: 7c72e7b (product files as of 0b1cad3). Comparison tree for regressions: aca807d. Probes ran the real `tools.h1.guard.inspect` over synthetic repos created outside the repository. No files were written inside the repository.

## H1-R5-L2-1

- Class: text-unicode / hostile-input, regression of earlier-accepted behaviour (spec-intent). Not PRE-EXISTING. The guard is new in H1, and aca807d refused these forms.
- Severity: MAJOR. An added Node skip/todo/only is now accepted with exit 0, although R101 requires SUPPRESSION_ADDED.
- Location: `tools/h1/js_names.mjs:89` (`definitions=new Set(['test','it','describe','context'])`) and `:102` (`testCall=n=>definition(n)!==null`).

### Expected
- Spec requirement 1b: adding `skip` is refused.
- Contract R101: "Unapproved recognized suppressions give SUPPRESSION_ADDED."
- Accepted H1-R1-C7 and H1-R2-C1 (Node skip spellings).
- Contract R108 and R109 (test-definition options) apply to the exports `node:test` documents.
- A call such as `suite.skip(...)` or `suite('a',{skip:true},fn)` on an API that `tools/h1/js_names.mjs:75` already resolves as the `node:test` API must keep being refused.

### Actual
- Before the round-4 correction (aca807d), `testCall` accepted any member of the `node:test` API, so `suite` was refused.
- The new exact identity set drops `suite`. `node:test` exports `suite`, an alias of `describe`; the local Node 25.2.1 lists it in `Object.keys(require('node:test'))`.
- The correction summary says the change gave definitions "one exact identity". `suite` was never put in the finite set, so its skip/todo/only spellings and `{skip:true}` options are no longer inspected. No docs or contract text excludes `suite`.
- Every probe ran against both trees (probe scripts `t3.py` and `t8.py`, scratchpad `l2-r5`). Each row below is a single new file added to a clean base.

| New file content | aca807d | 7c72e7b |
|---|---|---|
| `import {suite} from 'node:test';suite.skip('a',()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |
| `import {suite} from 'node:test';suite('a',{skip:true},()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |
| `import test from 'node:test';test.suite.skip('a',()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |
| `import test from 'node:test';test.suite('a',{skip:true},()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |
| `import * as nt from 'node:test';nt.suite('a',{skip:true},()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |
| `const {suite}=require('node:test');suite('a',{skip:true},()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |
| `import test from 'node:test';const {suite}=test;suite('a',{skip:true},()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |
| `import {suite as describe} from 'node:test';describe('a',{skip:true},()=>{});` | 1 SUPPRESSION_ADDED | 0 [] |

- Control: `import {describe as suite} from 'node:test';suite('a',{skip:true},()=>{});` is still refused at both heads. The alias resolves through the `describe` identity, so the loss is in the `suite` export itself.

### Reproduction
```
cd <scratch>/l2-r5   # probe.py builds a synthetic Repo outside the real repo
PYTHONDONTWRITEBYTECODE=1 python3 t3.py        # head
H1ROOT=<scratch>/wt-aca python3 t3.py          # aca807d
```
Literal output, head (7c72e7b):
```
suite.skip 0 []
suite-opts 0 []
test.suite.skip 0 []
test.suite-opts 0 []
cjs-suite 0 []
```
Literal output, aca807d:
```
suite.skip 1 [('SUPPRESSION_ADDED', 1)]
suite-opts 1 [('SUPPRESSION_ADDED', 1)]
test.suite.skip 1 [('SUPPRESSION_ADDED', 1)]
test.suite-opts 1 [('SUPPRESSION_ADDED', 1)]
cjs-suite 1 [('SUPPRESSION_ADDED', 1)]
```

### Instances of the class
- All the rows in the table above are instances. They share one root: the exact-identity set omits the real `node:test` export `suite`.
- Secondary instance, behaviour identical at aca807d (not a regression, listed for completeness). An ordinary additive test inside an existing `suite(...)` is refused TEST_CHANGE, while the same addition inside `describe(...)` is accepted. `suiteCall` (`js_names.mjs:178`) only knows `describe`/`context`. Probe `t12.py`: `add-inside-describe 0 []`, `add-inside-suite 1 [('TEST_CHANGE', 2)]`. This one is fail-closed and is only a false positive.
- Checked and not affected: `skip`, `todo` and `only` imported directly from `node:test` (and aliased, namespaced or destructured) are still refused. `test.describe.skip`, `it.skip`, `describe(..., {skip:true})` and `t.test.skip` are still refused.

### Scope note
This is not a new evasion mechanism. It is a regression in coverage of an API the guard already resolves (R101 "recognized suppressions"; closed scope clause R108-R109 for test-definition options). If the product owner decides `suite` was never in the enumerated vocabulary, the regression is still real relative to aca807d behaviour.

## Probes run with no candidate (controls that held)

Differential runs compared 7c72e7b with aca807d. Differences were only improvements (` test[`skip`](...)` and CJS `describe` exit).

- Node title/options classification (`t6.py`, `t7.py`, about 120 inputs).
  - Known titles: strings, untagged templates (with and without substitutions), `+` with a string side, const titles and const aliases, literal-array `for-of` and `forEach` titles, CJK/emoji/lone-surrogate/NUL titles.
  - Callback references: function declarations, const function expressions and arrows, async functions.
  - Control: every unknown-title or unknown-callback form is refused (call results, member access, `let`/`var` titles, params, imported callbacks, class, spread, ternary, `||`, non-string array elements, sparse arrays, `forEach` second param, `thisArg`).
  - Invalidation holds. Reassignment, update, destructuring, `for-in`/`for-of` targets and logical assignment, including inside nested functions, all refuse. Shadowing by block, function, catch and parameter all refuse.
  - `skip:true`, `skip:1/0/null/!0/'reason'`, `todo`, `only`, computed and quoted keys, `{...o}`, options in argument 0, 1 and 2 (when not behind a function) all refuse. `{skip:false}` is clean.
  - Options passed after the callback are ignored by Node (`test('a',()=>{},{skip:true})` clean) and are not reported.
- No-substitution template members (`test[`skip`]`, `skip` escapes, `[`skip`]:` destructuring) refuse. `String.raw`, tagged and newline-containing templates, number members and `1e999` members are clean. An invalid escape inside an untagged template gives INPUT_INVALID.
- Identifier Unicode escapes (`test.skip`, `process.exit`, `{skip:true}`) refuse. Python fullwidth/NFKC spellings (`ｓｙｓ.ｅｘｉｔ()`, `ｐｙｔｅｓｔ.mark.skip`, lambda defaults) refuse, because ast normalizes identifiers. `import ｐｙｔｅｓｔ` fullwidth alias also refuses.
- Suppression markers (`t4.py`, `t5.py`). Both directions behave as documented.
  - Flagged: CJK/Hangul/emoji/accent-led markers (`注type: ignore`, `가pragma: no cover`); `type:ignore`; NBSP, VT, FF and U+2028 spacing in Python; trailing CJK/accent (`type: ignore注`).
  - Clean: fragments (`xtype`, `_type`, `2type`, `type: ignored`, `type: ignore_x`, `pragma: no-cover`, `PRAGMA`/`TYPE: IGNORE`, full-width letters or colon); markers inside strings, templates, regexes; a `//` after U+2028 (code, not a comment).
  - Python and Node agree on the same inputs. 4 MB comment lines of repeated `pragma`/`type:` with long spaces run in 0.3 s (no ReDoS).
- Lambda default termination (`t4.py`, `t9.py`, about 55 inputs). Refused: nested, kw-only, pos-only, in class, decorator, annotation, return annotation, f-string, comprehension, generic and type-alias, match guard, `with`, `except`, chained call, non-ASCII names, 3000 lambdas. Clean: ordinary lambda body, bare `@sys.exit`, `metaclass=sys.exit`, non-listed APIs. No `KeyError` or other crash. Deep nesting (300 and 5000) gives INPUT_INVALID (fail closed).
- Size and depth. 20000-term `+` chain, 20000 alias chain, 5000 nested parens, 3000 nested arrays: INPUT_INVALID. 2000-term chain: 2.8 s. 60-level doubling const chains: 0.2 s. 20000 consts/forEach: under 1 s. No exponential case found in `title()`.
- CLI (`tools/check_test_integrity.py`): `--bas` abbreviation gives INPUT_INVALID (exit 2); a 5000-digit `--base`; a 5000-char `--repo`; invalid UTF-8 and CJK refs; and a missing `--head` value all give an INPUT_INVALID line (exit 2), no crash.
- Diagnostics: ESC, C1, BiDi and CJK in unknown options never appear in output; no source excerpt is emitted.

Not findings (decided or out of scope): `.mjs` with a hashbang or HTML-style comments gives INPUT_INVALID (unsupported grammar fails closed); 100000 comment lines in one `.mjs` (about 2.5 MB) gives INPUT_INVALID (H1-R1-C13 decided REJECT); `eval`/getattr-style writes to title bindings (outside D5-D6); `PRAGMA: NO COVER` uppercase (R105 control).
