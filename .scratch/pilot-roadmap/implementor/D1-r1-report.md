# D1 part A report (implementor2)

Goal: an operator who follows the guide on a new local database gets screens that answer, and a campaign task command that works with a configuration file.

- Ticket base: `76d255601910399cf3f18b4ffd88f44f37c83fb1`. Branch `integration/pilot-roadmap-b`. Not pushed.
- Scope: AC1 and AC2 of `contracts/D1-contract.md`, rows E1 to E22, E38 and E39.

## Commits

| Commit | Content |
| --- | --- |
| `0b100e21` | AC1: `smi-ingest migrate` installs the review tables; the sentence in `docs/evaluation.md`; the tests of E1 to E11 |
| `dc8fb3b2` | AC2: `submit-campaign-task` with a simulated keyword file; the tests of E12 to E22, E38 and E39 |

The report has its own commit.

## Files

| File | Change |
| --- | --- |
| `src/smi_ingestion/cli.py` | One line: the command `migrate` also calls `app.reviews.migrate()` |
| `src/smi_review/configuration/entrypoints.py` | `effective_config` turns the keyword route off for `submit-campaign-task` with an explicit manifest, when the resolved route is enabled and simulated |
| `docs/evaluation.md` | `smi-ingest migrate` installs the two review tables. The tool keeps its own `migrate()` call |
| `tests/d1_support.py` | New: an empty workspace, the command, and the reader of the page addresses |
| `tests/test_d1_setup.py` | New: 16 tests |
| `tests/test_d1_campaign_command.py` | New: 21 tests |

No installed test, helper or fixture changed. No SQL, `AGENTS.md` or other protected file changed. `compose` did not change.

## Evidence for each AC and row

I ran each test file before its product change. The rows with the mark "red" failed at that time with the installed defect. The other rows are controls that hold the installed behavior.

| AC | Row | Test | Before |
| --- | --- | --- | --- |
| AC1 | E1 | `test_e1_…` (a real process) | red |
| AC1 | E2 | `test_e2_…` (both directions of the comparison) | red |
| AC1 | E3 | `test_e3_no_page_answers_503_after_the_setup`, and four tests of the address reader | control: the pages are shells |
| AC1 | E4 | `test_e4_…` | red |
| AC1 | E5 | `test_e5_…` (the three conversation reads) | control |
| AC1 | E6 | `test_e6_…` | red |
| AC1 | E7 | `test_e7_…` | red |
| AC1 | E8 | `test_e8_…` (the packet and the record come from the tool) | control |
| AC1 | E9 | `test_e9_…` | control |
| AC1 | E10 | `test_e10_…` | red |
| AC1 | E11 | `test_e11_…` | red |
| AC2 | E12 | `test_e12_e14_e38_…[E12-config-s]`, `test_e12_the_shipped_process_…` (a real process) | red |
| AC2 | E13 | `test_e13_…[True]`, `[False]` | red |
| AC2 | E14 | `test_e12_e14_e38_…[E14-…]` (three cases) | control |
| AC2 | E15 | `test_e15_…` | red |
| AC2 | E16 | `test_e16_…` | red |
| AC2 | E17 | `test_e17_…` | red |
| AC2 | E18 | `test_e18_…[flag]`, `[no-flag]` | control |
| AC2 | E19 | `test_e19_…[absent]`, `[damaged]` | control |
| AC2 | E20 | `test_e20_save_proposal_…`, `test_e20_the_server_…` | control |
| AC2 | E21 | `test_e21_…` | control |
| AC2 | E22 | `test_e22_…` | control |
| AC2 | E38 | `test_e12_e14_e38_…[E38-no-mode-key]` | red |
| AC2 | E39 | `test_e39_…` | red |
| AC2 | rule | `test_only_this_command_with_the_flag_turns_the_route_off` | written after the first red run |

I added the real-process test of E12 after the product change. I did not see it fail.

Notes about the evidence:

