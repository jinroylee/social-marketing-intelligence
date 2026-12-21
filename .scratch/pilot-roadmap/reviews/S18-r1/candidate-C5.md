# C5 — Out-of-range stored created_at causes GR1 503

Baseline check: Baseline store.py:375-376 SELECT * fetches the same created_at timestamp with psycopg, and :394 calls isoformat. The identical corrupt timestamp already fails driver decoding on the old owner read; new header/GR1 add the new manifestation and damage contract.

Decided-list check: G8 and GF5 settle other stored/transport bounds, not driver timestamp decoding. New SQL-tamper evidence at the new header path; synthetic-only severity capped MINOR.

### Evidence S18-R1-L2-1

- Class: hostile-input (C3.7)
- Location: `src/smi_knowledge/graph/store.py:403`
- Expected: contract AC4 says every other damaged stored value gives the source-free `stored_state_unreadable` header, and “GR1 never … answers 503 for a stored value.” C3.7 requires checking driver decoding, including out-of-range stored times.
- Actual: GR1 selects `created_at` as a native timestamp. PostgreSQL accepts timestamps that psycopg cannot decode into Python's datetime. Decoding fails before the header validation and GR1 returns 503 `unavailable`.
- Reachability: real PostgreSQL SQL tamper followed by the real public owner and HTTP read. The corrupt values are synthetic corruption inputs; no normal producer is shown to write them, so severity is capped at MINOR.
- Instances: `created_at='infinity'`, `'-infinity'`, `'10000-01-01 00:00:00+00'`, and `'0001-01-01 00:00:00+14'` all fail in the same new header loader. No scope-field failure was found in the separate 126-case SQL matrix.
- Reproduction (all DB operations through the managed wrapper, one command):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_db.py
```

Literal output, managed run `review-20261221193338-15565` at pinned source SHA:

```text
CREATED_AT infinity OWNER DataError: timestamp too large (after year 10K): 'infinity' HTTP 503 RESULT unavailable
CREATED_AT -infinity OWNER DataError: timestamp too small (before year 1): '-infinity' HTTP 503 RESULT unavailable
CREATED_AT 10000-01-01 00:00:00+00 OWNER DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP 503 RESULT unavailable
CREATED_AT 0001-01-01 00:00:00+14 OWNER DataError: timestamp too small (before year 1): '0001-12-31 10:00:00+00 BC' HTTP 503 RESULT unavailable
SCOPE_MATRIX 126 HTTP_FAILURES 0
1 passed, 1 warning in 10.40s
```
