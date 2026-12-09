# Vote C5 (claude-2)

Vote: REAL. Severity: MINOR (reachable only by an SQL tamper of stored task JSON, so synthetic input; REVIEW.md caps it at MINOR). own_repro=true.

Requirement: S13-contract AC4 "A stored JSON value of a wrong type (S13-G20): ... an object or list (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value ... TR2 answers HTTP 200." AC6: a wrong-type value "in the task row ... reads as the empty value of its type or as the unreadable value; TR4 answers HTTP 200 (S13-G20)". Constraint S13-G20: "The task reads return HTTP 200 ...". AC13 allows the shared reader to change for exactly this case. Not listed in S13-decided.md known limits.
Code at head 81f0be2: store.py:538 runs `scope - 'selection_policy' - 'capability'` in SQL for any non-dict scope (scalar -> PostgreSQL error); store.py:566/568 `dict(row['supplementation'])` and iteration of `support` without type checks; lineage/__init__.py:72 `'schedule' in task['scope']` then indexes `scope['schedule']` unguarded. Same operations in baseline 4499aa6 (store.py:497,522,524; lineage:70), so the owner defect is PRE-EXISTING, but the new S13 routes TR2/TR4 inherit it against the explicit S13 contract.

Probe (own file vote-C5-claude-2-work/test_probe.py; F13 campaign task, run once, then SQL tamper of one column):
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$W" --basetemp "$W/tmp" -s -q "$W/test_probe.py"
run_id review-20261210043243-65341; literal output:
PROBE scope=null | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: InvalidParameterValue: cannot delete from scalar | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope="x" | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: InvalidParameterValue: cannot delete from scalar | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope=7 | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: InvalidParameterValue: cannot delete from scalar | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope={"schedule": null} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: RETURN | TR2 HTTP 200 | TR4 HTTP 503
PROBE scope={"schedule": 3} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: RETURN | TR2 HTTP 200 | TR4 HTTP 503
PROBE supplementation="x" | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: ValueError: dictionary update sequence element #0 has length 1; 2 is required | TR2 HTTP 503 | TR4 HTTP 503
PROBE supplementation={"support": 2} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: TypeError: 'int' object is not iterable | TR2 HTTP 503 | TR4 HTTP 503
PROBE supplementation={"support": [null]} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: TypeError: 'NoneType' object is not subscriptable | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope=[] | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: RETURN | TR2 HTTP 200 | TR4 HTTP 200   (control)
9 passed, 1 warning in 15.72s

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
