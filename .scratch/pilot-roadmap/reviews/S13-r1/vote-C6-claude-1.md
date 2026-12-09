# Vote C6 (voter claude-1)

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper of acquisition_tasks.scope). own_repro=true.

Requirement: contract AC7 "No S13 read holds source prose, a caption, ... a file or manifest path, a URL other than an in-app link ... The only free text is the human-entered purpose, search_queries and discovery.query of the TR2 scope"; contract line 95 / S13-G20 "a count or scalar reads as null". Code: src/smi_tasks/status.py:85-88 (`_scope` copies stored values under allowlisted keys without type or value checks); TR4 forwards `trace['authority']` (src/smi_tasks/lineage/current.py:115), built at src/smi_tasks/lineage/__init__.py:68-72 (identical at baseline 4499aa6: that copy is PRE-EXISTING; its public TR4 forwarding and the TR2 projection are new in range).
Synthetic only: real producers write closed values (store.py:84 route 'fixture-json'; contracts.py:95 restricts manifest adapter to {'fixture-json', ROUTE, LIVE_ROUTE}); untampered fixture shows route 'fixture-json', route_version 'offline-fixture-v1', a hex manifest_hash. So MINOR at most (REVIEW.md).
Own probe (F13 task via campaign_task + OfflineTaskWorker, then UPDATE acquisition_tasks SET scope=... ; real HTTP TR2/TR4):
  cd TREE; PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$W" --basetemp "$W/tmp" -s -q "$W/test_probe.py"
  (W=OUT/vote-C6-claude-1-work; run_id review-20261210043354-66452; first attempt review-20261210043248-65609 was "busy", no test ran)
Literal output:
  BEFORE {"route": "fixture-json", "route_version": "offline-fixture-v1", "manifest_hash": "288f5121759535d1072fe44d0f77664de856203ebb326421e429da8148fbc070"}
  TR2 200 {"route": "/home/op/manifests/private.json", "route_version": {"caption": "C6 caption text"}, "manifest_hash": "https://cdn.provider.example/v/123", "brief_id": ["C6 list scalar"], "schedule": {"operator_id": "/etc/secret.json"}}
  TR4 200 {"route": "/home/op/manifests/private.json", "route_version": {"caption": "C6 caption text"}, "brief_id": ["C6 list scalar"], "schedule": {"operator_id": "/etc/secret.json"}}
  1 passed, 1 warning in 1.62s
Conclusion: a file path, a URL and caption text are echoed by TR2 and TR4 (AC7), and wrong-type scalars (route_version object, brief_id list) are returned instead of null (S13-G20). The contract itself treats SQL tamper of stored text as in scope (E20, E72 use `secret /tmp/x.json`), so the requirement applies; the input remains synthetic.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
