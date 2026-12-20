# S18 contract

Lane: full — public /api/v1 change, legacy route retirement, protected AGENTS.md.

Status: plan draft for the plan gate. Questions S18-Q1 to S18-Q9 are in `.scratch/pilot-roadmap/implementor/S18-plan-notes.md`. This contract states the recommended option of each question. Checked against `5f295a21` (S10, S15, S16 and S17 installed). Source spec: `implementation-roadmap/specs/18-interactive-graph.md`, cited as "S18 §<section>". Design source: `.scratch/product-design-2026-11/task3/r2/design-spec.md` lines 111–142 and 180–210 (r2 G1). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Page API: `.scratch/pilot-roadmap/contracts/S17-contract.md`, cited as "S17 ACn".

## Objective

A marketer uses the approved interactive graph with pointer or keyboard and keeps context as branches expand. The screen delivers pan, pointer-anchored wheel and pinch zoom, Fit, drag, explicit pin and unpin, deterministic relationship and compact layouts, relayout and reset, expand and collapse, filters, the inspector and an equivalent paginated list. Camera, coordinates and pins, the selected ID, branch membership and request generations are separate states. A branch membership keeps a shared node when one branch collapses. A superseded or mismatched late page never merges. A policy response removes forbidden values at once. Client positions contain only IDs and geometry and cannot restore source fields. The legacy English-only graph form routes and views are retired after their parity tests pass. (S18 §User outcome, §Scope and non-goals, §Owners, interfaces and data shapes, §Invariants and authorization, §Failure and recovery)

## Definitions used by this contract

- **Graph owner**: `smi_knowledge.graph.KnowledgeGraph` (`search`, `read`, `page`). S18 does not change it.
- **Page read (PR)**: the installed S17 route `GET /api/v1/graph/searches/{search_id}/pages` (S17 AC9). S18 does not change it.
- **Search command (GC1)**: new route `POST /api/v1/graph/searches`. **Search header read (GR1)**: new route `GET /api/v1/graph/searches/{search_id}`. Both are registered in `src/smi_review/graph_routes.py` through `decisions.reply.command` and `decisions.reply.read`.
- **Graph screen**: the client modules `graph.mjs` (screen, DOM and events), `graph-state.mjs` (pure reducer and `offers`), `graph-layout.mjs` (pure layouts and camera arithmetic) and `graph-display.mjs` (display schema and the total display function), all in `src/smi_review/static/client/`. The screen mounts on `[data-graph-screen]` in the shell that `GET /knowledge/graph` serves.
- **Item**: an entity (key `entity_id`) or a relationship (key `relationship_id`) of a PR page. **Item ID**: the key. **Governed value**: every item field other than the item ID, together with every page field that is not an ID, a count, a flag or a bound.
- **Seed membership**: the item IDs of the seed pages. **Branch**: the pages of one root and one filter set. **Branch key**: `(search_id, root_id, filter_digest)`. `filter_digest` is the canonical JSON of the traversal keys of the request (S17 AC9 query keys other than `root`, `cursor`, `generation`), with the keys sorted and each list sorted. **Branch membership**: the `memberships[branch_id]` ID sets of each applied page of the branch (S17 AC4), joined.
- **Visible item**: an item ID in the seed membership or in at least one branch membership, with a present governed value, while the screen is not withheld. A relationship is visible only when both endpoints are visible.
- **Geometry record**: `{id, x, y, pinned}` per entity ID. Nothing else.
- **Request token**: a client counter value, unique for each read that the screen starts.
- **Generation**: the client counter sent as the PR query key `generation` (S17 AC4). It starts at 0 when a search opens.
- **Client bounds**: open branches ≤ 24; applied pages per branch ≤ 8; seed pages ≤ 8; held entity IDs ≤ 2,000; held relationship IDs ≤ 2,000 (S18-Q5).
- **List page size**: 50 rows.
- **Catalog text**: a key of `catalogs.mjs` with an EN and a KO value.

## Acceptance criteria

1. **AC1 — Layout decision (wayfinder spike) and loading.** (S18 §Scope and non-goals; Execution mode; S18-Q1)
   - The spike result is recorded in `docs/adr/0025-graph-layout-and-client-state.md` before the first product commit of the screen. The ADR states the decision "hand-built layout and camera in repository modules", the spike input (S17 fixture pages: one seed page and two branches that share one entity, rendered by `graph-layout.mjs` and `graph.mjs`), the result, the time used (at most 3 working days) and the rule that no third-party layout code is in the repository.
   - Library: none. Version: the repository commit. Licence: the repository licence. Third-party SHA-256: none. Files: the four graph modules above, nothing under `src/smi_review/static/` other than the files that `BUNDLED_ASSETS` and the existing CSS list.
   - Loading: the page loads the modules through `entry.mjs` as same-origin ES modules from `/static/client/`. `BUNDLED_ASSETS` in `src/smi_review/http.py` lists each graph module. The page makes no network request other than same-origin `/static/client/` assets and `/api/v1` reads and commands. No CDN. The Content-Security-Policy header of `server.py` does not change.
   - Proof: a Python test reads the file set under `src/smi_review/static/` and compares it with the literal set of tracked static files (the installed set plus the four graph modules). A Node test asserts that no graph module contains `http:`, `https:` or `//` in an import specifier and that each import is `./<name>.mjs` of a bundled module.
   - The optional 30-minute human look is not an acceptance gate.

2. **AC2 — Screen route and retirement.** (S18 §UI reads; AT §Shared contract; S18-Q7)
   - `GET /knowledge/graph` serves the translated client shell with `[data-graph-screen]`. The navigation entry `graph` (`navigation.json`) does not change.
   - Screen URL state: query keys `search` (canonical UUID) and `select` (`e:<64 hex>` or `r:<64 hex>`). Any other key, a repeated key or a value of another shape is ignored, and the screen opens with no search or no selection. A selection change pushes one history entry. Browser Back restores the previous selection.
   - After the parity tests of AC14 pass, `POST /knowledge/graph` and `GET /knowledge/graph/{search_id}` answer 404. `graph_views.search_form`, `graph_views.detail`, `scope_from_form`, `navigation_from_query` and `error_navigation` are removed together with their only callers. `/knowledge/results/{id}` does not change.

