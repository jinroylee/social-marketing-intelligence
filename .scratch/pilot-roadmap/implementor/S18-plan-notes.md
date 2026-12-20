# S18 plan notes (Implementor)

Goal: write the S18 contract for the production graph client. The contract is `contracts/S18-contract.md`. These notes hold the reasoning, the options and the questions for the product owner. Checked at `5f295a21`.

## Inputs read

- Spec `implementation-roadmap/specs/18-interactive-graph.md`; S17 contract; S16 contract, known issues and retro notes; S17 known issues; the edge-case catalog and the 20 active Implementor lessons (control checkout); `POPOSAL.md:89-99`; traceability rows FR-G01, FR-G02, OFR-G01, PROP-07, PROP-15, UD-03, UD-06, UD-07.
- Code: `graph_views.py`, `app.py` graph routes, `graph_routes.py`, `smi_knowledge/graph/store.py` (`GraphScope`, `search`), `pages.py` result keys, `api/router.py`, `api/contracts.py`, `server.py` (CSP, body bound), `http.py` `BUNDLED_ASSETS`, the client registration (`entry.mjs`, `shell.mjs`, `freshness.mjs`, `workspace.mjs`), `tools/check.py` Node stage, `tools/check_client.mjs`, `tools/package.json`.
- Two read-only search agents made the inventory of the legacy page texts and of the existing tests that pin S18 changes. I checked the key lines myself (route set lines, `test_e39`, `test_gf3`, the module lists, CSRF and body-size rules).

## Lessons applied

- IMPLEM-011: the state model (AC5) names each fact with its start and every end event, from the spec text. The rules R1–R13 are the checker oracles. `offers(state)` is the single rule for controls, with a per-state table.
- IMPLEM-017: every user action is in the default checker alphabet; one mutation per rule; a cost report with a default profile of at most 5 minutes and a deep profile.
- IMPLEM-014 and catalog C4.7: the existing-test pins are listed in Risk flags before the plan gate, in one owner question (S18-Q9).
- IMPLEM-015: each client-chosen value has an upper bound (client bounds, list page, camera scale) with a row one above it (E20, E21, E13).
- IMPLEM-020: PR caps (2,000 ID lists, byte limit) are read from S17; E18 uses the worst page.
- IMPLEM-022 and C8: fixtures come from the real owners; stub keys copy real route output (E89, E90).
- IMPLEM-023: GR1 and GC1 take the saved search from one owner read; no copy of a scope rule in the adapter (E49).
- IMPLEM-004: E51 has a depth control that must give equal results on Python 3.12 and 3.14.
- IMPLEM-007: the S25 checklist outcomes are proved with the real client modules (AC16).

## Facts that shaped the contract

1. No `/api/v1` route creates a graph search. Only the legacy form POST `/knowledge/graph` does (S17 AC9; `tests/test_graph_pages.py:1202` pins the 404 of `POST /api/v1/graph/searches`). The new screen cannot replace the form without a JSON command. The owner `KnowledgeGraph.search` already takes `request_id`, holds an advisory lock and refuses a changed digest with `graph_request_conflict`.
2. The detail page shows saved-search facts (created time, producer, method versions, the original selection link, the saved filters) that no PR page returns. Parity needs a source-free header read, or a decision to drop these facts.
3. `tools/check_client.mjs` scans every `.mjs`, `.js` and `.py` file under `src/smi_review` and fails on a non-literal `t(`, a `.t` property not followed by `(`, or `['t']`. A minified library almost certainly fails this scan. `tests/h3_registry_scan.py` parses every top-level `static/client/*.mjs` with Acorn and fails on API code literals. Both tools are protected. The page CSP is `style-src 'self'; script-src 'self'`. A library that writes inline `<style>` elements needs a CSP change. (Inferred from the policy text; not measured with a library.)
4. No network fetch is possible in this task: the npm cache holds only registry metadata of `cytoscape-fcose` and `cytoscape-cose-bilkent`, not a Cytoscape tarball. `tools/package.json` locks only `acorn` 8.15.0 for tools. I fetched nothing.
5. Five client test helpers copy fixed module lists (`workspace-http.mjs:15`, `tasks-http.mjs:21`, `decisions-http.mjs:19`, `http-integration.mjs:11`, `task-coverage.mjs:12`). A new import in `workspace.mjs`, `catalogs.mjs`, `i18n.mjs` or `shell.mjs` breaks them. So the inspector kinds register from the graph module into `workspace.mjs` (AC8), not the reverse.
6. S17 does not expose `branch_id` on HTTP; the response returns it. The client keys branches by `(search_id, root_id, filter_digest)` and reads `memberships[branch_id]` from the response.
7. A PR page with no cursor cannot report a later withdrawal: `restart_required` needs a cursor. Revalidation of a branch whose last page has no cursor must read again. This is the reason for the replay rule R10 (S18-Q4).

## Questions for the product owner

