# S12 agent A1 report

## Goal

A marketer creates a campaign, gets an automatically saved supported shortlist, can curate it, and can regenerate it on purpose after new knowledge. All of this goes through the public `/api/v1` routes R1 to R17 and the C1 client. A1 supplies the server foundation: the error reason and head detail, the eight commands R1 to R8, the source-free reads R9, R10, R11, R12, R15, R16 and R17, the save-first disposition in `smi_tasks.campaigns`, the history reads in `smi_campaigns/reads.py` and the shared test fixtures.

Principles applied: test first (the route tests failed with 404 before the code); one owner for each decision (the facade holds no SQL, the owners keep their rules); explicit contracts (closed reason list, exact four-key body, integer heads); a failure after a commit is a visible state, never a lost save (`not_recorded`); smallest change to existing behaviour (`recommend` and the S10 error objects are unchanged).

## Commits

| SHA | Subject |
|---|---|
| c7a82ec | test(s12): A1 command, history and regeneration tests over the F12 fixtures |
| 2bed09c | feat(s12): error reason and head detail in the API error envelope |
| a3b8923 | feat(s12): source-free campaign history reads and save-first disposition |
| 3b3fb3e | feat(s12): decision facade with commands R1-R8 and source-free reads |

## Files

- Changed: `src/smi_review/api/contracts.py`, `src/smi_review/api/router.py`, `src/smi_review/app.py` (composition lines only), `src/smi_campaigns/reads.py` (new functions at the end only), `src/smi_tasks/campaigns/__init__.py`.
- New: `src/smi_review/decisions/__init__.py`, `faults.py`, `commands.py`, `history.py`, `text.py`, `governed.py` (stub `routes(workspace) -> ()` for A2).
- New tests: `tests/decisions_support.py`, `tests/test_decisions_commands.py`, `tests/test_decisions_history.py`, `tests/test_decisions_regeneration.py`.
- Not changed: `store.py`, any existing test, any client file, docs, AGENTS.md.

## Public interface

### API envelope

- `ApiFault(code, status, retry_kind, detail=None)`. `detail` is `None` or a dict with keys from `DETAIL_KEYS = {'reason', 'expected_head', 'current_head'}`; another key raises `ValueError`.
- `error_envelope(fault, context, now, *, request_id=None, reasons=False)`. With `reasons`, `error.reason` is always present (null by default); `detail` keys join `error`.
- `Route(..., reasons: bool = False)`. The router sets `reasons` for a request when a route with `reasons=True` has the same method and full-matches the path. All S12 routes have `reasons=True`.

### `smi_review.decisions`

- `DecisionWorkspace(campaigns, tasks, recommendations, inbox, knowledge, *, reviewer: Callable[[], ActorContext], automation: ActorContext)`. `routes()` returns `(*Commands(self).routes(), *History(self).routes(), *governed.routes(self))`. `ReviewApp` builds it with `reviewer=lambda: self.actor`, `automation=self.worker` and keeps it as `app.decisions`.
- `faults.REASONS` (finite tuple, 71 codes), `campaign_fault(error) -> ApiFault` (AC3 table), `invalid(reason=None)`, `unavailable()`, `head_conflict(code, expected, current)`, `HEAD_CONFLICTS`.
- `commands.canonical_uuid(value, reason=None)`, `commands.owner_call(operation, *args, **options)` (owner code by AC3; `psycopg.Error` and `OSError` give 503 reason null), `commands.check_brief(document) -> Brief` (AC8 bounds before `Brief.from_document`), `commands.envelope(document, *, target, head)`, `commands.disposition_read(receipt, disposition, shortlist_id)`. A2 can reuse `canonical_uuid` and `owner_call`.
- `text.cut(value, limit=2000)` with `SOURCE_FREE_CUT = 2000` and `GOVERNED_CUT = 500` (the S10 `excerpt` rule).
- `history.page_query(document, *, version_cursor)`.

### Fault map (`campaign_fault`)