3. **AC3 — Search command GC1.** (S18 §UI reads; S18-Q2, S18-Q8)
   - Body `{request_id, payload}`. `request_id`: the shared command rule. `payload` keys: `text` (string ≤ 500), `platforms`, `namespaces`, `kinds` (lists, each ≤ 10 strings of 1–100 characters), `captured_from`, `captured_to` (null or a string of at most 40 characters), `member_limit` (1–100, default 100), `entity_limit` (1–100, default 50), `neighbor_limit` (1–50, default 20), `include_synthetic` (boolean, default false). Any other key gives 400 `invalid_request` with reason `null` before the owner call.
   - The adapter builds `GraphScope` and calls `KnowledgeGraph.search(scope, actor, request_id=..., include_synthetic=...)` with the server actor.
   - Result 200: `data = {status: "saved" | "duplicate", search_id}`, `content_state` `source_free`. An exact replay gives `duplicate` with the same `search_id`.
   - Owner codes: `invalid_graph_scope`, `invalid_graph_request` → 400 `invalid_request`, retry kind `new-human-request`, `detail.reason` = the owner code; `graph_request_conflict` → 409 `conflict`, retry kind `new-human-request`, `detail.reason` `graph_request_conflict`; `workspace_access_denied` keeps the installed mapping; other owner codes → 503 `unavailable`.
   - Text with U+0000 or a lone surrogate in any string gives 400 `invalid_request` with reason `invalid_graph_scope` and writes no row.
   - Order: origin and body length (server, 403 and 413), CSRF (403 `csrf_required`), JSON body (shared `parse_json`), body shape, payload keys, owner call (authority, structural scope rules, the request-ID lock, the saved-request digest, then the search). The owner advisory lock `knowledge-graph:{workspace}:{request_id}` holds the digest check and the insert.

