# S28-r1corr implementor report: correction round 1

## Identity

- Role: Implementor. Ticket: S28-r1corr. Worktree: the managed implementor worktree, branch `integration/pilot-roadmap`.
- Ticket base: `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`. Start: `f42747add33a5a5096ee1b8b1dabf6110ba8eca2`.
- Code head: `9e2a8d9b797a096ec139641cf40e254f26686b14`. The report and the summary come after this head. No push and no merge.

## Corrections

For each root cause, the failing test is committed first.

| ID | Test commit | Fix commit |
| --- | --- | --- |
| C1 | `70c1c7a1` | `4c38cc2d` |
| C2 | `4650ee49` | `78849b5b` |
| C3 | `05336b1d` | `808bcd83` |
| C4 | `b90c71b7` | `ab067a4c` |

The decision tests are in `61c91cc0`. The contract amendments are in `9e2a8d9b`.

### C1: a value that is not readable under a key that the reader does not use

- Fix: `_detail_rows(payload, kind, names)` in `bright_data.py` is the one decoding rule. It marks a too long integer and a too deep container, and
  it refuses the response only when a used key holds a mark. The used keys are the requested keys of the kind and the keys that its reader also
  reads: `error`, `error_code` and `status`, and `author_id` for `post_history` only.
- Text that is not JSON stays refused, also inside a container that is cut and for the constants `NaN` and `Infinity`. The new function
  `_cut_detail` decodes the cut text. `stored_json.py` did not change.
- Instances: `BrightDataDetailCollector.collect` and `BrightDataDetailMapper.normalize`, for `profile_metrics` and `post_history`; a long integer,
  a deep container, and a long integer in a deep container; `author_id` in a `profile_metrics` row; an unreadable value that a later value of the
  same key replaces (S28-D9).
- Comparison with the old rule on 300,000 random texts with no long integer and no deep container: the same result for each text (86,656 accepted).
  The time grows linearly to a depth of 160,000 (0.06 s).
- Changed inputs of new S28 tests, as `accepted.md` permits: the two E48 tests use `play_count` in place of `followers` for `post_history`. The
  expected values stay. One is in `test_s28_route.py` and one is in `test_s28_plans.py`.

### C2: stored `field_support` that does not agree with its step

- Fix: `_field_support` in `plans/store.py` compares `unsupported` with the list of the capability entry of the route, and `requested` with the
  saved `bounds.records`. A null or unreadable `bounds` skips the second comparison. A route that is not readable allows the list of each detail route.
- Instances: the kinds `profile_metrics`, `post_history` and `nickname`; an empty list, a list of another route, a missing name and another order;
  `requested` below the bound; a readable route that is no detail route. The owner read and TR2 use the same function.

### C3: a selected step of a kind that is not installed

- Fix: `_permission` in `plans/__init__.py` checks the installed kind again after the support. A step with no dispatch record stops with
  `capability_unavailable`. A step with a dispatch record continues to the cost admission, which gives the E93 result and sends nothing.
- The check reads the public port `UsageAccounting.task_operations`. `smi_costs` did not change. The check comes before the cost admission, so an
  exhausted allowance does not hide the reason.
- Instances: `profile_metrics`, `post_history`, and `nickname` when its route is no longer installed. The version of a nickname policy still has no effect.

### C4: the empty list in the source contract

- Fix: one paragraph of `docs/source-integrations.md`. No other document has this error (`git grep` for "no mapped record" and "empty list").

### Documents that changed with the code

`docs/source-integrations.md` (C1, C4), `docs/tasks.md` (C2, C3) and `src/smi_tasks/plans/AGENTS.md` (C2, C3; protected, already in the list of 7).

## Decisions

| Decision | Tests | Result on the product code |
| --- | --- | --- |
| S28-D3 | `test_d3_the_installed_permalink_rule_decides_each_address_form` | `m.tiktok.com` and a query: mapped, and `post_url` is the canonical address. A fragment and `http`: `profile_not_corroborated` |
| S28-D4 | `test_d4_a_value_that_is_not_true_is_no_provider_error`, `test_d4_a_true_value_or_the_error_status_is_a_provider_error` | as decided, for both kinds |
| S28-D5 | `test_d5_an_absent_or_null_profile_address_goes_to_the_permalink_rule` | as decided |
| S28-D6 | four tests `test_d6_...` in `test_s28_reads.py` | position 100 counts and 101 does not; another kind and another native ID do not count; at one time the smaller task ID is earlier |
| S28-D7 | `test_d7_...` and E110 cases | corrected with C2 |
| S28-D8 | `test_d8_two_workers_that_start_together_send_one_request`, `test_d8_a_second_worker_at_the_dispatch_sends_nothing` | one detail request, one detail cost operation, two different members in one publication |
| S28-D9 | two tests `test_d9_...` in `test_s28_route.py` | the last value counts |
| S28-D10 | `test_d10_the_ten_items_of_an_empty_and_of_a_refused_response` | the literal ten items for E185 and E47 |

First runs that failed: two tests failed in their first form because of their setup. I confirmed each cause with a probe, and I changed no product code
and no expected value of a decision.

- D8: my helper waited for a blocked second worker. The installed task lock does not block: the second worker returns the open task immediately.
  The test stopped in the helper before its assertions.
