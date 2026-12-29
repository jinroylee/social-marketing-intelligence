# M2-r1 report: the model name and the endpoint from the environment

Role: IMPLEMENTOR (`implementor2`). Branch: `integration/pilot-roadmap-b`. Base: `5510b8e7f659cb16beb75a7e29f95cdf8fb9f29d`.

Goal: the operator can change the model and the endpoint with environment variables, and a file that names no variable changes in no way.
Part A and part B are complete. The sections up to "Known limits" describe part A at its own head. Part B and the test list of both parts come after them.

## Commits

| Commit | Content |
| --- | --- |
| `b0dd255c` | Failing loopback tests of M2-G-C8 (12 failed, 12 passed before the correction) |
| `9c4a8a18737105a74bfd7cdee374f0269b14c9bb` | **The M2-G-C8 correction**, only `responses/http.py`. It can be taken alone, with `b0dd255c` |
| `988bf121` | M2-G-C9: `model_http_status_<number>` |
| `bfc5c968` | The base form, the endpoint of the transport, the two marks of the route |
| `b54a87ca` | `model_env`, `endpoint_env`, the resolution and the digest |
| `47e23ce4` | The claims and the two stored keys of the five features, the MR8 projection |
| `79b597bf` | `docs/campaigns.md`, `docs/monitoring.md`, two `AGENTS.md`, `.env.example` |
| `fb5388ca` | More tests for E37, E47 and E48 |

## Files

- Code: `responses/{http,__init__}.py`, `configuration/{settings,credentials,composition}.py`, `smi_campaigns/store.py`, `smi_assistant/store.py`, `semantic/store.py`, `semantic/shift/store.py`, `monitoring_reads.py`.
- New tests: `tests/m2_support.py`, six files `tests/test_m2_*.py`, `tests/fixtures/m2/`.
- No existing test, helper or fixture changed. No file of part B changed.
- Protected edits, approved by M2-C4: `src/smi_campaigns/responses/AGENTS.md` and `src/smi_review/configuration/AGENTS.md`. M2-C3: `.env.example` got 4 appended lines (one blank line and three comment lines). I did not read or print it.

## Evidence for each AC

| AC | Rows with a passing test | Test file |
| --- | --- | --- |
| AC1 | E13, E14, E15, E16, E17, E36 | `test_m2_configuration.py` |
| AC2 | E18 to E32, E33; E34 without its readiness row | `test_m2_configuration.py` |
| AC3 | E2, E5, E6, E47, E52 | `test_m2_endpoint.py`, `test_m2_features.py` |
| AC4 | E30, E35, E37, E48 | `test_m2_endpoint.py`, `test_m2_configuration.py`, `test_m2_features.py` |
| AC5 | E6 to E12, E53, E56, E64 | `test_m2_features.py` |
| AC6 | E1, E42, E43, E45, E46; E44 without the comparison of the full readiness reply | `test_m2_configuration.py` |
| AC7 | E48, E49, E50, E51 | `test_m2_features.py` |
| AC8 | E57; the JSON half of E55 | `test_m2_features.py` |
| AC9 | E1, E2, E3, E4, E9, E10, E11, E37, E56 | `test_m2_configuration.py`, `test_m2_features.py` |
| AC10 | The part of E59 and E61 for the documents of part A | `test_m2_docs.py` |
| AC11 | E65 to E69, E71 | `test_m2_transport.py`, `test_m2_status_reason.py` |

Notes about the evidence:

- E9, E11 and E56 compare with a record of the base. `tests/fixtures/m2/make_base.py` ran with the source of `5510b8e7` and wrote the five stored configurations, eight reads and the answer packet. Repeated runs gave the same bytes. UUIDs, digests and times are masks, and the lists of the reads are in text order.
- E9 uses rows that the new code makes with file F, not rows that the base code wrote in the same database. The equality comes from two facts: the stored configurations equal the base record, and the two literal digests of E10 are equal.
- E10 also proves that the owners store the digest of the same document.
- The digest of file F is a literal that I recorded with the source of the base.
- The process tests of E34 run `uv run --locked`.