| Owner code | Status, code, retry kind, reason |
|---|---|
| ends in `not_found` | 404 `not_found` `same-read`, the code |
| `CONFLICT_REASONS` (10 codes) | 409 `conflict` `new-human-request`, the code |
| `ranking_in_progress_or_uncertain` | 409 `conflict` `exact-local-resume` |
| in `INVALID_REASONS` | 400 `invalid_request` `new-human-request`, the code |
| other code that starts with `invalid_` | 400 `invalid_request`, reason null (keeps `reason` inside the closed list) |
| `human_action_required`, `automation_action_required`, `campaign_task_authority_required` | 503 `configuration_required` `configuration-required`, the code |
| any other code, `psycopg.Error`, `OSError` | 503 `unavailable` `same-read`, reason null |

Head conflicts add `expected_head` (the sent value of the named head) and `current_head` (the campaign value), both integers.

### `smi_campaigns.reads` (new, all source-free, no write, `checked_at` from `SELECT now()`, JSON decoded from `::text`)

- `readable_count(value) -> bool`, `unreadable(code) -> dict`, `method_label(method_version) -> str`, `decode_stored(raw, readable, code) -> (value, readable)`.
- `campaign_heads(store, campaign_id, actor)`, `shortlist_identity(store, shortlist_id, actor)`, `recorded_requests(store, campaign_id, request_id) -> frozenset` (kinds `brief`, `interpretation`, `comparison`, `shortlist`, `ranking`).
- `brief_page(store, campaign_id, actor, *, before=None, limit=20)`, `shortlist_page(...)`, `interpretation_page(store, brief_id, actor, *, after=None, limit=20)` (foreign or unknown cursor: `invalid_interpretation_cursor`), `read_brief(store, brief_id, actor)`.
- Constants `HISTORY_LIMIT = 50`, `BRIEF_INTERPRETATION_LIMIT = 20`, `SHORTLIST_UNREADABLE`, `BRIEF_KEYS`, `METHOD_LABELS`, `MAX_READABLE_COUNT`.

### `smi_tasks.campaigns.CampaignRecommendations` (new)

- `recommend_with_disposition(campaign_id, brief_id, actor, *, ranked=False, **options) -> {'saved', 'replay', 'disposition'}`. A replay makes no admission. For a new request every exception of the admission after the save gives `{'status': 'not_recorded', 'reason': None, 'task_id': None}`.
- `disposition(shortlist_id, actor)`: `not_applicable` for a human revision, `not_recorded` with no row, else the stored `{status, reason, task_id}`.
- `admit(shortlist_id, actor)`: admits only from `not_recorded`; owner exceptions propagate.
- `regenerate`: one successor per event (G6); uses `recommend_with_disposition`. `read_regeneration` decodes `body` and `outcome` from text; unreadable gives `campaign_regeneration_unreadable`.

### Test fixtures (`tests/decisions_support.py`)

