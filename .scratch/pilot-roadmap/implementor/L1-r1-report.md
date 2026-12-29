# L1-r1 report: the live keyword handle

- Ticket: L1-r1. Role: implementor. Contract: `contracts/L1-contract.md`.
- Ticket base BASE: `d5ebda816668d0c18d617730eabcd89be192923c`.
- Code head: `228bb037745595757ab2beedc3a08fb226eb9e91`. The checks ran on this commit with a clean tree. The commit after it adds only this report and the summary.
- Principles: `principle-fix-root-causes` (the mapper read the wrong provider field, so the field changed and the check did not become weaker); `principle-test-behavior-not-implementation` (the rows assert published results, requests, stored rows and shown texts).
- Lessons used: IMPLEM-007, 014, 017, 019, 020, 021 and 022.

## Commits

| Commit | Content |
| --- | --- |
| `033eaf72` | The failing tests, and the approved edits of existing tests |
| `23c1bca9` | The mapper v2, the delays and the handle rule of `AGENTS.md` (AC1, AC2, AC5) |
| `a50f77eb` | The four texts (AC7) |
| `577858d2` | The documents (AC6) |
| `228bb037` | A correction of the setup of row E42: the search text matched only the post, and the row needs the account too |

## Product change

- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: `TikTokKeywordMapper.version` is `v2`. The handle comes from `account_id`. The URL can have `/video/` or `/photo/`. A pending reply with no `Retry-After` waits 30 seconds, and a download 202 waits 10 seconds. A `ready` reply does not use the header. One function, `_retry_seconds`, replaces three copies of the header check.
- `src/smi_review/static/client/catalogs.mjs`: four lines.

## Failing tests first

The new rows ran with `src` and `docs` of BASE.

- `test_l1_mapper.py`: 25 failed, 19 passed (run `implementor-20261229204636-50032`, with the corrected tests). The first run, before the product change, had 43 failures. A part of them came from errors in the tests: the conflict helper, the digest row and E28 had a wrong assertion. I corrected these three with the product change already in the tree, and measured the rows on the code of BASE again after it.
- `test_l1_versions.py`, `test_l1_display.py`, `test_l1_requests.py`: 20 failed, 31 passed (run `implementor-20261229182709-4272`).
- `test_l1_docs.py`: 17 of 17 failed. `l1-display-name.test.mjs`: 1 of 1 failed.

These rows pass at BASE also:

- E17, E26, E30 (download), E31 and E33 state installed behaviour that must stay.
- E5, E6, E7, E8 (the conflict), E13 and E15: v1 refuses each row of these tests, because the display name of row R is not the handle in the URL, or because the scope check comes first. They test the check of v2 only at the code head.

## Evidence for each criterion

| Criterion | Rows | Tests |
| --- | --- | --- |
| AC1 | E1 to E16, E23 to E25 | `test_l1_mapper.py`: the tests have the row number in the name |
| AC2 | E1, E17 to E22, E37 to E39, E41, E43, E44 | `test_l1_versions.py` |
| AC3 | E17 | `test_l1_versions.py::test_e17…`; `git diff BASE` has no file of `tests/fixtures/s27`; the S27 suites pass |
| AC4 | E26, E27, E28 | `test_l1_mapper.py::test_e26…`, `test_e27…`, `test_e28…`; the schedule cases of E26 are in `test_l1_versions.py` |
| AC5 | E29 to E34, E40 | `test_l1_requests.py` |
| AC6 | E35, E36 | `test_l1_docs.py` |
| AC7 | E42 | `test_l1_display.py` (the two screens, EN and KO); `tests/client/l1-display-name.test.mjs` |

- E18, E19 and E38 are one sequence in one test. E29 and E34 are one test.
- "No other text of the catalogs changes" (AC7, E42) is proved by `git diff BASE HEAD -- src/smi_review`: four lines are different and no key is different. No test pins the full catalog, because M2 changes the catalog at the same time.
- Privacy: the added lines have only the invented handles `example`, `Example`, `other` and `brand`, and the invented name of the brief.

## Edits of existing files with approval

All old texts and values were the same at BASE as in the contract. The lines below are the lines at the code head.