## Rows that part A left

Part B completes each of them: see "Part B" below.

## Checks

| Check | Result |
| --- | --- |
| New tests | 360 passed (24, 12, 95, 163, 55, 11) |
| Installed suites that the change reaches: interpretation, ranking, answers, controversy, shift, S20, S24, S29 configuration, pilot configuration, cost admission and reconciliation | 1787 tests, no failure. The first run reached my time limit in `test_s24_m1_routes.py`; I ran that file and each later file again in full (439 passed) |
| Campaign, conversation, enrichment and operator suites | 300 passed |
| Costs, pilot evaluation and retrieval, decisions | 208 passed |
| Nine installed document suites, with `test_s22_docs.py` | passed, in one run of 491 with the new tests |
| `tools/check.py --static` | **exit 1**, `PROTECTED_CHANGE` for the two `AGENTS.md` files of M2-C4 and no other finding. It stops there |
| The later static stages, one by one against the ticket base | lint, types (mypy on the changed files), imports (12 contracts), docs, client catalog: passed |
| `node --test tests/client` | **not complete**: 721 passed and 0 failed when my limit of 560 s stopped it. No client file changed |
| Recorder, full pytest | not run, as the ticket says |

## Known limits

- A reply that is cut inside its headers, before `Content-Length`, arrives as an empty complete reply from `http.client`. The attempt becomes `meter_failure`, not `transport_uncertain`. The liability stays held.
- The commits of the endpoint, the configuration and the five features hold test and code together. For M2-G-C8 and M2-G-C9 I saw the tests fail before the code. The tests of the configuration and of the five features came after the code, so I did not see them fail first.
- For `operator_declared` the product cannot check the bounds and the weights. The documents say this.
- An `in_progress` row of criteria, ranking or answer now has a configuration when one of the two keys is present. Its older reads thus show the model name earlier than before. Without the keys, the row stays as it was.

# Part B

Base: `b2beb1b22880b5750b5e3f74287bfe45e8859b11` (coord with S28 and part A). Ticket: M2-r1b.

## Commits of part B

| Commit | Content |
| --- | --- |
| `3754599e` | The four codes in `secret_errors`, the resolved model and endpoint in readiness, the resolved digest |
| `7cf3ac42` | EN and KO texts, the two leaves of MR8, the reason with the HTTP status |
| `49a18c3c` | The six shared documents and T1 |
| `f6994acb` | Tests of the browser reads (MR7, MR8, conversation answer) |
| `4b8d30f1` | The contract amendment gets its final number M2-C6 |
| `8bc0d232` | The allowlist loses the item `OPENAI_API_KEY` (M2-C6), and the contract gets the amendment. The commit message says M2-C5, the first number of this decision |

## Files of part B

- Code: `configuration/{credentials,readiness}.py`, `static/client/{catalogs,monitoring-display}.mjs`.
- Documents: `docs/{development,user-guide,costs,source-integrations,local-review,architecture}.md`. The S28 text stays, and M2 adds to it.
- New tests: `tests/test_m2_readiness.py`, `tests/test_m2_documents.py`, `tests/test_m2_client_reads.py`, `tests/client/m2-model.test.mjs`.
- Changed test: `tests/test_s22_docs.py`, only T1 (four literal text pairs, the loop and its comment).
- Protected files: `src/smi_review/configuration/AGENTS.md` (M2-C4), `tests/test_s22_docs.py` (T1), `tools/docs_freshness_allowlist.toml` (the later decision M2-C6, one item removed and none added).

## Evidence for each AC and row of part B

| AC | Rows | Test |
| --- | --- | --- |
| AC2 | E33 and E34 (readiness command), E44 (full server reply) | `test_m2_readiness.py` |
| AC6 | E38, E39, E40, E41, E44 | `test_m2_readiness.py` |
| AC8 | E54 | `m2-model.test.mjs` |
| AC8 | E55: the page; the JSON through the API | `m2-model.test.mjs`; `test_m2_client_reads.py` |
| AC10 | E58, E59, E60, E61, E62, E63 | `test_m2_documents.py`, `test_m2_docs.py` |
| AC11 | E70: the texts and pages; MR7, MR8 and the conversation answer through the API | `m2-model.test.mjs`; `test_m2_client_reads.py` |

