# S12 contract

Lane: full — L size, public /api/v1 commands, protected AGENTS.md edits.

Status: the plan-gate decisions S12-L and S12-Q1 to S12-Q10 are merged. The binding rules are in `.scratch/pilot-roadmap/reviews/S12-constraints.md`. The decision S12-X1 is merged (AC8). One item is open: [S12-Q11] (the product owner decides it). Source spec: `implementation-roadmap/specs/12-campaign-decisions.md`, cited as "S12 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract` ("AT §Shared contract"). Client foundation rules: `docs/local-review.md` D1–D4 ("LR D<n>"). S10 contract: `.scratch/pilot-roadmap/contracts/S10-contract.md`.

## Objective

A marketer creates a campaign, receives an automatically saved supported shortlist, optionally curates it and deliberately regenerates after new knowledge. S12 implements the C1 forms and read models for brief versions, visible additive interpretation selection, deterministic comparison, constrained model ranking, coverage disposition, curation and history. It composes `CampaignStore.start`, `revise_brief`, `interpret_criteria`, `prepare_current_comparison`, `recommend`, `recommend_ranked`, `save_shortlist` and `CampaignRecommendations.regenerate`. Commands carry `request_id`, exact brief/profile IDs and expected brief/shortlist heads. The saved shortlist returns before the task-owned discovery disposition and keeps an interrupted admission link. S12 owns the regeneration offer: the completion event of a coverage discovery task, the offer to the user and the route that regenerates after the user accepts it. The offer never changes the saved shortlist. Rich audience, fee and sales-effectiveness factors stay unknown. (S12 §User outcome; §Scope and non-goals; §Owners, interfaces and data shapes.)

## Definitions used by this contract

- **S12 route**: each route of the table in AC1. All are under `/api/v1` and are served by the existing `ApiRouter` with the S04/S10 transport rules (LR D2).
- **Command body**: the JSON object `{"request_id": <canonical UUID>, "target": <value or null>, "expected_head": <value or null>, "payload": <object>}`. AC1 gives the `target`, `expected_head` and `payload` shape of each command. Any other top-level key, or a missing key, gives 400 `invalid_request`.
- **Heads**: `brief_version` (integer ≥ 1) and `shortlist_version` (integer ≥ 0) of the campaign row. A two-head `expected_head` is the object `{"brief_version": int, "shortlist_version": int}` with exactly these keys.
- **Server automation**: the configured local automation actor (`ReviewApp.worker`). Every comparison, recommendation and regeneration runs as server automation. The configured human reviewer (`ReviewApp.actor`) initiates commands, saves curation and confirms. No body field selects an actor, producer, model, provider, cost control or acquisition authority. [AT §Shared contract]
- **Campaign reason**: the owner `EvidenceError` code of a refused campaign or task command. The closed reason list is in AC3.
- **Governed S12 read**: the shortlist read and the comparison read (AC5, AC6). Each envelope has `content_state: "governed"` with owner metadata (`checked_at`, `frontier` keyed by owner, `display_valid_until`) from the owner validity ports that S10 installed (`IngestedEvidence.validity`, `KnowledgeQueries.validity`), over every support row of every candidate of the comparison, selected or not.
- **Source-free S12 read**: the brief, history, interpretation, disposition and offer reads. Envelope `content_state: "source_free"`, `frontier` and `display_valid_until` null.
- **Text cut**: every human or source text value (a JSON string that is not an ID, code, enum value or date) in a governed S12 read is cut to its first 500 Unicode code points, and in a source-free S12 read to its first 2,000. Each cut value is marked: the object that holds it has `truncated_fields` as in the S10 excerpt rule. Brief input is never cut on write (AC8).
- **Result statement**: the object `data.result_statement` with exactly the ten keys `decision`, `population`, `market_coverage`, `source_coverage`, `time_window`, `method_versions`, `evidence`, `uncertainty`, `freshness`, `limits` (AT §Shared contract, POPOSAL.md:89-99). AC7 gives each value.
- **Disposition**: the discovery outcome of one shortlist from `AcquisitionTasks.read_campaign_discovery`: `not_needed`, `refused` (with its stored reason), `submitted` (with `task_id`), or `not_recorded` when no disposition row exists for a generated shortlist. Human revisions have disposition `not_applicable`.
- **Fixture F12** (real producers only: `ingest_account` and `CanonicalWriter.apply`, `KnowledgeStore` catalog registration, `KnowledgePublications.publish` with explicit `interpretation_ids`, the S06 automated caption interpretation task, `CampaignStore` and `CampaignRecommendations` through the S12 routes, the task worker with simulated provider I/O):
  - catalog K with brand B1, products P1, P2 and topic T1;
  - accounts A1 (complete profile, caption interpretation `brand_mention`=B1 supported), A2 (stable platform/namespace/native ID, no profile fields, metric-only, one permitted observation, `brand_mention`=B1 supported), A3 (`brand_mention`=B1 supported, its only observation has unknown capture date), A4 (one observation whose caption interpretation is `brand_mention`=B2, not B1);
  - brief W1: brand B1, products (P1), market `KR`, platforms (`instagram`), criteria `c-brand` (`brand_mention`=B1, required, acknowledge), `c-product` (`product_mention`=P1, not required, acknowledge), `c-fee` (`fee`, not required, acknowledge);
  - every policy `can_process = can_retain = can_display = true`, `expires_at` = trusted clock + 1 hour; `[review].display_max_age_seconds = 30`, `revalidation_interval_seconds = 15`.
