# S18 contract gaps (edge-case review)

Inputs: spec `implementation-roadmap/specs/18-interactive-graph.md` (cited "S18 §"), contract `contracts/S18-contract.md` (cited "AC", "R", "E", "P"), constraints `reviews/S18-constraints.md` (cited "Q"), catalog `harness/edge-case-catalog.md`, and the installed code that the contract names. Read-only review.

Mismatches that a constraint settles and that this file does not list as gaps:

- AC2 and E86 say that `GET /knowledge/graph/{id}` answers 404. Q7 says 303 to `/knowledge/graph?search={id}`. Q7 wins. The gaps about the 303 route are in gap 25.
- AC3 allows 3 GC1 reasons. Gap 3 shows that the installed owner can raise a fourth reason.

Gap numbers 1 to 41. A card in "Questions of intent" has the ID `S18-G<gap number>`.

## Gap table

| Gap | Catalog class or 'new' | Concrete input | Expected output per spec (cite section) | Why reachable (<=15 words) |
|---|---|---|---|---|
| 1. GC1 cannot tell `saved` from `duplicate`: `KnowledgeGraph.search` returns the same `read` dict for a new row and for a replay | C6.9 | GC1 with new `request_id`, then the same body again; two calls behind a barrier (E60) | First `saved`, replay `duplicate`, same `search_id` (AC3, Q2); spec has no flag. See card S18-G1 | Every GC1 call; the owner is unchanged (Out of scope) and has no flag |
| 2. GC1 exact replay over a row with a damaged `scope` (E55): the replay path runs `read`, then `saved_scope`, then the driver decode | C3.7, C6.9 | SQL: `scope` = `{"text": 1}`, a 5,000-digit `member_limit`, extra key; GC1 replay | `duplicate` over damaged state, never 500 or 503 (catalog C6.9 and C3.7; AC13). Owner raises TypeError or ValueError, not `EvidenceError`. See card S18-G1 | A stored row from an older build or SQL edit; replay is a normal retry |
| 3. GC1 owner reasons: `GraphScope` calls `QueryScope` first, which raises `invalid_knowledge_query_scope`. AC3 maps all other codes to 503 | C5.1, C5.2 | `captured_from` `2026-10-01T00:00:00` (no zone), `yesterday`, `captured_from` later than `captured_to`, platform of 101 characters | A named 400 `invalid_request` with a reason and an EN and KO text, as the base alert showed the code (S18 §UI reads, P03). See card S18-G3 | A user types a date without a zone; the base form accepted that input path |
| 4. GC1 order of checks for a known `request_id`: body is checked by the adapter before the owner reads the saved request | C6.9 | Saved `request_id` X; replay X with `member_limit` 0; replay X with each of `platforms`, `kinds`, `captured_to`, `entity_limit`, `neighbor_limit`, `include_synthetic` changed | Catalog C6.9: changed digest gives 409 `graph_request_conflict` also while a later refusal is true. AC3 and E58 test only `text`. See card S18-G4 | A retry after an edit keeps the same ID |
| 5. GC1 form: lifecycle of the client `request_id` is not stated | C6.9 | Submit, lose the response, edit `text`, submit again; double click on Search | Identical retry gives `duplicate`; an edited body must not give a false 409. See card S18-G5 | The base form kept one ID across errors; the new form can lose a response |
| 6. GC1 form input conversion: comma lists, blank date or number, whitespace, text length counted in UTF-16 units | C1.7, C3.5 | `platforms` `tiktok, ,x` and 11 entries; entry of 101 characters; blank `captured_from`; `member_limit` blank; 300 emoji in `text` (valid, 600 UTF-16 units) | Base rule: split on comma, trim, drop empty entries; blank date is null; limits count code points (AC3, P05, P08, P10). The client must not send a value that the owner refuses and must not refuse a valid one | P05 says "one entry per value" only; the base form had these rules |
| 7. GR1 has no owner read, and no stored `include_synthetic`. `knowledge_graph_searches` has no such column; the owner `read` needs the flag and raises `synthetic_evidence_excluded` | C6.1, C2.9 | Search saved with synthetic on over synthetic members; open `?search=`; GR1 then PR with `synthetic=false` | GR1 shows `include_synthetic` (AC4, P29) and PR reads succeed (AC6). PR maps `synthetic_evidence_excluded` to 503. See card S18-G7 | Every synthetic search; docs say the base needed `include_synthetic=yes` again |
| 8. GR1 echo bound: a legacy row made by the retired form can hold a `captured_from` of 300,000 fractional digits; E54 stores `producer_kind` `[]` in a TEXT column with a CHECK | C3.10, C3.7 | Row from the old form with a 300,000-digit `captured_from`; SQL `producer_kind` = `[]` | Echo is bounded or named (catalog C3.10). `[]` cannot be stored, so E54 cannot run. See card S18-G8 | The old form accepted 1 MiB bodies; GR1 echoes `scope` as stored |
| 9. Generation is one counter, but PR binds each cursor to its generation (S17 AC5, E30e). R5 adds 1 on every applied `restart_required`, on `filters` and on a failed replay | C6.13 | Expand A and B; B gives `restart_required`; Load more on A. Also: `filters` while seed page 1 is pending, then seed Load more. Also: replay with A page 2 failing, then Retry (E75) | Load more and Retry of an unaffected branch continue (R8, R7, S18 §Failure and recovery). Today the cursor is refused (400 `invalid_graph_cursor`) and Retry fails again. Seed read is aborted by `filters` and has no filter keys. See card S18-G9 | Any policy change or filter edit with two open branches |
| 10. Collapse of branch A while branch X, rooted at an entity that only A holds, stays open. A root is not an item of its own branch (S17 E01) | C6.13 | Expand A (hops 3); expand X from a hop-2 entity of A; collapse A | R1 keeps shared members; the case of a root held by A only is not stated (S18 §Owners). X edges need the root visible (Visible item). See card S18-G10 | Natural order: expand, go deeper, collapse the first branch |
| 11. Same ID, different governed values: seed page and branch page build different projections (seed: ordinal 0; branch: `seed_pages` ordinals and `projection_member_limit`; the `observation` filter narrows branches only) | C6.13, C2.1 | Entity n with 2 supports in seed page, 1 support in branch page (filter `observation=O1`); collapse the branch | "Merge stable IDs, never labels" (S18 §Owners). Which value the inspector shows after the merge and after a collapse is not stated. See card S18-G11 | Any filter on `observation` plus a seed entity in a branch |
| 12. A late page of a superseded read that is a `restart_required` (removal list) | C6.13 | Load more A pending; `filters`; late `restart_required` with `unavailable_ids` [n], n in the seed; then no further read | R6 discards it. R9 and S18 §Failure and recovery want forbidden values removed at once. n stays visible until the next replay. See card S18-G12 | Slow network plus a filter edit |
| 13. `reload` after `restart_required` or `root_unavailable`: what happens to pages 2..k that the branch held | C6.13 | Branch with 3 applied pages; Load more after 900 s (E19); press Reload | E19 only says `reload` is offered. Result of Reload is not stated (R9, F3). See card S18-G13 | Idle tab longer than the cursor life |
| 14. Replay result for the shared freshness utility: `createFreshness` accepts one envelope (`checked_at`, `display_valid_until`, `frontier`), but the replay reads up to 200 pages | C6.12, C6.6 | Replay of seed plus 3 branches; one page `stored_state_unreadable` (a source-free envelope); pages with different `expiries` | One lease for the screen (AC7; S04 utility). Which envelope fields the replay returns is not stated. See card S18-G14 | Every focus and timer trigger |
| 15. Policy page inside a replay: `restart_required` or `root_unavailable` on replay page k; R5 adds 1 to the generation, so the other replay reads become stale and F9 may never end | C6.13 | Withhold, then replay; branch B page 2 gives `restart_required` | R9 removal, F3, and F9 end rule (R10). The replay end is not defined for this event. See card S18-G15 | Policy change between two pages of one replay |
| 16. `retry` is offered for every error, also for non-retryable ones (`invalid_request` with `new-human-request`, 404 `not_found`) | C5.2, C6.13 | PR answers 400 `invalid_request` (cursor) or 404 for a branch; press Retry | R8: error keeps members and offers `retry`. The same query fails again; no recovery path (S18 §Failure and recovery). See card S18-G16 | Gap 9 and an expired or unknown search |
| 17. The offers table has no seed rows: seed with cursor (Load more), seed failed, seed `restart_required`, seed at bound, seed empty | C6.13 | Seed page 1 gives a cursor; seed read lost; seed `bound_reached`; empty seed (E07) | Table of controls for each reached state (catalog C6.13, AC15; R7 allows seed Load more via S17 seed pages) | Every search with more than 50 matches |
| 18. `offers(state)` returns control names, but Load more, Retry, Reload, Collapse, Expand and Pin act on one target. R13 covers events, not event targets | C6.13 | Branch A ended, branch B has a cursor: `loadMore(A)`; A failed, B idle: `retry(B)`; `collapse` with no selection | `loadMore(A)` and `retry(B)` change nothing (R7, R13). The offer for one target is not defined | Two open branches in different states |
| 19. GR1 and GC1 results have no token. R6 covers PR reads only | C6.12, C6.13 | Open search A; before GR1 answers, open B; or submit GC1 twice, move Back, GC1 answers | Superseded reads are aborted and mismatched late results discarded (S18 §Owners, "Abort superseded reads") for every read, not only PR | A slow GR1 or GC1 and quick navigation |
| 20. R12 bound order: entities and relationships come in two lists; a relationship counts as held but is invisible when its endpoint entity was cut | C2.4, C6.13 | 1,990 entities and 1,950 relationships held; page with 30 entities and 100 relationships | "Applies its items up to the bound in page order" (R12); E21 tests entities only. Held relationship IDs must not exceed 2,000 and no edge may show without both endpoints | Dense branches reach the bound |
| 21. What the canvas, list and inspector show while F9 (withheld) holds. Q1 gives one DOM element and one accessible name per node; a name is a governed value | C6.12, C6.13 | Envelope `content_state` `withheld`; then `filters` (offered, but no read) | R9: no label, attribute, edge, support. Shapes and names of nodes are governed values. Not stated. See card S18-G21 | Every withdrawal or expiry |
| 22. Keyboard focus is on a removed element; deep link to an item that is not loaded | C6.13 | Focus on node n, then policy removes n or its branch collapses; open `?search=A&select=e:<hex of a branch entity>` after reload | Focus effect exists (AC5) but no target. Placeholder wording must not say "withdrawn" for an unexpanded item (R2: "collapsed or withdrawn") | Keyboard user; reload of a bookmark |
| 23. Screen URL rules: `locale` and other shell keys; unknown key with a valid `search`; `select` without `search`; repeated `select` | C3.5, C3.9 | `?search=<id>&locale=ko`; `?search=<id>&utm=1`; `?select=e:<hex>`; `?search=<id>&select=e:<a>&select=e:<b>`; Back during F9 (event not offered) | AC2 says "any other key ... is ignored" and E25 says "no search or no selection". `entry.mjs` reads `locale`. See card S18-G23 | `locale` is a live shell key; bookmarks carry extra keys |
| 24. History: `select` pushes one entry (AC2), but Back and Forward must apply a selection without a new push | C6.13 | Select a, select b, Back, Forward; Back while withheld; Back to a selection of a collapsed item | Back restores previous selection (AC2). A popstate event is not in the event alphabet (AC5) and is not an offered control (R13). See card S18-G23 | Browser Back is the P22 replacement |
| 25. 303 route `GET /knowledge/graph/{id}`: query string, unknown ID, malformed ID, non-canonical spelling, path forms | C3.4, C3.5, C6.1 | `/knowledge/graph/<uuid>?entity=<64 hex>&include_synthetic=yes&previous=<hex>&max_hops=2`; unknown UUID; `abc`; uppercase UUID; 32 hex without hyphens; `{uuid}`; `<uuid>/`; `POST /knowledge/graph/<uuid>` | Q7: 303 to `/knowledge/graph?search={id}`. Q7 does not say what is done with the old query keys (user guide documents `?entity=`), or for an ID that is unknown or not canonical. See card S18-G25 | Old bookmarks and user-guide links exist in every installed database |
| 26. Base items with no parity row, or rows that cover only part of the base item | C6.11 | Compare base `search_form` and `detail` with P01 to P38 | Catalog C6.11: one row per item. Missing: second intro sentence "Matching handles do not establish a shared Creator." (P02 quotes the first); the four sentences of P14 after the budget sentence; "Original coverage" (full `coverage`); `current_coverage` keys `source_filtered_members`, `matching_entities`, `entity_limit_reached`, `immediate_relationships`, `neighbor_limit_reached` (PR has 3 keys); the condition on "Original human filters" (hidden when members are unavailable; P27 shows it always). See card S18-G26 | Parity test passes while base facts are missing |
| 27. Same label, different identity: base match list showed identity beside the label; new names and list rows are not defined | C1.2, C6.11 | Two entities with label `Aster` (E09), one account and one brand | Accessible name and list row let a user tell them apart (Q1; AC10; base `Entity matches`) | Brand catalog nodes often share a label with accounts |
| 28. Source link rule: base `source_link` allows only http or https with a host and no user info | C3.4, C6.11 | `source_reference` `javascript:alert(1)`, `https://u:p@host/`, `ftp://x`, `//host`, `""`, a number | Link only for the base rule; else `graph.inspector.sourceUnavailable` (AC8, P36) | Source references are data from providers |
| 29. Code sets and shapes missing from AC12 and AC8: catalog node identity is `{kind, reference_id}` (no `platform`, `namespace`, `native_id`); entity `basis` (observed, human); `unknowns` strings like `display_name:unknown`; GR1 `producer.kind`; PR `direction`; withheld reasons `restricted`, `withheld`, `expired`, `invalid_metadata`, `unavailable`; attribute `field` names | C5.1, C5.6, C8.6 | Real brand node from `_projection`; node with a non-observed attribute; GR1 `producer.kind` `automation` | Every visible leaf has a catalog text and no raw code (AC12, E48). AC8 lists identity as 4 fixed keys, which a brand node does not have | Every catalog node and every non-observed attribute |
| 30. Fit with 0 or 1 visible entity (zero-size box) | C2.4 | Empty seed then Fit; one entity then Fit; one entity pinned far away | Scale stays in 0.1 to 4 and values stay finite (AC9). Camera for 0 or 1 entity not stated. See card S18-G30 | E07 gives 0 entities; a single match is common |
| 31. Degenerate pointer input: wheel `deltaMode` 1 or 2, `deltaY` 1e6 or -1e6 (1.1 to the power gives 0 or Infinity), zoom at scale 4 or 0.1, pinch with distance 0, a third pointer, `pointercancel` | C3.3, C2.4 | `zoom` at scale 4 with factor 1.25; wheel `deltaY` -1e6; pinch d0 = 0; pointer lost during drag | Scale in 0.1 to 4; x, y, scale finite; anchor invariant holds within 1e-9 for the applied (clamped) factor (AC9, E80, E81). Event ignored when the factor is not finite | Trackpad pinch sends wheel with ctrl; Firefox sends line deltas |
| 32. Relationship layout depends on user history: "layers by hop distance from the root of the first open branch, else from the seed". The seed has no root; entities with no path get no layer | C6.13, C2.6 | Expand A then B vs B then A (E65), same visible set; collapse A so B becomes first; seed entities with no edge | "Same visible ID set and same pins give the same coordinates" (AC9, E79). Layer rule for the seed and for unreachable entities is not stated. See card S18-G32 | Any two branches; any seed entity with no edge |
| 33. Drag of a pinned entity; position after unpin | C6.13 | Pin n, drag n, unpin n, relayout | F6, F7 (R3, E77, E78). Not stated if the drag moves the pin, is refused, or leaves the pin at old coordinates. See card S18-G33 | Pointer user drags what they just pinned |
| 34. List-only and keyboard-only users lack controls: a list row has Select, Expand, Pin; no Collapse, Unpin, Load more, Retry, Reload. "Keyboard menu" (AC9) is not defined; `c` collapses only "the branch of the selected root" | C6.13, C6.11 | List view only: expand A, then collapse A; unpin n; Load more; Retry after failure; select a member of A (not a root) and press `c` | S18-A04 and S18 §UI reads: every pointer affordance has a keyboard or list equal. See card S18-G34 | Required checklist path "list-only traversal, pin" |
| 35. Key handling: arrow direction rule, no entity in that direction, shortcuts `e`, `c`, `p` while focus is in a text field, select or with Ctrl, Meta, Alt; relationship on the canvas by keyboard | C3.9, C6.13 | Arrow down with a candidate at dx 100, dy 1; arrow with no candidate; type `e` in the filter text field; Ctrl+C with focus on a node; relationship selection by keyboard on the canvas | "Next entity in the arrow direction" (AC10). Cone, empty direction, input focus and modifier rules not stated; E83 tests a tie only. See card S18-G35 | Filter fields sit on the same page |
| 36. List order of relationships; list page after the item count falls | C6.13, C2.8 | 120 items where 40 are relationships (E84); withdrawal while on page 3 of 3 | "In the keyboard order" is defined for entities only (AC10). After removal the page index may be past the end. See card S18-G36 | Revalidation changes the list while the user pages |
| 37. Announcements: failure, withheld, `retry`, replay without change, and flood from replay | C6.12 | Lost response; withheld; replay that returns the same sets every 15 s; one page of 50 items | AC10 and S18 §UI reads announce loading, additions, truncation, unavailable selection. Failure and withheld are not listed; a replay with no change must not announce additions. See card S18-G37 | Poll timer runs for the whole life of the tab |
| 38. Item state for assistive technology: pinned, expanded, selected, failed branch, shape and line style are visual | C6.13 | Screen reader on node n that is pinned and expanded; relationship with `basis` derived | "Color is supplemented by shapes, line styles and labels" (S18 §Invariants); AC11 "a status is always text". Names and state attributes of nodes and edges are not stated | Q1 gives each node an accessible name; state is not part of it |
| 39. Filter panel: list and number checks; saved `neighbor_limit` default | C3.3, C3.5, C2.7 | `observation` `not-a-uuid`; 11 entries; predicate `likes`; `kind` `robot`; `max_hops` `05`, `1e3`, blank; GC1 with `neighbor_limit` 5 then Expand with the panel untouched | E13 covers two numbers. PR route refuses `05` (no leading zero) and unknown list values with 400. Base default traversal came from `neighbor_limit` (node 6, relationship 5); PR default is 51 and 50. Panel must refuse before a read (AC6) and keep the base default (AC14) | Filter panel is free text for lists |
| 40. Replay work is not bounded or tested: up to 24 x 8 + 8 = 200 PR reads per trigger, each issuing cursor rows. AC6 says the screen "never follows a cursor without the Load more event", which R10 breaks | C2.8, C2.4 | Seed 8 pages, 24 branches of 8 pages, focus event; timer during a running replay | S18-A03: bounded server work, no unbounded recursive fetch. Contract needs a count of reads per trigger and "no second replay while one runs" as an oracle | Focus and 15 s timer both trigger it |
| 41. Unreadable basis shown as "solid grey" (E34) but AC11 allows four colours only | C5.2, C5.6 | Relationship `basis` `null` or `7` | AC11 palette: `#E6002A`, `#F4ABAF`, `#3E3A39`, `#FFFFFF`. See card S18-G41 | Damaged stored value or a later basis |

