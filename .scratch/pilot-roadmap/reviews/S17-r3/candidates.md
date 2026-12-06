# S17 round 3 candidates (final merge)

Review head 7f6eba911ffa78dcf6b999001e16687ab8367856 (product paths equal to a3f8623). Baseline for PRE-EXISTING: d952b3da4ddb3351559a86db174db381552596ea (checked with `git show <baseline>:<path>`).
Sources merged: verify-r2.md (PARTIAL item S17-R2-C1 → C1; Codex lead), hunt-L1.md and hunt-L2.md (Codex lead's hunters), hunt-L3.md and hunt-L4.md (fresh hunters of this Claude lead). No duplicates across sources: each finding names a different defect; the closest pair (C2 truncated flag on a byte stop, C4 `empty` status with a cursor) are two separate expressions in `pages.py` (:705 and :514) with different expected values.
Dropped: none. No finding repeats a decided item (S17-decided.md: KL1–KL7, GF1–GF4, R1-C1..C6 FIXED, R2-C1 ID lists, R2-C2 known three instances). Not candidates: the L4 "potential risk" (expiries/traversal echo, no reproduction) and the L4 `node_limit=1` related edge (not claimed by its hunter).
Note: hunt-L3 states that no page can exceed 1,048,576 bytes; C1 is a reproduced counterexample from verify-r2.md. The voters decide.
NO VOTES in this file.

Count: 6 candidates. Proposed severity: MAJOR 1 (C2), MINOR 5. PRE-EXISTING: 0.

## C1 — capture-time metadata bypasses the page response budget (S17-R2-C1 PARTIAL)

- Source finding(s): verify-r2.md S17-R3-VERIFY-1
- Lens(es): verify step (C2/C3/C4 classes)
- Tags: composition-order, hostile-input, doc-drift
- Proposed severity: MINOR as proposed by the verify step; it records that the partial-correction rule of an accepted MAJOR (REVIEW.md) could retain MAJOR on real input — for the voters to decide
- file:line: src/smi_knowledge/graph/pages.py:591; src/smi_knowledge/queries/scope.py:22-26; src/smi_review/graph_views.py:104-107; src/smi_review/api/contracts.py:217-219; docs/knowledge.md:437
- Real-or-synthetic input: REAL (public GraphScope / form parser and public producers; no SQL)
- PRE-EXISTING: NO. `git show d952b3da4ddb3351559a86db174db381552596ea:src/smi_knowledge/graph/pages.py` → fatal: path exists on disk, but not in the baseline. The unbounded timestamp acceptance in queries/scope.py exists at the baseline, but the page result echo and the page route are new.
- Decided-list check: Not on the decided list; R2-C1 is FIXED only for the ID lists; new evidence: public producer, not the R2-C2 SQL tamper.
- All instances: captured_from and captured_to × seed and branch × byte_limit 4,096 / 262,144 / 786,432 (12 reproduced rows). Other statuses not claimed.
- Expected / actual / reproduction: verbatim from the source finding below.

**Candidate ID:** S17-R3-VERIFY-1. Class C2 composition-order / C3 hostile-input / C4 doc drift. **Recommended severity: MINOR**, because this is a rare but reachable public input with an unusually long, valid timestamp spelling. It is **not synthetic** under REVIEW.md: both `GraphScope` and the installed form parser admit it, and the source observation is written and published through public owners. No SQL fabricates facts or tampers stored JSON.

Partial-correction interpretation: the ID-list implementation is fixed; the wider binding AC9/S17-R2-C1 sentence “every page ... HTTP 200 ... at every byte_limit” is not fully fixed. The supplied round-2 acceptance records tally severity MINOR and Validator severity MAJOR. I have not silently converted the tally to MAJOR. If the review lead treats this as residual of an accepted MAJOR (including Validator severity), the protected partial-correction rule would retain MAJOR on this real input; later blind severity voting should decide that interpretation independently.

Expected: supplied contract AC9 and binding constraint S17-R2-C1 require HTTP 200 and raw body ≤ 1,048,576 bytes at every admitted byte_limit. Item admission and oversize skipping must continue to work.

Actual: `src/smi_knowledge/graph/pages.py:591` echoes raw `captured_from` and `captured_to` into result metadata outside all byte/ID accounting. The installed `GraphScope` delegates date validation at `graph/store.py:39–41` to `queries/scope.py:72–76`; `timestamp` at :22–26 accepts arbitrary fractional-second length through `datetime.fromisoformat`. `src/smi_review/graph_views.py:104–107` passes the form value through. A 300,026-byte timestamp with 300,000 fractional zeros parses to an ordinary instant. Beside an admitted 785,726-byte content item, even the page dictionary alone exceeds 1 MiB, before envelope bytes. The HTTP serializer at `src/smi_review/api/contracts.py:217–219` emits HTTP 500 `response_too_large`.

All instances exercised: **both date fields × seed and branch × byte_limit 4,096/default/786,432**. This is new evidence independent of the known SQL-tamper S17-R2-C2.

Literal output of managed public-producer probe `review-20261207005528-85140` (each row had owner_status ok, nodes 1, items_bytes 785726, date_bytes 300026):

| Date field | Page | byte_limit | Page dictionary bytes | Actual HTTP / error |
|---|---|---:|---:|---|
| captured_from | seed | 4096 | 1088919 | 500 / response_too_large |
| captured_from | seed | 262144 | 1088921 | 500 / response_too_large |
| captured_from | seed | 786432 | 1088922 | 500 / response_too_large |
| captured_from | branch | 4096 | 1089595 | 500 / response_too_large |
| captured_from | branch | 262144 | 1089597 | 500 / response_too_large |
| captured_from | branch | 786432 | 1089597 | 500 / response_too_large |
| captured_to | seed | 4096 | 1088919 | 500 / response_too_large |
| captured_to | seed | 262144 | 1088921 | 500 / response_too_large |
| captured_to | seed | 786432 | 1088922 | 500 / response_too_large |
| captured_to | branch | 4096 | 1089595 | 500 / response_too_large |
| captured_to | branch | 262144 | 1089597 | 500 / response_too_large |
| captured_to | branch | 786432 | 1089597 | 500 / response_too_large |

Rerunnable probe command (run from the managed review source; the wrapper supplies the private database binding):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -c '
import sys, tempfile, json
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "tests"))
from conftest import stack
from test_graph_pages import Builder, SERVER, get, source
from test_review import running
from smi_review import ReviewApp
from smi_review.graph_views import scope_from_form
from smi_knowledge.graph import GraphPageBounds
with tempfile.TemporaryDirectory(prefix="s17-r3-cap-") as tmp:
    fixture = stack.__wrapped__(Path(tmp))
    values = next(fixture)
    try:
        builder = Builder(values, catalog=None)
        builder.post([("near", "near-author", "n" * 784000)])
        with running(ReviewApp(builder.db)) as url:
            for key, year in [("captured_from", "2026"), ("captured_to", "2027")]:
                stamp = year + "-01-01T00:00:00." + "0" * 300000 + "+00:00"
                scope = scope_from_form({key: [stamp], "kinds": ["content"], "entity_limit": ["1"]})
                search = builder.graph.search(scope, SERVER, request_id="r3-long-" + key)["search_id"]
                for mode in ["seed", "branch"]:
                    root = source("account", "near-author") if mode == "branch" else None
                    for byte_limit in [4096, 262144, 786432]:
                        page = builder.graph.page(search, SERVER, root_id=root, bounds=GraphPageBounds(byte_limit=byte_limit))
                        query = "?byte_limit=" + str(byte_limit) + ("&root=" + root if root else "")
                        status, body, raw = get(url, "/api/v1/graph/searches/" + search + "/pages" + query)
                        print(json.dumps({"date_key": key, "date_bytes": len(stamp), "mode": mode, "byte_limit": byte_limit,
                            "owner_status": page["status"], "nodes": len(page["nodes"]), "items_bytes": page["bounds"]["bytes"]["actual"],
                            "page_json_bytes": len(json.dumps(page, ensure_ascii=False, separators=(",", ":")).encode()),
                            "http_status": status, "error_code": body.get("error", {}).get("code")}))
    finally:
        try:
            next(fixture)
        except StopIteration:
            pass
