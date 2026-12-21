# S18 contract

Lane: full — public /api/v1 change, small graph owner change, legacy route retirement, protected AGENTS.md.

Status: plan with the plan-gate decisions S18-Q1 to S18-Q10 and the gap decisions S18-G1 to S18-G41 merged (`.scratch/pilot-roadmap/reviews/S18-constraints.md`; gaps `.scratch/pilot-roadmap/reviews/S18-contract-gaps.md`). Checked against `1c5aa8cf` (S10, S15, S16 and S17 installed; product code equal to `5f295a21`). Source spec: `implementation-roadmap/specs/18-interactive-graph.md`, cited as "S18 §<section>". Design source: `.scratch/product-design-2026-11/task3/r2/design-spec.md` lines 111–142 and 180–210 (r2 G1). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Page API: `.scratch/pilot-roadmap/contracts/S17-contract.md`, cited as "S17 ACn". "Base" is the product code at `5f295a21`.

## Objective

A marketer uses the approved interactive graph with pointer or keyboard and keeps context as branches expand. The screen delivers pan, pointer-anchored wheel and pinch zoom, Fit, drag, explicit pin and unpin, deterministic relationship and compact layouts, relayout and reset, expand and collapse, filters, the inspector and an equivalent paginated list. Camera, coordinates and pins, the selected ID, branch membership and request generations are separate states. A branch membership keeps a shared node when one branch collapses. A superseded or mismatched late page never merges. A policy response removes forbidden values at once. Client positions contain only IDs and geometry and cannot restore source fields. The legacy English-only graph form routes and views are retired after their parity tests pass. (S18 §User outcome, §Scope and non-goals, §Owners, interfaces and data shapes, §Invariants and authorization, §Failure and recovery)

## Definitions used by this contract

- **Graph owner**: `smi_knowledge.graph.KnowledgeGraph`. Installed: `search`, `read`, `page`. S18 adds two public methods, `save` (S18-G1) and `header` (S18-G7). `search`, `read` and `page` give the same results as at the base (AC17).
- **Page read (PR)**: the installed S17 route `GET /api/v1/graph/searches/{search_id}/pages` (S17 AC9). S18 does not change it.
- **Search command (GC1)**: new route `POST /api/v1/graph/searches`. **Search header read (GR1)**: new route `GET /api/v1/graph/searches/{search_id}`. Both are in `src/smi_review/graph_routes.py` and register through `decisions.reply.command` and `decisions.reply.read`.
- **Graph screen**: the client modules `graph.mjs` (screen, DOM and events), `graph-state.mjs` (pure reducer and `offers`), `graph-layout.mjs` (pure layouts and camera arithmetic) and `graph-display.mjs` (display schema and the total display function), all in `src/smi_review/static/client/`. The screen mounts on `[data-graph-screen]` in the shell that `GET /knowledge/graph` serves.
- **Item**: an entity (key `entity_id`) or a relationship (key `relationship_id`) of a PR page. **Item ID**: the key. **Governed value**: every item field other than the item ID, together with every page field that is not an ID, a count, a flag or a bound. The shape (kind) and the accessible name of an entity are governed values.
- **Identity text** of an entity: for a source entity (`identity` with `platform`, `namespace`, `kind`, `native_id`) the catalog text of the kind, the platform, the namespace and the native ID; for a catalog entity (`identity` with `kind`, `reference_id`) the catalog text of the kind and the reference ID.
- **Read target**: the seed, or one branch. **Branch**: the pages of one root and one filter set. **Branch key**: `(search_id, root_id, filter_digest)`. `filter_digest` is the canonical JSON of the traversal keys of the request (S17 AC9 query keys other than `root`, `cursor`, `generation`), with the keys sorted and each list sorted. **Seed membership**: the item IDs of the applied seed pages. **Branch membership**: the `memberships[branch_id]` ID sets of each applied page of the branch (S17 AC4), joined. **Branch root**: the `root_id` of an open branch. **Branch root value**: the governed value of the root entity that the screen held when the branch was expanded.
- **Visible item**: while the screen is not withheld (F9), an entity ID in the seed membership, in at least one branch membership, or that is the root of an open branch, with a present governed value; a relationship ID in the seed or a branch membership, with a present governed value, when both endpoints are visible.
- **Value precedence**: for one item ID with different governed values, the value of the seed wins, then the open branches in expansion order, then the page order inside a branch, then the branch root value. Arrival order never decides. (S18-G11)
- **Geometry record**: `{id, x, y, pinned}` per entity ID. Nothing else.
- **Request token**: a client counter value, unique for each read that the screen starts (PR, GR1 and GC1).
- **Generation**: one client counter for each read target, sent as the PR query key `generation` (S17 AC4). Each counter starts at 0 when a search opens. (S18-G9)
- **Client bounds**: open branches ≤ 24; applied pages per branch ≤ 8; seed pages ≤ 8; held entity IDs ≤ 2,000; held relationship IDs ≤ 2,000; list page 50 rows; camera scale 0.1–4 (S18-Q5). A held relationship ID is a relationship ID in a membership whose two endpoint IDs are held.
- **Catalog text**: a key of `catalogs.mjs` with an EN and a KO value.
- **Retry kind**: the `retry_kind` of an API error envelope (`registry.mjs` `RETRY_KINDS`). A lost read (no envelope) has the retry kind `same-read`.

## Acceptance criteria

1. **AC1 — Layout decision (wayfinder spike) and loading.** (S18 §Scope and non-goals; Execution mode; S18-Q1)
   - `docs/adr/0025-graph-layout-and-client-state.md` records the spike and the engineering decision. The ADR text has these items, each under its own label: "Decision" (hand-built SVG layout and camera in repository modules, one DOM element and one accessible name for each node), "Spike input" (S17 fixture pages: one seed page and two branches that share one entity), "Spike result", "Time used" (a number of working days from 0 to 3), "Library" (none), and the rule "No third-party layout code is in the repository. The screen fetches no library and loads nothing from the network."
   - Library: none. Version: the repository commit. Licence: the repository licence. Third-party SHA-256: none.
   - Loading: the page loads the modules through `entry.mjs` as same-origin ES modules from `/static/client/`. `BUNDLED_ASSETS` in `src/smi_review/http.py` lists each graph module. The page makes no network request other than same-origin `/static/client/` assets and `/api/v1` reads and commands. No CDN. The Content-Security-Policy header of `server.py` does not change.
   - Proof: a Python test reads the ADR and asserts each labelled item above and the rule text. A Python test compares the tracked file set under `src/smi_review/static/` with a literal set (the base set plus the four graph modules). A Node test asserts that no graph module has `http:`, `https:` or `//` in an import specifier and that each import is `./<name>.mjs` of a bundled module. A Python test asserts that the CSP header text equals the base text.
   - The commit order (ADR before the first screen commit) is recorded in the report with the commit SHAs. The optional 30-minute human look is not an acceptance gate.

2. **AC2 — Screen route, URL state and retirement.** (S18 §UI reads; AT §Shared contract; S18-Q7, S18-G23, S18-G25)
   - `GET /knowledge/graph` serves the translated client shell with `[data-graph-screen]`. The navigation entry `graph` (`navigation.json`) does not change.
   - Screen URL keys: `search` (canonical lower-case UUID), `select` (`e:<64 lower-case hex>` or `r:<64 lower-case hex>`) and the shell key `locale` (shell rules unchanged). The screen ignores each other key alone and keeps the valid keys. A `search` that is invalid or repeated is dropped: the screen opens with no search. A `select` that is invalid or repeated is dropped: no selection. A `select` without a valid `search` is dropped.
   - History: a `select` event pushes one history entry with the new `select` value. A `popstate` event applies the `select` value of the URL as a `select` or `clearSelection` event with no push; it is applied also while F9 holds (the inspector then shows the placeholder). P22 (Back to previous selection) is browser Back.
   - After the parity tests of AC14 pass: `POST /knowledge/graph` answers 404 and writes no row. `GET /knowledge/graph/{id}`: when `{id}` is a canonical UUID, or a UUID in another spelling that Python `uuid.UUID` accepts (upper case, 32 hex without hyphens, braces, `urn:uuid:`), the answer is 303 with `Location: /knowledge/graph?search=<lower-case canonical UUID>`; every query key of the old URL is dropped; no lookup of the search runs, so an unknown or foreign UUID also gets 303. Any other `{id}` (for example `abc`) and any path with more segments (`/knowledge/graph/<uuid>/`, `/knowledge/graph/<uuid>/x`) answer 404. `POST /knowledge/graph/{id}` answers 404. No route serves a legacy view.
   - `graph_views.py` (`search_form`, `detail`, `scope_from_form`, `navigation_from_query`, `error_navigation`, `FIELDS`) is removed with its only callers in `app.py` (the GET, POST and error branches of `/knowledge/graph` and `/knowledge/graph/{id}`). `/knowledge/results/{id}` does not change.

3. **AC3 — Search command GC1.** (S18 §UI reads; S18-Q2, S18-Q8, S18-G1, S18-G3, S18-G4)
   - Body: exactly the keys `request_id` and `payload`. `request_id`: the shared command rule (canonical UUID). `payload` keys: `text` (string of at most 500 code points), `platforms`, `namespaces`, `kinds` (lists of at most 10 strings of 1–100 code points; `kinds` values in `account`, `content`, `brand`, `product`), `captured_from`, `captured_to` (null or a string of at most 40 characters), `member_limit` (integer 1–100, default 100), `entity_limit` (integer 1–100, default 50), `neighbor_limit` (integer 1–50, default 20), `include_synthetic` (boolean, default false). An omitted payload key takes its default. A boolean is not an integer.
   - Order of checks: origin and body length (server: 403 and 413), CSRF (403 `csrf_required`), JSON body (shared `parse_json`), the writer rule (U+0000 or a lone surrogate in any string: 400 `invalid_request` reason `invalid_graph_scope`), body keys and payload keys and types (400 `invalid_request` reason `null`), the 40-character rule (400 reason `null`), `GraphScope` construction (400 reason `invalid_graph_scope` for `invalid_graph_scope` and for `invalid_knowledge_query_scope`), then the owner call `KnowledgeGraph.save`. Each body check runs before any owner call; a body that fails a check gets 400 also when its `request_id` is saved. (S18-G4)
   - Owner call: `KnowledgeGraph.save(scope, actor, request_id=..., include_synthetic=...)` with the server actor. The owner advisory lock `knowledge-graph:{workspace}:{request_id}` holds the saved-request lookup, the digest check and the insert.
   - Result 200: `data = {status, search_id}`, `content_state` `source_free`. `status` is `saved` when the owner inserted the row and `duplicate` when the owner reports a replay. An exact replay gives `duplicate` with the same `search_id` and reads no stored scope (S18-G1).
   - A valid body with a saved `request_id` and a changed digest (any one of the 10 payload keys `text`, `platforms`, `namespaces`, `kinds`, `captured_from`, `captured_to`, `member_limit`, `entity_limit`, `neighbor_limit`, `include_synthetic` changed) gives 409 `conflict`, retry kind `new-human-request`, `detail.reason` `graph_request_conflict`, and writes no row.
   - Owner code map: `invalid_graph_scope` and `invalid_knowledge_query_scope` → 400 `invalid_request` reason `invalid_graph_scope`; `invalid_graph_request` → 400 `invalid_request` reason `invalid_graph_request`; `graph_request_conflict` → 409 as above; `workspace_access_denied` keeps the installed mapping; each other owner code → 503 `unavailable`. GC1 reasons: exactly `invalid_graph_scope`, `invalid_graph_request`, `graph_request_conflict`, each with an EN and a KO catalog text. (S18-G3)
   - Search form (client): field conversion as the base form. A list field splits on `,`, trims each entry and drops empty entries; a form with more than 10 entries or an entry of more than 100 code points shows `graph.search.range` on the field and sends nothing. A blank date is null. A blank number field takes its default. A number field that is not plain decimal digits in its range shows `graph.search.range` and sends nothing. `text` counts code points (an emoji is 1); more than 500 shows `graph.search.range`. A date longer than 40 characters shows `graph.search.range`. (Gap 6)
   - Form request ID: the form makes a new `request_id` when it opens, when the payload to send differs from the last sent payload, and after a 200 result. An identical resend (after a lost response, a 503 or a double click) keeps the `request_id`. A double click sends one request. (S18-G5)
   - On 200 the screen opens the search (`?search=<id>`, one history entry). On a 400 or 409 the form keeps its inputs and shows the catalog text of the reason with `graph.search.retry` (P03).