## Untestable acceptance criteria (as written)

6 ACs.

1. AC1: "recorded before the first product commit" and "time used (at most 3 working days)" are process facts. A test cannot decide them. Only the ADR text and the file set can be tested.
2. AC6: "never follows a cursor without the Load more event" is false under R10 (replay follows cursors) and under R7. A test can pass one rule only.
3. AC9: "same visible ID set and same pins give the same coordinates" cannot hold with "first open branch" in the relationship layout (gap 32). E65 and E79 cannot both pass.
4. AC11: "colours only from four values" contradicts E34 "solid grey" (gap 41). A style scan fails on E34.
5. AC13: E54 needs a stored `producer_kind` `[]`. The column is TEXT with a CHECK, so SQL cannot store it. E55 needs an owner change (gaps 1 and 2) to pass. A test cannot decide AC13 as written.
6. AC15: "explores all orders of the event alphabet" has no depth bound. Only a stated depth and state bound can be tested. The states, seconds and memory limits are the oracle that exists.

## Questions of intent

Each card: the question, three options, a recommendation, one short rule.

**S18-G1** (gaps 1 and 2). How does GC1 learn `saved` or `duplicate`, and how does a replay avoid the raw owner `read`?
- (a) Small owner change: `search` reports `replayed` and, for a replay, does not call `read`.
- (b) Adapter reads the row first, outside the owner lock.
- (c) GC1 always answers `saved`.
Recommend (a). Rule: the owner decides saved or duplicate, and a replay reads no stored scope.

