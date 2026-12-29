# M2-r1corr implementor report: correction round 1

## Identity

- Role: Implementor, second writer. Ticket: M2-r1corr.
- Worktree: `/Users/makinarocks/smi-b`. Branch: `integration/pilot-roadmap-b`. No push and no merge.
- Base of this correction: `769909d8a1677194ab34a204585abc01ba13edc9`. Base of the integrated ticket: `44e2e8ace47a1a6329dff284669b6532d8428364`.
- Code head: `0adadb7701fbd47db657cb3ee432a388f0298123`. This report and the summary come after it.
- Interpreter: Python 3.13.9. Node: 25.2.1.

## Corrections

C3 is not accepted, and nothing changed for it.

### C1: the start reads each named variable one time

- Test: `10c27642`. Before the fix, each test found 2 reads of the model variable and 2 reads of the endpoint variable.
- Fix: `f2a41588`. `read_references` in `configuration/credentials.py` reads each variable that the configuration names one time. It gives a copy. The check and the resolution use that copy.
- Instances: `compose` and `readiness`. **`readiness` uses the same one-time read.** The ticket permits this.
- The copy also holds the database variable and the credential variables of the routes.

### C2: the deadline limits each receive

- Test: `8e4cae42`. Before the fix, `test_m2_transport.py` gave 14 failed and 33 passed.
- Fix: `ee138fbc`, in `responses/http.py`. A small socket object sets the time that is left before each send and each receive. `http.client` reads through it.
- Instances, each with TCP and with TLS on 127.0.0.1: the status line, one header line in pieces, whole header lines, a series of `100 Continue` replies, the headers of a 429, a chunk-size line and the trailer.
- The test makes its certificate. No new dependency was necessary.
- The five complete replies of E65 pass with TCP and with TLS. The installed limits, the one connection, the one request, the close and the reason codes stay.
- A 429 whose headers end after the deadline is now a timeout. It has the installed reason `model_transport_outcome_unknown`.
- `test_e68_the_deadline_applies_to_the_request_with_tls` also passed before the fix. It is a guard for the send. It does not show a corrected fault.

### C4: the texts name the two marks

- Test: `57a3da37`. Before the fix, 9 tests failed.
- Fix: `1fdfdc5e`. The six instances are the sentences of the Validator's table:
  1. `docs/adr/0008-generated-criteria-preserve-human-constraints.md:9`. The decision and the status stay.
  2. `src/smi_campaigns/responses/__init__.py`, the docstring of `ResponsesRoute`.
  3. `docs/user-guide.md:1494`.
  4. `docs/local-review.md:507`.
  5. `docs/costs.md:114`.
  6. `src/smi_campaigns/interpretation/AGENTS.md:5` (M2-C7).
- A search for `verified` in the tracked files found no other false sentence of this class.

### Contract

`0adadb77` adds M2-C7 and M2-C8, one line each.

## Selection

- Tool: `pilot.py M2 44e2e8ac...` on the clean code head. Status: `requires caller review`. No HOLD.
- Before the caller review: 218 Python files and 35 Node files. After it: **263 Python files and 42 Node files**. 97 review paths. 55 files wait for the group run.
- Added with `--add` (52): decisions-catalog (Node), decisions-retirement (Node), decisions (Node), graph-display (Node), graph (Node), i18n (Node), workspace (Node), bright_data, campaigns, client_foundation, conversation_display, conversation_reads, conversations, current_comparisons, edge_cases_composition, edge_cases_hostile, edge_cases_library, graph_display, graph_pages, graph_parity, graph_screen, h1_corrections, h1_integration, h1_round2, h1_round6, pilot_retrieval, recommendations, repository_checks, research_reply_budget, review, role_worktrees, role_worktrees_entry, role_worktrees_round1, role_worktrees_round2, role_worktrees_round3, role_worktrees_round4, runtime_config, s07_r1_fixes, s07_r2_fixes, s23_engagement_limits, s24_method, s24_validator, s30_client_display, s30_faults, s30_gate, s30_reads, selection_policy, shortlist_curation, source_namespaces, workspace_current, workspace_inspector, s20_registries.

## Results

### Python: 11052 tests in 263 files

**End result: 11048 passed, 4 failed, 0 skipped.** The 4 failures are old. They also fail at the base.

| Attempt | Passed | Failed | Errors | Seconds |
| --- | --- | --- | --- | --- |
| First run, 33 parts, one after the other | 9728 | 25 | 1320 | 8002 |
| Second run of 67 files, each file alone | 2352 | 4 | 0 | 3396 |

The first run counts an error in the setup and an error in the teardown separately. Thus its columns do not add up to 11052.
The end result takes each file from its last run. The 196 other files had no failure and no error in the first run.

### Failures that stay

- `tests/test_source_selection_gatefix2.py`, `test_gf7_...[depth10000-policy_digest]`, `[depth10000-ranked]` and `[depth10000-omitted]`. These are the known failures of the ticket.
- `tests/test_source_selection_tasks.py::test_r33_tampered_checkpoint_selection_reads_unreadable_and_resume_refuses[depth10000]`. **The ticket does not name this one.**
- Cause of the 4: the checkpoint of this case is a `str` when it comes to `execute_next`, and `checkpoint.get` in `smi_tasks/plans/__init__.py` fails with `AttributeError: 'str' object has no attribute 'get'`.
- Comparison: a clone at `44e2e8ac` on Python 3.13.9 gives the same 4 failures with the same message (`-k depth10000`: 4 failed, 4 passed). This correction changes no file of `smi_tasks`.

### Failures and errors of the first run that did not stay

- **The shared PostgreSQL crashed one time.** At 09:25:15 UTC (18:25:15 KST) on 2026-12-29, its log says `server process (PID 15518) exited with exit code 2` and `terminating any other active server processes`. It was ready again at 09:26:10 UTC. The log does not give the cause or the client. This made the errors of parts 00 to 04.
- Parts 06, 08, 10, 11, 13, 15 to 18 and 26 had `server closed the connection unexpectedly` at new connections. The log shows no second crash.
- Three outcomes have no database message of their own:
  - `test_m2_features.py::test_e2_e9_e11_e56_...[environ1]`: an API read gave an error reply in the second of the crash.
  - `test_lock_coordination_isolation.py::test_A7_two_overlapping_runs_hold_and_release_within_deadlines`: run A did not start in 10 s. Other tests of the same part lost their connections. That this has the same cause is an inference.
  - `test_s21_history_points.py::test_e172_...[-infinity-published_at]`: the setup did not collect its data. The teardown of the same test lost its connection.
