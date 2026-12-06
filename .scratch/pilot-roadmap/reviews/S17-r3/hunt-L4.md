# S17 round 3 — hunter L4 (contracts and drift)

Source: pinned HEAD 7f6eba911ffa78dcf6b999001e16687ab8367856 (product paths equal to a3f8623). Baseline d952b3d.
Ranges read: correction range 29c0fa3..a3f8623, then full range d952b3d..a3f8623 (src, tests, docs).

One finding. Proposed severity: MINOR.

---

## S17-R3-L4-1 — a first branch page that returns no item but has a cursor reports status `empty`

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

---

## Checked with no finding (L4 probes and reads)

- R2-C1 budget: `budgeted` (`pages.py:200-213`) and `_result` (`pages.py:571-578`) agree with `docs/knowledge.md` "ID-list cap", `docs/local-review.md:497`, contract AC2/AC6/AC7/AC8/AC9 and E62(d)/E63(c). The order is memberships, then `seed_query_results`, `omitted_oversize`, `repeated_entity_ids`, `unavailable_entity_ids`, `unavailable_relationship_ids`. Each list has a cap of 2,000 and the page budget is 2,500. All five `list_truncation` keys are on every non-unreadable page, root_unavailable and restart included. `truncated` = an ID is not listed. `evidence.omitted_oversize` is the full count.
- "At most 149 membership IDs": `GraphTraversal` node_limit ≤ 100 (root included, so ≤ 99 new nodes, oversize included) and relationship_limit ≤ 50 (`store.py:75-76`, `pages.py:667-672`).
- "67 bytes per ID": the largest ID is 64-hex plus quotes and comma. A `[n, uuid]` pair is ≤ 52 bytes. The API serializer (`api/contracts.py:217`) uses `ensure_ascii=False` and the same separators as `item_size`, so the item byte sizes match the response bytes.
- Issued IDs: oversize IDs that are not listed still go into the seed `issued` and the branch `seen`/`seen_edges` (`pages.py:453-454`, `683-697`).
- Status list `ok/empty/root_unavailable/restart_required/stored_state_unreadable`: the emitter (`pages.py`) and the consumer (`graph_routes.py:84-95`) agree. `stored_state_unreadable` is a `source_free` `ApiRead`. The owner codes map as in AC9, `docs/local-review.md:495` and `src/smi_review/api/AGENTS.md`. `ApiFault()` defaults to `invalid_request`/400/`new-human-request`.
- Contract AC1 order, docs "Validation order" (`docs/knowledge.md:466`) and the code order in `run()`/`_manifest()`/`_seed()`/`_branch()` agree (R1-C1). The restart limits in `_limits()` match E60 (R1-C2). `projection_members.actual` is taken after the observation filter (R1-C3).
- `docs/data-model.md`: 92 tables. A script compared the tracked `CREATE TABLE` names with the mermaid entities (0 missing, 0 extra) and the dictionary rows for each section (sum 92; knowledge section 14 = 11 + 3 graph tables). The ERD columns and cardinalities of `knowledge_graph_pages`/`knowledge_graph_seed_pages` match `graph/schema.sql` (R1-C6).
- `docs/architecture.md` graph line and the `docs/local-review.md` route table, key list and HTML "stores no navigation state" sentence match the code.
- AGENTS.md pairs: `src/smi_knowledge/graph/CLAUDE.md -> AGENTS.md` and `src/smi_review/api/CLAUDE.md -> AGENTS.md` are relative symlinks. Their text matches the code (invariants, antipatterns, codes).
- Absence phrases: `git grep` finds only the KL4 traceability snapshot and unrelated "newest 100" text.
- Guard: the tracked log of check record `a3f86235f83c-…-d76bb3ad….log` has exactly the 2 expected PROTECTED_CHANGE lines.

### Potential risk (not a finding: no reproduction)
- The "Byte rule" / "ID-list cap" arithmetic leaves 94,644 bytes for all the other fields. On a branch page, `expiries` (up to one timestamp for each displayed observation, up to 1,000) is repeated in the envelope owner metadata, and `traversal` echoes up to 60 filter values of 100 characters. I did not build a page that goes over the limit, so this is not a finding.
