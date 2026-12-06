# S17 round 3 — hunter L3 (composition and regression)

Source: pinned HEAD 7f6eba911ffa78dcf6b999001e16687ab8367856 (product paths = a3f8623). Baseline d952b3d.
Two MINOR candidates. No MAJOR or BLOCKER candidate. R2-C1 and R1-C1..C6 check out (see "Probes and checks").

---

## S17-R3-L3-1 — doc-drift (C4.3): KN §Graph still says that the graph projection has a bound of 100 members, but a page projection can hold up to 1,000

- Severity (proposed): **MINOR** (doc drift that misstates behaviour).
- Input: **REAL**. The tree's own passing tests build it with public producers only (E09, E49).
- file:line: `docs/knowledge.md:411` and `docs/knowledge.md:368`. Both are in the touched section KN §Graph, the same section as the new "Branch and seed pages" subsection.
- Expected:
  - Catalog C4.3 says that when a second mode is added, each sentence in a touched section that states an old-mode rule must name its mode or carry the exception.
  - AC11 says that `docs/knowledge.md` KN §Graph must state the installed page behaviour and bounds.
  - AC7 sets `projection_member_limit` to 1–1,000. The branch projection covers the first `seed_pages` ordinals (definition "Branch projection"; AC7 `work` counts edge inspections "after the projection build").
- Actual (two instances; neither names `read` or carries the page exception):
  - `:411`, the work-budget paragraph. This paragraph also describes the page `work` bound, and the page `limitations` repeat `work_limit_excludes_projection_build`. It says: "The work budget counts inspections of traversal edges **after** the existing finite projection … The projection still has the existing bounds of 100 members, 1,000 fields for each member and publication interpretation."
  - `:368`: "The transient projection is finite under the existing bounds of 100 members, 1,000 fields for each member and interpretation publication."
  - A branch page's projection spans every bound seed ordinal and is capped at `projection_member_limit` ≤ 1,000, not 100. The new subsection (`:425`) says so, so the two old sentences now contradict it.
  - Baseline: the same sentences were true at d952b3d because only `read` existed (`git show d952b3d:docs/knowledge.md`, lines 368 and 411). S17 made them stale.
- Reproduction (tests in the tree, passed in the full-suite log `5682 passed`):
  - `tests/test_graph_pages.py:348-351` (E09) asserts `branch['bounds']['projection_members'] == {'limit': 150, 'actual': 150, 'reached': True}`. That is 150 projected members, more than 100.
  - `tests/test_graph_pages.py:943-964` (E49) projects 1,000 members (`GraphPageBounds(projection_member_limit=1000)`; `status == 'ok'`; 11,000 interpretation IDs).
  - `grep -n "existing bounds of 100 members" docs/knowledge.md` → `368:` and `411:`. No sentence names `read` or the page exception.
- Every instance: `docs/knowledge.md:368` and `docs/knowledge.md:411`. Other docs that mention the projection bound are still true: `docs/user-guide.md:1050` ("already bounded") and `src/smi_knowledge/graph/AGENTS.md` ("finite projection/adjacency build").

---

## S17-R3-L3-2 — explicit-input / default composition: a branch page with an omitted `traversal` ignores the saved `GraphScope.neighbor_limit`, and the docs do not state the page default

- Severity (proposed): **MINOR**.
  - Real input. The contract defines `traversal=None` for a branch page only as "None or GraphTraversal", so this is a gap between the installed rule (as documented) and the page, not a broken AC.
  - Through paging the union is not widened. Only each page's size and the reported limits differ from the saved human bound.
- Input: **REAL**. Form `POST /knowledge/graph` field `neighbor_limit` ("Maximum immediate relationships (1–50)", `src/smi_review/graph_views.py:107,121`), or `GraphScope(neighbor_limit=…)`. Then `GET /api/v1/graph/searches/{id}/pages?root=<entity>` with no traversal key.
- file:line: `src/smi_knowledge/graph/pages.py:334`, which is `self.traversal = request['traversal'] or (GraphTraversal() if request['root_id'] else None)`. Compare the installed omitted-traversal rule at `src/smi_knowledge/graph/store.py:390`: `traversal or GraphTraversal(relationship_limit=scope.neighbor_limit, node_limit=scope.neighbor_limit + 1)`.
- Expected:
  - `docs/knowledge.md:387`: "If a caller omits `traversal`, the read keeps the bounded immediate neighborhood of the selected entity and the original `neighbor_limit`."
  - `docs/knowledge.md:368`: "A selected entity returns at most 1–50 direct incident relationships (default 20) …".
  - REVIEW.md lists "explicit user input silently dropped or overridden by derived or default behaviour" as a failure class.
  - The page subsection (`docs/knowledge.md:420-470`) never says what an omitted `traversal` means for a branch page. So the saved, human-chosen `neighbor_limit` is silently replaced by `GraphTraversal()` defaults (`relationship_limit` 50, `node_limit` 51), and no sentence carries this exception (C4.3).
