# H1 round 5 — hunt L3 (composition and regression)

Scope: `git diff aca807d..7c72e7b -- . ':!.scratch'` plus accepted classes over `4403f6c..7c72e7b`. Method: synthetic one-file diffs (base commit with `tests/keep.py` or the stated baseline, candidate adds the probe source) run through `tools.h1.guard.inspect`, once against `7c72e7b` and once against a temporary detached worktree of `aca807d` (removed afterwards). Probe scripts live outside the repo in the scratchpad `L3work/` directory (probe.py, n1-n9.py, py1-py3.py, c1.py). Focused regression run: `tests/test_h1_round4.py tests/test_h1_round3.py tests/test_h1_round2.py tests/test_h1_corrections.py` gave 649 passed in 217s (no failures; no existing test was edited by the correction, `git diff aca807d..7c72e7b -- tests` is additions to `tests/test_h1_round4.py` only).

## H1-R5-L3-1

- Class: behaviour-change (regression of earlier-accepted behaviour; also test-gap)
- Severity: MAJOR
- Location: `tools/h1/js_names.mjs:89-102` (`definitions`, `definition`, `testCall`), consumed by `tools/h1/parser.mjs` (`isTest` branch, `region()`, `result.tests`, `testOptions`)
- Expected: AC3 / R101 / R108 / contract scope clause 2 ("Node skip calls/options are included"; supported named/default/namespace imports of recognized APIs). Duplicate test titles (Q02 / H1-R1-C1: additive statements must not shadow existing tests) and added skip/todo/only (H1-R1-C7, H1-R3-C3) must keep being detected for every import spelling that bound the Node test API at `aca807d`. R105/R109 only asked to exclude mock APIs from the classifier, and the correction summary says only C2/C3 "share one exact suite-identity fix".
- Actual: before the correction `testCall` accepted any `node:test` API reference with at least one member, so any spelling of the callable was a test call. The correction replaced it with an exact name list `test/it/describe/context` (+ `skip|todo|only`). Spellings that resolve to the same callable through a different member name are no longer test definitions: the ES default export bound by `import {default as T} from 'node:test'`, the namespace default `nt.default(...)` (and `nt.default.skip`, `nt.default.describe`, `nt.default.it`), and the real `node:test` aliases `suite` (named import, `nt.suite`, `test.suite`, `suite.skip`). For these an added skipped/todo/only test is accepted with exit 0 and a duplicate-title test shadowing an existing one is accepted with exit 0. The identically shaped `import test from 'node:test'` form is still refused.
- Reproduction (literal probe output; "NEW" = `7c72e7b`, "OLD" = `aca807d`; each case adds one file `tests/n.mjs` to a baseline with `tests/keep.py`):

```
cases (n8.py)                                  NEW                                   OLD
import {default as T}; T('a',{skip:true},fn)  0 []                                  1 [SUPPRESSION_ADDED n.mjs:2]
import {default as T}; T.skip('a',fn)         0 []                                  1 [SUPPRESSION_ADDED n.mjs:2]
import * as nt; nt.default('a',{skip:true},fn) 0 []                                 1 [SUPPRESSION_ADDED n.mjs:2]
import * as nt; nt.default.skip('a',fn)       0 []                                  1 [SUPPRESSION_ADDED n.mjs:2]
import * as nt; nt.default.it('a',{skip:true}) 0 []                                 1 [SUPPRESSION_ADDED n.mjs:2]
import {suite}; suite('a',{skip:true},fn)     0 []                                  1 [SUPPRESSION_ADDED n.mjs:2]
import * as nt; nt.suite('a',{skip:true},fn)  0 []                                  1 [SUPPRESSION_ADDED n.mjs:2]
(n2.py) test.suite('g',{skip:true},fn)         0 []                                 1 [SUPPRESSION_ADDED n.mjs:2]
(n2.py) suite.skip('g',fn) / suite({skip:true},fn)  0 []                            1 [SUPPRESSION_ADDED n.mjs:2]
(n2.py) const {suite}=require('node:test'); suite('g',{todo:true},fn)  0 []         1 [SUPPRESSION_ADDED]
control: import test from 'node:test'; test.test.skip / test('a',{skip:true},fn)    1 [SUPPRESSION_ADDED]  (both)
```

  Duplicate-title (Q02) and the same with a skipped addition (n9.py; baseline defines titles `a` and `b` each with `assert.equal`; candidate appends a second `'a'`, or a skipped `'c'`):

