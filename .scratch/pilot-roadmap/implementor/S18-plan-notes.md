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

## Gap merge

Task: merge the plan-gate decisions S18-Q1 to S18-Q9 and the gap decisions S18-G1 to S18-G41 into the contract. Base `1c5aa8cf` (fast-forward from `c1f56ea0`; product code equal to `5f295a21`).

### Inputs read

- Control checkout (read-only): `reviews/S18-contract-gaps.md` (41 gaps, 6 untestable ACs, 26 cards), `reviews/S18-constraints.md`, the DECISION and RULE lines of `answers/S18-ans-gate-decisions.md` and `answers/S18-g1-ans-decisions.md`, the 23 Implementor lessons (20 active) and the edge-case catalog.
- Constraints copy: `.scratch/pilot-roadmap/reviews/S18-constraints.md` arrived in this tree with the fast-forward (commit `1c5aa8cf`). It is byte-identical to the control copy (`diff -q`). No second copy was made.
- Code at the head: `smi_knowledge/graph/store.py` (`search`, `read`, `saved_scope`, `_projection`), `graph/pages.py` (`_decode`, `_result`, stored-value rules), `smi_knowledge/queries/store.py` (`read`, `support_references`, the `synthetic` flag), `queries/scope.py` (time rules), `smi_review/app.py` graph branches, `graph_views.py` (every base text), `graph_routes.py` (PR parser), `decisions/reply.py`, `views.source_link`, `workspace.source_link`, `freshness.mjs` (`refresh` while a read is pending), `api.mjs` retry kinds.

### Lessons applied

- IMPLEM-011: the state model keeps one start event and every end event per fact; new facts and events (popstate, dragCancel, per-target generations, R14 Reload, R15 Filters) come from the constraint text; `offers` gives pairs per target.
- IMPLEM-017: each new rule (R14, R15) has a positive oracle and a mutation; the checker has stated depth and state bounds (AC15).
- IMPLEM-014 and catalog C4.7: git grep of `tests/` for each name, route and text that G1, G7, G25 and the retirement reach. New hits: `tests/test_graph.py:289`, the gf3 anchors at lines 1418–1419, the docs tests at `tests/test_graph_pages.py:1248-1267` and `:1472-1476`, and the owner tests that call `search`.
- IMPLEM-001: `save` is a new step inside a shared owner; every caller of `search` and `read` is listed with its result before and after (Risk flags, E138).
- IMPLEM-004: GR1 scans the bracket depth of the stored scope text before it decodes it, so E51 gives the same result on Python 3.12 and 3.14.
- IMPLEM-015 and IMPLEM-020: each client value read back has a bound with a row one above it (E115, E126, E135); the replay has a read count (200).
- IMPLEM-021 and IMPLEM-023: the source link rule reuses the base rule; GR1 and GC1 use the owner values; the 40-character rule is the one adapter rule beside the owner (E49).
- IMPLEM-022 and catalog C8.5: rows whose oracle changed under a decision were amended (E24, E25, E33, E34, E37, E54, E55, E63, E75, E86).

### Contract changes

