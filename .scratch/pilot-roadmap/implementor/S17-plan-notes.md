# S17 plan notes (Implementor)

Ticket: S17, plan gate. Contract: `.scratch/pilot-roadmap/contracts/S17-contract.md`. Baseline: 9e5758b.

## Lessons applied

- IMPLEM-020: every capped owner read is listed below, and rows E08 and E09 put more items than the cap behind it.
- IMPLEM-021: the policy frontier reuses the owner validity reads (S10 ports). The graph does not evaluate policy a second time (row E25).
- IMPLEM-022: F1 expected sets are literals from the fixture table. No helper calls `page` or `read` to make an expected value, except E11, which compares two public operations on purpose.
- IMPLEM-023: `read` and the union of `page` report one state of one graph. Row E11 makes them agree.
- IMPLEM-015: each untrusted boundary has rows. HTTP query (E13–E15), stored JSONB state (E16, E17), stored timestamp (E18).
- IMPLEM-010: `page` validates all arguments before the first statement (AC1, E04), and each refusal writes no row (E27).
- IMPLEM-014: the doc rows E19–E22 list each sentence to change.
- IMPLEM-017: at the handoff, each row and AC clause maps to a test assertion.

## Facts from the code

- `KnowledgeGraph.search` already selects seeds through S07 `KnowledgeQueries.search` (`src/smi_knowledge/graph/store.py:288-295`). It uses one page of at most `member_limit` (≤100) members. The S07 result has `coverage.continuation`, but the graph never uses it. This is the "newest 100 members" gap that the spec names.
- S07 continuation state (`knowledge_query_pages`) holds the publication frontier of the first page. So every continued seed page excludes publications that commit after the search. This gives A02 part 2 without new code.
- `read` reopens support with `queries.read` twice (process and display) and builds the whole projection each call. Traversal bounds begin after that build (graph AGENTS.md).
- `IngestedEvidence.validity` (`src/smi_ingestion/support/reader.py:271`) and `KnowledgeQueries.validity` (`src/smi_knowledge/queries/store.py:216`) already return content-free frontiers over exact IDs, under share locks of the caller transaction. S10 uses them for the inspector.
- There is no graph `/api/v1` route. Production routes are in `src/smi_review/workspace.py:289-295`.
- `_owner_fault` (`src/smi_review/workspace.py:153`) maps every code except `*not_found` and one conflict to 503. A graph input error would become 503 without a change.
- The API error registry (`src/smi_review/api/codes.py`) is closed. A new code there changes the generated client registry.

## Capped owner reads (IMPLEM-020)

| Read | Cap | Row |
|---|---|---|
| S07 `select_page` | `limit` 1–100 members; `scan_bound` 1–10,000 inspections | E03, E08 |
| `IngestedEvidence.validity` | 10,000 pairs | Projection ≤1,000 members, under the cap |
| `KnowledgeQueries.validity` | 10,000 interpretation IDs | Under the cap for ≤1,000 members at the installed claim bound; the implementation must check the count and give `invalid_graph_page` before the call if a projection could exceed it |
| `_projection` | 1,000 fields per member (installed) | Unchanged |
| `GraphTraversal` | nodes 100, relationships 50, work 5,000, hops 3 | E07 |

## Wayfinder decisions

### D1. Cursor token or page manifest

Options:
1. Owner-owned page manifest. The cursor is a random UUID. A row binds every scope item. This matches S07 `knowledge_query_pages`.
2. Signed token (HMAC over the bound scope and the traversal state). It needs no table, but it needs a server secret, key rotation and a size bound on the token. The BFS state (queue and issued IDs) can be up to a few kilobytes, so the token would be large in URLs.

Choice: option 1. Reasons: no secret (no credentials risk flag); the server holds the state, so a client cannot forge state; the S07 pattern and its tests already exist; the spec allows "small owner-owned page manifests with expiry". The cost is a table and rows that accumulate (Q7).

