# H1 round 4 hunt, lens L3 (composition and regression)

Review head `aca807d`; comparison point for regressions is the round-3 head `bfa2fa8`. Method: differential probing. Two detached worktrees (`bfa2fa8`, `aca807d`) ran `tools/check_test_integrity.py --repo <isolated git repo> --base <base> --head HEAD` over about 190 base/candidate pairs (Node: contexts, destructuring, namespaces, require, suites, options, assert/process/mutation, for-in/of; Python: match captures, star tables, unittest/async bases, mutations, terminations, skips, broad handlers, bindings). Probes live outside the repo. Only the pairs below differed in a way the correction or the contract does not call for.

## H1-R4-L3-1 — Ordinary additive Node tests whose name is not a plain string literal are refused as SUPPRESSION_ADDED (behaviour-change)

- Severity: MAJOR
- Location: `tools/h1/parser.mjs:32-36` (`testOptions`) used at `tools/h1/parser.mjs:121-122`; introduced by the C3 correction (commit 91c96be).
- Expected: AC2 allows additive ordinary test definitions; AC3 / N4 flags skip/todo/only and option properties whose value is not literal false, and "unknown option expressions". The accepted C3 correction only requires that an options object in argument position 0 is inspected. A test name given as a template literal or concatenation is not an options expression. The repository's own tests use that spelling (`tests/client/api.test.mjs:27`, `tests/client/freshness.test.mjs:57`). Explicit options in argument 1 (`{skip:false}`) must not be dropped in favour of a derived reading of argument 0.
- Actual: `testOptions` returns argument 0 for every first argument that is not a function and not a string `Literal`. A template-literal, concatenated, identifier or member-expression name is then treated as an "unknown options expression". The explicit options object in argument 1 is ignored. Result: `SUPPRESSION_ADDED` on an ordinary new test. Behaviour at `bfa2fa8` was exit 0.
- Reproduction (self-contained, uses the checked-out tools at the review head and the `bfa2fa8` worktree):

```
$ /private/tmp/claude-501/l3work/repro.sh x tests/client/new.test.mjs b1.mjs c1.mjs
# base file:  import {test} ...; test('existing', () => assert.equal(1, 1));
# candidate adds: for (const n of [1, 2]) test(`extra case ${n}`, () => assert.equal(n, n));
== bfa2fa8
comparison base=6b17d70f... head=028388c1...
exit=0
== aca807d
comparison base=6b17d70f... head=028388c1...
"tests/client/new.test.mjs":4: SUPPRESSION_ADDED: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=1
```

Same test added to a copy of the real `tests/client/api.test.mjs` (taken from `aca807d`), differential probe `/private/tmp/claude-501/l3work/p9.py`:
`[DIFF] real-api.test.mjs + template-literal test: old=0 new=1`, `"tests/client/api.test.mjs":72: SUPPRESSION_ADDED`.

- All instances found (each old=0, new=1 with `SUPPRESSION_ADDED`; probe scripts `p1.py`, `p2.py`, `p11.py`):
  - `test(\`case ${1}\`, fn)`; `test(\`plain\`, fn)` (template without expressions)
  - `test('a'+'b', fn)`; `test(1, fn)`
  - `const title='t'; test(title, fn)`; `test(c.name, fn)`; `describe(g, ...)`
  - `describe(\`g\`, () => { it('z', ...) })`
  - explicit false options dropped: `test(\`n\`, {skip:false}, fn)`, `it(\`z\`, {skip:false}, fn)`, `t.test(\`z\`, {skip:false}, fn)`
  - subtests: `t.test(\`z${1}\`, fn)`, `t.test(n, fn)`
  - `function f(){}; test(f);` (callback by reference)
- Still the same as before (correctly flagged): `test(\`z\`, {skip:true}, fn)`, `test('n', {skip:true}, fn)`.
- Note: template-literal names are also not registered in `result.tests` (`parser.mjs:119` requires a string `Literal`), so duplicate-name detection does not see them. That is pre-existing and not claimed here.

## H1-R4-L3-2 — Node suites reached through a default/`{test}` import or `require('node:test')` are no longer recognised as suites; additive tests inside them are refused (behaviour-change, regression of accepted R96/C11 behaviour)