- **Fixture F12-tiktok**: F12 with every account on platform `tiktok` and W1 with platforms (`tiktok`). The server is built with `offline_route` = an `OfflineRoute` whose manifest has `adapter: "offline-keyword-json"` and `policy` with `can_process` and `can_retain` true. Discovery admission needs `tiktok` in the brief platforms and this route (`smi_tasks/store.py:127-137`). Its coverage is insufficient, so admission gives `submitted`. The task worker runs the task with the simulated route; that route writes synthetic observations.
- **Fixture F12-sufficient**: F12-tiktok plus account A5 (complete profile, `brand_mention`=B1 supported, captured within the last 30 days), so that at least 3 candidates are eligible, relevant and fresh; admission gives `not_needed`.
- **Admission fault seam**: a test builds the server with an `offline_route` object whose `snapshot()` raises the exception under test (`psycopg.OperationalError`, `OSError`, `RuntimeError`) on the first call and returns the F12-tiktok manifest after it. An `EvidenceError` that the admission body raises is stored as `refused` with that reason (installed).
- **Reviewer actor seam**: `ReviewApp(...)` always builds its reviewer as `human` (`app.py:112`). A test that needs another reviewer kind builds the app and then sets `app.actor = ActorContext('local', 'local-marketer', 'automation')` before it serves a request.
- **Wire locations** (S10 conventions: one `error` object; a paged list plus `data.next_cursor`):

  | Item | Location and keys |
  |---|---|
  | Error fields | `error.code`, `error.phase`, `error.retry_kind`, `error.next_action` (installed); S12 adds `error.reason` (a campaign reason or null) on every S12 error, and `error.expected_head` and `error.current_head` only for `brief_version_conflict` and `shortlist_version_conflict`. Both heads have the shape of the command's `expected_head` (an integer or the two-head object); `current_head` holds the campaign's current values. |
  | R10, R11, R17 | `data.briefs`, `data.shortlists`, `data.interpretations` (lists); `data.next_cursor` (string or null) |
  | R13 | `data.criteria`, `data.candidates`, `data.next_cursor`; the total is `data.coverage.candidate_count` |
  | R9 interpretation list | `data.interpretations`, `data.interpretation_count`, `data.interpretations_truncated` |
  | R14 ranking | `data.ranking_assessment`: null for a revision with no ranking; else `{assessment_id, status, reason, method_version, schema_version, ranking_profile, model, model_version, execution_mode, review_required, recorded_at, finished_at}` |
  | Disposition | `data.disposition` (R14), `receipt.disposition` (R5, R7): `{status, reason, task_id}`; `status` is `not_needed`, `refused`, `submitted`, `not_recorded` or `not_applicable`; `reason` is null unless `refused`; `task_id` is null unless `submitted` |
  | R15 | `data.event_id`, `data.task_id`, `data.outcome` (`usable_update`, `partial_update`, `no_usable_update`, `failure`), `data.source_shortlist_id`, `data.method` (`deterministic` or `ranked`), `data.campaign` `{campaign_id, brief_version, shortlist_version, brief_id, interpretations}` (`interpretations`: the succeeded interpretations of the current brief, `{interpretation_id, recorded_at}`), `data.successor_shortlist_id` (null until a successor is saved), `data.actions` (each `{request_id, initiator, producer, recorded_at, outcome}`). No English message text. |
  | `allowed_actions` | R9: `revise_brief`, `interpret_criteria`, `prepare_comparison`, `recommend` (each only while the brief is current); R12: `select_interpretation` (only when `selectable`); R13: `recommend`, `inspect_candidate`; R14: `curate` (only for the current shortlist version), `retry_discovery_admission` (only for `not_recorded`), `open_comparison`; R15: `accept_regeneration` (only while offered and `successor_shortlist_id` is null); R5 after `not_recorded`: `retry_discovery_admission` |
  | R6 `acknowledged_unknowns` | The full unknown list of a candidate is its R13 item `unknowns` plus `"criterion:" + criterion_id` for each of its judgments with `state` `unknown`, in `criteria` order. This list equals the owner's stored `unknowns`. |
- **Fixture F12-large**: F12 plus 150 additional publications of other accounts, all newer than A1's publication, that match the S07 scope of W1 by literal term but have no supported `brand_mention`=B1 interpretation.

## Acceptance criteria

1. **AC1 — Routes.** (S12 §Owners, interfaces and data shapes; §UI reads, commands and agent integration.) The router adds exactly these routes. All accept no query key except the ones listed.

   | # | Method and path | Owner call | target | expected_head | payload |
   |---|---|---|---|---|---|
   | R1 | `POST /campaigns` | `CampaignStore.start` (human) | null | null | `{"brief": <brief document>}` |
   | R2 | `POST /campaigns/{campaign_id}/briefs` | `revise_brief` (human) | null | `brief_version` int | `{"brief": <brief document>}` |
   | R3 | `POST /campaigns/{campaign_id}/interpretations` | `interpret_criteria` (human) | brief ID | `brief_version` int | `{}` |
   | R4 | `POST /campaigns/{campaign_id}/comparisons` | `prepare_current_comparison` (server automation) | brief ID | `brief_version` int | `{"interpretation_id": <uuid or null>}` |
   | R5 | `POST /campaigns/{campaign_id}/recommendations` | `CampaignRecommendations.recommend` (server automation) | brief ID | two heads | `{"method": "deterministic" or "ranked", "interpretation_id": <uuid or null>}` |
   | R6 | `POST /shortlists/{shortlist_id}/curations` | `save_shortlist(..., source_shortlist_id=shortlist_id)` (human) | null | `shortlist_version` int | `{"selections": [{"candidate_id", "reason", "support_ids", "acknowledged_unknowns"}], "confirmed": true}` |
   | R7 | `POST /shortlists/{shortlist_id}/discovery-admission` | `AcquisitionTasks.submit_campaign_discovery` (server automation) | null | null | `{}` |
   | R8 | `POST /regeneration-offers/{event_id}/accept` | `CampaignRecommendations.regenerate` (human initiator, server automation producer) | brief ID | two heads | `{"interpretation_id": <uuid or null>}` |
   | R9 | `GET /briefs/{brief_id}` | exact brief version | | | |
   | R10 | `GET /campaigns/{campaign_id}/briefs?cursor=&limit=` | brief history page | | | |
   | R11 | `GET /campaigns/{campaign_id}/shortlists?cursor=&limit=` | shortlist history page | | | |
   | R12 | `GET /interpretations/{interpretation_id}` | `read_interpretation` | | | |
   | R13 | `GET /comparisons/{comparison_id}?synthetic=&cursor=&limit=` | `read_comparison` (governed), one candidate page | | | |
   | R14 | `GET /shortlists/{shortlist_id}?synthetic=` | `read_shortlist` + disposition + ranking assessment (governed) | | | |
   | R15 | `GET /regeneration-offers/{event_id}` | `regeneration_offer` | | | |
   | R16 | `GET /regenerations/{request_id}` | `read_regeneration` | | | |
   | R17 | `GET /briefs/{brief_id}/interpretations?cursor=&limit=` | interpretation history page of one brief | | | |

   - Path IDs are canonical UUIDs; any other value gives 400 `invalid_request` before an owner call.
   - `synthetic` is `true` or `false` (default `false`), at most once. Commands never set `include_synthetic`; it is `false` for every S12 command.
   - The interpretation selection is explicit: R4, R5 and R8 use the human profile when `interpretation_id` is null and the named succeeded interpretation of the same current brief otherwise. Nothing selects an interpretation by default.
   - R5 `payload.method` is required and is `deterministic` or `ranked`, as the person chose. A missing key, `null` or any other value gives 400 `invalid_request`, reason `invalid_recommendation_method`, before an owner call. The server has no default method. R8 has no method field and uses the saved method of the original (AC10).
   - R6 saves only when `payload.confirmed` is `true`. A missing key, `false` or a value that is not a boolean gives 400 `invalid_request`, reason `human_review_acknowledgement_required`, and no row. R6 runs only for the configured human reviewer; when that actor's kind is not `human`, R6 gives 503 `configuration_required`, reason `human_action_required`, and no row. No S12 route lets an agent or automation caller set `confirmed`. S12 adds no agent tool; S14 and S15 own the tools.

