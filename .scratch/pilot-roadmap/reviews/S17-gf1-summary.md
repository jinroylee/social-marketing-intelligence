# S17 gate fix 1 summary

Start `0a18cde` (fast-forward of `coord/pilot-roadmap`). Code head `50e506211a6d` on integration/pilot-roadmap.

## Files

Product code:
- `src/smi_knowledge/graph/pages.py`:
  - `_ids` accepts only strictly ascending lists;
  - `_valid_state` takes `pinned`, `root_id` and `max_hops` and applies the static state bounds;
  - new `_fits_projection` and `_adjacency`;
  - `_walk` takes the adjacency;
  - `_seed` checks `page_issued` against the issuing ordinal's matches;
  - the pinned ordinals are read before the cursor lookup;
  - the later `seed_pages` and `ordinal` range checks moved into `_valid_state`.

Documentation:
- `docs/knowledge.md`: new "State bounds" paragraph in "Branch and seed pages".
- `docs/local-review.md`: the graph section names `knowledge_graph_pages`, `knowledge_graph_seed_pages` and the 900-second cursor life, and links to `knowledge.md#branch-and-seed-pages`.
- `src/smi_knowledge/graph/AGENTS.md`: the invariant list refers to the state bounds (protected path).
- `src/smi_review/api/AGENTS.md`: names each owner code in place of `invalid_graph_*` (protected path).

Contract (`.scratch`): row E33 amended; one plan-notes line.

Tests (new tests at the end of `tests/test_graph_pages.py`; no existing test changed):
- GF1: `test_gf1_issued_branch_state_has_the_expected_shape`, `test_gf1_branch_state_above_its_bound_is_an_invalid_cursor` (16 cases), `test_gf1_branch_seed_pages_above_the_pinned_ordinals_is_an_invalid_cursor`, `test_gf1_seed_state_above_its_bound_is_an_invalid_cursor` (7 cases), `test_gf1_seed_ordinal_past_the_pinned_ordinals_is_an_invalid_cursor`, `test_gf1_seed_issued_ids_of_earlier_ordinals_never_reach_the_result`.
- GF2: `test_gf2_api_agents_names_each_graph_page_code`, `test_gf2_no_ac11_doc_names_graph_codes_by_a_wildcard` (6 files).
- GF3: `test_gf3_local_review_graph_section_names_the_page_tables_and_cursor_life`.
- GF4: `test_gf4_e33_new_branch_after_withdrawal_keeps_the_root_usable`.

## Behaviour

- A stored page `state` gives `invalid_graph_cursor`, with no row written, when any of these hold.
  - Before expiry and frontier:
    - seed `ordinal` is outside 0 to pinned ordinals − 1;
    - branch `seed_pages` is outside 1 to pinned ordinals;
    - a queue depth is outside 0 to `max_hops`;
    - queue depths go down or span more than 1;
    - queue entities repeat or are not in `seen`;
    - the root is not in `seen`;
    - `page_issued` is not in `issued`;
    - a list is not strictly ascending.
  - When the page continues:
    - branch `position` is not less than the queue head's relationship count;
    - `seen` is not in the projection entities;
    - `seen_edges` is not in the projection's traversal relationships;
    - seed `page_issued` is not in the issuing ordinal's matches.
- Restart answers and the seed `issued` list have the static bounds only.
- No change to statuses, codes, the route, the schema or the API registry.

## Checks

- `tools/check.py --static`: exit 0 (base `HEAD~1`).
- Recorder (`--base d952b3da… --label S17-gf1`): exit 1, CHECK_FAILED, with two PROTECTED_CHANGE diagnostics. Record `harness/check-records/50e506211a6d-1796265659472634000-026c1b27cfd841dda51cbca3f07440b4.json`.
- Full suite: run `implementor-20261203114105-69889` at `50e5062`: 5656 passed, 0 failed, 0 errors, 0 skipped, in 3577.82 s.
- Node: 68 pass, 0 fail, 0 cancelled.
