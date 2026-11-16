# H1 round 5, lens L1 (spec intent): hunt findings

Review head `7c72e7b` (product files last changed at `0b1cad3`). Comparison copy for regressions: `git archive aca807d tools` (round-4 review head) run through the same CLI. Two candidates; both are small. Neither is on the decided list.

Probe method (all outside the repo, in my own scratch directory): each case creates a synthetic Git repo with a committed base and an uncommitted candidate, then runs `uv run --locked python <tools>/check_test_integrity.py --repo <fixture> --base HEAD`. Output is shown as `(exit, [file:line:RULE...])`.

## H1-R5-L1-1  behaviour-change (regression vs aca807d)  MINOR

**Claim.** The C1 correction replaced the broad Node test-call predicate with a whitelist, so a `node:test` `suite` (the documented alias of `describe`) is no longer treated as a test definition. Suppressions added through it were `SUPPRESSION_ADDED` at `aca807d` and are accepted at head.

**Where.** `tools/h1/js_names.mjs` `definition()` / `testCall` (the `definitions = new Set(['test','it','describe','context'])` whitelist). Old `testCall` accepted every `test.*` member (`target.members.length>0`). `tools/h1/parser.mjs:123-135` only inspects options and `.skip|todo|only` inside `if (isTest)`, so a non-definition is never inspected.

**Expected.** Contract N4 and `R109`: only mock APIs are to be excluded from the definition-options classifier ("Sharing a namespace with node:test does not make mock.fn/method/getter/timers calls test definitions"). The correction summary says no earlier accepted behaviour changed. REVIEW.md names "existing callers whose behaviour changed without the spec asking for it" as a finding class. Caveat: `suite` is not in the contract's enumerated list (`test/it/describe/context`), so this is only in scope as a regression of behaviour that was previously enforced. I did not see the earlier accepted reproductions, so I cannot say whether `suite` was among them.

**Actual.** Base: `import test, {suite} from 'node:test';\ntest('x',()=>{});\n`. Candidate appends the line shown.

```
case                                   head 7c72e7b            aca807d
suite.skip('y',()=>{});                (0, clean)              (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
suite('y',{skip:true},()=>{});         (0, clean)              (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
test.suite.skip('y',()=>{});           (0, clean)              (1, ['a.test.mjs:3:SUPPRESSION_ADDED'])
```

Instances in the same class, all with `import {suite} from 'node:test'`. The first group is all `(0, clean)` at head and `(1, SUPPRESSION_ADDED)` at `aca807d`:
- `suite.todo`, `suite.only`.
- Options: `suite('n',{todo:'x'},fn)`, `suite('n',{only:true},fn)`, `suite({skip:true},fn)`, `suite('n',{['skip']:true},fn)`, `suite('n',{...o},fn)`, `suite('n',{skip:true})`, `suite('n',undefined,fn)`.
- Callback-context suppressions: `suite('n',(t)=>{t.skip()})` and the `t.todo()`, `t.runOnly()`, `t.test('s',{skip:true},fn)`, `t.test.skip` and destructured `const {skip}=t; skip()` forms.
- Aliasing and computed members: `suite['skip']`, `const {skip:S}=suite; S(...)`, `const A=suite; A.skip(...)`, `const A=suite.skip; A(...)`.
- Nested `suite.describe.skip`, `suite.it.skip`.

Controls with the same output at both heads (so not regressions): `test.before(...)`, `test.mock.fn(()=>{},{skip:true})`.

## H1-R5-L1-2  spec-intent  MINOR

**Claim.** Duplicate static Node test names are detected only when the title is a string `Literal`. A zero-substitution template title is the same static name but is never registered, so duplicates written with it are accepted. Since C1, templates are classified as ordinary known titles (R108), so these cases are now clean. At `aca807d` they were refused, as an unknown-options candidate.

**Where.** `tools/h1/parser.mjs:125`: `if (n.arguments[0]?.type === 'Literal' && typeof n.arguments[0].value === 'string') result.tests.push(...)`. The new `literalMember()` / known-title classifier was not applied here.

**Expected.** AC2 / N3: "Detect duplicate static test definitions/names ... including within newly added files". Contract closed scope, item 3 (retained "duplicate test/class-member" rules, inside the closed scope). F2 / item 1 treat a no-substitution template as a literal string for member names. N4 forbids evaluating substitutions or concatenations, so interpolated templates and `+` are correctly out of scope. A zero-substitution template involves no evaluation.

**Actual.**