**S18-G3** (gap 3). What does GC1 return for `invalid_knowledge_query_scope`?
- (a) 400 `invalid_request`, reason `invalid_graph_scope`.
- (b) 400 with its own reason and a fourth EN and KO text.
- (c) 503 as today.
Recommend (a). Rule: every scope refusal at construction is one reason.

**S18-G4** (gap 4). Known `request_id`, changed or invalid body: which answer first?
- (a) Owner lookup first: changed digest gives 409, also when the body is invalid.
- (b) Body checks first: invalid gives 400.
- (c) Both, 409 only when the body is valid.
Recommend (c). Rule: an invalid body never reaches the owner, so 400 comes first; a valid changed body gives 409 for every field.

**S18-G5** (gap 5). When does the form get a new `request_id`?
- (a) New ID when the sent payload differs from the last sent payload or after success.
- (b) New ID on every click.
- (c) One ID for the form life.
Recommend (a). Rule: identical retry keeps the ID; a changed body gets a new ID.

**S18-G7** (gap 7). Where does GR1 get the row and `include_synthetic`?
- (a) New public owner method for the source-free header; flag = the saved result holds synthetic members.
- (b) Store the flag in a new column (schema change).
- (c) Client retries with `synthetic=true` after a refusal.
Recommend (a). Rule: GR1 calls an owner method and the flag is derived, not stored.

