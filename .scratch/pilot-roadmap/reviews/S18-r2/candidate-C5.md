# C5 — unreadable owner timestamp still makes the graph page 503

Lens: verify (accepted round-1 C5 class). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: yes.
Real-or-synthetic: SQL-corrupted stored value, synthetic-only; exercised through a real fixture and public route. Original MINOR severity retained.
- **Origin:** accepted C5 stored datetime decode class.
- **Severity:** MINOR (retain original; not escalated).
- **Tag:** hostile-input / composition; **PRE-EXISTING: yes**.
- **Location:** `src/smi_knowledge/graph/pages.py:246–258`, reached from `:264` / `:322`; actual decode at `src/smi_knowledge/queries/store.py:139`.
- **Expected:** a damaged stored value reached by the graph read fails closed to `stored_state_unreadable` under the graph owner/page unreadability promise (graph AGENTS last paragraph, pages.py `_owner` docstring; harness C3.7). The requested full-class audit expressly includes owner reads and exempts only the decided `KnowledgeGraph.read.created_at` instance.
- **Actual:** psycopg's `TimestamptzLoader` raises `psycopg.DataError`, which `_owner` does not catch. GR1 is 200/ok; the PR that follows is 503/unavailable. The source-free header therefore opens normally but the screen's initial/revalidation read cannot obtain the unreadable page status.
- **Input realism:** real fixture produced by public owners, one SQL-corrupted stored timestamp, then real public HTTP calls. Corruption itself is synthetic (as were the accepted C5 regression inputs); no provider or unsupported direct caller is needed.
- **Proved instances:** `knowledge_query_results.queried_at` on the pinned query result, independently with `infinity`, `-infinity`, and `10000-01-01 00:00:00+00`. The owner probe (`verify-stored.log`) proves DataError for all three; the HTTP probe (`verify-stored-route.log`) proves GR1 200/ok followed by PR 503/unavailable for all three. Other owner datetime fields at the same exception boundary were inspected, but are not claimed as independently reproduced instances.
- **Baseline:** `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:src/smi_knowledge/graph/pages.py` has the identical `_owner` catch of `(ValueError, RecursionError)`; the pinned-query read already used `SELECT *` at baseline. This is inherited, newly evidenced in the expressly requested class audit.
- **Correction-scope caveat:** C5 explicitly scoped its implementation to `header` and forbade changes to `read/page`. Accordingly the narrow prescribed correction is complete. This candidate is a residual class instance with new evidence, not a claim that the implementor disobeyed that scope.

Reproduction source is the self-contained `OUT/test_verify_stored.py`. Re-run only its route cases (each creates/cleans an isolated fixture schema):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider --basetemp="$OUT/verify-tmp/pytest-route-repro" "$OUT/test_verify_stored.py" -k query_timestamp_route -q -s --tb=short
```

Core reproduction, verbatim from that file:

```python
search_id = saved(client)
execute(f1.db, 'UPDATE knowledge_query_results SET queried_at=%s::timestamptz WHERE id=(SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s)', (value, search_id))
header_status, header = client.get(f'{SEARCHES}/{search_id}')
page_status, page = client.get(f'{SEARCHES}/{search_id}/pages')
# value = infinity, -infinity, or 10000-01-01 00:00:00+00
# observed: header_status=200, header.data.status=ok; page_status=503, error.code=unavailable
```

The exploratory large-producer assertion in the same external file is **not a finding**: it returned 200/ok and did not establish the hypothesized server budget refusal; the repro command deselects it. All external probe failures are intentional expected-behavior assertions against the observed residual, not failures of committed regression tests.

Literal HTTP reproduction output (verify-stored-route.log):
```text
QUERY_TIME_ROUTE infinity GR1 200 ok PR 503 unavailable
QUERY_TIME_ROUTE -infinity GR1 200 ok PR 503 unavailable
QUERY_TIME_ROUTE 10000-01-01 00:00:00+00 GR1 200 ok PR 503 unavailable
3 failed, 4 deselected, 1 warning in 4.02s
```
The three failures are the probe's assertions of the required 200/unreadable result; committed regression tests did not fail.
