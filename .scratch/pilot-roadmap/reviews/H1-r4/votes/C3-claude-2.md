# C3 vote (claude-2)

Vote: REAL. Severity: MAJOR. own_repro=true.

Evidence
- Probe: scratchpad c3v/probe.py using tests/h1_support.Repo + tools.h1.guard.inspect; base has an existing describe, candidate appends `X('z',()=>{ process.exit(0); });`. Compared review head (checkout) with a detached worktree at bfa2fa8 (tools/node_modules symlinked, worktree removed afterwards).
- Output (exit_code, violations) r3 -> r4:
  named describe (mjs)      1 TEST_CHANGE -> 1 TEST_CHANGE
  named context (mjs)       1 TEST_CHANGE -> 1 TEST_CHANGE
  default test.describe mjs 1 TEST_CHANGE -> 0 []
  cjs destructured describe 1 TEST_CHANGE -> 0 []
  cjs default test.describe 1 TEST_CHANGE -> 0 []
  control: top-level process.exit(0)       1 TEST_CHANGE -> 1 TEST_CHANGE
  control: function f(){process.exit(0);}  0 [] -> 0 [] (ordinary function body, correctly not required)
- Cause: tools/h1/parser.mjs:72-74 `executable` descends a suite callback only if resolved.suiteCall(callee); tools/h1/js_names.mjs:101 suiteCall requires `value.members.length===1`, so `test.describe` (members ['test','describe'] via default import / require default) and the cjs destructured spelling resolve as non-suite; the callback body is never added to `executed`, so parser.mjs:~131 `executed.has(n)` drops the !terminate binding.
- Requirement: contract closed scope clause 5 (Node process.exit/reallyExit termination sites at definition time; ordinary function-body termination is not required) and R101 (termination sites -> TEST_CHANGE). A describe callback runs synchronously at collection, so it is a definition-time site; r3 detected it and H1-R2-C4 was ACCEPTed. Not a product-intent question; a failing Node suite can be made to exit 0 by one added describe.
- Regression vs bfa2fa8, reachable via the common `import test from 'node:test'; test.describe(...)` and cjs forms. Named-import mjs spelling still detected, so MAJOR rather than BLOCKER.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
