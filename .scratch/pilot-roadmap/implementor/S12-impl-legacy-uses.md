# S12 — legacy route uses in tracked tests and src (map, no edits)

Base: `integration/pilot-roadmap` @ e0b6ded. Retired = the 14 AC15 routes. "Frozen redirect" = `POST /campaigns/{id}/comparisons` Location, today `/comparisons/<id>`, after S12 `/?campaign=<id>&view=comparison&comparison=<id>`.

Shorthands used below:
- `cmd(R, target, head, payload)` = JSON `{"request_id": uuid, "target": target, "expected_head": head, "payload": payload}` to `/api/v1/...` with `X-CSRF-Token` (in-process: `app.csrf`; subprocess server: `GET /api/v1/bootstrap` → `data.csrf_token`) and `Origin`. Helper to reuse: `tests/test_client_foundation.py:29 exchange` (already used by test_workspace_http / gf3 / gf5).
- heads2 = `{"brief_version": b, "shortlist_version": s}`.
- Owner = direct store call, no HTTP.

Generic test helpers in `tests/test_review.py` (kept; not legacy-only): `Forms` :33, `form` :95, `request` :99, `running` :112. Legacy-only wrappers:

| helper | line | wraps | callers |
|---|---|---|---|
| `start(review, objective)` | test_review.py:130 | GET /campaigns/new → form → POST /campaigns; returns Location `/campaigns/<id>` | 2 (prepare :142, test_escaped_data :363) |
| `prepare(review)` | test_review.py:141 | start + GET /campaigns/<id> (form source) + POST /campaigns/<id>/comparisons (kept) ; returns (campaign_path, frozen Location) | 6: test_review :172 :300 :318 :335; test_monitoring_planning :307 :327 |
| `chosen_form(review, comparison_path)` | test_review.py:152 | GET /comparisons/<id> → form `/comparisons/<id>/shortlists`; `comparison_path.rsplit("/",1)[1]` | 6: test_review :177 :301 :319 :336; test_monitoring_planning :308 :328 |

Owner-level helpers (no HTTP, no change): `test_campaign_coverage.journey`:9 / `recommend`:21 (also used by test_campaign_regeneration, test_source_selection_campaign), `test_recommendations.recommend`:14 (used by test_shortlist_curation), `test_current_comparisons.current_campaign`:16 / `prepare`:29 (used by 7 files), `test_shortlist_curation.curate`:15, `test_criteria_interpretation.configured`:55 / `interpret`:76, `test_campaign_regeneration.completed_discovery`:12, `test_monitoring_planning.planning`:50 / `insight`:43, `test_pilot_configuration.shipped_server`:75 (subprocess; needs bootstrap CSRF for /api/v1 commands).

## 1. Per approved file

### tests/test_review.py — 59 lines, 11 tests + 3 helpers

