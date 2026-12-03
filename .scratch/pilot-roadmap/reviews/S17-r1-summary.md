# S17 round 1 summary

Base `d952b3da4ddb3351559a86db174db381552596ea`. Implementation head `85b7c23693b63f46a741e1a9bcdcf0af31b6d086` on integration/pilot-roadmap.

## Files

Product code:
- `src/smi_knowledge/graph/pages.py` (new): `GraphPageBounds` and `run_page`, which `KnowledgeGraph.page` calls.
- `src/smi_knowledge/graph/schema.sql`: the tables `knowledge_graph_pages` and `knowledge_graph_seed_pages`.
- `src/smi_knowledge/graph/store.py`: `KnowledgeGraph.page`; the helpers `saved_scope`, `_matches`, `_usable_support` and `_catalogs`, which `read` also uses.
- `src/smi_knowledge/graph/__init__.py`: exports `GraphPageBounds`.
- `src/smi_review/graph_routes.py` (new): `parse_page_query` and `graph_page_routes`.
- `src/smi_review/app.py`: registers the graph page route after the workspace routes.

Documentation:
- `docs/knowledge.md`: new subsection "Branch and seed pages"; the migrate sentence names the page tables.
- `docs/data-model.md`: ERD entities and relations for the two tables, dictionary rows, the table count 88.
- `docs/architecture.md`: the graph line.
- `docs/local-review.md`: a route table row and a route paragraph.
- `src/smi_knowledge/graph/AGENTS.md` and `src/smi_review/api/AGENTS.md`: changed paragraphs (protected paths); CLAUDE.md symlinks unchanged.

Contract (`.scratch`): rows E12, E16 and E17 and the AC7 byte rule changed in commits `b5d6c3d` and `5304112`, with two notes lines.

Tests (new file only; no existing test file changed):
- `tests/test_graph_pages.py`

Unchanged: the spec `implementation-roadmap/specs/17-graph-reads.md`, `tests/test_graph.py`, the API registry, the client registry module, `tools/check.py`, `conftest.py`, `pyproject.toml` and CI.

## Behaviour

- `KnowledgeGraph.page(search_id, actor, *, root_id, traversal, cursor, generation, bounds, include_synthetic)`:
  - without `root_id`, returns a seed page; a seed cursor continues to ordinal n + 1, pinned one time in `knowledge_graph_seed_pages`;
  - with `root_id`, returns a branch page of `bounded-breadth-first-v1` over the first `seed_pages` ordinals; a branch cursor resumes the walk.
- Statuses: `ok`, `empty`, `root_unavailable`, `restart_required`, `stored_state_unreadable`.
- Cursor: the UUID of a `knowledge_graph_pages` row; lifetime 900 s; bound to the workspace, search, page kind, actor ID and kind, synthetic mode, root, traversal digest, generation and method version.
- Policy frontier: a digest of the `IngestedEvidence.validity` and `KnowledgeQueries.validity` frontiers; validity batches of 10,000 IDs; `"none"` for an empty set.
- Bounds: `GraphPageBounds(scan_bound, projection_member_limit=500, byte_limit=262144)`; item cap 786,432 bytes; oversize items go to `omitted_oversize`; the byte rule is per item in traversal order, with a new endpoint node before its relationship.
- Unreadable stored JSON (driver `ValueError` or `RecursionError`) gives a 4-key `stored_state_unreadable` answer and writes no row.
- Route `GET /api/v1/graph/searches/{search_id}/pages`:
  - owner `invalid_graph_*` codes give 400 `invalid_request`;
  - `graph_search_not_found` gives 404 `not_found`;
  - other owner codes give 503;
  - page statuses are `data.status` with HTTP 200;
  - `stored_state_unreadable` is a source-free read.

## Checks

- Recorder (`--base d952b3da… --label S17-r1`): exit 1, CHECK_FAILED, with two PROTECTED_CHANGE diagnostics. Record `harness/check-records/85b7c23693b6-1796259491044698000-d15be95105004a098668e49d31d93582.json`.
- Full suite (run `implementor-20261203095818-53513`): 5620 passed, 0 failed.
- Node: 68 pass, 0 fail, 0 cancelled.
- ACs with tests: 11 of 11. Rows with tests: 59 of 59.
