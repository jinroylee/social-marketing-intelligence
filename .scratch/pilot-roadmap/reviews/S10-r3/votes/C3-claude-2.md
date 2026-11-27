# Vote on C3 (voter claude-2)

Vote: REAL. Severity: MINOR (synthetic input). own_repro: true.

Evidence (my own probe: OUT/scratch-vote-C3-2/test_vote_c3.py, run through dbtest_lock.sh --managed review at source_sha 10fd76ae; fixture = `multi_post_observation` (R124 setup); values set with SQL):
```
V support ['post-b', 'post-a']                       # R124 support rows cite author_account only
V sel-pub control 200 2 [('post-a','author_account','2025-01-01T00:00:00+00:00'), ('post-b','published_at','2026-06-06T00:00:00+00:00')]
V sel-pub 5    200 2 [... ('post-b','published_at',None)]
V sel-pub 4300 200 2 [... ('post-b','published_at',None)]
V sel-pub 4301 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read"}
V sel-pub 5000 503 {"code": "unavailable", ...}
V unsel-pub 5000 (R126) 200 2 [('post-a','author_account','2025-01-01T00:00:00+00:00'), ('post-b','author_account',None)]
V sel-author 5000 503 {"code": "unavailable", ...}
```
- Cause confirmed by reading: `reader.py:295-304` selects `f.value` and the driver decodes it (Python int-digit limit 4,300); only the new date query (`:332-339`) is guarded by `jsonb_typeof`. One unreadable selected value makes `IngestedEvidence.read` raise, so the whole inspector read is 503 and every other member's values are lost. This is contrary to S10-G15 ("the rest of the result stays").
- R126 taken literally ("As R124", where the support rows cite `author_account`) passes. My `unsel-pub 5000` line shows this. So the defect is not a literal R126 failure. It is the same R126 input on a support row that cites the `published_at` assertion. That row shape is real (fixture M2; the current-mode fallback `comparison.py:102-105` takes `assertion_ids[0]`), but my probe made it with SQL.
- Real or synthetic: synthetic. Only SQL can store an integer with more than 4,300 digits. The importers' `json.loads` refuses it. REVIEW.md: synthetic input is MINOR at most.
- PRE-EXISTING: the unguarded `f.value` decode is at baseline 8761748 (`reader.py:209`). The S10 inspector route that turns it into a whole-read 503 is new.
- Decided-list relation: it is in the same class as S10-R2-C3 (a deep observed value gives 503 through the same reader) and S10-R2-C4 (tampered stored JSON through driver-decoding loaders gives 503), but it is not identical to either. C3 is about recursion depth in `_json_value`. C4 names `evidence_sets.manifest` and `executable_profile`. This is a different column (`field_assertions.value`) and a different mechanism (the driver decodes a huge integer). The new evidence is small: the input is the R126 input. I recommend recording it with the S10-R2-C3/C4 known issues and not as a separate correction.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