- D6, an additional case (a task that is submitted first and finishes last): the later task had retained the support, so the first task stopped with
  `field_already_supported`. Now both replies are pending.

The contract has one amendment line for each of S28-D1 to S28-D9.

### S28-D11: the two Korean texts for the owner

| Key | English | Korean |
| --- | --- | --- |
| `task.planField.post_history` | Posts that the source returned (not a complete history; posts can be outside the publication window) | 출처가 반환한 게시물(전체 기록이 아니며 게시 기간 밖의 게시물이 있을 수 있음) |
| `task.planFieldSupport.no_rows_returned` | The source returned no posts. This does not show that the account has no posts. | 출처가 게시물을 반환하지 않았습니다. 계정에 게시물이 없다는 뜻은 아닙니다. |

## Checks at the code head

No full pytest ran, as the ticket requires. The recorder did not run. The tree was clean and the head was the same before and after each run.

| Check | Result |
| --- | --- |
| ruff, mypy, import contracts, `tools/check_docs.py`, `node tools/check_client.mjs` | pass (12 contracts; 5,074 keys; 1,813 references) |
| `pilot.py S28` | `requires caller review`; 201 Python and 33 Node files. With the caller review: 223 and 41 |
| Selected Node files (41) | 840 passed, 0 failed, 107 s (Node 25.2.1), at the same time as part 1 |
| Selected Python files (223) | seven serial parts, 5,584 s: 8,723 passed, 14 failed, 261 errors. Then 12 runs of one file, 2,016 s |
| Changed-line coverage | 98.82 % (424 lines, 5 missing), the parts and the reruns combined |
| `check_test_integrity.py --base 8cacd7d4` | exit 1, as expected: the 7 `AGENTS.md` files and the 13 files of T1 to T13, no other file |

Total test time: 127 minutes for Python and 2 minutes for Node.

### Python parts

| Part | Files | Result | Seconds | Managed run |
| --- | --- | --- | --- | --- |
| 1 | 32 | 1 failed, 1143 passed, 5 errors | 833 | `implementor-20261229160244-15625` |
| 2 | 32 | 1 failed, 1630 passed, 6 errors | 459 | `implementor-20261229161641-41490` |
| 3 | 32 | 6 failed, 758 passed, 64 errors | 478 | `implementor-20261229162423-47052` |
| 4 | 32 | 1291 passed | 1,105 | `implementor-20261229163225-54608` |
| 5 | 32 | 2 failed, 1059 passed | 946 | `implementor-20261229165052-67498` |
| 6 | 32 | 3 failed, 1381 passed, 127 errors | 810 | `implementor-20261229170641-79255` |
| 7 | 31 | 1 failed, 1461 passed, 59 errors | 952 | `implementor-20261229172014-426` |

### Failures and their causes

- **Lost database connections: 7 failures and 261 errors in 10 files.** One message: "server closed the connection unexpectedly" from port 6543.
- **Python 3.14: 6 failures, on the ticket list.** `test_task_status.py` (4) and `test_graph_pages.py` (2). `test_role_worktrees_round3.py` is not in the selection.
- **`test_task_lineage.py`: 1 failure, status 503 in place of 200.** The page gives 503 for a database error, and 65 connections were lost in the same part. The file passed alone. The
  lost connection is thus the probable cause, but the log of the test does not show the message.

Each of the 11 files ran again alone. Both outcomes stay here:

| File | Alone | Seconds | Managed run |
| --- | --- | --- | --- |
| `test_discovery_rows.py` | 1 failed, 22 passed, 6 errors | 186 | `implementor-20261229173639-43647` |
| `test_s28_plans.py` | 199 passed | 240 | `implementor-20261229173947-46512` |
| `test_s29_configuration.py` | 181 passed | 3 | `implementor-20261229174349-53183` |
| `test_s29_notifications.py` | 164 passed | 62 | `implementor-20261229174355-53294` |
| `test_s29_owner_events.py` | 110 passed | 155 | `implementor-20261229174459-55334` |
| `test_s29_runtime.py` | 44 passed | 26 | `implementor-20261229174736-58907` |
| `test_s29_screen.py` | 11 passed | 23 | `implementor-20261229174805-59191` |
| `test_s30_client_values.py` | 3 passed | 4 | `implementor-20261229174830-60063` |
| `test_s30_lock_ask.py` | 60 passed | 669 | `implementor-20261229174837-60269` |
| `test_s30_signoff_checks.py` | 3 passed | 5 | `implementor-20261229175949-73258` |
| `test_task_lineage.py` | 21 passed | 31 | `implementor-20261229175956-73538` |
| `test_discovery_rows.py` | 28 passed | 613 | `implementor-20261229180049-75187` |

`test_discovery_rows.py` failed in the part and in its first rerun, each time in `test_e12_e19_...` with the lost connection message, and passed in its second rerun. The S27 reports show the same
test with the same message, before S28. It opens many connections. The second rerun was slower (613 s against 186 s); a run of another role was active for a part of this time.

So the only failures without a passing rerun are the 6 of Python 3.14.

### Coverage

- Missing lines: `bright_data.py` 775, 776 (bytes that are not UTF-8) and 973 (an observation of another adapter); `plans/__init__.py` 312 (no run) and 390 (no shared cost configuration).
- `coverage xml` 7.17.5 merges the data of the parts into one file and deletes the parts. The combined file and the XML stay; the data of each part does not.

