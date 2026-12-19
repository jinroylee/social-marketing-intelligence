Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Review HEAD independently confirmed as `a98f08d3d0256daf459d4b1b8ad897703528531b`; the reducer is new in the product range.
- Contract AC11 R7: “an edit made during the command stays”; E75 requires the later edit to remain dirty after the receipt and DR1.
- `src/smi_review/static/client/schedule-form.mjs:133` treats equality with the previous stored document as clean; line 138 then replaces the later edit with the new stored document.
- Independent command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C3-claude-2/repro.mjs` (exit 0).
- Literal output:
```jsonl
{"case":"reducer","response":"accepted","submitted":55,"beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"case":"reducer","response":"duplicate","submitted":55,"beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"case":"mounted screen","fieldEnabledDuringSave":true,"submitted":55,"beforeRead":"50","afterRead":"55","stored":55,"dirty":false}
```
- The mounted-screen probe uses production `mountDiscovery` and `createFreshness`, repository DOM/DR1 fixtures, ordinary input/click events, and a delayed command response. Input is real: valid cap values entered through an enabled field.
- The newest v2 read is applied normally; no rejected recovery read is involved, so this differs from decided round-1 C1.
- R7 is checked only on the receipt transition at `tests/client/schedule-form-check.mjs:145-147`; the destructive transition is the subsequent `loaded` event.
- The documented acceptance criterion fails on reachable operator input, warranting BLOCKER under REVIEW.md. No database or shared suite was run; supplied records report 6,820 Python passes and the expected guard stop.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true,"evidence":"Independent reducer accepted/duplicate and mounted-screen probes preserve 50 until DR1, then replace it with submitted 55 and report dirty=false; violates AC11 R7 and E75 on enabled operator input."}
