# Vote C8 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract definitions (S16-contract.md:19): "Keyword limit: `KEYWORD_LIMIT = 10`, one constant of the schedule owner, read by `_validate`, the parser and (through DR1) the client." DR1 carries `keyword_limit` (contract line 59).
- My probe at product head 4fc773fc (saved in scratch-vote-C8-claude-1/probe.txt):
  src/smi_review/static/client/discovery.mjs:314:    if (keywords.length < 10) nodes.push(p.button(t => t.t('discovery.form.addKeyword'), 'addKeyword', ...
  src/smi_review/static/client/discovery.mjs:437:    const allowance = at(D.schedule, schedule, 'defaults', 'daily_allowance'), limit = at(D.schedule, schedule, 'keyword_limit');
  src/smi_review/static/client/schedule-form.mjs:307:      if (Array.isArray(next.edited.keywords) && next.edited.keywords.length < 10) {
  src/smi_tasks/schedules/__init__.py:29:KEYWORD_LIMIT = 10
  src/smi_review/schedule_reads.py:231: 'keyword_limit': KEYWORD_LIMIT
- So the client reads DR1 `keyword_limit` only for the allowance note; the add-control gate (render) and the `addKeyword` reducer guard use a copied literal 10. The contract's stated single source of truth does not hold for the client gate.
- Both files are new in the range (schedule-form.mjs absent at b1220cd7), so not PRE-EXISTING.
- Observable behaviour today is identical, because the owner constant is 10. A difference appears only if KEYWORD_LIMIT changes, which no file or documented user path produces now: synthetic per REVIEW.md 4.3, so MINOR at most. It is contract drift (copied literal), not a wrong result for any current input.

jsonl: {"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