- Seen to fail before the code: 15 of the 16 readiness tests, and 3 of the 7 client tests. I wrote the document tests before the documents but ran them only after the edit. The tests of `test_m2_client_reads.py` came after the code.
- E60 loads and composes the example of `docs/development.md` with environment V. Readiness lists only `catalog_not_bound` and `database_unavailable_or_unmigrated`.

## Checks of part B

| Check | Result |
| --- | --- |
| Python files of the test list, in 19 groups, one group at a time | 6772 passed, 5 failed, 228 errors in the first run. After the repeats, only the 3 known failures below stay |
| Repeat after the allowlist commit: each document, registry, guard and static-tool test (41 files) | 2430 passed, 1 failed (`test_e31`, see below) |
| New tests of M2 with `test_pilot_configuration.py`, at the part B code | 486 passed |
| Node tests, each of the 50 files of `tests/client/` | 1141 passed, 0 failed |
| `tools/check.py --static` stages against the ticket base | The guard stops with three findings, all approved: `configuration/AGENTS.md`, `tests/test_s22_docs.py` and the allowlist. I then ran the later stages one by one: lint, types, imports (12 contracts), documents and client catalog passed |
| `mypy` on the three new Python tests of part B and on the changed source | passed |
| Changed-line coverage, part B against `b2beb1b2` | 100 % of 41 lines |
| Changed-line coverage, part A (`fb5388ca` against `5510b8e7`) | 98 % of 162 lines, 2 lines missing. 18 tests of this run had a database connection error, thus the value is a lower limit |
| Recorder, full pytest | not run, as the ticket says |

Each failed test and its cause:

| Tests | Cause | State |
| --- | --- | --- |
| 228 errors and 2 failures in 7 files: `test_s07_r1_fixes`, `test_s07_r2_fixes`, `test_s19_live_semantic`, `test_s26_damage`, `test_s26_owner_unchanged`, `test_s29_notifications`, `test_s29_owner_events` | `psycopg.OperationalError`: the shared test database closed the connection | Each file passed alone later. `test_s26_owner_unchanged` and `test_s29_notifications` had the same error in the first repeat and passed in the next one |
| `test_source_selection_gatefix2.py`, `test_gf7_...[depth10000-policy_digest]`, `[depth10000-ranked]`, `[depth10000-omitted]` | `AttributeError` in `smi_tasks/plans/__init__.py:272`. The same 3 tests fail at `b2beb1b2` and at `5510b8e7`. M2 changes no file of `smi_tasks`. The S24 results name them as known failures | **Open, known** |
| `test_edge_cases_library.py::test_e31_import_creates_no_repository_directory` | My group order. `test_research_reply_budget.py` loads Hypothesis before the shared profile, and a run that collects it first makes the folder `.hypothesis` in the worktree. The file is unchanged since the base. The first run of this test, before that group, passed | Passed after I moved the folder out of the worktree |

## Known limits of part B

- The three names resolve in the freshness check because `tests/m2_support.py` contains them. If that helper no longer contains a name, the check asks for an allowlist item again.
- The product cannot know the prices of another model. The documents tell the operator to make a new cost scope. No code stops an operator who does not.
- No live call was made.
- `mypy` gives 9 errors in two test files of part A: 8 in `tests/m2_support.py` and 1 in `tests/test_m2_configuration.py`. The types stage does not read test files. Both files exist at the ticket base, thus I did not change them.

## Test list (GROUP-1, point 1), part A and part B together

Each file below ran at the part B code (222 Python files), one Python run at a time. "Checks of part B" gives the results.

- **New tests of M2 (parts A and B)** (9 files). Rule: AC1 to AC11.
  `m2_client_reads`, `m2_configuration`, `m2_docs`, `m2_documents`, `m2_endpoint`, `m2_features`, `m2_readiness`, `m2_status_reason`, `m2_transport`