## Known limits

- A duplicate member name in one JSON object: the last value counts (S28-D9).
- An unreadable value under a used key of one post row refuses the complete response, as before (E48).
- The capability registry has no history. A later change of the `unavailable_fields` of a detail route needs a rule for the old rows. A docstring states it.
- A response of a retired version that is saved but not mapped ends with `source_failure`. The Validator raised no candidate for it, and it did not change.
- The limits of the S28-r1 report stay: the follower count as the only match of `profile_metrics`, and the migration limit of G24.
- The full pytest did not run in this ticket. The files in "Deferred to the group check" wait for the group record.

## Lessons applied

IMPLEM-001, 002, 004, 007, 010, 014, 015, 017, 019, 020, 021, 022 and 023; catalog C1.5, C2.8, C3.1 to C3.7, C5.1, C6.4, C6.5 and C6.10.

## Test selection

### Caller review of `review_paths`

The callers are the source modules that import the path. The tests are the selected files that import the path or one of these callers.

**Detail reader and transport.** Affected rule: C1, C4, S28-D2 to D5 and D9; the capability entries of the two detail routes.

- `src/smi_ingestion/adapters/bright_data.py`: callers `smi_ingestion/adapters/registry.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/codes.py`, `smi_tasks/worker.py`.
- `src/smi_ingestion/adapters/capabilities.py`: callers `smi_ingestion/adapters/selection.py`, `smi_monitoring/engagement/method.py`, `smi_review/configuration/settings.py`, `smi_review/configuration/sources.py`, `smi_review/workspace.py`, `smi_tasks/contracts.py`, `smi_tasks/discovery/history.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/codes.py`, `smi_tasks/plans/store.py`, `smi_tasks/store.py`, `smi_tasks/worker.py`.
- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: callers `smi_tasks/__init__.py`, `smi_tasks/contracts.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/store.py`, `smi_tasks/proposals.py`, `smi_tasks/schedules/__init__.py`, `smi_tasks/status.py`, `smi_tasks/store.py`, `smi_tasks/worker.py`.
- `src/smi_ingestion/adapters/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- `docs/source-integrations.md`: no import. It is read by the document tests or by the owner module beside it.
- Tests (95): `test_agent_tools.py`, `test_alert_investigations.py`, `test_assistant.py`, `test_assistant_enrichment.py`, `test_automated_interpretation.py`, `test_bright_data.py`, `test_campaign_coverage.py`, `test_campaign_regeneration.py`, `test_campaigns.py`, `test_completion_inbox.py`, `test_conversation_http.py`, `test_cost_admission.py`, `test_cost_reconciliation.py`, `test_costs.py`, `test_current_comparisons.py`, `test_discovery_api.py`, `test_discovery_damage.py`, `test_discovery_display.py`, `test_discovery_history.py`, `test_discovery_owner.py`, `test_discovery_parity.py`, `test_discovery_rows.py`, `test_edge_cases_composition.py`, `test_edge_cases_hostile.py`, `test_keyword_discovery.py`, `test_live_discovery.py`, `test_live_schedules.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_quantitative_alerts.py`, `test_research_commands.py`, `test_research_features.py`, `test_research_gatefix2.py`, `test_research_parity.py`, `test_research_r1.py`, `test_research_reads.py`, `test_research_reply_budget.py`, `test_research_retirement.py`, `test_runtime_acceptance.py`, `test_runtime_config.py`, `test_runtime_docs.py`, `test_runtime_health.py`, `test_runtime_runnable.py`, `test_s19_live_volume.py`, `test_s20_client_display.py`, `test_s23_app_routes.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_method.py`, `test_s24_app.py`, `test_s24_configuration.py`, `test_s24_coverage.py`, `test_s26_competing_workers.py`, `test_s26_scope_command.py`, `test_s27_checkpoints.py`, `test_s27_docs.py`, `test_s27_legacy.py`, `test_s27_plans.py`, `test_s27_reads.py`, `test_s27_recovery.py`, `test_s27_signoff_checks.py`, `test_s28_docs.py`, `test_s28_plans.py`, `test_s28_reads.py`, `test_s28_review.py`, `test_s28_route.py`, `test_s29_client_display.py`, `test_s29_owner_events.py`, `test_s29_reads.py`, `test_schedule_allowance.py`, `test_schedules.py`, `test_selection_policy.py`, `test_semantic_alerts.py`, `test_source_capabilities.py`, `test_source_capabilities_api.py`, `test_source_capability_docs.py`, `test_source_capability_receipts.py`, `test_source_namespaces.py`, `test_source_selection_campaign.py`, `test_source_selection_gatefix.py`, `test_source_selection_gatefix2.py`, `test_source_selection_history.py`, `test_source_selection_live.py`, `test_source_selection_tasks.py`, `test_supplementation.py`, `test_task_callers.py`, `test_task_concurrency.py`, `test_task_events.py`, `test_task_lineage.py`, `test_task_parity.py`, `test_task_reads_http.py`, `test_task_recovery.py`, `test_task_retirement.py`, `test_task_status.py`, `test_tasks.py`, `test_workspace_inspector.py`.

**Plan execution and reads.** Affected rule: C2, C3, S28-D1, D6 to D8 and D10.

- `src/smi_tasks/plans/__init__.py`: callers `smi_tasks/plans/store.py`, `smi_tasks/status.py`, `smi_tasks/store.py`, `smi_tasks/worker.py`.
- `src/smi_tasks/plans/store.py`: callers `smi_tasks/plans/__init__.py`.
- `src/smi_tasks/plans/codes.py`: callers `smi_tasks/plans/__init__.py`, `smi_tasks/plans/store.py`, `smi_tasks/status.py`, `smi_tasks/worker.py`.
- `src/smi_tasks/plans/schema.sql`: no import. It is read by the document tests or by the owner module beside it.
- `src/smi_tasks/plans/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- `docs/tasks.md`: no import. It is read by the document tests or by the owner module beside it.
- Tests (9): `test_s27_docs.py`, `test_s27_plans.py`, `test_s27_reads.py`, `test_s27_signoff_checks.py`, `test_s28_plans.py`, `test_s28_reads.py`, `test_s28_route.py`, `test_task_parity.py`, `test_task_reads_http.py`.