4. **AC4 — Search header read GR1.** (S18 §UI reads; AC14 parity; S18-Q3, S18-G7, S18-G8)
   - GR1 calls `KnowledgeGraph.header(search_id, actor)` with the server actor. `header` reads the search row and gives `{search_id, workspace_id, status: "ok", created_at, producer: {actor_id, kind}, method_version, traversal_method_version, selection_method_version, query_result_id, include_synthetic, scope}`. GR1 `data` is this value. `content_state` `source_free`. GR1 holds no label, attribute, support, excerpt or coverage of a member, and writes no row.
   - `include_synthetic` is true when the pinned query result holds synthetic members, and false when it does not. `header` gets it through the public owner call `KnowledgeQueries.support_references(query_result_id, (), actor, include_synthetic=False, connection=...)`: the result `()` gives false; the refusal `synthetic_evidence_excluded` gives true. No column is added. `header` makes no other call to the query owner and evaluates no source policy.
   - `scope` is the saved `GraphScope` document as stored. `header` reads `scope` as text, refuses a text with a bracket depth above 16 before it decodes it, and accepts the decoded value only when `saved_scope` builds a `GraphScope` from it, its keys are exactly the 9 `GraphScope` fields, and `captured_from` and `captured_to` are null or strings of at most 40 characters. `producer_id` must be a non-empty string and `producer_kind` `human` or `automation`.
   - Each other stored value (a scope that does not pass these checks, a `captured_from` of more than 40 characters, a number of more than 4,300 digits, a `knowledge_query_result_not_found` refusal of the probe) gives 200 with `data` exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}` (S17 AC9 surface form; `checked_at` from the database clock). GR1 never cuts an echo and never answers 503 for a stored value.
   - Path ID: a value that is not a canonical lower-case UUID gives 400 `invalid_request` before the owner call. Unknown or foreign `search_id`: 404 `not_found` (owner code `graph_search_not_found`). Each other owner code: 503 `unavailable`.
   - GR1 is source-free and is not a `compose_governed` read. Its `data` fits the read budget of `reply.read` (one stored `producer_id` of 5,000 characters included).
   - The screen sends PR reads with `synthetic=true` only when GR1 `include_synthetic` is true.

5. **AC5 — Client state model.** (S18 §Owners, interfaces and data shapes; §Failure and recovery; S18-A01, S18-A02; S18-G9 to S18-G16)
   - `graph-state.mjs` exports `initialState()`, `reduce(state, event) → {state, effects}` and `offers(state)`. The reducer holds no DOM, timer or network object. Effects: `read` (PR, GR1 or GC1 with its token), `abort`, `announce`, `history`, `focus`.
   - Event alphabet: `open`, `searchResult`, `header`, `expand`, `collapse`, `loadMore`, `retry`, `reload`, `response`, `lost`, `filters`, `revalidate`, `withhold`, `select`, `clearSelection`, `popstate`, `pin`, `unpin`, `drag`, `dragCancel`, `pan`, `zoom`, `fit`, `resetCamera`, `relayout`, `resetPositions`, `layoutMode`, `listPage`, `language`, `close`.
   - State facts. Each fact has one start event and the listed end events. No other event ends it.

     | Fact | Start event | End events |
     |---|---|---|
     | F1 pending read of a target (token t) | `expand`, `loadMore`, `retry`, `reload`, `open`, `filters` (each open branch), `revalidate` sends t | `response(t)` applied or ignored as stale; `lost(t)`; `collapse` of that branch; `filters` (branch reads only; the seed read stays); `open` of a search; `withhold`; `close` |
     | F2 branch membership | first applied `ok` or `empty` page of a branch key | `collapse`; `filters` (each branch, replaced by its new first page); `open` of a search; `reload` (replaced by the new first page); replacement by the replay of R10 |
     | F3 removed IDs of a target (policy page) | applied `restart_required` or `root_unavailable` page | applied first page of `reload` of that target; `collapse`; `filters`; `open` |
     | F4 failed target | `response(t)` with an error envelope or `stored_state_unreadable`, or `lost(t)` | applied page of `retry` or `reload`; `collapse`; `filters`; `open` |
     | F5 selection `{kind, id}` | `select` or `popstate` with a valid selection | `select` of another ID; `clearSelection`; `popstate`; `open` of another search |
     | F6 pin of an entity | `pin` | `unpin`; `resetPositions`; `open` of another search |
     | F7 dragged position (not pinned) | `drag` end of an unpinned entity | `relayout`; `resetPositions`; `open` of another search |
     | F8 camera `{x, y, scale}` | `open` (default camera, then fit) | each `pan`, `zoom`, `fit`, `resetCamera` replaces it |
     | F9 withheld screen | `withhold(reason)` from the freshness view (`withheld`, `expired`, `invalid_metadata`, `unavailable`) | the end of a revalidation replay with no failed page |
     | F10 revalidation replay | `revalidate` from the freshness view | every replay read of every target applied, ignored as a policy end (R10) or failed; `open`; `close` |

   - Rules. Each rule has a positive oracle in the checker of AC15.
     - **R1 Membership by reference.** An item is visible only as defined above. `collapse(B)` removes only the references of B; an item in the seed or in another branch stays visible, with its selection, pin and geometry. The root of an open branch X stays visible while X is open, also after the branch that brought the root collapses; its value is the branch root value until a page with that ID applies (value precedence). (S18-A01, S18-G10)
     - **R2 Selection is kept.** Only `select`, `clearSelection`, `popstate` and `open` of another search change F5. When the selected ID is not visible, the inspector shows the source-free placeholder (catalog `graph.inspector.unavailable`, the item kind and no label), and no other item is selected in its place. A language change keeps F5.
     - **R3 Geometry holds IDs only.** A geometry record has the keys `id`, `x`, `y`, `pinned` and nothing else. A geometry record never makes an item visible and never supplies a label or another governed value. Pins (F6) keep their coordinates across `expand`, `collapse`, `loadMore`, `relayout`, `filters`, language change and revalidation. A `drag` of a pinned entity moves its pin to the new coordinates and the entity stays pinned (S18-G33). `dragCancel` (pointer lost) puts the entity back at its position before the drag and changes no fact.
     - **R4 Camera and layout never read.** `pan`, `zoom`, `fit`, `resetCamera`, `drag`, `dragCancel`, `pin`, `unpin`, `relayout`, `resetPositions`, `layoutMode` and `listPage` change no membership, generation, pending read or selection, and return no `read` effect.
     - **R5 Generation per read target.** An applied `restart_required` or `root_unavailable` page adds 1 to the generation of its own target only. `filters` adds 1 to the generation of each open branch and keeps the seed generation. `revalidate` adds 1 to the generation of the seed and of each open branch. `open` sets every generation to 0. Each other event keeps every generation. A `loadMore` or `retry` of a target whose generation did not change sends the cursor that the target holds. (S18-G9)
     - **R6 Stale responses never merge.** A read carries its request token. A PR read also carries the target key and the generation of its target. A PR response applies only when its token equals the pending token of its target and its `search_id`, `root_id` and `generation` equal the current values of the target. A GR1 or GC1 response applies only when its token equals the pending header or command token. Each other response is ignored: the state does not change, with one exception: a late `restart_required` page of a superseded read applies only its removals by ID (R9) and never its additions (S18-G12). A superseded read gets an `abort` effect. (S18-G19)
     - **R7 Explicit reads only.** A `read` effect comes only from `open`, `searchResult`, `expand`, `loadMore`, `retry`, `reload`, `filters` and `revalidate`. An applied response returns no `read` effect, except the next read of a revalidation replay (R10). `loadMore` is offered for a target only when the target has a cursor, no pending read and the client bounds allow one more page.
     - **R8 Failure keeps members.** An error envelope, a `stored_state_unreadable` page or a `lost` response keeps every member of the target and sets F4. The control is `retry` when the retry kind is `same-read`, and `reload` for each other retry kind (S18-G16). `retry` sends the same query (same cursor, same filter digest) with the current generation of the target.
     - **R9 Policy removal is immediate.** An applied `restart_required` page removes each ID of `unavailable_ids` from every membership and every governed value at once, sets F3 and offers `reload` for its target. A `root_unavailable` page removes the root from every membership and its branch root value. `withhold(reason)` clears every governed value at once and keeps item IDs, memberships and geometry (F9). While F9 holds, the canvas shows no node, edge, shape or name, the list shows no row, the inspector shows no value, and the screen shows one status text (`graph.withheld.<reason>`) and the camera controls only (S18-G21). No later response of an older generation adds a removed ID back.
     - **R10 Revalidation replay.** `revalidate` reads, for the seed and for each open branch, the same number of pages that are applied (first page without a cursor, then the returned cursors), at most the client bounds: at most 8 + 24 × 8 = 200 PR reads for one trigger. When all replay reads of one target are applied, its membership is replaced by the replay membership in one step; an ID that no replayed membership holds is removed. A policy page inside a replay ends only its own target (R9, F3); the replay continues and ends when every target has ended (S18-G15). The replay gives `createFreshness` one envelope: `content_state` `governed`, the earliest `checked_at`, the earliest `display_valid_until` and a `frontier` map with one entry for each applied page (key `<target>:<page index>`). An error envelope, a lost read, a `withheld` page or a `stored_state_unreadable` page fails the replay: the envelope is that error or `withheld`, the failed target keeps its old membership (F4) and F9 does not end (S18-G14). A trigger while a replay runs starts no read.
     - **R11 Language change.** `language` re-renders only. It keeps every fact and returns no `read` effect.
     - **R12 Client bounds.** No event makes a held set exceed the client bounds. A page that would exceed them applies its entities in page order up to the entity bound, then its relationships in page order whose two endpoints are held, up to the relationship bound; a relationship with an endpoint that is not held is not held. The target gets `bound_reached` and the screen shows `graph.notice.clientBound`. (Gap 20)
     - **R13 One rule for controls.** `offers(state)` returns the frozen set of offered pairs `{control, target}`. Controls: `newSearch`, `expand`, `collapse`, `loadMore`, `retry`, `reload`, `select`, `clearSelection`, `pin`, `unpin`, `drag`, `pan`, `zoom`, `fit`, `resetCamera`, `relayout`, `resetPositions`, `layoutMode`, `filters`, `listPage`. Target: `seed`, a branch key, an item ID, or none. The screen enables a control for a target only when `offers` has that pair. A reducer event for a pair that is not offered changes nothing. (Gaps 17, 18)
     - **R14 Reload.** `reload` of a target reads its page 1 under its current generation and, when that page applies, replaces the whole membership of the target with it; the user loads later pages with Load more. (S18-G13)
     - **R15 Filters.** `filters` replaces the filter set. Each open branch gets its new branch key, its old membership is removed at once, and its page 1 is read under its new generation. The branch root stays visible (R1). The seed keeps its membership, its generation and its pending read.

6. **AC6 — Reads and bounded server work.** (S18-A03; S17 AC7, AC9; gap 39, gap 40)
   - Each PR read is one call through `api.read` with a signal. Seed: no `root`. Branch: `root` = the expanded entity ID, the filter keys of the filter panel, `generation`, and `cursor` for Load more, for a `retry` of a Load more read and for a replay read. `synthetic=true` only when GR1 `include_synthetic` is true.
   - The screen sends a `cursor` only in these three reads. A test scans every `read` effect of the checker of AC15 and asserts this.
   - Filter panel: each field is checked before a read. `max_hops`, `node_limit`, `relationship_limit`, `work_limit`: plain decimal digits with no leading zero, in the S17 range; `05`, `1e3`, `-1` and a value out of range show `graph.filters.range` and send nothing. A blank number field sends no key, except that with `node_limit` and `relationship_limit` both blank the branch read sends `relationship_limit` = GR1 `scope.neighbor_limit` and `node_limit` = GR1 `scope.neighbor_limit` + 1 (the base default). List fields: at most 10 entries; `kind` in the 4 kinds, `basis` in the 3 bases, `predicate` in the 4 predicates, `observation` a canonical UUID, `direction` in `both`, `incoming`, `outgoing`; any other value shows `graph.filters.range` and sends nothing. The screen sends no `scan_bound`, `projection_member_limit` or `byte_limit`.
   - Truncation: when a page has `cursor` non-null, the target shows `graph.branch.more` with the counts of `traversal_coverage` or `seed_truncation` and the control Load more.
   - Server work for one freshness trigger is at most 200 PR reads (R10). A trigger while a replay runs starts no read. A test counts the PR reads of one trigger with the seed and 24 branches at 8 pages each (200) and with a second trigger during the replay (still 200).

7. **AC7 — Freshness and withdrawal.** (S18-A02, S18-A05; S18 §UI reads, §Failure and recovery; S04 freshness)
   - The screen opens one view of the shared `createFreshness` with key `graph:<search_id>`. Its `read` runs the R10 replay and returns the replay envelope of R10. Its `show` applies the replay. Its `withhold` sends `withhold(reason)` (R9).
   - Focus, `smi:navigation`, `pageshow` and the poll timer trigger the replay through the shared utility only. The screen has no other timer that reads.
   - A withdrawal of support of a shown item: the next successful revalidation removes the item, its edges and its inspector values. A page with `restart_required` removes the listed IDs when the page applies.
   - No item value is written to browser storage, a cookie or the URL. The URL holds only `search` and `select` (IDs) and the shell key `locale`.

8. **AC8 — Selection and inspector.** (S18 §UI reads G1; §Invariants and authorization; S18-Q6; gaps 22, 27, 28, 29)
   - The shared inspector of `workspace.mjs` (S10) gains two selection kinds, `graph_entity` and `graph_relationship`, through an exported registration function `registerInspectorKind(kind, renderer)`. `workspace.mjs` imports no graph module. `readSelection` of `workspace.mjs` does not change.
   - Entity inspector: the identity text with labelled parts (source entity: `platform`, `namespace`, `kind`, `native_id`; catalog entity: `kind`, `reference_id`), the label and the label basis (`observed` or `human`), each attribute with its field, value and state, metrics, unknowns (each `<field>:<state>` string as the catalog text of the field and of the state), catalog attribution and aliases (catalog entities), and each support with `captured_at`, `source_as_of`, `ingested_at`, `source_published_at`, the publication time, `method` and producer as separate labelled dates. Two attribute items with the same field and different values show as `graph.inspector.conflict` with both values.
   - Relationship inspector: source and target (as select links that show the label and the identity text), direction, predicate, basis, the observed assertion ID, the derived interpretation or the human catalog record, the support with the same date fields, and the source link.
   - Source link: only a string with scheme `http` or `https`, a non-empty host and no user information (the base `views.source_link` and `workspace.source_link` rule) is a link (`target="_blank"`, `rel="noopener noreferrer"`). Each other value (`javascript:`, `ftp:`, `//host`, `https://u:p@host/`, `""`, a number, null) shows `graph.inspector.sourceUnavailable`.
   - Unavailable selection: R2 placeholder. It shows the item kind and `graph.inspector.unavailable` ("not shown now: collapsed, not loaded or not permitted"), no label, excerpt, edge or support. The text makes no claim that the item was withdrawn.
   - Focus: when the focused element is removed (policy removal, collapse, withhold), the focus moves to the canvas element (`[data-graph-canvas]`) and the live region announces the removal (R9 or collapse). A deep link `?search=A&select=e:<hex>` of an item that no shown page holds selects it and shows the placeholder.
   - "Traverse from a relationship": selecting an endpoint link of a relationship selects that entity.

