# S13-R1-L3-1 — Two derivations of one observation cannot compose through TR4

- Class: `composition-order` (pair deduplication and owner validity batching).
- Severity: **MINOR**; reproduction input is **synthetic**. Both derivations are created by the real canonical owner, but SQL installs both pairs in the task's prepared support. The current worker does not produce this two-derivation prepared-support shape.
- Location: `src/smi_tasks/lineage/current.py:88` (aggregation at lines 74–81).
- Expected: contract AC6 and `docs/tasks.md` §TR4 define each distinct `(observation_id, derivation_id)` pair as a support item. Every item below 10,000 is checked; superseded support is excluded and counted in `support_restricted`, while the remaining lineage stays visible. For two real derivations of one observation, the expected result is HTTP 200, `support_count=2`, `support_restricted=1`, and one visible current pair.
- Actual: pair deduplication preserves both distinct pairs, then sends them together to `IngestedEvidence.validity`. That port's `_pairs` validator requires unique **observation** IDs (`src/smi_ingestion/support/reader.py:75`), so the read fails before it can classify either pair. The public route returns HTTP 400 `invalid_request` and no lineage data. Adding an older derivation to otherwise readable support removes the entire result.
- All instances: the single ingestion-validity call in `TaskLineage.current`, used by `GET /api/v1/tasks/{task_id}/lineage`. Both attempt support and publication support enter the same aggregate.
- Baseline: the unique-observation restriction of the validity port existed at `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`; `lineage/current.py` and this new consumer did not exist. This is a new composition mismatch, not a change to the existing validity port.
- Decided list: no decided item covers multiple derivations of one observation.

Reproduction file: `OUT/l3-pair-probe.py::test_distinct_derivations_of_one_observation`. It builds a real published F13 task, remaps its observation through `CanonicalWriter.apply` to create a second derivation (which supersedes the first), installs both pairs through the existing SQL tamper helper, and calls the real HTTP route.

Command (OUT is the request's parent directory):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR="$OUT/l3-uv-cache" PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/tests uv run --locked pytest -q -s -p no:cacheprovider -p conftest --basetemp="$OUT/l3-pair-tmp" "$OUT/l3-pair-probe.py"
```

Literal output from managed run `review-20261209170741-66309`:

```text
HTTP 400 {'api_version': 1, 'kind': 'error', 'correlation_id': '2e44a3d5-fd38-4ab9-9204-77e51bb40a46', 'data': {}, 'allowed_actions': [], 'checked_at': '2026-12-09T08:07:47.161550+00:00', 'frontier': None, 'display_valid_until': None, 'content_state': 'source_free', 'error': {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None}}
>       assert code == 200
E       assert 400 == 200
1 failed, 2 warnings in 2.20s
```

Other probes: the focused managed filter/subset, filter-before-limit, 130-task pagination, E29 owner/inbox/CLI/runnable/S12 caller, and revoked-support-before-cap checks passed (7 tests, run `review-20261209170631-65602`). `node --test tests/client/tasks.test.mjs` passed all 17 tests. Baseline diffs and old-route/ticket/retention/default/table-count searches found no additional L3 candidate. Source `git status --short` remained empty.