- **E3.** The test reads 52 address forms from `_get` and from the mount functions of `views.py`. The earlier trial did not find the literal address `/inbox`, which is in `inbox_mount`; this reader finds it. A new address with no sample fails, and a use of the path in a form that the reader does not know also fails. The test has a row for each of these two results. The campaign, publication and query pages use saved IDs. The other pages with an ID use an unknown UUID. E6 reads the page of a saved packet.
- **E7 and E8.** The installed schema is the result of the new command with the review step off.
- **E9, E7.** The comparison has all columns, constraints, indexes and complete rows.

## Rows that need S28

None. No output of these rows is different with S28. A scratch merge of this branch with S28 (`79efeaa4`) had no conflict, and the 37 new tests passed there. Run them again at the base of part B, because E2, E3 and E4 read the tables, addresses and reads of that base.

## What is left for part B

- AC3: E23 to E26.
- AC4: E27 to E36, E40 and E41.
- AC5: E37, with the other seven rows of the table "Documents". The documents still do not state the rule of AC2.
- Files: `catalogs.mjs`, `discovery.mjs`, `docs/user-guide.md`, `docs/tasks.md`, `docs/local-review.md`.

## Checks

All runs used the final product code. After the long runs, only `tests/d1_support.py` and `tests/test_d1_setup.py` changed. After these changes I ran the new tests, mypy and the stages guard, lint, types, imports and docs again, with the ticket base as the comparison base. I did not run the client tests again, because no client file changed.

| Check | Result |
| --- | --- |
| New tests | 37 passed (16 and 21), in 2 files |
| `tools/check.py --static`, complete run | it reached the last stage, which starts only after each earlier stage passes; client tests: 1,125 passed, 0 failed. It took 43 minutes, because the machine had a high load and `schedule-form.test.mjs` examines many event orders. This run compared only with the commit before the head |
| Guard, lint, types, imports and docs with the base `76d25560` | passed. The first guard run with this base refused two type suppressions in `tests/d1_support.py`. I removed them: the helper now has its own small pattern reader |
| mypy on the five changed Python files | passed, after a correction of three errors in `tests/d1_support.py`. The types stage of the shared check does not read test files |
| Pilot configuration, CLI, costs, runtime CLI, publications, knowledge, S29 notifications, discovery documents, operator commands, conversation retention, pilot retrieval, S20 and task documents, with the new tests | 456 passed |
| Operational reviews, decisions retirement, monitoring planning, the S22, S24, S29 and S30 documents, docs freshness, with the new tests | 491 passed |
| Graph pages, S30 reads | 240 passed |
| S30 commands, S30 owners | 72 passed |
| New tests on a scratch merge with S28 | 37 passed |
| S23 documents | 12 passed |
| Recorder, full pytest | not run, as the ticket says |

Two runs reached my time limit and gave no result. I ran their files again in full; the table has the complete runs.

## Known limits

- The address reader knows only the pattern constructs that the source uses now. A pattern with another construct fails the test; it does not pass without a check. The test has nine such patterns.
- With Config S and no `--offline-route-version`, the task records the version `offline-keyword-v1` of the file, as the contract states.

# D1 part B report (implementor2)

Goal: a marketer reads one zone for each day bound and one line for the stopped instances. The guide gives a result that does not depend on the date.

- BASE_B: `8a4b14f00c54aeea739bf6329ed7bf5bb1754e12`. It holds S28, M2 and L1 with their corrections, and D1 part A.
- Code head: `59c0d3a84d93cb570504b75f85a1b6423eea1411`. The checks of this part ran at this head. A later commit adds only this report and the summary.
- Scope: AC3, AC4 and AC5, rows E23 to E37, E40 and E41. Part A marked no other row for part B.

## Commits of part B

