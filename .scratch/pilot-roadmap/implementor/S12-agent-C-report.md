# S12 agent C report: parity, retirement and follow-ups

## Goal

A marketer creates a campaign and gets an automatically saved supported shortlist. The marketer can curate it and can explicitly regenerate it after new knowledge, through the public `/api/v1` routes R1 to R17 and the C1 client. The legacy English-only campaign forms are retired after the parity tests pass. My part was AC15 (parity first, then retirement), rows E50 and E61, the migration of the 15 approved test files and the follow-ups 2 to 7 of the brief.

For the marketer, the campaign history screen is now the only campaign page. It links to the task form, the planning page and the frozen-dataset comparison. The curation dialog starts from the saved selections and order. The inbox offer opens the offer screen. For the next engineer, the HTML campaign forms, their form parsers, their re-render branches and `static/review.js` are gone. Each retired route returns 404, and a test proves it.

Principles applied:
- **Migrate Callers Then Delete Legacy APIs.** Parity tests first (green while the legacy routes existed), then one retirement commit with the migrated callers.
- **Test Behavior, Not Implementation.** Parity goes through the real server and the real bundled client modules. Migrated HTML assertions became assertions on the JSON field that carries the same fact.
- **Prove It Works.** Each changed file ran focused at the head. The E41 test was red without the server change.
- **Build the Lever.** `tests/client/decisions-http.mjs` drives the real modules with steps. The 15-file edit list was generated from `git diff`.
- **Guard the Context Window.** Three subagents migrated disjoint file groups. I reviewed their diffs.

## Commits (base of my work `5eed89b~1`, ticket base `5460afe`; not pushed)

| Commit | Content |
| --- | --- |
| `5eed89b` | test: E50 parity (`tests/test_decisions_parity.py`, `tests/client/decisions-http.mjs`), client follow-up tests (`tests/client/decisions-retirement.test.mjs`) |
| `cc3968f` | feat: campaign page links (task form, planning, dataset comparison), curation prefill from the source revision, digit-leading ID codes |
| `d6674ac` | test: E41 transport refusals (`tests/test_decisions_transport.py`) |
| `c50051b` | feat: `ApiRouter.reject(method=, target=)` gives `error.reason` (null) on an S12 method and path; `server.py` passes them |
| `c3bcd2e` | test: E64 route list is exactly S10 plus R1 to R17 (`tests/test_decisions_commands.py`, a new S12 file) |
| `758b232` | test: E59 through the real server and client (`tests/test_decisions_revocation_http.py`, `snapshot` step) |
| `bae8c00` | test: AC15 404 list, E61, new links (`tests/test_decisions_retirement.py`) |
| `ccbf45b` | test: the client HTTP checks fail without Node (no skip; tests/client/AGENTS.md) |
| `27b46d7` | feat: retirement (src) plus the 14 changed approved test files |
| `0b88fc6` | docs: task link, transport reasons, R12 limits, dataset-comparison page |
| `9061b58` | docs: `docs/development.md:547` names the module-mode suffixes as text (the freshness check failed after the last tracked `.js` file was deleted) |
| `f09dce7` | test: `decisions-http.mjs` ends without `process.exit` (the guard refuses a new `process.exit` in a test file) |

## Parity list (route → test, all in `tests/test_decisions_parity.py`)

| Retired route | Test |
| --- | --- |
| `GET /campaigns/new` | `test_e50_get_campaigns_new_brief_form_…` |
| `POST /campaigns` | `test_e50_post_campaigns_is_the_brief_form_submit_through_r1` |
| `GET /campaigns/{id}/edit` | `test_e50_get_campaign_edit_…` |
| `POST /campaigns/{id}/briefs` | `test_e50_post_campaign_briefs_…_r2` |
| `GET /campaigns/{id}` | `test_e50_get_campaign_page_history_interpretations_actions_and_shortlists` |
| `POST /campaigns/{id}/interpretations` | `test_e50_post_campaign_interpretations_…_r3` |
| `POST /campaigns/{id}/current-comparisons` | `test_e50_post_current_comparisons_…_r4` |
| `POST /campaigns/{id}/recommendations` | `test_e50_post_campaign_recommendations_…_deterministic_…_r5` |
| `POST /campaigns/{id}/ranked-recommendations` | `test_e50_post_campaign_ranked_recommendations_…_r5` |
| `GET /comparisons/{id}` | `test_e50_get_comparison_page_candidates_judgments_and_the_curation_form` |
| `POST /comparisons/{id}/shortlists` | `test_e50_post_comparison_shortlists_is_the_confirmed_curation_through_r6` |
| `GET /shortlists/{id}` | `test_e50_get_shortlist_page_items_producer_method_coverage_and_disposition` |
| `GET /inbox/{id}/regenerate` | `test_e50_get_inbox_regenerate_is_the_offer_screen` |
| `POST /inbox/{id}/regenerate` | `test_e50_post_inbox_regenerate_is_the_accept_action_through_r8` |