"Authenticated by server": a 122-bit random ID plus a full binding check on the row. A client can only replay a cursor that it received, and only with the same binding.

### D2. Policy frontier: revision port or pinned dependency digest

Options:
1. Monotonic source-policy revision port in ingestion. A counter per workspace that every policy, retention, withdrawal and derivation change increments. It needs changes in every ingestion mutation path, in `SourceDependencies` and in knowledge interpretation withdrawal. The spec allows it "only with its natural ingestion/recent owner".
2. Pinned dependency digest. Compute the frontier each page from the two owner validity reads over the exact branch-projection members, under their share locks.

Choice: option 2. Reasons: the owner reads exist and S10 uses them; no global atomic frontier is made; no ingestion change. Cost: each page runs two validity reads over at most `projection_member_limit` members. The frontier covers all branch-projection members, not only issued IDs. So a change to any member gives `restart_required`, also for a member that the branch never reached. This is conservative. It is the only way to detect a loss that removes a bridge to an issued node.

### D3. Branch membership model

Options:
1. Server-derived branch ID: a digest of search, root, traversal and seed count. The same expansion gives the same ID. A shared node appears in the memberships of each branch that reached it.
2. Client-chosen opaque label, echoed and bound into the cursor. S18 owns the reducer and could choose IDs.

Choice: option 1 (Q4). Reasons: no client string enters the manifest; equal requests give equal IDs, which helps late-page discard in S18. S18 can keep its own map from its labels to server IDs.

Generation: an integer that the client sends and the server echoes and binds. The server does not increment it. S18 increments it on scope change (S18 spec §Owners). A cursor of another generation is rejected (`invalid_graph_cursor`), so a late page of a superseded request cannot continue.

### D4. Per-call work bounds

The spec names scan, member, projection, edge and byte bounds.
- scan: S07 `scan_bound`, for seed ordinals ≥1 only. Ordinal 0 keeps the scan of the original search.
- member: the saved `GraphScope.member_limit` (S07 limit). It is reported; the page does not change it, because the search pinned it.
- projection: new `projection_member_limit`. It bounds how many pinned members one branch page projects. Without it, a long seed chain would make each branch page project an unbounded union.
- edge: the installed `relationship_limit` and `work_limit` of `GraphTraversal`.
- byte: new `byte_limit` over the owner's `nodes` plus `relationships`. The route envelope is outside it. A page always progresses by one item, so a single item larger than the limit cannot stop the chain (E12).

Each bound is reported as `{limit, actual, reached}`. The spec says "do not claim traversal work_limit bounds the existing initial projection build". The page adds the limitation `work_limit_excludes_projection_build`.

## Other design choices

- Seed pages and branch pages are two cursor kinds in one table, with a `kind` column. A seed cursor used for a branch gives `invalid_graph_cursor`.
- A branch binds `seed_pages` at its first page. Later seed pages do not change an open branch. So "support digest" never changes for an open cursor; a changed scope is a binding mismatch, which is a rejection, not a restart.
- `restart_required` carries `unavailable_ids` = issued IDs not in the current projection. The client removes them. "Failed page retains only still-governed prior members": the client keeps the other issued IDs; the server sends no values for them in that response.
- Issued IDs are entity and relationship digests. They are hashes of native identities, not values. The spec forbids graph values and excerpts; S07 already stores owner reference IDs. I record this as a judgment, not a question.
- The result statement fills the ten items with fixed source-free values plus the coverage and freshness that the page already computes. `decision` is a fixed "none" value because a page is an exploration view (graph AGENTS.md).
- Expiry compares in SQL (`expires_at > now()`), so a tampered far date never reaches Python date conversion (E18).
- Seed ordinal pinning runs in one transaction with the S07 search. A retry with the same seed cursor finds the pinned row first (unique source cursor ID) and runs no second S07 call.

## Questions for the product owner