4. **AC4 — Search header read GR1.** (S18 §UI reads; AC14 parity; S18-Q3)
   - `data`: `{search_id, workspace_id, status: "ok", created_at, producer: {id, kind}, method_version, traversal_method_version, selection_method_version, query_result_id, include_synthetic, scope}`. `scope` is the saved `GraphScope` as stored (human filters). `content_state` `source_free`. GR1 holds no label, attribute, support, excerpt or coverage of a member. GR1 writes no row.
   - Unknown or foreign `search_id`: 404 `not_found`. A `search_id` that is not a canonical UUID: 400 `invalid_request`.
   - A stored `scope` or `producer` value that does not decode, or decodes with another shape: 200 with `data` exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}` (S17 AC9 surface form). Never 503.
   - GR1 is source-free and is not a `compose_governed` read.

5. **AC5 — Client state model.** (S18 §Owners, interfaces and data shapes; §Failure and recovery; S18-A01, S18-A02)
   - `graph-state.mjs` exports `initialState()`, `reduce(state, event) → {state, effects}` and `offers(state)`. The reducer holds no DOM, timer or network object. Effects: `read`, `abort`, `announce`, `history`, `focus`.
   - State facts. Each fact has one start event and the listed end events. No other event ends it.

     | Fact | Start event | End events |
     |---|---|---|
     | F1 pending read of a branch or the seed (token t) | `expand`, `loadMore`, `retry`, `reload`, `open`, `revalidate` sends t | `response(t)` applied or ignored as stale; `lost(t)`; `collapse` of that branch; `filters`; `open` of a search; `withhold`; `close` |
     | F2 branch membership | first applied `ok` or `empty` page of a branch key | `collapse`; `filters` (every branch); `open` of a search; replacement by the revalidation replay of R10 |
     | F3 removed IDs of a branch (restart) | applied `restart_required` or `root_unavailable` | applied first page of `reload` of that branch; `collapse`; `filters`; `open` |
     | F4 failed branch | `response(t)` with an error envelope, or `lost(t)` | applied page of `retry`; `collapse`; `filters`; `open` |
     | F5 selection `{kind, id}` | `select` | `select` of another ID; `clearSelection`; `open` of another search |
     | F6 pin of an entity | `pin` | `unpin`; `resetPositions`; `open` of another search |
     | F7 dragged position (not pinned) | `drag` end | `relayout`; `resetPositions`; `open` of another search |
     | F8 camera `{x, y, scale}` | `open` (fit) | each `pan`, `zoom`, `fit`, `resetCamera` replaces it |
     | F9 withheld screen | `withhold(reason)` from the freshness view (`withheld`, `expired`, `invalid_metadata`, `unavailable`) | the applied end of a revalidation replay of R10 |
     | F10 revalidation replay (generation g) | `revalidate` from the freshness view | every replay read applied; `lost` or error of a replay read (F4 for that branch); `filters`; `open`; `close` |

   - Rules. Each rule has a positive oracle in the checker of AC15.
     - **R1 Membership by reference.** An item is visible only as defined above. `collapse(B)` removes only the references of B; an item in the seed or in another branch stays visible, with its selection, pin and geometry. (S18-A01)
     - **R2 Selection is kept.** Only `select`, `clearSelection` and `open` of another search change F5. When the selected ID is not visible, the inspector shows the source-free placeholder (catalog `graph.inspector.unavailable`, the kind and no label), and no other item is selected in its place. A language change keeps F5.
     - **R3 Geometry holds IDs only.** A geometry record has the keys `id`, `x`, `y`, `pinned` and nothing else. A geometry record never makes an item visible and never supplies a label or another governed value. Pins (F6) keep their coordinates across `expand`, `collapse`, `loadMore`, `relayout`, `filters`, language change and revalidation.
     - **R4 Camera and layout never read.** `pan`, `zoom`, `fit`, `resetCamera`, `drag`, `pin`, `unpin`, `relayout` and `resetPositions` change no membership, generation, pending read or selection, and return no `read` effect.
     - **R5 Generation.** The generation increments by 1 on `filters`, `open` and `revalidate`, and on each applied `restart_required`. Each other event keeps it.
     - **R6 Stale pages never merge.** A read carries the request token, the branch key and the generation. A response applies only when its token equals the pending token of its branch key and its `search_id`, `root_id` and `generation` equal the current values. Each other response is ignored: the state does not change. A superseded read gets an `abort` effect.
     - **R7 Explicit reads only.** A `read` effect comes only from `open`, `expand`, `loadMore`, `retry`, `reload` and `revalidate`. An applied response returns no `read` effect, except inside a revalidation replay (R10). `loadMore` is offered only when the branch has a cursor, no pending read and the client bounds allow one more page.
     - **R8 Failure keeps members.** An error or `lost` response keeps every member of the branch and offers `retry`. `retry` sends the same query (same cursor, same filter digest) with the current generation.
     - **R9 Policy removal is immediate.** An applied `restart_required` page removes each ID of `unavailable_ids` from every membership and every governed value at once, sets F3 and offers `reload`. A `root_unavailable` page removes the root from every membership. `withhold(reason)` clears every governed value at once and keeps item IDs, memberships and geometry (F9). While F9 holds, nothing renders a label, an attribute, an edge or a support value. No later response of an older generation adds a removed ID back.
     - **R10 Revalidation replay.** `revalidate` increments the generation and reads, for the seed and for each open branch, the same number of pages that are applied (first page without a cursor, then the returned cursors), at most the client bounds. When all replay reads of the seed or of a branch are applied, its membership is replaced by the replay membership in one step. An ID that no replayed membership holds is removed. F9 ends when the replay ends with no error.
     - **R11 Language change.** `language` re-renders only. It keeps every fact and returns no `read` effect.
     - **R12 Client bounds.** No event makes a held set exceed the client bounds. A page that would exceed them applies its items up to the bound in page order, sets the branch to `bound_reached` and shows `graph.notice.clientBound`.
     - **R13 One rule for controls.** `offers(state)` returns the frozen set of offered controls: `newSearch`, `expand`, `collapse`, `loadMore`, `retry`, `reload`, `select`, `clearSelection`, `pin`, `unpin`, `drag`, `pan`, `zoom`, `fit`, `resetCamera`, `relayout`, `resetPositions`, `layoutMode`, `filters`, `listPage`. The screen enables a control only when `offers` contains it. A reducer event for a control that is not offered changes nothing.

6. **AC6 — Reads and bounded server work.** (S18-A03; S17 AC7, AC9)
   - Each read is one PR call through `api.read` with a signal. Seed: no `root`. Branch: `root` = the expanded entity ID, the filter keys of the filter panel, `generation`, and `cursor` for Load more. `synthetic=true` only when the saved search has `include_synthetic`.
   - The screen sends no `node_limit`, `relationship_limit`, `work_limit` or `byte_limit` above the filter panel values; the panel admits the S17 ranges only. The screen sends no `scan_bound`.
   - Truncation: when a page has `cursor` non-null, the branch shows `graph.branch.more` with the counts of `traversal_coverage` or `seed_truncation` and the control Load more. The screen never follows a cursor without the Load more event (R7).

7. **AC7 — Freshness and withdrawal.** (S18-A02, S18-A05; S18 §UI reads, §Failure and recovery; S04 freshness)
   - The screen opens one view of the shared `createFreshness` with key `graph:<search_id>`. Its `read` runs the R10 replay. Its `show` applies the replay. Its `withhold` sends `withhold(reason)` (R9).
   - Focus, `smi:navigation`, `pageshow` and the poll timer trigger the replay through the shared utility only. The screen has no other timer that reads.
   - A withdrawal of support of a shown item: the next successful revalidation removes the item, its edges and its inspector values. A page with `restart_required` removes the listed IDs when the page applies.
   - No item value is written to browser storage, a cookie or the URL. The URL holds only `search` and `select` (IDs).

8. **AC8 — Selection and inspector.** (S18 §UI reads G1; §Invariants and authorization; S18-Q6)
   - The shared inspector of `workspace.mjs` (S10) gains two selection kinds, `graph_entity` and `graph_relationship`, through an exported registration function `registerInspectorKind(kind, renderer)`. `workspace.mjs` imports no graph module. `readSelection` of `workspace.mjs` does not change.
   - Entity inspector: identity (`platform`, `namespace`, `kind`, `native_id`), label and label basis, each attribute with its field, value and state, metrics, unknowns, catalog attribution and aliases (catalog nodes), and each support with `captured_at`, `source_as_of`, `ingested_at`, `source_published_at`, the publication time, `method` and producer as separate labelled dates. Two attribute items with the same field and different values show as `graph.inspector.conflict` with both values.
   - Relationship inspector: source and target (as select links), direction, predicate, basis, the observed assertion ID, the derived interpretation or the human catalog record, the support with the same date fields, and the source link or `graph.inspector.sourceUnavailable`.
   - Unavailable selection: R2 placeholder. It shows the item kind and `graph.inspector.unavailable`, no label, excerpt, edge or support.
   - "Traverse from a relationship": selecting an endpoint link of a relationship selects that entity.

9. **AC9 — Camera, layouts and pins.** (S18 §Scope and non-goals; r2 G1 production interactions)
   - Camera: `scale` 0.1–4. `zoom(factor, px, py)` keeps the graph point under the pointer at the same screen point: after the event, `(px − x) / scale` is unchanged within 1e-9. Wheel: `factor = 1.1^(−deltaY/100)`, clamped to the scale range. Pinch: the ratio of the two pointer distances, anchored at their midpoint. Buttons Zoom in, Zoom out (factor 1.25 and 0.8, anchored at the viewport centre), Fit, Reset camera.
   - Fit: the camera that shows the bounding box of the visible entities with a margin of 24 px. With reduced motion (`prefers-reduced-motion: reduce`) the camera changes in one step; else it animates in at most 300 ms.
   - Pan: pointer drag on empty canvas, and the arrow buttons of the camera group (40 px).
   - Layouts: `relationship` (layers by hop distance from the root of the first open branch, else from the seed; inside a layer sorted by entity ID) and `compact` (a square grid in entity ID order). For the same visible ID set and the same pins, each layout gives the same coordinates, independent of the order in which pages arrived. Pinned entities keep their coordinates. Positions of new items are computed for the new items only; existing unpinned positions stay until `relayout`.
   - `drag` moves one entity and sets F7. `pin` and `unpin` are explicit controls in the inspector and in the keyboard menu. `resetPositions` clears every pin and every dragged position, runs the current layout and fits the camera. Selection and membership stay.
   - Geometry lives only in screen memory. It is not saved.

10. **AC10 — Keyboard, list and announcements.** (S18 §UI reads; S18-A04; r2 G1)
    - Keyboard order of visible entities: by layout y, then x, then entity ID. Arrow keys move the focus to the next entity in the arrow direction (nearest by distance, ties by entity ID). Enter selects. `e` expands, `c` collapses the branch of the selected root, `p` pins or unpins. Each pointer action has a labelled button.
    - The list view shows the visible entities and relationships, 50 rows per page, in the keyboard order, with Previous and Next. Each row has the same Select, Expand, Pin controls that `offers` gives.
    - One `aria-live="polite"` region announces: loading of a branch, the added entity and relationship counts of an applied page, truncation, removal by policy, an unavailable selection and the client bound.

11. **AC11 — Visual encoding.** (S18 §Invariants and authorization; UD-07; r2 G1 lines 33–40)
    - Entity shape by kind: account circle, content rectangle, brand and product diamond. Relationship line by basis: observed solid, derived dashed, human dotted. Each entity and relationship has a text label or its catalog text. Colours only from `#E6002A`, `#F4ABAF`, `#3E3A39`, `#FFFFFF`. A status is always text, not only colour.

