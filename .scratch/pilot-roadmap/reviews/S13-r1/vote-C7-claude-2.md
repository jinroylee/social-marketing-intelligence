# Vote C7 (claude-2)

Vote: REAL. Severity: MINOR (synthetic input only; the product path does not produce it).

Evidence:
- Contract AC6 / docs/tasks.md §TR4: "A support item is a distinct (observation_id, derivation_id) pair of the prepared support of the task's attempts and of its publications"; each item <=10,000 is checked, a left-out item is counted in support_restricted and the read stays `governed`. Nothing limits an observation to one derivation.
- src/smi_tasks/lineage/current.py:80-88 keeps distinct pairs, then sends them all in one `IngestedEvidence.validity` call. src/smi_ingestion/support/reader.py:75 (unchanged from baseline) raises `invalid_support_selection` when observation IDs repeat. current.py:106-109 re-raises that code, so the route answers 400.
- Reachability: the worker makes one attempt per task (worker.py:296, number 1); `select_run` gives the one active derivation per observation; the publication support equals the attempt support (store.py:611-612). So two derivations of one observation reach TR4 only through SQL tamper of `publication_support`. Synthetic, so MINOR at most.
- Own probe (different shape from the hunter: attempt support tampered to the NEW derivation only, publication keeps the old one; also calls the port directly):
  $W/test_probe.py, W=OUT/vote-C7-claude-2-work
  cmd: dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p no:cacheprovider -p conftest --basetemp "$W/tmp" -s -q "$W/test_probe.py"
  managed run review-20261210043516-68945, literal output:
    BEFORE tamper HTTP 200 count 1 restricted 1
    port raises invalid_support_selection
    AFTER tamper HTTP 400 {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None} data {}
    1 passed, 2 warnings in 2.25s
- Expected per AC6 for the tampered task: HTTP 200, support_count 2, the superseded pair restricted, the rest visible. Actual: 400 with no lineage data. S13-G20 already asks TR4 to stay HTTP 200 on tampered stored values, so tolerance of tampered stored support is in the ticket's scope; the decided list does not cover this case.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
