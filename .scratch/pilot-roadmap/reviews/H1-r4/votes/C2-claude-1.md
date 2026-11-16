# C2 vote (claude-1)
Vote: REAL. Severity: MAJOR. own_repro=true

Evidence (own probe repo outside the repo; `python3 tools/check_test_integrity.py --repo <probe> --base HEAD~1 --head HEAD`; r4 = checked-out HEAD, r3 = worktree at bfa2fa8 with tools/node_modules symlinked):
- Base/candidate pairs adding an independent `test('b')`/`it('b')` inside an existing describe:
  - tests/a.test.mjs: `import test from 'node:test'; test.describe('s', ...)`
  - tests/c.test.cjs: `const {describe,it}=require('node:test'); describe('s', ...)`
  - tests/n.test.mjs: `import {test} from 'node:test'; test.describe('s', ...)`
  - tests/ok.test.mjs (control): `import {describe,it} from 'node:test'`
- r4 output: `"tests/a.test.mjs":2: TEST_CHANGE`, `"tests/c.test.cjs":2: TEST_CHANGE`, `"tests/n.test.mjs":2: TEST_CHANGE`; control ok.test.mjs not flagged; exit 1.
- r3 (bfa2fa8) output: no TEST_CHANGE for any file; exit 0.
- R96 variant (`// type: ignore[x]` above `test.describe`, add `test('b')` inside): r4 emits SUPPRESSION_ADDED (line 2) + extra TEST_CHANGE (line 3); r3 emits only SUPPRESSION_ADDED (line 2).
- Cause: js_names.mjs `suiteCall` requires `value.members.length===1`, but `imported()` gives default import, `{test}` import and every `require('node:test')` the members `['test']`, so `test.describe` resolves to `['test','describe']` and is not a suite.
- Reachability: `node -e "const t=require('node:test');console.log(typeof t.describe)"` prints `function`, so `test.describe` is a real node:test spelling.
- Requirement: contract Q04 ("A new independent ordinary test definition is additive"), AC2, R96 (Node describe construct treated as a region with inside-addition behaviour) and line 72 (describe/context recognised). Legitimate additions are refused with TEST_CHANGE where r3 accepted them: a false-positive refusal of accepted behaviour, regression from round-3 C11, reachable. Wrong result on a reachable covered input -> MAJOR.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