**S18-Q1 — Layout library (spec execution mode: the spike decides).**
- (a) Hand-built SVG layout and camera in four repository modules. No third-party code, no licence or SHA-256 to pin, no CSP change, no protected tool change. Layouts are deterministic by construction. Camera arithmetic is pure and part of the model checker. Each node is a DOM element with an accessible name. Cost: about 600–900 more client lines for pan, zoom, pinch and drag.
- (b) Cytoscape.js, vendored as one ESM file (MIT licence) with its version and SHA-256 in the repository and a test that hashes the file. The owner must fetch it (no network here). It needs a decision on `tools/check_client.mjs` and the H3 registry scan (protected: exclude a `static/vendor/` path), and a check that it runs under the unchanged CSP. Its canvas renderer is not testable with the DOM shim of `tests/client/dom.mjs`; tests reach only its headless mode.
- (c) Another library (for example a WebGL renderer). The same fetch and tool issues as (b), plus a WebGL dependency.
- Recommendation: (a). The spec allows a hand-built layout when the spike fails. Here the spike cannot fetch a library, and (b) needs two protected tool changes. The contract states (a). If the owner chooses (b), AC1 changes to: file `src/smi_review/static/vendor/cytoscape.esm.min.mjs`, the version, `MIT`, the SHA-256 in `src/smi_review/static/vendor/MANIFEST.json`, served through `BUNDLED_ASSETS`, a Python test that hashes the file against the manifest and a literal, and a test that the file has no network specifier.

**S18-Q2 — Search creation.**
- (a) Add GC1 `POST /api/v1/graph/searches` (command, request ID, source-free result `{status, search_id}`). This changes the S17 decision S17-Q1/Q3 "no graph command route" and the S17 test E39.
- (b) Keep the form POST `/knowledge/graph` as the only creation path. Then the legacy form cannot be retired, against the spec ("retire the legacy English-only form routes and views").
- Recommendation: (a).

**S18-Q3 — Saved-search header.**
- (a) Add GR1 `GET /api/v1/graph/searches/{search_id}` (source-free header: created time, producer, method versions, query result ID, synthetic flag, saved filters).
- (b) Drop these facts from the new screen and list them as dropped parity rows (P23, P24, P25, P27, P29).
- Recommendation: (a).

**S18-Q4 — How the screen revalidates branches.**
- (a) Replay: each freshness trigger reads the seed and each open branch again from the first page up to the number of applied pages, under a new generation. The replay membership replaces the old one at once. Server work per trigger is bounded by the client bounds: at most 25 × 8 = 200 page reads when the seed and 24 branches each hold 8 pages; usually 1–4 reads.
- (b) Seed only: a trigger reads the seed page; branches stay until the user reloads them. A withdrawal inside a branch then stays visible until the user acts. This fails S18-A05.
- (c) A new S17 read that checks a list of issued IDs. This changes the graph owner, which is out of S18 scope.
- Recommendation: (a). If the cost is too high, a lower client bound (for example 12 branches and 4 pages) reduces it.

**S18-Q5 — Client bounds and geometry.**
- Bounds: 24 open branches, 8 pages per branch and for the seed, 2,000 held entity IDs and 2,000 held relationship IDs, list page 50, camera scale 0.1–4.
- Geometry: kept only in screen memory. The client AGENTS.md forbids browser storage, and the spec makes persistence optional.
- Recommendation: these values.

**S18-Q6 — Inspector placement.**
- (a) Register the two graph kinds into the shared `workspace.mjs` inspector through `registerInspectorKind`; `workspace.mjs` imports no graph module (fact 5).
- (b) A graph-only inspector panel in `graph.mjs`. This is simpler, but the spec says the shared inspector owns the kinds.
- Recommendation: (a).

**S18-Q7 — Retired routes.**
- (a) `POST /knowledge/graph` and `GET /knowledge/graph/{id}` answer 404 after parity (the S16-Q13 pattern). `GET /knowledge/graph` serves the new screen.
- (b) `GET /knowledge/graph/{id}` redirects (303) to `/knowledge/graph?search={id}`, which keeps old bookmarks.
- Recommendation: (a). The spec says "removed", and the user guide gets the new URL form.

**S18-Q8 — GC1 timestamp length (S17-R3-C1 known issue).**
- (a) GC1 refuses `captured_from` and `captured_to` longer than 40 characters before the owner call. New searches then cannot make the oversized echo. Searches already saved with such values stay as recorded in the S17 known issues.
- (b) No bound in GC1.
- Recommendation: (a).

**S18-Q9 — Existing tests (one question for all lines; the Risk flags list is complete at `5f295a21`).**
- Rule as in S16-Q10: for the listed lines, change only route calls, the text source and stated counts; keep owner assertions; weaken no assertion; the parity tests P01–P38 compare every label, heading, field, control and empty state of the base render.
- Lines: `tests/test_decisions_commands.py:416-417`; `tests/test_graph_pages.py:1202-1218` and `:1416`; `tests/test_graph.py:230-288`, `:483-545`, `:599-650`.
- Recommendation: approve this rule for these lines.

## Design notes (not contract text)

- The model checker uses the S16 method: BFS with subsumption, `CONTROLS`, `offerRule` from the rule text, and one mutation per rule. Expected state count: well below the S16 form checker, because the model has two roots and one Load more each. The cost report decides the default profile.
- Layouts: the relationship layout places layer k at y = 120·k, with entities in a layer at x = 160·i in entity-ID order, centred. The compact layout is a grid with ⌈√n⌉ columns at 120 px spacing. Both are pure functions of the visible ID set, the root order and the pins (E79).
- The S25 checklist is a document; AC16 proves each expected outcome with the real modules. The optional 30-minute human look is not a gate.
- Lane: full (public API change, legacy route retirement, protected AGENTS.md, size L).