9. **AC9 — Camera, layouts and pins.** (S18 §Scope and non-goals; r2 G1 production interactions; S18-G30, S18-G32, S18-G33; gap 31)
   - Camera: `scale` 0.1–4; `x`, `y` and `scale` are always finite. `zoom(factor, px, py)` applies the clamped factor `f' = clamp(scale × factor, 0.1, 4) / scale` and keeps the graph point under the pointer: after the event, `(px − x) / scale` is unchanged within 1e-9. A factor of 0 or a factor that is not finite is ignored: the camera does not change. A finite factor is clamped so that the scale stays in 0.1 to 4; a zoom never moves opposite to the wheel direction. Wheel: `deltaY` in pixels (`deltaMode` 0), lines × 16 (`deltaMode` 1) or pages × the viewport height (`deltaMode` 2); `factor = 1.1^(−deltaY/100)`; a factor that is 0 or not finite (for example `deltaY` 1e6 or −1e6) is ignored. Pinch: the ratio of the two pointer distances, anchored at their midpoint; a start distance of 0 is ignored; a third pointer is ignored. Buttons Zoom in, Zoom out (factor 1.25 and 0.8, anchored at the viewport centre), Fit, Reset camera (0, 0, scale 1).
   - Fit: the camera that shows the bounding box of the visible entities with a margin of 24 px, scale clamped to 0.1–4. With 0 visible entities, Fit sets the default camera (0, 0, scale 1). With 1 visible entity, Fit centres it at scale 1 (S18-G30). With reduced motion (`prefers-reduced-motion: reduce`) the camera changes in one step; else it animates in at most 300 ms.
   - Pan: pointer drag on empty canvas, and the arrow buttons of the camera group (40 px).
   - Layouts: `relationship` and `compact`. `relationship`: the layer of each visible entity is its minimum breadth-first distance over visible relationships (both directions) from the set of the seed entities and every open branch root; each entity that no source reaches goes to one final layer; inside a layer the entities are sorted by entity ID (S18-G32). `compact`: a square grid in entity ID order. Each layout is a pure function of the visible entity ID set, the visible relationship ID set, the seed and root ID sets and the pins. For the same inputs each layout gives the same coordinates, independent of the order in which pages arrived and of the order in which branches opened. Pinned entities keep their coordinates. Positions of new items are computed for the new items only; existing unpinned positions stay until `relayout`.
   - `drag` moves one entity: an unpinned entity gets F7; a pinned entity keeps F6 at the new coordinates. `pin` and `unpin` are explicit controls in the inspector, in the list row and on the `p` key. `resetPositions` clears every pin and every dragged position, runs the current layout and fits the camera. Selection and membership stay.
   - Geometry lives only in screen memory. It is not saved.

10. **AC10 — Keyboard, list, names and announcements.** (S18 §UI reads; S18-A04; r2 G1; S18-G34 to S18-G37; gap 38)
    - Keyboard order of visible entities: by layout y, then x, then entity ID. Keys act only when the focus is on the canvas or on a list row and no Ctrl, Meta or Alt key is down; a key in a text field, a select or a check box never acts. An arrow key moves the focus to the nearest entity whose direction from the focused entity is within 45 degrees of the arrow direction (distance by layout coordinates; ties by the lower entity ID); with no such entity the focus stays and nothing is announced. Enter selects. `e` expands the focused entity when `offers` has `expand` for it. `c` collapses the branch whose root is selected; when the selection is not the root of an open branch, the live region says `graph.notice.notRoot` and nothing changes. `p` pins or unpins. Relationships are selected in the inspector or in the list, not by arrow keys (S18-G35). There is no keyboard menu (S18-G34).
    - Each pointer action has a labelled button.
    - The list view shows the visible entities in keyboard order, then the visible relationships by relationship ID, 50 rows per page, with Previous and Next. After a change of the item count the page index is clamped to the last page (S18-G36). Each row has every control that `offers` gives for its target (for an entity: Select, Expand, Collapse when it is a branch root, Pin or Unpin; for a branch root also Load more, Retry or Reload when offered for its branch), and the list has the seed Load more, Retry or Reload when offered (S18-G34).
    - Names: each entity node and list row has an accessible name: its label (or its catalog text), its identity text, and the state words that apply (`graph.state.selected`, `graph.state.pinned`, `graph.state.expanded`, `graph.state.failed`, `graph.state.restart`). Each relationship has an accessible name: the source name, the predicate text, the basis text and the target name. Two entities with the same label have different names. (Gaps 27, 38)
    - One `aria-live="polite"` region announces: loading of a target; the added entity and relationship counts of an applied page; truncation; removal by policy; a failed read; withheld; the result of a `retry`; a collapse; an unavailable selection; the client bound; a replay only when it changes the visible ID set, with its net added and removed counts. A result that changes nothing makes no announcement (S18-G37).

11. **AC11 — Visual encoding.** (S18 §Invariants and authorization; UD-07; r2 G1 lines 33–40; S18-G41)
    - Entity shape by kind: account circle, content rectangle, brand and product diamond; an unknown kind uses a rectangle with the text `graph.code.unknown`. Relationship line by basis: observed solid, derived dashed, human dotted; an unreadable or unknown basis uses a solid `#3E3A39` line with the text label `graph.code.unreadable` or `graph.code.unknown`. Each entity and relationship has a text label or its catalog text. Colours in the graph styles and modules: only `#E6002A`, `#F4ABAF`, `#3E3A39`, `#FFFFFF`. A status is always text, not only colour.
    - Proof: a test scans `review.css` graph rules and the four graph modules for colour values (hex, `rgb(`, `hsl(`, named colours) and finds only the four values.