2. **AC2 — Command semantics.** (AT §Shared contract; S12 §Failure and recovery.)
   - A command with a new `request_id` saves one record and returns 200 with `kind: "command"`, `content_state: "source_free"`, the `request_id` and `receipt` (AC4).
   - The same `request_id` with the same body returns the original receipt with `receipt.status: "duplicate"` and the original record IDs, also after newer saves and after a server restart. It performs no new assessment, model call or task admission, except R7 (AC9).
   - The same `request_id` with a changed body gives 409 `conflict`, reason `*_request_conflict`, with the rows unchanged.
   - A stale `expected_head` with a new `request_id` gives 409 `conflict`, reason `brief_version_conflict` or `shortlist_version_conflict`, `expected_head` (as sent) and `current_head` (the campaign heads), with the rows unchanged.
   - A failed command leaves the client's draft fields, request ID and heads on the screen (AC13).

3. **AC3 — Error mapping.** Each refused S12 command or read gives the existing error envelope (LR D2) plus the key `reason` (a campaign reason or null). The error code set and `registry.mjs` do not change.
   - 404 `not_found`, `same-read`: every reason that ends in `not_found`, as the installed S10 and legacy mappings do (`brief_brand_not_found`, `campaign_not_found`, `campaign_brief_not_found`, `criteria_interpretation_not_found`, `comparison_not_found`, `shortlist_not_found`, `ranking_assessment_not_found`, `campaign_discovery_completion_not_found`, `campaign_regeneration_not_found`, `completion_event_not_found`).
   - 409 `conflict`, `new-human-request`: `brief_version_conflict`, `shortlist_version_conflict`, `campaign_request_conflict`, `criteria_interpretation_request_conflict`, `comparison_request_conflict`, `shortlist_request_conflict`, `ranking_request_conflict`, `campaign_regeneration_request_conflict`, `campaign_regeneration_unavailable`, `comparison_support_changed`.
   - 409 `conflict`, `exact-local-resume`: `ranking_in_progress_or_uncertain`.
   - 400 `invalid_request`, `new-human-request`: every reason that starts with `invalid_` (including `invalid_brief.*`), `brief_window_requires_timezone`, `brief_product_scope_invalid`, `duplicate_brief_criterion`, `duplicate_known_account`, `duplicate_selected_account`, `selection_not_in_comparison`, `selection_reason_or_support_unavailable`, `selection_requires_relevance_support`, `selection_unknowns_not_acknowledged`, `selection_requirement_not_met`, `selection_support_not_permitted`, `criteria_interpretation_not_executable`, `human_review_acknowledgement_required`.
   - 503 `configuration_required`, `configuration-required`: `human_action_required`, `automation_action_required` and `campaign_task_authority_required`.
   - 503 `unavailable`, `same-read`, reason null: a database error and any reason outside these lists.
   - `reason` is always one value of these lists or null. The client maps each listed reason through one finite map with EN and KO text; an unknown reason shows the `unavailable` text.

4. **AC4 — Receipts.** Each receipt holds only IDs, versions, statuses and codes.
   - R1 `{status: "created"|"duplicate", campaign_id, brief_id, brief_version}`; R2 `{status: "revised"|"duplicate", brief_id, brief_version}`.
   - R3 `{status, interpretation_id, reason}` with the interpretation status (`succeeded`, `blocked`, `invalid`, `refused`, `incomplete`, `meter_failure`, `transport_uncertain`, `stale`, `in_progress`).
   - R4 `{status: "prepared"|"duplicate", comparison_id}`.
   - R5 deterministic: `{status: "generated"|"duplicate", shortlist_id, version, disposition}`. R5 ranked: `{status, assessment_id, shortlist_id (null unless succeeded), version (null unless succeeded), reason, disposition (null unless succeeded)}`. A ranked status other than `succeeded` saves no shortlist and runs no deterministic recommendation. [S12 §Failure and recovery]
   - R6 `{status: "confirmed"|"duplicate", shortlist_id, version}`.
   - R7 `{disposition}`.
   - R8 `{status, regeneration_request_id, successor_shortlist_id (or null), reason}` from `read_regeneration`.

5. **AC5 — Shortlist read (R14).** Governed. `data` holds:
   - the `read_shortlist` keys, with `selected[]` in saved position order (nulls last) and the text cut;
   - `producer` `{actor_id, kind}`, `method_version`, `ordering` and the label key `method_label`: `automated_deterministic_unranked` (deterministic method), `automated_model_ranked` (ranked method), `human_curated` (`human-shortlist-curation-v1`), or `unrecorded` (legacy null method);
   - `selection_summary` (with `empty_reason`), `coverage_assessment` (quantity, relevance, freshness counts, reasons and `support_state`), the ranking assessment metadata (status, reason, configuration method/model identity, no provider handle), `source_shortlist_id`, `successor_shortlist_ids` (regeneration successors and curations that name this revision as source), `current_shortlist_version` and `disposition`;
   - `result_statement` (AC7).
   - Each `selected[]` item has `gaps`: the candidate's unknown list, which always contains `fees` and `audience_geography` while the item is available (S12-A02).
   - The read writes nothing and performs no assessment.

6. **AC6 — Comparison read (R13).** Governed. (S12-A06) Each response is one candidate page of one comparison. Each page is at most 1,048,576 bytes for the largest valid input (50 criteria, each `id` of 100 code points and `label` and `value` of 500 code points, all 4-byte characters; 100 candidates).
   - **Top level, once per page**: `comparison_id`, `campaign_id`, `brief_id`, `brief_version`, `source_mode`, `method_version`, `prepared_by`, `actor_kind`, `prepared_at`, `criteria_interpretation_id`, `criteria_profile_version`; `criteria`: the criteria of the pinned executable profile, each `{criterion_id, label, kind, value, required, operator, unknown_handling, importance}` with the text cut; `coverage`: `retrieval` with the S07 fields `scope_digest`, `scan_bound`, `metadata_inspections`, `candidate_inspections`, `publications_scanned`, `publication_limit`, `publication_limit_reached`, `result_limit_reached`, `member_limit`, `account_limit`, `account_limit_reached`, plus `candidate_count`, `candidate_limit`, `candidate_limit_reached`, `discovery_seed_count`, `ordering` and `ranking`; `next_cursor`; `result_statement` (AC7). The page holds no copy of the executable profile, the knowledge query body or the discovery seeds.
   - **Candidates**: `limit` is 1–23, default 20. A `limit` above 23 gives 400 `invalid_request`. Candidates come in comparison order (`position` ascending), eligible, excluded and deferred alike. `cursor` is the decimal `position` of the last candidate of the previous page (an integer from 0 to 99); `next_cursor` is null on the last page. The union of all pages holds each candidate exactly once.
   - **Candidate item**: `candidate_id`, `position`, `origin`, `support_state`, `assessment`, `account_id`, `account_key` (each of its four field values cut to 100 code points and listed in the item's `truncated_fields` when cut; the S10 inspector read keeps the full key), `judgments` (one per criterion, in `criteria` order, each exactly `{criterion_id, state, review_status, support_ids}`, where `state` is `satisfied`, `not_satisfied_on_evidence` or `unknown`), `unknowns` (the candidate's unknown codes without the `criterion:<id>` entries; a criterion unknown is its judgment with `state` `unknown`), `observation_ids` and `source_dates`. A candidate whose `support_state` is not `available` has `judgments`, `unknowns`, `observation_ids` and `source_dates` null.