| Commit | Content |
| --- | --- |
| `ea9898cf` | The failing client tests of AC4 |
| `f967dd3e` | The failing document tests of AC5 and the walkthrough tests of AC3 |
| `91592f96` | AC4: the labels, the count text and the shared switch line. It also corrects two expected state labels in the new client test: the first text was my error, and the installed texts are `실행 중` and `오래됨: 최근 신호 없음` |
| `59c0d3a8` | AC3 and AC5: the documents |

## Files of part B

| File | Change |
| --- | --- |
| `src/smi_review/static/client/catalogs.mjs` | The labels `Day start` and `Day end` (KO `하루 시작`, `하루 끝`) have no zone. New key `discovery.activation.stoppedCount`, EN and KO |
| `src/smi_review/static/client/discovery.mjs` | New function `switchLines`. The activation panel uses it. The health panel did not change |
| `docs/user-guide.md` | Sections 2.2, 4.4, 12.2, 14 and 24 |
| `docs/tasks.md` | "Local operation": the command with a file |
| `docs/local-review.md` | "D1 screen": the shared switch line |
| `docs/evaluation.md` | One more sentence. See "Check of the documents" |
| `tests/client/d1-schedules.test.mjs` | New: 12 tests |
| `tests/test_d1_docs.py` | New: 9 tests |
| `tests/test_d1_walkthrough.py` | New: 4 tests |

No installed test, helper or fixture changed. No SQL, `AGENTS.md` or other protected file changed.

## Check of the documents at BASE_B

The table "Documents" of the contract names locations. It has no literal old text. I compared the locations at BASE_B with the documents at `74027cf0`:

- Guide sections 2.2, 4.4, 12.1, 12.2 and 14 are equal.
- Guide section 24, "File configuration and readiness": M2 changed its first paragraph. The sentence that D1 extends is equal, thus the edit is the same.
- **One edit that part A did not have:** `docs/evaluation.md` told Python callers to call `migrate()` one time. AC5 does not permit an instruction for a separate migration of the review tables. The sentence now says that a separate call is not necessary after `smi-ingest migrate`.

## Evidence of part B for each AC and row

"Red" is a test that failed before the change. "Control" is a test that holds installed behavior and passed before the change. The first client run had 10 failed and 2 passed. The first Python run had 9 failed and 4 passed.

| AC | Row | Test | Before |
| --- | --- | --- | --- |
| AC3 | E23, E24 | `test_e23_e24_…`: it reads the commands from guide sections 12.1 and 12.2 and runs them two times | control |
| AC3 | E25 | `test_e25_…` (two cases) | control |
| AC3 | E26 | `test_e26_…` | control |
| AC4 | E27, E28 | `E27, E28: a day bound names one zone …` | red |
| AC4 | E29 | `E29: the zone UTC, and a zone that the browser refuses …` | red |
| AC4 | E30, E35 | `E30, E35: the stopped instances with one switch value share a line …` | red |
| AC4 | E31 | Two tests: the newest time; an instant and not the greatest text | red |
| AC4 | E32 | `E32: a shared line has the place of its first instance` | red |
| AC4 | E33 | `E33: an unknown state and an unreadable switch value …` | control |
| AC4 | E34 | `E34: when DR3 gives no answer for longer than the stale bound …` | red |
| AC4 | E36 | `E36: a change of the locale …` | red. The first failure had a wrong method name in the test. After its correction and the product change, the test passes |
| AC4 | E40 | `E40: the count is the number of instances in the list …` | red |
| AC4 | E41 | `E41: a "last recorded" time that cannot be read …` | red |
| AC4 | rule | `AC4: with no instance the panel keeps its installed text` | control |
| AC5 | E37 | `test_e37_the_section_…` (eight rows), `test_e37_no_document_…` | red |

E23 has the date of the test run, 2026-12-29. The proposal has an explicit interval, and the task takes its interval from the proposal.

## Selection and caller review

