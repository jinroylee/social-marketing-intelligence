# C5 — REAL

Severity: MINOR. own_repro=true.

Evidence:
- AC4 explicitly requires a source-free `stored_state_unreadable` result and says “GR1 never cuts an echo and never answers 503 for a stored value.” G8/GF5 do not exempt stored `created_at` driver failures.
- At `src/smi_knowledge/graph/store.py:403`, `header` fetches native `created_at`; psycopg raises before the stored-value checks can run.
- Independent probe: `probe_C5_claude_2.py` saves through the public owner, SQL-tampers only `created_at`, then calls both public `header` and loopback HTTP GR1. No hunter probe was used.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_C5_claude_2.py`
- Managed run `review-20261221195139-28416` confirmed source SHA `9b654802d08a214447fcd8669524eb43dbe3db52`, exit 0. Literal output:
```text
CONTROL HTTP=200 status=ok
VALUE='infinity' OWNER=DataError: timestamp too large (after year 10K): 'infinity' HTTP=503 code=unavailable
VALUE='-infinity' OWNER=DataError: timestamp too small (before year 1): '-infinity' HTTP=503 code=unavailable
VALUE='10000-01-01 00:00:00+00' OWNER=DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP=503 code=unavailable
VALUE='0001-01-01 00:00:00+14' OWNER=DataError: timestamp too small (before year 1): '0001-12-31 10:00:00+00 BC' HTTP=503 code=unavailable
1 passed, 1 warning in 1.92s
```
- These timestamps require synthetic SQL corruption; no documented producer path was shown to create them, so the REVIEW.md synthetic-input cap makes severity MINOR.
- The old `read` path also decoded `created_at`, but GR1/header are new and expressly promise the damage result; this is a new covered surface.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