12. **AC12 — Display schema and catalogs.** (S18 §UI reads; PROP-15; AT §Shared contract; S04 catalog completeness)
    - `graph-display.mjs` declares every visible leaf of PR, GR1 and GC1 data in one display schema with one kind per leaf (code, ID, time, count, flag, data, record, list). One total function renders each leaf. Null, unreadable, wrong type and unknown code each have a catalog text. No branch shows a raw code or JSON.
    - Code sets with EN and KO catalog texts: PR `status` (`ok`, `empty`, `root_unavailable`, `restart_required`, `stored_state_unreadable`); entity `kind` (4); relationship `basis` (3) and `predicate` (4); attribute `state`; `limitations` (5); `result_statement.decision` and `market_coverage`; `bounds` keys (7); GC1 `status` (2) and GC1 reasons (3); GR1 `status` (2); the API error codes and retry kinds that the screen shows; the client notices of AC5 to AC10.
    - The ten result items of `result_statement` show for the seed and for each branch (AT §Shared contract; POPOSAL.md:89-99).
    - `tools/check_client.mjs` passes: each key is a literal, EN and KO have equal keys and placeholders.

13. **AC13 — Damaged values never break a read or the screen.** (S18 §Failure and recovery; catalog C3.7)
    - GR1 and the GC1 replay path decode stored JSON. For each tampered stored field of AC4 (see E50–E55), the route answers 200 or the named code, never 503 or 500.
    - The screen renders a PR page whose items carry a wrong type, a list or an object in a coded field, a 5,000-digit number, or a missing key: each leaf shows its unreadable catalog text, and the reducer and the screen raise no exception.

14. **AC14 — Parity with the retired pages.** (S18 §UI reads; catalog C6.11)
    - One parity test for the search form and one for the detail page compare every label, heading, link, control, empty state, note and recovery step of the base render (`5f295a21`) with the new screen (rows P01–P38). Each item is present in EN and KO or is dropped by a decision listed in its row.

15. **AC15 — Model checker and offered controls.** (IMPLEM-011, IMPLEM-017; catalog C6.13)
    - `tests/client/graph-state-check.mjs` explores all orders of the event alphabet over a model with a seed, two roots A and B whose branches share entity n and relationship r, one Load more each, a filter change, a withdrawal of n, lost and late responses, a revalidation and a language change.
    - `offerRule(state, offer)` is written from AC5 R1–R13 text. Each rule R1–R13 has a positive oracle. An exemption names its rule ID. Each event that is not offered is fired and must change nothing.
    - Output: states, transitions, seconds and peak memory for the default profile (at most 5 minutes) and for the deep profile. One mutation of the reducer for each rule makes the checker fail (list in the test).
    - A table test checks `offers` for each reached state class of the controls table below.

    | State | Offered (besides `pan`, `zoom`, `fit`, `resetCamera`, `layoutMode`, `listPage`, `newSearch`) |
    |---|---|
    | No search | `newSearch` only, no camera control |
    | Seed loading | `filters` |
    | Seed shown, no selection | `select`, `filters`, `relayout`, `resetPositions`, `drag` |
    | Entity selected, visible, no branch from it | as above plus `clearSelection`, `expand`, `pin` or `unpin` |
    | Branch loading | `collapse`, `select`, `clearSelection`, `pin` or `unpin`, `filters` |
    | Branch with cursor, idle, below bounds | `loadMore`, `collapse`, plus the selection controls |
    | Branch ended or `bound_reached` | `collapse`, plus the selection controls; no `loadMore` |
    | Branch failed | `retry`, `collapse` |
    | Branch restart (F3) | `reload`, `collapse` |
    | Selection unavailable | `clearSelection`, `select`; no `expand`, `pin`, `unpin` for it |
    | Relationship selected | `clearSelection`, `select` |
    | Withheld (F9) | `filters`, `newSearch`, camera controls; no `select`, `expand`, `loadMore`, `pin`, `drag` |
    | Revalidating | as the state before, without `loadMore`, `retry`, `reload`, `expand` |

16. **AC16 — S25 checklist.** (S18-A04; IMPLEM-007; catalog C4.5)
    - `docs/client-review-checklist.md` gets a graph section for S25: pointer drag and pin, pointer-anchored zoom, Fit, reduced motion, and keyboard-only and list-only search, selection, traversal, evidence, pin and fit. Each step names its expected outcome. A Node test proves each expected outcome with the real modules.

17. **AC17 — Existing behaviour unchanged.** (S18 §Scope and non-goals)
    - `KnowledgeGraph.search`, `read` and `page` and the PR route give the same results as at `5f295a21`. `api/codes.py` and `registry.mjs` do not change. No table is added or changed (97 installed tables).

18. **AC18 — Documentation.** (S18 §Data migration and documentation; repository rules)
    - `docs/local-review.md` (graph section, route table row, freshness consumer table), `docs/user-guide.md` §20, `docs/client-review-checklist.md`, `docs/knowledge.md` (consumer note), `src/smi_review/AGENTS.md` (graph paragraphs), `src/smi_review/api/AGENTS.md` (GC1, GR1), `src/smi_review/static/client/AGENTS.md` (graph module section), ADR 0025, and `implementation-roadmap/traceability.md` rows FR-G01, FR-G02, OFR-G01, UD-06 as a planning snapshot note.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | C1.1 | GC1 `text` `Aster는 새 제품`, `Asterの新作`, `新作Aster` | 200 `saved`; GR1 `scope.text` byte-identical to the sent text | AC3, AC4 |
