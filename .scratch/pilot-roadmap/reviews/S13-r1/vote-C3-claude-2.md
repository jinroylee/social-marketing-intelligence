# Vote C3 (claude-2)

Vote: REAL. Severity: MINOR (input reachable only by SQL tamper of stored `coverage`, so synthetic; REVIEW.md cap). own_repro=true.

Requirement: S13-contract AC4 (S13-G20): "A stored JSON value of a wrong type: a count or scalar reads as null; an object or list (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value ... TR2 answers HTTP 200." Constraint S13-G20: "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty."
Cause: `src/smi_tasks/status.py:126` tests `interpretation.get('status') not in INTERPRETATION_STATUSES` (a frozenset, line 38) with no `isinstance(..., str)` guard, so an unhashable list/dict raises TypeError. Control: `lineage/__init__.py:104` guards with `isinstance(status, str)`, and TR4 stays 200. Not pre-existing: status.py and TR2 are new in the range.

Probe: OUT/vote-C3-claude-2-work/test_probe.py (finished F13 campaign task via `campaign_task`+`run`; SQL `jsonb_set(coverage,'{interpretation}', {"status": X})`; owner `tasks.status`, real HTTP TR2 and TR4 via `served_tasks`).
Command (from TREE):
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$W" --basetemp "$W/tmp" -s -q "$W/test_probe.py"
Managed run: review-20261210042800-59016. Literal output:
VOTEPROBE ["prepared"] | owner status(): TypeError: cannot use 'list' as a set element (unhashable type: 'list') | TR2 503 unavailable | TR4 200
VOTEPROBE {"s": 1} | owner status(): TypeError: cannot use 'dict' as a set element (unhashable type: 'dict') | TR2 503 unavailable | TR4 200
VOTEPROBE 7 | owner status(): RETURN | TR2 200 None | TR4 200
VOTEPROBE "prepared" | owner status(): RETURN | TR2 200 None | TR4 200
4 passed, 1 warning in 5.54s

A list or object as the interpretation status makes TR2 answer 503 instead of 200 with `interpretation` null. The hashable wrong type (integer 7) and the valid string control both give 200. This is the hunter's claim, reproduced independently.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