'
```

This is introduced by the new page result metadata; the baseline date acceptance is pre-existing, but no page route/result_statement existed at d952b3d. The same echo runs for other normal-result statuses; only seed/branch successful pages were reproduced, so no additional status failure is claimed.

## C2 — a branch page stopped only by its byte bound reports `traversal_coverage.truncated: false` with a cursor

- Source finding(s): hunt-L1.md S17-R3-L1-1
- Lens(es): L1
- Tags: spec-intent, test-gap
- Proposed severity: MAJOR (hunter)
- file:line: src/smi_knowledge/graph/pages.py:705 (stop paths :676-678 and :689-691)
- Real-or-synthetic input: REAL (F1 public producers and the loopback HTTP route)
- PRE-EXISTING: NO. pages.py is not in the baseline (`git show d952b3da4ddb3351559a86db174db381552596ea:src/smi_knowledge/graph/pages.py` → fatal). The baseline `read` uses the same `*_limit_reached` formula (baseline store.py:351) but has no byte bound and no page.
- Decided-list check: Not on the decided list (KL3 is about item order, not the flag).
- All instances: node-does-not-fit stop (:676-678, HTTP reproduction) and edge-does-not-fit stop (:689-691, AST probe).
- Expected / actual / reproduction: verbatim from the source finding below.

### Source finding S17-R3-L1-1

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

## C3 — tampered nested member `versions.interpretation_ids` raises out of page() instead of `stored_state_unreadable`

- Source finding(s): hunt-L2.md S17-R3-L2-1
- Lens(es): L2
- Tags: hostile-input
- Proposed severity: MINOR (synthetic SQL tamper only)
- file:line: src/smi_knowledge/graph/pages.py:284 (_project outside the _stored boundary); src/smi_knowledge/graph/store.py:230-231
- Real-or-synthetic input: SYNTHETIC (SQL tamper of a stored JSON value) → MINOR at most
- PRE-EXISTING: NO for the page path (pages.py not in the baseline). `_projection` with the same `selected["interpretation_ids"]` loop exists at baseline store.py:225 for `read`; the claimed instance is the new page fail-closed boundary (AC6/G08b).
- Decided-list check: Decided R2-C2 covers three other instances (coverage inspection count, wrong-typed scope key, unknown scope key); R1-C4 FIXED covered replacement of the whole versions object. New evidence: nested manifest ID field inside member versions, a different path (projection).
- All instances: seed and branch × interpretation_ids null / true / 42 / [{}] (TypeError; HTTP 503); {} / "TAMPER-SENTINEL" / [null] silently return ok.
- Expected / actual / reproduction: verbatim from the source finding below.

### Source finding S17-R3-L2-1 — nested member-version JSON escapes the sanitized page boundary

- Class: `hostile-input` (C3.5, C3.7).
- Proposed severity: **MINOR**. Synthetic-only SQL tamper; the public producer does not write this member-version shape.
- Location: `src/smi_knowledge/graph/pages.py:284`; projection failure at `src/smi_knowledge/graph/store.py:230` and `:231`.
- Expected: contract AC6 / S17-G08 / S17-G08b says an unusable stored member `versions` value makes the whole page return exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, with no driver, loader **or projection exception** leaving `page`; AC9 requires HTTP 200 and `content_state: source_free`. The graph `AGENTS.md` likewise requires the fixed unreadable result for wrong-shaped stored query-result or member values.
- Actual: the existing query owner merges the untrusted `versions` object over the manifest's `interpretation_ids`. `_stored` protects the owner reads, but `_project` subsequently invokes `_projection` outside that boundary. `interpretation_ids: null`, `true` or `42` raises `TypeError` when iterated; `[{}]` raises `TypeError` at the claim lookup. Both seed and branch pages expose the exception. The real HTTP route returns **503 unavailable**, rather than the required 200 unreadable-state answer. Page rows remain unchanged.
- New evidence relative to decided S17-R2-C2: this is the **member versions / projection** path, not any of its three decided instances (nested coverage inspection count, wrong-typed known query-scope key, unknown query-scope key). It is also additional residual evidence of R1-C4, whose earlier tests replaced the entire versions object but did not tamper the nested manifest ID field. Because the evidence is synthetic, no MAJOR severity is claimed.

Reproduction uses real PostgreSQL, real producers for F1, SQL only for the hostile stored value, and the real public page and loopback HTTP read paths. Probe file: `OUT/probes-L2/test_hostile.py`. Managed run: `review-20261207010309-89990`; stdout is under this generation's `runs/review-20261207010309-89990/stdout.log`.

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider -q -s --basetemp=/Users/makinarocks/smi-h2/outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/probes-L2/temp /Users/makinarocks/smi-h2/outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/probes-L2/test_hostile.py
```