- `build_f12(stack, tmp_path, *, platform='instagram', sufficient=False, large=0, route=None) -> F12` (F12, F12-tiktok with `platform='tiktok'`, F12-sufficient with `sufficient=True`, F12-large with `large=150`; `route=True` adds the discovery route on another platform). `F12.brief(**changes)`, `fixture_ids(fixture)`.
- `publish_post(stack, label, native_id, caption, *, captured_days, published_days, handle=True, platform='instagram', namespace='public', synthetic=False, catalog_id=F12_CATALOG_ID)`: ingest, S06 `prepare_support`, publish with supported interpretation IDs.
- `make_app(fixture, *, offline_route=None, **options)`, `restart(app, fixture, **options)`, `api(app) -> Api` (`get(path)`, `post(path, document=None, *, raw=None, csrf=True)`, `command(path, *, target, expected_head, payload, request_id)`; each returns `(status, body)`), `served(app)` context manager with `HttpApi` over loopback (`post(..., headers=)`).
- `body(...)`, `heads(brief_version, shortlist_version)`, `start(client, brief)`, `recommend(client, campaign, *, method, brief_version, shortlist_version, interpretation_id, request_id)`, `run_discovery(fixture, task_id)`, `completion_event(app)`, `completed_offer(app, fixture, client, *, method)`.
- Seams: `FaultyRoute(route, fail_calls, error)` (counts `snapshot()` calls, `calls` list), `deny_campaign_authority(app) -> previous`, `automation_reviewer(app)`, `model_options(db)` (simulated ranking model, metered cost scope).
- Database helpers: `snapshot(db)` (row digest per table), `counts(db)`, `sql(db, statement, parameters)`, `tables(db)`.
- Worst brief: `k15_catalog()`, `worst_brief()`, `EMOJI`. `many_interpretations(app, campaign, count)` with `HeldDatabase` (one held connection, so that 30,000 owner calls do not use up local TCP ports).
- Constants: `HUMAN`, `SERVER_AUTOMATION`, `PUBLISHER`, `TASK_WORKER`, `F12_CATALOG_ID`, `BRAND_B1`, `BRAND_B2`, `PRODUCT_P1`, `PRODUCT_P2`, `TOPIC_T1`, `CATALOG_K`, `ACCOUNTS` (keys `a1` to `a4`), `A5`, `DISCOVERED` (`creator-1`). The names avoid `A1`, `P1` and `CATALOG_ID` because the docs freshness check reads tokens of non-test files under `tests/` and then reports its allowlist entries for those names as unused.

## Row to test map (file prefix `tests/test_decisions_`)