| line | test | retired route / link | does / asserts | replacement |
|---|---|---|---|---|
| 132-138 | `start` | GET /campaigns/new, POST /campaigns, Location | default form + objective/target_market/known_accounts; 303 | R1 `POST /api/v1/campaigns` cmd(null,null,{brief}) → `receipt.campaign_id`; return id, not a path |
| 144-149 | `prepare` | GET /campaigns/<id> (form source); frozen redirect parsed by caller | dataset form → kept POST; 303 | GET `/campaigns/<id>/dataset-comparison` for form; keep POST; parse `comparison` query key from Location (`parse_qs(urlsplit(loc).query)['comparison'][0]`) |
| 154-156 | `chosen_form` | GET /comparisons/<id>, form /comparisons/<id>/shortlists | reads form + owner read_comparison | owner `read_comparison` (or R13) for candidate; build R6 selections list `{candidate_id, reason, support_ids, acknowledged_unknowns}` |
| 173-176 | test_browser_forms_create_prepare_save_confirm_and_reopen_after_process_restart | GET /comparisons/<id> | HTML: "Rule-based draft", "provisional", "Original captions and provenance", "Translation pending", "Open original source", native_id, "both" | R13 `GET /api/v1/comparisons/<id>` fields (parity target) |
| 179-183 | same | POST /comparisons/<id>/shortlists action=draft; GET /shortlists/<id> | 303; HTML "CITED_HUMAN_REASON", "named-reviewer" | Draft dropped (AC15). First save of a frozen comparison has no source shortlist, so R6 cannot apply: owner `app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=False, expected_version=0, request_id=..)`; R14 for reading |
| 185-192 | same | GET /comparisons/<id>?shortlist_id=, POST …/shortlists confirm | prefilled selected/reason; 303 | R6 `POST /api/v1/shortlists/<draft_id>/curations` cmd(null, 1, {selections:[…], confirmed:true}) → `receipt.shortlist_id`; owner asserts 194-198 stay |
| 206-209 | same | GET /shortlists/<id> on restarted subprocess | 200; HTML "CITED_HUMAN_REASON", "confirmed", recorded_at/by, "Shortlist revision 2" | R14 `GET /api/v1/shortlists/<id>` on restarted process (status, version 2, recorded_at/by, reason) |
| 220-232 | test_campaign_form_policy_preserves_origin_and_creation | GET /campaigns/new, POST /campaigns, GET Location | Referrer-Policy same-origin on GET and POST; null Origin accepted under no-referrer; HTML objective | R1 with `Origin` (+ `Sec-Fetch-Site: same-origin`) on 127.0.0.1/localhost; `Referrer-Policy` header on R1 response and on `GET /`; R9 / `GET /api/v1/campaigns/<id>` for objective. Null-Origin form rule has no JSON analogue: decide |
| 245-255 | test_http_rejections_offer_trusted_recovery_navigation | GET /campaigns/new, POST /campaigns; href `{url}/campaigns/new` | Host/Origin null → 403, JSON → 415, bad/zero length → 400/413; HTML "This request was not saved", recovery links | Recovery page is generic (views.py:107 `request_error`): post to a kept form route (e.g. `/knowledge/questions` or `/campaigns/<id>/plans`); change href assertion to the new "Create a brief" URL (`/?view=new-brief`) |
| 261-269 | test_invalid_brief_is_visible_and_preserves_human_inputs | GET /campaigns/new, POST /campaigns | 422 "Action needs attention"; HTML keeps KEEP_THIS_EDIT; no campaign | R1 with field missing → 400 `invalid_request`, reason `invalid_brief.<field>`; no row. Input preservation = client (AC13/E60) |
| 275-295 | test_http_boundary_rejects_foreign_or_forged_decision_writes | GET /campaigns/new, POST /campaigns | host/origin/null/cross-site/csrf/actor/json → 403/415/422; no row | R1: foreign Host/Origin/cross-site → 403; bad CSRF → 403 `csrf_required`; extra body key `actor` → 400; `json` attack inverts (form content type → 415). Owner `list_campaigns` empty stays |
| 300-312 | test_http_retry_and_stale_save_preserve_edits_without_overwriting | prepare; POST …/shortlists ×2 concurrent; stale POST 409; form re-render; Location parse | one Location; 409 "PRESERVE_CONFLICT_EDIT", "shortlist_version_conflict"; expected_version ["0"] | First save from frozen comparison: owner save_shortlist (see 179). For R6 retry semantics: concurrent identical R6 → same `shortlist_id`; stale R6 new request_id → 409 `shortlist_version_conflict`, `error.expected_head/current_head`; owner assert 312-313 stays |
| 321-330 | test_confirmation_requires_reviewer_acknowledgement_and_current_brief | POST …/shortlists w/o reviewed; GET /campaigns/<id>/edit; POST /campaigns/<id>/briefs; POST …/shortlists | 422 `human_review_acknowledgement_required`; 303 revise; 409 `brief_version_conflict` | R6 `confirmed` missing → 400 reason `human_review_acknowledgement_required`; R2 `POST /api/v1/campaigns/<id>/briefs` cmd(null, 1, {brief}); then save → 409 brief conflict (owner save_shortlist if no source shortlist) |
| 337-354 | test_withdrawal_hides_captions_and_saved_or_submitted_reasons | POST …/shortlists; GET /shortlists/<id>; POST …/shortlists | HTML hides reason/caption, "Review required", reviewer + native_id; 422 no echo | owner save; R14 after revoke (reason null/withheld, `review_required`); R6 with caption reason → 422/400 without echo; DB row assert 356-358 stays |
| 363-365 | test_escaped_data_and_fixed_asset_routes | start; GET /campaigns/<id> | HTML escapes `<img` objective | R1 + `GET /api/v1/campaigns/<id>` JSON returns raw value; escaping is client (textContent). Also imports `marked_caption` from views.py:25 — breaks if comparison/shortlist view helpers are deleted |
| 395-396 | test_missing_setup_is_sanitized_and_empty_workspace_guides_loading | GET /campaigns/new | 200 "Offline sample setup" (views.py:127 `empty_inputs`) | new brief screen empty-inputs state via `/api/v1/campaigns` `inputs.catalog_count == 0`; or move "Offline sample setup" to `GET /` |
| 401-439 | test_structured_profile_http_create_revise_conflict_and_restart | GET /campaigns/new, POST /campaigns, GET /campaigns/<id>, GET /campaigns/<id>/edit, POST /campaigns/<id>/briefs ×2, GET /campaigns/<id> after restart | form has original_input; HTML escaped original, `structured-caption-criteria-v1`, `unranked-caption-comparison-v1`, `descriptive_only`, "relevance", "Original marketer input", executable_profile brief_id; revise 303; stale 409 `brief_version_conflict` + preserved request_id/expected_version/original_input/criterion_0_id; restart HTML | R1 → R9 `GET /api/v1/briefs/<brief_id>` (document.original_input, executable_profile) → R2 → R2 stale → 409 `error.expected_head`=1 / `current_head`=2; R10 history after restart. Form-preservation asserts → client (E60); owner asserts 440-443 stay |