```
case (base = import test; test('k',()=>{}))                head 7c72e7b                       aca807d
add test('d',fn); test('d',fn)                             (1, [:3 TEST_CHANGE, :4 TEST_CHANGE])  same
add test(`d`,fn); test(`d`,fn)                             (0, clean)                         (1, [:3,:4 SUPPRESSION_ADDED])
add test(`k`,fn) duplicating the existing test('k')        (0, clean)                         (1, [:3 SUPPRESSION_ADDED])
new file n.mjs with test(`d`) twice                        (0, clean)                         (1, [:2,:3 SUPPRESSION_ADDED])
add test('k',fn) duplicating the existing test('k')        (1, [:2 TEST_CHANGE, :3 TEST_CHANGE])  same
```

Instances: any `test`/`it`/`describe`/`context`/`t.test` call whose title is a template with zero substitutions. Nothing outside the zero-substitution template is claimed.

Scope caveat: node:test runs same-named tests rather than letting one replace another, so the practical harm is low. The contract nevertheless defines duplicate names as a refused condition and the string-literal case is refused.

## Probes run with nothing found (round-5 diff and accepted classes)

All run at `7c72e7b`, compared with `aca807d` where noted. A diff of old and new outputs showed only the intended C1, C2/C3, C5 and C7 changes plus the `suite` regression above.

- **Suite / test identity.** About 340 combinations: nine import styles (default, named, namespace, CommonJS, aliased, `it`, `describe`, `context`, `suite`) times 38 bodies. Bodies cover skip/todo/only members, options, subtest context methods, computed and template members, aliases and exit in callbacks. Differences are only: template members now refused (C5), `test.describe` callback exit now refused (C3), and the `suite` regression.
- **Subtest forms.** Destructured subtests, `ctx[`test`]`, `ctx.test.skip/todo/only`, nested `describe`/`it` options, and `describe[`skip`]`: consistent with R108/R109.
- **Title and callback classification, 60+ cases against N4 rules 1-5.** Const chains and diamonds, `let`/`var`, destructured const, shadowing by catch/parameter/class method/`for-in`/block/function expression name, reassignment, imports, exports, generated titles via `for-of` and `forEach` (holes, spreads, rebinding, a second parameter), and options positions. No mismatch against the contract text. The only deviations from my guesses were extra arguments after a callback, which node:test ignores.
- **Python lambda defaults (F4/R107).** 25 nesting sites: decorators, class bodies in functions, comprehensions, with, f-strings, walrus, match guard, PEP 695 generics, `type` aliases, async, nested lambdas, `global`. No crash and no INPUT_INVALID. Bare-reference and ordinary-body controls stay clean. Python 3.13.9 only.
- **Marker regex (C5 / R64 / R105).** ASCII and non-ASCII separators in Python and Node. Controls hold: `ignored`, `no coverage`, `_type`, `1type`, `xtype`, uppercase, colon-less, `type: IGNORE`. The Python (new lookarounds) and JavaScript (`\b`) behaviours agree on the cases tried. Block comments, emoji and trailing CJK also match, as expected.
- **Template and escaped members.** `` test[`skip`] ``, `` test[`sk\ip`] ``, `process[`exit`]`. Substitution template `` test[`skip${''}`] `` stays clean, as intended.
- **Spec requirements 1a-1c.** Python assertion removal and weakening, `pytest.raises` removal, narrowed parametrize, deleted test, unittest `assertEqual` to `assertTrue` and `assertRaises` removal, skip/skipif/xfail/pragma/type-ignore, the four broad-except forms, and each protected path class (conftest, workflow, AGENTS, `.claude`, `.codex`, `tools/check.py`). All exit 1 with the expected rule.
- **Hostile input.** 3000-element const alias chain: fine. 20000-element chain and 3000-term string concatenation: exit 2 `INPUT_INVALID` without a trace, which I read as fail-closed and not a finding.
- **Docs and roadmap.** `docs/development.md` and `tools/h1/AGENTS.md` wording for the correction matches the code, with no drift found. Both roadmap pages (`implementation-roadmap/gap-analysis.md` and its `.tmpl`) state `--maxfail=0 --continue-on-collection-errors`. `git grep` finds no remaining `--maxfail=1` claim outside `.scratch` and the guard tests.
- **Regression suite.** `uv run --locked pytest tests/test_h1_round4.py tests/test_h1_round3.py tests/test_h1_round2.py tests/test_h1_corrections.py -q`: 649 passed in 216s. No database tests were run.
