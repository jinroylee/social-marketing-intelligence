# C5 — claude-1

Vote: **REAL**
Severity: **MINOR**
Own reproduction: **true**

Evidence:
- At pinned HEAD `9b654802d08a214447fcd8669524eb43dbe3db52`, `src/smi_knowledge/graph/store.py:401-403` selects native `created_at`; psycopg decoding raises before stored-header validation.
- Contract AC4 requires damaged stored values to produce HTTP 200 with the source-free `stored_state_unreadable` header and explicitly says GR1 never answers 503 for a stored value. C3.7 includes driver decoding and out-of-range time conversion.
- Independent probe `probe-C5-claude-1.py` saves through the real graph owner, verifies a normal HTTP GR1 response, tampers only `created_at` using PostgreSQL, calls the owner and real loopback HTTP route, then restores the time and verifies success.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-C5-claude-1.py`
- Managed run `review-20261221194939-26322`; literal probe output:
```text
CONTROL HTTP 200 STATUS ok
CREATED_AT infinity OWNER DataError: timestamp too large (after year 10K): 'infinity' HTTP 503 CODE unavailable
CREATED_AT -infinity OWNER DataError: timestamp too small (before year 1): '-infinity' HTTP 503 CODE unavailable
CREATED_AT 10000-01-01 00:00:00+00 OWNER DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP 503 CODE unavailable
CREATED_AT 0001-01-01 00:00:00+14 OWNER DataError: timestamp too small (before year 1): '0001-12-31 10:00:00+00 BC' HTTP 503 CODE unavailable
RESTORED HTTP 200 STATUS ok
1 passed, 1 warning in 2.02s
```
- SQL corruption is synthetic: no normal documented producer writes these values, so MINOR applies. The old `read` also selected this timestamp, but the new `header` and GR1 expose a new path with AC4's explicit damage-handling requirement; G8/GF5 do not exempt it.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
