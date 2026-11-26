# S10 round 1 implementation report

Dispatch S10-implement. Base `8761748e049098b66ea1279e871ea9cefd6d027e`. Its product code equals the closed H5 head.

- Final code head: `16fb1a5e8d63` (`16fb1a5`).
- Contract: `.scratch/pilot-roadmap/contracts/S10-contract.md` (14 ACs, R1–R106).
- Constraints: `.scratch/pilot-roadmap/reviews/S10-constraints.md` (39 lines).

## Commits (oldest first)

| Commit | Content |
| --- | --- |
| `8278802` | Failing-test commit. The new S10 tests and the approved edit at `tests/test_review.py:394`. |
| `4e04fd0` | Ingestion and knowledge validity ports. `readable_policy` and `policy_permits` in `evidence.py`. |
| `337a1a9` | Campaign reads (`reads.py`). `CampaignStore.campaign_page`, `read_campaign_overview`, `read_candidate_evidence`, and `list_campaigns(after=, limit=)`. |
| `958156f` | `ReviewWorkspace` and its routes, the `LocalePreferences` package with its table, router request time and stored-locale bootstrap, the new `GET /`, and `smi-ingest migrate`. |
| `15cfdce` | Client: `workspace.mjs`, catalog keys, the shell locale save, freshness outcome metadata and the entry wiring. |
| `7647fcd` | Docs: `docs/local-review.md`, `docs/architecture.md`, `docs/campaigns.md`, `docs/data-model.md` and `docs/client-review-checklist.md`. |
| `b58b54a` | Owner instructions (6 AGENTS.md files; `static/client/AGENTS.md` is in `15cfdce`). |
| `0362fde` | Row tests R56, R81, R97 and R98. |
| `16fb1a5` | Row tests R9, R22, R24–R28, R31, R42, R54, R59, R66, R93, R98 and R101. |

`git diff --stat 8761748 16fb1a5 -- . ':!.scratch'` shows 40 files changed, 3,247 insertions and 86 deletions. The S10-r1 report and summary commit follows this head.

## Files

**New product files:**
- `src/smi_campaigns/reads.py`
- `src/smi_review/workspace.py`
- `src/smi_review/preferences/__init__.py`
- `src/smi_review/preferences/schema.sql`
- `src/smi_review/static/client/workspace.mjs`

**Changed product files:**
- Ingestion and knowledge: `src/smi_ingestion/evidence.py`, `src/smi_ingestion/support/reader.py`, `src/smi_ingestion/evidence_sets/reader.py`, `src/smi_knowledge/queries/store.py`, `src/smi_ingestion/cli.py`.
- Campaigns: `src/smi_campaigns/store.py`.
- Review: `src/smi_review/__init__.py`, `api/contracts.py`, `api/router.py`, `app.py`, `views.py`, `http.py`.
- Client modules: `catalogs.mjs`, `entry.mjs`, `freshness.mjs`, `shell.mjs`.

**New tests:**
- `tests/test_workspace_inspector.py`
- `tests/test_workspace_http.py`
- `tests/test_workspace_current.py`
- `tests/client/workspace.test.mjs`
- `tests/client/dom.mjs` (element-tree stub)
- `tests/client/workspace-http.mjs` (real-HTTP Node script, launched by `tests/test_workspace_http.py`)

**Changed docs:**
- `docs/local-review.md`
- `docs/architecture.md`
- `docs/campaigns.md`
- `docs/data-model.md` (86 tables, new ERD and dictionary entry)
- `docs/client-review-checklist.md` (S10 section, which is not a build gate)

## Protected paths changed (PROTECTED_CHANGE; approval at sign-off)

- `src/smi_review/AGENTS.md`
- `src/smi_review/api/AGENTS.md`
- `src/smi_review/static/client/AGENTS.md`
- `src/smi_campaigns/AGENTS.md`
- `src/smi_ingestion/support/AGENTS.md`
- `src/smi_ingestion/evidence_sets/AGENTS.md`
- `src/smi_knowledge/AGENTS.md`