- Each of these files passed alone in the second run.

### Node: 42 files

841 passed, 0 failed, 0 skipped. The sum of the file times is 539 s.

### Changed-line coverage

The data of the first run and of the second run are combined.

| Base | Lines | Not covered | Coverage |
| --- | --- | --- | --- |
| `44e2e8ac` (integrated ticket) | 584 | 3 | 99.49 % |
| `769909d8` (this correction) | 36 | 0 | 100 % |

The 3 lines are `bright_data.py:926` and `smi_tasks/plans/__init__.py:310,384`. They are S28 lines.

### Static checks at the code head

- Passed: `ruff`, types and imports (12 contracts kept) against `44e2e8ac`, `tools/check_docs.py`, `node tools/check_client.mjs` (5087 keys, 1814 references).
- `tools/check_test_integrity.py --base 44e2e8ac...`: **exit code not zero**, as the ticket expects. It names only these files:
  - M2: `src/smi_campaigns/interpretation/AGENTS.md` (M2-C7), `src/smi_campaigns/responses/AGENTS.md` and `src/smi_review/configuration/AGENTS.md` (M2-C4), `tools/docs_freshness_allowlist.toml` (M2-C6), `tests/test_s22_docs.py` (T1, and T13 of S28).
  - S28, instruction files: `AGENTS.md` of `smi_costs`, `smi_ingestion/adapters`, `smi_review`, `smi_review/static/client`, `smi_tasks`, `smi_tasks/plans` and `smi_tasks/supplementation`.
  - S28, tests: `tests/client/research.test.mjs`, `task-plan-values.mjs`, `task-plan.test.mjs` and `tasks.test.mjs`; `tests/s22_support.py`, `test_alert_investigations.py`, `test_discovery_display.py`, `test_s27_docs.py`, `test_s27_reads.py`, `test_s27_signoff_checks.py`, `test_source_capabilities.py` and `test_task_parity.py`.
  - The guard does not name `.env.example` (M2-C3).
- Against `769909d8` it names `interpretation/AGENTS.md` and the M2 test files `test_m2_docs.py`, `test_m2_documents.py` and `test_m2_transport.py`.
- Not run: full pytest and the recorder (group rule).

After the runs, the head was still `0adadb77`, the tree was clean, and the worktree had no `.hypothesis` directory.

## Known limits

- The limit starts after the connection. DNS, connect and the TLS handshake are outside it (M2-C8).
- One `sendall` call sends the full body with one timeout. The TLS test of the send stopped at the limit.
- `read_references` reads the environment one time for each call of `compose` or `readiness`. Two calls can see two values.
- C3 stays as it was.

## Caller mapping

A script made this table from the imports (absolute, relative and through a package) and from the path names in the code and the tests. I added the rules by hand. It does not find a dynamic call.
Each test file in the table is in the selection. The script stops if one is not.
"None by name" means that no test imports or names the path. The tests of its callers cover `credentials.py` and `supplementation/__init__.py`. The other two such paths are instruction files, and the repository checks read those.
The report M2-r1 gives the tests for each contract row, and the report S28-r1 does this for S28.

