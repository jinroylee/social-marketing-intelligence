# S12 agent A2 report: governed reads R13 and R14

Goal of the user: a marketer creates a campaign, gets a saved supported shortlist automatically, can curate it and can regenerate it after new knowledge, through `/api/v1` routes R1 to R17 and the C1 client. A2 adds the two governed reads: R13 (one candidate page of one comparison) and R14 (one shortlist revision), with the result statement, withdrawal, judgments, tamper safety and paging.

Principles: no principle leaf skill was read, so this report cites none.

## Commits

| Commit | Content |
|---|---|
| `3e9e2a7` | `test(s12)`: the A2 tests and helpers (red before the code: run `implementor-20261207120426-32613`, R13 and R14 gave 404 with the stub module). |
| `5318cca` | `feat(s12)`: reads, store refactor, governed module. |
| this commit | `chore(scratch)`: this report. |

## Files

- `src/smi_campaigns/reads.py` (appended section "S12 governed decision reads"): `support_state`, `gated_coverage`, `shortlist_execution_profile`, `read_comparison_page`, `read_shortlist_view`, private `_open_comparison`, `_support_owners`, `_comparison_validity`, readability rules, `_statement_inputs`. New codes `comparison_unreadable`, `ranking_assessment_unreadable`.
- `src/smi_campaigns/store.py`: `read_comparison` calls `reads.support_state`; `read_shortlist` calls `reads.shortlist_execution_profile` and `reads.gated_coverage`. Why: the brief and E38 need one shared support predicate (IMPLEM-021/023). The behavior is the same (regression runs below).
- `src/smi_review/decisions/governed.py`: replaces the stub. `Governed.routes()` gives R13 and R14 with `reasons=True`; `result_statement()` builds the ten AC7 keys for both routes.
- `tests/decisions_support.py` (appended only): `compare`, `curate`, `confirmable`, `all_candidates`, `by_native`, `deny`, `interpretation_options`, `C_TOPIC`, `UNREADABLE_VALUES`, `MIB`.
- `tests/test_decisions_governed.py` (R13), `tests/test_decisions_governed_shortlist.py` (R14), `tests/test_decisions_governed_bounds.py` (E08, E13, E69).

## Interface

- `read_comparison_page(store, comparison_id, actor, *, include_synthetic=False, after=None, limit=20)`: `limit` 1-23, `after` 0-99 else `invalid_comparison_page`; unknown or non-UUID ID gives `comparison_not_found`. Returns `{outcome: 'governed', checked_at, owners, comparison, candidates, next_after, statement}` or `{outcome: 'withheld', checked_at, metadata}`.
- `read_shortlist_view(store, shortlist_id, actor, *, include_synthetic=False)`: `shortlist_not_found` for an unknown ID. Returns `{outcome, checked_at, owners, shortlist, statement}` (the `read_shortlist` keys plus `curation_successors`).
- Both decode every stored JSON value from `::text`, apply the `read_comparison` retention purge (the only write) and compute owner validity over every support row of every candidate with the S10 ports (`IngestedEvidence.validity` with `KnowledgeQueries.support_references`, or `EvidenceSetReader.validity` for a frozen dataset; `KnowledgeQueries.validity`; a campaigns frontier over the purge state of the comparison). Synthetic exclusion withholds with `restricted`; an incomplete frozen dataset withholds with `unavailable`.
- R13 query keys: `synthetic` (`true`/`false`), `cursor` (`0|[1-9][0-9]?`), `limit` (`[1-9][0-9]?`, at most 23), each at most once; R14 only `synthetic`. Other keys, repeats or bad values give 400 `invalid_request` with `reason` null before any owner call.
- R13 `allowed_actions`: `recommend`, `inspect_candidate`. R14: `curate` (only the current version), `retry_discovery_admission` (only `not_recorded`), `open_comparison`.
- R14 `successor_shortlist_ids`: curations that name the revision as source (campaign owner) plus the regeneration successor of the revision's discovery completion (`AcquisitionTasks.read_campaign_discovery`, `CompletionInbox.read_task`, `CampaignRecommendations.regeneration_offer`), sorted by version.