Green with the legacy routes present: `implementor-20261207122538-61652` (14 passed). Green at the head: `implementor-20261207125124-9128` (14 passed).

## Removed routes and the 404 test

Removed from `app.py` (with `brief_from_form`, `selections_from_form`, `_campaign_page`, `_regeneration_page`, `_brief_page`, `_comparison_page` and their error branches). The same 14 routes are in the parity table above. Removed from `views.py`: the brief form, campaign, comparison and shortlist pages and the `review.js` tag. Removed from `inbox_views.py`: `regeneration()`. Deleted: `static/review.js` and its `BUNDLED_ASSETS` entry.

Added: `GET /campaigns/{id}/dataset-comparison` (`_dataset_page`, `views.dataset_comparison_page`). `POST /campaigns/{id}/comparisons` now redirects to `/?campaign=<id>&view=comparison&comparison=<comparison_id>`; its error re-render is the dataset page.

Links: inbox offer `/?view=offer&offer=<event_id>`, campaign `/?campaign=<id>`, original shortlist `/?view=shortlist&campaign=<id>&shortlist=<id>`, planning and task back links `/?campaign=<id>`, home and request-error recovery `/?view=new-brief`. `regeneration_href` in `smi_tasks/notifications/store.py` is unchanged (asserted). `navigation.json` is unchanged.

404 test: `tests/test_decisions_retirement.py::test_ac15_each_retired_route_returns_404_and_writes_nothing`. It covers the 6 GETs and the 8 POSTs (valid CSRF form), with a byte-identical snapshot, and checks that the kept pages still return 200. E61 is covered by `test_e61_dataset_comparison_page_posts_the_frozen_comparison_and_opens_the_comparison_screen` and `test_e61_a_refused_frozen_comparison_reopens_the_dataset_form_with_the_error`.

## The 15 approved files

The exact edit lines (file:line, before → after, as `git diff -U0 5460afe 27b46d7` hunks with base and head line numbers) are in `.scratch/pilot-roadmap/implementor/S12-agent-C-test-edits.md`. Per file: test_review.py 35 hunks, test_recommendations.py 7, test_ranked_recommendations.py 10, test_campaign_coverage.py 11, test_criteria_interpretation.py 10, test_current_comparisons.py 14, test_shortlist_curation.py 14, test_campaign_regeneration.py 20, test_operator_commands.py 4, test_pilot_configuration.py 8, test_monitoring_planning.py 2, test_workspace_http.py 4, client/workspace.test.mjs 3, client/http-integration.mjs 4, test_completion_inbox.py no edit.

Owner assertions: I compared each removed `assert` line with the added lines. The only changed line that calls an owner is test_review.py `read_comparison(...)["actor_kind"] == "automation"`. Its argument is now the comparison ID from the redirect, and the asserted value is unchanged. Draft saves and frozen-dataset shortlist saves call `CampaignStore.save_shortlist` directly. In test_review.py, the helpers `start`, `prepare` and `chosen_form` changed their return values. Their only importer outside test_review.py is test_monitoring_planning.py (approved). No file outside the 15 calls a retired route; the only match is a URL string in `tests/test_workspace_inspector.py:717`, a sanitizer case.

Clauses dropped because no S12 JSON field carries them (the lead must judge each):
- Preserved form fields after an error (`request_id`, `brief_id`, heads, `KEEP_*` and `PRESERVE_*` edits). The client keeps the retry context (E60). Files: test_review, test_recommendations, test_ranked_recommendations, test_current_comparisons, test_criteria_interpretation, test_shortlist_curation, test_campaign_regeneration.
- English labels and button text of the retired pages ("Recommend and save automatically", "Compare current knowledge", "Translation pending", "Open original source", "Original marketer input", "Saved executable profile").
- HTML escaping checks. JSON returns the raw text; escaping is the client's job. The raw value is now asserted.
- The model name `synthetic-responses-model-v1` and the method/schema versions of an interpretation (test_criteria_interpretation, test_campaign_regeneration). R12 does not expose them. `'Model route unavailable'` (no `/api/v1` read exposes the capability).
- `invalid_selection_order` (test_shortlist_curation). R6 has no such field; order is the list order.
- `cost_allowance_exhausted` on the shortlist page (test_campaign_coverage). R14 `disposition` has no task progress reason; the kept `/tasks/<id>` assertion stays.
- `not_assessed` freshness sentence (test_current_comparisons). It became `time_window.max_age_seconds is None`; treat as dropped if you prefer.

Status changes in rewritten route assertions: form 422 → `/api/v1` 400 `invalid_request` for forged keys; bad CSRF 422 → 403; R8 on an unavailable publication 422 → 409 `campaign_regeneration_unavailable`; R6 denied reason 422 → 400 `selection_reason_or_support_unavailable`. Shortlist form positions were 1-based; R14 positions are 0-based.

## Follow-ups