| Selection | Base to head | Python files | Node files | Review paths |
| --- | --- | --- | --- | --- |
| Part A, from the tool | `76d25560` to `c636a671` | 61 | 5 | 6 |
| Part B, from the tool | BASE_B to `59c0d3a8` | 65 | 6 | 9 |
| Part B with 55 added suites. It contains all of part A | BASE_B to `59c0d3a8` | 93 | 33 | 9 |

The tool gave no HOLD. It defers 243 other suites to the group record. The added suites are the direct callers that the tool did not select, the suites that the contract names, and the users of the changed client modules.

The table has each changed path of the two parts that is not a new test file. A test file is in the last column if it imports the path or names it. The selection has each of them.

| Path | Part | Affected rule | Callers in `src` and `tools` | Test files |
| --- | --- | --- | --- | --- |
| `docs/evaluation.md` | A, B | AC1 (E11), AC5: no separate review migration | none | 4: d1_docs, s23_engagement_docs, s24_docs, s30_docs |
| `docs/local-review.md` | B | AC5: the shared switch line | none | 20: conversation_docs, d1_docs, decisions_docs, discovery_docs, graph_docs, graph_pages, h3_registries, research_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s26_docs, s27_docs, s28_docs, s29_docs, source_capability_docs, task_docs, workspace_inspector |
| `docs/tasks.md` | B | AC5: the command with a file | none | 13: tasks (Node), d1_docs, decisions_docs, discovery_docs, h3_registries, l1_docs, runtime_docs, s23_engagement_docs, s27_docs, s28_docs, s29_docs, source_capability_docs, task_docs |
| `docs/user-guide.md` | B | AC3, AC5: outcomes, setup, the command with a file | none | 23: d1_docs, d1_walkthrough, decisions_docs, discovery_docs, graph_docs, h1_corrections, h5_static_tools, l1_docs, m2_documents, research_docs, runtime_docs, s20_docs, s21_docs, s22_docs, s23_engagement_docs, s24_docs, s26_docs, s27_docs, s28_docs, s29_docs, s30_docs, source_capability_docs, task_docs |
| `src/smi_ingestion/cli.py` | A | AC1: `migrate` installs the review tables | `smi_ingestion/__main__.py` | 10: conversation_retention, d1_campaign_command, discovery_docs, operator_commands, pilot_configuration, runtime_docs, s19_regression_docs, s20_docs, s27_docs, s29_notifications |
| `src/smi_review/configuration/entrypoints.py` | A | AC2: the simulated keyword route goes off for one command | `smi_ingestion/cli.py`, `smi_review/configuration/operator.py`, `smi_review/server.py` | 2: s19_regression_docs, s26_scope_command |
| `src/smi_review/static/client/catalogs.mjs` | B | AC4: two labels and one new key, EN and KO | `smi_review/http.py`, `smi_review/static/client/conversations.mjs`, `smi_review/static/client/decision-briefs.mjs`, `smi_review/static/client/decision-results.mjs`, `smi_review/static/client/decision-ui.mjs`, `smi_review/static/client/discovery.mjs`, `smi_review/static/client/graph-display.mjs`, `smi_review/static/client/i18n.mjs`, `smi_review/static/client/inbox-display.mjs`, `smi_review/static/client/inbox.mjs`, `smi_review/static/client/investigation-display.mjs`, `smi_review/static/client/learning-display.mjs`, `smi_review/static/client/learning.mjs`, `smi_review/static/client/monitoring-display.mjs`, `smi_review/static/client/monitoring-history-display.mjs`, `smi_review/static/client/research.mjs`, `smi_review/static/client/spending-display.mjs`, `smi_review/static/client/tasks.mjs`, `smi_review/static/client/workspace.mjs`, `tools/check_client.mjs` | 42: conversations (Node), decisions-catalog (Node), decisions-retirement (Node), decisions (Node), discovery-display (Node), discovery (Node), graph-display (Node), graph (Node), i18n (Node), inbox-display (Node), inbox-screen (Node), investigation-display (Node), investigation-screen (Node), l1-display-name (Node), learning-display (Node), learning-gate (Node), m2-model (Node), monitoring-engagement (Node), monitoring-history-screen (Node), monitoring-history (Node), monitoring-shift (Node), monitoring (Node), research (Node), s28-plan (Node), spending-display-gf2 (Node), task-plan (Node), tasks (Node), workspace (Node), conversation_parity, discovery_rows, graph_parity, graph_screen, s20_docs, s21_docs, s23_engagement_docs, s26_client_display, s26_damage, s27_signoff_checks, s29_client_display, s29_parity, s29_signoff_checks, task_parity |
| `src/smi_review/static/client/discovery.mjs` | B | AC4: `switchLines` in the activation panel | `smi_review/http.py`, `smi_review/static/client/entry.mjs`, `smi_review/static/client/monitoring.mjs` | 5: d1-schedules (Node), discovery (Node), discovery_docs, discovery_retirement, graph_screen |
| `tests/d1_support.py` | A | helper of the new tests | none | 4: d1_campaign_command, d1_docs, d1_setup, d1_walkthrough |