Not affected: :170 and :394 assert "Create a brief" text on `GET /` (kept; text only). test_listing_interfaces :373.

### tests/test_recommendations.py — 14 lines, 2 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 101-106 | test_http_recommends_and_saves_with_server_producer_without_review_then_reopens | GET /campaigns/<id> | "Recommend and save automatically"; form | R5 `POST /api/v1/campaigns/<id>/recommendations` cmd(brief_id, heads2(1,0), {method:"deterministic", interpretation_id:null}) |
| 107-109 | same | POST …/recommendations forged actor/recorded_by/confirmed/origin | 422 `invalid_form` | R5 with extra payload/top-level key → 400 `invalid_request` |
| 110-121 | same | POST, Location /shortlists/<id>, GET /shortlists/<id>, replay Location | HTML "generated", "local-rule-preparation", "automation", no "Human inclusion reason"/"Acknowledged unknowns", "Deterministic inclusion rationale", "Explicit gaps", `current-kb-deterministic-shortlist-v1`, "unranked", escaped account; replay same Location | `receipt.status generated`, `shortlist_id`; R14 fields; replay → `status duplicate`, same `shortlist_id` |
| 123-125 | same | GET /shortlists/<id> after restart | "local-rule-preparation" | R14 on new ReviewApp; owner asserts 125-127 stay |
| 324-335 | test_stale_http_request_preserves_exact_profile_brief_heads_and_retry_identity | GET /campaigns/<id>, POST …/recommendations stale | 409 `brief_version_conflict`; re-rendered form keeps request_id/brief_id/interpretation_id/heads | R5 with I1 after revise → 409, `error.expected_head`/`current_head`; field preservation = client |

### tests/test_ranked_recommendations.py — 20 lines, 2 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 97-109 | test_http_ranked_save_protects_authority_and_reopens_escaped_provenance_after_restart | GET /campaigns/<id>, POST …/ranked-recommendations (forged task_approval 422, evil Origin 403, bad csrf 422), Location /shortlists/ | 303 | R5 cmd(brief_id, heads2(1,0), {method:"ranked", interpretation_id:null}); extra key → 400; Origin → 403; CSRF → 403; `receipt.status succeeded`, `shortlist_id` |
| 110-114 | same | GET /shortlists/<id>, replay Location | "Validated LLM assessment order", "Generated relative-fit judgment", not "Deterministic and unranked", escaped original | R14 `ranking_assessment` / method_label fields; replay → duplicate same id; `transport.calls == 1` stays |
| 116-119 | same | GET /shortlists/<id>, GET /campaigns/<id> after restart | "Validated LLM assessment order"; "succeeded", `synthetic-model-revision-v1` | R14; ranking assessment status via R14 / campaign detail |
| 502-517 | test_http_unavailable_outcome_and_stale_form_retain_exact_retry_identity | GET /campaigns/<id>, POST ranked ×2, stale POST | campaign HTML "Model ranking assessment · blocked", `model_route_unavailable`; one assessment; 409 + preserved fields | R5 ranked → `status blocked`, `reason model_route_unavailable`, `shortlist_id null`; replay duplicate; owner count 510 stays; stale → 409 heads |

### tests/test_campaign_coverage.py — 14 lines, 3 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 52-59 | test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_restart | GET /campaigns/<id>, POST …/recommendations (6 forged keys 422), 303 | form + Location | R5 deterministic; forged keys → 400; ReviewApp needs `offline_route` |
| 60-69 | same | GET /shortlists/<id> | "Campaign coverage", `insufficient_quantity`, "Supported candidates", "0 / 3 required", "Candidates with supported literal relevance", "Candidates with recent known captures", "Exact coverage profile and input references", `supported-campaign-coverage-v1`, "No accounts selected", `/tasks/<task_id>` link | R14 coverage + `disposition {status submitted, task_id}`; task page `/tasks/<id>` kept (:70-71) |
| 72-74 | same | replay POST Location; GET /shortlists/<id> after restart | same Location; task link | R5 replay duplicate; R14 `disposition.task_id` |
| 260-261 | test_worker_cost_refusal_remains_waiting_beside_the_original_shortlist | GET /shortlists/<id> | "No accounts selected", `cost_allowance_exhausted` | R14 (`selected: []`, disposition/task progress reason); `/tasks/<id>` :262 kept |
| 381-388 | test_http_unconfigured_discovery_shows_refusal_beside_saved_supported_result | GET /campaigns/<id>, POST …/recommendations, GET Location | "No accounts selected", "refused", `offline_task_route_unconfigured` | R5 → `receipt.disposition {status refused, reason offline_task_route_unconfigured}`; owner assert 389 stays |

