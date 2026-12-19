# C8 vote — claude-2

Vote: REAL
Severity: MINOR (synthetic: no observable difference while `KEYWORD_LIMIT` is 10; it shows only if the owner constant changes)
own_repro: true

Evidence:
- Contract, definitions (S16-contract.md:19): "**Keyword limit**: `KEYWORD_LIMIT = 10`, one constant of the schedule owner, read by `_validate`, the parser and (through DR1) the client."
- The server side follows it: `schedule_reads.py:156` uses `KEYWORD_LIMIT` and `:231` sends `'keyword_limit': KEYWORD_LIMIT` in DR1.
- The client reads DR1 `keyword_limit` only for the allowance note text; the add control and the reducer guard use a copied literal 10. Own probe (scratch-vote-C8-claude-2/grep.txt):
  ```
  $ git grep -n "keyword_limit\|keywordLimit\|length < 10" 4fc773fc -- src/smi_review/static/client/discovery.mjs src/smi_review/static/client/schedule-form.mjs
  4fc773fc:src/smi_review/static/client/discovery.mjs:314:    if (keywords.length < 10) nodes.push(p.button(t => t.t('discovery.form.addKeyword'), 'addKeyword', ...
  4fc773fc:src/smi_review/static/client/discovery.mjs:437:    const allowance = at(D.schedule, schedule, 'defaults', 'daily_allowance'), limit = at(D.schedule, schedule, 'keyword_limit');
  4fc773fc:src/smi_review/static/client/schedule-form.mjs:307:      if (Array.isArray(next.edited.keywords) && next.edited.keywords.length < 10) {
  ```
- Not pre-existing: `schedule-form.mjs` does not exist at baseline b1220cd7 (`fatal: path ... exists on disk, but not in 'b1220cd7...'`); it was added in 65ba6282 within the range.
- Not in S16-decided.md, known issues or r1/r2 accepted lists.
- Why MINOR: AC6 ("the client shows no add control at 10 rows and sends no eleventh keyword") holds today because both values are 10, so no user-visible wrong result exists on any real input. The deviation is a contract/registry drift (a second source of truth for the limit) that becomes a wrong result only if the owner constant changes. REVIEW.md: a finding that reproduces only on synthetic input is MINOR at most.

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
