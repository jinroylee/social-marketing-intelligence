# C5 vote (claude-2)
Vote: REAL. Severity: MINOR. own_repro: true.

Probe (scratch repo, base commit with tests/test_x.py + tests/x.test.mjs; one added line per case; guard run as
`python3 -I tools/check_test_integrity.py --base HEAD~1 --head HEAD`, review head product files):
  Python, added `x = 1  <comment>` inside a new helper:
    '# pragma: no cover'  -> SUPPRESSION_ADDED      '# pragma: nocover' -> SUPPRESSION_ADDED
    '# type: ignore'      -> SUPPRESSION_ADDED
    '# pragma no cover'   -> clean                   '# PRAGMA: NO COVER' -> clean
    '# pragma: NO COVER'  -> clean                   '# type: IGNORE'     -> clean (type checkers are case-sensitive; not a defect)
  Node, added line after `test('a',()=>{})`:
    test['skip']('x',()=>{})   -> SUPPRESSION_ADDED
    test[`skip`]("x",()=>{})   -> clean
    process['exit'](0)         -> TEST_CHANGE
    process[`exit`](0)         -> clean
Cause: tools/h1/syntax.py:243 / tools/h1/parser.mjs:130 regex requires lowercase and a colon; parser.mjs:84 `literal()`
accepts only ESTree Literal, so a no-substitution TemplateLiteral (statically known string) is not treated as literal.

Assessment: the three coverage.py-honoured comment spellings (default exclusion regex accepts [:\s]? and case variants)
actually exclude lines from coverage, so the "add pragma: no cover" evasion (ticket 1b, AC3, R64 "whitespace/embedded
variants") passes silently. The template-literal member forms are statically resolvable and the closed scope says
"literal computed members"; `test['skip']` is detected, `test[`skip`]` is not, with no documented limitation
(docs/development.md and tools/AGENTS.md do not mention it). Reachable only via deliberate evasion, narrow, no data loss,
so MINOR. Caveat: the colon-less/case spellings are outside the ticket's literal marker text, which makes this
borderline; the template-literal half is the stronger part. `# type: IGNORE` and the CJK `\b` point are not defects.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
