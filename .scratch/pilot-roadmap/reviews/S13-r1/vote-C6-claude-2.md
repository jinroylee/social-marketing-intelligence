# Vote C6 (claude-2)

Vote: REAL. Severity: MINOR (the input is synthetic: an SQL tamper of `acquisition_tasks.scope`; no product producer writes such values). own_repro=true.

Evidence:
- Code at 81f0be2, `src/smi_tasks/status.py` `_scope`: `{key: stored[key] for key in SCOPE_KEYS if key in stored}`, and the same for `discovery`/`schedule`. This is a key allowlist only. It does not check the type or the value.
- Contract AC4 (G20): "a count or scalar reads as null". AC7: no S13 read holds "a file or manifest path, a URL other than an in-app link"; "The only free text is ... `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`". The contract already uses SQL tamper rows as AC7 tests (E20 `failure_code` `secret /tmp/x.json`, E72).
- My probe is `vote-C6-claude-2-work/test_probe.py`. It runs F13 `campaign_task` and `run`, then SQL `UPDATE acquisition_tasks SET scope=...`, then calls the real HTTP routes.
- Command (from TREE): `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR=$W/uv-cache uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=$W --basetemp $W/tmp -s -q $W/test_probe.py`. Run id: review-20261210043403-66883. Literal output:
```
BEFORE_TR2 200 {"route": "fixture-json", "route_version": "offline-fixture-v1", "manifest_hash": "288f51...", ..., "purpose": "Fill campaign account coverage", "reference_count": 1}
TR2 200 {"route": "/home/u/manifest.json", "route_version": {"text": "caption prose"}, "manifest_hash": "http://evil.example/x", "purpose": "human purpose", "catalog_digest": 7, "schedule": {"operator_id": "C:/creds/token.txt"}}
TR4 200 {"origin": "campaign", ..., "route": "/home/u/manifest.json", "route_version": {"text": "caption prose"}, "approval": null, "schedule": {"operator_id": "C:/creds/token.txt"}}
1 passed
```
- TR2 is new in this range. It shows a wrong-type scalar (`route_version` object, `catalog_digest` integer) as stored, but G20 says these read as null. It also shows a path and a URL in non-free-text keys, which AC7 does not permit.
- TR4: the authority copy in `TaskLineage.read` (lineage/__init__.py:67-72) is PRE-EXISTING (the baseline 4499aa6 has the same lines). AC6 says TR4 forwards "the installed `TaskLineage.read` `authority`", and AC13 freezes that owner result. So the TR4 half is only the new public forwarding of PRE-EXISTING behaviour. The TR2 half is the clear in-range divergence.
- Reachability: only through direct SQL tamper. Real producers write closed route, hash and actor values (see BEFORE_TR2). This makes it MINOR at most.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
