# S17 contract

Lane: full — new DDL tables, new public /api/v1 route, protected AGENTS.md.

Status: plan-gate decisions merged (S17-L, S17-Q1 to S17-Q7). The binding rules are in `.scratch/pilot-roadmap/reviews/S17-constraints.md`. A marker [S17-Qn] cites the decision that sets the clause. Source spec: `implementation-roadmap/specs/17-graph-reads.md`, cited as "S17 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Installed graph contract: `docs/knowledge.md#governed-entity-graph`, cited as "KN §Graph".

## Objective

A graph client can expand bounded branches without fetching an unrestricted graph or restoring withdrawn support. S17 extends the existing projection with scoped continuation pages, branch membership, current-policy frontier and unavailable IDs. It preserves PostgreSQL and the existing native identities. Graph seeds and continuation use the S07 selection port instead of the newest 100 members. Each page reopens policy; a changed scope or frontier invalidates the cursor and requests a restart. Per-call scan, member, projection, edge and byte bounds are explicit and independently reported. Read-only expansion acquires no sources and asserts no Creator equivalence, endorsement or causation. (S17 §User outcome; §Scope and non-goals; §Owners, interfaces and data shapes; §Invariants and authorization.)

## Definitions used by this contract

- **Page operation**: the new public method `KnowledgeGraph.page(search_id, actor, *, root_id=None, traversal=None, cursor=None, generation=0, branch_id=None, bounds=None, include_synthetic=False) -> dict`. `bounds` is a new frozen dataclass `GraphPageBounds` exported from `smi_knowledge.graph`.
- **Seed page**: a page with `root_id=None`. Seed page ordinal 0 is the query result that `search` pinned. Ordinal n+1 is one S07 `KnowledgeQueries.search` call with `QueryScope.continuation` set to the S07 token of ordinal n, pinned immutably.
- **Branch page**: a page with a `root_id` (64 lowercase hex characters). It continues one breadth-first traversal from the root over the branch projection.
- **Branch projection**: the existing `_projection` over the currently usable members of the first `seed_pages` pinned seed pages, in seed order (ordinal, then query member order), cut to `projection_member_limit` members. `seed_pages` is the number of pinned seed pages when the first page of the branch runs.
- **Branch ID**: `sha256` hex of the canonical JSON `{"search_id", "root_id", "traversal_digest", "seed_pages"}`. The server derives it. The client never chooses it; the server only checks a `branch_id` that the client sends. [S17-Q4]
- **Traversal digest**: `sha256` hex of the canonical JSON of the complete `GraphTraversal` and `GraphPageBounds` values.
- **Support digest**: `sha256` hex of the canonical JSON list of `[ordinal, query_result_id]` of the bound seed pages.
- **Policy frontier**: `sha256` hex of the canonical JSON `{"ingestion": f1, "knowledge": f2}`. `f1` is the `frontier` of `IngestedEvidence.validity` over the `(observation_id, derivation_id)` pairs of every branch-projection member (from `KnowledgeQueries.support_references`). `f2` is the `frontier` of `KnowledgeQueries.validity` over every interpretation ID of those members, or `null` when there is none. Both reads run on the page transaction.
- **Page manifest**: one row of the new table `knowledge_graph_pages`. Its `id` is a random UUID. That UUID is the cursor. The row binds workspace, search, actor ID, actor kind, synthetic mode, root ID, branch ID, traversal digest, support digest, seed-page count, policy frontier, generation, method version, `expires_at` and a source-free `state`. `state` holds only entity IDs, relationship IDs, hop depths, S07 page tokens and counts. It holds no label, attribute, excerpt, source value, date or score.
- **Issued IDs**: all entity and relationship IDs that earlier pages of the same branch (or the same seed chain) returned. The manifest `state` carries them.
- **Cursor lifetime**: 900 seconds. `expires_at` = page transaction database time + 900 seconds. [S17-Q2]
- **Statuses**: `ok`, `empty`, `root_unavailable`, `restart_required`. A status is a value in a normal page result, not an error. No API error code is added for any status. [S17-Q1]
- **Fixture F1** (real producers only: `ingest_account`, `CanonicalWriter.apply`, `KnowledgeStore` catalog registration and caption interpretation, `KnowledgePublications.publish`):
  - Accounts A1 = `test/public/account/author-1` (handle `alpha-handle`), A2 = `test/public/account/author-2` (handle `beta-handle`).
  - Contents C1 = `post-1` and C2 = `post-2` by A1, C3 = `post-3` by A2. Each content is a separate observation O1, O2, O3.
  - One catalog: Brand B "Aster", Product P "Aster Cushion" with a human `catalog_brand` association P→B.
  - C1 caption mentions "Aster" and "Aster Cushion". C2 caption mentions "Aster Cushion". C3 caption mentions "Aster".
  - Relationships (8): A1–C1, A1–C2, A2–C3 (`author_account`, observed); C1–B, C3–B (`brand_mention`, derived); C1–P, C2–P (`product_mention`, derived); P–B (`catalog_brand`, human). Entities (7): A1, A2, C1, C2, C3, B, P. The cycle C1–B–P–C1 exists.