### tests/test_criteria_interpretation.py — 25 lines, 2 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 320-325 | test_browser_inspects_generated_profile_before_explicit_comparison_and_blocks_forged_authority | GET /campaigns/<id> | form; "Interpret natural-language criteria" | — |
| 326-331 | same | POST …/interpretations forged 422, evil Origin 403, ok 303, Location == campaign path | | R3 `POST /api/v1/campaigns/<id>/interpretations` cmd(brief_id, 1, {}); extra key → 400; Origin → 403; `receipt.status succeeded`, `interpretation_id` |
| 332-336 | same | GET /campaigns/<id> | "Model-generated interpretation", "succeeded", escaped original_input, interpretation_id, `synthetic-responses-model-v1` | R12 `GET /api/v1/interpretations/<id>` / R17; R9 for original_input |
| 338-345 | same | form `/campaigns/<id>/comparisons` from campaign page (kept POST, frozen); frozen redirect `rsplit('/')`; GET /comparisons/<id> "model_generated" | | form from `/campaigns/<id>/dataset-comparison`; parse `comparison` query key; R13 `criteria_interpretation_id` / provenance. Or R4 with interpretation_id (current-KB) if dataset not essential |
| 346-351 | same | replay POST interpretations 303; restart GET /campaigns/<id> | `len(transport.calls)==1`; "succeeded", model, "Model route unavailable" | R3 replay → duplicate; R12/R17 after restart; "Model route unavailable" = capability read (bootstrap/allowed_actions) |
| 361-379 | test_browser_unavailable_route_and_stale_form_keep_exact_retry_context | GET /campaigns/<id>, POST interpretations stale 409 + preserved form, retry 303, HTML "blocked" `model_route_unavailable`, replay | owner asserts 377-380 | R3 stale → 409 `brief_version_conflict` heads; R3 → `status blocked`, `reason model_route_unavailable`; replay duplicate |

### tests/test_current_comparisons.py — 13 lines, 3 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 104-109 | test_http_prepares_current_support_without_a_dataset_and_reopens_after_restart | GET /campaigns/<id> | "Compare current knowledge"; csrf scraped | — (CSRF from `app.csrf`) |
| 110-117 | same | POST …/current-comparisons (invalid request_id + `actor` → 422; ok 303) | | R4 `POST /api/v1/campaigns/<id>/comparisons` cmd(brief_id, 1, {interpretation_id:null}); non-UUID request_id / extra key → 400 |
| 118-131 | same | Location /comparisons/<id>; GET (and after restart+revoke) | escaped account, `current-kb-caption-comparison-v1`, "Actual retrieved support manifest", observation id, `not_assessed`, `source_as_of_unknown`, `local-rule-preparation`, "seed-only"; after revoke "Support unavailable or requires review", no "example.test" | R4 `receipt.comparison_id` → R13 fields; owner assert 133 stays |
| 180-182 | test_published_caption_rules_apply_exclusions_without_promoting_language_or_pr_to_facts | GET /comparisons/<id> | "Original captions and provenance", `source_assertion_id` | R13 candidate evidence item ids |
| 351-365 | test_stale_current_comparison_form_preserves_exact_brief_profile_and_retry_identity | GET /campaigns/<id>, POST …/current-comparisons stale | 409; preserved request_id/brief_id/interpretation_id | R4 with I1 after revise → 409 heads; owner assert 365 stays |

Note: test_current_comparisons :211 test is imported by tests/test_lock_coordination_isolation.py:14 — owner-only, unaffected.

### tests/test_shortlist_curation.py — 30 lines, 4 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 53-61 | test_http_successor_form_keeps_generated_order_and_saves_explicit_human_order_without_review | GET /comparisons/<id>?shortlist_id=, form /comparisons/<id>/shortlists | source_shortlist_id, generated selected order, positions 1..3 | R14 of source (order/positions) → build R6 selections |
| 63-77 | same | POST action=draft, GET /shortlists/<id>, replay | 303; HTML "draft", "actual-curator", `human_selected_order`, source id, escaped reason; same Location | R6 saves only confirmed: `POST /api/v1/shortlists/<orig>/curations` cmd(null, 1, {selections:[third, first], confirmed:true}). Owner asserts 79-81 (`status == 'draft'`) conflict with R6 → keep owner `curate(..., confirmed=False)` for draft or change assert (owner assert — needs decision) |
| 102-121 | test_withdrawn_support_cannot_reenter_curation_or_error_forms_and_retry_never_rebuilds_reasons | GET comparison?shortlist_id, POST draft 422 after revoke (no sentinel echo, preserved fields), retry draft 303, Location parse | | R6 with sentinel after revoke → 422/400 `selection_reason_or_support_unavailable`, body has no sentinel; retry R6 without reason → `receipt.shortlist_id`; owner asserts 122-127 stay |
| 209-237 | test_curation_form_rejects_authority_and_invalid_order_and_preserves_stale_edits | GET comparison?shortlist_id; POST with 8 forged keys 422, foreign Origin 403, bad csrf 422, confirm w/o reviewed 422, invalid order 422, stale 409 + preserved | | R6: extra keys → 400; Origin → 403; CSRF → 403; `confirmed` missing → 400 `human_review_acknowledgement_required`; order = selections list order (positions gone; `invalid_selection_order` has no R6 analogue, e.g. duplicate candidate → 400); stale → 409 `shortlist_version_conflict`; owner assert 237 stays |
| 320-327 | test_display_denial_applies_to_new_copied_human_reasons_and_recoverable_forms | GET comparison?shortlist_id; POST draft with denied reason | 422 no echo; preserved source_shortlist_id | R6 with reason → 422/400 no echo; owner assert 328 stays |