- Step 2. Prefill, links and digit-leading IDs are in `cc3968f`; Node tests in `tests/client/decisions-retirement.test.mjs` (red before the change: 3 fail).
- Step 4. `ApiRouter.reject` takes `method` and `target`. E41: `test_e41_transport_refusals_of_an_s12_command_have_reason_null_and_write_nothing` (foreign Origin, cross-site, foreign Host, missing Origin, media type 415, length 413, unreadable length 400, missing CSRF; snapshot byte-identical) and `test_e41_transport_refusals_of_an_s10_route_keep_the_s10_error_object`. Red without the server change: `implementor-20261207123043-73031`.
- Step 5. E64 now requires `decisions == S12 ∪ governed` (17), and the router list equal to the 8 S10/S17 routes plus the 17, with no `reasons` on S10. E39 server 1 already uses `FaultyRoute(..., {1, 2})` with both briefs through R5 (`route.calls == [1, 2]`); no change.
- Step 6. E59: R14 after `deny` has `reason`, `rationale`, `gaps` and `evidence` null with the same ID and position. The real client removes the dependent fields after the `focus` revalidation and shows review-required. The other item is unchanged.
- Step 7. docs/tasks.md:475, docs/local-review.md (task link, transport reason, R12 limits, R3 blocked reason, offer link), docs/user-guide.md:452 and `src/smi_review/api/AGENTS.md` (transport reason). `tests/test_decisions_docs.py` passes.

## Runs at the head (focused, one file each, managed)

| File | run_id | Result |
| --- | --- | --- |
| test_decisions_parity.py | implementor-20261207125124-9128 | 14 passed |
| test_decisions_retirement.py | implementor-20261207124339-97424 | 5 passed |
| test_decisions_transport.py | implementor-20261207124350-97681 | 2 passed |
| test_decisions_revocation_http.py | implementor-20261207125201-9889 | 1 passed |
| test_decisions_commands.py | implementor-20261207124400-98116 | 61 passed |
| test_decisions_docs.py | implementor-20261207124453-99669 | 24 passed |
| test_review.py | implementor-20261207124456-99794 | 26 passed |
| test_recommendations.py | implementor-20261207124533-711 | 13 passed |
| test_ranked_recommendations.py | implementor-20261207124546-1026 | 43 passed |
| test_campaign_coverage.py | implementor-20261207124621-1941 | 21 passed |
| test_criteria_interpretation.py | implementor-20261207124636-2554 | 45 passed |
| test_current_comparisons.py | implementor-20261207124721-3343 | 10 passed |
| test_shortlist_curation.py | implementor-20261207124733-3596 | 9 passed |
| test_campaign_regeneration.py | implementor-20261207124743-4163 | 21 passed |
| test_operator_commands.py | implementor-20261207124812-4612 | 28 passed |
| test_pilot_configuration.py | implementor-20261207124829-5019 | 87 passed |
| test_monitoring_planning.py | implementor-20261207124840-5128 | 24 passed |
| test_workspace_http.py | implementor-20261207124916-5911 | 27 passed |
| test_completion_inbox.py | implementor-20261207125003-7190 | 13 passed |
| test_client_foundation.py | implementor-20261207125015-7377 | 52 passed |

The runs from `test_decisions_retirement.py` to `test_client_foundation.py` are at `0b88fc6`. The later commits change only docs/development.md and the end of `decisions-http.mjs`, and parity and E59 ran again after them. `node --test tests/client/*.test.mjs`: 95 pass, 0 fail. `tools/check.py --static --base 5460afe`: exit 1 at `guard`, with only `PROTECTED_CHANGE` on the 5 S12 AGENTS.md files and `TEST_CHANGE`/`ASSERTION_CHANGE` on the 14 changed approved files. The later stages, run one by one: ruff clean (src, tests, tools), mypy clean on the 18 changed files, lint-imports 11 kept 0 broken, `check_docs.py` passed (links and freshness), `check_client.mjs` passed (389 keys). The full suite was not run (the lead runs it).

## Deviations

- `src/smi_review/api/AGENTS.md` (protected) changed one sentence on transport reasons. This is in the same PROTECTED_CHANGE set as the other S12 AGENTS.md edits.
- `docs/development.md:547` changed (not protected), because the freshness check needs a tracked `.js` file for a `.js` code span.
- The 14 retirement 404s use the legacy `record_not_found` HTML page, as other unknown paths do.
- The draft save of the legacy curation form is dropped on purpose (R6 is confirmed-only). Drafts use `save_shortlist` or `smi-ingest save-shortlist`.

## Open points

- R12 has no model, method or schema version, and no S12 read shows the model route capability. The legacy page showed them. Three migrated clauses were dropped for this reason.
- The new brief screen does not prefill the configured default catalog. The legacy `/campaigns/new` did; test_pilot_configuration now checks the investigation form.
- R14 `disposition` has no task progress reason (for example `cost_allowance_exhausted`).
- The curation prefill copies no starting reasons, on purpose (governed values).
- Owner trust entries for the 14 changed approved files and the 5 AGENTS.md files are still needed for the guard to pass.