| Path | Ticket | Rule | Callers in `src` and `tools` | Test files |
| --- | --- | --- | --- | --- |
| `.env.example` | M2 | M2-C3: names of the model variables, no value | none | m2_documents, role_worktrees_round1 |
| `GLOSSARY.md` | S28 | S28 terms | `tools/check_docs.py`, `tools/docs_freshness.py`, `tools/role_worktrees/projection.py` | conversation_docs, h3_docs_freshness, m2_documents, repository_checks, s24_docs, s28_docs, s29_docs |
| `docs/adr/0008-generated-criteria-preserve-human-constraints.md` | M2 | C4; decision and status stay | none | m2_docs |
| `docs/adr/0016-explicit-bounded-profile-supplementation.md` | S28 | S28 AC16 | none | s27_docs, s28_docs |
| `docs/adr/0028-finite-acquisition-plans.md` | S28 | S28 AC16 | none | s27_docs, s28_docs |
| `docs/architecture.md` | M2 | M2 AC10, S28 AC16 | none | conversation_docs, decisions_docs, discovery_docs, graph_docs, graph_pages, runtime_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s27_docs, s28_docs, s29_docs, s29_signoff_checks, task_docs, workspace_inspector |
| `docs/campaigns.md` | M2 | M2 AC10 | none | decisions_docs, m2_docs, runtime_docs |
| `docs/costs.md` | M2 | C4, M2 AC10, S28 AC16 | none | h3_registries, s20_enablement, s24_docs, s26_docs, s27_docs, s28_docs, s29_docs |
| `docs/data-model.md` | S28 | S28 AC16 | `tools/check_docs.py`, `tools/docs_freshness.py` | conversation_docs, discovery_docs, graph_pages, h3_docs_freshness, repository_checks, runtime_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s26_docs, s27_docs, s28_docs, s29_docs, source_capability_docs, task_docs |
| `docs/development.md` | M2 | M2 AC10, S28 AC16 | `tools/docs_freshness.py` | conversation_docs, edge_cases_library, graph_docs, h1_corrections, h1_integration, h1_round2, h1_round6, h3_docs_freshness, h5_static_tools, m2_documents, role_worktrees, role_worktrees_entry, role_worktrees_round1, role_worktrees_round2, role_worktrees_round3, runtime_docs, s20_docs, s22_docs, s23_engagement_docs, s24_docs, s27_docs, s28_docs, s29_docs, source_capability_docs |
| `docs/evaluation.md` | S28 | S28 AC16 | none | s23_engagement_docs, s24_docs, s30_docs |
| `docs/functional-requirements.md` | S28 | S28 AC16 | none | graph_docs, s24_docs, s27_docs, s28_docs, s29_docs |
| `docs/local-review.md` | M2 | C4, M2 AC10, S28 AC16 | none | conversation_docs, decisions_docs, discovery_docs, graph_docs, graph_pages, h3_registries, research_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s26_docs, s27_docs, s28_docs, s29_docs, source_capability_docs, task_docs, workspace_inspector |
| `docs/monitoring.md` | M2 | M2 AC10 | `smi_monitoring/history/store.py` | h3_docs_freshness, m2_docs, runtime_docs, s19_regression_docs, s20_docs, s20_enablement, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s29_docs |
| `docs/roadmap.md` | S28 | S28 AC16 | none | s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s27_docs, s28_docs, s29_docs, source_capability_docs |
| `docs/source-integrations.md` | M2 | M2 AC10, S28 AC16; no change in this ticket | none | s23_engagement_docs, s24_docs, s27_docs, s28_docs, s29_docs, source_capability_docs |
| `docs/tasks.md` | S28 | S28 AC16 | none | tasks (Node), decisions_docs, discovery_docs, h3_registries, runtime_docs, s23_engagement_docs, s27_docs, s28_docs, s29_docs, source_capability_docs, task_docs |
| `docs/user-guide.md` | M2 | C4, M2 AC10, S28 AC16 | none | decisions_docs, discovery_docs, graph_docs, h1_corrections, h5_static_tools, m2_documents, research_docs, runtime_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s26_docs, s27_docs, s28_docs, s29_docs, s30_docs, source_capability_docs, task_docs |
| `src/smi_assistant/store.py` | M2 | M2: the endpoint and the mark that an attempt stores | `smi_assistant/__init__.py`, `smi_assistant/conversations/store.py`, `smi_review/app.py`, `smi_review/quality/store.py`, `smi_tasks/assistant/__init__.py`, `tools/benchmark_retrieval.py` | assistant, assistant_enrichment, conversation_reads, conversation_retention, conversations, h3_registries, operator_commands, pilot_configuration, pilot_retrieval, research_reads, s07_r1_fixes, s30_lock_ask |
| `src/smi_campaigns/interpretation/AGENTS.md` | M2 | C4 (M2-C7) | none | m2_docs |
| `src/smi_campaigns/responses/AGENTS.md` | M2 | M2-C4 | none | m2_docs |
| `src/smi_campaigns/responses/__init__.py` | M2 | C4 (docstring); M2: the two marks and the route bounds | `smi_assistant/answers.py`, `smi_assistant/store.py`, `smi_campaigns/interpretation/__init__.py`, `smi_campaigns/ranking/__init__.py`, `smi_campaigns/store.py`, `smi_monitoring/semantic/method.py`, `smi_monitoring/semantic/shift/method.py`, `smi_monitoring/semantic/shift/store.py`, `smi_monitoring/semantic/store.py`, `smi_review/app.py`, `smi_review/configuration/composition.py`, `smi_review/configuration/credentials.py`, `smi_review/configuration/readiness.py`, `smi_review/configuration/settings.py`, `smi_review/monitoring_reads.py` | assistant, criteria_interpretation, m2_docs, m2_documents, m2_endpoint, m2_status_reason, m2_transport, ranked_recommendations, s19_live_semantic, s24_method, semantic_alerts |
| `src/smi_campaigns/responses/http.py` | M2 | C2 (AC11, M2-C8); M2: base address | `smi_campaigns/interpretation/__init__.py`, `smi_campaigns/interpretation/http.py`, `smi_campaigns/responses/__init__.py`, `smi_review/configuration/composition.py`, `smi_review/configuration/credentials.py`, `smi_review/configuration/readiness.py`, `smi_review/configuration/settings.py`, `smi_review/configuration/simulation.py` | alert_investigations, m2_docs, m2_documents, m2_endpoint, m2_status_reason, m2_transport |
| `src/smi_campaigns/store.py` | M2 | M2: the endpoint and the mark that an attempt stores | `smi_campaigns/__init__.py`, `smi_campaigns/planning/store.py`, `smi_campaigns/reads.py`, `smi_review/app.py`, `smi_review/decisions/__init__.py`, `smi_review/quality/store.py`, `smi_review/tools/__init__.py`, `smi_review/workspace.py`, `smi_tasks/campaigns/__init__.py`, `smi_tasks/store.py`, `tools/benchmark_retrieval.py`, `tools/pilot_evaluation.py` | assistant, automated_interpretation, campaign_coverage, campaign_regeneration, campaigns, criteria_interpretation, current_comparisons, h3_registries, lock_coordination_isolation, m2_transport, ranked_recommendations, recommendations, review, s19_live_volume, s22_inheritance, s23_app_routes, s24_app, s26_client_display, s30_commands, s30_faults, s30_gate, s30_reads, semantic_alerts, shortlist_curation, task_events, task_status, tasks |
| `src/smi_costs/AGENTS.md` | S28 | S28: instruction file | none | none by name |
| `src/smi_costs/schema.sql` | S28 | S28 AC8: cost binding of the detail route | `smi_assistant/conversations/store.py`, `smi_assistant/store.py`, `smi_campaigns/planning/store.py`, `smi_campaigns/store.py`, `smi_costs/store.py`, `smi_ingestion/db.py`, `smi_knowledge/graph/store.py`, `smi_knowledge/store.py`, `smi_monitoring/alerts/store.py`, `smi_monitoring/context/store.py`, `smi_monitoring/engagement/store.py`, `smi_monitoring/polling/store.py`, `smi_monitoring/promotion/store.py`, `smi_monitoring/recent/store.py`, `smi_monitoring/semantic/shift/store.py`, `smi_monitoring/semantic/store.py`, `smi_monitoring/store.py`, `smi_notifications/store.py`, `smi_review/preferences/__init__.py`, `smi_review/quality/store.py`, `smi_runtime/store.py`, `smi_tasks/assistant/__init__.py`, `smi_tasks/discovery/history.py`, `smi_tasks/plans/store.py`, `smi_tasks/schedules/__init__.py`, `smi_tasks/store.py`, `tools/check_docs.py`, `tools/docs_freshness.py` | d1_setup, discovery_display, graph_display, h3_docs_freshness, repository_checks, runtime_health, s21_docs, s23_engagement_docs, s24_coverage, s26_docs, s27_docs, s28_docs, s29_docs, s29_notifications, s30_client_display |
| `src/smi_costs/store.py` | S28 | S28 AC8: cost binding of the detail route | `smi_assistant/store.py`, `smi_campaigns/interpretation/__init__.py`, `smi_campaigns/responses/__init__.py`, `smi_campaigns/store.py`, `smi_costs/__init__.py`, `smi_costs/admission.py`, `smi_monitoring/polling/store.py`, `smi_monitoring/semantic/shift/store.py`, `smi_monitoring/semantic/store.py`, `smi_review/app.py`, `smi_review/configuration/readiness.py`, `smi_review/spending_reads.py`, `smi_review/tools/__init__.py`, `smi_tasks/lineage/__init__.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/store.py`, `smi_tasks/worker.py` | assistant, cost_admission, cost_reconciliation, costs, criteria_interpretation, h3_registries, live_discovery, live_recent, m2_readiness, operator_commands, pilot_configuration, s19_live_semantic, s19_live_windows, s23_engagement_runtime, s24_app, s24_coverage, s24_eligibility, s24_execution, s26_agent_tool, s26_client_display, s26_competing_workers, s26_damage, s26_reads, s26_rules, s26_scope_command, s28_reads, semantic_alerts, source_capabilities_api, source_capability_docs, task_recovery, task_retirement, verification_clock |
| `src/smi_ingestion/adapters/AGENTS.md` | S28 | S28: instruction file | none | none by name |
| `src/smi_ingestion/adapters/bright_data.py` | S28 | S28 AC1 to AC6: detail route and mapper | `smi_ingestion/adapters/registry.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/codes.py`, `smi_tasks/worker.py` | alert_investigations, bright_data, h3_registries, s28_plans, s28_review, s28_route, source_capabilities, source_capability_receipts, source_namespaces |
| `src/smi_ingestion/adapters/capabilities.py` | S28 | S28 AC1: installed capability | `smi_ingestion/adapters/selection.py`, `smi_monitoring/engagement/method.py`, `smi_review/configuration/settings.py`, `smi_review/configuration/sources.py`, `smi_review/workspace.py`, `smi_tasks/contracts.py`, `smi_tasks/discovery/history.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/codes.py`, `smi_tasks/store.py`, `smi_tasks/worker.py` | discovery_display, s23_app_routes, s23_engagement_limits, s27_docs, s28_docs, s28_review, s28_route, source_capabilities, source_capabilities_api, source_capability_docs, source_capability_receipts, source_selection_campaign, source_selection_gatefix, source_selection_gatefix2, source_selection_history, source_selection_live, source_selection_tasks, task_events, task_reads_http, task_status |
| `src/smi_ingestion/adapters/tiktok_keyword/__init__.py` | S28 | S28 AC5: mapper | `smi_review/configuration/composition.py`, `smi_tasks/__init__.py`, `smi_tasks/contracts.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/store.py`, `smi_tasks/proposals.py`, `smi_tasks/schedules/__init__.py`, `smi_tasks/status.py`, `smi_tasks/store.py`, `smi_tasks/worker.py` | h3_registries, live_discovery, research_reply_budget, runtime_runnable, s27_checkpoints, s27_plans, source_capabilities, source_capability_receipts, source_namespaces, source_selection_live |
| `src/smi_ingestion/cli.py` | D1 | D1 AC1: migrate installs the review tables | `smi_ingestion/__main__.py` | conversation_retention, d1_campaign_command, discovery_docs, operator_commands, pilot_configuration, runtime_docs, s19_regression_docs, s20_docs, s27_docs, s29_notifications |
| `src/smi_monitoring/semantic/shift/store.py` | M2 | M2: the endpoint and the mark that an attempt stores | `smi_monitoring/context/store.py`, `smi_monitoring/semantic/shift/__init__.py`, `smi_monitoring/store.py`, `smi_review/app.py`, `smi_review/monitoring_reads.py` | s24_coverage, s24_docs, s24_eligibility, s24_execution, s24_m1_routes, s24_reads, s29_owner_events |
| `src/smi_monitoring/semantic/store.py` | M2 | M2: the endpoint and the mark that an attempt stores | `smi_monitoring/context/store.py`, `smi_monitoring/history/store.py`, `smi_monitoring/semantic/__init__.py`, `smi_monitoring/semantic/shift/store.py`, `smi_monitoring/store.py`, `smi_review/app.py`, `smi_review/monitoring_reads.py`, `smi_review/quality/store.py` | h3_registries, lock_coordination_isolation, m2_features, s19_live_semantic, s20_enablement, s23_app_routes, s24_eligibility, s24_m1_routes, s24_method, s29_owner_events, s30_commands, semantic_alerts |
| `src/smi_review/AGENTS.md` | S28 | S28: instruction file | none | decisions_docs, discovery_docs, graph_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s29_docs, task_docs, workspace_inspector |
| `src/smi_review/configuration/AGENTS.md` | M2 | M2-C4 | none | h3_registries, m2_docs, runtime_docs, s29_docs |
| `src/smi_review/configuration/composition.py` | M2 | C1 (AC2) | `smi_ingestion/cli.py`, `smi_review/configuration/__init__.py`, `smi_review/configuration/operator.py`, `smi_review/server.py`, `smi_runtime/cli.py` | client_foundation, discovery_docs, discovery_retirement, m2_configuration, m2_documents, m2_readiness, operator_commands, pilot_configuration, runtime_config, s23_engagement_configuration, s23_engagement_runtime, s24_app, s24_configuration, s29_configuration, s29_docs, source_capabilities_api, source_capability_docs |
| `src/smi_review/configuration/credentials.py` | M2 | C1 (AC2) | `smi_review/configuration/composition.py`, `smi_review/configuration/entrypoints.py`, `smi_review/configuration/readiness.py` | none by name |
| `src/smi_review/configuration/entrypoints.py` | D1 | D1 AC2: simulated keyword file | `smi_ingestion/cli.py`, `smi_review/configuration/operator.py`, `smi_review/server.py` | s19_regression_docs, s26_scope_command |
| `src/smi_review/configuration/readiness.py` | M2 | C1, M2: resolved model and endpoint; S28 AC15 | `smi_ingestion/cli.py`, `smi_review/configuration/__init__.py`, `smi_review/configuration/composition.py`, `smi_review/configuration/sources.py` | conversation_configuration, m2_configuration, m2_documents, m2_readiness, pilot_configuration, runtime_config, s28_review, s29_configuration, source_capabilities, source_capabilities_api |
| `src/smi_review/configuration/settings.py` | M2 | M2: references and marks of `[routes.model]` | `smi_ingestion/cli.py`, `smi_review/configuration/__init__.py`, `smi_review/configuration/composition.py`, `smi_review/configuration/credentials.py`, `smi_review/configuration/entrypoints.py`, `smi_review/configuration/operator.py`, `smi_review/server.py`, `smi_runtime/cli.py` | client_foundation, conversation_configuration, discovery_docs, discovery_retirement, edge_cases_composition, edge_cases_hostile, m2_configuration, m2_documents, m2_readiness, operator_commands, pilot_configuration, runtime_config, s19_regression_docs, s20_docs, s23_engagement_configuration, s23_engagement_docs, s23_engagement_runtime, s24_app, s24_configuration, s24_coverage, s24_docs, s26_rules, s26_scope_command, s28_review, s29_configuration, s29_docs, selection_policy, source_capabilities_api, source_capability_docs, source_selection_gatefix, source_selection_gatefix2 |
| `src/smi_review/configuration/sources.py` | S28 | S28 AC15: configuration | `smi_review/configuration/composition.py` | source_capabilities_api, source_selection_gatefix |
| `src/smi_review/monitoring_reads.py` | M2 | M2 AC8: endpoint and mark in the read | `smi_review/app.py`, `smi_review/history_reads.py`, `smi_review/investigation_reads.py` | monitoring-engagement (Node), s20_client_display, s20_docs, s20_monitoring_limits, s20_monitoring_routes, s21_docs, s21_history_read, s21_history_rows, s23_m1_routes, s24_coverage, s24_m1_routes |
| `src/smi_review/proposal_views.py` | S28 | S28 AC11: plan read | `smi_review/app.py` | s28_review, source_capabilities, source_capability_docs |
| `src/smi_review/static/client/AGENTS.md` | S28 | S28: instruction file | none | decisions_docs, discovery_docs, graph_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s26_docs, s29_docs, task_docs, workspace_inspector |
| `src/smi_review/static/client/catalogs.mjs` | M2 | M2 EN and KO texts, S28 AC12; no change in this ticket | `smi_review/http.py`, `smi_review/static/client/conversations.mjs`, `smi_review/static/client/decision-briefs.mjs`, `smi_review/static/client/decision-results.mjs`, `smi_review/static/client/decision-ui.mjs`, `smi_review/static/client/discovery.mjs`, `smi_review/static/client/graph-display.mjs`, `smi_review/static/client/i18n.mjs`, `smi_review/static/client/inbox-display.mjs`, `smi_review/static/client/inbox.mjs`, `smi_review/static/client/investigation-display.mjs`, `smi_review/static/client/learning-display.mjs`, `smi_review/static/client/learning.mjs`, `smi_review/static/client/monitoring-display.mjs`, `smi_review/static/client/monitoring-history-display.mjs`, `smi_review/static/client/research.mjs`, `smi_review/static/client/spending-display.mjs`, `smi_review/static/client/tasks.mjs`, `smi_review/static/client/workspace.mjs`, `tools/check_client.mjs` | conversations (Node), decisions-catalog (Node), decisions-retirement (Node), decisions (Node), discovery-display (Node), discovery (Node), graph-display (Node), graph (Node), i18n (Node), inbox-display (Node), inbox-screen (Node), investigation-display (Node), investigation-screen (Node), learning-display (Node), learning-gate (Node), m2-model (Node), monitoring-engagement (Node), monitoring-history-screen (Node), monitoring-history (Node), monitoring-shift (Node), monitoring (Node), research (Node), s28-plan (Node), spending-display-gf2 (Node), task-plan (Node), tasks (Node), workspace (Node), conversation_parity, discovery_rows, graph_parity, graph_screen, s20_docs, s21_docs, s23_engagement_docs, s26_client_display, s26_damage, s27_signoff_checks, s29_client_display, s29_parity, s29_signoff_checks, task_parity |
| `src/smi_review/static/client/monitoring-display.mjs` | M2 | M2: display of the endpoint and the mark | `smi_review/http.py`, `smi_review/static/client/investigation-display.mjs`, `smi_review/static/client/investigation.mjs`, `smi_review/static/client/monitoring-history-display.mjs`, `smi_review/static/client/monitoring.mjs` | m2-model (Node), monitoring-display (Node), monitoring-engagement (Node), monitoring-missing-fields (Node), monitoring-shift (Node), graph_screen, s20_docs |
| `src/smi_review/static/client/tasks.mjs` | S28 | S28 AC12: plan screen | `smi_review/http.py`, `smi_review/static/client/entry.mjs` | s28-plan (Node), task-plan (Node), tasks (Node), graph_screen, s29_screen, task_parity |
| `src/smi_tasks/AGENTS.md` | S28 | S28: instruction file | none | runtime_docs, source_capability_docs, task_docs |
| `src/smi_tasks/plans/AGENTS.md` | S28 | S28: instruction file | none | s27_docs |
| `src/smi_tasks/plans/__init__.py` | S28 | S28 AC2 to AC10: detail step | `smi_tasks/store.py`, `smi_tasks/worker.py` | s27_docs, s27_plans, s27_reads, s28_plans, s28_reads |
| `src/smi_tasks/plans/codes.py` | S28 | S28 AC10: codes | `smi_tasks/plans/__init__.py`, `smi_tasks/plans/store.py`, `smi_tasks/status.py`, `smi_tasks/worker.py` | s27_docs, s27_plans, s27_reads, s27_signoff_checks, s28_route, task_parity |
| `src/smi_tasks/plans/schema.sql` | S28 | S28 AC9: stored plan | `smi_assistant/conversations/store.py`, `smi_assistant/store.py`, `smi_campaigns/planning/store.py`, `smi_campaigns/store.py`, `smi_costs/store.py`, `smi_ingestion/db.py`, `smi_knowledge/graph/store.py`, `smi_knowledge/store.py`, `smi_monitoring/alerts/store.py`, `smi_monitoring/context/store.py`, `smi_monitoring/engagement/store.py`, `smi_monitoring/polling/store.py`, `smi_monitoring/promotion/store.py`, `smi_monitoring/recent/store.py`, `smi_monitoring/semantic/shift/store.py`, `smi_monitoring/semantic/store.py`, `smi_monitoring/store.py`, `smi_notifications/store.py`, `smi_review/preferences/__init__.py`, `smi_review/quality/store.py`, `smi_runtime/store.py`, `smi_tasks/assistant/__init__.py`, `smi_tasks/discovery/history.py`, `smi_tasks/plans/store.py`, `smi_tasks/schedules/__init__.py`, `smi_tasks/store.py`, `tools/check_docs.py`, `tools/docs_freshness.py` | d1_setup, discovery_display, graph_display, h3_docs_freshness, repository_checks, runtime_health, s21_docs, s23_engagement_docs, s24_coverage, s26_docs, s27_docs, s28_docs, s29_docs, s29_notifications, s30_client_display |
| `src/smi_tasks/plans/store.py` | S28 | S28 AC7 to AC9: stored plan | `smi_tasks/plans/__init__.py` | s27_docs, s27_plans, s27_signoff_checks |
| `src/smi_tasks/status.py` | S28 | S28 AC10: status | `smi_review/task_reads.py`, `smi_tasks/lineage/current.py`, `smi_tasks/proposals.py`, `smi_tasks/store.py` | task_parity, task_reads_http |
| `src/smi_tasks/supplementation/AGENTS.md` | S28 | S28: instruction file | none | s27_docs |
| `src/smi_tasks/supplementation/__init__.py` | S28 | S28 AC2: policy kinds | `smi_review/configuration/readiness.py`, `smi_review/configuration/settings.py`, `smi_review/proposal_views.py` | none by name |
| `src/smi_tasks/supplementation/policy.py` | S28 | S28 AC2: policy kinds | `smi_review/configuration/readiness.py`, `smi_review/configuration/settings.py`, `smi_review/proposal_views.py`, `smi_tasks/contracts.py`, `smi_tasks/plans/__init__.py`, `smi_tasks/plans/codes.py`, `smi_tasks/plans/store.py`, `smi_tasks/supplementation/__init__.py`, `smi_tasks/worker.py` | discovery_display, s28_docs, s28_plans, s28_route, source_capabilities |
| `src/smi_tasks/worker.py` | S28 | S28 AC6: worker step | `smi_review/configuration/composition.py`, `smi_tasks/__init__.py` | assistant_enrichment, automated_interpretation, campaign_coverage, campaign_regeneration, completion_inbox, conversation_http, cost_admission, cost_reconciliation, costs, discovery_api, discovery_history, keyword_discovery, live_discovery, live_schedules, research_features, research_parity, research_reads, runtime_acceptance, runtime_runnable, s26_competing_workers, s27_recovery, s29_reads, schedule_allowance, schedules, source_selection_gatefix, source_selection_history, source_selection_live, source_selection_tasks, supplementation, task_concurrency, task_lineage, task_recovery, task_status, tasks |
| `tests/test_s22_docs.py` | M2 | T1 of M2, T13 of S28 | none | s24_docs |
| `tools/docs_freshness_allowlist.toml` | M2 | M2-C6 | `tools/docs_freshness.py`, `tools/h1/git_inputs.py` | h3_docs_freshness |