| E02 | C1.2 | Two entities with labels `aster` and `asterisk` | keyboard and list order by entity ID; each label shows exactly | AC10 |
| E03 | C1.3 | Entity labels `Café` (NFC) and `Café` (NFD) | two rows, each label byte-identical to the page value | AC8, AC10 |
| E04 | C1.4 | GC1 `text` `ＡＳＴＥＲ` | 200; GR1 `scope.text` `ＡＳＴＥＲ` (no client normalization) | AC3 |
| E05 | C1.5 | Labels `STRASSE` and `straße` | two separate items; no merge by label | AC5 R1 |
| E06 | C1.6 | Label `新`; label `新는` | each shows exactly; list order by ID | AC10 |
| E07 | C1.7 | GC1 `text` `""`, `"   "`, `"!!!"`, `"🙂"` | 200 `saved` (owner rule); empty seed shows `graph.seed.empty` with no market-absence claim | AC3, AC12 |
| E08 | C1.8 | GC1 `text` `-aster`, `not aster` | 200; text passes to the owner unchanged; the screen adds no positive filter | AC3 |
| E09 | C1 | Two items with equal labels and different IDs | two items; selection by ID; merge never by label | AC5 R1 |
| E10 | C2.1 | Filter `kind=brand` plus Expand of an account root | every node of the branch other than the root has kind `brand` | AC6 |
| E11 | C2.2 | `node_limit` 5 and a branch with 12 reachable nodes | page shows ≤ 5 nodes, `cursor` non-null, `graph.branch.more` with the count | AC6 |
| E12 | C2.3 | Same root, filters `basis=observed` then `basis=observed,derived` | visible set with one basis ⊆ visible set with two | AC6 |
| E13 | C2.4 | Filter panel `max_hops` 4, `node_limit` 101 | the panel refuses with `graph.filters.range`; no read | AC6 |
| E14 | C2.6 | Seed (no root) and Expand of a seed entity | seed request has no `root`; branch request has `root` = entity ID | AC6 |
| E15 | C2.8 | Branch with 3 pages and Load more twice | pages 2 and 3 apply in order; no item twice; `cursor` null after page 3 | AC6, AC5 R7 |
| E16 | C2.9 | Pin plus collapse; pin plus filter change; pin plus revalidation | pin coordinates unchanged in each pair | AC5 R3 |
| E17 | C2.9 | Withdrawal plus a pinned entity | entity not drawn; geometry record kept; no label | AC5 R3, R9 |
| E18 | C2.10 | PR page at `byte_limit` 786,432 with near-cap items | screen applies the HTTP 200 page; `omitted_oversize` IDs listed as `graph.item.oversize` | AC6, AC12 |
| E19 | C2.11 | Load more with an expired cursor (900 s) | PR `restart_required`; R9 removal; `reload` offered | AC5 R9 |
| E20 | C2 | Client bound: 25th Expand | `expand` not offered; `graph.notice.clientBound` | AC5 R12 |
| E21 | C2 | Page that brings held entities from 1,990 to 2,040 | 10 entities applied; branch `bound_reached`; announcement | AC5 R12 |
| E22 | C3.3 | URL `?search=<uuid>&select=e:<70 hex>` | no selection; search opens | AC2 |
| E23 | C3.3 | GC1 `member_limit` `10**4300`, `-1`, `true`, `"5"` | 400 `invalid_request`; no row | AC3 |
| E24 | C3.5 | GC1 with a missing `payload`, an extra key `actor_id`, a duplicate JSON key | 400 `invalid_request` reason `null`; no row | AC3 |
| E25 | C3.5 | URL with `search` twice, `select` with `x:` prefix, an unknown key | ignored key rule: no search or no selection | AC2 |
| E26 | C3.6 | GC1 body of 1,048,577 bytes | 413 from the server before the router; no row | AC3 |
| E27 | C3.10 | GC1 `captured_from` with 300,000 fractional digits | 400 `invalid_request` reason `null` (40-character bound) before the owner call | AC3 |
| E28 | C3.12 | GC1 `text` with U+0000; `namespaces` with a lone surrogate | 400 `invalid_request` reason `invalid_graph_scope`; no row | AC3 |
| E29 | C3.9 | URL `select=e:` + 64 hex uppercase | ignored (lower-case only) | AC2 |
| E30 | C3.9 | URL `search` without hyphens (32 hex) | ignored | AC2 |
| E31 | C3.1 | PR item `attributes` nested 5,000 levels (stub with real envelope) | the leaf shows the unreadable text; no exception | AC13 |
| E32 | C3.3 | PR item metric value with 5,000 digits as a number | unreadable text; no exception | AC13 |
| E33 | C3.7 | PR entity `kind` `[]`, `{}`, `"robot"` | shape and text of the unknown-kind fallback; no `TypeError` | AC12, AC13 |
| E34 | C3.7 | PR relationship `basis` `null`, `7` | unreadable line style (solid grey) and `graph.code.unreadable` | AC11, AC13 |
| E35 | C3.7 | PR `memberships` `{}` on a branch page; `memberships[branch_id]` a string | page applies no item; branch `failed` with `graph.branch.unreadable`; members kept | AC5 R8, AC13 |
| E36 | C3.7 | PR `generation` echoed as `"1"` or missing | response ignored as stale (R6) | AC5 R6 |
| E37 | C3.7 | PR `status` `stored_state_unreadable` | branch shows `graph.status.stored_state_unreadable`; members kept; `retry` offered | AC5 R8, AC12 |
| E38 | C3.8 | Graph modules parsed by the locked Acorn scanner of `tests/h3_registry_scan.py` | `client_literals() == []` | AC12 |
| E39 | C3.4 | URL `search=../../api/v1/...` | ignored (UUID rule); no read | AC2 |
| E40 | C4.1 | Docs list of AC18 | each file shows the new behaviour (row per file in the docs test) | AC18 |
| E41 | C4.4 | `git grep -n "only by the form\|is the only\|English-only\|legacy graph\|target behavior" docs implementation-roadmap src/smi_review/AGENTS.md` | each hit changed or kept with a reason in the docs test | AC18 |
| E42 | C4.6 | Numbers 24, 8, 2,000, 50, 0.1, 4, 300 ms, 40 | each doc that states one shows the same value | AC18 |
| E43 | C4.8 | `docs/local-review.md:650` "only by the form `POST /knowledge/graph`" | replaced by GC1 sentence | AC18 |
| E44 | C4.5 | S25 checklist steps | each expected outcome proved by a Node test with the real modules | AC16 |
| E45 | C4.2 | `src/smi_review/AGENTS.md` lines 72–74 (legacy graph rules) | replaced by the graph screen rules; `CLAUDE.md` symlink kept | AC18 |
| E46 | C5.1 | Each code of AC12 in EN and KO | catalog text present; no text equals its code | AC12 |
| E47 | C5.2 | PR `status` `"later"`; entity `kind` `"robot"`; predicate `"likes"` | `graph.code.unknown` with no raw code | AC12 |
| E48 | C5.6 | Every visible leaf of the real PR, GR1 and GC1 outputs, each coded field non-null, every optional part set (catalog node, derived edge, human edge) | visited leaves equal schema leaves; no code token in any element text | AC12 |
| E49 | C5.5 | GC1 owner refusal vs GR1 read for the same stored search | both use the owner value; no copy of a scope rule in the adapter | AC3, AC4 |
| E50 | C3.7 | GR1 with stored `scope` `'{"text": 1}'` | 200 `stored_state_unreadable` | AC4, AC13 |
| E51 | C3.7 | GR1 with `scope` nesting depth 10,000 (control: 5,000) | 200 `stored_state_unreadable` (control: 200 `ok` or `stored_state_unreadable` by shape, equal on Python 3.12 and 3.14) | AC4, AC13 |
| E52 | C3.7 | GR1 with `scope.member_limit` 5,000 digits, both signs (control 4,300) | 200 `stored_state_unreadable` | AC4, AC13 |
| E53 | C3.7 | GR1 with `scope.captured_from` `9999-12-31T23:59:59-05:00` | 200; value echoed as stored text | AC4 |
| E54 | C3.7 | GR1 with `producer_kind` `[]` | 200 `stored_state_unreadable` | AC4, AC13 |
| E55 | C3.7 | GC1 exact replay over a stored row whose `scope` is damaged | owner result (`duplicate` or the owner code mapping); never 503 or 500 | AC3, AC13 |
| E56 | C6.1 | `KnowledgeGraph.search`, `read`, `page` with the S17 fixtures | results equal to `5f295a21` | AC17 |
| E57 | C6.2 | GR1 and the screen open | no row written; no directory created | AC4 |
| E58 | C6.9 | GC1 same `request_id`, `text` changed | 409 `conflict` reason `graph_request_conflict`; no row | AC3 |
| E59 | C6.9 | GC1 exact replay | 200 `duplicate`, same `search_id` | AC3 |
| E60 | C6.10 | Two GC1 calls with one `request_id` behind a barrier | one row; both 200 with one `saved` and one `duplicate` | AC3 |
| E61 | C6.12 | Screen open; support of a shown entity withdrawn; focus | one replay; the entity, its edges and its inspector values removed; no page load | AC7 |
| E62 | C6.12 | Timer revalidation while a branch page is pending | the pending read aborted (R5); replay applies; the old page ignored | AC5 R6, AC7 |
| E63 | C6.12 | Envelope `content_state` `withheld` | every label, edge, support cleared at once; IDs and geometry kept | AC5 R9 |
| E64 | C6.13 | Expand A, Expand B (share n), collapse A | n visible; selection of n, pin of n kept | AC5 R1 (S18-A01) |
| E65 | C6.13 | Expand B, Expand A, collapse B (reverse order) | n visible; same coordinates of n | AC5 R1 |
| E66 | C6.13 | Expand A; `filters` while page 1 of A is pending; old page 1 arrives late | old page ignored; no item of it visible | AC5 R6 (S18-A02) |
| E67 | C6.13 | Load more of A; collapse A; page 2 arrives | ignored; A stays collapsed | AC5 R6 |
| E68 | C6.13 | Lost response of A page 2; then Retry | members of page 1 kept; retry sends the same cursor | AC5 R8 |
| E69 | C6.13 | `restart_required` with `unavailable_ids` [n]; then a late older page that contains n | n removed at once; late page ignored | AC5 R9 |
| E70 | C6.13 | Select n; withdrawal of n | inspector placeholder; selection stays n; no substitute | AC5 R2 |
| E71 | C6.13 | Select n; language EN → KO | selection, camera, pins and membership unchanged; no read | AC5 R11 |
| E72 | C6.13 | Two tabs of one search; pin in tab 1 | tab 2 unchanged (no shared storage) | AC7 |
| E73 | C6.13 | Two tabs, filters equal vs different | each tab's reads carry its own generation; no cross effect | AC5 R6 |
| E74 | C6.13 | Withhold, then a page response of the old generation | ignored; screen stays withheld | AC5 R9 |
| E75 | C6.13 | Revalidation replay where branch A page 2 fails | A keeps its old membership; A `failed`; F9 ends only when replay ends with no error | AC5 R10 |
| E76 | C6.13 | Each event that `offers` does not contain, in each reached state | state unchanged; no effect | AC5 R13, AC15 |
| E77 | C6.13 | Drag n; relayout | n moves to its layout position (not pinned) | AC9 |
| E78 | C6.13 | Pin n; relayout; reset positions | n kept by relayout; reset clears the pin and moves n to the layout | AC9 |
| E79 | C6.13 | Pages of A arrive in order 1,2 vs a fixture that gives the same IDs in one page | equal layout coordinates for both | AC9 |
| E80 | C6.13 | Zoom by wheel at pointer (300, 200), deltaY −100, then +100 | graph point under the pointer unchanged within 1e-9; scale back to the start | AC9 |
| E81 | C6.13 | Pinch from distance 100 to 200 at midpoint (50, 50) | scale ×2, clamped at 4 | AC9 |
| E82 | C6.13 | Fit with reduced motion | camera in one step; no animation frame | AC9 |
| E83 | C6.13 | Keyboard arrow right from n, ties at equal distance | focus on the entity with the lower ID | AC10 |
| E84 | C6.13 | 120 visible items in the list | 3 pages of 50, 50, 20; Next not offered on page 3 | AC10 |
| E85 | C6.11 | Parity rows P01–P38 | each present in the new screen or dropped by its row decision | AC14 |
| E86 | C6.5 | Old bookmarks `/knowledge/graph/<id>?entity=...` | 404 | AC2 |
| E87 | C6.6 | Each PR status path through the screen: `ok`, `empty`, `root_unavailable`, `restart_required`, `stored_state_unreadable` | one display state each with its catalog text; envelope keys read the same way | AC12 |
| E88 | C6.6 | First branch page with no item and a cursor (S17-R3-C4) | branch shows `graph.branch.noItemsMore` and Load more | AC6 |
| E89 | C8.1 | Fixtures | made by the real owners (`KnowledgeGraph.search`, `page`) over S17 fixture publications; client stubs copy real route output | AC14, AC15 |
| E90 | C8.6 | Each item key the inspector reads | the owner line that writes it (`store.py` `_projection`, `_support`) named in the test | AC8 |
| E91 | C8.3 | Each every-item assertion | also asserts that the set is not empty | AC12 |
| E92 | C8.4 | Each expected value of AC9 and AC10 | a literal in the test and a near-miss control that fails | AC9, AC10 |
| E93 | C6 | Policy page: no governed value in a geometry record after withdrawal | geometry record keys exactly `id`, `x`, `y`, `pinned` | AC5 R3 |
| E94 | C6 | Stored geometry record `{id: n, x, y, pinned, label: "X"}` injected into state | rejected by the record constructor; label never drawn | AC5 R3 |
| E95 | AC1 | File set under `src/smi_review/static/` | equal to the literal set; no third-party file | AC1 |
| E96 | AC1 | Import specifiers of the graph modules | only `./<bundled>.mjs` | AC1 |