**Q1. How does `restart_required` reach the client?**
- (a) Recommended. A result status in a normal 200 response, with `unavailable_ids` and no cursor. No change to the closed API error registry or the generated client registry.
- (b) A new API error code `restart_required` (409) with the IDs in sanitized metadata. This changes `api/codes.py`, the client registry and the shared error contract.
- (c) Map to the installed 409 `conflict` with a reason field. The IDs travel in error metadata, which the shared error shape does not define.

**Q2. Cursor lifetime.**
- (a) 300 seconds, equal to the largest display age of the S10 freshness contract.
- (b) Recommended. 900 seconds. A person can read a branch for some minutes before expanding it. Policy loss is still caught on every page by the frontier.
- (c) 3,600 seconds.

**Q3. Does S17 add the `/api/v1` page route?**
- (a) Recommended. Yes, GET only. A04 says "via public API", and S18 consumes pages over HTTP. Search creation stays the installed form POST.
- (b) No. S17 delivers the Python `page` only, and A04 runs through the Python public interface. S18 adds the route. This removes the public /api/v1 risk flag.
- (c) Yes, GET plus a POST `/api/v1/graph/searches` command.

**Q4. Who chooses the branch ID?**
- (a) Recommended. The server derives it (contract definition). `branch_id` input is only checked.
- (b) The client chooses an opaque label (1–64 of `[A-Za-z0-9_-]`); the server binds and echoes it.

**Q5. `projection_member_limit` range and default.**
- (a) Keep 1–100, default 100. A branch projects only seed ordinal 0 size. Seed continuation then grows only the entity list, not reachable edges.
- (b) Recommended. 1–1,000, default 500. Branches can cross members of later seed pages. The installed per-member field bound keeps the build finite.
- (c) 1–10,000. Matches the validity read caps, but a page could project 10,000 members per call.

**Q6. Does the installed `read` use continued seed pages?**
- (a) Recommended. No. `read` stays exactly as at the baseline (seed ordinal 0). Only `page` uses continued seeds.
- (b) Yes. `read` projects all pinned seed pages. This changes existing HTML graph results after a client follows seed cursors.

**Q7. Expired page manifests.**
- (a) Recommended. Keep them. No pruning in S17, the same as S07 `knowledge_query_pages`. S41 (projection governance) owns cleanup.
- (b) Delete expired rows of the same search when a new page row is written.
- (c) Add an operator prune command in S17.

## Test plan outline

- `tests/test_graph_pages.py`: F1 and F2 builders that call the real producers (as `tests/test_graph.py` does), public `page` operations, SQL tamper rows on a test schema, and loopback HTTP through `ReviewApp` for AC9.
- All database commands run through `dbtest_lock.sh --managed implementor`.
- Existing `tests/test_graph.py` runs unmodified (E26).

## Plan-gate decisions applied (S17-merge)

Source: `reviews/S17-constraints.md` and the DECISION and RULE lines of `answers/S17-ans-gate-decisions.md`. All seven decisions are the recommended options. The lane stays full (S17-L). Lessons applied in this merge: IMPLEM-017 (each decision has a row with an assertion target), IMPLEM-022 (E40 expects a branch ID that the test computes itself, not one from the implementation).

| Decision | Contract change | Row |
|---|---|---|
| S17-Q1 a | Statuses definition: a status is a normal result value, no API error code. AC9: every status is HTTP 200; `codes.py` and `registry.mjs` do not change. Risk flags: no new API error code. | New E38 (HTTP restart after withdrawal) |
| S17-Q2 b | Cursor lifetime definition states 900 seconds as a plain rule. | Changed E35: `expires_at − created_at` is exactly 900 seconds, plus the boundary checks |
| S17-Q3 a | AC9: exactly one new read-only GET route; search creation stays the form POST `/knowledge/graph`; no `/api/v1` graph command. Risk flags name the route. | New E39 (POST to `/api/v1` graph paths is 404; form POST unchanged) |
| S17-Q4 a | Branch ID definition: the server derives it; the client never chooses it; the server only checks a sent value. | New E40 (omitted, correct and wrong `branch_id`) |
| S17-Q5 b | AC7 range states 1–1,000 with default 500. | Changed E04 (adds `projection_member_limit=0`); E05 (default 500) and E09 (limit 150) unchanged |
| S17-Q6 a | AC10: `read` projects seed ordinal 0 only, also after later ordinals are pinned; only `page` uses continued seeds. | New E41 (F2 `read` after three seed ordinals) |
| S17-Q7 a | Out of scope: no pruning or deletion; expired rows stay. | New E42 (expired rows survive later page writes) |