Changed test files: each one is in the selection. Helpers and fixtures, with the test files that use them:

- `tests/m2_support.py`: the test files `test_m2_*` other than `test_m2_docs.py`.
- `tests/fixtures/m2/base-features.json` and `make_base.py`: `test_m2_features.py`.
- `tests/d1_support.py`: `test_d1_campaign_command.py`, `test_d1_setup.py`.
- `tests/s22_support.py`: `test_s22_*` files, `test_alert_investigations.py`, `test_monitoring_promotion.py`, `test_s24_investigations.py`, `test_s28_review.py`.
- `tests/s28_support.py`: `test_s28_plans.py`, `test_s28_reads.py`, `test_s28_review.py`, `test_s28_route.py`.
- `tests/fixtures/s28/plans.json` and `tests/client/task-plan-values.mjs`: `s28-plan.test.mjs`, `task-plan.test.mjs`, `test_s27_reads.py`, `test_s28_reads.py`.

## Test list

Python (263, without `test_`): agent_tools, alert_investigations, assistant, assistant_enrichment, automated_interpretation, bright_data, campaign_coverage, campaign_regeneration, campaigns, client_foundation, completion_inbox, conversation_configuration, conversation_display, conversation_docs, conversation_http, conversation_journeys, conversation_parity, conversation_reads, conversation_retention, conversation_retirement, conversations, cost_admission, cost_reconciliation, costs, criteria_interpretation, current_comparisons, d1_campaign_command, d1_setup, decisions_commands, decisions_docs, decisions_retirement, discovery_api, discovery_damage, discovery_display, discovery_docs, discovery_history, discovery_owner, discovery_parity, discovery_retirement, discovery_rows, edge_cases_composition, edge_cases_hostile, edge_cases_library, graph_display, graph_docs, graph_pages, graph_parity, graph_screen, h1_corrections, h1_integration, h1_round2, h1_round6, h3_docs_freshness, h3_registries, h3_registries_db, h3_registry_golden, h5_check_speed, h5_static_tools, keyword_discovery, live_discovery, live_recent, live_schedules, lock_coordination_isolation, m2_client_reads, m2_configuration, m2_docs, m2_documents, m2_endpoint, m2_features, m2_readiness, m2_status_reason, m2_transport, monitoring_promotion, operational_reviews, operational_reviews_isolation, operator_commands, pilot_configuration, pilot_retrieval, quantitative_alerts, ranked_recommendations, recommendations, repository_checks, research_commands, research_docs, research_features, research_gatefix, research_gatefix2, research_parity, research_r1, research_r1_display, research_reads, research_reply_budget, research_retirement, review, role_worktrees, role_worktrees_entry, role_worktrees_round1, role_worktrees_round2, role_worktrees_round3, role_worktrees_round4, runtime_acceptance, runtime_cli, runtime_config, runtime_docs, runtime_health, runtime_maintenance, runtime_monitoring, runtime_process, runtime_runnable, runtime_tick, s07_r1_fixes, s07_r2_fixes, s19_live_semantic, s19_live_volume, s19_live_windows, s19_r1_proofs, s19_r2_fixes, s19_regression_docs, s20_alert_owners, s20_client_display, s20_client_values, s20_docs, s20_enablement, s20_monitoring_commands, s20_monitoring_limits, s20_monitoring_reads, s20_monitoring_routes, s20_polling_owner, s20_recent_owner, s20_registries, s20_retirement, s20_signoff_checks, s21_client_display, s21_client_values, s21_docs, s21_history_points, s21_history_read, s21_history_routes, s21_history_rows, s22_alert_versions, s22_commands, s22_concurrency, s22_docs, s22_fixture, s22_gate_fix, s22_inheritance, s22_lost_checks, s22_lost_support, s22_owners, s22_parity, s22_reads, s22_retirement, s22_rows, s23_app_routes, s23_engagement_configuration, s23_engagement_docs, s23_engagement_limits, s23_engagement_method, s23_engagement_runtime, s23_engagement_storage, s23_installed_behaviour, s23_m1_routes, s24_app, s24_client_values, s24_configuration, s24_coverage, s24_docs, s24_eligibility, s24_execution, s24_investigations, s24_m1_routes, s24_method, s24_reads, s24_results, s24_runtime, s24_validator, s26_agent_tool, s26_client_display, s26_client_values, s26_competing_workers, s26_damage, s26_docs, s26_gf2, s26_owner_unchanged, s26_parity, s26_reads, s26_rules, s26_scope_command, s26_signoff_checks, s26_tolerant_reads, s27_avoidance, s27_checkpoints, s27_docs, s27_legacy, s27_plans, s27_reads, s27_reconcile, s27_recovery, s27_signoff_checks, s28_docs, s28_plans, s28_reads, s28_review, s28_route, s29_client_display, s29_client_values, s29_commands, s29_configuration, s29_delivery, s29_docs, s29_notifications, s29_owner_events, s29_parity, s29_reads, s29_runtime, s29_screen, s29_signoff_checks, s29_transport, s30_client_display, s30_client_values, s30_commands, s30_docs, s30_faults, s30_gate, s30_governed, s30_lock_ask, s30_owners, s30_parity, s30_reads, s30_signoff_checks, schedule_allowance, schedules, selection_policy, semantic_alerts, shortlist_curation, source_capabilities, source_capabilities_api, source_capability_docs, source_capability_receipts, source_namespaces, source_selection_campaign, source_selection_gatefix, source_selection_gatefix2, source_selection_history, source_selection_live, source_selection_tasks, supplementation, task_callers, task_concurrency, task_docs, task_events, task_lineage, task_lineage_support, task_parity, task_reads_http, task_recovery, task_reply_budget, task_retirement, task_status, tasks, verification_clock, workspace_current, workspace_inspector.