## Row and AC map

| Row / AC | Test |
|---|---|
| E01 | `test_decisions_governed.py::test_e01_selected_interpretation_adds_c_topic_and_keeps_the_human_scope` |
| AC1 explicit selection (R4/R5 use I1, R12 `selectable`) | `test_ac1_explicit_selection_is_used_by_r4_and_r5_and_r12_offers_it` |
| AC1 path and query parsing | `test_ac1_non_canonical_path_ids_are_400`, `test_e14_query_keys_are_checked_before_the_owner_read` |
| E02 | `test_e02_publication_from_after_a3_removes_a3` |
| E08 | `test_decisions_governed_bounds.py::test_e08_a1_older_than_the_150_newest_publications_is_a_candidate` |
| E12 reads | `test_e12_synthetic_true_reads_the_same_result_as_false` |
| E13 | `test_decisions_governed_bounds.py::test_e13_worst_shortlist_of_100_long_reasons_fits_one_mebibyte` |
| E14 | `test_e14_forty_five_candidates_page_by_position`, `test_e14_query_keys_are_checked_before_the_owner_read` |
| E23 | `test_decisions_governed_shortlist.py::test_e23_unreadable_coverage_assessment_both_shapes`, `test_e23_coverage_count_controls_read_back_unchanged` |
| E24 R13 | `test_e24_unreadable_comparison_coverage_and_candidate_body[leaf/whole]`, `test_e24_count_controls_read_back_unchanged` |
| E24 R14 | `test_e24_unreadable_selection_summary_both_shapes`, `test_e24_unreadable_ranking_configuration_both_shapes` |
| E37 R14 | `test_e37_r14_reports_each_disposition_unchanged`, `test_e37_r14_reports_not_needed`, `test_e37_r14_reports_a_refused_disposition_with_its_reason` |
| E38 | `test_e38_r13_r14_and_the_inspector_report_one_withdrawn_member_unavailable`, `test_e38_interpretation_withdrawal_is_unavailable_in_r13_and_the_owner_read` |
| E40 R13/R14 | `test_e40_r13_and_r14_write_no_row_also_after_a_restart` |
| E43 | `test_e43_legacy_shortlist_reads_unrecorded_beside_a_generated_one` |
| E44 | `test_e44_four_states_have_the_same_keys_and_ten_statement_keys` |
| E51 | `test_e51_journey_reopens_the_same_values_after_a_restart` |
| E52 | `test_e52_a2_is_selected_and_every_gap_list_has_fees_and_audience_geography` |
| E54 | `test_e54_new_evidence_keeps_the_original_and_the_successor_cites_it` |
| E56 | `test_e56_withdrawn_deferred_candidate_gates_coverage_and_keeps_the_selection` |
| E57 | `test_e57_successor_a4_brand_is_satisfied_by_i5_and_no_synthetic_account_is_a_candidate` |
| E69 | `test_decisions_governed_bounds.py::test_e69_worst_comparison_pages_of_23_fit_one_mebibyte`, `test_e69_account_key_fields_above_100_are_cut_and_marked` |
| E74 | `test_e74_synthetic_i6_is_not_cited_and_creator_1_keeps_only_p7` |
| E11 (R14 successors) | `test_e11_successor_ids_list_the_curation_and_the_regeneration` |
| AC5 | `test_ac5_deterministic_shortlist_read_has_every_key_and_the_fixture_values`, `test_ac5_ranked_shortlist_has_the_ranking_metadata_and_no_unranked_limit` |
| AC6 | `test_ac6_page_has_the_top_level_values_once_and_compact_candidates` |
| AC7 | `test_ac7_comparison_statement_has_the_ten_keys_and_the_fixture_values`, `test_ac7_shortlist_statement_has_the_ten_keys_and_the_fixture_values` |
| AC11 selected withdrawal | `test_ac11_withdrawn_selected_input_keeps_identity_and_nulls_its_values` |
| AC11 ranked `review_required` | `test_ac11_ranked_original_marks_its_assessment_for_review_after_an_input_withdrawal` |
| AC11 all withdrawn stays governed | `test_ac11_all_support_withdrawn_is_governed_with_ids_and_positions` |
| AC12 judgments, A2 eligible | `test_ac12_judgments_follow_the_fixture_claims_and_a2_is_eligible`, E52, E57, E74 |
| AC16 R13/R14 | E51 |
| AC3 not found | `test_ac3_unknown_comparison_and_shortlist_are_404_with_reason` |

