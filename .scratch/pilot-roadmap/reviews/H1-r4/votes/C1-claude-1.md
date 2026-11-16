# C1 vote (claude-1)

Vote: REAL. Severity: MAJOR. own_repro=true

Cause (tools/h1/parser.mjs:32-36, used at :121-122): testOptions() returns argument 0 whenever it is not a
function and not a string Literal, so a template/identifier/member/concat title is classified as an
"unknown-options" expression -> SUPPRESSION_ADDED. A title is not an options object; with such a title the
real options argument (arg 1) is also never inspected.

Own repro (isolated repo; base `import test from "node:test"; test("a", ()=>{});`, candidate appends
`for (const c of ["x","y"]) test(c, ()=>{});`, test(`tpl ${1}`, ()=>{}); test(`n`, {skip:false}, ()=>{});`),
`python3 tools/check_test_integrity.py --base HEAD~1 --head HEAD --repo <repo>`:
- review head (bf31598 working tree, product files = aca807d):
  "tests/a.test.mjs":3: SUPPRESSION_ADDED ...   ":4: SUPPRESSION_ADDED ...   ":5: SUPPRESSION_ADDED ...   (exit 1)
- round-3 head bfa2fa8 (worktree, tools/node_modules symlinked): only the "comparison base=.. head=.." line, exit 0
- control at both heads: appended test(`n`, {skip:true}, ()=>{}) -> ":6: SUPPRESSION_ADDED" (still correctly flagged).

Requirement: H1 AC2 (additive ordinary tests allowed, exit 0) vs AC3/N4 (flag skip/todo/only not literal false,
unknown options expressions). A computed/loop-generated title is an ordinary additive test, not an options
expression; r3 accepted it, r4 refuses it with a message telling the agent to seek product-owner approval.
Reachable on common Node idioms (for/forEach-generated tests, template-literal titles; the repo's own
tests/client/api.test.mjs already uses a template title). Regression from the round-3 C3 correction (91c96be).
Not PRODUCT DECISION: spec says ordinary additive tests pass; only options position 0 vs 1 depends on arg shape.

jsonl:
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