### tests/test_campaign_regeneration.py — 40 lines, 7 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 52-54 | test_campaign_completion_offers_exact_regeneration_without_changing_saved_history | owner value `regeneration_href == '/inbox/<id>/regenerate'` | owner assertion (CompletionInbox) | If notifications store :90 changes to the new screen URL (`/?campaign=<cid>&view=offer&offer=<event_id>`), this owner assertion changes → decide (alternative: keep store value, rewrite link only in inbox_views) |
| 102-125 | test_http_restart_journey_requires_action_preserves_history_and_rejects_forged_authority | GET /inbox (contains action link), GET /inbox/<id>/regenerate ("Regenerate and save successor", "Deterministic and unranked", brief_id, heads 2/1), POST forged ×8 → 422, evil Origin/Host → 403, bad csrf 422, ok 303 → /shortlists/, replay same | | `/inbox` contains new offer URL; R15 `GET /api/v1/regeneration-offers/<event_id>` (`data.campaign.brief_id`, `brief_version` 2, `shortlist_version` 1, `method`); R8 `POST /api/v1/regeneration-offers/<event_id>/accept` cmd(brief_id, heads2(2,1), {interpretation_id:null}); extra keys → 400; Origin/Host → 403; CSRF → 403; `receipt.successor_shortlist_id`; replay duplicate |
| 127-135 | same | GET /shortlists/<succ>, /shortlists/<orig>, /campaigns/<id> history contains both, GET regenerate page (actor + saved link), replay with new csrf | | R14 both 200; R11 `GET /api/v1/campaigns/<id>/shortlists` has both ids; R15/R16 shows initiator + successor; R8 replay → same successor. Owner asserts 135-138 stay |
| 148 | test_notification_offers_only_actual_usable_published_campaign_updates | owner `bool(regeneration_href)` | truthiness | survives any non-null href |
| 215-236 | test_stale_http_action_preserves_retry_context_and_recovers_with_new_current_request | GET regenerate form; POST stale 409 `<x>_version_conflict` + preserved fields + "Reload current context for a new request"; fresh form; POST 303; Location parse | | R15 heads → R8 stale → 409 `error.expected_head/current_head`; R15 again → R8 new request_id → `successor_shortlist_id`; owner asserts 235-236 stay |
| 246-265 | test_unavailable_publication_withholds_offer_and_source_wording_on_action_and_errors | GET regenerate form or GET /campaigns/<id> form `/campaigns/<id>/recommendations` (display_denied branch, form fields reused for POST regenerate); loop GET /inbox, /inbox/<id>, regenerate (no secrets, no "Offer to regenerate"/"Regenerate and save successor"); POST 422 `campaign_regeneration_unavailable` no echo, preserved request_id | | build R8 body from owner reads (brief_id, heads 1/1); `/inbox` + `/inbox/<id>` kept (no offer link); R15 → unavailable/404 without source text; R8 → 422/400 reason `campaign_regeneration_unavailable`, no echo; owner asserts 266-267 stay |
| 377-396 | test_http_recovers_exact_interrupted_action_after_restart_without_appending_another_successor | GET regenerate form; POST → 503 (trigger); restart GET regenerate "Reopen exact request" + recovered form fields; POST 303; GET Location | | R8 → 503 `unavailable`; after restart R16 `GET /api/v1/regenerations/<request_id>` shows in-flight/uncertain; R8 same request_id+body → same successor; R14 200; owner asserts 384, 397 stay |
| 414-418 | test_offer_shows_current_human_needs_and_generated_profile_provenance_before_selection | GET /inbox/<id>/regenerate | "Original marketer input", "Saved executable profile", escaped original_input, interpretation_id, "Exclude PR", "Prefer skincare", `synthetic-model-revision-v1`, `campaign-criteria-responses-v1` | R15 `data.campaign.interpretations` + R9 brief/profile + R12 interpretation provenance |

### tests/test_operator_commands.py — 8 lines, 1 test

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 391-405 | test_command_created_model_controls_enable_shipped_three_journeys | (subprocess `shipped_server`) GET /campaigns/<id>, POST …/interpretations 303, GET again, POST …/ranked-recommendations with interpretation_id 303, Location parse | owner asserts 397-411 | CSRF from `GET /api/v1/bootstrap`; R3 cmd(brief_id,1,{}); R5 cmd(brief_id, heads2(1,0), {method:"ranked", interpretation_id:I}) → `receipt.shortlist_id`; owner asserts stay |