```
T / nt.default / suite  duplicate a        NEW: 0 []                                OLD: 1 [TEST_CHANGE n.mjs:3, TEST_CHANGE n.mjs:5]
T / nt.default / suite  add skipped c      NEW: 0 []                                OLD: 1 [SUPPRESSION_ADDED n.mjs:5]
test                    duplicate a        NEW: 1 [TEST_CHANGE 3, TEST_CHANGE 5]    OLD: same
test                    add skipped c      NEW: 1 [SUPPRESSION_ADDED 5]             OLD: same
```

  (Header used for the first rows: `import {default as T} from 'node:test';\nimport assert from 'node:assert';` and `import * as nt from 'node:test';` with calls `T(...)`, `nt.default(...)`; deletion of an existing test is still refused in all spellings via the unit comparison, so only the addition/shadowing rules regress.)
- Instances of the class found: `default` named-import alias (`{default as X}`), namespace `.default` (calls, `.skip`, `.describe`, `.it`), `suite` as named import, namespace member, `test.suite`, `suite.skip`, CommonJS destructured `{suite}`. Hooks (`before`, `after`) and `mock.*` also dropped out of the classifier but neither carries a skip option, so no behavioural loss there (the `mock.*` drop is the intended R109 change).
- Why not covered by tests: `tests/test_h1_round4.py` STYLES and the R108/R109 cases never use `{default as ...}`, namespace `.default` or `suite`, so the 835/649 passing tests do not show the loss. `suite` is not in the contract's four-name list; the `default`-spelled forms are the stronger claim because they are the standard ESM spelling of the same default import the contract lists as supported.
- Decided-list check: not on the decided list. H1-R4-C2 (suite-identity recognition) is the accepted finding this correction fixed; this is a regression introduced by the same fix, new evidence is the OLD/NEW table above.

## Checked and found clean (no finding)

Composition and regression probes, all OLD vs NEW diffed where relevant:

- Node title/callback classifier (n1, n6, n7: about 200 cases): known titles (strings, untagged templates, `+` syntax, const titles and const aliases, literal-array `for-of`/`forEach`), unknown titles, non-literal arrays, spreads, cycles, shadowing by parameter or block, `var`/`let`/import titles, reassignment of a callback function by assignment, destructuring, update, compound/logical assignment, `for-of`/`for-in` target, nested-function write; the known-title-plus-`{skip:true}`/unknown-options and `{skip:false}` controls across 15 import/alias styles. Every refusal and clean case matches R108/R109 and docs/development.md; explicit argument-1 options are never cleared by a known title.
- Order of explicit options over derived/known classification: explicit `{skip:true}` at argument 0 or 1, spread, computed keys and `todo`/`only` stay refused in every probed style.
- Python lambda defaults (py1, py2, py3: about 70 cases, OLD vs NEW): nested lambda defaults in def/async def/class method bodies, comprehensions, f-strings, decorators, walrus, conditional expressions, alias imports (`from sys import exit as q`, `import sys as S`), `os._exit`/`os.execv`; lexical shadowing (parameters, local assignment, comprehension variable, lambda parameter vs enclosing default evaluation) gives the correct result; ordinary late-binding lambdas, `default_factory`, `monkeypatch.setattr(..., lambda ...)`, parametrize lambdas, annotations, match guards and 3.12 `type` aliases remain clean. Lambda body termination (iife, base/metaclass/annotation call of a lambda, `key=lambda: sys.exit()`) changed from refused to clean; this is the contract's explicit "a lambda body remains ordinary function-body code" (scope clause 5, R107 control), so not raised.
- Suppression marker (c1, 31 spellings x Python and JS, OLD vs NEW): Python and JS give identical verdicts for every spelling; only the intended CJK/accent-adjacent cases changed; `type: ignored`, `pragma: no coverage`, `xtype`, `_type`, `9type`, uppercase and colon-less controls stay clean.
- Template-literal members (parser.mjs `literal`, `expectationSpelling`, `js_names` object-pattern keys): behaviour matches F2 (`test[\`skip\`]`, `process[\`exit\`]`, destructured computed template keys, `assert[\`throws\`]`, `Object.defineProperty(o,\`x\`,..)` mutation); interpolated templates remain unresolved.
- Documentation (`docs/development.md`, `tools/h1/AGENTS.md`, `implementation-roadmap/gap-analysis.md` and its `.tmpl`): statements match the code for known titles/callbacks, lambda defaults, markers; the roadmap now states `--maxfail=0 --continue-on-collection-errors`, which equals `tools/check.py:96`. No remaining `--maxfail=1` claims outside `.scratch` (`git grep`).
- Hostile input: a 6000-link const alias chain used as a test title now fails closed with exit 2 `INPUT_INVALID` (recursive `title()`; previously exit 1 SUPPRESSION_ADDED), and 3000-term `+` titles fail the same way as at `aca807d` (parser recursion). These are fail-closed documented outcomes (unsupported input), not an unhandled exception, so not raised.
