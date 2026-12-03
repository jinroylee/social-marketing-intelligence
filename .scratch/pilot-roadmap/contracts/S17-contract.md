# S17 contract

Lane: full — new DDL tables, new public /api/v1 route, protected AGENTS.md.

Status: plan-gate decisions (S17-L, S17-Q1 to S17-Q7) and round-0 decisions (S17-G01, S17-G02, S17-G04, S17-G05, S17-G07, S17-G08, S17-G08b) merged, and the round-0c decisions S17-E12 and S17-E16 merged. The round-0 gaps S17-G03 and S17-G06 are corrected in the oracles. The binding rules are in `.scratch/pilot-roadmap/reviews/S17-constraints.md`. A marker [S17-Qn] or [S17-Gnn] cites the decision that sets the clause. The surface form of `stored_state_unreadable` is set by S17-G08b. Source spec: `implementation-roadmap/specs/17-graph-reads.md`, cited as "S17 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Installed graph contract: `docs/knowledge.md#governed-entity-graph`, cited as "KN §Graph".

## Objective

A graph client can expand bounded branches without fetching an unrestricted graph or restoring withdrawn support. S17 extends the existing projection with scoped continuation pages, branch membership, current-policy frontier and unavailable IDs. It preserves PostgreSQL and the existing native identities. Graph seeds and continuation use the S07 selection port instead of the newest 100 members. Each page reopens policy; a changed scope or frontier invalidates the cursor and requests a restart. Per-call scan, member, projection, edge and byte bounds are explicit and independently reported. Read-only expansion acquires no sources and asserts no Creator equivalence, endorsement or causation. (S17 §User outcome; §Scope and non-goals; §Owners, interfaces and data shapes; §Invariants and authorization.)

## Definitions used by this contract

- **Page operation**: the new public method `KnowledgeGraph.page(search_id, actor, *, root_id=None, traversal=None, cursor=None, generation=0, branch_id=None, bounds=None, include_synthetic=False) -> dict`. `bounds` is a new frozen dataclass `GraphPageBounds` exported from `smi_knowledge.graph`.
- **Saved scan bound**: the `scan_bound` of the `QueryScope` that `search` pinned for seed ordinal 0 (installed default 5,000). Every S07 call of the page uses it. [S17-G01]
- **Seed page**: a page with `root_id=None`. Seed page ordinal 0 is the query result that `search` pinned. Ordinal n+1 is one S07 `KnowledgeQueries.search` call with `QueryScope.continuation` set to the S07 token of ordinal n and the saved scan bound, pinned immutably.
- **Branch page**: a page with a `root_id` (64 lowercase hex characters). It continues one breadth-first traversal from the root over the branch projection.
- **Usable member**: a pinned query member that the installed `read` rule keeps: available for process and display, `support_status` `current` and `can_retain`.
- **Seed projection of ordinal n**: the existing `_projection` over the usable members of ordinal n only.
- **Branch projection**: the existing `_projection` over the usable members of the first `seed_pages` pinned seed ordinals, in seed order (ordinal, then query member order), cut to the first `projection_member_limit` usable members. `seed_pages` is the number of pinned seed ordinals when the first page of the branch runs. Later pages of the branch use the same `seed_pages`.
- **Branch ID**: `sha256` hex of the canonical JSON `{"search_id", "root_id", "traversal_digest", "seed_pages"}`. The server derives it. The client never chooses it; the server only checks a `branch_id` that the client sends. [S17-Q4]
- **Traversal digest**: `sha256` hex of the canonical JSON of the complete `GraphTraversal` value and the effective `GraphPageBounds` value (its `scan_bound` set to the saved scan bound).
- **Selection digest**: `sha256` hex of the canonical JSON `{"query_result_id": <ordinal 0>, "publication_frontier": <ordinal 0 coverage>, "scope_digest": <ordinal 0 coverage>}`. It identifies the saved selection. It is the same for every page of a search.
- **Support digest**: `sha256` hex of the canonical JSON list of `[ordinal, query_result_id]` of the seed ordinals that a page uses: ordinal n for a seed page of ordinal n; ordinals 0 to `seed_pages − 1` for a branch page. It changes when a branch binds more ordinals.
- **Dependency set**: the exact IDs that the policy frontier of a page covers.
  - Seed page of ordinal n: the `(observation_id, derivation_id)` pairs of the usable members of ordinal n, and the interpretation IDs that the seed projection of ordinal n uses.
  - Branch page: the pairs of the members of the branch projection, and the interpretation IDs that the branch projection uses.
  - Pairs come from `KnowledgeQueries.support_references`. A seed set has at most 100 pairs; a branch set has at most 1,000 pairs.
- **Policy frontier**: computed on the page transaction from the dependency set.
  - Empty dependency set (no pair): the fixed string `"none"`. No validity read runs. [S17-G04]
  - Else `sha256` hex of the canonical JSON `{"ingestion": f1, "knowledge": f2}`. `f1` is the `frontier` of one `IngestedEvidence.validity` call over all pairs. `f2` is `null` when there is no interpretation ID. Else the sorted unique interpretation IDs are split, in order, into consecutive batches of 10,000 IDs (the last batch can be smaller); `KnowledgeQueries.validity` runs once per batch; `f2` is `sha256` hex of the canonical JSON list of the batch `frontier` values in batch order. [S17-G05]