Node (42): api, conversations, decisions-catalog, decisions-retirement, decisions, discovery-display, discovery, graph-display, graph, h3-registry, i18n, inbox-display, inbox-screen, investigation-display, investigation-form-check, investigation-form-shift, investigation-form, investigation-parity, investigation-screen, learning-display, learning-form, learning-gate, learning-parity, learning-screen, learning, m2-model, monitoring-display, monitoring-engagement, monitoring-form, monitoring-history-screen, monitoring-history, monitoring-missing-fields, monitoring-parity, monitoring-shift, monitoring, research, s28-plan, spending-display-gf2, spending, task-plan, tasks, workspace.

## Each part of the first run

| Part | Files | Passed | Failed | Errors | Seconds |
| --- | --- | --- | --- | --- | --- |
| 00 | 8 | 325 | 1 | 61 | 76 |
| 01 | 8 | 49 | 0 | 168 | 27 |
| 02 | 8 | 28 | 0 | 119 | 5 |
| 03 | 8 | 19 | 0 | 92 | 4 |
| 04 | 8 | 38 | 0 | 166 | 11 |
| 05 | 8 | 226 | 0 | 0 | 148 |
| 06 | 8 | 341 | 2 | 14 | 795 |
| 07 | 8 | 1250 | 0 | 0 | 384 |
| 08 | 8 | 182 | 3 | 69 | 107 |
| 09 | 8 | 255 | 0 | 0 | 148 |
| 10 | 8 | 53 | 1 | 1 | 50 |
| 11 | 8 | 231 | 2 | 37 | 361 |
| 12 | 8 | 746 | 0 | 0 | 557 |
| 13 | 8 | 123 | 5 | 167 | 53 |
| 14 | 8 | 268 | 0 | 0 | 92 |
| 15 | 8 | 276 | 1 | 180 | 38 |
| 16 | 8 | 136 | 1 | 64 | 120 |
| 17 | 8 | 143 | 1 | 91 | 117 |
| 18 | 8 | 157 | 2 | 69 | 74 |
| 19 | 8 | 329 | 0 | 0 | 117 |
| 20 | 8 | 281 | 0 | 0 | 126 |
| 21 | 8 | 526 | 0 | 0 | 252 |
| 22 | 8 | 217 | 0 | 0 | 244 |
| 23 | 8 | 214 | 0 | 0 | 234 |
| 24 | 8 | 480 | 0 | 0 | 441 |
| 25 | 8 | 708 | 0 | 0 | 445 |
| 26 | 8 | 494 | 2 | 22 | 485 |
| 27 | 8 | 276 | 0 | 0 | 508 |
| 28 | 8 | 252 | 0 | 0 | 972 |
| 29 | 8 | 249 | 0 | 0 | 33 |
| 30 | 8 | 327 | 4 | 0 | 242 |
| 31 | 8 | 196 | 0 | 0 | 375 |
| 32 | 7 | 333 | 0 | 0 | 361 |