1. Definitions: graph owner gains `save` and `header`; identity text; read target; branch root value; visible item includes an open branch root (G10); value precedence (G11); generation per read target (G9); held relationship rule (gap 20); retry kind of a lost read.
2. AC1 (untestable process facts): the ADR has labelled items that a test reads; commit order goes in the report; a CSP equality test.
3. AC2 (Q7, G23, G25): URL keys with `locale`; popstate rule; 303 route matrix with no lookup; 404 for other IDs and for POST.
4. AC3 (G1, G3, G4, G5, gap 6): exact body keys; full check order with body checks first; `save` reports a replay; 409 for any changed field; 3 reasons with `invalid_knowledge_query_scope` mapped to `invalid_graph_scope`; form conversion and request-ID rules.
5. AC4 (G7, G8): `header` owner method; `include_synthetic` from the pinned result; producer key `actor_id` (owner key); depth scan; 40-character stored rule; no cut echo.
6. AC5: event alphabet; F1–F10 end events updated; R1 (G10), R3 (G33, dragCancel), R5 (G9), R6 (G12, G19), R7, R8 (G16), R9 (G21), R10 (G14, G15, gap 40), R12 (gap 20), R13 (pairs per target, gaps 17 and 18), new R14 (G13), new R15 (filters).
7. AC6 (untestable as written): the cursor rule names the three reads that send a cursor; filter panel checks and base default (gap 39); read count per trigger (gap 40).
8. AC7: the replay envelope; `locale` in the URL.
9. AC8 (gaps 22, 27, 28, 29): identity shapes, source link rule, placeholder wording, focus target.
10. AC9 (untestable as written; G30, G32, G33, gap 31): clamped factor, degenerate input, Fit for 0 and 1 entity, layer rule from the seed and every open root, drag of a pinned entity.
11. AC10 (G34 to G37, gaps 27 and 38): key scope and arrow cone; `c` rule; no keyboard menu; list order and clamp; row controls; accessible names; announcement list.
12. AC11 (untestable as written; G41): unreadable line colour and a colour scan.
13. AC12 (gap 29): added code sets and identity leaves.
14. AC13 (untestable as written; G1, G8): exact outcomes for GR1 tamper rows and the GC1 replay.
15. AC14 (G26, Q9): parity rows P01–P72 from every element of the base `search_form`, `detail` and error page; P39–P72 added; P14, P19, P26, P28, P35, P36, P38 split or completed.
16. AC15 (untestable as written): depth and state bounds, relative generations, seed rows and per-target rows in the controls table, withheld row per G21.
17. AC17: `save`, `search` on `save`, `header`; proof by the existing owner tests and new literal tests.
18. AC18: graph AGENTS.md added; the API AGENTS.md sentence; the gf3 anchors kept.
19. Rows: E24, E25, E33, E34, E37, E50, E51, E52, E54 (replaced by the 5,000-character `producer_id` row, G8), E55, E56, E60, E63, E65, E75, E85, E86, E89 amended; E97–E138 added (one or more for each of the 41 gaps that had no row: gaps 1, 3–39, 41 via E34 and E136; gap 2 via E55).
20. Risk flags: owner change flag; S18-Q9 rule text in place (no open marker); test_gf3 needs no edit; `tests/test_graph.py` ends at line 630; line 289 flagged; owner and docs tests that must pass unchanged.

The task text says "7 acceptance criteria that cannot be tested as written"; the gap file lists 6 (AC1, AC6, AC9, AC11, AC13, AC15). The seventh fixed here is AC2, which Q7 made false (404 against 303). AC3 also changed (gap 3, G3).

### Engineering choices made in the merge (no product choice)

- E1. `header` gets `include_synthetic` through the public `KnowledgeQueries.support_references(result_id, (), actor, include_synthetic=False)`: `()` gives false, `synthetic_evidence_excluded` gives true. This keeps the "no SQL on query tables" rule of the graph owner and changes no query owner. Other option: a new `KnowledgeQueries` method that returns the flag (a second owner change and a second protected AGENTS.md).
- E2. A `stored_state_unreadable` page inside a replay fails the replay like an error (G14 names error and withheld pages; an unreadable page has no lease fields).
- E3. `filters` reads page 1 of each open branch under its new branch key (G9 keeps branches through a filter change; R14 uses page 1 too).
- E4. `dragCancel` puts the entity back at its start position; wheel `deltaMode` 1 is 16 px per line and 2 is one viewport height per page.
- E5. "Normalized UUID" of G25 is each spelling that Python `uuid.UUID` accepts (upper case, no hyphens, braces, `urn:uuid:`).
- E6. Focus after removal goes to `[data-graph-canvas]`.
- E7. A body check failure gives reason `null` except the writer rule (`invalid_graph_scope`) and `GraphScope` refusals (`invalid_graph_scope`), so a 101-character platform gives reason `null` (E98).

### Questions

**S18-Q10 — `tests/test_graph.py:289` (existing test line outside the S18-Q9 list).** The journey test that S18-Q9 approves (lines 230–288) ends at line 289: `assert request(url, path=selection)[0] == 404` in a foreign workspace. Under S18-G25 the old detail path answers 303 with no lookup, so this line fails.
- (a) Change only the route call to GR1 `GET /api/v1/graph/searches/{search_id}` in the foreign workspace; the 404 assertion stays (same rule as S18-Q9).
- (b) Change the expected value to 303 with the canonical `Location` (the foreign-workspace check then lives only in the new GR1 tests).
- (c) Delete the line.
- Recommendation: (a). It keeps the foreign-workspace 404 assertion and weakens nothing.

### S18-Q10 decided