- **Page manifest**: one row of the new table `knowledge_graph_pages`. Its `id` is a random UUID. That UUID is the cursor. The row binds workspace, search, actor ID, actor kind, synthetic mode, root ID, branch ID, traversal digest, support digest, seed-page count, policy frontier, generation, method version, `expires_at` and a source-free `state`. `state` holds only entity IDs, relationship IDs, hop depths, S07 page tokens and counts. It holds no label, attribute, excerpt, source value, date or score.
- **Issued IDs**: all entity and relationship IDs that earlier pages of the same branch (or of the same seed chain) returned or listed in `omitted_oversize`. For a seed chain, the issued IDs also include the entity IDs that caps cut (AC2). The manifest `state` carries them.
- **Cursor lifetime**: 900 seconds. `expires_at` = page transaction database time + 900 seconds. [S17-Q2]
- **Statuses**: `ok`, `empty`, `root_unavailable`, `restart_required`, `stored_state_unreadable`. A status is a value in a normal page result, not an error. No API error code is added for any status. [S17-Q1]
- **Item**: one entry of `nodes` or `relationships`. **Item size**: the UTF-8 byte length of the canonical JSON (sorted keys, no spaces, `ensure_ascii=False`) of the item.
- **Item cap**: 786,432 bytes. An item larger than the item cap is an **oversize item**. [S17-G07]
- **Stored JSON on the page path**: `knowledge_graph_searches.scope`; `knowledge_query_results.query_scope`, `.coverage` and `.unknowns` of each used seed ordinal; `knowledge_query_members.versions` of each used member; `knowledge_graph_pages.state` of the cursor. [S17-G08]
- **Fixture F1** (real producers only: `ingest_account`, `CanonicalWriter.apply`, `KnowledgeStore` catalog registration and caption interpretation, `KnowledgePublications.publish` with explicit `interpretation_ids`):
  - Accounts A1 = `test/public/account/author-1` (handle `alpha-handle`), A2 = `test/public/account/author-2` (handle `beta-handle`).
  - Contents C1 = `post-1` and C2 = `post-2` by A1, C3 = `post-3` by A2. Each content is a separate observation O1, O2, O3.
  - One catalog: Brand B "Aster", Product P "Aster Cushion" with `brand_id` B.
  - Published interpretations, exactly: O1 one `brand_mention` of B and one `product_mention` of P; O2 one `product_mention` of P; O3 one `brand_mention` of B.
  - Relationships (9): A1–C1, A1–C2, A2–C3 (`author_account`, observed); C1–B, C3–B (`brand_mention`, derived); C1–P, C2–P (`product_mention`, derived); P–B(O1) and P–B(O2) (`catalog_brand`, human; one relationship for each product claim, IDs `sha256([claim_id, "catalog_brand"])`, supports O1 and O2). Entities (7): A1, A2, C1, C2, C3, B, P. The cycle C1–B–P–C1 exists.
  - F1 fits in seed ordinal 0 (`member_limit` 100).
- **Fixture F2**: 230 published posts, each by a distinct account `bulk-000` to `bulk-228` plus `target-account`. The post of `target-account` has the oldest capture time. Real producers as in F1.

## Acceptance criteria

1. **AC1 — Page interface, validation and error order.** (S17 §Owners, interfaces and data shapes)
   - Structural rules (they need no stored value):
     - `search_id`: canonical UUID text; else `invalid_graph_selection` (the installed code).
     - `root_id`: `None` or `[a-f0-9]{64}`; else `invalid_graph_entity` (the installed code).
     - `traversal`: `None` or `GraphTraversal` (installed validation and `invalid_graph_traversal`). `traversal` with `root_id=None` gives `invalid_graph_page`.
     - `cursor`: `None` or canonical UUID text; else `invalid_graph_page`.
     - `generation`: `int` (not `bool`), 0–2,147,483,647; else `invalid_graph_page`.
     - `branch_id`: `None` or `[a-f0-9]{64}`; else `invalid_graph_page`. `branch_id` with `root_id=None` gives `invalid_graph_page`.
     - `bounds`: `None` or `GraphPageBounds`; else `invalid_graph_page`. The `GraphPageBounds` constructor gives `invalid_graph_page` for a range or type error (AC7).
     - `include_synthetic`: `bool`; else `invalid_graph_page`.
   - Lookup-dependent rules (they need a stored value):
     - An unknown `search_id` in this workspace gives `graph_search_not_found`.
     - A `bounds.scan_bound` that is not `None` and not equal to the saved scan bound gives `invalid_graph_page`. [S17-G01]
     - A cursor that fails AC5 gives `invalid_graph_cursor`.
     - A `branch_id` that is not the derived branch ID gives `invalid_graph_branch`. The derivation uses the cursor's `seed_pages` when a cursor is given, else the current count of pinned seed ordinals.
     - Unreadable stored JSON on the page path gives the G08 outcome (AC6).
   - Order. The page applies the checks in this order and stops at the first failure:
     1. `actor.require_workspace` (`workspace_access_denied`).
     2. The structural rules, in the parameter order above.
     3. Search lookup (`graph_search_not_found`), decode of `knowledge_graph_searches.scope`, then the read of seed ordinal 0 (`KnowledgeQueries.read`: its synthetic check and the decode of its query-result and member JSON). [S17-R1-C1]
     4. The scan-bound rule.
     5. Cursor lookup, decode of `knowledge_graph_pages.state` and the AC5 binding.
     6. The branch-ID rule.
     7. Decode of the query-result and member JSON of the other used seed ordinals.
     8. Expiry and policy-frontier comparison (`restart_required`, AC6).
   - Steps 1 and 2 run before the first database statement. A refusal at any step writes no row.
   - A refusal of the ordinal-0 read in step 3 (`synthetic_evidence_excluded`, or `stored_state_unreadable` for its JSON) comes before the scan-bound, cursor and branch-ID checks of steps 4 to 6. [S17-R1-C1]