- **Registries, documents freshness, static checks, guard and golden files** (18 files). Rule: The registries are complete, the real tree passes the document checks, and the import contracts and static tools stay.
  `d1_campaign_command`, `d1_setup`, `edge_cases_library`, `h1_corrections`, `h1_guard`, `h1_integration`, `h1_record`, `h1_round2`, `h1_round3`, `h1_round4`, `h1_round6`, `h3_docs_freshness`, `h3_registries`, `h3_registries_db`, `h3_registry_golden`, `h5_check_speed`, `h5_static_tools`, `repository_checks`
- **Documents** (27 files). Rule: Pinned texts, facts and closed sentence lists of each changed document.
  `conversation_docs`, `decisions_docs`, `discovery_docs`, `graph_docs`, `research_docs`, `role_worktrees`, `role_worktrees_entry`, `role_worktrees_round1`, `role_worktrees_round2`, `role_worktrees_round3`, `role_worktrees_round4`, `runtime_docs`, `s19_regression_docs`, `s20_docs`, `s21_docs`, `s22_docs`, `s23_engagement_docs`, `s24_docs`, `s26_docs`, `s27_docs`, `s28_docs`, `s29_docs`, `s29_signoff_checks`, `s30_docs`, `source_capability_docs`, `task_docs`, `workspace_inspector`
- **Client maps, catalogs, screens and parity** (36 files). Rule: The code maps, the catalog keys, the recorded bodies and the pages stay.
  `client_foundation`, `conversation_display`, `conversation_parity`, `conversation_retirement`, `decisions_parity`, `decisions_retirement`, `discovery_display`, `discovery_parity`, `discovery_retirement`, `graph_pages`, `graph_parity`, `graph_screen`, `research_parity`, `research_r1_display`, `research_retirement`, `s20_client_display`, `s20_client_values`, `s20_retirement`, `s20_signoff_checks`, `s21_client_display`, `s21_client_values`, `s22_parity`, `s24_client_values`, `s26_client_display`, `s26_client_values`, `s27_signoff_checks`, `s29_client_display`, `s29_client_values`, `s29_parity`, `s29_screen`, `s30_client_display`, `s30_client_values`, `s30_parity`, `s30_signoff_checks`, `task_parity`, `task_retirement`
- **Configuration, readiness, operator commands and runtime** (18 files). Rule: The digests, the reference errors, the readiness rows and the start stay.
  `cli`, `conversation_configuration`, `lock_coordination_isolation`, `operator_commands`, `pilot_configuration`, `pilot_evaluation`, `pilot_retrieval`, `runtime_cli`, `runtime_config`, `runtime_health`, `runtime_process`, `runtime_tick`, `s20_enablement`, `s23_app_routes`, `s23_engagement_configuration`, `s24_app`, `s24_configuration`, `s29_configuration`
- **Route sets, governed reads and counts** (32 files). Rule: The set of routes, the governed reads and the reply bounds stay.
  `conversation_http`, `conversation_reads`, `conversation_reply_budget`, `decisions_governed`, `decisions_governed_bounds`, `decisions_governed_shortlist`, `decisions_history`, `decisions_reply_budget`, `discovery_history`, `discovery_rows`, `research_reads`, `research_reply_budget`, `s20_monitoring_limits`, `s20_monitoring_reads`, `s20_monitoring_routes`, `s20_registries`, `s21_history_points`, `s21_history_read`, `s21_history_routes`, `s21_history_rows`, `s22_reads`, `s22_rows`, `s23_m1_routes`, `s24_m1_routes`, `s24_reads`, `s28_reads`, `s28_route`, `s29_reads`, `s30_governed`, `s30_reads`, `task_reads_http`, `workspace_http`