**Task owner.** Affected rule: the policy versions, the worker composition and TR2.

- `src/smi_tasks/status.py`: callers `smi_review/task_reads.py`, `smi_tasks/lineage/current.py`, `smi_tasks/proposals.py`, `smi_tasks/store.py`.
- `src/smi_tasks/worker.py`: callers `smi_tasks/__init__.py`.
- `src/smi_tasks/supplementation/__init__.py`: callers `smi_review/configuration/readiness.py`, `smi_review/configuration/settings.py`, `smi_review/proposal_views.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/codes.py`, `smi_tasks/plans/store.py`.
- `src/smi_tasks/supplementation/policy.py`: callers `smi_tasks/contracts.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/codes.py`, `smi_tasks/plans/store.py`, `smi_tasks/supplementation/__init__.py`, `smi_tasks/worker.py`.
- `src/smi_tasks/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- `src/smi_tasks/supplementation/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- Tests (85): `test_agent_tools.py`, `test_alert_investigations.py`, `test_assistant.py`, `test_assistant_enrichment.py`, `test_automated_interpretation.py`, `test_campaign_coverage.py`, `test_campaign_regeneration.py`, `test_campaigns.py`, `test_completion_inbox.py`, `test_conversation_configuration.py`, `test_conversation_http.py`, `test_cost_admission.py`, `test_cost_reconciliation.py`, `test_costs.py`, `test_current_comparisons.py`, `test_discovery_api.py`, `test_discovery_display.py`, `test_discovery_history.py`, `test_discovery_parity.py`, `test_edge_cases_composition.py`, `test_edge_cases_hostile.py`, `test_keyword_discovery.py`, `test_live_discovery.py`, `test_live_schedules.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_quantitative_alerts.py`, `test_research_commands.py`, `test_research_features.py`, `test_research_gatefix2.py`, `test_research_parity.py`, `test_research_r1.py`, `test_research_reads.py`, `test_research_retirement.py`, `test_runtime_acceptance.py`, `test_runtime_config.py`, `test_runtime_docs.py`, `test_runtime_health.py`, `test_runtime_runnable.py`, `test_s19_live_volume.py`, `test_s23_app_routes.py`, `test_s24_app.py`, `test_s24_configuration.py`, `test_s24_coverage.py`, `test_s26_competing_workers.py`, `test_s26_scope_command.py`, `test_s27_checkpoints.py`, `test_s27_docs.py`, `test_s27_legacy.py`, `test_s27_plans.py`, `test_s27_reads.py`, `test_s27_recovery.py`, `test_s27_signoff_checks.py`, `test_s28_docs.py`, `test_s28_plans.py`, `test_s28_reads.py`, `test_s28_review.py`, `test_s28_route.py`, `test_s29_configuration.py`, `test_s29_owner_events.py`, `test_s29_reads.py`, `test_schedule_allowance.py`, `test_schedules.py`, `test_selection_policy.py`, `test_semantic_alerts.py`, `test_source_capabilities.py`, `test_source_capabilities_api.py`, `test_source_selection_campaign.py`, `test_source_selection_gatefix.py`, `test_source_selection_gatefix2.py`, `test_source_selection_history.py`, `test_source_selection_live.py`, `test_source_selection_tasks.py`, `test_supplementation.py`, `test_task_callers.py`, `test_task_concurrency.py`, `test_task_events.py`, `test_task_lineage.py`, `test_task_parity.py`, `test_task_reads_http.py`, `test_task_recovery.py`, `test_task_reply_budget.py`, `test_task_retirement.py`, `test_task_status.py`, `test_tasks.py`.

**Costs.** Affected rule: the detail cost method and its cost view.