- **Fixture F2**: 230 published posts, each by a distinct account `bulk-000` to `bulk-228` plus `target-account`. The post of `target-account` has the oldest capture time. Real producers as in F1.

## Acceptance criteria

1. **AC1 — Page interface and input validation.** (S17 §Owners, interfaces and data shapes)
   - `page` validates every argument before the first database statement. A wrong type or a value out of range gives `EvidenceError('invalid_graph_page')`. The rules:
     - `search_id`: canonical UUID text; else `invalid_graph_selection` (the installed code).
     - `root_id`: `None` or `[a-f0-9]{64}`; else `invalid_graph_entity` (the installed code).
     - `traversal`: `None` or `GraphTraversal` (installed validation and `invalid_graph_traversal`). `traversal` with `root_id=None` gives `invalid_graph_page`.
     - `cursor`: `None` or canonical UUID text.
     - `generation`: `int` (not `bool`), 0–2,147,483,647.
     - `branch_id`: `None` or `[a-f0-9]{64}`. A value that is not the derived branch ID gives `invalid_graph_branch`. `branch_id` with `root_id=None` gives `invalid_graph_page`.
     - `bounds`: `None` or `GraphPageBounds`; its constructor gives `invalid_graph_page` for a value out of range (AC7).
     - `include_synthetic`: `bool`.
   - `actor.require_workspace` runs before any lookup. A foreign actor gives `workspace_access_denied`.
   - An unknown `search_id` in this workspace gives `graph_search_not_found`.

2. **AC2 — Seed pages through the S07 port.** (S17 §Scope and non-goals; §UI reads; spec blocker S07)
   - `page(search_id, actor)` with no cursor returns seed ordinal 0: the entities of the search's pinned query result that match the saved `GraphScope` filters, sorted by `entity_id`, at most `entity_limit`.
   - When the S07 result of ordinal n has a continuation token, the response `cursor` is a new manifest ID. `page(search_id, actor, cursor=c)` pins ordinal n+1 in the new table `knowledge_graph_seed_pages` (search ID, ordinal, query result ID, source cursor ID; unique on search ID and ordinal and on source cursor ID). It returns the matching entities of that ordinal only. When S07 reports no continuation, the response `cursor` is `null`.
   - A repeated call with the same seed cursor returns the same ordinal and the same query result ID. It runs no second S07 selection.
   - Every seed ordinal uses the publication frontier of ordinal 0. A publication committed after `search` never enters any seed page of that search.
   - Seed entities that earlier ordinals of the same chain returned are not returned again; the response lists them in `repeated_entity_ids`.