Statements that stay open to interpretation:
- S17-Q3 says "one read-only GET route for branch pages". The contract route also serves seed pages (`root` omitted), because AC2 seed continuation needs a public path and the rule allows one route only. If seed pages must not go through this route, AC9 and E08 change.
- S17-Q4 says the server derives the branch ID "from the search and the seed". The contract derives it from search ID, root ID, traversal digest and seed-page count. This includes the search and both meanings of "seed" (the root entity and the seed pages).
- S17-Q1 names a policy change. The contract also returns `restart_required` for an expired cursor, as S17 §Failure and recovery requires.

`reviews/S17-constraints.md`: the fast-forward to `coord/pilot-roadmap` (cffc7d4) already put a copy in this tree. It is byte-identical to the control checkout, so the commit has no change for that file.

## Round-0 gaps and decisions applied (S17-r0-merge)

Sources: `reviews/S17-contract-gaps.md`, the DECISION and RULE lines of `answers/S17-r0-ans-decisions.md`, `reviews/S17-constraints.md` and the option texts in `reviews/S17-r0-cards.md`. Lessons applied: IMPLEM-017 (each gap has a row), IMPLEM-020 (validity ports capped at 10,000: G05 batching, seed and branch dependency sets bounded at 100 and 1,000 pairs), IMPLEM-022 (E49, E58 and E59 expect values from direct owner calls or independent `sha256`, never from `page`), IMPLEM-023 (the item cap and byte rule are one rule for Python and HTTP).

### Verification of G03 and G06 against the installed code

- G06: `_projection` (`src/smi_knowledge/graph/store.py:240-245`) makes one `catalog_brand` edge per product claim, ID `sha256([claim_id, "catalog_brand"])`. A read-only in-memory run of the installed `_projection` and `_traverse` on an F1-shaped input (no database; script in the session scratchpad) gave: 7 entities, 9 relationships, 2 `catalog_brand` edges; the three-hop A1 branch has 8 relationships and 5 entities with `hop_limit_reached: true`; the author-only filter gives 2 and 2. This agrees with the gap table.
- G03: `read` (`store.py:322-324`) projects only `knowledge_graph_searches.query_result_id`, that is seed ordinal 0. A branch that binds two ordinals can reach members that `read` never projects. This agrees with the gap table.

### How each item was applied

