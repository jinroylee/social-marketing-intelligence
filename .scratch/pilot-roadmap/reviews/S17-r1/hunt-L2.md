# S17-R1-L2-1

- Class: `hostile-input` (C3.5, C3.7).
- Severity: **MINOR** (SQL-only synthetic corruption; no documented producer writes these shapes).
- Location: `src/smi_knowledge/graph/pages.py:225`; other new consumer sites: `pages.py:302`, `pages.py:531`, `src/smi_knowledge/graph/store.py:328`.
- Expected: Review request scope (g) explicitly requires wrong stored types, including lists and objects, to return the row's outcome, `stored_state_unreadable` or `invalid_graph_cursor`, never an exception. S17-G08/G08b and AC6 define the fail-closed page outcome as exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, HTTP 200. Existing SQL tamper rows E53–E57 cover these stored columns, but currently exercise decoder failures only.
- Actual: JSON decoding succeeds for null, arrays and objects, but owner loaders and the new consumers assume the expected shape. `_owner` catches only `ValueError` and `RecursionError`; `TypeError`, `KeyError` and `AttributeError` leave `KnowledgeGraph.page`. The HTTP boundary turns the error into HTTP 503 `unavailable`, rather than the fixed page status. `unknowns` as a string is also accepted as individual character reason codes.
- Real/synthetic: The graph and observations are produced through the actual F1 public owners. The malformed values themselves require direct SQL tampering, so they are **synthetic**, capped at MINOR. No provider calls or fabricated observation rows.
- Decided-list check: New evidence. The decided GF1 bounds fix is manifest state validation; this failure affects query-result/member JSON shape validation, not the already-fixed branch/seed state bounds or KL7.

## Reproduction

External probe files (repository stays unchanged):

- `L2/run_probe.py`: adds the explicit source/tests import paths and runs pytest without its cache provider.
- `L2/test_hostile.py`: creates the real F1 fixture, changes each column using `UPDATE ... SET column=%s::jsonb`, calls the real seed and branch reads, then restores that column. The HTTP probe uses the real loopback ReviewApp.

Run from the pinned source root:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/run_probe.py /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/test_hostile.py::test_tampered_shapes
```

Literal output from the shape probe (managed run `review-20261203130020-50974`; it was run before the HTTP test was appended):

```text
TAMPER knowledge_graph_searches.scope=null seed => stored_state_unreadable
TAMPER knowledge_graph_searches.scope=null branch => stored_state_unreadable
TAMPER knowledge_graph_searches.scope=[] seed => stored_state_unreadable
TAMPER knowledge_graph_searches.scope=[] branch => stored_state_unreadable
TAMPER knowledge_graph_searches.scope={} seed => stored_state_unreadable
TAMPER knowledge_graph_searches.scope={} branch => stored_state_unreadable
TAMPER knowledge_query_results.query_scope=null seed => TypeError: 'NoneType' object is not subscriptable
TAMPER knowledge_query_results.query_scope=null branch => TypeError: 'NoneType' object is not subscriptable
TAMPER knowledge_query_results.query_scope=[] seed => TypeError: list indices must be integers or slices, not str
TAMPER knowledge_query_results.query_scope=[] branch => TypeError: list indices must be integers or slices, not str
TAMPER knowledge_query_results.query_scope={} seed => KeyError: 'max_age_seconds'
TAMPER knowledge_query_results.query_scope={} branch => KeyError: 'max_age_seconds'
TAMPER knowledge_query_results.coverage=null seed => AttributeError: 'NoneType' object has no attribute 'get'
TAMPER knowledge_query_results.coverage=null branch => AttributeError: 'NoneType' object has no attribute 'get'
TAMPER knowledge_query_results.coverage=[] seed => AttributeError: 'list' object has no attribute 'get'
TAMPER knowledge_query_results.coverage=[] branch => AttributeError: 'list' object has no attribute 'get'
TAMPER knowledge_query_results.coverage={} seed => ok uncertainty=['not_complete_market_coverage', 'ranking_within_inspected_window']
TAMPER knowledge_query_results.coverage={} branch => ok uncertainty=['not_complete_market_coverage', 'ranking_within_inspected_window']
TAMPER knowledge_query_results.unknowns=null seed => TypeError: 'NoneType' object is not iterable
TAMPER knowledge_query_results.unknowns=null branch => TypeError: 'NoneType' object is not iterable
TAMPER knowledge_query_results.unknowns=true seed => TypeError: 'bool' object is not iterable
TAMPER knowledge_query_results.unknowns=true branch => TypeError: 'bool' object is not iterable
TAMPER knowledge_query_results.unknowns="TAMPER-SENTINEL" seed => ok uncertainty=['-', 'A', 'E', 'I', 'L', 'M', 'N', 'P', 'R', 'S', 'T']
TAMPER knowledge_query_results.unknowns="TAMPER-SENTINEL" branch => ok uncertainty=['-', 'A', 'E', 'I', 'L', 'M', 'N', 'P', 'R', 'S', 'T']
TAMPER knowledge_query_members.versions=null seed => TypeError: 'NoneType' object is not a mapping
TAMPER knowledge_query_members.versions=null branch => TypeError: 'NoneType' object is not a mapping
TAMPER knowledge_query_members.versions=[] seed => TypeError: 'list' object is not a mapping
TAMPER knowledge_query_members.versions=[] branch => TypeError: 'list' object is not a mapping
TAMPER knowledge_query_members.versions={} seed => KeyError: 'publication_method'
TAMPER knowledge_query_members.versions={} branch => KeyError: 'publication_method'
```

HTTP reproduction:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/run_probe.py /Users/makinarocks/smi-h2/outputs/review/e74b6646dba4468b89b8571c456ecb27/dispatches/S17-r1-review/L2/test_hostile.py::test_wrong_shape_http
```