7. **AC7 — Result statement.** (S12 §UI reads; AT §Shared contract items 1–10.) R14 and R13 `data.result_statement`:
   - `decision`: R14 `{shortlist_id, version, status, method_label, producer_kind}`; R13 `{comparison_id, method_version, ranking: "unranked"}`.
   - `population`: `{candidate_count, selected_count, excluded_count, deferred_count, empty_reason}` (R13: `selected_count` and `empty_reason` null).
   - `market_coverage`: `{target_market, platforms}` of the pinned brief.
   - `source_coverage`: the AC6 bound fields.
   - `time_window`: `{publication_from, publication_to, max_age_seconds}` of the pinned scope (null when not set).
   - `method_versions`: `{method_version, criteria_profile_version, criteria_interpretation_id, scope_compiler, coverage_profile, ranking_profile}` (null when absent).
   - `evidence`: R14: the sorted exact support IDs (observation, assertion and interpretation IDs) that the result cites and that are available. R13: `{observation_count, assertion_count, interpretation_count}` over the available candidates of the whole comparison; the exact IDs are in each page's candidate items.
   - `uncertainty`: the sorted union of the available candidates' unknown codes (without `criterion:<id>` entries) and the retrieval diagnostics.
   - `freshness`: `{fresh_candidates, stale_candidates, unknown_capture_candidates, checked_at}` (counts null when the coverage support is unavailable).
   - `limits`: the fixed list `["bounded_current_knowledge", "no_audience_fee_or_sales_evidence", "no_creator_availability", "no_campaign_effectiveness", "synthetic_support_excluded"]`, plus `"unranked_order"` for the deterministic method.
   - A withdrawn input sets the affected values to null; the keys stay.

8. **AC8 — History and exact reads (R9–R12, R15–R17).** Source-free.
   - R10 and R11 page by version, newest first. `limit` is 1–50, default 20. `cursor` is the decimal version of the last item of the previous page (an integer from 1 to 2,147,483,647). `next_cursor` is null on the last page. An item holds IDs, version, author (`recorded_by`, `actor_kind`), `recorded_at` and status; R10 items add `objective` and `target_market` (text cut); R11 items add `method_label`, `selection_summary` and `source_shortlist_id`. The S10 overview does not change.
   - R9 returns the exact brief version: original human `document`, `executable_profile` (or null for a legacy brief), `version`, `recorded_by`, `recorded_at`, `current_brief_version`, `interpretations`: at most the 20 newest interpretation outcomes of this brief (ID, status, reason), newest first, with `interpretation_count` (the count of all outcomes of this brief) and `interpretations_truncated` (true when `interpretation_count` is above 20). R9 returns `document.original_input` in full (up to 20,000 code points), with no cut and no `truncated_fields` entry for it. The text cut applies to every other text value of R9 and of all other S12 reads.
   - R17 returns the full interpretation history of one brief in pages: newest first by (`recorded_at`, `id`); `limit` 1–50, default 20; `cursor` is the ID of the last interpretation of the previous page, and an ID that is not an interpretation of this brief gives 400 `invalid_request`; `next_cursor` is null on the last page. An item holds ID, status, reason, `recorded_at` and `finished_at`.
   - R12 returns the interpretation: status, reason, `brief_id`, the generated criteria additions beside the unchanged human criteria, producer `{actor_id, kind: "automation"}`, and `selectable` (true only for `succeeded` on the current brief).
   - R15 returns the offer: event ID, task ID, completion kind, `source_shortlist_id`, current brief and heads, succeeded interpretations of the current brief, saved method (`deterministic` or `ranked`), the action history, and `allowed_actions` with `accept_regeneration` only while the offer is current.
   - R16 returns `read_regeneration`.
   - Brief bounds at the API (R1, R2). The API checks the whole brief document before an owner call. A value or a list above its bound gives 400 `invalid_request`, reason `invalid_brief.<field>`, and no row. The API never cuts brief input.
     - `objective`, `target_market` and each `context` value: at most 2,000 code points. `original_input`: at most 20,000.
     - Criterion `label` and `value`: at most 500. Criterion `id`: at most 100.
     - `catalog_id`, `brand_id`, each product ID and each known-account field (`platform`, `namespace`, `kind`, `native_id`): at most 100. Each platform: at most 50.
     - At most 50 criteria, 50 product IDs, 10 platforms and 100 known accounts. `context` has only the keys `campaign_dates`, `budget`, `currency` and `audience_detail`.
     - With every bound at its maximum, the R9 response is at most 1,048,576 bytes.

9. **AC9 — Save first, then disposition.** (S12 §Owners; S12-A03.)
   - R5 saves the shortlist and commits it before discovery admission.
   - When admission raises any exception (owner code, database error, `OSError`, other `Exception`) after the shortlist commit, R5 returns 200 with the saved shortlist receipt and `disposition: {status: "not_recorded"}`, and `allowed_actions` includes `retry_discovery_admission` with the R7 path. The shortlist row stays.
   - R7 admits the shortlist's coverage need once. A repeated R7, a repeated R5 with the same body, or both, leave exactly one disposition row and at most one task. R7 records an admission only when the disposition is `not_recorded`. In every other state (`not_needed`, `refused`, `submitted`, `not_applicable` for a human revision) R7 returns 200 with the current disposition and changes nothing. R7 never makes a second admission.
   - Approval is not needed to save a shortlist. A disposition `refused` keeps the stored source or cost reason. No S12 route bypasses a source or cost gate.

10. **AC10 — Regeneration.** (S12-A04, S12-A07; S12 §Owners.)
    - Publishing new evidence changes no saved shortlist: R14 of the original returns the same `selected[]` IDs and positions, method, producer and version.
    - A completed coverage discovery task with a usable or partial update gives one completion event and R15 offers `accept_regeneration`. The original shortlist is unchanged.
    - R8 with current heads saves exactly one successor `generated` shortlist with the original saved method. The same R8 again returns the same successor. A second R8 with a new `request_id` and the old heads gives 409 `conflict`, reason `shortlist_version_conflict`.
    - An event has at most one successor. When an R8 of an event has saved a successor, a later R8 of the same event with a new `request_id` and the current heads returns 200 with `receipt.status: "duplicate"`, the first `regeneration_request_id` and the same `successor_shortlist_id`, and saves nothing. R15 of that event then has `successor_shortlist_id` and no `accept_regeneration` action. (S12-A07)
    - A ranked original with no model configuration gives an R8 outcome `blocked` with its reason, no successor and no deterministic result.

11. **AC11 — Withdrawal and governed state.** (S12-A04, S12-A08; S12 §Invariants.)
    - Withdrawal of a selected input: that item keeps its `candidate_id`, `account_key` and position; `reason`, `rationale`, `gaps`, `evidence` are null; `reason_state` is `unavailable`; `review_required` is true.
    - Withdrawal of an unselected input (a comparison candidate that is not in the selection, or a ranked input that a curation removed): the selected items stay unchanged; `coverage_assessment.support_state` is `unavailable` with `inputs` and `result` null; for a ranked original, the ranking assessment has `review_required: true`. 
    - A governed S12 read whose comparison support is all withdrawn returns 200 `content_state: "governed"` with the IDs, versions and positions kept.

