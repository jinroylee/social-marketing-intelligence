# S17-R3-L1-1

- Class: `spec-intent`, `test-gap` (C2 composition-order).
- Proposed severity: **MAJOR**.
- Location: `src/smi_knowledge/graph/pages.py:705`.
- Input classification: **real**. The reproduction uses F1 through `ObservationDraft`, `CanonicalWriter.apply`, catalog registration, interpretation and publication, followed by the public loopback HTTP route. No stored row is fabricated or tampered.

Expected: contract AC9 describes the observable truncated response as `traversal_coverage.truncated: true` with a cursor. S17 §Owners requires work/coverage/truncation reporting. A branch page stopped by its explicit byte bound must report its remaining traversal as truncated. `docs/knowledge.md:396` also describes `truncated` as the combined flag for the reached bounds.

Actual: a byte-only stop returns a cursor and `bounds.bytes.reached: true`, while `traversal_coverage.truncated` is false. `_walk` keeps the byte stop solely in `bytes_reached`, then computes `truncated` exclusively from the `*_limit_reached` fields in `coverage`. Clients reading the combined flag receive a false completeness signal while eligible relationships remain for later pages.

All instances: both byte stop paths have this behavior: a next endpoint node does not fit (`pages.py:676–678`), and an endpoint has been issued but its relationship does not fit (`pages.py:689–691`). Both reach the common incomplete calculation at line 705. `test_e12_byte_limit_pages_and_one_large_item_stands_alone` and `test_e12_large_caption_node_is_held_alone_over_the_limit` assert item sizes/union or `bounds.bytes.reached` but do not assert the combined truncation flag.

Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest /Users/makinarocks/smi-h2/outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/test_l1_spec_probe.py -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/l1-pytest-temp -q -s
```

Literal relevant output (managed run `review-20261207010350-90817`):

```text
BYTE_FIRST 200 node_names ['C2'] bytes_reached True has_cursor True truncated False
>           assert data['traversal_coverage']['truncated'] is True
E           assert False is True
FAILED ../../../../outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/test_l1_spec_probe.py::test_byte_truncation_flag
1 failed, 1 warning in 1.95s
```

The test creates `F1(stack, c1_caption='Aster and Aster Cushion ' + 'x' * 4976)` and GETs `/api/v1/graph/searches/{search_id}/pages?root={A1}&max_hops=3&byte_limit=4096`. Its first response is stopped before the next node.

The relationship-stop instance is independently exercised by the stdlib AST probe (the actual `_walk`, `_adjacency`, `item_size` functions, with a 5,000-character first endpoint and one edge):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /Users/makinarocks/smi-h2/outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/l1-walk-probe.py
```

```text
2000 random graphs: paged union and unique IDs match installed traversal
{"bytes_reached": true, "coverage": {"depth_reached": 1, "hop_limit_reached": false, "inspected_relationships": 0, "node_limit_reached": false, "relationship_limit_reached": false, "truncated": false, "work_limit_reached": false}, "cursor_needed": true}
```

This is a new class, not a restatement of a decided finding. The source remained clean (`git status --short` produced no output).