Literal output (managed run `review-20261203130117-52189`):

```text
HTTP coverage=null => 503 {"allowed_actions": [], "api_version": 1, "checked_at": "2026-12-03T04:01:22.275855+00:00", "content_state": "source_free", "correlation_id": "5ee94de4-0ae2-47a1-aea4-d711153b690f", "data": {}, "display_valid_until": null, "error": {"code": "unavailable", "next_action": "retry-read", "phase": "request", "retry_kind": "same-read"}, "frontier": null, "kind": "error"}
```

## All observed instances

| Stored column | Failing shape | Failing consumer |
|---|---|---|
| `knowledge_query_results.query_scope` | JSON null, array, missing required key | `KnowledgeQueries.read`, `queries/store.py:162`, via `_display`/`_owner` |
| `knowledge_query_results.coverage` | JSON null, array | new `pages.py:302` (and later coverage `.get` consumers) |
| `knowledge_query_results.unknowns` | JSON null, boolean | new `pages.py:531`; string wrongly becomes character codes |
| `knowledge_query_members.versions` | JSON null, array, missing required key | mapping spread in `queries/store.py:160`; new `graph/store.py:328` for missing publication keys |

All reproduce for both seed and branch pages. The same helpers process every used ordinal. `knowledge_graph_searches.scope` is a passing control: null/list/missing-key shapes already yield the required sanitized status. Manifest shape validation is separately implemented and is not alleged to fail here.

## Other probes / limits

`L2/probe_parser.py` ran the actual `parse_page_query` with empty/whitespace, full-width numbers, Turkish case-fold character, scientific notation, 5,000 digits, signed numbers, leading zeros, unknown/abbreviated keys, a 100,000-character root, traversal-looking paths, mixed CJK/Latin, NFC/NFD accents, full-width Latin, sharp-s, fragments and exclusion strings. Malformed values were refused; generation 2147483648 parses and is subsequently refused by the owner's documented range check (already covered by staged E14 tests). No candidate from those probes. C1 human text matching itself is unchanged: `_matches` extracts the baseline expression verbatim, and the contract explicitly excludes new text matching.

No changed file/state persistence operation uses filesystem paths: page persistence is PostgreSQL only. No filesystem-save probe is applicable to this range. Database probes ran serially through the managed review wrapper. The exclusive database slot was released after the HTTP probe. `git status --short` remained empty. No full suite rerun.
