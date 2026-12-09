# Vote C7 — claude-1

Vote: REAL. Severity: MINOR (the input is synthetic: the prepared support is set by SQL; I found no worker path that stores two derivations of one observation for one task). own_repro=true.

Evidence:
- Contract AC6: "A support item is a distinct (`observation_id`, `derivation_id`) pair of the prepared support of the task's attempts and of its publications". It also says that with `support_count` ≤ 10,000 the read checks all items and leaves out and counts denied/revoked items, "the other keys of TR4 stay in the read; the envelope stays `governed`" (S13-Q8: "keeps the rest of the read visible").
- `src/smi_tasks/lineage/current.py:80-88` deduplicates pairs, then sends all of them in one `IngestedEvidence.validity` call. `src/smi_ingestion/support/reader.py:75` raises `invalid_support_selection` when observation IDs repeat. `current.py:106-109` re-raises any code other than the two not-found codes, so the route answers 400.
- My probe is different from the hunter's: only the attempt support moves to a real second derivation (O, D2) made by `CanonicalWriter.apply`. The publication keeps (O, D1), so the two distinct pairs come from attempt and publication support.
- Probe: `OUT/vote-C7-claude-1-work/test_probe.py`
- Command: `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p no:cacheprovider -p conftest --basetemp "$W/tmp" -s -q "$W/test_probe.py"`
- Managed run review-20261210043431-67983 (also review-20261210043419-67461, same result). Literal output:

```text
BEFORE 200 1 0
DERIVATIONS True
PORT invalid_support_selection
AFTER 400 {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None} {}
1 failed, 2 warnings in 2.21s
```

- Result: the expected result is HTTP 200 with `support_count` 2 and the superseded pair in `support_restricted`. The actual result is HTTP 400 with no lineage data. The claim reproduces. S13-decided.md has no item about this case.
- Reachability: in the worker (`worker.py:376-431`), each attempt stores the support of its own run, and the publication support is equal to that attempt support (`store.py:611-612`). I found no real path that makes this shape, so I rate it MINOR, as REVIEW.md requires for synthetic input.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