### tests/test_pilot_configuration.py — 13 lines, 2 tests

| line | test | route | does / asserts | replacement |
|---|---|---|---|---|
| 142-156 | test_shipped_file_server_runs_three_simulated_journeys_with_exact_support | same as operator_commands 391-405 | owner asserts 157-162 | same as above |
| 334 | test_catalog_default_change_preserves_older_brief_and_new_form_defaults | GET /campaigns/new contains `new-default-catalog` | HTML default catalog (app.py:170 `default_catalog_id`) | no /api/v1 read exposes `default_catalog_id` today (workspace.py:206 has only `catalog_count`): the new brief screen needs one (bootstrap or index `inputs`) |
| 335-338 | same | GET /campaigns/<id>, POST …/interpretations 303 | owner assert 339 | R3 cmd(brief_id,1,{}) |

### tests/test_monitoring_planning.py — 6 lines, 2 tests

| line | test | route | replacement |
|---|---|---|---|
| 307-309 | test_independent_investigation_and_campaign_planning_http_paths | `prepare` + `chosen_form` + POST /comparisons/<id>/shortlists | after test_review helpers change: campaign_id from R1; first shortlist via owner `save_shortlist` (frozen comparison has no source shortlist) or R5 + R6; planning paths 310-321 kept but need `"/campaigns/" + campaign_id` |
| 327-329 | test_note_error_page_does_not_echo_withdrawn_source_text | same | same; planning/notes 330-341 kept |

### tests/test_workspace_http.py — 4 lines, 2 tests

| line | test | route | replacement |
|---|---|---|---|
| 170 | test_home_is_the_new_index_and_legacy_routes_stay | `href="/campaigns/new"` on `GET /` (views.py:138) | new create link (`/?view=new-brief`) |
| 172-173 | same | GET /campaigns/<id>, /comparisons/<id>, /campaigns/new → 200 | invert to 404 for the three, plus `GET /campaigns/<id>/dataset-comparison` → 200 (E61); test name says "legacy routes stay" |
| 246-247 | test_root_index_is_not_marked_english | GET /campaigns/new as sample legacy page: `class="legacy-content" lang="en"`, `data-i18n="shell.legacyNote"` | use another kept legacy page (`/campaigns/<id>/dataset-comparison`, `/inbox`, `/knowledge/questions`) |

### tests/client/workspace.test.mjs — 2 tests

| line | test | route/link | replacement |
|---|---|---|---|
| 113 | 'detail: actions, candidates entry point, URL push, Back and not-found states' (:108) | asserts detail link `/campaigns/${A}/edit` (workspace.mjs:203, `revise_brief`) | `/?campaign=${A}&view=edit-brief` (AC13 keys); `/campaigns/${A}/planning` stays |
| 359-365 | 'detail links to the campaign page that holds the comparison and recommendation actions' | link `/campaigns/${A}` + text `campaigns.openPage` (workspace.mjs:202) | remove/rewrite: detail screen now holds actions; assert R9-backed actions or the `dataset-comparison` link |

### tests/client/http-integration.mjs — 2 uses

| line | does | replacement |
|---|---|---|
| 20-29 | fetch `/campaigns/new`: CSP `connect-src 'self'`, `legacy-content lang="en"`, controls `original_input`, `target_market`, `request_id` kept across locale switch | another kept legacy form page with a text control + `request_id` (e.g. `/knowledge/questions`, `/campaigns/<id>/dataset-comparison` needs a campaign id the script does not have; argv gives only origin) |
| 37 | `startShell(..., pathname: '/campaigns/new')` | same new page path |

Run by tests/test_client_foundation.py:77 (expects stdout line and `len(calls)==2`; no change needed if the script output stays).

### tests/test_completion_inbox.py — 0 uses

:51 `/inbox/<id>` and :54-65 `/inbox`, task, publication links are kept routes. Events come from `setup_task` (no campaign discovery, no regenerate link). :192 drops `campaign_regeneration_requests` table only.

## 2. Uses OUTSIDE the 15 approved files

Direct calls to a retired route, retired href/Location assertion or frozen redirect: **none**.

Checked: `git grep` over all tracked `tests/**` (.py/.mjs) for every retired path, `/campaigns/` + id (f-string, `+`, template), `/comparisons`, `/shortlists`, `/regenerate`, `regeneration_href`, `Location` followers, `_campaign_page`/`_comparison_page`/`_brief_page`/`_regeneration_page`/`brief_from_form`/`selections_from_form` (no test calls them), cross-file helper imports.