The essential tamper is:

```sql
UPDATE knowledge_query_members
SET versions = versions || '{"interpretation_ids":null}'::jsonb
WHERE observation_id = %s;
```

Literal relevant output:

```text
VERSIONS null seed RAISED TypeError 'NoneType' object is not iterable rows_unchanged True
VERSIONS null branch RAISED TypeError 'NoneType' object is not iterable rows_unchanged True
VERSIONS true seed RAISED TypeError 'bool' object is not iterable rows_unchanged True
VERSIONS true branch RAISED TypeError 'bool' object is not iterable rows_unchanged True
VERSIONS 42 seed RAISED TypeError 'int' object is not iterable rows_unchanged True
VERSIONS 42 branch RAISED TypeError 'int' object is not iterable rows_unchanged True
VERSIONS [{}] seed RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict') rows_unchanged True
VERSIONS [{}] branch RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict') rows_unchanged True
.HTTP_VERSIONS seed 503 source_free unavailable
HTTP_VERSIONS root 503 source_free unavailable
```

All found instances: seed `_seed_projection` and branch `_branch` both call this `_project`; each fails for all four hostile values above. Other wrong-shaped nested values `{}`, `"TAMPER-SENTINEL"` and `[null]` return `ok` and silently suppress the tampered member's derived relationships instead of the fixed unreadable result.