12. **AC12 — Display schema and catalogs.** (S18 §UI reads; PROP-15; AT §Shared contract; S04 catalog completeness; gap 29)
    - `graph-display.mjs` declares every visible leaf of PR, GR1 and GC1 data in one display schema with one kind per leaf (code, ID, time, count, flag, data, record, list). One total function renders each leaf. Null, unreadable, wrong type and unknown code each have a catalog text. No branch shows a raw code or JSON.
    - Code sets with EN and KO catalog texts: PR `status` (`ok`, `empty`, `root_unavailable`, `restart_required`, `stored_state_unreadable`); entity `kind` (4); entity label `basis` (`observed`, `human`); relationship `basis` (3) and `predicate` (4); traversal `direction` (3); attribute `state`; attribute `field` names that the owner writes; the `<field>:<state>` unknown strings; `limitations` (5); `result_statement.decision` and `market_coverage`; `bounds` keys (7); GC1 `status` (2) and GC1 reasons (3); GR1 `status` (2); GR1 `producer.kind` (`human`, `automation`); the withheld reasons (`withheld`, `expired`, `invalid_metadata`, `unavailable`, `restricted`); the API error codes and retry kinds that the screen shows; the client notices of AC5 to AC10.
    - Identity leaves: a source entity `identity` has the keys `platform`, `namespace`, `kind`, `native_id`; a catalog entity `identity` has `kind`, `reference_id`. Each shape is a schema record; any other shape is unreadable.
    - The ten result items of `result_statement` show for the seed and for each branch (AT §Shared contract; POPOSAL.md:89-99).
    - `tools/check_client.mjs` passes: each key is a literal, EN and KO have equal keys and placeholders.

13. **AC13 — Damaged values never break a read or the screen.** (S18 §Failure and recovery; catalog C3.7; S18-G1, S18-G8)
    - GR1: each tampered stored value of rows E50–E54 and E103 gives 200 with the status that the row states; never 500 or 503.
    - GC1: an exact replay over a stored row with a damaged `scope` (E55) gives 200 `duplicate` with the saved `search_id`; a changed replay over it gives 409. Neither reads the stored scope.
    - Screen: a PR page whose items carry a wrong type, a list or an object in a coded field, a 5,000-digit number, or a missing key renders each such leaf as its unreadable catalog text; the reducer and the screen raise no exception (E31–E37).

14. **AC14 — Parity with the retired pages.** (S18 §UI reads; catalog C6.11; S18-Q9, S18-G26)
    - One parity test for the search form and one for the detail page. Each test renders the base view (`graph_views.search_form` and `graph_views.detail` at the base, kept as literal expected texts in the test) and lists every label, heading, sentence, field and its default, control, link, empty state, note and recovery step. Each item is a row of the parity table (P01–P72): the test asserts that the new screen has its catalog key in EN and KO and shows it in the stated state, or that the row states a drop decision. The test fails when a base item has no row.

15. **AC15 — Model checker and offered controls.** (IMPLEM-011, IMPLEM-017; catalog C6.13)
    - `tests/client/graph-state-check.mjs` explores, breadth first with subsumption, every event sequence of the event alphabet over a model with a seed (one cursor), two roots A and B whose branches share entity n and relationship r, a root X on a hop-2 entity of A, one Load more each, a filter change, a withdrawal of n, a policy page, lost and late responses, a revalidation, a popstate and a language change. Generations are compared relative to the current value, so the state set is finite.
    - Bounds: default profile depth 10 and at most 2,000,000 states; deep profile depth 14 and at most 20,000,000 states. Output for each profile: states, transitions, depth reached, whether the frontier was exhausted, seconds and peak memory. The default profile ends in at most 300 seconds.
    - `offerRule(state, pair)` is written from the AC5 R1–R15 text. Each rule R1–R15 has a positive oracle. An exemption names its rule ID. Each pair that is not offered is fired and must change nothing.
    - One mutation of the reducer for each rule R1–R15 makes the checker fail (list in the test).
    - A table test checks `offers` for each reached state class of the controls table below.

    | State of the target | Offered (besides `pan`, `zoom`, `fit`, `resetCamera`, `layoutMode`, `listPage`, `newSearch`) |
    |---|---|
    | No search | `newSearch` only, no camera control |
    | Seed loading | `filters` |
    | Seed shown, cursor, idle, below bounds | `loadMore(seed)`, `select`, `filters`, `relayout`, `resetPositions`, `drag` |
    | Seed shown, no cursor or `bound_reached` | `select`, `filters`, `relayout`, `resetPositions`, `drag`; no `loadMore(seed)` |
    | Seed empty (E07) | `filters`; no `select`, `expand`, `loadMore(seed)` |
    | Seed failed (retry kind `same-read`) | `retry(seed)` |
    | Seed failed (other retry kind) | `reload(seed)` |
    | Seed restart (F3) | `reload(seed)` |
    | Entity selected, visible, no branch from it | as above plus `clearSelection`, `expand(entity)`, `pin(entity)` or `unpin(entity)` |
    | Branch loading | `collapse(branch)`, `select`, `clearSelection`, `pin` or `unpin`, `filters` |
    | Branch with cursor, idle, below bounds | `loadMore(branch)`, `collapse(branch)`, plus the selection controls |
    | Branch ended or `bound_reached` | `collapse(branch)`, plus the selection controls; no `loadMore(branch)` |
    | Branch failed (retry kind `same-read`) | `retry(branch)`, `collapse(branch)` |
    | Branch failed (other retry kind) | `reload(branch)`, `collapse(branch)` |
    | Branch restart (F3) | `reload(branch)`, `collapse(branch)` |
    | Two branches in different states | each control only for the branch whose state offers it (`loadMore(A)` absent when A ended and B has a cursor) |
    | Selection unavailable | `clearSelection`, `select`; no `expand`, `pin`, `unpin` for it |
    | Relationship selected | `clearSelection`, `select` |
    | Withheld (F9) | `pan`, `zoom`, `fit`, `resetCamera` only; no `newSearch`, `layoutMode`, `listPage`, `filters`, `select`, `expand`, `loadMore`, `pin`, `drag` (a `popstate` event still applies, AC2) |
    | Revalidating | as the state before, without `loadMore`, `retry`, `reload`, `expand` |

16. **AC16 — S25 checklist.** (S18-A04; IMPLEM-007; catalog C4.5)
    - `docs/client-review-checklist.md` gets a graph section for S25: pointer drag and pin, pointer-anchored zoom, Fit, reduced motion, and keyboard-only and list-only search, selection, traversal, evidence, pin, collapse, Load more, retry and fit. Each step names its expected outcome. A Node test proves each expected outcome with the real modules.

17. **AC17 — Existing behaviour unchanged; owner additions.** (S18 §Scope and non-goals; S18-G1, S18-G7)
    - `KnowledgeGraph.save(scope, actor, *, request_id, include_synthetic=False) -> {'search_id': str, 'replayed': bool}`: the authority, argument and digest checks of the base `search`, under the same advisory lock. A new `request_id` inserts the row as the base `search` did and gives `replayed` false. A saved `request_id` with the same digest gives `replayed` true and reads only `id` and `request_digest` of the row. A changed digest raises `graph_request_conflict`. `save` writes the same row values as the base `search`.
    - `KnowledgeGraph.search` is `save` followed by `read(search_id, actor, include_synthetic=...)`. Its result, refusals and rows are equal to the base for a new request, a replay, a conflict and each refusal.
    - `KnowledgeGraph.header(search_id, actor)`: AC4. It writes no row and evaluates no source policy.
    - `KnowledgeGraph.read`, `KnowledgeGraph.page` and the PR route give the same results as at the base. `api/codes.py` and `registry.mjs` do not change. No table is added or changed (97 installed tables). `KnowledgeQueries` does not change.
    - Proof: the existing owner tests listed in Risk flags run unchanged and pass; a new test compares `search` output for a new request and a replay with literal expected keys and values from the S17 fixtures; a new test asserts the `save` and `header` results above.

18. **AC18 — Documentation.** (S18 §Data migration and documentation; repository rules)
    - `docs/local-review.md` (graph section, route table rows GC1 and GR1, freshness consumer table; the anchors that `tests/test_graph_pages.py:1418-1419` reads stay), `docs/user-guide.md` §20, `docs/client-review-checklist.md`, `docs/knowledge.md` (graph owner: `save`, `header`; consumer note), `src/smi_knowledge/graph/AGENTS.md` (public methods), `src/smi_review/AGENTS.md` (graph paragraphs lines 72–74), `src/smi_review/api/AGENTS.md` (GC1, GR1; the sentence "Graph searches have no `/api/v1` command route" replaced), `src/smi_review/static/client/AGENTS.md` (graph module section), ADR 0025, and `implementation-roadmap/traceability.md` rows FR-G01, FR-G02, OFR-G01, UD-06 as a planning snapshot note.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | C1.1 | GC1 `text` `Aster는 새 제품`, `Asterの新作`, `新作Aster` | 200 `saved`; GR1 `scope.text` byte-identical to the sent text | AC3, AC4 |