| Row | Test |
|---|---|
| E03 | commands: `test_e03_added_required_criterion_selects_a_subset_here_empty` |
| E04 | history: `test_e04_history_limit_is_1_to_50` (R10, R11, R17) |
| E05 | commands: `test_e05_ranked_recommendation_without_a_model_route_is_blocked_with_no_shortlist` |
| E07 | history: `test_e07_brief_history_pages_newest_first_by_version` |
| E09 | history: `test_e09_shortlist_history_of_21_revisions_pages_20_then_1` |
| E10 | regeneration: `test_e10_ranked_original_is_blocked_after_the_model_configuration_is_removed` |
| E11 | regeneration: `test_e11_curated_revision_keeps_its_source_and_regeneration_uses_the_saved_method` (R11 part; R14 `successor_shortlist_ids` is A2) |
| E12 (commands) | commands: `test_e12_include_synthetic_in_any_command_payload_is_refused` (8 routes) |
| E15 | commands: `test_e15_worst_brief_is_saved_and_reopened_unchanged_below_one_mebibyte` |
| E16 | commands: `test_e16_nesting_depth_33_is_refused_with_no_campaign` |
| E18 | commands: `test_e18_invalid_expected_brief_head_is_400_and_rows_unchanged` |
| E19 | commands: `test_e19_selections_outside_the_comparison_are_refused` |
| E21 | commands: `test_e21_recommendation_method_is_required_and_exact` |
| E22 | commands: `test_e22_body_above_one_mebibyte_is_413_with_no_row` |
| E24 (R9, R11, R15, R16) | history: `test_e24_unreadable_brief_document_and_profile_return_200_with_the_unreadable_value`, `test_e24_brief_document_depth_bound`, `test_e24_unreadable_selection_summary_is_marked_in_shortlist_history`; regeneration: `test_e24_unreadable_regeneration_outcome_is_marked_in_r15_and_r16` |
| E27 | commands: `test_e27_objective_of_2000_code_points_is_kept_and_2001_is_refused` |
| E28 | history: `test_e28_history_cursor_outside_1_to_2147483647_is_refused` |
| E34 (server) | commands: `test_e34_every_listed_reason_maps_by_the_ac3_table_and_keeps_its_code` |
| E35 | commands: `test_e35_unlisted_owner_code_is_unavailable_with_reason_null` |
| E37 (R5, R7) | commands: `test_e37_e63_r5_and_r7_report_each_disposition_unchanged`, `test_e37_e63_refused_and_not_needed_dispositions_are_unchanged_by_r7`, `test_e37_e63_not_needed_disposition_for_sufficient_coverage` |
| E39 | commands: `test_e39_server_one_fails_both_admissions_and_each_shortlist_stays_not_recorded`; regeneration: `test_e39_server_two_admission_failure_on_accept_keeps_the_successor_not_recorded` |
| E40 (source-free) | regeneration: `test_e40_every_s12_get_writes_no_row_including_after_restart` |
| E41 | commands: `test_e41_each_refused_command_leaves_every_table_byte_identical` |
| E42 | commands: `test_e42_admission_failure_keeps_the_saved_shortlist_and_r7_admits_once` (3 exceptions), `test_e42_authority_refusal_keeps_the_shortlist_and_r7_is_configuration_required` |
| E53 | commands: `test_e53_unmet_required_criterion_saves_empty_automated_then_empty_confirmed_human_revision` |
| E55 | commands: `test_e55_stale_shortlist_head_on_curation_gives_integer_heads_and_no_row`; regeneration: `test_e55_stale_brief_head_on_accept_gives_integer_heads_and_no_row` |
| E58 | regeneration: `test_e58_offer_then_one_successor_and_the_exact_repeat_is_duplicate` (also AC12 synthetic exclusion of `creator-1`) |
| E62 | commands: `test_e62_each_brief_bound_is_refused_with_its_field_reason_and_no_row`, `test_e62_values_at_each_bound_are_accepted_uncut` |
| E63 | commands: the three `test_e37_e63_*` tests |
| E64 | commands: `test_e64_curation_by_a_non_human_reviewer_is_configuration_required`, `test_e64_s12_routes_are_r1_to_r17_and_no_tool_route` |
| E65 | commands: `test_e65_curation_without_confirmed_true_saves_nothing` |
| E66 | history: `test_e66_long_criterion_label_is_cut_to_2000_in_the_interpretation_read` (deviation below) |
| E67 | history: `test_e67_original_input_of_2001_is_returned_in_full_and_other_text_within_bounds` |
| E68 | commands: `test_e68_criterion_id_of_600000_characters_is_refused_and_not_cut` |
| E70 | history: `test_e70_thirty_thousand_interpretations_page_newest_first_without_repeats` (about 93 s) |
| E71 | commands: `test_e71_empty_selection_with_confirmed_false_saves_nothing` |
| E72 | regeneration: `test_e72_a_second_new_request_with_current_heads_returns_the_first_successor` |
| E73 | history: `test_e73_original_input_of_20000_survives_restart_uncut` |
| AC2 | commands: `test_r1_replay_...`, `test_r2_stale_brief_head_...`, `test_r3_...`, `test_r4_...`, `test_r5_deterministic_...`; regeneration: `test_ac10_new_request_with_old_heads_after_a_successor_is_a_shortlist_conflict` |
| AC8 R9, R12, R17 | history: `test_r9_*`, `test_r12_*`, `test_r17_*` |
| AC16 (R9, R10, R11) | E67, E73 and E40 (all reads after restart) |
| E46-E49 | Every fixture row comes from public producers (`EvidenceStore`, `CanonicalWriter.apply`, `KnowledgeStore.prepare_support`, `KnowledgePublications.publish`, S12 routes, `OfflineTaskWorker`); tampering is only `UPDATE` of stored JSON for E24. Expected values are literals of the fixture table. Every-item checks also assert non-empty. Near-miss controls: depth 32 vs 33, 2,000 vs 2,001, 100 vs 101, limit 50 vs 51, cursor 2,147,483,647 vs 2,147,483,648, count 9,007,199,254,740,991 vs 9,007,199,254,740,992, head 1 vs 4,301 digits. |

## Test runs (managed wrapper, one at a time)