Probe coverage: `test_nested_versions`, `test_nested_versions_http`, and `test_other_stored_metadata` completed (3 observational probes passed, 1 pytest configuration warning). The third probe also exercised coverage `publication_frontier=1e400`, wrong-typed `coverage.scope=true`, and 1,050,000-character stored coverage/unknown strings; no additional finding is claimed here. The correction diff's ID budgeting was inspected. C1 does not introduce new matching behavior (contract's C1 exemption; extracted `_matches` is identical to the baseline predicate). There is no file-save operation in the changed page path, so a first-file-save filesystem-error probe is not applicable. No source files were written. Database execution slot released to the lead after this bounded probe run.

## C4 — first branch page with no item but a cursor reports status `empty`

- Source finding(s): hunt-L4.md S17-R3-L4-1
- Lens(es): L4
- Tags: doc-drift, registry-drift
- Proposed severity: MINOR (hunter; notes voters may raise to MAJOR)
- file:line: src/smi_knowledge/graph/pages.py:514 (used at :517); docs/knowledge.md:443; contract AC9 / E36
- Real-or-synthetic input: REAL (F1 public producers, documented route keys root, max_hops, work_limit, kind)
- PRE-EXISTING: NO. pages.py not in the baseline (`git show d952b3da4ddb3351559a86db174db381552596ea:src/smi_knowledge/graph/pages.py` → fatal).
- Decided-list check: Not on the decided list.
- All instances: first branch page with work_limit used up by filtered or hop-limited edges (reproduced owner API and HTTP); related edge node_limit=1 (empty, truncated, no cursor) recorded but not claimed.
- Expected / actual / reproduction: verbatim from the source finding below.

### Source finding S17-R3-L4-1 — a first branch page that returns no item but has a cursor reports status `empty`

- Class tag: doc-drift / registry-drift (C4.1 and C5.1: the meaning of a status value, the emitter against the contract and docs)
- Proposed severity: **MINOR**. The input is REAL, but it is rare: a `work_limit` smaller than the number of filtered edges that come before the first eligible edge of the root. The result is a wrong status on the public route, and the docs misstate it. Voters can raise it to MAJOR if they rate the input as a normal G1 control and not a rare input: `work_limit` and `kind` are documented query keys of the route, and S17-A04 covers the `empty` state.
- Input: **REAL**. Fixture F1, built only by public producers, and the public route `GET /api/v1/graph/searches/{id}/pages` with its documented keys `root`, `max_hops`, `work_limit` and `kind`. There is no SQL tamper.
- Location (emitter): `src/smi_knowledge/graph/pages.py:514`
  ```python
  empty = not manifest and not returned_nodes and not returned_edges and not omitted
  ```
  It is used at `pages.py:517` (`status='empty' if empty else 'ok'`), whatever the value of `cursor` (`pages.py:513`).