| E02 | C1.2 | Two entities with labels `aster` and `asterisk` | keyboard and list order by layout then entity ID; each label shows exactly | AC10 |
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
| E13 | C2.4 | Filter panel `max_hops` 4, `node_limit` 101 | the panel shows `graph.filters.range`; no read | AC6 |
| E14 | C2.6 | Seed (no root) and Expand of a seed entity | seed request has no `root`; branch request has `root` = entity ID | AC6 |
| E15 | C2.8 | Branch with 3 pages and Load more twice | pages 2 and 3 apply in order; no item twice; `cursor` null after page 3 | AC6, AC5 R7 |
| E16 | C2.9 | Pin plus collapse; pin plus filter change; pin plus revalidation | pin coordinates unchanged in each pair | AC5 R3 |
| E17 | C2.9 | Withdrawal plus a pinned entity | entity not drawn; geometry record kept; no label | AC5 R3, R9 |
| E18 | C2.10 | PR page at `byte_limit` 786,432 with near-cap items | screen applies the HTTP 200 page; `omitted_oversize` IDs listed as `graph.item.oversize` | AC6, AC12 |
| E19 | C2.11 | Load more with an expired cursor (900 s) | PR `restart_required`; R9 removal; `reload` offered for that target | AC5 R9 |
| E20 | C2 | Client bound: 25th Expand | `expand` not offered; `graph.notice.clientBound` | AC5 R12 |
| E21 | C2 | Page that brings held entities from 1,990 to 2,040 | 10 entities applied; target `bound_reached`; announcement | AC5 R12 |
| E22 | C3.3 | URL `?search=<uuid>&select=e:<70 hex>` | no selection; search opens | AC2 |
| E23 | C3.3 | GC1 `member_limit` `10**4300`, `-1`, `true`, `"5"` | 400 `invalid_request` reason `null`; no row | AC3 |
| E24 | C3.5 | GC1 with a missing `payload`, an extra body key `expected_head`, an extra payload key `actor_id`, a duplicate JSON key | 400 `invalid_request` reason `null`; no row | AC3 |
| E25 | C3.5 | URL with `search` twice; `select` with `x:` prefix; `?search=<id>&utm=1` | no search; no selection; search `<id>` opens with `utm` ignored | AC2 |
| E26 | C3.6 | GC1 body of 1,048,577 bytes | 413 from the server before the router; no row | AC3 |
| E27 | C3.10 | GC1 `captured_from` with 300,000 fractional digits | 400 `invalid_request` reason `null` (40-character rule) before the owner call | AC3 |
| E28 | C3.12 | GC1 `text` with U+0000; `namespaces` with a lone surrogate | 400 `invalid_request` reason `invalid_graph_scope`; no row | AC3 |
| E29 | C3.9 | URL `select=e:` + 64 hex upper case | no selection (lower case only) | AC2 |
| E30 | C3.9 | URL `search` without hyphens (32 hex) | no search | AC2 |
| E31 | C3.1 | PR item `attributes` nested 5,000 levels (stub with real envelope) | the leaf shows the unreadable text; no exception | AC13 |
| E32 | C3.3 | PR item metric value with 5,000 digits as a number | unreadable text; no exception | AC13 |
| E33 | C3.7 | PR entity `kind` `[]`, `{}`, `"robot"` | rectangle with `graph.code.unreadable` (`[]`, `{}`) or `graph.code.unknown` (`robot`); no `TypeError` | AC11, AC12, AC13 |
| E34 | C3.7, C5.2 | PR relationship `basis` `null`, `7` | solid `#3E3A39` line with the text label `graph.code.unreadable`; no other colour | AC11, AC13 |
| E35 | C3.7 | PR `memberships` `{}` on a branch page; `memberships[branch_id]` a string | page applies no item; target F4 with `graph.branch.unreadable`; members kept | AC5 R8, AC13 |
| E36 | C3.7 | PR `generation` echoed as `"1"` or missing | response ignored as stale (R6) | AC5 R6 |
| E37 | C3.7 | PR `status` `stored_state_unreadable` | target shows `graph.status.stored_state_unreadable`; members kept; `retry` offered | AC5 R8, AC12 |
| E38 | C3.8 | Graph modules parsed by the locked Acorn scanner of `tests/h3_registry_scan.py` | `client_literals() == []` | AC12 |
| E39 | C3.4 | URL `search=../../api/v1/...` | no search (UUID rule); no read | AC2 |
| E40 | C4.1 | Docs list of AC18 | each file shows the new behaviour (one row per file in the docs test) | AC18 |
| E41 | C4.4 | `git grep -n "only by the form\|is the only\|English-only\|legacy graph\|target behavior\|no \`/api/v1\` command route" docs implementation-roadmap src/smi_review/AGENTS.md src/smi_review/api/AGENTS.md src/smi_knowledge/graph/AGENTS.md` | each hit changed or kept with a reason in the docs test | AC18 |
| E42 | C4.6 | Numbers 24, 8, 200, 2,000, 50, 0.1, 4, 300 ms, 40, 45 degrees, 16 | each doc that states one shows the same value | AC18 |
| E43 | C4.8 | `docs/local-review.md:650` "is the only `/api/v1` graph route" and "Graph searches are still created only by the form `POST /knowledge/graph`; no `/api/v1` graph command route exists." | replaced: "`GET /api/v1/graph/searches/{search_id}/pages` is the only graph page read" and a GC1 and GR1 sentence | AC18 |
| E44 | C4.5 | S25 checklist steps | each expected outcome proved by a Node test with the real modules | AC16 |
| E45 | C4.2 | `src/smi_review/AGENTS.md` lines 72–74 (legacy graph rules) | replaced by the graph screen rules; `CLAUDE.md` symlink kept | AC18 |
| E46 | C5.1 | Each code of AC12 in EN and KO | catalog text present; no text equals its code | AC12 |
| E47 | C5.2 | PR `status` `"later"`; entity `kind` `"robot"`; predicate `"likes"` | `graph.code.unknown` with no raw code | AC12 |
| E48 | C5.6 | Every visible leaf of the real PR, GR1 and GC1 outputs, each coded field non-null, every optional part set (source entity, catalog entity, derived edge, human edge, non-observed attribute, GR1 `producer.kind` `automation`) | visited leaves equal schema leaves; no code token in any element text | AC12 |
| E49 | C5.5 | GC1 refusal vs GR1 read for the same stored search | both use the owner value; no copy of a scope rule in the adapter other than the 40-character rule | AC3, AC4 |
| E50 | C3.7 | GR1 with stored `scope` `'{"text": 1}'`; with an extra key; with `kinds` `["robot"]` | 200 `stored_state_unreadable` | AC4, AC13 |
| E51 | C3.7 | GR1 with `scope` nesting depth 10,000 (control: depth 5,000; control: valid scope) | 200 `stored_state_unreadable` for both depths on Python 3.12 and 3.14 (depth scan before decode); control valid scope 200 `ok` | AC4, AC13 |
| E52 | C3.7 | GR1 with `scope.member_limit` 5,000 digits, both signs (control 4,300 digits) | 200 `stored_state_unreadable` (both) | AC4, AC13 |
| E53 | C3.7 | GR1 with `scope.captured_from` `9999-12-31T23:59:59-05:00` | 200 `ok`; value echoed as stored text | AC4 |
| E54 | C3.7 | GR1 with stored `producer_id` of 5,000 characters | 200 `ok`; `producer.actor_id` equal to the stored text; response within the read budget | AC4, AC13 |
| E55 | C3.7, C6.9 | GC1 exact replay over a stored row whose `scope` is `{"text": 1}`, has a 5,000-digit `member_limit`, or an extra key; then a changed replay | exact replay 200 `duplicate`, saved `search_id`; changed replay 409 `graph_request_conflict`; no 500 or 503 | AC3, AC13 |
| E56 | C6.1 | `KnowledgeGraph.search`, `read`, `page` with the S17 fixtures, new request and replay | results equal to the base (literal keys and values) | AC17 |
| E57 | C6.2 | GR1 and the screen open | no row written; no directory created | AC4 |
| E58 | C6.9 | GC1 same `request_id`, `text` changed | 409 `conflict` reason `graph_request_conflict`; no row | AC3 |
| E59 | C6.9 | GC1 exact replay | 200 `duplicate`, same `search_id` | AC3 |
| E60 | C6.10 | Two GC1 calls with one `request_id` behind a barrier | one row; both 200 with one `saved` and one `duplicate` | AC3, AC17 |
| E61 | C6.12 | Screen open; support of a shown entity withdrawn; focus | one replay; the entity, its edges and its inspector values removed; no page load | AC7 |
| E62 | C6.12 | Timer revalidation while a branch page is pending | the pending read aborted; replay applies; the old page ignored | AC5 R6, AC7 |
| E63 | C6.12 | Envelope `content_state` `withheld` | every label, edge, shape, name and support cleared at once; IDs and geometry kept; one status text and the camera controls only | AC5 R9 |
| E64 | C6.13 | Expand A, Expand B (share n), collapse A | n visible; selection of n, pin of n kept | AC5 R1 (S18-A01) |
| E65 | C6.13 | Expand B, Expand A, collapse B (reverse order) | n visible; coordinates of n equal to those of E64 | AC5 R1, AC9 |
| E66 | C6.13 | Expand A; `filters` while page 1 of A is pending; old page 1 arrives late | old page ignored; no item of it visible | AC5 R6 (S18-A02) |
| E67 | C6.13 | Load more of A; collapse A; page 2 arrives | ignored; A stays collapsed | AC5 R6 |
| E68 | C6.13 | Lost response of A page 2; then Retry | members of page 1 kept; retry sends the same cursor | AC5 R8 |
| E69 | C6.13 | `restart_required` with `unavailable_ids` [n]; then a late older page that contains n | n removed at once; late page ignored | AC5 R9 |
| E70 | C6.13 | Select n; withdrawal of n | inspector placeholder; selection stays n; no substitute | AC5 R2 |
| E71 | C6.13 | Select n; language EN → KO | selection, camera, pins and membership unchanged; no read | AC5 R11 |
| E72 | C6.13 | Two tabs of one search; pin in tab 1 | tab 2 unchanged (no shared storage) | AC7 |
| E73 | C6.13 | Two tabs, filters equal vs different | each tab's reads carry its own generations; no cross effect | AC5 R6 |
| E74 | C6.13 | Withhold, then a page response of the old generation | ignored; screen stays withheld | AC5 R9 |
| E75 | C6.13 | Revalidation replay where branch A page 2 fails | A keeps its old membership; A F4; replay envelope fails; F9 does not end | AC5 R10 |
| E76 | C6.13 | Each pair that `offers` does not contain, in each reached state | state unchanged; no effect | AC5 R13, AC15 |
| E77 | C6.13 | Drag n (unpinned); relayout | n moves to its layout position | AC9 |
| E78 | C6.13 | Pin n; relayout; reset positions | n kept by relayout; reset clears the pin and moves n to the layout | AC9 |
| E79 | C6.13 | Pages of A arrive in order 1, 2 vs a fixture that gives the same IDs in one page | equal layout coordinates for both | AC9 |
| E80 | C6.13 | Zoom by wheel at pointer (300, 200), deltaY −100, then +100 | graph point under the pointer unchanged within 1e-9; scale back to the start | AC9 |
| E81 | C6.13 | Pinch from distance 100 to 200 at midpoint (50, 50) | scale ×2, clamped at 4 | AC9 |
| E82 | C6.13 | Fit with reduced motion | camera in one step; no animation frame | AC9 |
| E83 | C6.13 | Keyboard arrow right from n, two candidates at equal distance | focus on the entity with the lower ID | AC10 |
| E84 | C6.13 | 120 visible items in the list | 3 pages of 50, 50, 20; Next not offered on page 3 | AC10 |
| E85 | C6.11 | Parity rows P01–P72 | each present in the new screen in EN and KO or dropped by its row decision; a base item with no row fails the test | AC14 |
| E86 | C6.5 | Old bookmark `/knowledge/graph/<uuid>?entity=<64 hex>&include_synthetic=yes&previous=<64 hex>&max_hops=2` | 303, `Location: /knowledge/graph?search=<uuid>` (no other key) | AC2 |
| E87 | C6.6 | Each PR status path through the screen: `ok`, `empty`, `root_unavailable`, `restart_required`, `stored_state_unreadable` | one display state each with its catalog text; envelope keys read the same way | AC12 |
| E88 | C6.6 | First branch page with no item and a cursor (S17-R3-C4) | branch shows `graph.branch.noItemsMore` and Load more | AC6 |
| E89 | C8.1 | Fixtures | made by the real owners (`KnowledgeGraph.save`, `search`, `page`) over S17 fixture publications; client stubs copy real route output | AC14, AC15 |
| E90 | C8.6 | Each item key the inspector reads | the owner line that writes it (`store.py` `_projection`, `_support`) named in the test | AC8 |
| E91 | C8.3 | Each every-item assertion | also asserts that the set is not empty | AC12 |
| E92 | C8.4 | Each expected value of AC9 and AC10 | a literal in the test and a near-miss control that fails | AC9, AC10 |
| E93 | C6 | Policy page: no governed value in a geometry record after withdrawal | geometry record keys exactly `id`, `x`, `y`, `pinned` | AC5 R3 |
| E94 | C6 | Stored geometry record `{id: n, x, y, pinned, label: "X"}` injected into state | rejected by the record constructor; label never drawn | AC5 R3 |
| E95 | AC1 | File set under `src/smi_review/static/` | equal to the literal set; no third-party file | AC1 |
| E96 | AC1 | Import specifiers of the graph modules | only `./<bundled>.mjs` | AC1 |
| E97 | C6.1, C6.9 (gap 1) | `KnowledgeGraph.save` with a new `request_id`, then the same arguments again, then one argument changed | `{search_id: S, replayed: false}`; `{search_id: S, replayed: true}`; `graph_request_conflict`; one row | AC17 |
| E98 | C5.1, C5.2 (gap 3) | GC1 `captured_from` `2026-10-01T00:00:00` (no zone); `yesterday`; `captured_from` later than `captured_to`; a platform of 101 characters | 400 `invalid_request` reason `invalid_graph_scope` (no zone, `yesterday`, order) or `null` (101 characters); EN and KO text; no row | AC3 |
| E99 | C6.9 (gap 4) | Saved `request_id` X; replay X with `member_limit` 0; replay X with each of `text`, `platforms`, `namespaces`, `kinds`, `captured_from`, `captured_to`, `member_limit` (valid), `entity_limit`, `neighbor_limit`, `include_synthetic` changed (the 10 payload keys) | `member_limit` 0: 400 `invalid_request`, no owner lookup; each changed valid field: 409 `graph_request_conflict`; no row | AC3 |
| E100 | C6.9 (gap 5) | Submit; lose the response; submit again unchanged; edit `text`; submit; double click Search | second send has the same `request_id` (200 `duplicate`); edited send has a new `request_id` (200 `saved`, no 409); double click sends one request | AC3 |
| E101 | C1.7, C3.5 (gap 6) | Form `platforms` `tiktok, ,x`; 11 entries; one entry of 101 characters; blank `captured_from`; blank `member_limit`; `text` of 300 emoji | sends `["tiktok","x"]`; 11 entries and 101 characters: `graph.search.range`, nothing sent; `captured_from` null; `member_limit` 100; 300 emoji sent (300 code points) | AC3 |
| E102 | C6.1, C2.9 (gap 7) | Search saved with `include_synthetic` true over synthetic members; open `?search=`; GR1; seed PR read | GR1 `include_synthetic` true; PR reads carry `synthetic=true` and give 200; a search over non-synthetic members gives false | AC4 |
| E103 | C3.10, C3.7 (gap 8) | GR1 over a row saved by the retired form with a `captured_from` of 300,000 fractional digits; with `captured_to` of 41 characters | 200 `stored_state_unreadable`; no cut echo | AC4, AC13 |
| E104 | C6.13 (gap 9) | Expand A and B; B gives `restart_required`; Load more on A. `filters` while seed page 1 is pending, then seed Load more. Replay with A page 2 failing, then Retry of A | A page 2 applies (A generation unchanged); seed page 1 applies and seed Load more sends the seed cursor with the seed generation; Retry sends A's cursor with A's current generation and applies | AC5 R5 |
| E105 | C6.13 (gap 10) | Expand A (3 hops); expand X from a hop-2 entity m of A; collapse A | m stays visible with its branch root value; X edges show; X stays open | AC5 R1 |
| E106 | C6.13, C2.1 (gap 11) | Entity n with 2 supports in the seed page and 1 support in a branch page (filter `observation=O1`); collapse the branch; reverse arrival order | inspector shows the seed value in every order; after the collapse the seed value | AC5 (value precedence) |
| E107 | C6.13 (gap 12) | Load more of A pending; `filters`; late `restart_required` of the old read with `unavailable_ids` [n], n in the seed; no further read | n removed at once from every membership; no item of the late page added | AC5 R6, R9 |
| E108 | C6.13 (gap 13) | Branch with 3 applied pages; Load more after 900 s; Reload | Reload reads page 1 only; membership equals page 1; Load more offered when page 1 has a cursor | AC5 R14 |
| E109 | C6.12, C6.6 (gap 14) | Replay of seed plus 3 branches, pages with different `checked_at`, `display_valid_until` and frontiers; one page `stored_state_unreadable` | envelope: earliest `checked_at`, earliest `display_valid_until`, `frontier` with one key per page; with the unreadable page: replay fails, F9 does not end | AC5 R10, AC7 |
| E110 | C6.13 (gap 15) | Withhold, then replay; branch B page 2 gives `restart_required` | B ends with F3 and `reload`; the other targets finish; F9 ends when every target has ended | AC5 R10 |
| E111 | C5.2, C6.13 (gap 16) | PR answers 400 `invalid_request` (retry kind `new-human-request`) for a branch; 404 `not_found`; 503 (`same-read`); a lost read | 400 and 404: `reload` offered, no `retry`; 503 and lost: `retry` offered | AC5 R8 |
| E112 | C6.13 (gap 17) | Seed page 1 with a cursor; seed read lost; seed `bound_reached`; empty seed | `loadMore(seed)`; `retry(seed)`; no `loadMore(seed)`; `filters` only (table rows of AC15) | AC5 R13, AC15 |
| E113 | C6.13 (gap 18) | Branch A ended, branch B with a cursor: `loadMore(A)`; A failed, B idle: `retry(B)`; `collapse` with no selection | each changes nothing and has no effect | AC5 R13 |
| E114 | C6.12, C6.13 (gap 19) | Open search A; before GR1 answers, open B; GC1 sent twice and Back before the answer | A's GR1 aborted and its late answer ignored; the late GC1 answer opens nothing | AC5 R6 |
| E115 | C2.4, C6.13 (gap 20) | 1,990 entities and 1,950 relationships held; page with 30 entities and 100 relationships, 60 of them with an endpoint among the 20 cut entities | 10 entities held; relationships with both endpoints held up to 2,000; no edge without both endpoints visible; `bound_reached` | AC5 R12 |
| E116 | C6.12 (gap 21) | Envelope `withheld`; then `filters` | no node, edge, shape or name in canvas, list or inspector; one status text; `filters` not offered and not applied | AC5 R9, AC15 |
| E117 | C6.13 (gap 22) | Focus on node n; policy removes n; collapse of the branch of the focused node; open `?search=A&select=e:<hex of a branch entity>` after reload | focus on `[data-graph-canvas]` with an announcement; deep link: selection kept, placeholder text with no "withdrawn" claim | AC8 |
| E118 | C3.5, C3.9 (gap 23) | `?search=<id>&locale=ko`; `?search=<id>&utm=1`; `?select=e:<hex>`; `?search=<id>&select=e:<a>&select=e:<b>` | KO locale and search open; search opens; no search and no selection; search opens with no selection | AC2 |
| E119 | C6.13 (gap 24) | Select a, select b, Back, Forward; Back while withheld; Back to a selection of a collapsed item | Back selects a with no push; Forward selects b with no push; while withheld the selection changes and the placeholder shows; collapsed item: placeholder | AC2, AC5 |
| E120 | C3.4, C3.5, C6.1 (gap 25) | `GET /knowledge/graph/<UUID upper case>`; `/<32 hex>`; `/{<uuid>}`; `/urn:uuid:<uuid>`; unknown UUID; foreign UUID; `/abc`; `/<uuid>/`; `/<uuid>/x`; `POST /knowledge/graph/<uuid>`; `POST /knowledge/graph` | 303 with the lower-case canonical UUID (first four and unknown and foreign); 404 (`abc`, trailing slash, extra segment, both POSTs); no row; no owner call | AC2 |
| E121 | C6.11 (gap 26) | Base `search_form` and `detail` items against P01–P72 | each base item has a row; dropped items P53, P55–P59 each have their own decision | AC14 |
| E122 | C1.2, C6.11 (gap 27) | Two entities with label `Aster`, one account and one brand | different accessible names and list rows (identity text) | AC8, AC10 |
| E123 | C3.4, C6.11 (gap 28) | `source_reference` `javascript:alert(1)`, `https://u:p@host/`, `ftp://x`, `//host`, `""`, `7`, `https://example.test/p` | link only for `https://example.test/p`; each other value `graph.inspector.sourceUnavailable` | AC8 |
| E124 | C5.1, C5.6, C8.6 (gap 29) | Real catalog entity from `_projection`; entity with a non-observed attribute (`display_name:unknown`); GR1 `producer.kind` `automation`; traversal `direction` `incoming` | identity text from `kind` and `reference_id`; catalog texts for field and state; catalog text of `automation` and `incoming`; no raw code | AC8, AC12 |
| E125 | C2.4 (gap 30) | Empty seed then Fit; one entity then Fit; one entity pinned at (5,000, −3,000) then Fit | camera (0, 0, 1); centred on the entity at scale 1; centred on the pinned entity at scale 1 | AC9 |
| E126 | C3.3, C2.4 (gap 31) | `zoom` at scale 4 with factor 1.25; wheel `deltaY` −1e6 and 1e6; wheel `deltaMode` 1 `deltaY` 3; pinch start distance 0; third pointer; `pointercancel` during drag | scale stays 4, anchor holds within 1e-9; factor 0 and Infinity ignored (camera unchanged), values finite; factor 1.1^(−0.48), scale clamped to 0.1–4 and no zoom opposite to the wheel direction; ignored; ignored; `dragCancel`: entity back at its start position | AC9 |
| E127 | C6.13, C2.6 (gap 32) | Expand A then B vs B then A (same visible set); collapse A; a seed entity with no edge | equal coordinates in both orders; layers from the seed and remaining roots; the seed entity with no edge in layer 0 (it is a source) and an entity that no source reaches in the final layer | AC9 |
| E128 | C6.13 (gap 33) | Pin n, drag n to (100, 50), unpin n, relayout | after drag n pinned at (100, 50); after unpin and relayout n at its layout position | AC5 R3, AC9 |
| E129 | C6.13, C6.11 (gap 34) | List view only: expand A, collapse A, unpin n, Load more, Retry after a failure; select a member of A (not a root) and press `c` | each control reachable on its row; `c`: `graph.notice.notRoot`, nothing changes | AC10 |
| E130 | C3.9, C6.13 (gap 35) | Arrow down with a candidate at dx 100, dy 1; arrow with no candidate; `e` typed in the filter text field; Ctrl+C with focus on a node | no move (angle above 45 degrees); focus stays, no announcement; text typed, no expand; no action | AC10 |
| E131 | C6.13, C2.8 (gap 36) | 120 items of which 40 are relationships; withdrawal of 30 items while on page 3 of 3 | entities first in keyboard order, then relationships by ID; page index clamped to page 2 | AC10 |
| E132 | C6.12 (gap 37) | Lost response; withheld; replay with the same sets every 15 s; replay that adds 2 and removes 1 | announcement of failure and of withheld; no announcement for the unchanged replays; one announcement with +2 and −1 | AC10 |
| E133 | C6.13 (gap 38) | Node n pinned and expanded; relationship with `basis` `derived` | name has the label, identity text, `graph.state.pinned`, `graph.state.expanded`; relationship name has source, predicate, `derived` text and target | AC10 |
| E134 | C3.3, C3.5, C2.7 (gap 39) | `observation` `not-a-uuid`; 11 entries; predicate `likes`; kind `robot`; `max_hops` `05`, `1e3`, blank; GC1 with `neighbor_limit` 5 then Expand with the panel untouched | `graph.filters.range`, no read (first six); blank `max_hops`: no key; untouched panel: `relationship_limit=5`, `node_limit=6` | AC6 |
| E135 | C2.8, C2.4 (gap 40) | Seed 8 pages, 24 branches of 8 pages; focus event; timer during the running replay | 200 PR reads for the focus event; 0 reads for the timer | AC6, AC5 R10 |
| E136 | C5.6 (gap 41) | Colour scan of `review.css` graph rules and the graph modules | only `#E6002A`, `#F4ABAF`, `#3E3A39`, `#FFFFFF` | AC11 |
| E137 | C6.1 (S18-G7) | `KnowledgeGraph.header` for a valid row, an unknown ID, a foreign workspace and a malformed ID | the AC4 value; `graph_search_not_found`; `graph_search_not_found`; `invalid_graph_selection`; no row; no policy read | AC4, AC17 |
| E138 | C6.1 | Existing tests that call `KnowledgeGraph.search`, `read`, `page` (Risk flags list) | pass unchanged | AC17 |