2. **AC2 — Seed pages through the S07 port.** (S17 §Scope and non-goals; §UI reads; spec blocker S07)
   - `page(search_id, actor)` with no cursor returns seed ordinal 0.
   - Candidates of a seed page of ordinal n: the entities of the seed projection of ordinal n that match the saved `GraphScope` filters and are not issued IDs of the chain, sorted by `entity_id`.
   - Selection: oversize candidates go to `omitted_oversize` (AC7). The other candidates fill `nodes` in order up to `entity_limit` items and the byte rule of AC7. The candidates that remain are cut.
   - `seed_truncation = {"omitted_matching_entities": <number of cut candidates>, "truncated": <number > 0>}`. Oversize candidates are not in this count. Cut candidates become issued IDs of the chain; no later page of the chain returns them. [S17-G02]
   - `repeated_entity_ids`: the matching entities of ordinal n that are issued IDs of the chain, sorted. No value of them is returned.
   - When the S07 result of ordinal n has a continuation token, the response `cursor` is a new manifest ID. `page(search_id, actor, cursor=c)` pins ordinal n+1 in the new table `knowledge_graph_seed_pages` (search ID, ordinal, query result ID, source cursor ID; unique on search ID and ordinal and on source cursor ID) and returns the seed page of ordinal n+1. When S07 reports no continuation, the response `cursor` is `null`.
   - A repeated call with the same seed cursor returns the same ordinal and the same query result ID. It runs no second S07 selection.
   - Every seed ordinal has the `publication_frontier` of ordinal 0. Every page of a search returns the same `selection_digest`. A publication committed after `search` never enters any seed ordinal of that search.

3. **AC3 — Branch pages without duplicates or hidden bridges.** (S17-A01; S17 §Invariants and authorization)
   - A branch page continues the installed `bounded-breadth-first-v1` order (sorted adjacency by relationship ID, each entity queued once, each relationship returned once).
   - Over all pages of one branch, each entity ID and each relationship ID appears at most once in `nodes`, `relationships` and `omitted_oversize` together.
   - Oracle: when the branch ends with `cursor: null` and no node, relationship or work limit is reached, the union of `nodes`, `relationships` and `omitted_oversize` over its pages equals the literal entity and relationship sets that the fixture gives for the branch projection, the root and the filters within `max_hops`. The installed `read` uses seed ordinal 0 only (AC10). So the union equals the result of one `read(search_id, actor, entity_id=root_id, traversal=t')` (same filters and `max_hops`, limits 100/50/5,000) only when `seed_pages` is 1 and that read is not truncated. [S17-Q6]
   - Every returned edge has both endpoints in the issued IDs, the current page's `nodes` or `omitted_oversize`, or equal to the root.
   - Traversal filters apply at every step on every page. A filtered node connects no path.
   - Exact `observation_ids` narrow the branch projection: labels, attributes, assertions, supports and relationships come only from the selected, currently permitted observations. No entity, edge or label that only an unselected observation supports appears on any page.

4. **AC4 — Branch membership and generation.** (S17 §Owners, interfaces and data shapes; S18 consumer)
   - Each branch page returns `branch_id` (the derived ID) and `memberships = {branch_id: {"entity_ids": [...], "relationship_ids": [...]}}` for the IDs of that page, sorted.
   - Two branches of the same search that reach the same entity return the same `entity_id` in both memberships.
   - The response echoes `generation`. The manifest binds it.
   - Seed pages return `branch_id: null` and `memberships: {}`.

5. **AC5 — Cursor binding and rejection.** (S17-A02; S17 §Owners, interfaces and data shapes)
   - A cursor is accepted only when its manifest row matches all of: workspace, search ID, actor ID, actor kind, synthetic mode, root ID (or `null`), traversal digest, generation and method version. Any mismatch, an unknown UUID, or a seed cursor used as a branch cursor (or the reverse) gives `invalid_graph_cursor`. A `state` that decodes but does not have the documented shape gives `invalid_graph_cursor`. Nothing is written.
   - The manifest row and the response contain no label, attribute, excerpt, source value, source link, date or score in `state`.

6. **AC6 — Policy frontier, expiry, restart and unreadable state.** (S17-A03; S17 §Failure and recovery; §Data migration)
   - Each page computes the policy frontier from its dependency set (definitions) in its transaction and returns it as `policy_frontier`, with `checked_at` and `expiries` (the ingestion expiries of observations whose values the page displays; `[]` when the frontier is `"none"`).
   - A cursor stores the policy frontier of the page that issued it. A seed cursor of ordinal n is compared with the current frontier of the dependency set of ordinal n. A branch cursor is compared with the current frontier of the dependency set of its branch projection.
   - A cursor whose stored frontier differs from the current one, or whose `expires_at` is at or before the page transaction time, gives status `restart_required`, `cursor: null`, empty `nodes`, `relationships` and `memberships`, and `unavailable_ids = {"entity_ids": [...], "relationship_ids": [...]}`: the issued IDs that the current compared projection does not contain, sorted. No new manifest row is written.
   - Empty case. A seed page whose dependency set is empty (an empty search, or every member withdrawn) gives status `empty`, `policy_frontier: "none"`, no nodes and the usual cursor rule. A branch page whose branch projection is empty gives status `root_unavailable`, `policy_frontier: "none"` and `unavailable_ids.entity_ids == [root_id]`. Neither is an error. [S17-G04]
   - A new page without a cursor after a withdrawal returns no label, edge, count or support of the withdrawn observation. `current_coverage` counts only current members.
   - A loss of support of any member of the compared dependency set changes `f1` or `f2`, or makes the set empty.
   - Unreadable stored JSON. When a value of the stored JSON on the page path cannot be decoded (the decoder raises, or the value is deeper than the decoder bound, or an integer has more than 4,300 digits), or decodes with the wrong shape (`query_scope` or member `versions` that the owner read cannot use, `coverage` that is not an object, `unknowns` that is not a list of strings, a saved scope key that `QueryScope` does not accept) [S17-R1-C4], the whole page request fails closed with the fixed sanitized status `stored_state_unreadable`. The result shows no stored value, no node, no relationship, no ID list and no cursor, and writes no row. No driver, loader or projection exception leaves `page`. [S17-G08] The status is a normal result value, not an owner error: `page` returns exactly `{"search_id", "workspace_id", "status": "stored_state_unreadable", "checked_at"}` and no other key. [S17-G08b]