- `src/smi_costs/store.py`: callers `smi_costs/__init__.py`, `smi_costs/admission.py`.
- `src/smi_costs/schema.sql`: no import. It is read by the document tests or by the owner module beside it.
- `src/smi_costs/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- `docs/costs.md`: no import. It is read by the document tests or by the owner module beside it.
- Tests (44): `test_assistant.py`, `test_client_foundation.py`, `test_cost_admission.py`, `test_cost_reconciliation.py`, `test_costs.py`, `test_criteria_interpretation.py`, `test_h3_registries.py`, `test_h3_registries_db.py`, `test_h3_registry_golden.py`, `test_live_discovery.py`, `test_live_recent.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_ranked_recommendations.py`, `test_runtime_runnable.py`, `test_s19_live_semantic.py`, `test_s19_live_windows.py`, `test_s20_client_display.py`, `test_s23_engagement_runtime.py`, `test_s24_app.py`, `test_s24_coverage.py`, `test_s24_eligibility.py`, `test_s24_execution.py`, `test_s26_agent_tool.py`, `test_s26_client_display.py`, `test_s26_client_values.py`, `test_s26_competing_workers.py`, `test_s26_damage.py`, `test_s26_gf2.py`, `test_s26_reads.py`, `test_s26_rules.py`, `test_s26_scope_command.py`, `test_s27_plans.py`, `test_s27_reads.py`, `test_s27_recovery.py`, `test_s28_plans.py`, `test_s28_reads.py`, `test_semantic_alerts.py`, `test_source_capabilities_api.py`, `test_source_capability_docs.py`, `test_task_lineage.py`, `test_task_recovery.py`, `test_task_retirement.py`, `test_verification_clock.py`.

**Configuration and proposal.** Affected rule: the readiness of the two kinds and the terms that the owner approves.

- `src/smi_review/configuration/readiness.py`: callers `smi_ingestion/cli.py`, `smi_review/configuration/__init__.py`, `smi_review/configuration/composition.py`, `smi_review/configuration/sources.py`.
- `src/smi_review/configuration/sources.py`: callers `smi_review/configuration/composition.py`.
- `src/smi_review/proposal_views.py`: callers `smi_review/app.py`.
- `src/smi_review/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- Tests (33): `test_client_foundation.py`, `test_conversation_configuration.py`, `test_conversation_retention.py`, `test_discovery_docs.py`, `test_discovery_retirement.py`, `test_h3_registries.py`, `test_h3_registry_golden.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_runtime_config.py`, `test_s20_docs.py`, `test_s22_docs.py`, `test_s22_inheritance.py`, `test_s23_engagement_configuration.py`, `test_s23_engagement_docs.py`, `test_s23_engagement_runtime.py`, `test_s24_app.py`, `test_s24_configuration.py`, `test_s24_coverage.py`, `test_s24_docs.py`, `test_s26_rules.py`, `test_s26_scope_command.py`, `test_s27_docs.py`, `test_s28_review.py`, `test_s29_commands.py`, `test_s29_configuration.py`, `test_s29_docs.py`, `test_s29_notifications.py`, `test_source_capabilities.py`, `test_source_capabilities_api.py`, `test_source_capability_docs.py`, `test_source_selection_gatefix.py`, `test_task_concurrency.py`.

**Client.** Affected rule: the plan lines and the EN and KO texts.

- `src/smi_review/static/client/catalogs.mjs`: callers `smi_review/static/client/conversations.mjs`, `smi_review/static/client/decision-briefs.mjs`, `smi_review/static/client/decision-results.mjs`, `smi_review/static/client/decision-ui.mjs`, `smi_review/static/client/discovery.mjs`, `smi_review/static/client/graph-display.mjs`, `smi_review/static/client/i18n.mjs`, `smi_review/static/client/inbox-display.mjs`, `smi_review/static/client/inbox.mjs`, `smi_review/static/client/investigation-display.mjs`, `smi_review/static/client/learning-display.mjs`, `smi_review/static/client/learning.mjs`, `smi_review/static/client/monitoring-display.mjs`, `smi_review/static/client/monitoring-history-display.mjs`, `smi_review/static/client/research.mjs`, `smi_review/static/client/spending-display.mjs`, `smi_review/static/client/tasks.mjs`, `smi_review/static/client/workspace.mjs`.
- `src/smi_review/static/client/tasks.mjs`: callers `smi_review/static/client/entry.mjs`.
- `src/smi_review/static/client/AGENTS.md`: no import. It is read by the document tests or by the owner module beside it.
- Tests (36): `client/api.test.mjs`, `client/conversations.test.mjs`, `client/decisions-catalog.test.mjs`, `client/decisions-retirement.test.mjs`, `client/decisions.test.mjs`, `client/discovery-display.test.mjs`, `client/discovery.test.mjs`, `client/freshness.test.mjs`, `client/graph-display.test.mjs`, `client/graph.test.mjs`, `client/h3-registry.test.mjs`, `client/i18n.test.mjs`, `client/inbox-display.test.mjs`, `client/inbox-screen.test.mjs`, `client/investigation-display.test.mjs`, `client/investigation-parity.test.mjs`, `client/investigation-screen.test.mjs`, `client/learning-display.test.mjs`, `client/learning-gate.test.mjs`, `client/learning-parity.test.mjs`, `client/learning.test.mjs`, `client/monitoring-display.test.mjs`, `client/monitoring-engagement.test.mjs`, `client/monitoring-history-screen.test.mjs`, `client/monitoring-history.test.mjs`, `client/monitoring-missing-fields.test.mjs`, `client/monitoring-parity.test.mjs`, `client/monitoring-shift.test.mjs`, `client/monitoring.test.mjs`, `client/research.test.mjs`, `client/s28-plan.test.mjs`, `client/spending-display-gf2.test.mjs`, `client/spending.test.mjs`, `client/task-plan.test.mjs`, `client/tasks.test.mjs`, `client/workspace.test.mjs`.