The new test files have no callers: `tests/client/d1-schedules.test.mjs`, `tests/test_d1_docs.py`, `tests/test_d1_walkthrough.py`, `tests/test_d1_setup.py` and `tests/test_d1_campaign_command.py`.

## Test runs

Python 3.13.9, through the database wrapper, one part after the other. Each part ran one time. No part had a failure, a skip or a lost database connection, so no file ran again.

| Part | Files | Passed | Failed or skipped | Duration |
| --- | --- | --- | --- | --- |
| part_00 | 8 | 174 | 0 | 171 s |
| part_01 | 8 | 135 | 0 | 134 s |
| part_02 | 8 | 226 | 0 | 140 s |
| part_03 | 8 | 964 | 0 | 1660 s |
| part_04 | 8 | 536 | 0 | 98 s |
| part_05 | 8 | 377 | 0 | 129 s |
| part_06 | 8 | 94 | 0 | 35 s |
| part_07 | 8 | 362 | 0 | 56 s |
| part_08 | 8 | 555 | 0 | 673 s |
| part_09 | 8 | 344 | 0 | 95 s |
| part_10 | 8 | 305 | 0 | 345 s |
| part_11 | 5 | 270 | 0 | 338 s |
| Total | 93 | 4342 | 0 | 3874 s |

Node: 33 files, 643 passed, 0 failed, 0 skipped, 121 s (sum of the file times).

Total test time of the selection: 3995 s. The two test files of part A ran one more time alone, to measure their coverage: 37 passed in 39 s.

<details><summary>Test list</summary>