**S18-G8** (gap 8). What is the GR1 echo bound for stored text?
- (a) A stored `captured_from` or `captured_to` over 40 characters gives `stored_state_unreadable` (same bound as GC1, Q8).
- (b) Echo cut at 40 with a truncated flag.
- (c) No bound.
Recommend (a). Rule: the server read bound equals the client write bound. Drop E54 (unstorable) and use `producer_id` of 5,000 characters instead if a tamper row is wanted.

**S18-G9** (gap 9). How is the generation counted so a cursor stays valid?
- (a) One generation for each read target (seed, each branch key); only `filters`, `open` and a replay change all; a `restart_required` changes its own target.
- (b) Keep one counter and replay every open target after each change.
- (c) Keep one counter and let Load more fail into `reload`.
Recommend (a). Rule: a policy page of one branch never invalidates the cursors of another branch; `filters` re-reads the seed or keeps its generation (the seed has no filter keys).

**S18-G10** (gap 10). A branch X is rooted at an entity that only branch A holds. A collapses.
- (a) X collapses with A.
- (b) The root of X stays visible while X is open (X holds a reference to its root).
- (c) X stays open and its edges hide.
Recommend (b). Rule: an open branch always keeps its root visible.

**S18-G11** (gap 11). Same ID, different values in two pages.
- (a) The value of the first applied page stays until that page is removed, then the next page.
- (b) The value of the newest applied page.
- (c) Seed value first, then branches in expansion order.
Recommend (c). Rule: one fixed precedence by source, so a collapse never changes order by arrival.