False positives / indirect dependencies (no edit needed, verify only):
- tests/test_workspace_inspector.py:123-330, 1057-1143; test_workspace_gf1/gf2/gf3/gf4/gf5; test_workspace_current.py:31 — `get(app, '/campaigns...')` prefixes `/api/v1` (test_workspace_inspector.py:29-30).
- tests/test_workspace_inspector.py:717 — `'http://127.0.0.1:8765/campaigns/new'` is sample data for `source_link` URL validation.
- tests/test_tasks.py:190-199, 591-632 — `/campaigns/<id>/tasks(/new)` kept task routes.
- tests/test_assistant_enrichment.py:96, 213 — `/inbox/` and `/inbox/<id>` kept.
- tests/client/workspace.test.mjs:44-360 `'/campaigns'`, `` `/campaigns/${A}` `` keys are api.read paths (relative to /api/v1).
- tests/test_client_foundation.py:77 runs tests/client/http-integration.mjs.
- tests/test_h1_guard.py:80 lists tests/client/http-integration.mjs as an R60 protected fixture: any edit trips `TEST_CHANGE` in tools/check_test_integrity.py (as do assertion edits in all 15 files → ASSERTION_CHANGE); owner approval must arrive through the trust channel.
- tests/test_workspace_inspector.py:899-905 asserts docs/local-review.md keeps `'both comparison modes, frozen-dataset and current-knowledge'` and S10 route text — constrains the docs rewrite.
- tests/test_lock_coordination_isolation.py:14,16 import owner-only tests from test_current_comparisons / test_recommendations (unaffected).
- tests/test_source_selection_campaign.py:8, test_pilot_evaluation.py:8, test_s07_r1/r2_fixes, test_workspace_current imports — owner-level helpers only.

## 3. Tests asserting HTML of retired pages (parity targets, E50)

- **GET /campaigns/new (brief form)**: default controls incl. `original_input`, `target_market`, `objective`, `known_accounts`, `platforms`, `criterion_0_label`, `criterion_0_id`, `criterion_0_required`, `request_id`, `csrf`, `catalog_id` default = configured `new-default-catalog` (test_review:132-136, 401-403; test_pilot_configuration:334; http-integration.mjs:24-28); "Offline sample setup" when no catalog (test_review:395-396); 422 "Action needs attention" with preserved input (test_review:266-268).
- **GET /campaigns/<id>/edit (revise)**: prefilled `original_input`; stale 409 keeps `request_id`, `expected_version`, `original_input`, `criterion_0_id` (test_review:416-432).
- **GET /campaigns/<id> (campaign page)**: objective (escaped), original input "Original marketer input", `structured-caption-criteria-v1`, `unranked-caption-comparison-v1`, `descriptive_only`, "relevance"/"preference", executable profile `brief_id` (test_review:409-415, 435-439); brief history; actions "Interpret natural-language criteria" (test_criteria_interpretation:325), "Recommend and save automatically" (test_recommendations:105), "Compare current knowledge" (test_current_comparisons:108), ranked form with `interpretation_id`; interpretation list "Model-generated interpretation", status succeeded/blocked, `model_route_unavailable`, model `synthetic-responses-model-v1`, interpretation_id, "Model route unavailable" (test_criteria_interpretation:333-336, 350-351, 376); ranking assessment "Model ranking assessment · blocked" + reason (test_ranked_recommendations:508), "succeeded", `synthetic-model-revision-v1` (:119); shortlist history links (test_campaign_regeneration:129-130); stale 409 retry forms keep request_id/brief_id/interpretation_id/heads (test_recommendations:333-335, test_ranked_recommendations:515-517, test_current_comparisons:361-364, test_criteria_interpretation:369-371).
- **GET /comparisons/<id>**: "Rule-based draft", "provisional", "Original captions and provenance", "Translation pending", "Open original source", account native_id, "both" (test_review:174-176); `current-kb-caption-comparison-v1`, "Actual retrieved support manifest", observation id, `not_assessed`, `source_as_of_unknown`, `local-rule-preparation`, known account "seed-only", escaped account, revoke → "Support unavailable or requires review" (test_current_comparisons:121-131); `source_assertion_id` (:182); `model_generated` (test_criteria_interpretation:345); curation form: `source_shortlist_id`, `selected`, `position_*`, `reason_*`, `support_*`, `unknown_*`, `expected_version`, `action` draft/confirm, `reviewed` (test_review:155-163, 186-188; test_shortlist_curation:58-61); errors `human_review_acknowledgement_required`, `invalid_selection_order`, `shortlist_version_conflict`, `brief_version_conflict`, `selection_reason_or_support_unavailable`, no echo of withdrawn/denied reasons.
- **GET /shortlists/<id>**: status (draft/confirmed/generated), recorded_by/at, "Shortlist revision N", human reason, `human_selected_order`, source shortlist id (test_review:183, 207-209; test_shortlist_curation:73-75); withdrawal "Review required", no caption/reason (test_review:348-350); producer `local-rule-preparation`, "automation", "Deterministic inclusion rationale", "Explicit gaps", `current-kb-deterministic-shortlist-v1`, "unranked", no human labels (test_recommendations:114-119); "Validated LLM assessment order", "Generated relative-fit judgment" (test_ranked_recommendations:111-113); coverage "Campaign coverage", reasons, "Supported candidates", "0 / 3 required", relevance/freshness counts, "Exact coverage profile and input references", `supported-campaign-coverage-v1`, "No accounts selected", disposition task link / `refused` + `offline_task_route_unconfigured` / `cost_allowance_exhausted` (test_campaign_coverage:61-69, 261, 387-388).
- **GET /inbox/<id>/regenerate**: "Regenerate and save successor", "Deterministic and unranked", form `brief_id`, `expected_brief_version`, `expected_shortlist_version`, `request_id` (test_campaign_regeneration:110-113); after save actor + successor link (:132); stale "Reload current context for a new request" (:229); "Reopen exact request" recovered form (:389-393); "Original marketer input", "Saved executable profile", interpretation id + provenance (:415-418); unavailable: no offer text, no source wording (:256-265).