3. **AC3 — Branch pages without duplicates or hidden bridges.** (S17-A01; S17 §Invariants and authorization)
   - A branch page continues the installed `bounded-breadth-first-v1` order (sorted adjacency by relationship ID, each entity queued once, each relationship returned once).
   - Over all pages of one branch, each entity ID and each relationship ID appears at most once in `nodes` and `relationships`. The union of all pages equals the result of one `read(search_id, actor, entity_id=root_id, traversal=t')` where `t'` has the same filters and `max_hops` and node/relationship/work limits of 100/50/5,000 when that read is not truncated.
   - Every returned edge has both endpoints in the issued IDs or the current page's `nodes`, or equal to the root.
   - Traversal filters apply at every step on every page. A filtered node connects no path.
   - Exact `observation_ids` narrow the branch projection: labels, attributes, assertions, supports and relationships come only from the selected, currently permitted observations. No entity, edge or label that only an unselected observation supports appears on any page.

4. **AC4 — Branch membership and generation.** (S17 §Owners, interfaces and data shapes; S18 consumer)
   - Each branch page returns `branch_id` (the derived ID) and `memberships = {branch_id: {"entity_ids": [...], "relationship_ids": [...]}}` for the IDs of that page, sorted.
   - Two branches of the same search that reach the same entity return the same `entity_id` in both memberships.
   - The response echoes `generation`. The manifest binds it.
   - Seed pages return `branch_id: null` and `memberships: {}`.

5. **AC5 — Cursor binding and rejection.** (S17-A02; S17 §Owners, interfaces and data shapes)
   - A cursor is accepted only when its manifest row matches all of: workspace, search ID, actor ID, actor kind, synthetic mode, root ID (or `null`), branch ID, traversal digest, generation and method version. Any mismatch, an unknown UUID, or a seed cursor used as a branch cursor (or the reverse) gives `invalid_graph_cursor`. Nothing is written.
   - The manifest row and the response contain no label, attribute, excerpt, source value, source link, date or score in `state`.

6. **AC6 — Policy frontier, expiry and restart.** (S17-A03; S17 §Failure and recovery; §Data migration)
   - Each page computes the policy frontier under the owner validity reads in its transaction and returns it as `policy_frontier`, with `checked_at` and `expiries` (the ingestion expiries of observations whose values the page displays).
   - A branch cursor whose stored policy frontier differs from the current one, or whose `expires_at` is at or before the page transaction time, gives status `restart_required`, `cursor: null`, empty `nodes`, `relationships` and `memberships`, and `unavailable_ids = {"entity_ids": [...], "relationship_ids": [...]}`: the issued IDs that the current branch projection does not contain, sorted. A seed cursor in the same state gives `restart_required` with `unavailable_ids` from the seed chain's issued entity IDs. No new manifest row is written.
   - A new page without a cursor after a withdrawal returns no label, edge, count or support of the withdrawn observation. `current_coverage` counts only current members.
   - A page with a valid cursor whose issued IDs lost support inside the same frontier never occurs: any loss changes `f1` or `f2`.

7. **AC7 — Per-call bounds reported independently.** (S17-A01; S17 §Owners, interfaces and data shapes; §Scope and non-goals)
   - `GraphPageBounds(scan_bound=5000, projection_member_limit=500, byte_limit=262144)`. Ranges: `scan_bound` 1–10,000 (passed to S07 for seed ordinals ≥1); `projection_member_limit` 1–1,000, default 500 [S17-Q5]; `byte_limit` 4,096–1,048,576. A value out of range or of a wrong type (including `bool`) gives `invalid_graph_page` before any database statement.
   - Every page returns `bounds` with the keys `scan`, `members`, `projection_members`, `nodes`, `relationships`, `work` and `bytes`. Each holds `limit`, `actual` and `reached`. `members` is the S07 member limit of the seed page (saved `member_limit`). `work` counts edge inspections after the projection build. `bytes` counts the UTF-8 length of the canonical JSON of the page's `nodes` plus `relationships`.
   - A page adds nodes and edges in traversal order until the next item would make `bytes.actual` exceed `byte_limit`. A page always holds at least one item when items remain; if that one item exceeds `byte_limit`, `bytes.actual > bytes.limit` and `bytes.reached` is `true`.
   - `limitations` contains `work_limit_excludes_projection_build` and the four installed limitations.