The CLAUDE.md symlinks are unchanged. `tools/check_client.mjs` is unchanged: its literal-call discovery already finds the new finite maps, and removing a used key from both EN and KO makes the check fail.

## Existing-test edits (TEST_CHANGE / ASSERTION_CHANGE; approval at sign-off)

- `tests/test_review.py:394`, in the test that starts at line 384. The guard reports TEST_CHANGE at line 384 and ASSERTION_CHANGE at line 394.
  - Before: `assert status == 200 and "Load your evidence first" in html and "No campaigns yet" in html`
  - After: `assert status == 200 and "data-workspace-index" in html and "Create a brief" in html`
  - Reason: this guidance is now rendered by the client index. Its parity is asserted by `tests/client/workspace.test.mjs` ("index parity …") and by `/api/v1/campaigns` `inputs`.
- These need no edit:
  - `tests/test_review.py:169-170`: the static index markup still contains "Create a brief".
  - `tests/test_review.py:389-391`: `GET /` probes the campaign store and keeps its 503 `database_unavailable`.
  - `tests/client/http-integration.mjs` and `tests/test_client_foundation.py:87`: their assertions still hold.

## Per-AC evidence (test names)

The Python names are in `tests/test_workspace_inspector.py` (I), `tests/test_workspace_http.py` (H) or `tests/test_workspace_current.py` (C). The client names are tests in `tests/client/workspace.test.mjs` (W).

- **AC1 (index):**
  - I `test_index_pages_by_keyset_exactly_once_and_reports_input_counts`
  - I `test_index_order_ties_union_metamorphic_and_cap`
  - I `test_campaign_saved_between_pages_and_past_end_cursor`
  - I `test_index_rejects_bad_query_before_owner_reads` (23 inputs)
  - I `test_cursor_decoding_rejects_every_malformed_value`
  - I `test_long_target_and_limit_bounds_in_owner`
  - I `test_index_excerpt_bound_at_500`
  - I `test_unpaged_list_keeps_installed_behaviour_and_paged_marks_unreadable`
  - H `test_restart_reopens_the_same_index_detail_inspector_and_locale`
- **AC2 (owner ports):**
  - I `test_long_target_and_limit_bounds_in_owner`
  - I `test_unpaged_list_keeps_installed_behaviour_and_paged_marks_unreadable`
  - I `test_detail_does_not_run_governed_reads_or_purge`
  - I `test_validity_ports_reject_bad_selections`
- **AC3 (detail):**
  - I `test_detail_is_source_free_lists_candidates_and_writes_nothing`
  - I `test_detail_actions_per_actor_and_campaign`
  - I `test_detail_does_not_run_governed_reads_or_purge`
  - I `test_detail_rejects_queries_and_unknown_or_foreign_campaigns`
  - I `test_detail_unreadable_brief_and_excerpt`
  - I `test_bad_paths_are_invalid_requests`
  - I `test_response_still_over_one_mib_is_the_known_limit`
- **AC4 (inspector):**
  - Governed read, bases and fields: I `test_inspector_governed_bases_frontier_and_deadline`, `test_inspector_query_and_path_rules`, `test_shortlist_and_brief_ids_are_not_selections_and_shortlist_save_keeps_frontier`.
  - Empty candidate and metrics-only member: `test_marketer_known_candidate_without_support_is_source_free_empty`, `test_metrics_only_member_has_no_assertion_and_no_observed_item`.
  - Member states: `test_superseded_and_withdrawn_interpretation_members`, `test_expired_and_superseded_members_together`, `test_generated_criteria_profile_is_derived_and_human_basis_stays_the_brief`.
  - Tampered stored JSON: `test_tampered_body_is_unreadable_and_rest_stays`, `test_tampered_account_key_is_unreadable_identity`, `test_unreadable_brief_in_human_basis`.
  - Source links: `test_source_link_validation`, `test_inspector_excerpt_and_source_links`.
  - Foreign workspace and current knowledge: `test_foreign_workspace_candidate_is_not_found`, C `test_current_knowledge_candidate_is_governed_with_source_owner_frontier`.