**Other documents.** `GLOSSARY.md`, `docs/adr/0016-explicit-bounded-profile-supplementation.md`, `docs/adr/0028-finite-acquisition-plans.md`, `docs/architecture.md`, `docs/data-model.md`, `docs/development.md`, `docs/functional-requirements.md`, `docs/local-review.md`, `docs/roadmap.md`, `docs/user-guide.md`: the document tests of S22, S27, S28 and S29 and `tools/check_docs.py`.

**Changed tests and helpers.** `tests/client/research.test.mjs`, `tests/client/s28-plan.test.mjs`, `tests/client/task-plan-values.mjs`, `tests/client/task-plan.test.mjs`, `tests/client/tasks.test.mjs`, `tests/fixtures/s28/plans.json`, `tests/s22_support.py`, `tests/s28_support.py`, `tests/test_alert_investigations.py`, `tests/test_discovery_display.py`, `tests/test_s22_docs.py`, `tests/test_s27_docs.py`, `tests/test_s27_reads.py`, `tests/test_s27_signoff_checks.py`, `tests/test_s28_docs.py`, `tests/test_s28_plans.py`, `tests/test_s28_reads.py`, `tests/test_s28_review.py`, `tests/test_s28_route.py`, `tests/test_source_capabilities.py`, `tests/test_task_parity.py`: each test file is selected itself; the helpers go to the files that import them, and all these files are selected.

### Suites that the caller review added (30)

- `tests/client/decisions-catalog.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/decisions-retirement.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/decisions.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/freshness.test.mjs`: imports the caller `smi_review/static/client/i18n.mjs`.
- `tests/client/graph-display.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/i18n.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/client/monitoring-missing-fields.test.mjs`: imports the caller `smi_review/static/client/i18n.mjs`, `smi_review/static/client/monitoring-display.mjs`.
- `tests/client/workspace.test.mjs`: imports the changed `smi_review/static/client/catalogs.mjs`.
- `tests/test_assistant.py`: imports the caller `smi_costs/__init__.py`, `smi_tasks/__init__.py`.
- `tests/test_campaigns.py`: imports the caller `smi_tasks/__init__.py`.
- `tests/test_client_foundation.py`: imports the caller `smi_costs/__init__.py`, `smi_review/configuration/__init__.py`.
- `tests/test_conversation_configuration.py`: imports the changed `smi_review/configuration/readiness.py`.
- `tests/test_conversation_display.py`: names a changed interface.
- `tests/test_criteria_interpretation.py`: imports the caller `smi_costs/__init__.py`.
- `tests/test_current_comparisons.py`: imports the caller `smi_tasks/__init__.py`.
- `tests/test_edge_cases_composition.py`: imports the caller `smi_review/configuration/settings.py`.
- `tests/test_edge_cases_hostile.py`: imports the caller `smi_review/configuration/settings.py`.
- `tests/test_graph_parity.py`: names a changed interface.
- `tests/test_graph_screen.py`: names a changed interface.
- `tests/test_ranked_recommendations.py`: imports the caller `smi_costs/__init__.py`.
- `tests/test_research_reply_budget.py`: imports the changed `smi_ingestion/adapters/tiktok_keyword/__init__.py`.
- `tests/test_runtime_config.py`: imports the changed `smi_review/configuration/readiness.py`.
- `tests/test_s19_live_windows.py`: imports the caller `smi_costs/__init__.py`.
- `tests/test_s23_engagement_configuration.py`: imports the caller `smi_review/app.py`, `smi_review/configuration/__init__.py`.
- `tests/test_s23_engagement_limits.py`: imports the changed `smi_ingestion/adapters/capabilities.py`.
- `tests/test_s26_client_display.py`: imports the caller `smi_costs/__init__.py`.
- `tests/test_s29_client_display.py`: imports the caller `smi_monitoring/engagement/method.py`.
- `tests/test_selection_policy.py`: imports the caller `smi_ingestion/adapters/selection.py`, `smi_review/configuration/settings.py`.
- `tests/test_source_namespaces.py`: imports the changed `smi_ingestion/adapters/bright_data.py`, `smi_ingestion/adapters/tiktok_keyword/__init__.py`.
- `tests/test_workspace_inspector.py`: imports the caller `smi_review/workspace.py`.

### Selected Python files (223)

