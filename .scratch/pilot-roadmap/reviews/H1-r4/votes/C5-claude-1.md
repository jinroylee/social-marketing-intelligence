# C5 vote (claude-1)
Vote: PRODUCT DECISION (severity if adopted: MINOR). own_repro=true

Own probe (tools.h1.syntax.syntax at HEAD, product files = aca807d; line `x = 1  <comment>` added after a clean test; node parser for JS):
  '# pragma: no cover' -> 1 suppression    '# pragma: nocover' -> 1    '#pragma:no cover' -> 1    '# type:ignore[x]' -> 1
  '# pragma no cover' -> []   '# PRAGMA: NO COVER' -> []   '# pragma: NO COVER' -> []
  '# type: IGNORE' -> []   '# type: ignored' -> []   '# 注type: ignore' -> []
  JS: test['skip']('x',()=>{}) -> [['test.skip',2]];  test[`skip`](...) -> [];  process[`exit`](0) -> [] (process['exit'](0) -> !terminate:process.exit)
All reported outputs reproduce exactly as claimed.

Why not REAL: neither requirement text settles it.
- Comments: ticket Req 1b and AC3/R29 name the marker as `pragma: no cover` / `type: ignore`; R64 asks for "whitespace/embedded variants", with examples #pragma:no cover, # type:ignore[...], embedded after other text (all detected). Colon-less `pragma no cover` and upper-case spellings are coverage.py behaviour, not stated in the spec or contract; type checkers are case-sensitive so `type: IGNORE` is correctly clean. The CJK `\b` divergence is a non-case (`注type` is not the marker).
- Template literals: closed scope clause 2/4/5 say "literal computed members"/"literal computed access". Reading A: any statically known string (a no-substitution template is one) -> real gap, trivial bypass of Node skip/exit detection. Reading B: ESTree `Literal` only (parser.mjs:84 `literal()` is exactly that) -> intended; clause 6 says to document limits rather than extend mechanisms. Nothing in the repo documents either reading.
Two readings: (1) the guard should honour coverage.py's pragma regex and treat static template strings as literals; (2) the guard implements the spec's spelling and ESTree Literal, and the rest is an undocumented limitation. If (1) is chosen, the fix is small (case-insensitive optional-colon regex in syntax.py:243 and parser.mjs:130; accept TemplateLiteral with no expressions in literal()).
{"candidate":"C5","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
