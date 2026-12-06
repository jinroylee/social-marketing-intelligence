# S17 correction round 1 summary

Start `162e799` (fast-forward of `coord/pilot-roadmap`). The code head before the round was `50e5062`; after the round it is `29c0fa3` on integration/pilot-roadmap.

## Files

Product code: `src/smi_knowledge/graph/pages.py`.
- New `ID_LIST_CAP = 2_000` and `_capped`. `_result` cuts `repeated_entity_ids`, `unavailable_ids.entity_ids` and `unavailable_ids.relationship_ids` to the first 2,000 sorted IDs and adds `list_truncation`.
- New `_Page._limits`, which the seed, branch, `root_unavailable` and restart pages use. `_restarted` takes the limits from its callers.
- Branch `projection_members.actual` is the number of members after the cut and after the exact `observation_ids` filter.
- New `_Page._stored`, which wraps the `queries.read` and `_usable_support` reads and maps `TypeError`, `KeyError` and `AttributeError` to `stored_state_unreadable`. `_display` requires that `coverage` is an object and `unknowns` is a list of strings.
- New `_Page._continuation`, which maps a saved scope key that `QueryScope` does not accept to `stored_state_unreadable`.
- The module docstring names wrong-shaped stored JSON.

Documentation:
- `docs/knowledge.md`:
  - the validation order puts the read of seed ordinal 0 before the scan-bound rule;
  - a restart page reports the limits of its kind;
  - a new sentence on `projection_members.actual`;
  - the `stored_state_unreadable` bullet names wrong shapes;
  - a new "ID-list cap" paragraph.
- `docs/local-review.md`: the route paragraph names the ID-list cap and `data.list_truncation`.
- `docs/data-model.md`: says "all 92 installed tables". There is a new `knowledge_query_pages` dictionary row; the shared knowledge section is now 14 tables; there is a new section "Continuous runtime — 3 tables" with `runtime_instances`, `runtime_component_states` and `runtime_maintenance_runs`.
- `src/smi_knowledge/graph/AGENTS.md` (protected path): the invariant names wrong-shaped stored query-result and member values.

Contract (`.scratch`):
- AC1 order;
- AC2, AC6, AC7, AC8 and AC9;
- rows E01 and E21;
- new rows E60, E61 and E62.

Tests (`tests/test_graph_pages.py`):
- New tests:
  - `test_c1_ordinal_zero_read_precedes_the_scan_bound_rule`;
  - `test_c2_restart_pages_report_their_limits` (4 cases);
  - `test_c3_exact_observation_filter_counts_only_projected_members`;
  - `test_c4_wrong_shaped_stored_query_json_fails_closed` (12 cases);
  - `test_c4_wrong_shaped_stored_query_json_fails_closed_through_the_route`;
  - `test_c4_unknown_saved_scope_key_fails_the_seed_continuation_closed`;
  - `test_c5_seed_repeated_ids_fit_the_api_response_cap`;
  - `test_c5_branch_restart_caps_both_unavailable_lists`;
  - `test_c6_data_model_count_and_dictionary_match_installed_tables`.
- Changed test: `test_e21_absence_phrases_are_replaced` expects `all 92 installed tables`.
- No test that exists at `d952b3d` changed.

## Behaviour

- A `restart_required` page reports the same `bounds` limits as a normal page of the same kind, with every `actual` 0 and every `reached` false.
- A branch page reports `projection_members.actual` after the exact `observation_ids` filter.
- A stored `coverage` that is not an object, an `unknowns` that is not a list of strings, a `query_scope` or member `versions` that the owner read cannot use, or a saved scope key that `QueryScope` does not accept gives the 4-key `stored_state_unreadable` result, with no row. The route answers HTTP 200 with `source_free`.
- `repeated_entity_ids`, `unavailable_ids.entity_ids` and `unavailable_ids.relationship_ids` hold at most 2,000 IDs. Every page has `list_truncation` with `{count, truncated}` for each of the three lists.
- No change to statuses, error codes, the route, the schema, `smi_knowledge.queries`, the API registry or the client registry.

## Checks

- `tools/check.py --static`:
  - default base `HEAD~1`: exit 1, with TEST_CHANGE and ASSERTION_CHANGE for `tests/test_graph_pages.py:1257` and `:1261`;
  - `--base d952b3d…`: two PROTECTED_CHANGE lines;
  - `--base HEAD`: exit 0.
- Node: 68 pass, 0 fail, 0 cancelled.
- Recorder (`--base d952b3da… --label S17-r1-fix`): exit 1, CHECK_FAILED, with two PROTECTED_CHANGE diagnostics. Record `harness/check-records/29c0fa3b9fbf-1796274225410106000-9d1b863115b64734adf13d5b9c0e9ef7.json`.
- Full suite: run `implementor-20261206203949-86313` at `29c0fa3`: 5679 passed, 0 failed, 0 errors, 0 skipped, in 3558.45 s; wrapper exit 0.