8. **AC8 — Result statement and freshness.** (S17 §UI reads; AT §Shared contract)
   - Every page returns `result_statement` with the ten keys `decision`, `observed_population`, `market_coverage`, `source_coverage`, `time_window`, `versions`, `evidence`, `uncertainty`, `freshness`, `limits`. `decision` is `"none_exploration_view"`. `market_coverage` is `"not_complete_market_coverage"`. `versions` holds `method_version = "governed-graph-pages-v1"`, `traversal_method_version`, `selection_method_version` and the query method version. `freshness` holds `checked_at`, `policy_frontier` and `cursor_expires_at`.
   - The response also holds `search_id`, `workspace_id`, `status`, `root_id`, `support_digest`, `seed_pages`, `seed_ordinal` (seed pages), `traversal_coverage` and `current_coverage`.

9. **AC9 — Public read route.** (S17-A04; S17 §Owners; `src/smi_review/api/AGENTS.md`) [S17-Q1, S17-Q3]
   - S17 adds exactly one `/api/v1` route, the read-only GET route below. Graph search creation stays the installed form POST `/knowledge/graph`. No `/api/v1` graph command route exists.
   - `GET /api/v1/graph/searches/{search_id}/pages` calls `page` with the server actor. Query keys: `root`, `cursor`, `generation`, `synthetic`, `direction`, `max_hops`, `node_limit`, `relationship_limit`, `work_limit`, `scan_bound`, `projection_member_limit`, `byte_limit` (each at most once), and `predicate`, `basis`, `kind`, `platform`, `namespace`, `observation` (each at most 10 times). Any other key, a repeated scalar key, or a value that does not parse gives 400 `invalid_request` before the owner call.
   - Owner codes map: `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch`, `invalid_graph_entity`, `invalid_graph_selection`, `invalid_graph_traversal` → 400 `invalid_request`, retry kind `new-human-request`; `graph_search_not_found` → 404 `not_found`; other owner codes keep the installed 503 `unavailable`.
   - Every status, `restart_required` included, is HTTP 200 with the status in `data.status`, `unavailable_ids` in `data` and `data.cursor` `null` for `restart_required`. `src/smi_review/api/codes.py` and `src/smi_review/static/client/registry.mjs` do not change.
   - A page response is an `ApiRead` with `content_state` `governed`, owner metadata `{"knowledge": {"checked_at", "frontier": policy_frontier, "expiries"}}` and request time equal to the page `checked_at`.
   - Through this route the four states are observable: `empty` (root available, no eligible edge), truncated (`traversal_coverage.truncated: true` and a cursor), `root_unavailable` (unknown root ID; `unavailable_ids.entity_ids == [root]`, no nodes), and a denied or superseded derivation (the dependent node and edges absent, their IDs in `unavailable_ids` on a cursor page). Each returned edge carries the installed `basis`, `predicate`, exact `support` (observation, derivation, assertion or interpretation IDs, method, `captured_at`, `source_as_of`, publication date) and producer.

10. **AC10 — Existing behavior unchanged.** (S17 §Scope and non-goals)
    - `KnowledgeGraph.search` and `KnowledgeGraph.read` return the same results as at the baseline for the same inputs. `read` projects seed ordinal 0 only, also after seed cursors pinned later ordinals. Only `page` uses continued seed pages. [S17-Q6]
    - The HTML routes `/knowledge/graph` and `/knowledge/graph/{id}` render as at the baseline.
    - `migrate` adds `knowledge_graph_pages` and `knowledge_graph_seed_pages` additively. It changes no existing table.

