Vote: REAL
Severity: BLOCKER
own_repro: true
Evidence:
- Review head: a98f08d3d0256daf459d4b1b8ad897703528531b.
- Contract AC11 R7 (S16-contract.md:122) explicitly requires that “an edit made during the command stays” and determines cleanliness against the next DR1 document.
- The ordinary operator sequence is stored cap 50 → edit 55 → save → edit back to 50 while pending → receipt → newest DR1 with saved cap 55.
- Independently reproduced both reducer receipt events and the mounted discovery screen using repository DOM fixtures and the real shared freshness controller. No DB or provider calls.
- Command: node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C3-claude-1/repro.mjs
- Exit: 0. Literal output:
```jsonl
{"path":"reducer","status":"accepted","sent":55,"before":50,"after":55,"stored":55,"dirty":false}
{"path":"reducer","status":"duplicate","sent":55,"before":50,"after":55,"stored":55,"dirty":false}
{"path":"mounted form with shared freshness","enabledDuringSave":true,"sent":55,"before":"50","after":"55","stored":55,"dirty":false}
```
- src/smi_review/static/client/schedule-form.mjs:133 treats equality with the previous stored document as clean; line 138 replaces the explicit post-submission edit with 55 and clears its touched state.
- The mounted field remains enabled while saving (discovery.mjs:266–284), so this is real operator input, not synthetic-only input. Expected edited cap after DR1 is 50 with dirty=true.
- This fails AC11 R7 and silently loses input: BLOCKER under REVIEW.md. The newest read is applied normally; this is distinct from the already corrected rejected recovery-read defect.
- The checker only tests R7 inside accepted/duplicate handling (tests/client/schedule-form-check.mjs:145–147), omitting preservation through the following loaded event.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
