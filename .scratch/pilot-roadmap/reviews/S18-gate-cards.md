# S18 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S18: "Explore the production graph with camera, pins and incremental branches". A marketer uses the approved interactive graph with pointer or keyboard and retains context as branches expand. Deliver pan, pointer-anchored wheel/pinch zoom, Fit, drag, explicit pin/unpin, deterministic relationship/compact layouts, relayout/reset, expand/collapse, filters, inspector and an equivalent paginated list. Keyboard and screen-reader access duplicate pointer actions.

Requirement text:
- "First deliverable: a time-boxed spike that renders fixture branch pages with the candidate library and records the engineering decision. Recommended: a vendored, pinned, licence-recorded library such as Cytoscape.js with its SHA-256 in the repository; a hand-built layout only if the spike fails."
- "Camera/layout actions never change evidence scope or task authority. A collapsed or withdrawn selection has a source-free placeholder. Color is supplemented by shapes, line styles and labels."
- "Loading/failed branch retains still-governed members and offers same-read retry. Policy response removes forbidden values immediately. Out-of-order, cancelled and expired-cursor results cannot repopulate them. No offline evidence cache."
- "Optional local geometry persistence is scoped by search and stores no labels/evidence. Reset has explicit semantics."
- "Use the shared freshness utility. Retire the legacy English-only form routes and views this screen replaces once parity tests pass."
- Facts: no network access in this environment, and the library cache is empty. The earlier graph read ticket decided "no graph command route" (a search is created only by the old form). The client rules forbid browser storage.

## S18-Q1 — Layout library (spec execution mode: the spike decides).
- (a) Hand-built SVG layout and camera in four repository modules. No third-party code, no licence or SHA-256 to pin, no CSP change, no protected tool change. Layouts are deterministic by construction. Camera arithmetic is pure and part of the model checker. Each node is a DOM element with an accessible name. Cost: about 600–900 more client lines for pan, zoom, pinch and drag.
- (b) Cytoscape.js, vendored as one ESM file (MIT licence) with its version and SHA-256 in the repository and a test that hashes the file. The owner must fetch it (no network here). It needs a decision on `tools/check_client.mjs` and the H3 registry scan (protected: exclude a `static/vendor/` path), and a check that it runs under the unchanged CSP. Its canvas renderer is not testable with the DOM shim of `tests/client/dom.mjs`; tests reach only its headless mode.
- (c) Another library (for example a WebGL renderer). The same fetch and tool issues as (b), plus a WebGL dependency.
- Recommendation: (a). The spec allows a hand-built layout when the spike fails. Here the spike cannot fetch a library, and (b) needs two protected tool changes. The contract states (a). If the owner chooses (b), AC1 changes to: file `src/smi_review/static/vendor/cytoscape.esm.min.mjs`, the version, `MIT`, the SHA-256 in `src/smi_review/static/vendor/MANIFEST.json`, served through `BUNDLED_ASSETS`, a Python test that hashes the file against the manifest and a literal, and a test that the file has no network specifier.

## S18-Q2 — Search creation.
- (a) Add GC1 `POST /api/v1/graph/searches` (command, request ID, source-free result `{status, search_id}`). This changes the S17 decision S17-Q1/Q3 "no graph command route" and the S17 test E39.
- (b) Keep the form POST `/knowledge/graph` as the only creation path. Then the legacy form cannot be retired, against the spec ("retire the legacy English-only form routes and views").
- Recommendation: (a).

## S18-Q3 — Saved-search header.
- (a) Add GR1 `GET /api/v1/graph/searches/{search_id}` (source-free header: created time, producer, method versions, query result ID, synthetic flag, saved filters).
- (b) Drop these facts from the new screen and list them as dropped parity rows (P23, P24, P25, P27, P29).
- Recommendation: (a).

## S18-Q4 — How the screen revalidates branches.
- (a) Replay: each freshness trigger reads the seed and each open branch again from the first page up to the number of applied pages, under a new generation. The replay membership replaces the old one at once. Server work per trigger is bounded by the client bounds: at most 25 × 8 = 200 page reads when the seed and 24 branches each hold 8 pages; usually 1–4 reads.
- (b) Seed only: a trigger reads the seed page; branches stay until the user reloads them. A withdrawal inside a branch then stays visible until the user acts. This fails S18-A05.
- (c) A new S17 read that checks a list of issued IDs. This changes the graph owner, which is out of S18 scope.
- Recommendation: (a). If the cost is too high, a lower client bound (for example 12 branches and 4 pages) reduces it.

## S18-Q5 — Client bounds and geometry.
- Bounds: 24 open branches, 8 pages per branch and for the seed, 2,000 held entity IDs and 2,000 held relationship IDs, list page 50, camera scale 0.1–4.
- Geometry: kept only in screen memory. The client AGENTS.md forbids browser storage, and the spec makes persistence optional.
- Recommendation: these values.

## S18-Q6 — Inspector placement.
- (a) Register the two graph kinds into the shared `workspace.mjs` inspector through `registerInspectorKind`; `workspace.mjs` imports no graph module (fact 5).
- (b) A graph-only inspector panel in `graph.mjs`. This is simpler, but the spec says the shared inspector owns the kinds.
- Recommendation: (a).

## S18-Q7 — Retired routes.
- (a) `POST /knowledge/graph` and `GET /knowledge/graph/{id}` answer 404 after parity (the S16-Q13 pattern). `GET /knowledge/graph` serves the new screen.
- (b) `GET /knowledge/graph/{id}` redirects (303) to `/knowledge/graph?search={id}`, which keeps old bookmarks.
- Recommendation: (a). The spec says "removed", and the user guide gets the new URL form.

## S18-Q8 — GC1 timestamp length (S17-R3-C1 known issue).
- (a) GC1 refuses `captured_from` and `captured_to` longer than 40 characters before the owner call. New searches then cannot make the oversized echo. Searches already saved with such values stay as recorded in the S17 known issues.
- (b) No bound in GC1.
- Recommendation: (a).
