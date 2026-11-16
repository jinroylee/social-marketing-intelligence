# C1 vote (claude-2)

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence (isolated repos, base `import test from "node:test"; test("a",()=>{});`, `check_test_integrity.py --base HEAD`; round-3 = detached worktree bfa2fa8, removed afterwards):
- Appended `test(`tpl ${1}`, ()=>{});`            bfa2fa8 rc=0   review head: "tests/a.test.mjs":3: SUPPRESSION_ADDED rc=1
- Appended `for (const c of ["x","y"]) test(c, ()=>{});`   bfa2fa8 rc=0   head: :3 SUPPRESSION_ADDED
- Appended `test("a"+"b", ()=>{});`                 bfa2fa8 rc=0   head: :3 SUPPRESSION_ADDED
- Appended `test(`n`, {skip:false}, ()=>{});`       bfa2fa8 rc=0   head: :3 SUPPRESSION_ADDED (explicit literal-false options ignored)
- Control: appended `test("b", ()=>{});`            head rc=0 (string-literal titles clean)
- Real file: HEAD copy of tests/client/api.test.mjs (line 27 already uses a template-literal title) plus appended
  `test(`another ${1}`, () => assert.ok(true));`    bfa2fa8 rc=0   head: "tests/api.test.mjs":72: SUPPRESSION_ADDED rc=1
- Cause: tools/h1/parser.mjs:32-36 `testOptions` returns argument 0 whenever it is not a function or string Literal, so line 121-122 emits unknown-options.

Judgement: the r3 fix (91c96be) is right to inspect argument 0 when it could be an options object (probe: `const o={skip:true}; test(o, fn)` passes at bfa2fa8, is flagged at head;
contract line 72 "Unknown option expressions fail conservatively", H1-R3-C3). So Identifier/MemberExpression/call titles being flagged is the contract's conservative rule,
arguably tolerable (generated tests via `for` are a policy question). But TemplateLiteral, `+`-concatenation and non-object literals can never be an options object, and the
repo's own tests already use template titles (tests/client/api.test.mjs:27, freshness.test.mjs:57). Refusing them breaks AC2 (additive ordinary test, exit 0) and
R08/R36-style additive tests, and `test(`n`,{skip:false},fn)` is refused although AC3 says literal false is not a suppression. Regression vs bfa2fa8, reachable, no pre-existing cause.
The fix is to treat arg 0 as options only if it is an Object/Identifier/Member/Call/etc. that can be an object, not Template/Binary/non-object Literal.
Not a duplicate of H1-R3-C3 (that is the opposite direction: missing detection).

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