11. **AC11 — Documentation.** (S17 §Data migration and documentation; repository rule on docs)
    - `docs/knowledge.md` KN §Graph, `docs/data-model.md` (ERD, table count, dictionary, the graph persistence sentence), `docs/architecture.md` (graph line), `docs/local-review.md` (route list and graph section), `src/smi_knowledge/graph/AGENTS.md` and `src/smi_review/api/AGENTS.md` state the installed page behavior, bounds, codes, tables and route of AC1–AC10.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | C2.1 | F1; branch root A1, `observation_ids=(O1,)`, `max_hops=3` | Union of pages: entities {C1, B, P} beside root A1; relationships {A1–C1, C1–B, C1–P, P–B}; no C2, C3, A2 ID on any page | AC3 |
| E02 | C2.3 | F1; root A1, `max_hops=3`, no filter, then the same with `predicates=("author_account",)` | Unfiltered union: 5 entities {C1, C2, B, P, C3}, 7 relationships (all except A2–C3); filtered union: {C1, C2}, {A1–C1, A1–C2}; filtered sets ⊆ unfiltered sets | AC3 |
| E03 | C2.2 | F1; seed page with saved `GraphScope(kinds=("content",), captured_from=T(C2), captured_to=T(C3)+1µs, member_limit=1)`; capture order C1 < C2 < C3 | Capture window applies first, then `member_limit`: ordinal 0 has 1 member, ordinal 1 has 1 member, then `cursor: null`; C1 never appears | AC2, AC7 |
| E04 | C2.4 | `GraphPageBounds(byte_limit=4095)`; `GraphPageBounds(projection_member_limit=0)`; `GraphPageBounds(projection_member_limit=1001)`; `GraphPageBounds(scan_bound=0)`; `generation=2147483648` | `invalid_graph_page` each; zero database statements (counting connection wrapper) | AC1, AC7 |
| E05 | C2.5 | `bounds=GraphPageBounds(byte_limit=8192)` with other fields default | `bounds.scan.limit == 5000`, `bounds.projection_members.limit == 500`, `bounds.bytes.limit == 8192` | AC7 |
| E06 | C2.6 | F1; search A: `GraphScope(text="")`; search B: `GraphScope(text="Aster")` | A: ordinal 0 query scope has no `matching_profile`; B: pinned query pins `matching_profile=observed-human-fields-native-id-v1`; seed ordinal 1 of B reuses B's pinned compiled scope (same `context_digest`) | AC2 |
| E07 | C2.7 | F1; root A1, `max_hops=3`, `relationship_limit` 1, 50, and 51 | 1: page 1 has 1 relationship, `bounds.relationships = {limit:1, actual:1, reached:true}`, cursor set; 50: one page with 7 relationships, `reached:false`, `cursor:null`; 51: `invalid_graph_traversal` before any statement | AC3, AC7 |
| E08 | C2.8 | F2; `GraphScope(kinds=("account",), member_limit=100)`; follow seed cursors | Ordinals 0, 1, 2 have 100, 100, 30 members; `target-account` first appears in ordinal 2; ordinal 2 `cursor: null` | AC2 |
| E09 | C2.8 | F2 with 3 seed ordinals pinned; branch on any root with `projection_member_limit=150` | `bounds.projection_members = {limit:150, actual:150, reached:true}`; `seed_pages == 3` | AC7 |
| E10 | C2.9 | F1; `page` with `include_synthetic=True` on a non-synthetic search; `page` on a synthetic search with `include_synthetic=False` | First: result as with `False`; second: `synthetic_evidence_excluded` | AC1 |
| E11 | C2.9 | F1; installed `read(..., traversal=GraphTraversal(max_hops=3))` vs union of `page` with the same traversal | Same entity ID set and relationship ID set | AC3, AC10 |
| E12 | C2.4 | F1; root A1, `max_hops=3`, `byte_limit=4096`; then F1 with a C1 caption assertion of 5,000 characters, root C1 | First: every page `bytes.actual ≤ 4096`, union = E02 unfiltered sets; second: page 1 holds 1 item, `bytes.reached: true`, `bytes.actual > 4096` | AC7 |
| E13 | C3.5 | HTTP `?generation=1&generation=1`; `?root=` (empty); `?max_hops=two`; `?colour=red` | 400 `invalid_request` each; owner not called | AC9 |
| E14 | C3.3 | HTTP `?generation=` + 5,000 digits; `?generation=-1`; `?max_hops=1e400` | 400 `invalid_request` each; no exception | AC9 |
| E15 | C3.6 | HTTP `observation` repeated 11 times; `predicate` repeated 10 times with valid values | 11: 400 `invalid_request`; 10: 200 | AC9 |
| E16 | C3.7 | SQL tamper of `knowledge_graph_pages.state` for a live cursor: `{"queue": [[1e400, 1]]}`; an integer of 5,000 digits in `issued`; nesting depth 10,000; `"depth": "1"` (string) | `page(cursor=c)` gives `invalid_graph_cursor`; no driver, loader or projection exception | AC5 |
| E17 | C3.7 | Control: SQL tamper `state` with an integer of 4,300 digits in a count field; nesting depth 5,000 | `invalid_graph_cursor`; no exception | AC5 |
| E18 | C3.1 | SQL tamper `expires_at` to `9999-12-31T23:59:59-05:00` and to `0001-01-01T00:00:00+05:00` | First: page proceeds (`status: ok`); second: `restart_required`; no exception | AC6 |
| E19 | C4.1 | AC1–AC10 behavior | KN §Graph gains a "Branch and seed pages" subsection with signature, statuses, codes, bounds and defaults; graph AGENTS.md "Keep navigation transient and opaque" sentence names the page manifests | AC11 |
| E20 | C4.2 | Repeated limits and codes | Docs show 1–10,000/5,000; 1–1,000/500; 4,096–1,048,576/262,144; 900 s expiry; the four statuses; the three new codes | AC11 |
| E21 | C4.4 | `git grep` hits: `docs/knowledge.md:413` "They add no graph persistence"; `docs/data-model.md:1602` "add no persistence"; `docs/data-model.md:26` "all 86 installed tables"; `implementation-roadmap/traceability.md:112` and `traceability.json:2102` "no branch continuation/client" (generated from `implementation-roadmap/source/build_plan.py:185`) | knowledge.md and data-model.md: new text names the page manifests and "88 installed tables"; traceability: kept as planning snapshot, reason recorded in the report | AC11 |
| E22 | C4.5 | Run `uv run --locked smi-ingest migrate` as `README.md:21` writes it, twice, on a test schema | Both exit 0; second run changes nothing; `git status` clean | AC10, AC11 |
| E23 | C5.1 | New codes `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch`; statuses `ok`, `empty`, `root_unavailable`, `restart_required` | Emitter: `KnowledgeGraph.page`; consumer: `ReviewWorkspace` graph route; codes → 400 per AC9; statuses pass through in `data.status` | AC9 |
| E24 | C5.2 | Owner raises an unlisted code (`knowledge_interpretation_not_found`) through the route | 503 `unavailable`, retry kind `same-read` (installed fallback) | AC9 |
| E25 | C5.5 | Policy frontier `f1`, `f2` | Taken from `IngestedEvidence.validity` and `KnowledgeQueries.validity`; no second policy evaluation in the graph owner; frontier equality test uses both owner reads directly | AC6 |
| E26 | C6.1 | Baseline callers: `search`, `read`, `graph_views.navigation_from_query`, HTML `/knowledge/graph*`, `tests/test_graph.py` | Unchanged; all 17 existing graph tests pass unmodified | AC10 |
| E27 | C6.2 | `page` on a cursor that gives `restart_required`, `invalid_graph_cursor` or `invalid_graph_branch` | No row added to `knowledge_graph_pages` or `knowledge_graph_seed_pages` | AC5, AC6 |
| E28 | C6.4 | Seed cursor page where the S07 call raises `invalid_knowledge_continuation`; then a seed cursor page where the database connection fails after the S07 insert | First: `invalid_graph_cursor`, no seed row; second: transaction rolls back, no seed row, no S07 page row; a retry with the same cursor pins ordinal n+1 once | AC2 |
| E29 | C6.5 | A search saved at the baseline (no `knowledge_graph_seed_pages` rows) | `page(search_id)` gives seed ordinal 0 from `query_result_id`; continuation works | AC2, AC10 |
| E30 | — (S17-A02) | F1; branch cursor from actor `operator` (human) reused by (a) actor `operator2`, (b) kind `automation`, (c) another `root_id`, (d) `predicates` added, (e) `generation` + 1, (f) `include_synthetic` flipped, (g) a seed cursor passed with `root_id` | `invalid_graph_cursor` each | AC5 |
| E31 | — (S17-A02) | F1; cursor of workspace W1 used with an actor of workspace W2 on `KnowledgeGraph(db, W1)`; and with a W2 graph and W1 `search_id` | `workspace_access_denied`; `graph_search_not_found` | AC1, AC5 |
| E32 | — (S17-A02) | F1 search; publish post `post-4` by A1 mentioning B; follow every seed cursor and branch A1 to the end | No ID of `post-4` on any page; `support_digest` unchanged | AC2 |
| E33 | — (S17-A03) | F1; root A1 page 1 with `relationship_limit=1`; `evidence.revoke(O1)`; page 2 with cursor | `status: restart_required`; `unavailable_ids` contains every issued ID that only O1 supports; then a new page without cursor: no C1 ID, no C1–B, C1–P, A1–C1 relationship, `current_coverage.unavailable_or_superseded_members == 1`, `"alpha-handle"` still present (A1 supported by O2) | AC6 |
| E34 | — (S17-A03) | F1; root A1 page 1; policy change of O3 only (`can_display=false`) | Page 2: `restart_required` (frontier covers all branch-projection members); `unavailable_ids` lists C3 and A2–C3 only when issued, else empty lists | AC6 |
| E35 | — (S17 §Failure; S17-Q2) | F1; first branch page of root A1; then SQL on the new row: (a) read `expires_at − created_at`; (b) set `expires_at = now() + interval '1 second'` and page with the cursor; (c) set `expires_at = now()` and page with the cursor | (a) exactly `900 seconds`; (b) `status: ok`; (c) `status: restart_required`, `cursor: null` | AC6 |
| E36 | — (S17-A04) | HTTP: root of an entity with no edges after `predicates=("catalog_brand",)` on root A1; truncated root A1 `relationship_limit=1`; `root=` 64 zeros; superseded derivation of O2 then root C2 | `empty`; `ok` with `truncated:true` and cursor; `root_unavailable` with `unavailable_ids.entity_ids == ["000…0"]`; `root_unavailable` with no C2 label in the body | AC9 |
| E37 | — (S17-A04) | HTTP root A1, `max_hops=1`, relationship A1–C1 | `basis:"observed"`, `predicate:"author_account"`, `support.observation_id == O1`, `support.captured_at` literal of the fixture, `support.source_as_of: null` | AC9 |
| E38 | C5.1 (S17-Q1) | F1; HTTP branch page of root A1 with `relationship_limit=1`; `evidence.revoke(O1)`; HTTP page with the returned cursor | HTTP 200; `data.status == "restart_required"`; `data.cursor` is `null`; `data.unavailable_ids.relationship_ids` contains the issued `A1–C1` ID; `codes.py` `ERROR_CODES` and `registry.mjs` byte-identical to baseline | AC6, AC9 |
| E39 | C6.1 (S17-Q3) | Loopback HTTP with valid Host, Origin and CSRF: `POST /api/v1/graph/searches` and `POST /api/v1/graph/searches/{F1 search_id}/pages`, each with body `{"request_id": "<uuid>", "expected_head": null, "payload": {}}`; then form `POST /knowledge/graph` as at baseline | Both `/api/v1` calls: 404 `not_found`, no row in `knowledge_graph_searches`; form POST: 303 redirect to `/knowledge/graph/{id}` as at baseline | AC9, AC10 |
| E40 | C2.1 (S17-Q4) | F1; branch page of root A1 with `branch_id=None`; with `branch_id` = expected literal; with `branch_id = "f" * 64` | First and second: `status: ok`, `branch_id` equal to the test's own `sha256` of the canonical JSON `{"search_id", "root_id", "traversal_digest", "seed_pages": 1}`; third: `invalid_graph_branch`, no new row | AC1, AC4 |
| E41 | C6.1 (S17-Q6) | F2; follow seed cursors to ordinal 2; then installed `read(search_id, actor)` | `read` result equals the result before the seed cursors: `current_coverage.permitted_members == 100`; `target-account` not in `entities`; `query_result_id` equals ordinal 0 | AC10 |
| E42 | C6.2 (S17-Q7) | F1; SQL sets `expires_at = now() - interval '1 hour'` on 2 page rows; then 3 new `page` calls | The 2 expired rows still exist with unchanged columns; row count = before + 3 new rows | AC5, AC10 |