C7 not applicable: S18 starts no external program and no tool launches it.

Parity rows (base render at `5f295a21`; retired views `graph_views.search_form`, `graph_views.detail` and the "Action needs attention" error page of `/knowledge/graph`). "Keep" means the new screen shows the item as the named catalog key in EN and KO.

| Row | Retired item (exact base text or element) | New screen | AC |
|---|---|---|---|
| P01 | H1 "Knowledge graph" (form and detail) and the page title "Knowledge graph" | screen heading and title `nav.graph` | AC14 |
| P02 | Intro sentence 1 "Search permitted published entities, then explicitly traverse bounded relationships and inspect their evidence." | `graph.search.intro` | AC14 |
| P03 | Form error alert "{code}. Check the bounded filters and try again." | catalog text of the GC1 reason plus `graph.search.retry`; inputs kept | AC3, AC14 |
| P04 | Field "Literal entity text or native identity" (default empty) | `graph.search.text` (default empty) | AC14 |
| P05 | "Platforms (comma separated)" (default empty) | `graph.search.platforms` (comma list, AC3 conversion) | AC14 |
| P06 | "Native namespaces (comma separated)" (default empty) | `graph.search.namespaces` | AC14 |
| P07 | "Kinds: account, content, brand, product (comma separated)" (default empty) | `graph.search.kinds` (four check boxes with the kind catalog texts) | AC14 |
| P08 | "Captured from (inclusive timestamp with timezone)" (default empty) | `graph.search.capturedFrom` | AC14 |
| P09 | "Captured before (timestamp with timezone)" (default empty) | `graph.search.capturedTo` | AC14 |
| P10 | "Maximum source members (1–100)" (default 100) | `graph.search.memberLimit` (default 100) | AC14 |
| P11 | "Maximum entity matches (1–100)" (default 50) | `graph.search.entityLimit` (default 50) | AC14 |
| P12 | "Maximum immediate relationships (1–50)" (default 20) | `graph.search.neighborLimit` (default 20) | AC14 |
| P13 | Check box "Include synthetic development inputs" (unchecked) | `graph.search.synthetic` (unchecked) | AC14 |
| P14 | Note sentence 1 "The default budget is 5,000 combined metadata and candidate inspections, with up to 100 source members at the configured cap." | `graph.search.budgetNote` | AC14 |
| P15 | Button "Search entities" | `graph.search.submit` | AC14 |
| P16 | Link "New entity search" | control `newSearch` with `graph.search.new` | AC14 |
| P17 | Detail error alert "{code}. Check traversal bounds and filters." | catalog text of the code plus `graph.filters.retry`; filter inputs kept | AC14 |
| P18 | H2 "Bounded traversal" and intro "This is a current exploration over the original support sample. Graph membership is not an immutable campaign decision." | `graph.filters.title` and `graph.filters.intro` (both sentences) | AC14 |
| P19 | Traversal label "Maximum hops (1–3)" (default from the saved traversal) | `graph.filters.maxHops` (blank sends no key) | AC6, AC14 |
| P20 | Note "Entity filters apply at each step; filtered entities cannot bridge a path. Work bounds count edge inspections after the finite saved-support projection is built." | `graph.filters.note` (both sentences) | AC14 |
| P21 | Button "Apply traversal filters" | `graph.filters.apply` (`filters` event) | AC14 |
| P22 | Link "Back to previous selection" | browser Back over the `select` history entries (AC2) | AC2, AC14 |
| P23 | "Saved {created_at} by {actor_id} ({kind})" | `graph.header.saved` with GR1 `created_at`, `producer.actor_id` and the catalog text of `producer.kind` | AC4, AC14 |
| P24 | "Saved search method: {method_version}", "Traversal method: {…}", "Original selection method: {…}" | `graph.header.method`, `graph.header.traversalMethod`, `graph.header.selectionMethod` with GR1 values | AC4, AC14 |
| P25 | Link "Exact original support selection" → `/knowledge/results/{query_result_id}` (`?include_synthetic=yes` when enabled) | `graph.header.originalSelection`, same href from GR1 | AC4, AC14 |
| P26 | "Traversal coverage and bounds: {json}" | display schema leaves of PR `traversal_coverage` and `bounds` | AC12, AC14 |
| P27 | "Original human filters: {scope}" (base: shown only with no unavailable members) | `graph.header.filters` with GR1 `scope` as labelled values, shown always | AC4, AC14 |
| P28 | Note "Adjacency does not establish identity equivalence. Literal mentions do not establish use or endorsement. Source publication, capture, source-as-of and ingestion dates remain distinct; unknown dates remain unknown." | `graph.note.identity` (all three sentences) | AC14 |
| P29 | "Synthetic development inputs explicitly enabled." | `graph.note.synthetic` when GR1 `include_synthetic` | AC4, AC14 |
| P30 | Status "Traversal truncated at the displayed hop, node, relationship or work bound. This is a partial view." | `graph.branch.more` with the reached bound | AC6, AC14 |
| P31 | H2 "Entity matches" and one list item per match: label link and identity JSON | `graph.list.seed` heading; seed rows with label and identity text (AC10) | AC10, AC14 |
| P32 | Empty "No matching permitted entities in this bounded support selection. This does not establish market absence." | `graph.seed.empty` | AC14 |
| P33 | "Selected entity unavailable under the current support, policy or selection. Dependent labels and relationships are withheld." | `graph.inspector.unavailable` | AC8, AC14 |
| P34 | "Select an entity to inspect immediate relationships." | `graph.inspector.none` | AC14 |
| P35 | Node panel H3 label | entity inspector label | AC8, AC14 |
| P36 | H2 "Immediate relationships" (max hops 1) / "Traversed relationships" | `graph.inspector.relationships` with the hop count | AC8, AC14 |
| P37 | Empty "No permitted relationships match these traversal filters in this bounded selection." | `graph.branch.empty` | AC14 |
| P38 | H2 "Selected entity support" with one source link and support record per support | support list in the entity inspector (AC8) | AC8, AC14 |
| P39 | Intro sentence 2 "Matching handles do not establish a shared Creator." | keep: `graph.search.creatorNote` | AC14 |
| P40 | P14 sentence 2 "Seed ranking is limited to the inspected window." | keep: `graph.search.rankingNote` | AC14 |
| P41 | P14 sentence 3 "Results show actual work, truncation and continuation coverage; this form does not automatically fetch another page." | keep: `graph.search.workNote` (the screen reads a next page only on Load more) | AC14 |
| P42 | P14 sentence 4 "Filters select matches; immediate neighbors retain their own identities and may have other kinds or namespaces." | keep: `graph.search.filterNote` | AC14 |
| P43 | P14 sentence 5 "Empty filters explore only that bounded sample." | keep: `graph.search.emptyNote` | AC14 |
| P44 | Hidden form field `csrf` | the shell CSRF token sent as `X-CSRF-Token` by `api.command` | AC3, AC14 |
| P45 | Hidden form field `request_id` (kept on error) | form request ID rule (AC3, S18-G5) | AC3, AC14 |
| P46 | Traversal label "Maximum nodes including selection (1–100)" | `graph.filters.nodeLimit` (blank: base default) | AC6, AC14 |
| P47 | Traversal label "Maximum relationships (1–50)" | `graph.filters.relationshipLimit` (blank: base default) | AC6, AC14 |
| P48 | Traversal label "Maximum traversal edge inspections (1–5000)" | `graph.filters.workLimit` | AC6, AC14 |
| P49 | Traversal label "Direction: both, incoming, outgoing" | `graph.filters.direction` (three options with catalog texts) | AC6, AC14 |
| P50 | Traversal labels "Neighbor kinds (comma separated)", "Neighbor platforms (comma separated)", "Neighbor native namespaces (comma separated)" | `graph.filters.kinds`, `graph.filters.platforms`, `graph.filters.namespaces` | AC6, AC14 |
| P51 | Traversal labels "Relationship predicates (comma separated)", "Bases: observed, derived, human (comma separated)" | `graph.filters.predicates`, `graph.filters.bases` | AC6, AC14 |
| P52 | Traversal label "Exact source observation IDs for all displayed facts (comma separated)" | `graph.filters.observations` | AC6, AC14 |
| P53 | "Original coverage: {json}" (full query `coverage`) | drop (S18-G26): the original selection link (P25) opens the full coverage | AC14 |
| P54 | "Current graph coverage and bounds" keys `permitted_members`, `unavailable_or_superseded_members`, `unavailable_or_review_interpretations` | display schema leaves of PR `current_coverage` (3 keys) | AC12, AC14 |
| P55 | `current_coverage.source_filtered_members` | drop (S18-G26): PR has no such key; the observation filter shows in the filter panel | AC14 |
| P56 | `current_coverage.matching_entities` | drop (S18-G26): the seed list count and `seed_truncation` replace it | AC14 |
| P57 | `current_coverage.entity_limit_reached` | drop (S18-G26): `graph.branch.more` on the seed replaces it | AC14 |
| P58 | `current_coverage.immediate_relationships` | drop (S18-G26): the relationship count of the inspector replaces it | AC14 |
| P59 | `current_coverage.neighbor_limit_reached` | drop (S18-G26): `traversal_coverage` limit flags replace it | AC14 |
| P60 | "Limitations: {json}" (4 codes) | display schema leaf PR `limitations` (5 codes, catalog texts) | AC12, AC14 |
| P61 | Node panel "Identity: {json}" | identity text with labelled parts (AC8) | AC8, AC14 |
| P62 | Node panel "Label basis: {basis}" | `graph.inspector.labelBasis` with the basis catalog text | AC8, AC14 |
| P63 | Node panel "Assertions: {json}", "Metrics: {json}" | attribute and metric lists of the entity inspector | AC8, AC14 |
| P64 | Node panel "Unknowns: {json}", "Catalog attribution: {json}" | unknown list and catalog attribution of the entity inspector | AC8, AC14 |
| P65 | Edge row: source link, `→ {predicate} ({basis}) →` with `aria-label="directed relationship"`, target link | relationship inspector and list row: source, predicate, basis, target as select links; accessible name of AC10 | AC8, AC10, AC14 |
| P66 | "Relationship {relationship_id} · basis {basis}" | relationship inspector ID and basis | AC8, AC14 |
| P67 | "Provisional interpretation: {json}" | `graph.inspector.interpretation` with the interpretation record | AC8, AC14 |
| P68 | "Human catalog configuration: {json}" | `graph.inspector.catalogRecord` with the catalog record | AC8, AC14 |
| P69 | "Open original source ↗" / "Source link unavailable" | `graph.inspector.source` link / `graph.inspector.sourceUnavailable` (AC8 rule) | AC8, AC14 |
| P70 | "Exact support and dates: {json}" | relationship support with labelled dates (AC8) | AC8, AC14 |
| P71 | H2 "Reached entity details" with one node panel per neighbor | reached entities in the list view; each opens the entity inspector | AC10, AC14 |
| P72 | Error page "Action needs attention", the message of `views.error_message`, the code, and link "Open campaign workspace" | screen error state: `graph.error.title`, the catalog text of the code, `retry` or `reload` (R8), and the shell navigation | AC5, AC14 |