12. **AC12 — Eligibility and judgments.** (S12-A02, S12-A05; S12 §Invariants.)
    - A2 (stable identity, no profile fields, one permitted observation) is an eligible candidate.
    - Synthetic support never counts in a comparison or a successor that an S12 command makes. A successor over non-synthetic published interpretations has, for each selected item with such support, the `c-brand` judgment `satisfied` with `support_ids` equal to those interpretation IDs, and `c-product` `unknown` when no supported `product_mention`=P1 claim exists. `c-fee` is `unknown`, `not_assessable`. When the only support for a criterion is synthetic, that judgment is `unknown` with `support_ids` `[]`, and `result_statement.limits` contains `"synthetic_support_excluded"`.
    - An empty eligible set saves an automated revision with `selected: []`, `selection_summary.selected_count` 0 and an `empty_reason`. R6 with `selections: []` and `confirmed: true` saves a confirmed human revision with `selected: []`, `actor_kind: "human"` and `method_label: "human_curated"`.

13. **AC13 — Client screens.** (S12 §UI reads, commands and agent integration; LR D2–D4.)
    - New bundled modules render in the shell region of `GET /`: the brief form (create and revise), the campaign detail with brief and shortlist history, the interpretation view with an explicit "use this interpretation" selection, the recommend action (the person chooses deterministic or ranked; no method is preselected), the comparison view, the shortlist view, the curation dialog (select, order, reasons, empty selection, explicit confirmation; no draft save) and the regeneration offer view.
    - URL query keys beside `locale`, `campaign` and `candidate`: `view` (`new-brief`, `edit-brief`, `interpretation`, `comparison`, `shortlist`, `offer`), `brief`, `interpretation`, `comparison`, `shortlist`, `offer`. Each selection adds one history entry; reload and restart reopen the same screen. A value that is not a canonical UUID shows the not-found text without an API request.
    - Each command uses `createApi.command` with one handle per deliberate submit. A 409 shows the current heads and keeps every draft field, request ID and selection; a reload button reads the current state. A response failure after a possible effect keeps the handle and shows `decisions.uncertain`.
    - The shortlist and comparison views each open one `createFreshness` view (`shortlist:<uuid>`, `comparison:<uuid>`) and render governed values only in its `show` callback. After a support revocation, the first successful revalidation removes the dependent values from the DOM. At `display_valid_until` with no successful revalidation all governed values clear. An older response restores nothing. No source value goes to `localStorage`, `sessionStorage` or IndexedDB.
    - The shortlist view shows: the original human constraints (brief version and criteria), method label and order, producer, per-item support and gaps, quantity/relevance/freshness, the disposition (`submitted`, `refused` with reason, `not_needed`, `not_recorded` with the retry action), and successor links.

14. **AC14 — Locale and catalog.** `catalogs.mjs` adds the `decisions.*` namespace with identical EN/KO keys and placeholders, including one key for each AC3 reason, each unreadable code of E24, each `method_label`, each disposition status, each interpretation and ranking status and each view state. `node tools/check_client.mjs` passes, and removing one KO key of `decisions.*` makes it fail. The EN/KO switch keeps all draft values (CJK and emoji text included) and selected IDs. [LR D3; S12-A08]

15. **AC15 — Legacy retirement after parity.** (S12 §UI reads; S12-A08.)
    - **Parity first.** Before removal, one test for each retired route asserts that the new screen shows the same fields and actions through public HTTP and the client module (list in row E50).
    - **Removed** after parity: `GET /campaigns/new`, `POST /campaigns`, `GET /campaigns/{id}`, `GET /campaigns/{id}/edit`, `POST /campaigns/{id}/briefs`, `POST /campaigns/{id}/interpretations`, `POST /campaigns/{id}/current-comparisons`, `POST /campaigns/{id}/recommendations`, `POST /campaigns/{id}/ranked-recommendations`, `GET /comparisons/{id}`, `POST /comparisons/{id}/shortlists`, `GET /shortlists/{id}`, `GET /inbox/{id}/regenerate`, `POST /inbox/{id}/regenerate`. Each returns 404 at the S12 head.
    - **Kept**: `POST /campaigns/{id}/comparisons` (frozen dataset) with an unchanged body and status; its form moves to the legacy page `GET /campaigns/{id}/dataset-comparison`, and its success redirect goes to `/?campaign=<id>&view=comparison&comparison=<comparison_id>`. The planning routes, `GET /inbox`, `GET /inbox/{id}` and the task routes are unchanged except that their links to removed routes point to the new screen URLs (AC13).
    - **Dropped on purpose**: the draft save action of the legacy curation form. R6 saves only confirmed human revisions. `docs/local-review.md` states this.
    - Existing tests that use a removed route are migrated to the S12 routes in the same commit set, with the same assertions on the owner results. [S12-Q11]

16. **AC16 — Restart and exact reopening.** (S12-A01.) Through public HTTP only: R1, R2, R3, explicit interpretation selection and R5 run; after a server restart R9, R10, R11, R13 and R14 return the same brief documents (`original_input` in full, AC8), profile, interpretation ID, comparison candidates and order, and shortlist positions.

17. **AC17 — Docs and checklist.** Each file states the given behaviour (ASD-STE100):
    - `docs/campaigns.md`: the S12 routes and owner calls, the save-first disposition with `not_recorded` and R7, the regeneration offer route, the explicit interpretation selection.
    - `docs/local-review.md`: the route table (AC1) with envelopes, receipts, reasons and limits; the retired legacy routes and their replacements; the D4 S12 row marked as installed.
    - `docs/user-guide.md`: the campaign journey on the new screens (line 576 area).
    - `docs/architecture.md`: `ReviewWorkspace` (or its successor facade) composes the S12 owner calls and holds no SQL.
    - `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_campaigns/AGENTS.md`, `src/smi_tasks/campaigns/AGENTS.md`: the changed rules (protected paths).
    - `docs/data-model.md` and the ERD: unchanged (no DDL).
    - `docs/client-review-checklist.md`: an S12 section for S25/S35, EN and KO, which is not a build gate.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output | AC |
