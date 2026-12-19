# Vote C9 (voter claude-2)

Vote: NOT REAL
Severity: MINOR (the format needs a value; I find no defect to rate)
own_repro: true (probes in scratch-vote-C9-claude-2/)

Evidence:
- The read itself reproduces at head 4fc773fc (probe.py, `document_view(bounded_loads(...))`, Python 3.13.9):
  `depth=31/32/33/5000/10000: daily_allowance -> {'state': 'unreadable', ...} | lookback_days -> 7`.
  So depth 31, which is inside MAX_DEPTH, is also unreadable. MAX_DEPTH does not cause the result.
- The result does not come from the depth bound. Every document field has a fixed shape, and `document_view` requires
  `set(document) == set(DOCUMENT_KEYS)`, so a document has no free key. No document field can hold a nested list and
  pass the owner rule (`field_valid`, `readable_zone`). Counterfactual probe_nobound.py: I set `stored.MAX_DEPTH = 100_000`
  and `DECODE_DEPTH = 200_000`, then put nested(5000) in each field:
    `timezone/daily_at/lookback_days/daily_allowance/keywords=nested(5000) -> {'state': 'unreadable', ...}`
    `keywords[0].subject_ids=nested(5000) -> keywords {'state': 'unreadable', ...}`
    `control (no nesting) -> True`
  With any bound, a depth-5,000 document value is a wrong-type value, and D1 says that reads as unreadable (contract
  line 50: "a stored value of a wrong type ... a stored document that `_validate` refuses (each failing document field)").
  The same row E24 also says "each damaged field the D1 unreadable value".
- So no implementation can make a document field nested 5,000 deep "read". If "control 5,000 ... the controls read"
  meant that, it would contradict D1 and E24 itself. The consistent reading is that the control checks that a depth
  under the decoder limit gives the same per-field result (only that field is unreadable, and the other fields read).
  The code does that (`lookback_days -> 7`). docs/local-review.md:404 also matches the code.
- The phrase "control 5,000" has been in the E24 row since the first contract commit c99d9799, before baseline b1220cd7.
  Round 2 (6cb903ba) only added the parenthesised note. The finding's "PRE-EXISTING: no" is therefore doubtful for that text.
- The most this finding shows is unclear wording in a harness contract row. The product's behaviour does not differ
  from the spec, the contract or the docs on any reachable input.

{"candidate":"C9","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