## Interfaces touched

- `src/smi_knowledge/graph/store.py`: new `KnowledgeGraph.save` and `KnowledgeGraph.header`; `search` calls `save` then `read` (same result). `read` and `page` unchanged.
- `src/smi_review/graph_routes.py`: GC1, GR1 (new), PR unchanged.
- `src/smi_review/app.py`: `GET /knowledge/graph` serves the client shell; `GET /knowledge/graph/{id}` gives 303 or 404 (AC2); the legacy POST, detail and error branches removed.
- `src/smi_review/graph_views.py`: removed.
- `src/smi_review/views.py`: graph shell view. `src/smi_review/http.py`: `BUNDLED_ASSETS` gains the four graph modules.
- `src/smi_review/static/client/`: new `graph.mjs`, `graph-state.mjs`, `graph-layout.mjs`, `graph-display.mjs`; `entry.mjs` (mount branch); `workspace.mjs` (`registerInspectorKind`); `catalogs.mjs` (EN and KO keys); `review.css` (graph styles).
- `/api/v1`: 2 new routes. No new API error code. No table.
- Docs: AC18 list; ADR 0025.
- Tests: new `tests/test_graph_screen.py` (GC1, GR1, retirement, 303 route, parity, static file set, ADR, CSP), `tests/test_graph_owner_s18.py` (`save`, `header`, `search` unchanged), `tests/client/graph-state.test.mjs`, `tests/client/graph-state-check.mjs`, `tests/client/graph-layout.test.mjs`, `tests/client/graph.test.mjs`, `tests/client/graph-display.test.mjs`; the existing-test edits listed in Risk flags.