| File | Lines | Edit |
| --- | --- | --- |
| `tests/test_live_discovery.py` | 78 | `post()`: `account_id` `example`, `profile_username` `Example Studio` |
| | 175 | `post(account_id='other')` |
| | 321 | `…:v2` |
| | 135, 137, 462, 505 | 30 seconds in place of 10 |
| `tests/test_live_schedules.py` | 166, 227 | 30 seconds in place of 10 |
| `tests/test_s27_checkpoints.py` | 126, 158 | 30 seconds in place of 20 |
| `tests/test_s27_reads.py` | 598 | 30 seconds in place of 20 |
| `tests/test_s27_avoidance.py` | 31 | `account_id=handle` |
| `tests/test_s27_plans.py` | 285 | `account_id='other'` |
| `tests/test_source_namespaces.py` | 34, 49 | `account_id` added; `…:v2` |
| `tests/test_source_capability_receipts.py` | 157 | `account_id` added |
| `tests/fixtures/s28/plans.json` | eight values | 1048351 becomes 1048319 |
| `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md` | 11, 12 | The handle rule |

The integrity guard exits with 1 and names only these ten files. The product owner must approve them. The guard is not a pass.

## Checks

| Check | Result |
| --- | --- |
| ruff, types, imports, `tools/check_docs.py`, `tools/check_client.mjs` | Pass |
| Node, 43 files | 848 passed, 0 failed, 107 s |
| Python, 231 files in 7 serial parts | 7823 passed, 18 failed, 1037 errors, 5539 s |
| Python, 29 files again alone | 1704 passed, 0 failed, 2424 s |
| Coverage of the changed product lines | 100 % (20 of 20 lines) |

There was no full pytest run and no recorder run, as the ticket says.

### The parts

| Part | Files | Run | Result | Time |
| --- | ---: | --- | --- | ---: |
| 1 | 38 | `implementor-20261229183036-27816` | 4 failed, 891 passed, 110 errors | 1152 s |
| 2 | 33 | `implementor-20261229184952-99101` | 2 failed, 1382 passed, 81 errors | 918 s |
| 3 | 32 | `implementor-20261229190514-70129` | 3 failed, 1082 passed, 477 errors | 387 s |
| 4 | 32 | `implementor-20261229191143-39940` | 3 failed, 734 passed, 352 errors | 1291 s |
| 5 | 32 | `implementor-20261229193317-21084` | 1873 passed | 597 s |
| 6 | 32 | `implementor-20261229194317-7071` | 2 failed, 966 passed, 17 errors | 513 s |
| 7 | 32 | `implementor-20261229195153-80198` | 4 failed, 895 passed | 681 s |

### Causes of the failures

- **1037 errors: the database.** The server closed the connection in the setup or the end of a test. One earlier focused run got the message `the database system is in recovery mode`. The cause in the server is not known.
- **14 failures: the same time as these errors.** Eleven have the connection error itself. Three show a result of it: `test_e70_dr3…` (no tick time), `test_ac6_e57…[True]` (no receipt in the reply) and `test_e110_e111…[repeated reason]` (status 503). That these three have the same cause is a conclusion from the time and from the rerun; their own output does not name the database.
- **4 failures: Python 3.14.** All are the `depth-10000` cases of `test_task_status.py`, which the ticket lists as known. The same four fail with `src` and `docs` of BASE on the same interpreter (run `implementor-20261229204707-54597`).

Each file with a lost connection passed alone. The two outcomes:

| File | First outcome | Alone | Run of the rerun |
| --- | --- | --- | --- |
| `test_discovery_history.py` | part 4: 1 failed, 26 errors | 28 passed | `implementor-20261229200328-79459` |
| `test_discovery_rows.py` | part 1: 2 failed, 5 errors | 28 passed | `implementor-20261229200403-84714` |
| `test_graph_screen.py` | part 4: 0 failed, 28 errors | 130 passed | `implementor-20261229201507-77322` |
| `test_l1_mapper.py` | part 1: 1 failed, 6 errors | 44 passed | `implementor-20261229201700-93977` |
| `test_research_reads.py` | part 4: 1 failed, 17 errors | 20 passed | `implementor-20261229201733-98557` |
| `test_runtime_health.py` | part 4: 0 failed, 22 errors | 24 passed | `implementor-20261229201816-5227` |
| `test_runtime_tick.py` | part 2: 2 failed, 81 errors | 117 passed | `implementor-20261229201827-6961` |
| `test_s19_live_volume.py` | part 4: 0 failed, 40 errors | 55 passed | `implementor-20261229201924-15376` |
| `test_s20_client_values.py` | part 4: 0 failed, 1 errors | 2 passed | `implementor-20261229201942-17897` |
| `test_s20_polling_owner.py` | part 4: 0 failed, 35 errors | 35 passed | `implementor-20261229201950-18922` |
| `test_s21_history_points.py` | part 4: 0 failed, 87 errors | 88 passed | `implementor-20261229202015-22751` |
| `test_s23_engagement_runtime.py` | part 4: 0 failed, 36 errors | 37 passed | `implementor-20261229202146-35965` |
| `test_s24_coverage.py` | part 4: 0 failed, 8 errors | 20 passed | `implementor-20261229202223-40921` |
| `test_s24_results.py` | part 4: 1 failed, 20 errors | 29 passed | `implementor-20261229202233-42443` |
| `test_s26_damage.py` | part 3: 0 failed, 131 errors | 178 passed | `implementor-20261229202250-45150` |
| `test_s26_scope_command.py` | part 3: 1 failed, 49 errors | 59 passed | `implementor-20261229202614-73747` |
| `test_s26_signoff_checks.py` | part 4: 0 failed, 7 errors | 7 passed | `implementor-20261229202641-77870` |
| `test_s27_avoidance.py` | part 6: 1 failed, 10 errors | 41 passed | `implementor-20261229202653-79758` |
| `test_s27_plans.py` | part 3: 0 failed, 29 errors | 93 passed | `implementor-20261229202840-94884` |
| `test_s27_reads.py` | part 4: 0 failed, 25 errors | 179 passed | `implementor-20261229202952-5575` |
| `test_s27_recovery.py` | part 6: 1 failed, 7 errors | 29 passed | `implementor-20261229203338-37521` |
| `test_s28_reads.py` | part 3: 2 failed, 48 errors | 95 passed | `implementor-20261229203416-43188` |
| `test_s29_delivery.py` | part 3: 0 failed, 88 errors | 88 passed | `implementor-20261229203732-71254` |
| `test_s29_screen.py` | part 3: 0 failed, 9 errors | 11 passed | `implementor-20261229203821-78101` |
| `test_s30_governed.py` | part 3: 0 failed, 52 errors | 55 passed | `implementor-20261229203849-82020` |
| `test_source_selection_tasks.py` | part 1: 1 failed, 63 errors | 97 passed | `implementor-20261229203939-89456` |
| `test_task_lineage_support.py` | part 1: 0 failed, 6 errors | 6 passed | `implementor-20261229204050-99687` |
| `test_task_reads_http.py` | part 3: 0 failed, 71 errors | 72 passed | `implementor-20261229204313-20692` |
| `test_tasks.py` | part 1: 0 failed, 30 errors | 37 passed | `implementor-20261229204440-33167` |

The coverage combines the seven parts and the 29 reruns.

## Selection

`pilot.py L1 BASE` gave 217 Python and 34 Node files. The caller review added 14 Python and 9 Node files with `--add`. The pilot did not give HOLD.

### Caller review of `review_paths`

The callers are the source modules that import the path. The tests are the selected files that import the path or one of these callers.

**Keyword collector and mapper.** Affected rule: the handle and the URL form of a returned row, the mapper key of a new derivation and of a new history row, and the delay after a pending reply.

- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: callers `smi_tasks/__init__.py`, `smi_tasks/contracts.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/store.py`, `smi_tasks/proposals.py`, `smi_tasks/schedules/__init__.py`, `smi_tasks/status.py`, `smi_tasks/store.py`, `smi_tasks/worker.py`.
- `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- Tests (81): `test_agent_tools.py`, `test_alert_investigations.py`, `test_assistant.py`, `test_assistant_enrichment.py`, `test_automated_interpretation.py`, `test_campaign_coverage.py`, `test_campaign_regeneration.py`, `test_campaigns.py`, `test_completion_inbox.py`, `test_conversation_http.py`, `test_cost_admission.py`, `test_cost_reconciliation.py`, `test_costs.py`, `test_current_comparisons.py`, `test_discovery_api.py`, `test_discovery_damage.py`, `test_discovery_display.py`, `test_discovery_history.py`, `test_discovery_owner.py`, `test_discovery_parity.py`, `test_discovery_rows.py`, `test_keyword_discovery.py`, `test_l1_mapper.py`, `test_l1_versions.py`, `test_live_discovery.py`, `test_live_schedules.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_quantitative_alerts.py`, `test_research_commands.py`, `test_research_features.py`, `test_research_gatefix2.py`, `test_research_parity.py`, `test_research_r1.py`, `test_research_reads.py`, `test_research_reply_budget.py`, `test_research_retirement.py`, `test_runtime_acceptance.py`, `test_runtime_config.py`, `test_runtime_docs.py`, `test_runtime_health.py`, `test_runtime_runnable.py`, `test_s19_live_volume.py`, `test_s23_app_routes.py`, `test_s24_app.py`, `test_s26_competing_workers.py`, `test_s27_checkpoints.py`, `test_s27_docs.py`, `test_s27_legacy.py`, `test_s27_plans.py`, `test_s27_reads.py`, `test_s27_recovery.py`, `test_s27_signoff_checks.py`, `test_s28_plans.py`, `test_s28_reads.py`, `test_s28_review.py`, `test_s28_route.py`, `test_s29_owner_events.py`, `test_s29_reads.py`, `test_schedule_allowance.py`, `test_schedules.py`, `test_semantic_alerts.py`, `test_source_capabilities.py`, `test_source_capability_receipts.py`, `test_source_namespaces.py`, `test_source_selection_campaign.py`, `test_source_selection_gatefix.py`, `test_source_selection_history.py`, `test_source_selection_live.py`, `test_source_selection_tasks.py`, `test_supplementation.py`, `test_task_callers.py`, `test_task_concurrency.py`, `test_task_events.py`, `test_task_lineage.py`, `test_task_parity.py`, `test_task_reads_http.py`, `test_task_recovery.py`, `test_task_retirement.py`, `test_task_status.py`, `test_tasks.py`.

**Client texts.** Affected rule: the text of the source field `profile_username` on the conversation screen, on the graph screen and in the missing-information texts of an investigation.

- `src/smi_review/static/client/catalogs.mjs`: callers `smi_review/static/client/conversations.mjs`, `smi_review/static/client/decision-briefs.mjs`, `smi_review/static/client/decision-results.mjs`, `smi_review/static/client/decision-ui.mjs`, `smi_review/static/client/discovery.mjs`, `smi_review/static/client/graph-display.mjs`, `smi_review/static/client/i18n.mjs`, `smi_review/static/client/inbox-display.mjs`, `smi_review/static/client/inbox.mjs`, `smi_review/static/client/investigation-display.mjs`, `smi_review/static/client/learning-display.mjs`, `smi_review/static/client/learning.mjs`, `smi_review/static/client/monitoring-display.mjs`, `smi_review/static/client/monitoring-history-display.mjs`, `smi_review/static/client/research.mjs`, `smi_review/static/client/spending-display.mjs`, `smi_review/static/client/tasks.mjs`, `smi_review/static/client/workspace.mjs`.
- Tests (38): `client/api.test.mjs`, `client/conversations.test.mjs`, `client/decisions-catalog.test.mjs`, `client/decisions-retirement.test.mjs`, `client/decisions.test.mjs`, `client/discovery-display.test.mjs`, `client/discovery.test.mjs`, `client/freshness.test.mjs`, `client/graph-display.test.mjs`, `client/graph.test.mjs`, `client/h3-registry.test.mjs`, `client/i18n.test.mjs`, `client/inbox-display.test.mjs`, `client/inbox-screen.test.mjs`, `client/investigation-display.test.mjs`, `client/investigation-parity.test.mjs`, `client/investigation-screen.test.mjs`, `client/l1-display-name.test.mjs`, `client/learning-display.test.mjs`, `client/learning-gate.test.mjs`, `client/learning-parity.test.mjs`, `client/learning.test.mjs`, `client/m2-model.test.mjs`, `client/monitoring-display.test.mjs`, `client/monitoring-engagement.test.mjs`, `client/monitoring-history-screen.test.mjs`, `client/monitoring-history.test.mjs`, `client/monitoring-missing-fields.test.mjs`, `client/monitoring-parity.test.mjs`, `client/monitoring-shift.test.mjs`, `client/monitoring.test.mjs`, `client/research.test.mjs`, `client/s28-plan.test.mjs`, `client/spending-display-gf2.test.mjs`, `client/spending.test.mjs`, `client/task-plan.test.mjs`, `client/tasks.test.mjs`, `client/workspace.test.mjs`.

**Other documents.** `docs/costs.md`, `docs/data-model.md`, `docs/source-integrations.md`, `docs/tasks.md`, `docs/user-guide.md`: `tests/test_l1_docs.py`, the selected document tests and `tools/check_docs.py`.

**Changed tests and helpers.** `tests/client/l1-display-name.test.mjs`, `tests/fixtures/s28/plans.json`, `tests/l1_support.py`, `tests/test_l1_display.py`, `tests/test_l1_docs.py`, `tests/test_l1_mapper.py`, `tests/test_l1_requests.py`, `tests/test_l1_versions.py`, `tests/test_live_discovery.py`, `tests/test_live_schedules.py`, `tests/test_s27_avoidance.py`, `tests/test_s27_checkpoints.py`, `tests/test_s27_plans.py`, `tests/test_s27_reads.py`, `tests/test_source_capability_receipts.py`, `tests/test_source_namespaces.py`: each test file is selected itself; the helpers go to the files that import them, and all these files are selected.

### Suites that the caller review added (23)

- `tests/client/decisions-catalog.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/decisions-retirement.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/decisions.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/freshness.test.mjs`: imports the caller `smi_review/static/client/i18n.mjs`.
- `tests/client/graph-display.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/graph.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/i18n.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/monitoring-missing-fields.test.mjs`: imports the caller `smi_review/static/client/i18n.mjs`, `smi_review/static/client/monitoring-display.mjs`.
- `tests/client/workspace.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/test_assistant.py`: imports the caller `smi_tasks/__init__.py`.
- `tests/test_bright_data.py`: names a changed interface.
- `tests/test_campaigns.py`: imports the caller `smi_tasks/__init__.py`.
- `tests/test_conversation_display.py`: names a changed interface.
- `tests/test_criteria_interpretation.py`: names a changed interface.
- `tests/test_current_comparisons.py`: imports the caller `smi_tasks/__init__.py`.
- `tests/test_graph_parity.py`: names a changed interface.
- `tests/test_graph_screen.py`: names a changed interface.
- `tests/test_research_reply_budget.py`: imports the changed `smi_ingestion/adapters/tiktok_keyword/__init__.py`.
- `tests/test_runtime_config.py`: imports the caller `smi_tasks/__init__.py`, `smi_tasks/schedules/__init__.py`.
- `tests/test_s19_live_windows.py`: names a changed interface.
- `tests/test_s26_client_display.py`: names a changed interface.
- `tests/test_s29_client_display.py`: names a changed interface.
- `tests/test_selection_policy.py`: names a changed interface.

### Selected Python files (231)

`test_agent_tools.py`, `test_alert_investigations.py`, `test_assistant.py`, `test_assistant_enrichment.py`, `test_automated_interpretation.py`, `test_bright_data.py`, `test_campaign_coverage.py`, `test_campaign_regeneration.py`, `test_campaigns.py`, `test_completion_inbox.py`, `test_conversation_display.py`, `test_conversation_docs.py`, `test_conversation_http.py`, `test_conversation_journeys.py`, `test_conversation_parity.py`, `test_conversation_retention.py`, `test_conversation_retirement.py`, `test_cost_admission.py`, `test_cost_reconciliation.py`, `test_costs.py`, `test_criteria_interpretation.py`, `test_current_comparisons.py`, `test_d1_campaign_command.py`, `test_d1_setup.py`, `test_decisions_commands.py`, `test_decisions_docs.py`, `test_decisions_retirement.py`, `test_discovery_api.py`, `test_discovery_damage.py`, `test_discovery_display.py`, `test_discovery_docs.py`, `test_discovery_history.py`, `test_discovery_owner.py`, `test_discovery_parity.py`, `test_discovery_retirement.py`, `test_discovery_rows.py`, `test_graph_docs.py`, `test_graph_parity.py`, `test_graph_screen.py`, `test_h3_docs_freshness.py`, `test_h3_registries.py`, `test_h3_registries_db.py`, `test_h3_registry_golden.py`, `test_h5_check_speed.py`, `test_h5_static_tools.py`, `test_keyword_discovery.py`, `test_l1_display.py`, `test_l1_docs.py`, `test_l1_mapper.py`, `test_l1_requests.py`, `test_l1_versions.py`, `test_live_discovery.py`, `test_live_recent.py`, `test_live_schedules.py`, `test_lock_coordination_isolation.py`, `test_m2_client_reads.py`, `test_m2_configuration.py`, `test_m2_docs.py`, `test_m2_documents.py`, `test_m2_endpoint.py`, `test_m2_features.py`, `test_m2_readiness.py`, `test_m2_status_reason.py`, `test_m2_transport.py`, `test_monitoring_promotion.py`, `test_operational_reviews.py`, `test_operational_reviews_isolation.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_quantitative_alerts.py`, `test_research_commands.py`, `test_research_docs.py`, `test_research_features.py`, `test_research_gatefix.py`, `test_research_gatefix2.py`, `test_research_parity.py`, `test_research_r1.py`, `test_research_r1_display.py`, `test_research_reads.py`, `test_research_reply_budget.py`, `test_research_retirement.py`, `test_runtime_acceptance.py`, `test_runtime_cli.py`, `test_runtime_config.py`, `test_runtime_docs.py`, `test_runtime_health.py`, `test_runtime_maintenance.py`, `test_runtime_monitoring.py`, `test_runtime_process.py`, `test_runtime_runnable.py`, `test_runtime_tick.py`, `test_s19_live_semantic.py`, `test_s19_live_volume.py`, `test_s19_live_windows.py`, `test_s19_r1_proofs.py`, `test_s19_r2_fixes.py`, `test_s19_regression_docs.py`, `test_s20_alert_owners.py`, `test_s20_client_display.py`, `test_s20_client_values.py`, `test_s20_docs.py`, `test_s20_enablement.py`, `test_s20_monitoring_commands.py`, `test_s20_monitoring_limits.py`, `test_s20_monitoring_reads.py`, `test_s20_monitoring_routes.py`, `test_s20_polling_owner.py`, `test_s20_recent_owner.py`, `test_s20_retirement.py`, `test_s20_signoff_checks.py`, `test_s21_client_display.py`, `test_s21_client_values.py`, `test_s21_docs.py`, `test_s21_history_points.py`, `test_s21_history_read.py`, `test_s21_history_routes.py`, `test_s21_history_rows.py`, `test_s22_alert_versions.py`, `test_s22_commands.py`, `test_s22_concurrency.py`, `test_s22_docs.py`, `test_s22_fixture.py`, `test_s22_gate_fix.py`, `test_s22_inheritance.py`, `test_s22_lost_checks.py`, `test_s22_lost_support.py`, `test_s22_owners.py`, `test_s22_parity.py`, `test_s22_reads.py`, `test_s22_retirement.py`, `test_s22_rows.py`, `test_s23_app_routes.py`, `test_s23_engagement_docs.py`, `test_s23_engagement_method.py`, `test_s23_engagement_runtime.py`, `test_s23_engagement_storage.py`, `test_s23_installed_behaviour.py`, `test_s23_m1_routes.py`, `test_s24_app.py`, `test_s24_client_values.py`, `test_s24_configuration.py`, `test_s24_coverage.py`, `test_s24_docs.py`, `test_s24_eligibility.py`, `test_s24_execution.py`, `test_s24_investigations.py`, `test_s24_m1_routes.py`, `test_s24_reads.py`, `test_s24_results.py`, `test_s24_runtime.py`, `test_s26_agent_tool.py`, `test_s26_client_display.py`, `test_s26_client_values.py`, `test_s26_competing_workers.py`, `test_s26_damage.py`, `test_s26_docs.py`, `test_s26_gf2.py`, `test_s26_owner_unchanged.py`, `test_s26_parity.py`, `test_s26_reads.py`, `test_s26_rules.py`, `test_s26_scope_command.py`, `test_s26_signoff_checks.py`, `test_s26_tolerant_reads.py`, `test_s27_avoidance.py`, `test_s27_checkpoints.py`, `test_s27_docs.py`, `test_s27_legacy.py`, `test_s27_plans.py`, `test_s27_reads.py`, `test_s27_reconcile.py`, `test_s27_recovery.py`, `test_s27_signoff_checks.py`, `test_s28_docs.py`, `test_s28_plans.py`, `test_s28_reads.py`, `test_s28_review.py`, `test_s28_route.py`, `test_s29_client_display.py`, `test_s29_client_values.py`, `test_s29_commands.py`, `test_s29_configuration.py`, `test_s29_delivery.py`, `test_s29_docs.py`, `test_s29_notifications.py`, `test_s29_owner_events.py`, `test_s29_parity.py`, `test_s29_reads.py`, `test_s29_runtime.py`, `test_s29_screen.py`, `test_s29_signoff_checks.py`, `test_s29_transport.py`, `test_s30_client_display.py`, `test_s30_client_values.py`, `test_s30_commands.py`, `test_s30_docs.py`, `test_s30_governed.py`, `test_s30_lock_ask.py`, `test_s30_owners.py`, `test_s30_parity.py`, `test_s30_signoff_checks.py`, `test_schedule_allowance.py`, `test_schedules.py`, `test_selection_policy.py`, `test_semantic_alerts.py`, `test_source_capabilities.py`, `test_source_capabilities_api.py`, `test_source_capability_docs.py`, `test_source_capability_receipts.py`, `test_source_namespaces.py`, `test_source_selection_campaign.py`, `test_source_selection_gatefix.py`, `test_source_selection_gatefix2.py`, `test_source_selection_history.py`, `test_source_selection_live.py`, `test_source_selection_tasks.py`, `test_supplementation.py`, `test_task_callers.py`, `test_task_concurrency.py`, `test_task_docs.py`, `test_task_events.py`, `test_task_lineage.py`, `test_task_lineage_support.py`, `test_task_parity.py`, `test_task_reads_http.py`, `test_task_recovery.py`, `test_task_reply_budget.py`, `test_task_retirement.py`, `test_task_status.py`, `test_tasks.py`, `test_verification_clock.py`.

### Selected Node files (43)

`api.test.mjs`, `conversations.test.mjs`, `decisions-catalog.test.mjs`, `decisions-retirement.test.mjs`, `decisions.test.mjs`, `discovery-display.test.mjs`, `discovery.test.mjs`, `freshness.test.mjs`, `graph-display.test.mjs`, `graph.test.mjs`, `h3-registry.test.mjs`, `i18n.test.mjs`, `inbox-display.test.mjs`, `inbox-screen.test.mjs`, `investigation-display.test.mjs`, `investigation-form-check.test.mjs`, `investigation-form-shift.test.mjs`, `investigation-form.test.mjs`, `investigation-parity.test.mjs`, `investigation-screen.test.mjs`, `l1-display-name.test.mjs`, `learning-display.test.mjs`, `learning-form.test.mjs`, `learning-gate.test.mjs`, `learning-parity.test.mjs`, `learning-screen.test.mjs`, `learning.test.mjs`, `m2-model.test.mjs`, `monitoring-display.test.mjs`, `monitoring-engagement.test.mjs`, `monitoring-history-screen.test.mjs`, `monitoring-history.test.mjs`, `monitoring-missing-fields.test.mjs`, `monitoring-parity.test.mjs`, `monitoring-shift.test.mjs`, `monitoring.test.mjs`, `research.test.mjs`, `s28-plan.test.mjs`, `spending-display-gf2.test.mjs`, `spending.test.mjs`, `task-plan.test.mjs`, `tasks.test.mjs`, `workspace.test.mjs`.

### Deferred to the group check (92)

`client/composer.test.mjs`, `client/graph-layout.test.mjs`, `client/graph-state.test.mjs`, `client/inbox-form.test.mjs`, `client/monitoring-form.test.mjs`, `client/schedule-form.test.mjs`, `client/spending-form-gf1.test.mjs`, `client/spending-form.test.mjs`, `test_cli.py`, `test_client_foundation.py`, `test_conversation_command_order.py`, `test_conversation_configuration.py`, `test_conversation_reads.py`, `test_conversation_reply_budget.py`, `test_conversation_unreadable.py`, `test_conversations.py`, `test_decisions_governed.py`, `test_decisions_governed_bounds.py`, `test_decisions_governed_shortlist.py`, `test_decisions_history.py`, `test_decisions_parity.py`, `test_decisions_parity_reads.py`, `test_decisions_regeneration.py`, `test_decisions_reply_budget.py`, `test_decisions_request_identity.py`, `test_decisions_revocation_http.py`, `test_decisions_transport.py`, `test_edge_cases_composition.py`, `test_edge_cases_database.py`, `test_edge_cases_hostile.py`, `test_edge_cases_library.py`, `test_edge_cases_text.py`, `test_evidence_sets.py`, `test_graph.py`, `test_graph_display.py`, `test_graph_owner_s18.py`, `test_graph_pages.py`, `test_h1_corrections.py`, `test_h1_guard.py`, `test_h1_integration.py`, `test_h1_record.py`, `test_h1_round2.py`, `test_h1_round3.py`, `test_h1_round4.py`, `test_h1_round6.py`, `test_http.py`, `test_knowledge.py`, `test_knowledge_queries.py`, `test_monitoring_planning.py`, `test_pilot_evaluation.py`, `test_pilot_retrieval.py`, `test_pipeline.py`, `test_publications.py`, `test_ranked_recommendations.py`, `test_recent_monitoring.py`, `test_recommendations.py`, `test_repository_checks.py`, `test_retrieval_terms.py`, `test_review.py`, `test_role_worktrees.py`, `test_role_worktrees_accept.py`, `test_role_worktrees_entry.py`, `test_role_worktrees_evidence.py`, `test_role_worktrees_round1.py`, `test_role_worktrees_round2.py`, `test_role_worktrees_round3.py`, `test_role_worktrees_round4.py`, `test_s07_r1_fixes.py`, `test_s07_r2_fixes.py`, `test_s07_r3_fixes.py`, `test_s19_r1_fixes.py`, `test_s20_registries.py`, `test_s23_engagement_configuration.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_statistic.py`, `test_s24_method.py`, `test_s24_validator.py`, `test_s30_faults.py`, `test_s30_gate.py`, `test_s30_reads.py`, `test_s30_shell.py`, `test_shortlist_curation.py`, `test_tiktok_oembed.py`, `test_tiktok_web.py`, `test_workspace_current.py`, `test_workspace_gf1.py`, `test_workspace_gf2.py`, `test_workspace_gf3.py`, `test_workspace_gf4.py`, `test_workspace_gf5.py`, `test_workspace_http.py`, `test_workspace_inspector.py`.

## Known limits and notes

- No live provider was called. The live behaviour of v2 is not verified.
- It is not known if a real row can have a `/photo/` URL. The mapper accepts the form that the contract gives.
- The contract says that `profile_username` and `nickname` have the same text in each catalog. In the conversation catalog in EN, `nickname` has the text `Display name of the account`. The meaning is the same, and AC7 does not permit a change of it.
- The missing-information texts of an investigation read the same key, so they show the new text also.
- M2 changes `docs/source-integrations.md`, `docs/costs.md`, `docs/user-guide.md` and `catalogs.mjs` at the same time. L1 did not change the two sentences that the ticket keeps for M2.
