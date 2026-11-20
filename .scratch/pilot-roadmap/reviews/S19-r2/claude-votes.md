# S19 round 2 — Claude votes (blind; 2 voters per candidate)

Head 3cee82bd5a1a4b7d7635c769d43f355496c8faa9. Each voter reproduced independently (own_repro=true) through the managed wrapper or a pure-function probe.

## C1 — stored JSONB integer of 4301+ digits makes `read_window` raise (PRE-EXISTING)
- claude-1: REAL, MINOR. Own probe (/private/tmp/claude-501/s19r2c1v1/test_v1.py): 4000 digits reads as unrecorded (None); 4400 and 5000 digits raise `ValueError: Exceeds the limit (4300 digits) for integer string conversion`, from the psycopg JSONB decode in the `SELECT w.*` fetch (store.py:334), before `receipt_projection`. Violates the S19-R1-C1 instruction "never raise for any stored `elapsed_seconds`" and contract R16 (huge integers). Reachable only by direct SQL, hence MINOR. Caveat: a fix cannot stay within the "sample.py only" scope of R1-C1; a lead who reads the class as "sample.py projection totality" could treat it as out of scope.
- claude-2: NOT REAL (at most MINOR if read literally). Own probe (/private/tmp/claude-501/s19r2c1v2/test_probe_c1v2.py): 400 and 4300 digits pass; 4301 and 5000 digits fail with the same ValueError. Reasons for NOT REAL: the raise is in the driver JSON decode of any JSONB row, unchanged from b1f744d; the accepted R1-C1 was `OverflowError` inside `receipt_projection` and is fixed; R16 lists 1e30, -1 and 20.5 and R22 wrong types, not a 4300-digit integer; no supported write path can store such a value (`json.dumps` has the same limit); a fix belongs at the decode boundary of every JSONB read (a platform decision), outside the R1-C1 scope line (sample.py only, no write-path change).
- Split vote (REAL / NOT REAL), both MINOR; both reproduce the raise. The disagreement is whether the accepted instruction's literal wording ("never raise for any stored `elapsed_seconds`") or its scope line (`sample.py` only) governs. For the lead/Validator to decide.

## C2 — docs/monitoring.md:232-233 unscoped v1 `not_assessable` conditions (PRE-EXISTING text at b1f744d:201-202)
- claude-1: REAL, MINOR. Own probe (pure-function `_evaluate_live_page`): `captured_at {None} pagination_remaining True` gives `('significant_change', ['collection_saturated'], {... 'detection_count_bound': 'lower_bound'})`, so a truncated one-page detection with unknown capture times is assessed, while the unscoped bullets say `not_assessable`. Bullets are inside the round-1 C2 range (228-237) and not on its exclusion list. Caveat: bullet 2's exception partly mitigates; small wording gap of the same kind as round-1 C2.
- claude-2: REAL, MINOR. Own probe (L4 DB probe re-run through the wrapper): `CAPTURED [None, None, None]`, `RESULT significant_change []`, `RESULT2 significant_change ['collection_saturated']`. "Capture times unknown" is wrong for live pages; "eligibility" only loosely maps. Fix: scope both bullets to `distinct-post-volume-v1` or add the live-page exception, ASD-STE100, within lines 228-237; no test needed.
- Agreement: REAL MINOR.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