## Each file of the second run

"First run" is the number of different tests with a failure or an error.

| File | First run | Passed alone | Failed alone | Seconds |
| --- | --- | --- | --- | --- |
| `test_agent_tools.py` | 11 | 26 | 0 | 12 |
| `test_alert_investigations.py` | 29 | 29 | 0 | 29 |
| `test_assistant.py` | 15 | 15 | 0 | 11 |
| `test_assistant_enrichment.py` | 9 | 9 | 0 | 18 |
| `test_automated_interpretation.py` | 50 | 50 | 0 | 44 |
| `test_bright_data.py` | 17 | 20 | 0 | 6 |
| `test_campaign_coverage.py` | 21 | 21 | 0 | 16 |
| `test_campaign_regeneration.py` | 21 | 21 | 0 | 33 |
| `test_campaigns.py` | 31 | 31 | 0 | 41 |
| `test_client_foundation.py` | 49 | 53 | 0 | 67 |
| `test_completion_inbox.py` | 13 | 13 | 0 | 13 |
| `test_conversation_display.py` | 2 | 2 | 0 | 3 |
| `test_conversation_http.py` | 3 | 3 | 0 | 7 |
| `test_conversation_journeys.py` | 5 | 5 | 0 | 30 |
| `test_conversation_parity.py` | 4 | 5 | 0 | 5 |
| `test_conversation_reads.py` | 12 | 29 | 0 | 14 |
| `test_conversation_retention.py` | 11 | 11 | 0 | 20 |
| `test_conversation_retirement.py` | 2 | 3 | 0 | 3 |
| `test_conversations.py` | 31 | 31 | 0 | 33 |
| `test_cost_admission.py` | 14 | 14 | 0 | 17 |
| `test_cost_reconciliation.py` | 13 | 13 | 0 | 9 |
| `test_costs.py` | 10 | 10 | 0 | 10 |
| `test_criteria_interpretation.py` | 45 | 45 | 0 | 49 |
| `test_current_comparisons.py` | 10 | 10 | 0 | 11 |
| `test_d1_campaign_command.py` | 19 | 21 | 0 | 18 |
| `test_d1_setup.py` | 11 | 16 | 0 | 26 |
| `test_decisions_commands.py` | 64 | 70 | 0 | 75 |
| `test_decisions_retirement.py` | 5 | 5 | 0 | 12 |
| `test_discovery_rows.py` | 5 | 28 | 0 | 769 |
| `test_graph_pages.py` | 9 | 180 | 0 | 630 |
| `test_live_discovery.py` | 5 | 42 | 0 | 40 |
| `test_live_recent.py` | 29 | 35 | 0 | 27 |
| `test_live_schedules.py` | 11 | 11 | 0 | 12 |
| `test_lock_coordination_isolation.py` | 25 | 26 | 0 | 246 |
| `test_m2_features.py` | 34 | 55 | 0 | 53 |
| `test_m2_readiness.py` | 16 | 16 | 0 | 5 |
| `test_m2_status_reason.py` | 11 | 12 | 0 | 13 |
| `test_m2_transport.py` | 8 | 47 | 0 | 54 |
| `test_research_parity.py` | 1 | 4 | 0 | 5 |
| `test_research_r1.py` | 17 | 28 | 0 | 22 |
| `test_research_r1_display.py` | 1 | 2 | 0 | 3 |
| `test_research_reads.py` | 20 | 20 | 0 | 37 |
| `test_runtime_monitoring.py` | 1 | 12 | 0 | 28 |
| `test_runtime_process.py` | 3 | 3 | 0 | 11 |
| `test_runtime_runnable.py` | 57 | 64 | 0 | 22 |
| `test_runtime_tick.py` | 81 | 117 | 0 | 56 |
| `test_s07_r1_fixes.py` | 14 | 23 | 0 | 18 |
| `test_s07_r2_fixes.py` | 10 | 30 | 0 | 7 |
| `test_s20_monitoring_commands.py` | 24 | 60 | 0 | 34 |
| `test_s20_monitoring_limits.py` | 9 | 12 | 0 | 8 |
| `test_s20_monitoring_reads.py` | 121 | 121 | 0 | 70 |
| `test_s20_polling_owner.py` | 25 | 35 | 0 | 23 |
| `test_s20_recent_owner.py` | 60 | 82 | 0 | 34 |
| `test_s20_retirement.py` | 1 | 8 | 0 | 10 |
| `test_s21_history_points.py` | 2 | 88 | 0 | 95 |
| `test_s22_commands.py` | 81 | 108 | 0 | 73 |
| `test_s22_concurrency.py` | 5 | 5 | 0 | 14 |
| `test_s22_docs.py` | 3 | 10 | 0 | 3 |
| `test_s22_fixture.py` | 2 | 2 | 0 | 2 |
| `test_s22_gate_fix.py` | 11 | 14 | 0 | 14 |
| `test_s22_inheritance.py` | 5 | 5 | 0 | 16 |
| `test_s22_lost_support.py` | 11 | 11 | 0 | 10 |
| `test_s22_owners.py` | 3 | 52 | 0 | 5 |
| `test_s22_reads.py` | 39 | 108 | 0 | 76 |
| `test_s29_delivery.py` | 23 | 88 | 0 | 55 |
| `test_source_selection_gatefix2.py` | 3 | 111 | 3 | 82 |
| `test_source_selection_tasks.py` | 1 | 96 | 1 | 82 |