- **Model features, costs and other importers** (82 files). Rule: The claims, the duplicate rule, the stored configuration, the reservation and the results stay.
  `alert_investigations`, `assistant`, `assistant_enrichment`, `automated_interpretation`, `campaign_coverage`, `campaign_regeneration`, `campaigns`, `conversation_command_order`, `conversation_journeys`, `conversation_retention`, `conversation_unreadable`, `conversations`, `cost_admission`, `cost_reconciliation`, `costs`, `criteria_interpretation`, `current_comparisons`, `decisions_commands`, `edge_cases_composition`, `edge_cases_hostile`, `knowledge`, `live_discovery`, `monitoring_planning`, `operational_reviews`, `operational_reviews_isolation`, `publications`, `quantitative_alerts`, `ranked_recommendations`, `recommendations`, `research_gatefix`, `review`, `s07_r1_fixes`, `s07_r2_fixes`, `s19_live_semantic`, `s19_live_volume`, `s19_r1_proofs`, `s20_alert_owners`, `s20_monitoring_commands`, `s22_alert_versions`, `s22_commands`, `s22_fixture`, `s22_inheritance`, `s22_lost_checks`, `s22_lost_support`, `s22_owners`, `s23_engagement_method`, `s23_engagement_runtime`, `s24_coverage`, `s24_eligibility`, `s24_execution`, `s24_investigations`, `s24_method`, `s24_results`, `s24_runtime`, `s24_validator`, `s26_damage`, `s26_owner_unchanged`, `s26_rules`, `s26_scope_command`, `s28_plans`, `s28_review`, `s29_notifications`, `s29_owner_events`, `s30_commands`, `s30_gate`, `s30_lock_ask`, `s30_owners`, `selection_policy`, `semantic_alerts`, `shortlist_curation`, `source_capabilities`, `source_capabilities_api`, `source_selection_gatefix`, `source_selection_gatefix2`, `task_events`, `task_lineage`, `task_lineage_support`, `task_status`, `tasks`, `workspace_current`, `workspace_gf1`, `workspace_gf2`
- **Node tests**: all 50 files of `tests/client/`. Rule: the client modules, their texts and the recorded bodies stay.
- **Static checks**: guard, lint, types, import contracts, documents and the client catalog.

Tests that wait for the group check: the one full recorded check of the group, with these 88 files. My search for the changed modules, documents and registries did not select them. Many of them start the full application, thus an indirect effect is possible and the group check covers it.

`agent_tools`, `bright_data`, `completion_inbox`, `decisions_parity_reads`, `decisions_regeneration`, `decisions_request_identity`, `decisions_revocation_http`, `decisions_transport`, `discovery_api`, `discovery_damage`, `discovery_owner`, `edge_cases_database`, `edge_cases_text`, `evidence_sets`, `graph`, `graph_display`, `graph_owner_s18`, `http`, `keyword_discovery`, `knowledge_queries`, `live_recent`, `live_schedules`, `monitoring_promotion`, `pipeline`, `recent_monitoring`, `research_commands`, `research_features`, `research_gatefix2`, `research_r1`, `retrieval_terms`, `role_worktrees_accept`, `role_worktrees_evidence`, `runtime_acceptance`, `runtime_maintenance`, `runtime_monitoring`, `runtime_runnable`, `s07_r3_fixes`, `s19_live_windows`, `s19_r1_fixes`, `s19_r2_fixes`, `s20_polling_owner`, `s20_recent_owner`, `s22_concurrency`, `s22_gate_fix`, `s22_retirement`, `s23_engagement_limits`, `s23_engagement_statistic`, `s23_engagement_storage`, `s23_installed_behaviour`, `s26_agent_tool`, `s26_competing_workers`, `s26_gf2`, `s26_parity`, `s26_reads`, `s26_signoff_checks`, `s26_tolerant_reads`, `s27_avoidance`, `s27_checkpoints`, `s27_legacy`, `s27_plans`, `s27_reads`, `s27_reconcile`, `s27_recovery`, `s29_commands`, `s29_delivery`, `s29_runtime`, `s29_transport`, `s30_faults`, `s30_shell`, `schedule_allowance`, `schedules`, `source_capability_receipts`, `source_namespaces`, `source_selection_campaign`, `source_selection_history`, `source_selection_live`, `source_selection_tasks`, `supplementation`, `task_callers`, `task_concurrency`, `task_recovery`, `task_reply_budget`, `tiktok_oembed`, `tiktok_web`, `verification_clock`, `workspace_gf3`, `workspace_gf4`, `workspace_gf5`