`test_agent_tools.py`, `test_alert_investigations.py`, `test_assistant.py`, `test_assistant_enrichment.py`, `test_automated_interpretation.py`, `test_bright_data.py`, `test_campaign_coverage.py`, `test_campaign_regeneration.py`, `test_campaigns.py`, `test_client_foundation.py`, `test_completion_inbox.py`, `test_conversation_configuration.py`, `test_conversation_display.py`, `test_conversation_docs.py`, `test_conversation_http.py`, `test_conversation_journeys.py`, `test_conversation_parity.py`, `test_conversation_retention.py`, `test_conversation_retirement.py`, `test_cost_admission.py`, `test_cost_reconciliation.py`, `test_costs.py`, `test_criteria_interpretation.py`, `test_current_comparisons.py`, `test_decisions_commands.py`, `test_decisions_docs.py`, `test_decisions_retirement.py`, `test_discovery_api.py`, `test_discovery_damage.py`, `test_discovery_display.py`, `test_discovery_docs.py`, `test_discovery_history.py`, `test_discovery_owner.py`, `test_discovery_parity.py`, `test_discovery_retirement.py`, `test_discovery_rows.py`, `test_edge_cases_composition.py`, `test_edge_cases_hostile.py`, `test_graph_docs.py`, `test_graph_pages.py`, `test_graph_parity.py`, `test_graph_screen.py`, `test_h3_docs_freshness.py`, `test_h3_registries.py`, `test_h3_registries_db.py`, `test_h3_registry_golden.py`, `test_h5_check_speed.py`, `test_h5_static_tools.py`, `test_keyword_discovery.py`, `test_live_discovery.py`, `test_live_recent.py`, `test_live_schedules.py`, `test_lock_coordination_isolation.py`, `test_monitoring_promotion.py`, `test_operational_reviews.py`, `test_operational_reviews_isolation.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_quantitative_alerts.py`, `test_ranked_recommendations.py`, `test_research_commands.py`, `test_research_docs.py`, `test_research_features.py`, `test_research_gatefix.py`, `test_research_gatefix2.py`, `test_research_parity.py`, `test_research_r1.py`, `test_research_r1_display.py`, `test_research_reads.py`, `test_research_reply_budget.py`, `test_research_retirement.py`, `test_runtime_acceptance.py`, `test_runtime_cli.py`, `test_runtime_config.py`, `test_runtime_docs.py`, `test_runtime_health.py`, `test_runtime_maintenance.py`, `test_runtime_monitoring.py`, `test_runtime_process.py`, `test_runtime_runnable.py`, `test_runtime_tick.py`, `test_s19_live_semantic.py`, `test_s19_live_volume.py`, `test_s19_live_windows.py`, `test_s19_r1_proofs.py`, `test_s19_r2_fixes.py`, `test_s19_regression_docs.py`, `test_s20_alert_owners.py`, `test_s20_client_display.py`, `test_s20_client_values.py`, `test_s20_docs.py`, `test_s20_enablement.py`, `test_s20_monitoring_commands.py`, `test_s20_monitoring_limits.py`, `test_s20_monitoring_reads.py`, `test_s20_monitoring_routes.py`, `test_s20_polling_owner.py`, `test_s20_recent_owner.py`, `test_s20_retirement.py`, `test_s20_signoff_checks.py`, `test_s21_client_display.py`, `test_s21_client_values.py`, `test_s21_docs.py`, `test_s21_history_points.py`, `test_s21_history_read.py`, `test_s21_history_routes.py`, `test_s21_history_rows.py`, `test_s22_alert_versions.py`, `test_s22_commands.py`, `test_s22_concurrency.py`, `test_s22_docs.py`, `test_s22_fixture.py`, `test_s22_gate_fix.py`, `test_s22_inheritance.py`, `test_s22_lost_checks.py`, `test_s22_lost_support.py`, `test_s22_owners.py`, `test_s22_parity.py`, `test_s22_reads.py`, `test_s22_retirement.py`, `test_s22_rows.py`, `test_s23_app_routes.py`, `test_s23_engagement_configuration.py`, `test_s23_engagement_docs.py`, `test_s23_engagement_limits.py`, `test_s23_engagement_method.py`, `test_s23_engagement_runtime.py`, `test_s23_engagement_storage.py`, `test_s23_installed_behaviour.py`, `test_s23_m1_routes.py`, `test_s24_app.py`, `test_s24_client_values.py`, `test_s24_configuration.py`, `test_s24_coverage.py`, `test_s24_docs.py`, `test_s24_eligibility.py`, `test_s24_execution.py`, `test_s24_investigations.py`, `test_s24_m1_routes.py`, `test_s24_reads.py`, `test_s24_results.py`, `test_s24_runtime.py`, `test_s26_agent_tool.py`, `test_s26_client_display.py`, `test_s26_client_values.py`, `test_s26_competing_workers.py`, `test_s26_damage.py`, `test_s26_docs.py`, `test_s26_gf2.py`, `test_s26_owner_unchanged.py`, `test_s26_parity.py`, `test_s26_reads.py`, `test_s26_rules.py`, `test_s26_scope_command.py`, `test_s26_signoff_checks.py`, `test_s26_tolerant_reads.py`, `test_s27_avoidance.py`, `test_s27_checkpoints.py`, `test_s27_docs.py`, `test_s27_legacy.py`, `test_s27_plans.py`, `test_s27_reads.py`, `test_s27_reconcile.py`, `test_s27_recovery.py`, `test_s27_signoff_checks.py`, `test_s28_docs.py`, `test_s28_plans.py`, `test_s28_reads.py`, `test_s28_review.py`, `test_s28_route.py`, `test_s29_client_display.py`, `test_s29_client_values.py`, `test_s29_commands.py`, `test_s29_configuration.py`, `test_s29_delivery.py`, `test_s29_docs.py`, `test_s29_notifications.py`, `test_s29_owner_events.py`, `test_s29_parity.py`, `test_s29_reads.py`, `test_s29_runtime.py`, `test_s29_screen.py`, `test_s29_signoff_checks.py`, `test_s29_transport.py`, `test_s30_client_values.py`, `test_s30_commands.py`, `test_s30_docs.py`, `test_s30_governed.py`, `test_s30_lock_ask.py`, `test_s30_owners.py`, `test_s30_parity.py`, `test_s30_signoff_checks.py`, `test_schedule_allowance.py`, `test_schedules.py`, `test_selection_policy.py`, `test_semantic_alerts.py`, `test_source_capabilities.py`, `test_source_capabilities_api.py`, `test_source_capability_docs.py`, `test_source_capability_receipts.py`, `test_source_namespaces.py`, `test_source_selection_campaign.py`, `test_source_selection_gatefix.py`, `test_source_selection_gatefix2.py`, `test_source_selection_history.py`, `test_source_selection_live.py`, `test_source_selection_tasks.py`, `test_supplementation.py`, `test_task_callers.py`, `test_task_concurrency.py`, `test_task_docs.py`, `test_task_events.py`, `test_task_lineage.py`, `test_task_lineage_support.py`, `test_task_parity.py`, `test_task_reads_http.py`, `test_task_recovery.py`, `test_task_reply_budget.py`, `test_task_retirement.py`, `test_task_status.py`, `test_tasks.py`, `test_verification_clock.py`, `test_workspace_inspector.py`.

