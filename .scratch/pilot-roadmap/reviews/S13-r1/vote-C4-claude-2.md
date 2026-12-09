# Vote C4 (voter claude-2)

Vote: REAL. Severity: MINOR (the input is synthetic: only an SQL tamper of `acquisition_attempts.resumed_by` gives a non-string `kind`).

Requirement: S13-contract.md line 37, Definitions "Known values" (S13-G22): an actor is known only with `kind` `human` or `automation`; "Another stored value reads as null". AC6 (line 122): each `resumed_by` entry is "a known actor or null". E71/S13-G20: tampered attempt JSON still gives TR4 200.
Cause: `src/smi_tasks/progress.py:79` tests `value['kind'] in {'human', 'automation'}` with no `isinstance(str)` check, so an unhashable kind raises TypeError. `lineage/current.py:57` calls it for each `resumed_by` item. TR4 answers 503. A string kind (`"root"`) gives null, as required.

Own probe: OUT/vote-C4-claude-2-work/test_probe.py (F13 campaign task, worker run, SQL `UPDATE acquisition_attempts SET resumed_by=%s::jsonb WHERE task_id=%s`, real HTTP TR4 `/tasks/{id}/lineage?synthetic=true`, and TR2).
Command (from TREE): dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR=".../vote-C4-claude-2-work/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=".../vote-C4-claude-2-work" --basetemp ".../vote-C4-claude-2-work/tmp" -s -q ".../vote-C4-claude-2-work/test_probe.py"
Managed run: review-20261210043027-62200 (an earlier attempt, review-20261210043017-61881, reported busy and ran nothing).
Literal output (envelope cut at 200 chars by the probe):
```
PURE [] TypeError cannot use 'list' as a set element (unhashable type: 'list')
PURE {} TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
PURE "root" None
.TR4 [{"actor_id": "w", "kind": "root"}] HTTP 200 resumed_by [None] | TR2 HTTP 200
.TR4 [{"actor_id": "w", "kind": []}] HTTP 503 resumed_by {"api_version": 1, "kind": "error", ... | TR2 HTTP 200
.TR4 [{"actor_id": "w", "kind": {}}] HTTP 503 resumed_by {"api_version": 1, "kind": "error", ... | TR2 HTTP 200
4 passed, 1 warning in 3.95s
```
Not pre-existing: `known_actor` and the TR4 projection are new in the commit range. Severity is MINOR (not MAJOR) because no documented writer stores a non-string kind: workers write `ActorContext` values. The same validator also reads the TR2 `execution_actor`, but I did not probe that path.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