C7 not applicable: S18 starts no external program and no tool launches it.

Parity rows (base render at `5f295a21`; retired views `graph_views.search_form` and `graph_views.detail`):

| Row | Retired item (exact base text or element) | New screen | AC |
|---|---|---|---|
| P01 | H1 "Knowledge graph" | screen heading `nav.graph` | AC14 |
| P02 | Intro "Search permitted published entities, then explicitly traverse…" | `graph.search.intro` | AC14 |
| P03 | Error alert "{code}. Check the bounded filters and try again." | catalog text of the GC1 reason plus `graph.search.retry`; inputs kept | AC14 |
| P04 | Field "Literal entity text or native identity" | `graph.search.text` | AC14 |
| P05 | "Platforms (comma separated)" | `graph.search.platforms` (one entry per value) | AC14 |
| P06 | "Native namespaces (comma separated)" | `graph.search.namespaces` | AC14 |
| P07 | "Kinds: account, content, brand, product (comma separated)" | `graph.search.kinds` (four check boxes) | AC14 |
| P08 | "Captured from (inclusive timestamp with timezone)" | `graph.search.capturedFrom` | AC14 |
| P09 | "Captured before (timestamp with timezone)" | `graph.search.capturedTo` | AC14 |
| P10 | "Maximum source members (1–100)" | `graph.search.memberLimit` | AC14 |
| P11 | "Maximum entity matches (1–100)" | `graph.search.entityLimit` | AC14 |
| P12 | "Maximum immediate relationships (1–50)" | `graph.search.neighborLimit` | AC14 |
| P13 | Check box "Include synthetic development inputs" | `graph.search.synthetic` | AC14 |
| P14 | Note "The default budget is 5,000 combined metadata and candidate inspections…" | `graph.search.budgetNote` (same facts) | AC14 |
| P15 | Button "Search entities" | `graph.search.submit` | AC14 |
| P16 | Link "New entity search" | control `newSearch` | AC14 |
| P17 | Error alert "{code}. Check traversal bounds and filters." | catalog text of the code plus `graph.filters.retry` | AC14 |
| P18 | H2 "Bounded traversal" and intro "This is a current exploration…" | filter panel heading `graph.filters.title` and `graph.filters.intro` | AC14 |
| P19 | Traversal labels (11): hops, nodes, relationships, work, direction, kinds, platforms, namespaces, predicates, bases, exact observation IDs | one filter control each, `graph.filters.*` | AC14 |
| P20 | Note "Entity filters apply at each step; filtered entities cannot bridge a path…" | `graph.filters.note` | AC14 |
| P21 | Button "Apply traversal filters" | `graph.filters.apply` (`filters` event) | AC14 |
| P22 | Link "Back to previous selection" | browser Back over the `select` history entries | AC2, AC14 |
| P23 | "Saved {created_at} by {actor_id} ({kind})" | GR1 `created_at`, `producer` in the search header | AC4, AC14 |
| P24 | "Saved search method", "Traversal method", "Original selection method" | GR1 method versions; PR `result_statement.versions` | AC4, AC14 |
| P25 | Link "Exact original support selection" → `/knowledge/results/{query_result_id}` | same link from GR1 `query_result_id` (with `?include_synthetic=yes` when saved so) | AC4, AC14 |
| P26 | JSON "Original coverage", "Current graph coverage and bounds", "Traversal coverage and bounds", "Limitations" | display schema leaves of `result_statement`, `current_coverage`, `bounds`, `traversal_coverage`, `limitations` | AC12, AC14 |
| P27 | "Original human filters: {scope}" | GR1 `scope` shown as labelled values | AC4, AC14 |
| P28 | Fixed note "Adjacency does not establish identity equivalence…" | `graph.note.identity` | AC14 |
| P29 | "Synthetic development inputs explicitly enabled." | `graph.note.synthetic` when GR1 `include_synthetic` | AC14 |
| P30 | Truncation status "Traversal truncated at the displayed hop, node, relationship or work bound. This is a partial view." | `graph.branch.more` with the reached bound | AC6, AC14 |
| P31 | H2 "Entity matches" and the match list | seed list in the list view | AC10, AC14 |
| P32 | Empty "No matching permitted entities in this bounded support selection. This does not establish market absence." | `graph.seed.empty` | AC14 |
| P33 | "Selected entity unavailable under the current support, policy or selection. Dependent labels and relationships are withheld." | `graph.inspector.unavailable` | AC8, AC14 |
| P34 | "Select an entity to inspect immediate relationships." | `graph.inspector.none` | AC14 |
| P35 | Node panel: label, "Identity", "Label basis", "Assertions", "Metrics", "Unknowns", "Catalog attribution" | entity inspector fields (AC8) | AC8, AC14 |
| P36 | H2 "Immediate relationships" / "Traversed relationships", edge "→ {predicate} ({basis}) →", "Relationship {id} · basis {basis}", "Provisional interpretation", "Human catalog configuration", "Open original source ↗" / "Source link unavailable", "Exact support and dates" | relationship inspector and list rows (AC8, AC10) | AC8, AC14 |
| P37 | Empty "No permitted relationships match these traversal filters in this bounded selection." | `graph.branch.empty` | AC14 |
| P38 | H2 "Selected entity support" and "Reached entity details"; "Action needs attention" page with "Open campaign workspace" | support list in the entity inspector; reached entities in the list view; the error state of the screen with `retry` and the navigation | AC8, AC14 |