### Selected Node files (41)

`api.test.mjs`, `conversations.test.mjs`, `decisions-catalog.test.mjs`, `decisions-retirement.test.mjs`, `decisions.test.mjs`, `discovery-display.test.mjs`, `discovery.test.mjs`, `freshness.test.mjs`, `graph-display.test.mjs`, `graph.test.mjs`, `h3-registry.test.mjs`, `i18n.test.mjs`, `inbox-display.test.mjs`, `inbox-screen.test.mjs`, `investigation-display.test.mjs`, `investigation-form-check.test.mjs`, `investigation-form-shift.test.mjs`, `investigation-form.test.mjs`, `investigation-parity.test.mjs`, `investigation-screen.test.mjs`, `learning-display.test.mjs`, `learning-form.test.mjs`, `learning-gate.test.mjs`, `learning-parity.test.mjs`, `learning-screen.test.mjs`, `learning.test.mjs`, `monitoring-display.test.mjs`, `monitoring-engagement.test.mjs`, `monitoring-history-screen.test.mjs`, `monitoring-history.test.mjs`, `monitoring-missing-fields.test.mjs`, `monitoring-parity.test.mjs`, `monitoring-shift.test.mjs`, `monitoring.test.mjs`, `research.test.mjs`, `s28-plan.test.mjs`, `spending-display-gf2.test.mjs`, `spending.test.mjs`, `task-plan.test.mjs`, `tasks.test.mjs`, `workspace.test.mjs`.

### Deferred to the group check (84)

`client/composer.test.mjs`, `client/graph-layout.test.mjs`, `client/graph-state.test.mjs`, `client/inbox-form.test.mjs`, `client/monitoring-form.test.mjs`, `client/schedule-form.test.mjs`, `client/spending-form-gf1.test.mjs`, `client/spending-form.test.mjs`, `test_cli.py`, `test_conversation_command_order.py`, `test_conversation_reads.py`, `test_conversation_reply_budget.py`, `test_conversation_unreadable.py`, `test_conversations.py`, `test_decisions_governed.py`, `test_decisions_governed_bounds.py`, `test_decisions_governed_shortlist.py`, `test_decisions_history.py`, `test_decisions_parity.py`, `test_decisions_parity_reads.py`, `test_decisions_regeneration.py`, `test_decisions_reply_budget.py`, `test_decisions_request_identity.py`, `test_decisions_revocation_http.py`, `test_decisions_transport.py`, `test_edge_cases_database.py`, `test_edge_cases_library.py`, `test_edge_cases_text.py`, `test_evidence_sets.py`, `test_graph.py`, `test_graph_display.py`, `test_graph_owner_s18.py`, `test_h1_corrections.py`, `test_h1_guard.py`, `test_h1_integration.py`, `test_h1_record.py`, `test_h1_round2.py`, `test_h1_round3.py`, `test_h1_round4.py`, `test_h1_round6.py`, `test_http.py`, `test_knowledge.py`, `test_knowledge_queries.py`, `test_monitoring_planning.py`, `test_pilot_evaluation.py`, `test_pilot_retrieval.py`, `test_pipeline.py`, `test_publications.py`, `test_recent_monitoring.py`, `test_recommendations.py`, `test_repository_checks.py`, `test_retrieval_terms.py`, `test_review.py`, `test_role_worktrees.py`, `test_role_worktrees_accept.py`, `test_role_worktrees_entry.py`, `test_role_worktrees_evidence.py`, `test_role_worktrees_round1.py`, `test_role_worktrees_round2.py`, `test_role_worktrees_round3.py`, `test_role_worktrees_round4.py`, `test_s07_r1_fixes.py`, `test_s07_r2_fixes.py`, `test_s07_r3_fixes.py`, `test_s19_r1_fixes.py`, `test_s20_registries.py`, `test_s23_engagement_statistic.py`, `test_s24_method.py`, `test_s24_validator.py`, `test_s30_client_display.py`, `test_s30_faults.py`, `test_s30_gate.py`, `test_s30_reads.py`, `test_s30_shell.py`, `test_shortlist_curation.py`, `test_tiktok_oembed.py`, `test_tiktok_web.py`, `test_workspace_current.py`, `test_workspace_gf1.py`, `test_workspace_gf2.py`, `test_workspace_gf3.py`, `test_workspace_gf4.py`, `test_workspace_gf5.py`, `test_workspace_http.py`.