## Runs (managed wrapper, one at a time)

| Run ID | Tests | Result |
|---|---|---|
| `implementor-20261207120426-32613` | red check (AC6, AC5 with stub module) | 2 failed (404), as expected |
| `implementor-20261207120506-33681` | `test_shortlist_curation.py` (store refactor) | 9 passed |
| `implementor-20261207120524-34043` | `test_campaign_coverage.py` | 21 passed |
| `implementor-20261207120539-34421` | `test_ranked_recommendations.py` | 43 passed |
| `implementor-20261207120618-35141` | `test_decisions_governed.py` | 42 passed |
| `implementor-20261207120714-36309` | `test_decisions_governed_shortlist.py` | 21 passed |
| `implementor-20261207120757-36968` | `test_decisions_governed_bounds.py` | 4 passed |
| `implementor-20261207120904-38195` | `test_decisions_commands.py` (A1) | 61 passed |
| `implementor-20261207121001-39468` | `test_decisions_history.py` (A1) | 51 passed |
| `implementor-20261207121218-42077` | `test_decisions_regeneration.py` (A1) | 11 passed |
| `implementor-20261207121246-42422` | `test_workspace_inspector.py` (S10) | 150 passed |
| `implementor-20261207121529-45385` | `test_workspace_http.py` (S10) | 27 passed |

Static: `tools/check.py --static` exit 0 before the code commit.

## Deviations and reasons

1. `store.py` changed (the brief permits this with a reason): the inline support predicate, coverage gate and execution-profile composition moved to `reads.py` functions so that `read_comparison`, `read_shortlist`, R13 and R14 use the same code (E38). Behavior is the same.
2. R14 account-key fields are cut at 100 like R13 (`account_key.<field>` in `truncated_fields`). The contract names the 100 cut only for R13 items; R14 needs it for its byte budget.
3. R14 `selected[].reason` is cut at 500 by hand: the S10 excerpt rule treats `reason` as a code outside `judgments`/`conflicts` lists.
4. For a tampered ranking `configuration`, the R14 `execution_profile` takes `method_version` and `ranking_profile` through PostgreSQL `->`, so a leaf tamper of `{model}` leaves it unchanged. A whole tamper removes these two values (null), because there is no other source; the E24 test allows this one key to differ for the whole shape only.
5. E24 ranking leaf `{model}`: the value `"x"` is a readable string for a text leaf, so the test skips that one value for the leaf shape (A1 did the same for the brief `objective`).
6. `result_statement.freshness` counts come from the installed coverage rule over the comparison candidates at the decision time (R13 `prepared_at`, R14 `recorded_at`), null unless every candidate is available and readable. They equal the pinned generated assessment in the fixtures. A tampered `coverage_assessment` does not change the statement (E23 "other keys equal").
7. Generated criterion IDs are namespaced by the owner (`generated:<interpretation_id>:c-topic`); E01 asserts that ID.

## Open points

- R14 worst case with 50 large criteria and 100 selected items cannot fit 1 MiB (each selected item holds its full `rationale`); E13 (3 criteria, 100 items, 600-code-point reasons) fits.
- The R14 successor chain reads three task-owner ports per request; a large inbox does not change it (one event per shortlist).
- R13 and R14 statement `evidence` and `uncertainty` count only available candidates; the contract asks for this.