## Interfaces touched

- `src/smi_review/graph_routes.py`: GC1, GR1 (new), PR unchanged.
- `src/smi_review/app.py`: `GET /knowledge/graph` serves the client shell; the legacy POST and detail routes removed.
- `src/smi_review/graph_views.py`: legacy views removed (the module removed when no caller stays).
- `src/smi_review/views.py`: graph shell view. `src/smi_review/http.py`: `BUNDLED_ASSETS` gains the four graph modules.
- `src/smi_review/static/client/`: new `graph.mjs`, `graph-state.mjs`, `graph-layout.mjs`, `graph-display.mjs`; `entry.mjs` (mount branch); `workspace.mjs` (`registerInspectorKind`); `catalogs.mjs` (EN and KO keys); `review.css` (graph styles).
- `/api/v1`: 2 new routes. No new API error code. No table.
- Docs: AC18 list; ADR 0025.
- Tests: new `tests/test_graph_screen.py` (GC1, GR1, retirement, parity, static file set), `tests/client/graph-state.test.mjs`, `tests/client/graph-state-check.mjs`, `tests/client/graph-layout.test.mjs`, `tests/client/graph.test.mjs`, `tests/client/graph-display.test.mjs`; the existing-test edits listed in Risk flags.

## Out of scope

- A change of `KnowledgeGraph` or the PR route (S17 known issues stay as recorded, S17-R3-C1 for saved searches included).
- A third-party layout library, a build step or a CDN.
- Saved geometry across page loads (browser storage, server rows).
- Semantic or vector seeds, Creator identity, model or provider calls.
- Executing the S25 browser checklist.
- An offline evidence cache.

