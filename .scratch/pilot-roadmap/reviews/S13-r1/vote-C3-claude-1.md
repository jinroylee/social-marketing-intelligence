# Vote C3 — claude-1

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper of stored coverage; REVIEW.md caps synthetic-only at MINOR). own_repro=true.

Requirement: contract AC4 "A stored JSON value of a wrong type (S13-G20): a count or scalar reads as null; ... TR2 answers HTTP 200."; constraints S13-G20 "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". TR2 `interpretation` is "(status and the six counts) or null".
Defect: src/smi_tasks/status.py:126 `interpretation.get('status') not in INTERPRETATION_STATUSES` tests frozenset membership before a type check; an unhashable list/object raises TypeError. Control: src/smi_tasks/lineage/__init__.py:104 checks `isinstance(status, str)` first (TR4 stays 200). status.py is new in the range (absent at 4499aa6), so not pre-existing.
Probe (my own): OUT/vote-C3-claude-1-work/test_probe.py; sets coverage.interpretation.status by jsonb_set on a completed F13 campaign task, then owner `tasks.status`, and `ReviewApp.api.handle` GET /api/v1/tasks/<id> and /lineage.
Command (from TREE): dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR=.../uv-cache uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=$W --basetemp $W/tmp -s -q $W/test_probe.py   (run_id review-20261210043013-61659)
Literal output:
CASE interpretation.status=[]
OWNER status RAISES TypeError cannot use 'list' as a set element (unhashable type: 'list')
HTTP /tasks/<id> 503 unavailable
HTTP /tasks/<id>/lineage 200 ok
CASE interpretation.status={}
OWNER status RAISES TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
HTTP /tasks/<id> 503 unavailable
HTTP /tasks/<id>/lineage 200 ok
CASE interpretation.status=["prepared"]
OWNER status RAISES TypeError cannot use 'list' as a set element (unhashable type: 'list')
HTTP /tasks/<id> 503 unavailable
CASE interpretation.status="x"   -> OWNER interpretation = None; HTTP /tasks/<id> 200 ok (control)
CASE interpretation.status=5     -> OWNER interpretation = None; HTTP /tasks/<id> 200 ok (control)
5 passed, 1 warning in 4.02s
Conclusion: hashable wrong types read as null, unhashable ones (list, object) crash TR2 with 503, contrary to AC4/S13-G20. Reachable only by tampering stored JSON, so MINOR.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
