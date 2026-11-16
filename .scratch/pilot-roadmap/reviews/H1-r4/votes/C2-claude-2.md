# C2 vote (claude-2)

Vote: REAL. Severity: MAJOR (REVIEW.md: wrong result on a reachable input the contract covers). own_repro=true.

Evidence
- Code: tools/h1/js_names.mjs `imported()` returns ref('api','test',[member??'test']) for node:test, so default import / `{test}` import / every require('node:test') give members ['test']; `test.describe` -> ['test','describe'] (length 2). `suiteCall` requires members.length===1, so these are not suites. parser.mjs `collect` then keeps the describe as one opaque unit.
- Spec: contract Q04/AC2 ("a new independent ordinary test definition is additive") and R96 treat a Node describe construct as split shell+body. Contract line 72 lists describe/context as recognised node:test forms.
- Probe (own, via tests/h1_support.Repo + tools.h1.guard.inspect; base = file with one test in describe, candidate = adds a second test inside the callback). Compared HEAD (product files == aca807d) against git worktree at bfa2fa8 (node_modules symlinked, removed afterwards):
  case                                   bfa2fa8        HEAD
  import test; test.describe             exit 0 []      exit 1 TEST_CHANGE
  import {test}; test.describe           exit 0 []      exit 1 TEST_CHANGE
  const {describe,it}=require (.cjs)     exit 0 []      exit 1 TEST_CHANGE
  const nt=require; nt.describe          exit 0 []      exit 1 TEST_CHANGE
  control import {describe,it}           exit 0 []      exit 0 []
  control import * as nt                 exit 0 []      exit 0 []
- Direction: over-refusal (false TEST_CHANGE on a purely additive test), not a missed suppression; SUPPRESSION_ADDED for the R96 case was not tested by me (relying on the hunter for that detail). Regression is introduced by e53c665 (C11) which narrowed the matcher to length===1 without handling the default/require member shape.
- Reachable: default import and CommonJS destructuring are the standard Node test spellings; node:test exposes describe on the default export.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