### Expected
- Contract AC9 (the four observable states) and row E36: "`empty` (root available, no eligible edge)". The truncated state of the same list is "`traversal_coverage.truncated: true` and a cursor", with status `ok` (E36, second case).
- `docs/knowledge.md:443`: "`empty`: a seed page with no usable member, or a first branch page with no eligible edge."

### Actual
A first branch page reports `empty` when it returns no item for any reason. One reason is that the per-page `work_limit` is used up by filtered edges before the first eligible edge. That page also returns a non-null `cursor` and `traversal_coverage.truncated: true`. The next pages of the same branch return the eligible neighbours and their edges. So `empty` does not mean "no eligible edge" here. A client that takes the documented meaning (for example, S18 shows "no edges" and does not follow the cursor) hides real neighbours of the root.

### Reproduction
Probe files: `OUT/probes-L4/conftest.py` (it loads the repository `stack` fixture), `OUT/probes-L4/test_probe_l4.py` (owner API) and `OUT/probes-L4/test_probe_l4_http.py` (loopback HTTP route, the `served` fixture of `tests/test_graph_pages.py`).
The probe finds the first incident edge of root C1 in traversal order. It then excludes the kind of that edge's neighbour, so the first inspected edge is filtered, and sets `work_limit=1`.

Command (managed DB wrapper, one run):
```
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 \
  uv run --locked pytest -p no:cacheprovider -c $SRC/pyproject.toml --rootdir $SRC --basetemp=$OUT/probes-L4/tmp \
  $OUT/probes-L4/test_probe_l4.py $OUT/probes-L4/test_probe_l4_http.py -q -s
```
Literal output (run `review-20261207011220-748`, source_sha 7f6eba9):
```
C1 incident edges in traversal order: [('1677b234', 'A1'), ('a35f383d', 'P'), ('a7f7148b', 'B')]
page 0: status=empty cursor=True nodes=[] rels=0 work={'limit': 1, 'actual': 1, 'reached': True} truncated=True
page 1: status=ok cursor=True nodes=['P'] rels=1 work={'limit': 1, 'actual': 1, 'reached': True} truncated=True
page 2: status=ok cursor=True nodes=['B'] rels=1 work={'limit': 1, 'actual': 1, 'reached': True} truncated=True
...
page 8: status=ok cursor=False nodes=[] rels=0 work={'limit': 1, 'actual': 1, 'reached': False} truncated=False
.GET root=6e21af21025c6df5760692e3044de560ddf52d68194ad3577592942f483e298f&max_hops=1&work_limit=1&kind=brand&kind=product -> 200 status= empty cursor= 0276ba24-e00d-4770-b8ec-14cae3437a79 nodes= 0 truncated= True
GET with cursor -> 200 status= ok nodes= ['B'] relationships= 1
.
2 passed, 1 warning in 2.99s
```
(The two runs build separate F1 instances with new random relationship UUIDs, so the first filtered neighbour differs: A1 in the owner run, P in the HTTP run. The probe computes it each time.)

Control: the probe first reads root C1 with `max_hops=1`, no kind filter and the default `work_limit` (5,000). That page has status `ok` and returns all three incident edges, so the root has eligible edges. With the kind filter and `work_limit=1`, pages 1 and 2 return P and B. No probe ran the kind filter with the default `work_limit`.

### All instances of the class
1. `pages.py:514`: first branch page, `work_limit` used up by filtered (kind, platform or namespace) or hop-limited edges before the first eligible edge. It gives `empty` with a cursor, and later pages return items (reproduced above, owner API and HTTP).
2. The same expression with `node_limit=1`: every new neighbour is skipped with `node_limit_reached`, so the page gives `empty` with `traversal_coverage.truncated: true` and `cursor: null`. This is consistent with "no item can ever be returned", but it is not "no eligible edge". I list it only as a related edge of the same expression. It is not a separate claim.
- Tests do not detect it: `test_e36_e37_route_states_and_exact_edge_support` checks `empty` only where no edge is eligible (`predicate=catalog_brand` on A1). `test_e15_...` accepts `{'ok', 'empty'}`. No test pairs `empty` with a non-null cursor.