- Severity: MAJOR
- Location: `tools/h1/js_names.mjs:101` (`suiteCall`, requires `members.length===1`) combined with `tools/h1/js_names.mjs:65-67` (`imported()` gives the default import, the `{test}` named import and every `require('node:test')` the members `['test']`); consumers `tools/h1/parser.mjs:52` (`collect`) and `tools/h1/parser.mjs:72` (`executable`). Introduced by the C11 correction (commit e53c665).
- Expected: AC2 / R96: an independent test added inside an existing Node describe construct is an ordinary additive test; only the suppression-region rule (AC3 / Q02) may refuse it. `node:test` exports `describe`, `it` and `context` as named exports, as `test.describe` / `test.context`, and as properties of the CommonJS module object. C11 asked only to stop unanchored lookalike names matching. At `bfa2fa8` the suite regex `test\.(describe|context)$` matched all of these spellings.
- Actual: for a default import, `{test}` import or `require`, the callee `test.describe` / `describe` resolves to `test.test.describe`, so `members.length===2` and `suiteCall` is false. The describe body is then treated as one opaque unit, and an added test inside it changes that unit: `TEST_CHANGE`. Behaviour at `bfa2fa8` was exit 0. Only ESM named imports (`import {describe,it}`) and `import * as ns` still work.
- Reproduction:

```
$ repro.sh x tests/client/g.test.mjs b2.mjs c2.mjs
# base:      import {test} from 'node:test'; test.describe('group', () => { test('a', () => {}); });
# candidate: adds test('b', () => {}); inside the describe body
== bfa2fa8
exit=0
== aca807d
"tests/client/g.test.mjs":2: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=1

$ repro.sh x tests/client/g.test.cjs b3.cjs c3.cjs
# base:      const {describe, it} = require('node:test'); describe('group', () => { it('a', () => {}); });
# candidate: adds it('b', () => {}); inside the describe body
== bfa2fa8
exit=0
== aca807d
"tests/client/g.test.cjs":2: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
exit=1
```

- All instances found (each old=0, new=1 `TEST_CHANGE` on an ordinary added `it`/`test` inside an existing suite; scripts `p4.py`, `p10.py`):
  - `import test from 'node:test'` then `test.describe(...)` and `test.context(...)`
  - `import {test} from 'node:test'` then `test.describe(...)`
  - `const {describe,it}=require('node:test')` in `.cjs` and `.js`; `const {describe:d,it}=require(...)`
  - `const test=require('node:test'); const {describe,it}=test;` and `test.describe(...)`
  - `import test from 'node:test'; const {it,describe}=test;`
- Controls still working: `import {describe,it}`, `import {context as describe}`, `import * as nt` then `nt.describe`.
- Also changes the Q02 / R96 association diagnostics for these spellings: an added inner test now yields an extra `TEST_CHANGE` next to `SUPPRESSION_ADDED` (for example `default-test.describe` with `// type: ignore`: old `SUPPRESSION_ADDED`; new `TEST_CHANGE` + `SUPPRESSION_ADDED`).

## Probes with no finding (kept for the record)

Same output at `bfa2fa8` and `aca807d` (about 160 pairs), including: Python skip/xfail/importorskip/mark/param/pytestmark, skipTest on same-file subclasses and mixins, API replacement by def/class/with/for/del/import-as/except-as/augmented/annotated/unpack, `__test__` writes, sys.exit/raise SystemExit/exec forms, sys.modules/setattr/reload, baseline-owner writes in module and function bodies, global/nonlocal, local-owner controls, broad handlers, type-ignore/pragma; Node context skip/todo/runOnly, destructured contexts, namespace imports, process.exit forms, Object.assign/defineProperty on assert/test/cfg/ctx, globalThis writes, describe-body suppression association (inside/outside/shifted), for-in/of with local targets, 1000-member chains (0.5 s) and 4000+ chains (INPUT_INVALID, documented).

Differences that are the intended correction (not findings): hex-named `ctx<hex>` identifiers no longer treated as contexts (C2); `for (x of ...)`, `for (obj.p in ...)` baseline targets now refused (C9); Python match captures now declared in lexical scope, module-level captures of baseline names refused (C8); `from unittest.case import *`, `from _pytest.outcomes import *`, `unittest.async_case` bases recognised (C12); `.pytest.toml`/`pytest.toml` protected (C4); `import ... from 'assert'` now recognised as the assert API (benign widening, additive rebinding of such a name is refused).

Observed, judged outside the contract, not raised: two star imports that bind the same object under different canonical paths in one new file (`from unittest import *` plus `from unittest.case import *`, or `from pytest import *` plus `from _pytest.outcomes import *`) give `TEST_CHANGE` (contract excludes "different import targets"); nested `tests/pytest.toml` / `tests/pytest.ini` additions are not protected (contract N2 says root gate configuration). Recorder: new index preflight and `RerunAvailable` path read; no regression found (index.lock lives under the permitted scratch root, ordering identity lock then index lock is consistent).

Cleanup: worktrees under `/private/tmp/claude-501/l3.*` are scratch and detached; they are removed below after this file is written.
