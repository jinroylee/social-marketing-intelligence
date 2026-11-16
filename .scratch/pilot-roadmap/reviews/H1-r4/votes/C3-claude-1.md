# C3 vote (claude-1)
Vote: REAL. Severity: MAJOR. own_repro=true

Evidence:
- Root cause confirmed: tools/h1/js_names.mjs:101 `suiteCall` requires `base==='test' && members.length===1`. A default import / `require('node:test')` binding resolves to `test` + members ['test'] (imported(): `member ?? 'test'`), so `test.describe` has members ['test','describe'] (length 2) and is not a suite call; parser.mjs:72 `executable()` then never descends into the callback, so `executed.has(n)` is false for `process.exit` there (parser.mjs:~84). Named-import `describe` (members ['describe']) and `import * as t` still work.
- Probe (own): base has an existing describe; candidate appends `X('z',()=>{ process.exit(0); });`. Ran tools.h1.syntax.syntax + differences on both sides, at HEAD (r4 product code) and at a detached bfa2fa8 worktree (removed afterwards; acorn via symlink to tools/node_modules):
  r4:  named.mjs [!terminate line 3] [(3,'TEST_CHANGE')]
       default.mjs (test.describe)        [] []
       cjsd.cjs (const {describe}=require) [] []
       cjsdef.cjs (test.describe)          [] []
       default-ctx.mjs (test.context)      [] []
       ns.mjs (import * as t; t.describe)  [!terminate line 3] [(3,'TEST_CHANGE')]
  r3:  all six rows [!terminate line 3] [(3,'TEST_CHANGE')]
- So the round-3 head detected all spellings; round-4 loses detection for default-import/require-default `test.describe|context` and for destructured `describe` from require (cjsd). Regression vs accepted H1-R2-C4 / R101 (termination site in a collection-time describe callback -> TEST_CHANGE); `import test from 'node:test'; test.describe(...)` is the canonical node:test spelling, so reachable. Contract closed-scope clause 5 lists process.exit; R101 requires recognized termination sites to give TEST_CHANGE; named-import detection retained shows intent.
- Same root cause as C2 (over-refusal side); fixing suiteCall to accept the default-import `test.test.describe` identity (or normalising the default member) should fix both.
- Instances: describe and context; process.reallyExit and destructured exit in these callbacks share the path (same executed.has gate).

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