## C5 — docs/knowledge.md still states a 100-member projection bound; a page projection holds up to 1,000

- Source finding(s): hunt-L3.md S17-R3-L3-1
- Lens(es): L3
- Tags: doc-drift
- Proposed severity: MINOR
- file:line: docs/knowledge.md:368 and docs/knowledge.md:411
- Real-or-synthetic input: REAL (tree tests E09 / E49 with public producers)
- PRE-EXISTING: NO. Both sentences are identical at the baseline (`git show d952b3da4ddb3351559a86db174db381552596ea:docs/knowledge.md` lines 368 and 411) and were true there (only `read` existed); the S17 change made them stale.
- Decided-list check: Not on the decided list (KL4 is the traceability snapshot only).
- All instances: docs/knowledge.md:368 and :411.
- Expected / actual / reproduction: verbatim from the source finding below.

### Source finding S17-R3-L3-1 — doc-drift (C4.3): KN §Graph still says that the graph projection has a bound of 100 members, but a page projection can hold up to 1,000

- Severity (proposed): **MINOR** (doc drift that misstates behaviour).
- Input: **REAL**. The tree's own passing tests build it with public producers only (E09, E49).
- file:line: `docs/knowledge.md:411` and `docs/knowledge.md:368`. Both are in the touched section KN §Graph, the same section as the new "Branch and seed pages" subsection.
- Expected:
  - Catalog C4.3 says that when a second mode is added, each sentence in a touched section that states an old-mode rule must name its mode or carry the exception.
  - AC11 says that `docs/knowledge.md` KN §Graph must state the installed page behaviour and bounds.
  - AC7 sets `projection_member_limit` to 1–1,000. The branch projection covers the first `seed_pages` ordinals (definition "Branch projection"; AC7 `work` counts edge inspections "after the projection build").
- Actual (two instances; neither names `read` or carries the page exception):
  - `:411`, the work-budget paragraph. This paragraph also describes the page `work` bound, and the page `limitations` repeat `work_limit_excludes_projection_build`. It says: "The work budget counts inspections of traversal edges **after** the existing finite projection … The projection still has the existing bounds of 100 members, 1,000 fields for each member and publication interpretation."
  - `:368`: "The transient projection is finite under the existing bounds of 100 members, 1,000 fields for each member and interpretation publication."
  - A branch page's projection spans every bound seed ordinal and is capped at `projection_member_limit` ≤ 1,000, not 100. The new subsection (`:425`) says so, so the two old sentences now contradict it.
  - Baseline: the same sentences were true at d952b3d because only `read` existed (`git show d952b3d:docs/knowledge.md`, lines 368 and 411). S17 made them stale.
- Reproduction (tests in the tree, passed in the full-suite log `5682 passed`):
  - `tests/test_graph_pages.py:348-351` (E09) asserts `branch['bounds']['projection_members'] == {'limit': 150, 'actual': 150, 'reached': True}`. That is 150 projected members, more than 100.
  - `tests/test_graph_pages.py:943-964` (E49) projects 1,000 members (`GraphPageBounds(projection_member_limit=1000)`; `status == 'ok'`; 11,000 interpretation IDs).
  - `grep -n "existing bounds of 100 members" docs/knowledge.md` → `368:` and `411:`. No sentence names `read` or the page exception.
- Every instance: `docs/knowledge.md:368` and `docs/knowledge.md:411`. Other docs that mention the projection bound are still true: `docs/user-guide.md:1050` ("already bounded") and `src/smi_knowledge/graph/AGENTS.md` ("finite projection/adjacency build").

## C6 — branch page with omitted traversal ignores the saved `GraphScope.neighbor_limit`; page default undocumented

