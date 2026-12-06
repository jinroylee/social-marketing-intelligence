# S17 correction round 2 summary

Range: `29c0fa3..a3f8623` (code), with contract commit `48a420a`. Finding: S17-R2-C1.

## Files

- `src/smi_knowledge/graph/pages.py`: `ID_BUDGET = 2_500`, `BUDGET_ORDER`, `budgeted(lists, used)` (replaces `_capped`); `_result` applies it.
- `docs/knowledge.md`: byte rule sentence and "ID-list cap" paragraph.
- `docs/local-review.md`: page route paragraph (ID lists and their count).
- `tests/test_graph_pages.py`:
  - three new tests `test_r2_c1_*`;
  - `Builder.post` keyword `coverage`;
  - E62(d) assertions in `test_c5_branch_restart_caps_both_unavailable_lists`.
- `.scratch/pilot-roadmap/contracts/S17-contract.md`: definition "Issued IDs", AC2, AC6, AC7, AC8, AC9, row E62(d), new row E63, C8 sentence.

## Behaviour

- Every page has one ID budget of 2,500 IDs.
  - The IDs in `memberships` (branch pages, at most 149) use it first.
  - Then `seed_query_results`, `omitted_oversize`, `repeated_entity_ids`, `unavailable_ids.entity_ids` and `unavailable_ids.relationship_ids` use it, in this order.
  - Each keeps the first IDs of its sorted list: at most 2,000 and at most what the budget has left.
- `list_truncation` has the keys `seed_query_results`, `omitted_oversize`, `repeated_entity_ids`, `unavailable_entity_ids` and `unavailable_relationship_ids`. Each value is `{count, truncated}`, and `truncated` is true when an ID of the list is not listed.
- `result_statement.evidence.omitted_oversize` is the full number of oversize items.
- The manifest `state` is unchanged: oversize IDs that are not listed are still issued.
- No change to statuses, API error codes, `MAX_BYTES`, `ITEM_CAP`, the byte-rule order, the route, the schema, the client registry or branch traversal.

## Tests

- `test_r2_c1_seed_omitted_oversize_ids_fit_the_api_response_cap`: 4,000 oversize content IDs and one near-cap item on a seed page.
  - HTTP 200 at `byte_limit` 4,096, the default and 786,432, with sizes 923,236 to 923,239 bytes.
  - `nodes` = [near], with the first 2,000 omitted IDs and `{4000, true}`.
- `test_r2_c1_worst_seed_page_fits_at_every_byte_limit`: a full budget (1 seed pair, 2,000 of 2,500 omitted IDs, 499 of 500 repeated IDs) and the near-cap item.
  - HTTP 200 at the same three byte limits, with sizes 956,670 to 956,673 bytes.
- `test_r2_c1_id_budget_fills_in_the_documented_order`: the budget rule on literal lists, with all five `list_truncation` entries.
- `test_c5_branch_restart_caps_both_unavailable_lists`: `seed_query_results` has 1 pair, and `relationship_ids` holds the first 499 of the 10,001 IDs.

## Checks

- `tools/check.py --static`:
  - default base `HEAD~1`: exit 0;
  - `--base d952b3d…`: two PROTECTED_CHANGE lines;
  - `--base b867e1c`: TEST_CHANGE and ASSERTION_CHANGE for `tests/test_graph_pages.py`:92, :1663 and :1682.
- Recorder (`--base d952b3da… --label S17-r2-fix`): exit 1, CHECK_FAILED, with two PROTECTED_CHANGE diagnostics. Record `harness/check-records/a3f86235f83c-1796567976815652000-d76bb3ad27094bb19792abd4566c62ce.json`.
- Full suite: run `implementor-20261206233943-20103` at `a3f8623`: 5682 passed, 0 failed, 0 errors, 0 skipped, in 3540.48 s; wrapper exit 0.