C1 not applicable: page adds no text matching; seed text compiles once at search.
C7 not applicable: no external program is launched; no tool is launched by wrapper.
C8 rows are E01–E42 fixture rules: F1 and F2 use only real producers; expected sets are literals from the F1 table; every all-items assertion also asserts a non-empty set; each stated value has an assertion with a near-miss control.

## Interfaces touched

- `smi_knowledge.graph`: new `KnowledgeGraph.page`, new `GraphPageBounds`, new error codes `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch`; `migrate` and `schema.sql` (tables `knowledge_graph_pages`, `knowledge_graph_seed_pages`).
- `smi_knowledge.queries`: called through public `search` (with `QueryScope.continuation`), `read`, `support_references` and `validity` only. No change.
- `smi_ingestion.support`: called through public `IngestedEvidence.validity` only. No change.
- `smi_review`: `ReviewWorkspace` (or a sibling graph read facade) adds route `GET /api/v1/graph/searches/{search_id}/pages` and the owner-code mapping of AC9. `api/codes.py` unchanged; client registry unchanged.
- Docs: `docs/knowledge.md`, `docs/data-model.md`, `docs/architecture.md`, `docs/local-review.md`, `src/smi_knowledge/graph/AGENTS.md`, `src/smi_review/api/AGENTS.md`.
- Tests: new `tests/test_graph_pages.py` (public operations and loopback HTTP on real PostgreSQL).

## Out of scope

- Client reducer, camera, layout, pins and the graph screen (S18).
- Retiring or changing the legacy HTML graph forms (S18).
- A POST `/api/v1` graph search command.
- A monotonic source-policy revision port in ingestion.
- Pruning or deletion of expired page manifests. Expired `knowledge_graph_pages` rows stay. [S17-Q7]
- Bounding the initial projection build by `work_limit`.
- Semantic or vector seeds, Creator identity, acquisition, model or provider calls.
- Traceability regeneration.

## Risk flags

- Migration/DDL: yes. Two new additive tables in `src/smi_knowledge/graph/schema.sql`.
- Auth/secrets/credentials/live provider: no. No signing key; cursors are random server-side IDs.
- Public /api/v1 change: yes. One new read-only GET route, `GET /api/v1/graph/searches/{search_id}/pages`. No new API error code and no command route. [S17-Q1, S17-Q3]
- tools/check.py / CI / agent config / protected file: yes. Two AGENTS.md files change; no tools/check.py or CI change.
- Expected product diff size: about 600–900 lines of source and 700–1,000 lines of tests and docs.