- Actual: with a saved `neighbor_limit=1`, `read(entity_id=B)` returns 1 relationship (truncated). `page(root_id=B)` with no traversal reports `relationships.limit` 50 and returns all 4 incident relationships of B on one page.
- Reproduction. Probe: `OUT/probes-L3b/test_probe_l3_neighbor_limit.py`. It uses F1 through the public producers of `tests/test_graph_pages.py` and creates `search(GraphScope(neighbor_limit=1))`. Command:
  ```
  PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=OUT/probes-L3b/tmp -c pyproject.toml --rootdir . OUT/probes-L3b/test_probe_l3_neighbor_limit.py -q -s
  ```
  Literal output (run review-20261207011502-2954, source_sha 7f6eba9):
  ```
  read traversal {'max_hops': 1, 'node_limit': 2, 'relationship_limit': 1}
  read relationships 1 truncated True neighbor_limit_reached True
  page traversal {'max_hops': 1, 'node_limit': 51, 'relationship_limit': 50}
  page bounds.relationships {'limit': 50, 'actual': 4, 'reached': False} bounds.nodes {'limit': 51, 'actual': 3, 'reached': False}
  page relationships 4 cursor False truncated True
  1 passed, 1 warning in 1.20s
  ```
- Every instance: the only default-traversal site in `pages.py` is line 334. The HTTP route passes `traversal=None` when no traversal key is present (`src/smi_review/graph_routes.py:67`), so every route branch page without traversal keys is affected.
- Fix direction (non-binding): either derive the omitted branch traversal from the saved `neighbor_limit` as `read` does, or state the page default (`GraphTraversal()` defaults, the saved `neighbor_limit` not used) in the page subsection of `docs/knowledge.md` and in `docs/local-review.md`.

---

## Probes and checks run (no candidate)

- **Correction diff `29c0fa3..a3f8623`.**
  - `budgeted` and `_result`: memberships are charged first. The fixed order is `seed_query_results`, `omitted_oversize`, `repeated_entity_ids`, `unavailable_entity_ids`, `unavailable_relationship_ids`. Each list is capped at `min(2000, left)`. All five `list_truncation` keys are on every page kind (seed, branch, `root_unavailable`, restart).
  - `evidence.omitted_oversize` is the full count.
  - Manifest `state` still issues unlisted oversize IDs: seed `page_issued` holds all of `omitted`; branch `seen`/`seen_edges` hold the omitted nodes and edges.
- **Memberships ≤ 149.**
  - The `_walk` page cap is `new_nodes ≤ node_limit−1 ≤ 99` plus `consumed_edges ≤ relationship_limit ≤ 50`. Omitted IDs count toward both.
  - Docs (`knowledge.md:437`) match.
- **Worst response size at every `byte_limit` 4,096..786,432.**
  - Item sum ≤ max(`byte_limit`, first item ≤ `ITEM_CAP`) ≤ 786,432 on both seed (`pages.py:442-450`) and branch (`_walk` 676, 689).
  - ID lists ≤ 2,500 × 67 bytes. A seed pair `[n,"uuid"]` ≤ 52 bytes.
  - The fields that are not budgeted are bounded:
    - `expiries` ≤ displayed observations (≤ 100 per seed ordinal, ≤ 1,000 per branch, about 35 B each);
    - `uncertainty` is the fixed result-level codes (`queries/store.py:117-123`);
    - `traversal` echo ≤ 6 lists × 10 values × ≤ 100 characters.
  - `json_response` uses `ensure_ascii=False`, the same as `item_size`, so the encoding does not expand (`api/contracts.py:217`). No path exceeds 1,048,576 bytes.
- **R1-C1..C6 rechecked.**
  - C1: the order at `run()` 315-349 matches AC1 step 3 → 4 → 5 → 6.
  - C2: `_limits()` and `_limits(seed_pages)` feed `_restarted`.
  - C3: `pages.py:479,486`.
  - C4: `_stored` and `_display` shape checks.
  - C5: superseded by the budget.
  - C6: `git grep` CREATE TABLE gives 92 distinct tables and 92 dictionary rows. The dictionary section headings also sum to 92 (89 in counted sections plus 3 single-table sections).
- **AC10 / C6.1 regression.**
  - `store.py` diff: `read` now calls `saved_scope`, `_usable_support` and `_catalogs`, which are byte-for-byte moves of the baseline logic in the same process-then-display order. `_matches` is identical.
  - `search` is unchanged.
  - `app.py` only appends `graph_page_routes(self.graph)`. There is no pattern clash with the workspace routes (`workspace.py:289-295`), and no test or tool enumerates API routes.
  - No code deletes from `knowledge_graph_searches` or `knowledge_query_results`, so the new FKs block no existing path (`git grep -i "delete from knowledge_"`).
- **Composition order.**
  - The projection cut is applied before the `observation_ids` filter. Contract (definition + AC7, R1-C3) allows this.
  - Seed oversize candidates are not counted as cut (AC2/E52).
  - Seed `entity_limit` precedes the byte stop (`'nodes'` wins).
  - `_walk` filter/hop/node/relationship order equals installed `_traverse`. Its per-page node and relationship stops resume on the same edge.
  - `node_limit == 1` permanently skips new neighbours, the same as installed (seen = {root}).
- **Frontier composition.** `IngestedEvidence.validity` frontier hashes policy text, `retrieval_purged`, synthetic and derivation state. A time-based expiry purges inside the same transaction, so the frontier changes, and a usable-set change changes the pair set. There is no "same frontier, different projection" case on real input. Pairs ≤ 1,000, under the 10,000 validity cap.
- **Stale-prose greps.** `git grep` on "no graph persistence", "add no persistence", "no branch continuation", "134,000", "2,000", "installed tables", "100 members", "future/planned" near graph.
  - The only stale hits are L3-1 above.
  - `traceability.md:112` is KL4.
  - `user-guide.md:1048` ("stores no source values, labels or edges") is still true.
- **DB probe.** One managed run (above). The slot was released at exit (wrapper `probe_locks_released: true`).