7. **AC7 — Per-call bounds reported independently.** (S17-A01; S17 §Owners, interfaces and data shapes; §Scope and non-goals)
   - `GraphPageBounds(scan_bound=None, projection_member_limit=500, byte_limit=262144)`. Ranges: `scan_bound` `None` or 1–10,000 and equal to the saved scan bound (AC1) [S17-G01]; `projection_member_limit` 1–1,000, default 500 [S17-Q5]; `byte_limit` 4,096–786,432. A range or type error (including `bool`) gives `invalid_graph_page` before any database statement.
   - Every page returns `bounds` with the keys `scan`, `members`, `projection_members`, `nodes`, `relationships`, `work` and `bytes`. Each holds `limit`, `actual` and `reached`:
     - `scan`: `limit` = saved scan bound. Seed ordinal 0: `actual` = metadata plus candidate inspections of the pinned S07 coverage. Seed ordinal n ≥ 1: `actual` = the inspections of that S07 call (or of the pinned call on a retry). `reached` = `actual == limit`. Branch page: `actual` 0, `reached` false.
     - `members`: seed page of ordinal n: `limit` = saved `member_limit`, `actual` = pinned members of ordinal n, `reached` = the S07 `result_limit_reached` of ordinal n. Branch page: `limit` = saved `member_limit` × `seed_pages`, `actual` = pinned members of ordinals 0 to `seed_pages − 1`, `reached` = ordinal `seed_pages − 1` has an S07 continuation token.
     - `projection_members`: branch page: `limit` = `projection_member_limit`, `actual` = members in the branch projection after the cut and after the exact `observation_ids` filter (AC3) [S17-R1-C3], `reached` = the bound ordinals have more usable members than the limit. Seed page: `limit` = saved `member_limit`, `actual` = usable members of ordinal n, `reached` false.
     - `nodes`, `relationships`, `work`: branch page: the `GraphTraversal` limits and the page counts; `work` counts edge inspections after the projection build. Seed page: `nodes.limit` = saved `entity_limit`, `nodes.reached` = a candidate was cut by `entity_limit`; `relationships` and `work` 0 and false.
     - `bytes`: `limit` = `byte_limit`; `actual` = sum of the item sizes of the returned items; `reached` = an item was not added because of the byte rule, or `actual > limit`.
   - A `restart_required` page (a changed frontier or an expired cursor) reports the same `limit` values as a normal page of the same kind for the same request and saved search, with every `actual` 0 and every `reached` false. [S17-R1-C2]
   - Byte rule. Items are taken in page order (sorted entities for a seed page; traversal order for a branch page, where a new endpoint node comes before its relationship). An oversize item is not returned; its ID goes to `omitted_oversize` (sorted) and the page goes on. [S17-G07] A non-oversize item is added when `actual` + its size ≤ `byte_limit`. When the first non-oversize item of a page is larger than `byte_limit`, the page holds that item alone, `bytes.actual > bytes.limit` and `bytes.reached` is `true`. Otherwise the page stops at the first item that does not fit, and the cursor continues from it.
   - `limitations` contains `work_limit_excludes_projection_build` and the four installed limitations.

8. **AC8 — Result statement and freshness.** (S17 §UI reads; AT §Shared contract)
   - Every page returns `result_statement` with the ten keys `decision`, `observed_population`, `market_coverage`, `source_coverage`, `time_window`, `versions`, `evidence`, `uncertainty`, `freshness`, `limits`. `decision` is `"none_exploration_view"`. `market_coverage` is `"not_complete_market_coverage"`. `versions` holds `method_version = "governed-graph-pages-v1"`, `traversal_method_version`, `selection_method_version` and the query method version. `freshness` holds `checked_at`, `policy_frontier` and `cursor_expires_at`.
   - The response also holds `search_id`, `workspace_id`, `status`, `root_id`, `selection_digest`, `support_digest`, `seed_pages`, `seed_ordinal` (seed pages), `seed_truncation` and `repeated_entity_ids` (seed pages), `omitted_oversize`, `traversal_coverage` and `current_coverage`.