| Item | Contract change | Rows |
|---|---|---|
| G01 (a) | New definition "saved scan bound". `GraphPageBounds.scan_bound` defaults to `None`; a different value is refused with `invalid_graph_page` at AC1 step 4. `bounds.scan.limit` is the saved value. AC9 states the HTTP result. | New E43; E04 adds `scan_bound=10001`; combination with expiry E44 |
| G02 (a) | AC2 seed selection: candidates sorted, oversize items out, then `entity_limit` and the byte rule; `seed_truncation` count and flag; cut IDs become issued IDs and no later page returns them; `repeated_entity_ids` lists them. | New E45 (entity cap), E46 (byte cap); combination with G07 E52 |
| G03 (oracle) | AC3 oracle is now over the literal sets of the branch projection. Equality with `read` holds only when `seed_pages` is 1 and `read` is not truncated. | E11 restricted to `seed_pages` 1; new E58 |
| G04 (a) | Definitions: empty dependency set gives the fixed frontier `"none"` with no validity read. AC6: empty seed page gives status `empty`; empty branch projection gives `root_unavailable`. | New E47, E48; combination with G05 E50 |
| G05 (a) | Policy frontier definition: interpretation IDs sorted, batches of 10,000, one call per batch, `f2` = `sha256` of the ordered batch frontiers. | New E49; E50 |
| G06 (oracle) | F1 lists 9 relationships with P–B(O1) and P–B(O2). F1 publishes explicit interpretation IDs. | E01, E02, E07, E11 changed (E12 refers to E02); new E59 |
| G07 (a) | Item and item-cap definitions (786,432 bytes). `byte_limit` range is now 4,096–786,432, so the page plus the envelope stays at or below 1,048,576 bytes. Oversize items go to `omitted_oversize` and count as issued IDs; edges can point to them. | New E51; E04 adds `byte_limit=786433`; E52 |
| G08 (a) | Definition of the stored JSON on the page path (five query and graph fields plus the manifest `state`). AC6: an undecodable value fails the whole page closed with `stored_state_unreadable`, no stored value, no row. | New E53–E57; E16 now expects `stored_state_unreadable`; E17 stays the decodable control (`invalid_graph_cursor`) |
| AC1 | Structural rules separated from lookup-dependent rules; the eight-step order fixed; the branch-ID check uses the cursor's `seed_pages` or the current pinned count. | E44 tests the order across steps 4 and 8 |
| AC2 with E32 | New `selection_digest` (ordinal 0 query result, publication frontier, scope digest) stays the same on every page. `support_digest` now covers only the ordinals that a page uses. | E32 changed |
| AC6 | Dependency set defined for each page kind: seed page = usable members of ordinal n; branch page = branch projection members; with empty and batch cases. | E47–E50 |
| AC7 | `bounds.members` for a branch: limit = `member_limit` × `seed_pages`, actual = pinned members of the bound ordinals, reached = the last bound ordinal has an S07 continuation. Byte rule with oversize items. | E09 changed; E46, E51, E52 |

My choices in this merge (not set by a decision):
- The item cap is 786,432 bytes and the `byte_limit` maximum dropped from 1,048,576 to 786,432. This keeps 262,144 bytes for the envelope and ID lists, so G07 holds for every page.
- A seed cursor compares only the dependency set of the ordinal that issued it. Earlier ordinals are not checked again by a seed cursor; their loss shows on the next page of their own chain position or on a new page. This keeps each seed call at ≤100 pairs.
- `knowledge_query_results.unknowns` is added to the G08 field list because the same reader decodes it (catalog C3.7: every loader on the path).
- The manifest `state` uses the G08 status when it cannot be decoded, and `invalid_graph_cursor` when it decodes to the wrong shape.
- Risk flags are unchanged. Only the diff-size estimate grows.

Open: the surface form of `stored_state_unreadable` (see the S17-r0-merge QUESTION).
- S17-G08b (S17-r0-merge answer): AC6 and AC9 now state the rule: `stored_state_unreadable` is a normal result with exactly `search_id`, `workspace_id`, `status` and `checked_at`, HTTP 200 with `content_state` `source_free`, and no API code change; E16, E53 to E57, E20 and E23 follow it, and the other choices of this section stay.
- S17-E12 and S17-E16 (round 0c, both option a): E12 second input now uses root A1, so C1 with the 5,000-character caption is returned at hop 1; the input {"queue": [[1e400, 1]]} moved from E16 to E17 (invalid_graph_cursor). The contract has 11 ACs and 59 rows.
- E12 wording correction: the second input page holds only node C1 (the byte rule takes items one by one, a new endpoint node before its relationship), because F1 node+relationship pairs are 4,115 and 4,727 bytes and E12 first input needs every page at or below 4,096 bytes. AC7 byte-rule sentence states the order.
- GF4 (2026-12-03): row E33 amended after S17-E12; the new branch page has status `ok`, lists the other author relationship with its content node, and has no `"alpha-handle"` oracle. The class check found no other row that shows the root as an item.