- **AC5 (ports and deadline):**
  - Deadline: I `test_expiry_ten_seconds_ahead_bounds_deadline`, `test_expiries_beyond_max_age_keep_the_max_age_deadline`, `test_member_without_expiry_or_with_old_capture_has_max_age_deadline`.
  - Expiry: `test_expired_member_is_denied_and_deadline_from_permitted_members`, `test_expiry_passing_during_the_request_is_denied_or_bounds_the_deadline`.
  - Frontier: `test_frontier_changes_only_for_member_state_events`, `test_frontier_changes_for_every_listed_member_event`, `test_frontier_stays_for_every_listed_unrelated_event`, `test_frozen_partial_frontier_owners`.
  - Invalid metadata and request time: `test_invalid_owner_metadata_is_withheld_unavailable`, `test_router_takes_request_time_from_owner_transaction`.
  - Tampered policies: `test_tampered_policy_expiry_is_unreadable_and_purges_nothing`, `test_tampered_policy_fields_are_unreadable_and_transaction_stays_usable`, `test_deeply_nested_policy_is_unreadable`.
  - Existing readers: `test_existing_owner_readers_are_unchanged`.
- **AC6 (membership and truncation):**
  - I `test_truncation_at_one_hundred_observations`
  - I `test_truncation_counts_observations_not_support_rows`
  - I `test_member_beyond_cap_feeds_purge_and_synthetic_check`
  - I `test_mixed_member_states_and_all_returned_blocked`
- **AC7 (withdrawal and withheld envelopes):**
  - I `test_one_member_withdrawn_gives_partial_without_leakage`
  - I `test_all_members_withdrawn_is_withheld_without_account_identity`
  - I `test_retention_loss_purges_body_permanently`
  - I `test_synthetic_dataset_and_member_are_withheld_whole`
  - I `test_frozen_manifest_mismatch_is_withheld_unavailable`
  - C `test_current_knowledge_withdrawal_and_synthetic_result`
  - W "revocation on the next revalidation …"
  - H `test_real_modules_show_and_then_remove_revoked_support` (real modules over real HTTP)
- **AC8 (screens, URL and freshness):**
  - W "detail: actions, candidates entry point, URL push, Back and not-found states"
  - W "inspector loading, governed bases, separate dates and literal source text"
  - W "an older revalidation that completes after a newer partial response restores nothing"
  - W "an expiry 20 ms after …"
  - H `test_real_modules_show_and_then_remove_revoked_support`
- **AC9 (states and codes):**
  - W "every finite map entry …"
  - W "selection query …"
  - W "withheld, synthetic, invalid metadata, stale, errors with a valid lease and unknown codes"
  - W "empty, truncated, review-required states and navigation/invalidation text"
  - W "index parity …"
- **AC10 (locale):**
  - H `test_bootstrap_precedence_url_stored_invalid_and_missing`
  - H `test_bootstrap_falls_back_to_english_without_the_table`
  - W "locale switch relabels screens, keeps values and starts no read"
  - W "shell saves the locale with the head, one save in flight, and shows unsaved on failure"
  - W "… a database failure shows unsaved"
  - Existing `tests/client/http-integration.mjs` (the legacy brief form draft and IDs across switches)
- **AC11 (locale command and boundary):**
  - H `test_locale_command_saves_appends_and_returns_receipt`
  - H `test_stale_head_conflicts_and_rows_stay`
  - H `test_invalid_locale_values_are_refused`
  - H `test_malformed_and_forged_command_bodies_are_refused`
  - H `test_command_needs_csrf_and_same_origin`
  - H `test_every_s10_route_rejects_foreign_host_and_identity_queries`
  - H `test_responses_keep_transport_protections`
- **AC12 (catalogs):**
  - W "every finite map entry …"
  - W "a KO key removed from the new namespaces fails catalog validation"
  - `node tools/check_client.mjs` (116 keys, 120 references)
- **AC13 (legacy retirement):**
  - H `test_home_is_the_new_index_and_legacy_routes_stay`
  - W "index parity …"
  - `tests/test_review.py:394`
- **AC14 (docs):**
  - I `test_docs_state_the_s10_routes_limits_and_rewrite_the_s04_absence_sentences`
  - `tools/check_docs.py` (links, ERD coverage, freshness)