|---|---|---|---|---|
| E01 | C2.1 | F12; succeeded interpretation I1 that adds criterion `c-topic` (`topic_mention`=T1, not required) and keeps `c-brand`, `c-product` and `c-fee` (ADR 0008: generated criteria only add); R4 with `interpretation_id` I1; R4 with `interpretation_id` null | R13 of the first: `criteria_interpretation_id` I1, `criteria` = `c-brand`, `c-product`, `c-fee`, `c-topic` with the first three equal to the human criteria; `coverage.retrieval.scope_digest` is the same in both comparisons (scope from the human brief) | AC1, AC6 |
| E02 | C2.2 | F12 with W1 `publication_from` after A3's publication date | A3 absent from the comparison; `account_limit_reached` false; candidate count = 3 | AC6 |
| E03 | C2.3 | F12; R5 on W1, then R2 adds required criterion `product_mention`=P2 and R5 again | Second `selected` account set ⊆ first set (here: empty set, `empty_reason` `required_criteria_not_met`) | AC12 |
| E04 | C2.4 | R10 `limit=51`; R10 `limit=0`; R10 `limit=50` | 400 `invalid_request` reason null; 400; 200 | AC8 |
| E05 | C2.5 | F12; ranked R5 with no model route configured | Receipt `status: "blocked"`, reason = the capability reason, `shortlist_id` null; no shortlist row; no deterministic shortlist | AC4, AC10 |
| E06 | C2.6 | C2.6 not applicable: S12 has no graph or seed input | — | — |
| E07 | C2.7 | Campaign with 3 brief versions; R10 with no `limit`, `limit=2`, `limit=50` | 3 items (versions 3, 2, 1), `next_cursor` null; versions 3, 2 with `next_cursor` "2", then with `cursor=2` version 1 with `next_cursor` null; 3 items | AC8 |
| E08 | C2.8 | F12-large (151 publications, A1's publication older than the 150 newest); R4 on W1 | A1 is a candidate; `publications_scanned` ≥ 151; `scan_bound` 5000; `publication_limit_reached` false (S12-A06) | AC6 |
| E09 | C2.8 | Campaign with 21 shortlist revisions; R11 default then `cursor` = `next_cursor` | 20 items (versions 21…2) then 1 item (version 1), `next_cursor` null | AC8 |
| E10 | C2.9 | F12-tiktok; Ranked original; R8 after configuration removed | Outcome `blocked`; no successor; method stays `ranked` | AC10 |
| E11 | C2.9 | F12-tiktok; Curated revision (R6 over a generated source); completion offer for the source; R8 | One successor `generated` revision with the source's saved method; the curation keeps its `source_shortlist_id`; successor `successor_shortlist_ids` link on the source | AC5, AC10 |
| E12 | C2.9 | R13/R14 with `synthetic=true` on a non-synthetic campaign; any command body with `include_synthetic` key in payload | Read: same result as `false`; command: 400 `invalid_request` | AC1 |
| E13 | C2.10 | Worst shortlist: 100 selected items, each human `reason` of 600 code points of `가`, 3 evidence items per candidate | R14 200; each `reason` 500 code points with `truncated_fields: ["reason"]`; body ≤ 1,048,576 bytes; same at `synthetic=false` and `true` | AC5 |
| E14 | C2.10 | Comparison with 3 criteria and 45 candidates; R13 with no `limit`, then `cursor` = `next_cursor` until null; R13 `limit=24`; R13 `limit=0` | Pages of 20, 20 and 5 candidates in `position` order 0–44, `next_cursor` "19", "39", null; `criteria` (3 entries) at the top of each page; each candidate has 3 `judgments` that hold only `criterion_id`, `state`, `review_status` and `support_ids`; each candidate occurs once; `limit=24` and `limit=0`: 400 `invalid_request` | AC6 |
| E15 | C2.10 | Worst brief: every AC8 bound at its maximum with 4-byte characters (`😀`) | R1 200; R9 200, body ≤ 1,048,576 bytes; every value is unchanged, `original_input` included (20,000 code points); no `truncated_fields` in `document` | AC8 |
| E16 | C3.1 | R1 body with nesting depth 33 | 400 `invalid_request`; no campaign row | AC1 |
| E17 | C3.2 | C3.2 not applicable: S12 adds no CLI | — | — |
| E18 | C3.3 | R2 `expected_head` = an integer of 4,301 digits; `-1`; `0`; `true`; `1.0` | 400 `invalid_request` for each; rows unchanged | AC2 |
| E19 | C3.6 | R6 with 101 distinct canonical UUIDs that are not candidates of the source comparison | 400 `invalid_request`, reason `selection_not_in_comparison`; rows unchanged | AC3 |
| E20 | C3.4 | C3.4 not applicable: S12 reads no file path | — | — |
| E21 | C3.5 | R5 payload missing `method`; `method: null`; `method: "Ranked"`; duplicate key `method`; extra key `producer` | 400 `invalid_request` each (reason `invalid_recommendation_method` for the first three); no shortlist; no comparison | AC1 |
| E22 | C3.6 | R1 body of 1,048,577 bytes | 413 `invalid_request`; no row | AC1 |
| E23 | C3.7 | Tamper `shortlist_revisions.coverage_assessment` with: 5000-digit int (both signs); 4300-digit int control; `1e400`; depth 10,000 (control 5,000); boolean in place of a count | R14 200 with `coverage_assessment: {"state": "unreadable", "code": "shortlist_unreadable"}` for the bad values; the control values read normally; no 500 | AC5 |
| E24 | C3.7 | Same tamper set on `shortlist_revisions.selection_summary`, `comparison_drafts.coverage`, `comparison_candidates.body`, `campaign_briefs.document`, `campaign_briefs.executable_profile`, `campaign_ranking_assessments.configuration`, `campaign_regeneration_requests.outcome` | Each affected read returns 200 with the named code (`shortlist_unreadable`, `comparison_unreadable`, `candidate_body_unreadable`, `campaign_brief_unreadable`, `ranking_assessment_unreadable`, `campaign_regeneration_unreadable`) in place of that value; no 500 | AC5, AC6, AC8 |
| E25 | C3.8 | C3.8 not applicable: S12 reads no other language | — | — |
| E26 | C3.9 | C3.9 not applicable: S12 adds no recognition predicate | — | — |
| E27 | C3.10 | R1 with `objective` of exactly 2,000 code points `😀`; with 2,001 | 200 and R9 echoes 2,000 code points unchanged; 400 `invalid_request`, reason `invalid_brief.objective` | AC8 |
| E28 | C3.11 | R10 `cursor` = `2147483648`, a 4,300-digit value, `-1`, `abc`, `1` twice | 400 `invalid_request` each; no row written | AC8 |
| E29 | C4.1 | Each changed public behaviour in AC1–AC16 | The AC17 file states it | AC17 |
| E30 | C4.2 | Limits that docs repeat: 1–50 history limit, 500/2,000 cut, brief bounds, 100 candidates, 5,000 scan bound | `docs/local-review.md` and `docs/campaigns.md` show these values | AC17 |
| E31 | C4.4 | `git grep -n` for "English-only", "legacy form", "/campaigns/new", "/inbox/{id}/regenerate", "S12 owns", "future" in docs/, implementation-roadmap/, src/**/AGENTS.md | Each hit is rewritten to the new screen or listed with the reason to keep it (planning snapshot) | AC17 |
| E32 | C4.5 | Each documented developer command of the S12 sections (check, client check, the checklist commands) | Runs as written; stated outcome holds; `git status` clean | AC17 |
| E33 | C4.6 | `git grep` for every number in this contract (1,048,576; 500; 2,000; 50; 20; 100; 5,000; 2,147,483,647) in docs and planning files | Each hit shows the S12 value or names which bound it states | AC17 |
| E34 | C5.1 | Each AC3 reason | One emitter cited in the owner; one API mapping; one client catalog key; consumer behaviour as AC3 states | AC3, AC14 |
| E35 | C5.2 | An owner `EvidenceError("future_code")` raised in R5 (test owner stub through public construction) | 503 `unavailable`, `reason` null; client shows the `unavailable` text | AC3 |
| E36 | C5.3 | `tools/check_client.mjs` and the AC3 reason map read one finite client map | Removing one reason key from the map makes `check_client.mjs` fail | AC14 |
| E37 | C5.4 | Disposition statuses `not_needed`, `refused`, `submitted` from the task owner and `not_recorded` | R14 and R5 report each unchanged; each has one client key | AC5, AC9 |
| E38 | C5.5 | Candidate support state: R13, R14 and S10 `GET /evidence/candidates/{id}` for the same withdrawn member | All three report the candidate unavailable; one shared owner predicate (`read_comparison` support state) | AC11 |
| E39 | C6.1 | F12-tiktok with the admission fault seam raising `OSError`; callers of `CampaignRecommendations.recommend` (legacy route until removal, R5, regeneration) | R5 and R8 return the saved shortlist with `not_recorded`; the regeneration outcome records the successor ID | AC9 |
| E40 | C6.2 | Every S12 GET route, including after a restart | No row written in any table (row counts before = after) | AC5, AC8 |
| E41 | C6.3 | Each 400/403/409 command refusal (E16, E18, E21, stale heads, CSRF missing, foreign Origin) | Table contents byte-identical before and after | AC2 |
| E42 | C6.4 | F12-tiktok; admission failure after the shortlist commit by the fault seam raising `psycopg.OperationalError`, `OSError`, `RuntimeError`; and by `campaign_task_authority_required` (server automation removed from the campaign authority) | Seam kinds: shortlist row kept; R5 200 with `not_recorded`; R7 then gives `submitted`; one disposition, ≤ 1 task (S12-A03). Authority kind: shortlist row kept; R5 200 with `not_recorded`; R7 gives 503 `configuration_required`, reason `campaign_task_authority_required`, no disposition row | AC9 |
| E43 | C6.5 | Legacy shortlist (null method, order, summary, positions) and a new generated one in one campaign | Legacy R14 `method_label: "unrecorded"`, positions null, `coverage_assessment` null; new one has all values | AC5 |
| E44 | C6.6 | R14 for: available, all support withdrawn, empty selection, unreadable stored JSON | Same envelope keys and `data` keys in all four; `result_statement` has the ten keys in all four | AC5, AC7 |
| E45 | C7 | C7 not applicable: S12 starts no external program | — | — |
| E46 | C8.1 | F12 built only by the real producers named in the definition; task discovery uses the worker with simulated provider I/O | No hand-inserted campaign, publication or interpretation row in any S12 test | all |
| E47 | C8.2 | Expected IDs in E08, E12, AC12 | Literals from the fixture table (A1–A4, I1, P1, B1) or the identity rule; no expected value from an S12 read | all |
| E48 | C8.3 | Every assertion over all `selected[]`, candidates or rows | Also asserts the set is non-empty | all |
| E49 | C8.4 | Each expected value of E01–E74 | One assertion; a near-miss control that drops or changes the value fails | all |
| E50 | C6.1 | Parity list for each removed route (AC15): brief form fields and criteria editor; campaign page brief history, interpretations, actions, shortlist list; comparison page candidates, judgments, curation form; shortlist page items, producer, method, coverage, disposition; regenerate page offer and form | Each field and action is present on the new screen through public HTTP and the client module before the route is removed | AC15 |
| E51 | S12-A01 | R1 → R2 → R3 → select I1 → R5 deterministic → restart → R9, R10, R11, R13, R14 | Same documents, I1, candidate IDs and order, positions | AC16 |
| E52 | S12-A02 | F12 R5 deterministic | A2 eligible and selected; every selected item `gaps` ⊇ {`fees`, `audience_geography`} | AC5, AC12 |
| E53 | S12-A02 | Brief whose required criterion no candidate meets; R5; then R6 with `selections: []` and `confirmed: true` | Automated revision: `selected: []`, `producer.kind` automation, `empty_reason` `required_criteria_not_met`; human revision: `selected: []`, `status` `confirmed`, `actor_kind` human | AC12 |
| E54 | S12-A04 | F12-tiktok; R5; publish a new B1 publication for A4; R14 of the original | Same IDs, positions, version, method; then R8 gives one successor that includes the new support | AC10 |
| E55 | S12-A04 | Stale heads: R8 with `expected_head.brief_version` one below current; R6 with old `shortlist_version` | 409 `conflict`, reason `brief_version_conflict` / `shortlist_version_conflict`, `expected_head` and `current_head` set; rows unchanged | AC2 |
| E56 | S12-A04 | Withdraw support of a deferred (unselected) candidate of a generated shortlist | Selected items unchanged; `coverage_assessment.support_state` `unavailable`, `inputs`/`result` null; `result_statement.freshness` counts null | AC11 |
| E57 | S12-A05 | F12-tiktok; after the original shortlist, the normal owners (`ingest_account`, `CanonicalWriter.apply`, `KnowledgePublications.publish` with `interpretation_ids`) publish a non-synthetic post of A4 with supported interpretation I5 `brand_mention`=B1; the coverage task over `offline-keyword-json` completes; R8 | Successor item A4: `c-brand` `satisfied` with `support_ids` `[I5]`; `c-product` `unknown` | AC12 |
| E58 | S12-A07 | F12-tiktok; Coverage task completes with a usable update; R15; R8; R8 again with the same body | One event; R15 `allowed_actions` has `accept_regeneration`; original unchanged; one successor; the repeat returns the same `successor_shortlist_id` with `status: "duplicate"` | AC10 |
| E59 | S12-A08 | Shortlist view open in the client; withdraw A1's support on the server; trigger focus revalidation | A1's reason, rationale, gaps and evidence nodes are absent from the DOM; IDs and position stay | AC13 |
| E60 | S12-A08 | KO locale; brief draft with `ブランド名 😀 가나다`; switch to EN; submit with a stale head | Draft text, request ID and selection unchanged after the switch and after the 409 | AC13, AC14 |
| E61 | S12-Q1 | `GET /campaigns/{id}/dataset-comparison`; its form posts `POST /campaigns/{id}/comparisons` with dataset `jp-kbeauty`; then `GET /campaigns/{id}` | 200 with the dataset form; 303 with `Location: /?campaign=<id>&view=comparison&comparison=<comparison_id>`; 404 | AC15 |
| E62 | S12-Q3 | R1 with, one at a time: 51 criteria; 11 platforms; a criterion `label` of 501 code points; a known-account `native_id` of 101 code points; a `context` key `fee_notes` | 400 `invalid_request`, reason `invalid_brief.<field>` for each; no campaign row; no value cut | AC8 |
| E63 | S12-Q5 | R7 on a shortlist in each state (`submitted`: F12-tiktok; `refused`: F12 with platform `instagram`, reason `keyword_discovery_unavailable_campaign_platform`; `not_needed`: F12-sufficient; `not_recorded`: the fault seam raising `OSError` once): `submitted`, `refused`, `not_needed`, a human revision, and `not_recorded` sent twice | `submitted`, `refused`, `not_needed`: 200 with the same disposition, task count unchanged; human revision: 200 `not_applicable`; `not_recorded`: the first R7 records one disposition, the second returns it; at most one task in total | AC9 |
| E64 | S12-Q7 | Server built with the reviewer actor seam (`app.actor` of kind `automation`); R6 with `confirmed: true`; the route list of the router at the S12 head | 503 `configuration_required`, reason `human_action_required`, no row; the route list equals the S10 routes plus R1–R17 and contains no tool route | AC1 |
| E65 | S12-Q10 | R6 with `confirmed: false`; with no `confirmed` key; with `confirmed: "true"` | 400 `invalid_request`, reason `human_review_acknowledgement_required`, no shortlist row, `shortlist_version` unchanged | AC1, AC4 |
| E66 | S12-Q9 | Interpretation whose generated criterion `label` has 2,001 code points (simulated Responses output through `interpret_criteria`); R12 | R12 `label` is its first 2,000 code points; that criterion object has `truncated_fields: ["label"]` | AC8 |
| E67 | S12-X1 | R1 with `original_input` of 2,001 code points `가` and a criterion `label` of 500 code points; restart; R9; R10 | R9 `original_input` is all 2,001 code points, no `truncated_fields` for it; R10 item `objective` and R9 `label` unchanged (within their bounds); the same values after the restart | AC8, AC16 |
| E68 | S12-G1 | R1 with an F12 brief plus one criterion whose `id` is 600,000 ASCII `a` characters (body below 1,048,576 bytes) | 400 `invalid_request`, reason `invalid_brief.criterion_id`; no campaign row; the ID is not cut | AC8 |
| E69 | S12-G2 | Largest valid input: 50 criteria, each `id` 100 `😀`, `label` and `value` 500 `😀`; 100 candidates, each with 3 members, 3 support IDs per judgment and account-key fields of 100 `😀`; R13 with `limit=23` until `next_cursor` is null; R13 with no `limit` | `limit=23`: 5 pages (23, 23, 23, 23, 8 candidates), each HTTP 200 and at most 1,048,576 bytes, each candidate once; no `limit`: 200, 20 candidates, at most 1,048,576 bytes | AC6 |
| E70 | S12-G3 | No model route configured; 29,994 outcomes through `CampaignStore.interpret_criteria(campaign_id, brief_id, HUMAN, expected_version=1, request_id=<distinct UUID>)` (each records `blocked`), then 6 R3 calls with distinct request IDs, 30,000 outcomes in total for one current brief; R9; R17 from the first page until `next_cursor` is null | R9: 20 interpretations, newest first, `interpretation_count` 30000, `interpretations_truncated` true, body at most 1,048,576 bytes; R17 first page = the R9 list; the union of all R17 pages = 30,000 distinct IDs, newest first, no repeat | AC8 |
| E71 | S12-G5 | R6 on the current generated shortlist with `selections: []`, the current `shortlist_version`, a new request ID and `confirmed: false` | 400 `invalid_request`, reason `human_review_acknowledgement_required`; no revision row; `shortlist_version` unchanged | AC1, AC4 |
| E72 | S12-G6 | F12-tiktok; R8 of event E with request X saves successor S; R14/R15 give the new heads; R8 of E with request Y and those current heads | 200, `receipt.status` `duplicate`, `regeneration_request_id` X, `successor_shortlist_id` S; no new revision; `shortlist_version` unchanged; R15 of E has no `accept_regeneration` | AC10 |
| E73 | S12-G4 | R1 with `original_input` of 20,000 ASCII `a` characters; server restart; R9 | `document.original_input` is the same 20,000 characters; no `truncated_fields` entry for it | AC8, AC16 |
| E74 | S12-E57 | F12-tiktok; the coverage task over `offline-keyword-json` discovers a synthetic post of A4, and S06 publishes its supported interpretation I6 `brand_mention`=B1; A4 has no non-synthetic B1 support; R8; R14 and R13 of the successor | A4 `c-brand` judgment `unknown` with `support_ids` `[]`; I6 is in no `support_ids` of R13 or R14; R14 `data.result_statement.limits` contains `"synthetic_support_excluded"` | AC12 |

## Interfaces touched

- `smi_review`: `ReviewWorkspace` (or a sibling facade) gains the S12 reads and commands; `app.py` loses the retired legacy branches; `views.py`, `inbox_views.py` lose the retired pages; links in `planning_views.py`, `task_views.py`, `inbox_views.py` change.
- `smi_review.api`: new routes and parsers; the error envelope gains `reason` (closed list, AC3). `codes.py` and `registry.mjs` unchanged.
- `smi_review/static/client`: new decision modules; `catalogs.mjs` `decisions.*`; `navigation.json` prefixes unchanged.
- `smi_campaigns`: paged history reads (`brief_page`, `shortlist_page`) in `reads.py`; text-safe decoding of the JSON columns that the S12 reads decode (E23, E24). No change to recommendation, ranking or curation semantics.
- `smi_tasks.campaigns`: `CampaignRecommendations.recommend` returns the saved shortlist with `not_recorded` when admission raises; a public admission retry for R7.
- Tables: none added or changed. Code lists: the AC3 reason list (API side only), `method_label`, disposition `not_recorded`.
- Docs: AC17.

## Out of scope

- C2 known issues of other tickets; S10 overview list sizes (unchanged).
- New audience, fee, availability or sales evidence; portfolio scenarios.
- Retirement of the frozen-dataset comparison route (it moves to `GET /campaigns/{id}/dataset-comparison`, AC15); planning (S30); the inbox list and detail pages (S29); task progress screens (S13).
- Any agent tool (S14 and S15 own tools); hosted identity.
- Live provider calls and the human browser checklist execution (S25/S35).

## Risk flags

- Migration/DDL: none expected.
- Auth/secrets/credentials/live provider: no; model calls use the existing simulated Responses path; actors stay trusted local construction.
- Public /api/v1 change: yes — 8 commands and 9 reads (R17 is the paged interpretation history; R13 is paged); the error envelope key `reason` with a closed list; the error code registry unchanged. One legacy HTML page is added: `GET /campaigns/{id}/dataset-comparison`.
- tools/check.py, CI, agent config, protected files: yes — five AGENTS.md files (AC17); `codes.py`, `generate_client_registry.py` and `check_client.mjs` unchanged.
- Existing tests: migration of tests that use removed legacy routes (AC15) edits tests that exist at the ticket base; this needs the product owner's approval. [S12-Q11]
- Lane: full (S12-L).
- Expected product diff: L — about 2,500–4,000 lines of product code, client and tests.