| Run ID | Scope | Result |
|---|---|---|
| implementor-20261207112053-74140 | commands and regeneration files, S12 routes removed from composition (red check) | 62 failed, 2 passed, 8 errors; 59 failures are `not_found` (route absent) |
| implementor-20261207111713-70075 | the three A1 test files at the committed content | 123 passed in 209 s |
| implementor-20261207111511-67560 | E70 alone | 1 passed in 94 s |
| implementor-20261207112207-75824 | existing `test_campaign_coverage`, `test_campaign_regeneration`, `test_recommendations`, `test_ranked_recommendations`, `test_client_foundation`, `test_workspace_http`, `test_workspace_inspector`, `test_workspace_gf2`, `test_graph_pages`, `test_source_selection_campaign` at head 3b3fb3e | 536 passed in 924 s |

Static: `uv run --locked python tools/check.py --static` exit 0 (lint, mypy on changed files, imports, docs, client catalog, Node).

## Deviations

1. **Reason scope by method and pattern.** The design says "any method". The router sets `error.reason` only when a `reasons` route has the same method and pattern. Reason: S10 `GET /campaigns` has the same path as R1 `POST /campaigns`; "any method" would change the S10 error object (`tests/test_graph_pages.py` asserts it exactly).
2. **`recommend` unchanged; new `recommend_with_disposition`.** The design changes `recommend` to swallow admission errors. The existing test `test_interrupted_admission_keeps_saved_result_and_rolls_back_task_until_retry` (`tests/test_campaign_coverage.py`) requires `recommend` to raise and retry the admission. R5 and R8 use the new method.
3. **R8 receipt adds `disposition`** (and `data.links`, `allowed_actions` for `not_recorded`). AC4 lists four keys, but row E39 server 2 requires R8 to return the successor with `not_recorded`.
4. **R5 and R7 `data.links.retry_discovery_admission`** holds the R7 path when the disposition is `not_recorded` (AC9 "with the R7 path"); the receipt has only the contract keys.
5. **E66 test input.** The interpretation validator caps every generated criterion value at 500 code points, so a generated 2,001 label cannot exist. The test stores a 2,001 human label through the owner `CampaignStore.start` (the API refuses it) and checks the R12 cut on `human_criteria`. The R12 cut code is the same for `generated_criteria`.
6. **Known-account bound reasons** are `invalid_brief.known_account_<field>` (`platform`, `namespace`, `kind`, `native_id`); AC8 names only the pattern `invalid_brief.<field>`. They are in `REASONS`; agent B's client map must have the same keys (check against `faults.REASONS`).
7. **Unlisted `invalid_*` owner codes** map to 400 with reason null, so that `reason` stays in the closed list.
8. **R4 and R8 head pre-check.** The owner fences only the target brief (R4) or writes the request row before it fences heads (R8). For a new request the facade reads the current heads first and refuses a stale head with no row. A replay skips the pre-check and reopens the original.
9. **R17 foreign cursor reason** is `invalid_interpretation_cursor` (the contract asks only for 400).
10. **E24 text leaf.** `"x"` is a valid objective, so the R9 objective leaf test uses the E23 values without `"x"`; the regeneration `version` leaf test includes `"x"`.
11. **E64 route list.** The test accepts the 15 A1 routes plus, when present, the A2 governed R13 and R14 patterns. After A2 lands it can require all 17.

## Open items

- **Transport refusals without `reason`.** Refusals in `smi_review/server.py` before the router (`_reject`: Host and Origin 403, length 413, media type 415, unreadable body 400) call `api.reject(status)` with no path, so they have no `error.reason`. `server.py` is outside the A1 scope. E41 (foreign Origin over loopback) asserts 403 and unchanged tables only. The lead should decide whether `api.reject` gets the path.
- **R12 `selectable`** uses the brief version head; a succeeded interpretation of the current brief is selectable. There is no succeeded interpretation in A1 tests (no model for R3); A2 or C with the simulated Responses model should cover E01 and `select_interpretation`.
- `test_decisions_history.py::test_e70_*` takes about 93 s.
- Docs (AC17) are for agent D: the reason list is `smi_review.decisions.REASONS`; the method label keys are `smi_campaigns.reads.METHOD_LABELS`.