Every row R1–R106 has at least one assertion, and the row audit (IMPLEM-017) found no gaps. R43 relies on the existing `tests/client/http-integration.mjs` for the legacy brief draft, together with W "locale switch …" for "no evidence read".

## Check record and runs

- Recorder at `16fb1a5`, label S10-r1, managed run `implementor-20261126110137-90740`.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/16fb1a5e8d63-1795658500031318000-e490a6f86ff749319ae41e500e38ea4c.json`.
  - Wrapper exit 1. Record `valid: true`, `exit_code: 1`, stages `{node: not_run, python: not_run}`.
  - Diagnostics: the 7 PROTECTED_CHANGE lines above, plus `tests/test_review.py:384` TEST_CHANGE and `:394` ASSERTION_CHANGE. There are no other diagnostics.
  - An earlier record at `b58b54a` (same diagnostics) is superseded.
- Static tools, run directly because the guard stops `check.py --static` before them:
  - ruff: all checks passed.
  - mypy on the 14 changed product files: no issues. I fixed the existing errors of the touched files with typing-only changes: `store.py` casts and annotations, `cli.py` annotations and the rename of a variable that shadowed a parser, and annotations in `evidence.py` and `queries/store.py`.
  - import-linter: 11 contracts kept.
  - `check_docs.py` with freshness: passed.
- Focused runs:
  - S10 files: 143 passed.
  - Wider targeted run (S10 files plus `test_review`, `test_client_foundation`, `test_h3_registries`, `test_h3_docs_freshness` and `test_cli`): 926 passed, before the last two row-test commits.
  - Node: 66 pass, 0 fail.
- Full managed pytest at `16fb1a5`: managed run `implementor-20261126110152-91193`, `uv run --locked pytest -q --tb=short` (serial). Result: **4639 passed**, 0 failed, 0 errors, in 2894.41 s (48 min 14 s). Wrapper exit 0. No lease was left.

## Known limits and costs

- G2: when the member list is truncated (more than 100 observations), the candidate body is withheld (`withheld_truncated`). Such a candidate shows no body.
- M1: a response that is still over 1 MiB after the 500 and 2,000 code-point cuts fails with 500 `response_too_large` and retry kind `configuration-required` (R103).
- Display is permitted only when the policy permits both display and retention at the checked time. This makes R48 (a retention loss gives `source_policy_denied`) hold.
- The detail and candidate lists have no count bound beyond the excerpt rule. A very large campaign reaches the M1 limit.
- A stored account key sits in a unique btree index (2,704-byte rows). The deep-nesting tamper test therefore uses depth 800, and the 10,000-deep and 5,000-deep policy cases cover C3.7 on the policy column.
- `GET /` keeps one probe read (`campaign_page`, limit 1), so an unavailable store still returns the 503 page.
- The client spelling `'unavailable'` lives once, in `freshness.mjs` (`UNAVAILABLE`), because `tools/registry_literal_exceptions.toml` is protected.
- R81: when the save fails, the page keeps the chosen language, but the next full-page navigation uses the stored locale.

## Incident

I stopped one full-suite run by stopping its task. This left the stale lease `~/smi-h2/leases/implementor.active.json`. The coordinator verified that its process groups were dead, then removed the lease. From now on I return QUESTION before any run must stop.

## Lessons applied

- IMPLEM-002: the link check keeps the installed accept and reject sets (R73, R74).
- IMPLEM-007: each new command was run for real through loopback HTTP, and `smi-ingest migrate` through `test_cli`.
- IMPLEM-010: validation comes before any owner read (R2, R13, R38).
- IMPLEM-014: docs and AGENTS.md change in the same commit set.
- IMPLEM-015: one tamper row per stored-JSON and HTTP boundary.
- IMPLEM-016: both comparison modes (R28, R93–R95).
- IMPLEM-017: the row audit before the full run.
- IMPLEM-020: more items than the 100 cap, with the wanted item behind it (R7, R105, R106).
- IMPLEM-004: depth 5,000 and 10,000 rows for the strict policy decoder.