**S18-G12** (gap 12). A superseded `restart_required` page arrives late.
- (a) Ignore all of it.
- (b) Apply its removals (IDs only), never its additions.
- (c) Ignore, then start a replay.
Recommend (b). Rule: a withdrawal is safe to apply late; an addition is not.

**S18-G13** (gap 13). What does Reload do?
- (a) Reads page 1, then replaces the whole branch membership.
- (b) Reads page 1 up to the held page count (like a replay).
- (c) Reads page 1 and merges.
Recommend (a). Rule: Reload is a first-page read; the user loads more by hand (R7).

**S18-G14** (gap 14). Which envelope does a replay give to `createFreshness`?
- (a) One synthetic envelope: earliest `checked_at`, earliest `display_valid_until`, `frontier` map of all page frontiers; any error or withheld page fails it.
- (b) The envelope of the first page only.
- (c) A source-free envelope (GR1 style) and the screen keeps its own lease.
Recommend (a). Rule: the lease is the minimum over all replay pages.

**S18-G15** (gap 15). A policy page arrives inside a replay.
- (a) The replay continues; the branch gets F3; the replay ends when all targets finish.
- (b) The replay stops and a new replay starts at once.
- (c) The replay stops; F9 holds until the next trigger.
Recommend (a). Rule: a policy page ends only its own target, never the replay.