Decision (coordinator, under the owner's delegation): option (a). The S18-Q9 rule also covers `tests/test_graph.py:289`: only the route call changes, to GR1 `GET /api/v1/graph/searches/{search_id}` in the foreign workspace, and the 404 assertion stays. Contract changes: the S18-Q9 text in Risk flags names lines 230–289 and S18-Q10; the journey-test bullet names lines 230–289 and the line-289 edit; the separate open line-289 bullet is removed; the Status line names S18-Q1 to S18-Q10. The question S18-Q10 above is closed.

## S18 gatefix

The holdout gate decisions S18-GF1 to S18-GF13 (`reviews/S18-constraints.md`) win over the contract. The contract now holds each of them; this list gives the place.

- S18-GF1: AC5 R10 (a policy page inside a replay replaces the membership of its target with the pages that the replay applied before it), E61. The checker world withdraws n and the root m together, so the branch of m gives `root_unavailable` in a replay.
- S18-GF2: AC5 R12 (each bound that stops an offer shows `graph.notice.clientBound`), the AC15 table row "24 open branches", E20.
- S18-GF3: E34 (a coded field that the owner always writes shows `graph.code.unreadable` for null).
- S18-GF4: the new fact F11 (values shown), F9, R8, R9, the AC15 table, E37, E47, E111, E112, P72.
- S18-GF5: E31, E32. S18-GF6: E124. S18-GF8: AC3 and AC6, E134. S18-GF9: AC3 order. S18-GF10: AC2, E120. S18-GF12: AC3, E100, E114.
- S18-GF7: AC5 R13. S18-GF11: AC5 R6. S18-GF13: AC2 History; the checker alphabet holds a `popstate` with no search.

## S18 gatefix2

- S18-GF15: F4 table of AC15 (end event), AC5 R8 and R10, the controls table (two rows), the AC15 checker bullet, E75.
- S18-GF14: AC9 (the sentence after "existing unpinned positions stay until `relayout`"), E65, E127.
- Reading of S18-GF15: an ok replay ends F4 of every target that it read. A policy page in an ok replay also ends F4; the target keeps F3 and its `reload`. Reason: the F4 cursor is older than the policy page, so a `retry` with it cannot give a current page.

## S18 r1fix (step-back note, IMPLEM-011)

Inputs: reviews/S18-r1/accepted.md (C1 to C8), the Answerer rule S18-R1-C7. Order: contract first, then for each finding a failing
test commit and a fix commit.

C1 class (an event removes or replaces a target while a replay or a page read is open):
- Events that remove or replace a target: `collapse` (removes), `filters` (replaces each branch key), `open`, `close`, `popstate`
  with no search and `popstate` of another search (reset the whole state, the replay included).
- Replay entry states at the event: page 1 pending, a later page pending, done with buffered pages, done failed, done by a policy
  page. Other targets: pending or done.
- Fix: `leaveReplay` deletes the entry, its metas and its failure; `finishReplay` runs at the end of `collapse` and `filters`. The
  failures are a list with their target (`replay.failures`), so a failure leaves with its entry. The IDs that the event removes
  leave `replay.before`, so the replay announcement counts only replay changes (S18-G37).
- An ordinary pending page read of a removed target: `abortTarget` drops it with no abort (S18-GF11); its answer applies only
  removals (R6). No change.

C2 class (pages answered before a policy removal):
- Removal sites: an applied `restart_required` or `root_unavailable` page (`applyPage`, also inside a replay), and the late
  superseded `restart_required` page (`HANDLERS.response`).
- Admission paths: `applyPage` (first, more, retry, reload) through `admit`; `replaceWithReplay` (replay commit of an ok target and
  the GF1 commit of a policy target). Each page keeps the token of its read.
- Fix: `state.barred` `{entities, relationships}` maps a removed ID to the token counter at its removal. Both admission paths drop
  a barred ID from a page whose read token is lower. `open`, `close` and `popstate` with no search clear it (initialState).
- Governed values outside the pages: `rootValue` (removed by `removeIds`; `expand` takes it from `visible`), `info.data` (the
  screen reads only status, cursor, coverage and truncation from it, no item value).

C3 class (key handlers on list rows): Enter, e, c and p already act on rows; the arrows returned early. Rows `e:` move the focus
through `arrowTarget`; rows `r:` have no arrow target (S18-G35).

C4 class (URL keys of the shared workspace on the graph URL): `candidate`, `lineage`, `scope`, `turn`. Fix: the option
`urlSelection: false` of `mountWorkspace` (no graph import); `route()` then opens no URL selection.

C5 class (stored values that GR1 and the graph reads decode): GR1 reads `created_at` (timestamp), `scope` (JSON, checked),
`producer_*`, `query_result_id` (UUID), `include_synthetic`. The page reads decode JSON through `_decode` and give
`stored_state_unreadable`. Fix: `header` selects `created_at` with a finite range guard in SQL.

C6 class (the shared inspector after the search closes): `popstate` with no search and `close`. Fix: `renderInspector` clears a
graph kind that the graph screen showed.

C7: `errorRetry` uses only `retry_kind` (S18-R1-C7).

C8 class (missing keys of `required` codes in records): one engine branch in `createDisplay` `record`. Owner shapes (E90):
`specificity` exists only for products (catalog reference and `interpretation.value`), so it becomes `optionalCode`. Every other
`required` code is written in every shape that the graph shows (only `supported` claims become edges; producers, statuses,
directions and result statement codes are always written).
