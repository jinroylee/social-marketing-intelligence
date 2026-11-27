# Vote on C3: voter claude-1

**Vote:** REAL
**Severity:** MINOR (synthetic input only)
**Own reproduction:** yes. Probe `OUT/scratch-vote-C3-1/test_vote_c3.py`, run through the managed review wrapper (`pytest -q -s -c pyproject.toml --rootdir .`). Result: 3 passed, output below.

## Evidence (my own run at source 10fd76ae, code head a7c72cda)
```
V1 selected ['post-a:author_account', 'post-b:author_account']
V1 author 4300 200 governed [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00')]
V1 author 5000 503 {"api_version": 1, "kind": "error", ... "content_state": "source_free", ...
V2 control 200 governed [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'published_at', '2026-06-06T00:00:00+00:00')]
V2 12345 200 governed [... ('post-b', 'published_at', None)]
V2 int4300 200 governed [... ('post-b', 'published_at', None)]
V2 int5000 503 {"api_version": 1, "kind": "error", ... "content_state": "source_free", ...
V3 unselected date 5000 200 governed [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', None)]
```
- What happens: the selected-entries query (`src/smi_ingestion/support/reader.py:295-299`) decodes `f.value` through the driver. A stored integer longer than Python's 4,300-digit limit raises there, and `_owner_fault` (`src/smi_review/workspace.py:150-155`) turns the error into 503 for the whole inspector read. post-a's values and every other member are lost. The new date query (`:332-339`, guarded by `jsonb_typeof`) does not fail (V3).
- Requirement it breaks: S10-G15 ("a stored item that cannot be read is returned as unreadable ... the rest of the result stays") and the intent of R126 / S10-R2-Q1 (a non-text stored `published_at` is shown as null and "nothing raises at the driver decode"). V2 is the R126 input on a date assertion that is itself selected. Fixture M2 ("one support row with a `published_at` assertion") and the current-mode fallback `member['assertion_ids'][0]` (`src/smi_campaigns/comparison.py:102-105`) make that support shape reachable.
- What does not break: the literal R126 row (post-b's date not selected) returns 200 (V3). The R126 tests pass correctly, but they do not cover the selected-date shape.

## Real or synthetic input
Synthetic. Only SQL can store a 5,000-digit JSON integer (the importers' `json.loads` refuses it). The support shape is real, but my probe made it by SQL too (V2 repoints the support row). Under REVIEW.md this makes the finding MINOR at most.

## Pre-existing
The unguarded decode of `f.value` was already at baseline 8761748 (`reader.py:209`), so V1 (a huge selected `author_account`) is PRE-EXISTING in the reader. The inspector route that exposes it (`smi_campaigns/reads.py`) is new in S10.

## Relation to the decided list
Same root class as the decided known issue S10-R2-C4 (tampered stored JSON read through a driver-decoding loader gives 503 for the whole read). The column is new (`field_assertions.value`, where C4 names `evidence_sets.manifest` and `executable_profile`), and so is the tie to the exact R126 input. That is new evidence for a new instance, not a re-report of the same item. I would record it as an extra instance of C4: MINOR, fix with the same `jsonb_typeof` / decode guard, or return the item as unreadable.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