**S18-G16** (gap 16). When is `retry` offered?
- (a) Only when the error retry kind is `same-read`; otherwise `reload`.
- (b) Always.
- (c) Never for 400 and 404.
Recommend (a). Rule: the envelope retry kind decides the control.

**S18-G21** (gap 21). What shows while F9 holds?
- (a) No node, edge or name; one status text; camera controls only.
- (b) Anonymous shapes without names.
- (c) Last shown picture with a banner.
Recommend (a). Rule: shape and name are governed values and go with the labels.

**S18-G23** (gaps 23 and 24). Which URL keys are allowed, and how does Back act?
- (a) Ignore each unknown key alone, keep `locale`, `search` and `select` rules; `select` without `search` is dropped; a popstate applies the URL selection with no push, also while withheld (shows placeholder).
- (b) Any unknown key drops the whole URL state.
- (c) Same as (a) but Back during F9 does nothing.
Recommend (a). Rule: only an invalid or repeated `search` or `select` is dropped, and Back never pushes.

**S18-G25** (gap 25). What does the 303 route do with the old query and with a bad ID?
- (a) Drop every old key; 303 only for a canonical or normalized UUID (lower-case canonical form in `Location`); a malformed ID gives 404; an unknown UUID gives 303 (the screen shows not found).
- (b) Same, but `entity` becomes `select=e:<64 hex>` when valid.
- (c) 303 for every ID.
Recommend (a). Rule: Q7 gives the target; the `Location` never holds text from the request path except a normalized UUID; no lookup, so no existence leak.