9. **AC9 — Public read route.** (S17-A04; S17 §Owners; `src/smi_review/api/AGENTS.md`) [S17-Q1, S17-Q3]
   - S17 adds exactly one `/api/v1` route, the read-only GET route below. Graph search creation stays the installed form POST `/knowledge/graph`. No `/api/v1` graph command route exists.
   - `GET /api/v1/graph/searches/{search_id}/pages` calls `page` with the server actor. Query keys: `root`, `cursor`, `generation`, `synthetic`, `direction`, `max_hops`, `node_limit`, `relationship_limit`, `work_limit`, `scan_bound`, `projection_member_limit`, `byte_limit` (each at most once), and `predicate`, `basis`, `kind`, `platform`, `namespace`, `observation` (each at most 10 times). Any other key, a repeated scalar key, or a value that does not parse gives 400 `invalid_request` before the owner call.
   - Owner codes map: `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch`, `invalid_graph_entity`, `invalid_graph_selection`, `invalid_graph_traversal` → 400 `invalid_request`, retry kind `new-human-request`; `graph_search_not_found` → 404 `not_found`; other owner codes keep the installed 503 `unavailable`.
   - The route passes `scan_bound` to `GraphPageBounds`; a value that differs from the saved scan bound gives 400 `invalid_request` through the owner code `invalid_graph_page`. [S17-G01]
   - With `byte_limit` ≤ 786,432 and the item cap, every page response, oversize items included, stays at or below the installed 1,048,576-byte response limit. An oversize item appears only as its ID in `data.omitted_oversize`. [S17-G07]
   - When stored search data cannot be read, the route answers HTTP 200 with `data` equal to exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, `content_state` `source_free` and no owner frontier. The API error codes do not change. [S17-G08, S17-G08b]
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
| E01 | C2.1 | F1; branch root A1, `observation_ids=(O1,)`, `max_hops=3` | Union of pages: entities {C1, B, P} beside root A1; relationships {A1–C1, C1–B, C1–P, P–B(O1)}; no C2, C3, A2 or P–B(O2) ID on any page; `bounds.projection_members` = {500, 1, false} and `current_coverage.permitted_members` = 1 (S17-R1-C3) | AC3, AC7 |
| E02 | C2.3 | F1; root A1, `max_hops=3`, no filter, then the same with `predicates=("author_account",)` | Unfiltered union: 5 entities {C1, C2, B, P, C3}, 8 relationships {A1–C1, A1–C2, C1–B, C3–B, C1–P, C2–P, P–B(O1), P–B(O2)} (all of F1 except A2–C3); filtered union: {C1, C2}, {A1–C1, A1–C2}; filtered sets ⊆ unfiltered sets | AC3 |
| E03 | C2.2 | F1; seed page with saved `GraphScope(kinds=("content",), captured_from=T(C2), captured_to=T(C3)+1µs, member_limit=1)`; capture order C1 < C2 < C3 | Capture window applies first, then `member_limit`: ordinal 0 has 1 member, ordinal 1 has 1 member, then `cursor: null`; C1 never appears | AC2, AC7 |
| E04 | C2.4 | `GraphPageBounds(byte_limit=4095)`; `GraphPageBounds(byte_limit=786433)`; `GraphPageBounds(projection_member_limit=0)`; `GraphPageBounds(projection_member_limit=1001)`; `GraphPageBounds(scan_bound=0)`; `GraphPageBounds(scan_bound=10001)`; `generation=2147483648` | `invalid_graph_page` each; zero database statements (counting connection wrapper) | AC1, AC7 |
| E05 | C2.5 | `bounds=GraphPageBounds(byte_limit=8192)` with other fields default | `bounds.scan.limit == 5000`, `bounds.projection_members.limit == 500`, `bounds.bytes.limit == 8192` | AC7 |
| E06 | C2.6 | F1; search A: `GraphScope(text="")`; search B: `GraphScope(text="Aster")` | A: ordinal 0 query scope has no `matching_profile`; B: pinned query pins `matching_profile=observed-human-fields-native-id-v1`; seed ordinal 1 of B reuses B's pinned compiled scope (same `context_digest`) | AC2 |
| E07 | C2.7 | F1; root A1, `max_hops=3`, `relationship_limit` 1, 50, and 51 | 1: page 1 has 1 relationship, `bounds.relationships = {limit:1, actual:1, reached:true}`, cursor set; 50: one page with 8 relationships, `bounds.relationships = {limit:50, actual:8, reached:false}`, `cursor:null`; 51: `invalid_graph_traversal` before any statement | AC3, AC7 |
| E08 | C2.8 | F2; `GraphScope(kinds=("account",), member_limit=100)`; follow seed cursors | Ordinals 0, 1, 2 have 100, 100, 30 members; `target-account` first appears in ordinal 2; ordinal 2 `cursor: null` | AC2 |
| E09 | C2.8 | F2 with 3 seed ordinals pinned; branch on any root with `projection_member_limit=150` | `seed_pages == 3`; `bounds.members = {limit:300, actual:230, reached:false}`; `bounds.projection_members = {limit:150, actual:150, reached:true}` | AC7 |
| E10 | C2.9 | F1; `page` with `include_synthetic=True` on a non-synthetic search; `page` on a synthetic search with `include_synthetic=False` | First: result as with `False`; second: `synthetic_evidence_excluded` | AC1 |
| E11 | C2.9 | F1 (`seed_pages` 1); installed `read(..., entity_id=A1, traversal=GraphTraversal(max_hops=3, node_limit=100, relationship_limit=50))` vs union of `page` with the same traversal | Both: the E02 unfiltered sets (5 entity IDs, 8 relationship IDs) | AC3, AC10 |
| E12 | C2.4 | F1; root A1, `max_hops=3`, `byte_limit=4096`; then F1 with a C1 caption assertion of 5,000 characters, root A1 (C1 is returned at hop 1) [S17-E12] | First: every page `bytes.actual ≤ 4096`, union = E02 unfiltered sets; second: the page that returns C1 holds only node C1 (the relationship A1–C1 follows on the next page), `bytes.reached: true`, `bytes.actual > 4096`; the union is the E02 unfiltered sets; the root is not an item | AC7 |
| E13 | C3.5 | HTTP `?generation=1&generation=1`; `?root=` (empty); `?max_hops=two`; `?colour=red` | 400 `invalid_request` each; owner not called | AC9 |
| E14 | C3.3 | HTTP `?generation=` + 5,000 digits; `?generation=-1`; `?max_hops=1e400` | 400 `invalid_request` each; no exception | AC9 |
| E15 | C3.6 | HTTP `observation` repeated 11 times; `predicate` repeated 10 times with valid values | 11: 400 `invalid_request`; 10: 200 | AC9 |
| E16 | C3.7 (S17-G08) | SQL tamper of `knowledge_graph_pages.state` for a live cursor: an integer of 5,000 digits (both signs) in `issued`; nesting depth 10,000 | `page(cursor=c)` returns exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}` (AC6); no driver, loader or projection exception; no row written | AC6 |
| E17 | C3.7 | Control: SQL tamper `state` with an integer of 4,300 digits in a count field; nesting depth 5,000; `"depth": "1"` (string); `{"queue": [[1e400, 1]]}` (PostgreSQL `jsonb` gives back an integer of 401 digits) [S17-E16] | Decodes; shape check gives `invalid_graph_cursor`; no exception; no row written; no stored value shown | AC5 |
| E18 | C3.1 | SQL tamper `expires_at` to `9999-12-31T23:59:59-05:00` and to `0001-01-01T00:00:00+05:00` | First: page proceeds (`status: ok`); second: `restart_required`; no exception | AC6 |
| E19 | C4.1 | AC1–AC10 behavior | KN §Graph gains a "Branch and seed pages" subsection with signature, statuses, codes, bounds and defaults; graph AGENTS.md "Keep navigation transient and opaque" sentence names the page manifests | AC11 |
| E20 | C4.2 | Repeated limits and codes | Docs show scan bound = saved value (1–10,000, installed 5,000); 1–1,000/500; byte limit 4,096–786,432/262,144; item cap 786,432; 900 s expiry; the five statuses; frontier `"none"`; batches of 10,000 IDs; the three new codes; `stored_state_unreadable` | AC11 |
| E21 | C4.4 | `git grep` hits: `docs/knowledge.md:413` "They add no graph persistence"; `docs/data-model.md:1602` "add no persistence"; `docs/data-model.md:26` "all 86 installed tables"; `implementation-roadmap/traceability.md:112` and `traceability.json:2102` "no branch continuation/client" (generated from `implementation-roadmap/source/build_plan.py:185`) | knowledge.md and data-model.md: new text names the page manifests and "88 installed tables"; traceability: kept as planning snapshot, reason recorded in the report | AC11 |
| E22 | C4.5 | Run `uv run --locked smi-ingest migrate` as `README.md:21` writes it, twice, on a test schema | Both exit 0; second run changes nothing; `git status` clean | AC10, AC11 |
| E23 | C5.1 | New codes `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch`; statuses `ok`, `empty`, `root_unavailable`, `restart_required`, `stored_state_unreadable`; fixed frontier `"none"` | Emitter: `KnowledgeGraph.page`; consumer: `ReviewWorkspace` graph route; codes → 400 per AC9; statuses pass through in `data.status` | AC9 |
| E24 | C5.2 | Owner raises an unlisted code (`knowledge_interpretation_not_found`) through the route | 503 `unavailable`, retry kind `same-read` (installed fallback) | AC9 |
| E25 | C5.5 | Policy frontier `f1`, `f2` | Taken from `IngestedEvidence.validity` and `KnowledgeQueries.validity`; no second policy evaluation in the graph owner; frontier equality test uses both owner reads directly | AC6 |
| E26 | C6.1 | Baseline callers: `search`, `read`, `graph_views.navigation_from_query`, HTML `/knowledge/graph*`, `tests/test_graph.py` | Unchanged; all 17 existing graph tests pass unmodified | AC10 |
| E27 | C6.2 | `page` on a cursor that gives `restart_required`, `invalid_graph_cursor` or `invalid_graph_branch` | No row added to `knowledge_graph_pages` or `knowledge_graph_seed_pages` | AC5, AC6 |
| E28 | C6.4 | Seed cursor page where the S07 call raises `invalid_knowledge_continuation`; then a seed cursor page where the database connection fails after the S07 insert | First: `invalid_graph_cursor`, no seed row; second: transaction rolls back, no seed row, no S07 page row; a retry with the same cursor pins ordinal n+1 once | AC2 |
| E29 | C6.5 | A search saved at the baseline (no `knowledge_graph_seed_pages` rows) | `page(search_id)` gives seed ordinal 0 from `query_result_id`; continuation works | AC2, AC10 |
| E30 | — (S17-A02) | F1; branch cursor from actor `operator` (human) reused by (a) actor `operator2`, (b) kind `automation`, (c) another `root_id`, (d) `predicates` added, (e) `generation` + 1, (f) `include_synthetic` flipped, (g) a seed cursor passed with `root_id` | `invalid_graph_cursor` each | AC5 |
| E31 | — (S17-A02) | F1; cursor of workspace W1 used with an actor of workspace W2 on `KnowledgeGraph(db, W1)`; and with a W2 graph and W1 `search_id` | `workspace_access_denied`; `graph_search_not_found` | AC1, AC5 |
| E32 | — (S17-A02) | F1 search; publish post `post-4` by A1 mentioning B; follow every seed cursor and branch A1 to the end | No ID of `post-4` on any page; `selection_digest` equal on every page and equal to its value before `post-4`; every seed ordinal `publication_frontier` equal to ordinal 0; seed page of ordinal 0 `support_digest` equal before and after | AC2 |
| E33 | — (S17-A03) | F1; root A1 page 1 with `relationship_limit=1` (it issues one of A1–C1, A1–C2; Ox = O1 or O2, the observation of that relationship); `evidence.revoke(Ox)`; page 2 with cursor | `status: restart_required`; `unavailable_ids.relationship_ids` contains the issued relationship ID (non-empty); then a new branch of root A1 without cursor: A1 stays usable (the other observation supports it), so its first page has `status: ok`, not `root_unavailable`; no ID of Cx and no relationship that only Ox supports on any page; the other author relationship (the one that Ox does not support) is listed with its content node; `current_coverage.unavailable_or_superseded_members == 1`. The root is not an item [S17-E12], so a branch page does not show `"alpha-handle"` | AC6 |
| E34 | — (S17-A03) | F1; root A1 page 1; policy change of O3 only (`can_display=false`) | Page 2: `restart_required` (frontier covers all branch-projection members); `unavailable_ids` lists C3 and A2–C3 only when issued, else empty lists | AC6 |
| E35 | — (S17 §Failure; S17-Q2) | F1; first branch page of root A1; then SQL on the new row: (a) read `expires_at − created_at`; (b) set `expires_at = now() + interval '1 second'` and page with the cursor; (c) set `expires_at = now()` and page with the cursor | (a) exactly `900 seconds`; (b) `status: ok`; (c) `status: restart_required`, `cursor: null` | AC6 |
| E36 | — (S17-A04) | HTTP: root of an entity with no edges after `predicates=("catalog_brand",)` on root A1; truncated root A1 `relationship_limit=1`; `root=` 64 zeros; superseded derivation of O2 then root C2 | `empty`; `ok` with `truncated:true` and cursor; `root_unavailable` with `unavailable_ids.entity_ids == ["000…0"]`; `root_unavailable` with no C2 label in the body | AC9 |
| E37 | — (S17-A04) | HTTP root A1, `max_hops=1`, relationship A1–C1 | `basis:"observed"`, `predicate:"author_account"`, `support.observation_id == O1`, `support.captured_at` literal of the fixture, `support.source_as_of: null` | AC9 |
| E38 | C5.1 (S17-Q1) | F1; HTTP branch page of root A1 with `relationship_limit=1` (Ox as in E33); `evidence.revoke(Ox)`; HTTP page with the returned cursor | HTTP 200; `data.status == "restart_required"`; `data.cursor` is `null`; `data.unavailable_ids.relationship_ids` contains the issued relationship ID; `codes.py` `ERROR_CODES` and `registry.mjs` byte-identical to baseline | AC6, AC9 |
| E39 | C6.1 (S17-Q3) | Loopback HTTP with valid Host, Origin and CSRF: `POST /api/v1/graph/searches` and `POST /api/v1/graph/searches/{F1 search_id}/pages`, each with body `{"request_id": "<uuid>", "expected_head": null, "payload": {}}`; then form `POST /knowledge/graph` as at baseline | Both `/api/v1` calls: 404 `not_found`, no row in `knowledge_graph_searches`; form POST: 303 redirect to `/knowledge/graph/{id}` as at baseline | AC9, AC10 |
| E40 | C2.1 (S17-Q4) | F1; branch page of root A1 with `branch_id=None`; with `branch_id` = expected literal; with `branch_id = "f" * 64` | First and second: `status: ok`, `branch_id` equal to the test's own `sha256` of the canonical JSON `{"search_id", "root_id", "traversal_digest", "seed_pages": 1}`; third: `invalid_graph_branch`, no new row | AC1, AC4 |
| E41 | C6.1 (S17-Q6) | F2; follow seed cursors to ordinal 2; then installed `read(search_id, actor)` | `read` result equals the result before the seed cursors: `current_coverage.permitted_members == 100`; `target-account` not in `entities`; `query_result_id` equals ordinal 0 | AC10 |
| E42 | C6.2 (S17-Q7) | F1; SQL sets `expires_at = now() - interval '1 hour'` on 2 page rows; then 3 new `page` calls | The 2 expired rows still exist with unchanged columns; row count = before + 3 new rows | AC5, AC10 |
| E43 | C2.7 (S17-G01) | F2 search (saved scan bound 5,000); seed page with `GraphPageBounds(scan_bound=1)`; with `scan_bound=5000`; with `scan_bound=None`, then its cursor with `scan_bound=None` | 1: `invalid_graph_page`, no row; 5000 and None: `bounds.scan.limit == 5000`; the cursor pins ordinal 1 (S07 accepts the continuation) | AC1, AC2, AC7 |
| E44 | C2.9 (S17-G01 with E35) | F1; branch cursor of root A1; SQL sets its `expires_at = now()`; page with that cursor and `scan_bound=1`; then with `scan_bound=5000` | First: `invalid_graph_page` (step 4 before step 8); second: `status: restart_required` | AC1, AC6 |
| E45 | C2.8 (S17-G02) | One observation Oa (captured last) with two content subjects X, Y (one `CanonicalWriter.apply` batch); observation Ob (captured earlier) with content subject Y; `GraphScope(kinds=("content",), member_limit=1, entity_limit=1)`; seed ordinal 0, then its cursor | X = the lower of the two entity IDs (test computes `sha256` of each identity key). Ordinal 0: `nodes` = [X], `seed_truncation = {omitted_matching_entities:1, truncated:true}`, `bounds.nodes.reached: true`. Ordinal 1: Y not in `nodes`, `repeated_entity_ids` = [Y], `cursor: null` | AC2, AC7 |
| E46 | C2.4 (S17-G02) | One ordinal with two matching content entities, each item 2,500–4,000 bytes (captions of 2,300 ASCII characters); `byte_limit=4096`, `entity_limit=50`, no S07 continuation | `nodes` has 1 item (lower entity ID); `seed_truncation = {omitted_matching_entities:1, truncated:true}`; `bounds.bytes.reached: true`; `cursor: null`; the other entity on no later page | AC2, AC7 |
| E47 | C5.5 (S17-G04) | Empty workspace: `search(GraphScope())`; seed page; branch page with `root_id` = the A1 identity digest | Seed: `status: empty`, `policy_frontier: "none"`, `expiries: []`, `nodes: []`, zero calls to either validity read (spy); branch: `status: root_unavailable`, `policy_frontier: "none"`, `unavailable_ids.entity_ids == [root_id]`; no error | AC6 |
| E48 | C5.5 (S17-G04) | F1 seed ordinal 0 issued with a cursor-less page; `evidence.revoke` O1, O2, O3; seed page again; branch page root A1 | Seed: `status: empty`, `policy_frontier: "none"`; branch: `status: root_unavailable`, `policy_frontier: "none"`; no label of F1 in either result | AC6 |
| E49 | C2.8 (S17-G05) | 10 seed ordinals × 100 members; each member caption mentions 11 catalog brands, each published as its own supported `brand_mention` (11,000 interpretation IDs); branch page with `projection_member_limit=1000`; then the same with `projection_member_limit=909` (9,999 IDs) | 1000: `status: ok`; `KnowledgeQueries.validity` runs 2 times with 10,000 and 1,000 IDs (sorted, consecutive); `policy_frontier` equals the test's `sha256` of `{"ingestion": f1, "knowledge": sha256([fA, fB])}` from direct owner calls; a repeated page gives the same value. 909: 1 call with 9,999 IDs | AC6 |
| E50 | C5.5 (S17-G05 with S17-G04) | E49 setup; branch cursor issued at `projection_member_limit=1000`; all 1,000 members revoked; page with the cursor; new page without cursor | Cursor: `restart_required` with every issued ID in `unavailable_ids`; new page: `status: root_unavailable`, `policy_frontier: "none"`, zero validity calls | AC6 |
| E51 | C2.4 (S17-G07) | F1 plus account A3 = `author-3` with content C4 = `post-5` (observation O5) whose caption has 1,048,576 ASCII characters; HTTP seed page `kind=content`, `byte_limit=786432`; HTTP branch page root A3 | Seed: HTTP 200, body ≤ 1,048,576 bytes, `data.omitted_oversize == [C4]`, `data.nodes` = C1, C2, C3 (sorted IDs), no caption text of C4. Branch: `data.omitted_oversize == [C4]`, relationship A3–C4 returned with endpoint C4 | AC3, AC7, AC9 |
| E52 | C2.4 (S17-G02 with S17-G07) | One ordinal with matching content entities Z (item size > 786,432 bytes), X and Y (small; X < Y by entity ID); `entity_limit=1` | `omitted_oversize == [Z]`; `nodes == [X]`; `seed_truncation = {omitted_matching_entities:1, truncated:true}` (Z not counted) | AC2, AC7 |
| E53 | C3.7 (S17-G08) | F1 search; SQL tamper `knowledge_graph_searches.scope`: (i) `"member_limit"` = a 5,000-digit integer, both signs; (ii) `"text"` = array nested to depth 10,000; plus a key with the sentinel string `"TAMPER-SENTINEL"` | Seed and branch pages: `page` returns exactly the keys `search_id`, `workspace_id`, `status` (`"stored_state_unreadable"`), `checked_at`; HTTP 200 with that `data` and `content_state: "source_free"`; no exception; no row; `"TAMPER-SENTINEL"` and no stored value in the result | AC6 |
| E54 | C3.7 (S17-G08) | As E53 on `knowledge_query_results.query_scope` of ordinal 0 | As E53 | AC6 |
| E55 | C3.7 (S17-G08) | As E53 on `knowledge_query_results.coverage` of ordinal 0 (`"scan_bound"` key for (i)) | As E53 | AC6 |
| E56 | C3.7 (S17-G08) | As E53 on `knowledge_query_results.unknowns` of ordinal 0 | As E53 | AC6 |
| E57 | C3.7 (S17-G08) | As E53 on `knowledge_query_members.versions` of the O1 member | As E53 | AC6 |
| E58 | C2.9 (S17-G03) | Account A9 = `author-9` with posts P1 (observation Oy, captured later) and P2 (Oz, captured earlier); `search(GraphScope(member_limit=1))`; follow the seed cursor (ordinal 1 pinned); branch root A9, `max_hops=1`; installed `read(entity_id=A9, traversal=GraphTraversal(max_hops=1))` | Branch: `seed_pages == 2`, union relationships {A9–P1, A9–P2}, `cursor: null`; `read`: relationships {A9–P1} only, `traversal_coverage.truncated: false` | AC3, AC10 |
| E59 | C8.2 (S17-G06) | F1; branch root P, `max_hops=1`, `predicates=("catalog_brand",)` | 2 relationships; their IDs equal the test's `sha256` of `[claim_id(O1 product claim), "catalog_brand"]` and of `[claim_id(O2 product claim), "catalog_brand"]`; `support.observation_id` O1 and O2 | AC3, AC9 |
| E60 | C2.1 (S17-R1-C2) | F1; (a) branch root A1 with `GraphTraversal(max_hops=3, relationship_limit=1)` and `GraphPageBounds(projection_member_limit=321, byte_limit=8192)`; first page; `evidence.revoke(<observation of its first relationship>)`; page with the cursor; (b) the same first page, then SQL `expires_at = now()` on its row, then page with the cursor; (c) `search(GraphScope(member_limit=1))`, first seed page, `evidence.revoke(<its ordinal-0 member>)`, page with the seed cursor | Status `restart_required`, no item, `cursor: null`, no row. (a) and (b): `bounds` = `scan` {5000, 0, false}, `members` {100, 0, false}, `projection_members` {321, 0, false}, `nodes` {51, 0, false}, `relationships` {1, 0, false}, `work` {5000, 0, false}, `bytes` {8192, 0, false}; these limits equal those of the first page. (c): `scan` {5000, 0, false}, `members` {1, 0, false}, `projection_members` {1, 0, false}, `nodes` {50, 0, false}, `relationships` {0, 0, false}, `work` {0, 0, false}, `bytes` {262144, 0, false} | AC6, AC7 |
| E61 | C3.5, C3.7 (S17-G08, S17-R1-C4) | F1; SQL replaces one stored value of ordinal 0: `coverage` = `null` or `[]`; `unknowns` = `null`, `true`, `"TAMPER-SENTINEL"` or `[1, "TAMPER-SENTINEL"]`; `query_scope` = `null`, `[]` or `{}`; O1 member `versions` = `null`, `[]` or `{}`. Also F2Lite (`member_limit=1`): first seed page, then SQL adds the key `"sentinel"` to its ordinal-0 `query_scope`, then page with the seed cursor | Seed and branch pages (and the F2Lite continuation): exactly the 4 keys of E53, status `stored_state_unreadable`; no exception; no row; no `"TAMPER-SENTINEL"` and no `"alpha-handle"` in the result; HTTP (`coverage` = `null`): 200, `content_state: "source_free"`, `data` with the 4 keys | AC6, AC9 |

C1 not applicable: page adds no text matching; seed text compiles once at search.
C7 not applicable: no external program is launched; no tool is launched by wrapper.
C8 rows are E01–E59 fixture rules: F1 and F2 use only real producers; expected sets are literals from the F1 table; every all-items assertion also asserts a non-empty set; each stated value has an assertion with a near-miss control.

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
- Expected product diff size: about 800–1,100 lines of source and 1,000–1,400 lines of tests and docs (round-0 rules for batching, oversize items and stored-state decoding included).