## Risk flags

- Migration/DDL: no. The installed-table count stays 97.
- Auth/secrets/credentials/live provider: GC1 is a command under the shared CSRF and origin rules with the server actor. No secret, no live provider.
- Public /api/v1 change: yes — 2 routes, `POST /api/v1/graph/searches` (GC1) and `GET /api/v1/graph/searches/{search_id}` (GR1). No new API error code.
- tools/check.py, CI, agent config, protected files: `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` change (PROTECTED_CHANGE). No new `AGENTS.md`. `tools/check.py`, `tools/check_client.mjs`, `tools/package*.json`, `pyproject.toml` (import contracts I1–I11) and CI do not change.
- Existing tests that pin a count, a route set, visible text, a copied module list or the retired graph views (git grep at `5f295a21`; one owner question, S18-Q9, covers all lines):
  - Route set: `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` lines 416–417: add an `S18_ROUTES` set of the 2 new routes to the count and the union. Line 419 stays (GC1 and GR1 are not in `S10_ROUTES`).
  - `tests/test_graph_pages.py::test_e39_no_api_command_route_and_the_form_post_is_unchanged` lines 1202–1218: the POST `/api/v1/graph/searches` 404 assertion → GC1 answers 400 `invalid_request` for the body `{}`; the POST on the pages path 404 stays; the form GET and POST 303 lines 1215–1218 → POST `/knowledge/graph` 404 and GET `/knowledge/graph` 200 shell.
  - `tests/test_graph_pages.py::test_gf3_local_review_graph_section_names_the_page_tables_and_cursor_life` line 1416: the end anchor text "`GET /api/v1/graph/searches/{search_id}/pages` is the only" → the new anchor sentence of the rewritten section; the required names (`knowledge_graph_pages`, `knowledge_graph_seed_pages`, `900 seconds`, the knowledge.md link) stay required.
  - `tests/test_graph.py::test_local_graph_journey_escapes_filters_neighbors_restarts_and_withholds_denied_support` lines 230–288: page requests → GC1 and PR reads (same values: `author_account`, `observed`, `graph-fixture:v1`, `2026-10-01T00:00:00+00:00`, the escaped `<script>` value as a JSON string, `named-graph-marketer`); page texts → catalog keys in the parity test (P14, P32, P33); forged POST → GC1 400 `invalid_request`; bad CSRF → GC1 403 `csrf_required`; foreign Origin → 403 as at the base; foreign workspace 404 stays.
  - `tests/test_graph.py::test_http_multi_hop_filters_back_reopen_errors_and_exact_source_detail` lines 483–545: form and detail → GC1 and PR; `max_hops=99` 422 → PR 400 `invalid_request`; `&actor_id=forged` → PR 400 `invalid_request`; "Back to previous selection" → P22 client test; "Selected entity unavailable" → PR `root_unavailable`.
  - `tests/test_graph.py::test_http_explicit_multi_hop_relationship_basis_and_truncation_survive_navigation` lines 599–650: page texts (`Traversed relationships`, `basis derived`, `basis human`, `caption-literal-rules-v1`, `Traversal truncated`, the empty text, `Selected entity unavailable`) → PR fields (`basis`, `traversal_coverage.truncated`, `status`) and parity keys (P30, P36, P37).
  - No change (checked at `5f295a21`): `tests/test_task_reads_http.py:485-488` (6 `compose_governed` calls: GC1 and GR1 are source-free); `tests/test_graph_pages.py:1186-1199` (no graph code in `ERROR_CODES`, `registry.mjs` unchanged); `tests/test_graph_pages.py:1248` (route text stays in the two docs); `tests/client/decisions.test.mjs:570` (graph modules named `[a-z0-9-]+.mjs` in `BUNDLED_ASSETS`); the module lists of `tests/client/workspace-http.mjs:15`, `tasks-http.mjs:21`, `decisions-http.mjs:19`, `http-integration.mjs:11`, `task-coverage.mjs:12` (`workspace.mjs`, `catalogs.mjs`, `i18n.mjs`, `shell.mjs` import no graph module); `tests/client/workspace.test.mjs:71-74` (`readSelection` unchanged); the storage and `innerHTML` source scans (`tasks.test.mjs:728`, `research.test.mjs:691`, `conversations.test.mjs:1108`); `tests/test_h5_static_tools.py:494` (I1–I11); `tests/test_graph_pages.py:1833`, `tests/test_conversation_docs.py:41` (97 tables); `tests/test_client_foundation.py:112`.
- Display codes that need one schema in EN and KO: AC12 list.
- Client state model: `graph-state.mjs` has several event sources (pointer, wheel and pinch, keyboard, freshness triggers and timer, late pages, language change, policy withdrawal). Its state model (AC5) and the checker of AC15 are part of the first implementation commit, after the ADR of AC1.
- Lane: full.
- Expected product diff: L — about 3,000–4,000 lines of product code (client about 2,400, server about 300) and 3,000–4,000 lines of tests and docs.