- Source finding(s): hunt-L3.md S17-R3-L3-2
- Lens(es): L3
- Tags: composition-order (explicit input overridden by default), doc-drift
- Proposed severity: MINOR
- file:line: src/smi_knowledge/graph/pages.py:334; compare src/smi_knowledge/graph/store.py:390; src/smi_review/graph_routes.py:67; docs/knowledge.md:387, :420-470
- Real-or-synthetic input: REAL (form field neighbor_limit / GraphScope, public route without traversal keys)
- PRE-EXISTING: NO. pages.py and graph_routes.py are not in the baseline (`git show d952b3da4ddb3351559a86db174db381552596ea:<path>` → fatal).
- Decided-list check: Not on the decided list.
- All instances: pages.py:334 is the only default-traversal site; every route branch page without traversal keys (graph_routes.py:67).
- Expected / actual / reproduction: verbatim from the source finding below.

### Source finding S17-R3-L3-2 — explicit-input / default composition: a branch page with an omitted `traversal` ignores the saved `GraphScope.neighbor_limit`, and the docs do not state the page default

- Severity (proposed): **MINOR**.
  - Real input. The contract defines `traversal=None` for a branch page only as "None or GraphTraversal", so this is a gap between the installed rule (as documented) and the page, not a broken AC.
  - Through paging the union is not widened. Only each page's size and the reported limits differ from the saved human bound.
- Input: **REAL**. Form `POST /knowledge/graph` field `neighbor_limit` ("Maximum immediate relationships (1–50)", `src/smi_review/graph_views.py:107,121`), or `GraphScope(neighbor_limit=…)`. Then `GET /api/v1/graph/searches/{id}/pages?root=<entity>` with no traversal key.
- file:line: `src/smi_knowledge/graph/pages.py:334`, which is `self.traversal = request['traversal'] or (GraphTraversal() if request['root_id'] else None)`. Compare the installed omitted-traversal rule at `src/smi_knowledge/graph/store.py:390`: `traversal or GraphTraversal(relationship_limit=scope.neighbor_limit, node_limit=scope.neighbor_limit + 1)`.
- Expected:
  - `docs/knowledge.md:387`: "If a caller omits `traversal`, the read keeps the bounded immediate neighborhood of the selected entity and the original `neighbor_limit`."
  - `docs/knowledge.md:368`: "A selected entity returns at most 1–50 direct incident relationships (default 20) …".
  - REVIEW.md lists "explicit user input silently dropped or overridden by derived or default behaviour" as a failure class.
  - The page subsection (`docs/knowledge.md:420-470`) never says what an omitted `traversal` means for a branch page. So the saved, human-chosen `neighbor_limit` is silently replaced by `GraphTraversal()` defaults (`relationship_limit` 50, `node_limit` 51), and no sentence carries this exception (C4.3).
- Actual: with a saved `neighbor_limit=1`, `read(entity_id=B)` returns 1 relationship (truncated). `page(root_id=B)` with no traversal reports `relationships.limit` 50 and returns all 4 incident relationships of B on one page.
- Reproduction. Probe: `OUT/probes-L3b/test_probe_l3_neighbor_limit.py`. It uses F1 through the public producers of `tests/test_graph_pages.py` and creates `search(GraphScope(neighbor_limit=1))`. Command:
  ```
  PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=OUT/probes-L3b/tmp -c pyproject.toml --rootdir . OUT/probes-L3b/test_probe_l3_neighbor_limit.py -q -s
  ```
  Literal output (run review-20261207011502-2954, source_sha 7f6eba9):
  ```
  read traversal {'max_hops': 1, 'node_limit': 2, 'relationship_limit': 1}
  read relationships 1 truncated True neighbor_limit_reached True
  page traversal {'max_hops': 1, 'node_limit': 51, 'relationship_limit': 50}
  page bounds.relationships {'limit': 50, 'actual': 4, 'reached': False} bounds.nodes {'limit': 51, 'actual': 3, 'reached': False}
  page relationships 4 cursor False truncated True
  1 passed, 1 warning in 1.20s
  ```
- Every instance: the only default-traversal site in `pages.py` is line 334. The HTTP route passes `traversal=None` when no traversal key is present (`src/smi_review/graph_routes.py:67`), so every route branch page without traversal keys is affected.
- Fix direction (non-binding): either derive the omitted branch traversal from the saved `neighbor_limit` as `read` does, or state the page default (`GraphTraversal()` defaults, the saved `neighbor_limit` not used) in the page subsection of `docs/knowledge.md` and in `docs/local-review.md`.