**S18-G26** (gap 26). What happens to base items with no P-row?
- (a) Add rows: keep the second intro sentence and the P14 sentences; drop "Original coverage" and the five `current_coverage` keys with a decision row; show the "Original human filters" always (Q3).
- (b) Keep all in the screen from PR leaves.
- (c) Drop all with one decision row.
Recommend (a). Rule: each dropped item has its own row and reason.

**S18-G30** (gap 30). Camera for Fit with 0 or 1 entity.
- (a) 0: default camera (0, 0, scale 1); 1: centre on it at scale 1.
- (b) Both: scale 1 at origin.
- (c) 1: scale 4.
Recommend (a). Rule: a zero-size box never divides.

**S18-G32** (gap 32). Layer rule for the relationship layout.
- (a) Layers by BFS distance from the lowest entity ID of the seed set; unreachable entities go to a last layer; no dependence on branch order.
- (b) Distance from the root of the oldest open branch (keep text), seed otherwise.
- (c) Distance from every open root (minimum).
Recommend (c) with a final layer for unreachable entities. Rule: the layout reads the visible ID set and pins only (AC9 invariant).

**S18-G33** (gap 33). Drag of a pinned entity.
- (a) The drag moves the pin (the entity stays pinned).
- (b) Drag is refused for a pinned entity.
- (c) Drag unpins.
Recommend (a). Rule: a pinned entity keeps its pin and takes the new coordinates.

**S18-G34** (gap 34). Which controls must the list rows and keys give?
- (a) Each row gives every control that `offers` gives for that row target (Collapse, Unpin, Load more, Retry, Reload included); `c` collapses the branch that holds the selection when the root is selected, else it says "not a root" in the live region; the "keyboard menu" is dropped.
- (b) Add a menu key (Shift+F10) menu with the same controls.
- (c) Keep the list as is.
Recommend (a). Rule: list-only users reach every control that pointer users reach.

**S18-G35** (gap 35). Arrow and key rules.
- (a) A candidate is in a direction when the angle is within 45 degrees of the arrow; nearest wins, then lower ID; none: stay and say nothing; keys act only when focus is on the canvas or a list row and no Ctrl, Meta or Alt is down; relationships are selected through the inspector or list.
- (b) Half plane.
- (c) Global keys.
Recommend (a). Rule: typing in a field never triggers a shortcut.

**S18-G36** (gap 36). List order and page index.
- (a) Entities in keyboard order, then relationships by relationship ID; page index clamps to the last page.
- (b) Mixed by ID.
- (c) Page index resets to 1.
Recommend (a). Rule: one fixed order; an empty page is never shown while earlier pages exist.

**S18-G37** (gap 37). Which events announce?
- (a) Add: failure, withheld, retry result, collapse; announce a replay only when it adds or removes items (net counts).
- (b) Keep the AC10 list and add failure only.
- (c) Announce every applied page.
Recommend (a). Rule: no announcement for a result that changes nothing.

**S18-G41** (gap 41). Colour of an unreadable relationship.
- (a) `#3E3A39` line with a text label `graph.code.unreadable`, and shape rule unchanged.
- (b) Add a grey to the palette.
- (c) `#F4ABAF`.
Recommend (a). Rule: only the four palette values; the text carries the status.