## Out of scope

- A change of `KnowledgeGraph.read`, `KnowledgeGraph.page`, `KnowledgeQueries` or the PR route (S17 known issues stay as recorded, S17-R3-C1 for saved searches included).
- A third-party layout library, a build step or a CDN.
- Saved geometry across page loads (browser storage, server rows).
- Semantic or vector seeds, Creator identity, model or provider calls.
- Executing the S25 browser checklist.
- An offline evidence cache.

## Risk flags

- Migration/DDL: no. The installed-table count stays 97.
- Auth/secrets/credentials/live provider: GC1 is a command under the shared CSRF and origin rules with the server actor. No secret, no live provider.
- Public /api/v1 change: yes — 2 routes, `POST /api/v1/graph/searches` (GC1) and `GET /api/v1/graph/searches/{search_id}` (GR1). No new API error code.
- Owner change: yes — `smi_knowledge.graph` gains the public methods `KnowledgeGraph.save` and `KnowledgeGraph.header` (S18-G1, S18-G7); `search` is rebuilt on `save`. Callers of `search` at the base: `app.py:431` (removed with the form), tests (below). Callers of `read`: `app.py:232`, `app.py:322` (removed), `tools/__init__.py:226` (`graph.read` tool, unchanged). `header` calls `KnowledgeQueries.support_references` with an empty ID tuple; no SQL on query tables.
- tools/check.py, CI, agent config, protected files: `src/smi_knowledge/graph/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md` change (PROTECTED_CHANGE). No new `AGENTS.md`. `tools/check.py`, `tools/check_client.mjs`, `tools/package*.json`, `pyproject.toml` (import contracts I1–I11) and CI do not change.
- Existing tests that pin a count, a route set, visible text, a copied module list or the retired graph views (git grep at `1c5aa8cf`). Existing-test rule (S18-Q9, decided): for the listed test lines (`tests/test_decisions_commands.py:416-417`, `tests/test_graph_pages.py:1202-1218` and `:1416`, `tests/test_graph.py:230-289`, `:483-545`, `:599-650`), change only route calls, the text source and stated counts, keep owner assertions, weaken no assertion, and add one parity test for each retired page that compares every label, heading, field, control and empty state. Any other existing test line needs a new decision. S18-Q10 (decided): the S18-Q9 rule also covers line 289 of `tests/test_graph.py`: change only its route call to the GR1 read in the foreign workspace, and keep the 404 assertion. The lines and their edits:
  - `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` lines 416–417: add an `S18_ROUTES` set of the 2 new routes to the count and the union. Line 419 stays (GC1 and GR1 are not in `S10_ROUTES`).
  - `tests/test_graph_pages.py::test_e39_no_api_command_route_and_the_form_post_is_unchanged` lines 1202–1218: the POST `/api/v1/graph/searches` 404 assertion → GC1 answers 400 `invalid_request` for the body `{"request_id": <uuid>, "expected_head": null, "payload": {}}` (extra body key) and writes no row; the POST on the pages path 404 stays; the form GET and POST 303 lines 1215–1218 → `POST /knowledge/graph` 404 and `GET /knowledge/graph` 200 shell.
  - `tests/test_graph_pages.py::test_gf3_local_review_graph_section_names_the_page_tables_and_cursor_life` (line 1416; anchors at lines 1418–1419): no edit. The rewritten docs section keeps the start text "**Graph** opens `GET /knowledge/graph`" and the end text "`GET /api/v1/graph/searches/{search_id}/pages` is the only" (E43).
  - `tests/test_graph.py::test_local_graph_journey_escapes_filters_neighbors_restarts_and_withholds_denied_support` lines 230–289: page requests → GC1 and PR reads (same values: `author_account`, `observed`, `graph-fixture:v1`, `2026-10-01T00:00:00+00:00`, the escaped `<script>` value as a JSON string, `named-graph-marketer`); page texts → catalog keys in the parity test (P14, P32, P33, P40, P41); forged POST → GC1 400 `invalid_request`; bad CSRF → GC1 403 `csrf_required`; foreign Origin → 403 as at the base; line 289 (S18-Q10): the route call `request(url, path=selection)` in the foreign workspace → GR1 `GET /api/v1/graph/searches/{search_id}` in the foreign workspace; the assertion `== 404` stays (404 `not_found`).
  - `tests/test_graph.py::test_http_multi_hop_filters_back_reopen_errors_and_exact_source_detail` lines 483–545: form and detail → GC1 and PR; `max_hops=99` 422 → PR 400 `invalid_request`; `&actor_id=forged` → PR 400 `invalid_request`; "Back to previous selection" → P22 client test; "Selected entity unavailable" → PR `root_unavailable`.
  - `tests/test_graph.py::test_http_explicit_multi_hop_relationship_basis_and_truncation_survive_navigation` lines 599–630 (the file ends at line 630): page texts (`Traversed relationships`, `basis derived`, `basis human`, `caption-literal-rules-v1`, `Traversal truncated`, the empty text, `Selected entity unavailable`) → PR fields (`basis`, `traversal_coverage.truncated`, `status`) and parity keys (P30, P36, P37, P66).
  - Owner tests that `save` and the rebuilt `search` reach; no change, each must pass: `tests/test_graph.py` lines 30–228 and 292–481 and 549–597 (owner tests; `:369-395` concurrent retry of one `request_id`); `tests/test_graph_pages.py` fixtures that call `search`; `tests/test_s07_r2_fixes.py:89`, `:197`, `:210-214` (exact retry before catalog lookup); `tests/test_source_namespaces.py:96`; `tests/test_automated_interpretation.py:94`; `tests/test_agent_tools.py:257-258` (`graph.read` tool).
  - Docs tests that S18 docs edits reach; no change: `tests/test_graph_pages.py:1248-1258` (texts of the knowledge.md page section, `knowledge_graph_pages` and `knowledge_graph_seed_pages` in the graph AGENTS.md, the pages route text in the API AGENTS.md and local-review.md), `:1261-1267` (data-model and architecture texts), `:1472-1476` (the "Validation order:" line of knowledge.md).
  - No change (checked at `1c5aa8cf`): `tests/test_task_reads_http.py:485-488` (6 `compose_governed` calls: GC1 and GR1 are source-free); `tests/test_graph_pages.py:1186-1199` (no graph code in `ERROR_CODES`, `registry.mjs` unchanged); `tests/test_decisions_reply_budget.py:45-55` and `:74-77` (they read `DecisionWorkspace.routes()` only); `tests/client/decisions.test.mjs:570-590` (graph modules named `[a-z0-9-]+.mjs` in `BUNDLED_ASSETS`); the module lists of `tests/client/workspace-http.mjs:15`, `tasks-http.mjs:21`, `decisions-http.mjs:19`, `http-integration.mjs:11`, `task-coverage.mjs:12` (`workspace.mjs`, `catalogs.mjs`, `i18n.mjs`, `shell.mjs` import no graph module); `tests/client/workspace.test.mjs:71-74` (`readSelection` unchanged); the storage and `innerHTML` source scans (`tasks.test.mjs:728`, `research.test.mjs:691`, `conversations.test.mjs:1108`); `tests/test_h5_static_tools.py:494` (I1–I11); `tests/test_graph_pages.py:1833`, `tests/test_conversation_docs.py:41` (97 tables); `tests/test_client_foundation.py:112`.
- Display codes that need one schema in EN and KO: AC12 list.
- Client state model: `graph-state.mjs` has several event sources (pointer, wheel and pinch, keyboard, popstate, freshness triggers and timer, late pages, language change, policy withdrawal). Its state model (AC5) and the checker of AC15 are part of the first implementation commit, after the ADR of AC1.
- Lane: full.
- Expected product diff: L — about 3,200–4,200 lines of product code (client about 2,600, server about 350) and 3,500–4,500 lines of tests and docs.