- part_00: `test_d1_campaign_command`, `test_d1_docs`, `test_d1_setup`, `test_d1_walkthrough`, `test_automated_interpretation`, `test_cli`, `test_client_foundation`, `test_conversation_configuration`
- part_01: `test_conversation_display`, `test_conversation_docs`, `test_conversation_parity`, `test_conversation_retention`, `test_costs`, `test_decisions_commands`, `test_decisions_docs`, `test_decisions_retirement`
- part_02: `test_discovery_api`, `test_discovery_damage`, `test_discovery_display`, `test_discovery_docs`, `test_discovery_history`, `test_discovery_owner`, `test_discovery_parity`, `test_discovery_retirement`
- part_03: `test_discovery_rows`, `test_graph_docs`, `test_graph_pages`, `test_graph_parity`, `test_graph_screen`, `test_h1_corrections`, `test_h1_guard`, `test_h3_docs_freshness`
- part_04: `test_h3_registries`, `test_h3_registries_db`, `test_h3_registry_golden`, `test_h5_static_tools`, `test_keyword_discovery`, `test_knowledge`, `test_l1_display`, `test_l1_docs`
- part_05: `test_m2_configuration`, `test_m2_docs`, `test_m2_documents`, `test_monitoring_planning`, `test_operational_reviews`, `test_operational_reviews_isolation`, `test_operator_commands`, `test_pilot_configuration`
- part_06: `test_pilot_retrieval`, `test_publications`, `test_research_docs`, `test_research_r1_display`, `test_runtime_cli`, `test_runtime_docs`, `test_s19_regression_docs`, `test_s20_client_display`
- part_07: `test_s20_docs`, `test_s20_monitoring_limits`, `test_s20_monitoring_routes`, `test_s21_docs`, `test_s21_history_routes`, `test_s22_docs`, `test_s23_app_routes`, `test_s23_engagement_configuration`
- part_08: `test_s23_engagement_docs`, `test_s23_m1_routes`, `test_s24_configuration`, `test_s24_coverage`, `test_s24_docs`, `test_s24_m1_routes`, `test_s26_client_display`, `test_s26_damage`
- part_09: `test_s26_docs`, `test_s26_reads`, `test_s26_scope_command`, `test_s27_docs`, `test_s27_signoff_checks`, `test_s28_docs`, `test_s29_client_display`, `test_s29_configuration`
- part_10: `test_s29_docs`, `test_s29_notifications`, `test_s29_parity`, `test_s29_signoff_checks`, `test_s30_docs`, `test_s30_governed`, `test_schedule_allowance`, `test_schedules`
- part_11: `test_source_capability_docs`, `test_task_docs`, `test_task_parity`, `test_task_reads_http`, `test_workspace_inspector`
- Node: `api`, `conversations`, `d1-schedules`, `decisions-catalog`, `decisions-retirement`, `decisions`, `discovery-display`, `discovery`, `graph-display`, `graph`, `h3-registry`, `i18n`, `inbox-display`, `inbox-screen`, `investigation-display`, `investigation-screen`, `l1-display-name`, `learning-display`, `learning-gate`, `m2-model`, `monitoring-display`, `monitoring-engagement`, `monitoring-history-screen`, `monitoring-history`, `monitoring-parity`, `monitoring-shift`, `monitoring`, `research`, `s28-plan`, `spending-display-gf2`, `task-plan`, `tasks`, `workspace`

</details>

## Coverage of the changed lines

| Part | Comparison | Result |
| --- | --- | --- |
| B | BASE_B to the code head, all Python files of the selection | No Python product line changed, thus diff-cover has no line to measure. Its exit code is 0. This is not a coverage value for the client code |
| A | `76d25560` to the code head, only `cli.py` and `entrypoints.py`, all Python files of the selection | 100 % of 4 lines |
| A | The same comparison, only `test_d1_setup.py` and `test_d1_campaign_command.py` | 100 % of 4 lines |

Since `76d25560`, only the two commits of part A changed `cli.py` and `entrypoints.py`. Thus the comparison for part A has no line of another ticket.

## Other checks of part B

| Check | Result |
| --- | --- |
| ruff | passed |
| types and imports against BASE_B; mypy of the two new Python test files | passed |
| `tools/check_docs.py` and the docs freshness check | passed |
| `node tools/check_client.mjs` | passed |
| `tools/check_test_integrity.py --base BASE_B` | exit code 0, no diagnostic |
| Recorder, full pytest | not run, as the ticket says |

## Known limits of part B

- No tool measures the coverage of the changed `.mjs` lines. The evidence for them is the 12 client tests.
- A stopped instance with a null switch value or a null "last recorded" time keeps its own line. The server does not send these values now.
- The known failures of the ticket did not occur. `test_graph_pages` ran and passed on Python 3.13.9. The tool defers `test_source_selection_gatefix2`, `test_source_selection_tasks`, `test_task_status` and `test_role_worktrees_round3` to the group record, so they did not run here.
- The worktree has an ignored `.pytest_cache` directory from 2026-12-25. My runs turn the cache off. One file in it has a time during part_03, which has the guard tests that start pytest themselves. I did not remove the directory.