## 4. src producers of retired URLs

- src/smi_review/app.py: guard/error re-render block :246 (`/inbox/<id>/regenerate`), :304-313 (`/campaigns`, interpretations|current-comparisons|recommendations|ranked-recommendations, `/briefs`, `/comparisons/<id>/shortlists`); GET :393 regenerate, :482-499 `/campaigns/new`, `/campaigns/<id>(/edit)`, `/comparisons/<id>`, `/shortlists/<id>` (the `(/edit)?` regex at :484 must not swallow the new `/dataset-comparison`); POST :561-571 regenerate (Location `/shortlists/…` or `/inbox/<id>/regenerate`), :679-681 POST /campaigns → `/campaigns/<id>`, :682-687 briefs → `/campaigns/<id>`, :688-695 interpretations → `/campaigns/<id>`, :696-705 recommendations → `/shortlists/…` or `/campaigns/<id>`, :706-713 current-comparisons → `/comparisons/<id>`, :728 KEPT frozen POST → `/comparisons/<id>` (change to `/?campaign=<id>&view=comparison&comparison=<id>`), :729-740 → `/shortlists/<id>`. Legacy-only methods: :47 `brief_from_form`, :80 `selections_from_form`, :157 `_campaign_page`, :163 `_regeneration_page`, :167 `_brief_page`, :179 `_comparison_page`. Frozen POST error path has no re-render match in :304-313 (check its error page after the form moves).
- src/smi_review/views.py: :112 `request_error` link `/campaigns/new`; :129 empty-inputs panel (brief page only); :138 index "Create a brief" `/campaigns/new`; :167 catalog-switch form GET `/campaigns/new`; :170 brief form action `/campaigns/<id>/briefs` | `/campaigns`; :225 "Revise" `/campaigns/<id>/edit`; :236 interpretations form; :261 recommendations form; :263 ranked form; :269 `/shortlists/…`; :275 current-comparisons form; :278 frozen dataset form (KEPT POST; moves to `dataset-comparison` page); :283 `/comparisons/…`; :286 `/shortlists/…`; :360 back link `/campaigns/<id>`; :376 `/comparisons/<id>/shortlists` form; :379 `/shortlists/…`; :430 `/campaigns/<id>` + `/comparisons/<id>?shortlist_id=`; :443 `/shortlists/…`. Functions: `brief_form` :156, `campaign_page` :224, `comparison_page` :359, `shortlist_page` :429 (plus `marked_caption` :322 / `evidence_panel` :337 used by them; `source_link` :314 also used by graph_views.py:12, publication_views.py:5).
- src/smi_review/inbox_views.py: :39 `/campaigns/<id>` + `/shortlists/<id>`; :40-41 renders `regeneration_href` ("Offer to regenerate"); :51 form action `/inbox/<id>/regenerate` (`regeneration` :47, legacy-only); :72 `/shortlists/…` successor.
- src/smi_review/planning_views.py: :18 back link `/campaigns/<id>`; :39 and :42 "Pinned shortlist" `/shortlists/<id>`.
- src/smi_review/task_views.py: :21 campaign link `/campaigns/<id>`.
- src/smi_tasks/notifications/store.py:90 `regeneration_href = f"/inbox/{id}/regenerate"`; consumer src/smi_tasks/campaigns/__init__.py:107 (None check only).
- src/smi_review/static/client/workspace.mjs:202 `/campaigns/${id}` (openPage), :203 `/campaigns/${id}/edit` (revise); catalogs.mjs:69, :188 `campaigns.openPage` label ("Open the campaign page …"); navigation.json:27-29 nav prefixes `/campaigns`, `/comparisons`, `/shortlists` (active-tab match, not links).
- Docs/agents text naming retired routes: src/smi_review/AGENTS.md:25,27,29,38; docs/local-review.md:39,54,68,70,132,159,161,171-180,184,278; docs/user-guide.md:428,455,508,572,1353.
