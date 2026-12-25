# S22-r1 implementation report (implementor2)

Goal: implement S22 (harness v2.1 steps 6–7). This adds the M2 views of alert investigation and promotion: the reads IR1–IR4 and the commands IC1 and IC2, their owner changes, the client reducer and its model checker, the screen with EN and KO text, and the retirement of the five English monitoring pages after one parity test each. The documents describe M2.

Base `1ca76ac785fa34728de4768471ac0b3a241f5586`. Branch `integration/pilot-roadmap-b` in `/Users/makinarocks/smi-b`. It is not pushed and not merged. Code head `dd84f7f7`; branch head `6b8a7760` (it changes `.scratch` only). The commit of this report and of the summary comes after it and changes `.scratch` only. Decision S22-D5: the branch is not merged with coord, not fast-forwarded and not rebased; it holds S22 only.

Status: complete. The question S22-r1-Q1 is decided (S22-Q1, option A) and its edit is commit dd84f7f7 (entry 22). The question S22-r1c-Q1 is decided (S22-D5, option B: no merge).

## Commits (base..code head, oldest first)

| Commit | Subject |
|---|---|
| 748fe35b | chore(scratch): S22-D3 constraints match the contract table |
| 42fe9ee9 | chore(scratch): S22 implement ticket |
| 973d7808 | chore(scratch): S22-D2 damaged-window definition in the S22 contract |
| 96b23728 | test: S22 investigation reducer tests and AC12 model checker |
| a4d31da1 | feat: S22 command and selection reducer investigation-form.mjs |
| 5945c73f | test: S22 M2 owner, read, command, concurrency and fixture tests |
| 46940094 | feat: S22 M2 owners and the InvestigationReads adapter |
| 27f9dc91 | test: S22 rows of failures before commit, form rows, the clock and inherited denial |
| 2a57a0ec | test: S22 rows of the alert method versions E11, E12 and E13 |
| fce8f5d0 | test: S22 AC7 over every independent reader (E99, E100, E102) |
| 4717aa85 | test: S22 lost support rows E56 and E106 |
| b563393a | test: S22 M2 screen, display schema and E114 inspector link tests |
| c046861f | feat: S22 M2 views in the monitoring shell |
| 9ff69a39 | docs: S22 M2 screen paragraph in the client instructions |
| 728206fb | test: S22 P24 none text of an empty missing field list |
| c5c602b5 | fix: S22 P24 path read shows the none text of an empty list |
| dace4ce4 | test: S22 legacy monitoring fixtures and parity tests (AC15, E91, E93) — **parity commit** |
| 55e489a3 | test: S22 AC15 retired monitoring pages and form routes (E109-E113, E141-E144, E154) |
| cf126fae | test: S22 E113 scan collects the found imports in one expression |
| 6cea7b6c | feat: S22 AC15 retire the English monitoring pages and their form routes — **removal commit** |
| 1a2a0bd5 | test: S22 E113 scan ignores the file names of the removed modules |
| c76bca24 | test: S22 existing tests read the M2 routes and the shell (AC15 entries) |
| 3304d5fc | test: S22 e46 expects three English monitoring pages |
| 2766974e | fix: S22 member availability note reads no API code literal |
| 51112a45 | docs: S22 local review describes the M2 views, routes, reasons and retired forms |
| ba2210ca | docs: S22 owner and client AGENTS files name the M2 functions and the damaged-window rule |
| a1c7e0e4 | docs: S22 contract, guide, checklist and trace documents describe M2 |
| 6289d6d4 | test: S22 docs rows E35-E40 and AC16 |
| 4ddba2a6 | test: S22 E154 asserts the two commits in place of a skip |
| a56f373f | test: S22 E147 the IR1 lease of an alert view with three rows ends |
| dd84f7f7 | test: S22-Q1 the S21 composition test counts the M2 routes and reads the shell and MR5 |
| 6b8a7760 | chore(scratch): S22 contract table gets entry 22 (S22-Q1) |

The first three commits and 6b8a7760 change `.scratch` only. Each test-first pair has its failing-test commit before its code commit: 96b23728 → a4d31da1, 5945c73f → 46940094, b563393a → c046861f, 728206fb → c5c602b5, 55e489a3 (8 failed, 2 passed before the removal) → 6cea7b6c.

Parity rule (AC15, E154): parity commit `dace4ce4cbd9e2322998e44472705c840b515e83`, removal commit `6cea7b6cc3f52ce14f5e60310dbced0e2ae62824`. `git merge-base --is-ancestor dace4ce4 6cea7b6c` exits 0. `git cat-file -e dace4ce4:src/smi_review/context_views.py` exits 0, so the pages existed at the parity commit. At dace4ce4: `tests/client/investigation-parity.test.mjs` 13 of 13 pass, `tests/test_s22_parity.py` 23 passed.

## Files (base..code head, `.scratch` excluded): 50 added, 4 deleted, 41 modified

- Product, added: `src/smi_review/investigation_reads.py`, `src/smi_review/static/client/investigation.mjs`, `investigation-form.mjs`, `investigation-display.mjs`.
- Product, deleted: `src/smi_review/context_views.py`, `recent_views.py`, `alert_views.py`, `semantic_views.py`.
- Product, modified:
  - Owners: `src/smi_monitoring/recent/documents.py` (`capture_readable`, `window_damaged`), `src/smi_monitoring/alerts/store.py` and `src/smi_monitoring/semantic/store.py` (`alert_assessment`), `src/smi_monitoring/context/store.py` (`explanation_state`, `AlertInvestigations.alert/save/page/record`), `src/smi_monitoring/promotion/store.py` (`promote_with_disposition`, `page`, `record`), `src/smi_knowledge/queries/store.py` (`_max_age`, Known limits, item 3).
  - Review app (shared files, additive except the retirement): `src/smi_review/app.py` (the `InvestigationReads` routes; the retired routes, form handlers and imports removed; one alternative added to `MONITORING_ADDRESS`), `src/smi_review/http.py` (lines 26–27, three bundled modules).
  - Client: `catalogs.mjs` (241 EN and 241 KO keys, two changed link texts, the optional `declaredOther` flag of the `missing` kind), `monitoring.mjs` (the M2 views in the M1 shell), `monitoring-display.mjs` (P24 fix).
- Documentation: `docs/architecture.md`, `client-review-checklist.md`, `data-model.md`, `implementation-spec.md`, `knowledge.md`, `local-review.md`, `monitoring.md`, `roadmap.md`, `user-guide.md`, `implementation-roadmap/traceability.md`.
- Instruction files (protected): `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_monitoring/context/AGENTS.md`, `src/smi_monitoring/promotion/AGENTS.md`. Each CLAUDE.md symlink is unchanged.
- Tests, added: `tests/s22_support.py`; `tests/test_s22_{alert_versions,commands,concurrency,docs,fixture,inheritance,lost_support,owners,parity,reads,retirement,rows}.py` (12 files, 123 test functions); `tests/client/investigation{-display,-form,-form-check,-parity,-screen}.test.mjs`, `tests/client/monitoring-missing-fields.test.mjs`, `tests/client/investigation-form-check.mjs`, `tests/client/investigation-harness.mjs`; `tests/fixtures/s22/` (`m2.json`, `make_legacy.py`, `MANIFEST.sha256`, `legacy-statuses.json`, 21 `legacy-*.html`).
- Tests, modified (existing; contract-table entries only): 16 files, listed below.

Not changed: `tools/check.py`, `conftest.py`, `pyproject.toml`, CI, the baselines, `tools/registry_literal_exceptions.toml` (contract line 629), the recent, alert and semantic AGENTS.md files, ADR 0021, ADR 0022, `docs/development.md`.

## Build order

As the ticket orders it: the owner changes, reads and commands with tests that the installed owner behaviour is unchanged (E48); the client reducer and its model checker before the screen; the screen, the display schema and the catalogs; one parity test for each retired page, then the retirement; the documents last.

## Per-AC evidence

| AC | Evidence (tests) |
|---|---|
| AC1 Alert and its investigations (IR1) | `test_s22_reads.py::test_ac1_the_alert_summary_and_its_rows`, `::test_e05_e49_the_rows_of_one_alert_only_and_no_write`, `::test_e155_equal_times_page_by_descending_id`; `test_s22_alert_versions.py` (E11, E12) |
| AC2 Investigate (IC1) | `test_s22_commands.py::test_ac2_e98_a_new_investigation_and_its_replay[volume\|controversy]`, `::test_e09_…`, `::test_e10_…`, `::test_e58_e59_…`, `::test_e125_…`; `test_s22_owners.py::test_save_page_and_record`; `test_s22_concurrency.py::test_e64_…`, `::test_e67_…` |
| AC3 One investigation (IR2) | `test_s22_reads.py::test_e94_ac3_literal_values_of_two_members`, `::test_e14_…`, `::test_e97_an_empty_kb_is_a_gap`, `::test_controversy_ir2_reads_its_one_window`; `test_s22_rows.py::test_e02_…`, `::test_e08_…` |
| AC4 Lost support, source-free history | `test_s22_owners.py::test_ac4_the_one_order_of_the_explanation_state`; `test_s22_reads.py::test_e135_e139_damage_and_loss`, `::test_e139_…`, `::test_e145_…`, `::test_e105_…`; `test_s22_lost_support.py::test_e56_…` (barrier, 4 variants), `::test_e106_…` (3 variants); `test_s22_alert_versions.py::test_e13_…` |
| AC5 Promotions of a window (IR3), one promotion (IR4) | `test_s22_reads.py::test_ac5_promotions_of_a_window_and_one_promotion`, `::test_e06_a_window_with_sixty_promotions`, `::test_e28_…` |
| AC6 Promote exact captures (IC2) | `test_s22_commands.py::test_ac6_e44_e45_promotion_states`, `::test_e60_e61_e62_…`, `::test_e130_e131_e132_e137_a_damaged_capture` (41 variants), `::test_e133_…`, `::test_e129_…`; `test_s22_owners.py::test_promote_with_disposition_page_and_record`; `test_s22_concurrency.py::test_e65_…` |
| AC7 Inherited denial in independent readers | `test_s22_inheritance.py::test_e99_e102_each_reader_denies_the_copies[withdrawal\|revoked\|retention\|policy_end]` (publication read, KB search, saved KB result, graph read, R13), `::test_e100_…`; `test_s22_rows.py::test_e99_…`, `::test_e101_…`, `::test_e104_…` |
| AC8 Requests, reasons, bounds, damaged values | `test_s22_reads.py::test_ac8_unknown_records_and_query_keys`, `::test_e41_the_closed_reason_list`, `::test_e15_…`–`::test_e33_…`; `test_s22_commands.py::test_e19_…`–`::test_e22_…`, `::test_e34_e127c_…`, `::test_e126_e127_…`; `test_s22_rows.py::test_e51_…` |
| AC9 One envelope for each governed read | `test_s22_reads.py::test_e153_…`, `::test_e123_…`, `::test_e124_…`, `::test_e55_each_state_has_all_keys`; `test_s22_rows.py::test_e57_…`; screen: `investigation-screen.test.mjs` "E73", "E74", "E147" |
| AC10 Views and selection kinds | `investigation-screen.test.mjs` "AC10, E116", "E115, AC10", "AC10: an IC1 receipt …", "AC10: a malformed ID …", "AC10: … one MR5 key …", "AC10: the KO alert view …", "E108, E144" |
| AC11 Command and selection reducer | `investigation-form.test.mjs` (20 tests, E76–E89, E150, E151, R2/F9, unknown events, `investigationEvent`); `investigation-screen.test.mjs` "E89", "E77", "E150" |
| AC12 Model checker | `investigation-form-check.test.mjs` (58 tests): default profile depth 8 exhausted (181,478 states, no violation), 55 named mutations each break the checker, every fixed order runs to its end |
| AC13 Text in English and Korean | `investigation-display.test.mjs` (7 tests: E43, E46, E47, E149, AC13 ×3); `investigation-screen.test.mjs` "E122", "E149", "E43"; `node tools/check_client.mjs` |
| AC14 Focus and keyboard | `investigation-screen.test.mjs` "E118, E119", "E120", "E121" |
| AC15 Retired pages and parity | `test_s22_retirement.py` (10 tests: E109–E113, E141–E144, E154); `investigation-parity.test.mjs` (13 tests: E91, E93, every P row); `test_s22_parity.py` (E93, P125 ×21, P82/P83/P114); `monitoring-missing-fields.test.mjs` (P24); `monitoring.test.mjs` "E114"; the 22 contract-table entries |
| AC16 Documents | `test_s22_docs.py` (9 tests: E35–E40, AC16, the M2 curl reads); `test_s20_docs.py::test_e46_…`; `tools/check_docs.py` |
| AC17 Human checklist and installed behaviour | `test_s22_docs.py::test_e39_…` (checklist "State: not run", 18 steps, each step names one existing Node test); `test_s22_owners.py::test_e48_…` ×2 and `::test_risk_flags_…`; the installed owner suites (`test_alert_investigations.py`, `test_monitoring_promotion.py` and the others below) |

## Existing-test edits, exact lines (`git diff -U0 1ca76ac7 HEAD`, hunks `-base +head`)

Each file is a contract-table entry: 22 entries (17 of S22-Q2, entry 18, entries 19 to 21 of S22-Q2c, entry 22 of S22-Q1). Only the route calls, the text source and the stated counts change. HTTP stays where the base used HTTP.

- `tests/client/monitoring.test.mjs` (E114): `-488 +488`, `-496,2 +496,16`. Title; exact `assert.equal` of the two new EN link texts replaces `/in English/`; a loop over both links: Ctrl-click keeps the browser default, plain click gives one history entry and the M2 panel in the same document with the focus on `[data-view-heading]`.
- `tests/test_alert_investigations.py`: `-93,0 +94`, `-96 +97,3`, `-103 +106,3`, `-105,0 +111`, `-107,3 +113,4`, `-111,9 +118,17`, `-121,3 +136,9`. The English alert form becomes IR1, IC1 and IR2 over HTTP; seven forged keys each give 400 and change no row; the exact resend gives `duplicate`; after the restart the shell holds no raw or escaped `cushion-<unsafe>`; IR2 facts (member count, `explanation_state`, `native_id`, times, `uncertainty`).
- `tests/test_decisions_commands.py`: `-415,0 +416,4` (`S22_ROUTES`, six pairs), `-431,2 +435,2` (`+ len(S22_ROUTES)` and `| S22_ROUTES`).
- `tests/test_graph_screen.py`: `-478,0 +479` (`STATIC_FILES` adds the three S22 modules).
- `tests/test_live_recent.py`: `-295,0 +296`, `-297 +298,4`. The window page becomes the shell check and the MR5 member texts; `dummy-secret` is absent.
- `tests/test_monitoring_promotion.py`: `-161,0 +162`, `-163 +164,3`, `-167 +170,4`, `-168,0 +175`, `-170,5 +177,6`, `-176,11 +184,21`, `-189,3 +207,9`, `-308,0 +333`, `-310 +335,2`, `-325,4 +351,4`. The window form becomes MR5, IR3, IC2 and IR4 over HTTP; forged keys, CSRF and Origin refusals change no row; `recorded` then `duplicate`; the unselected ID and its text are absent; after a restart without the operator flag, IC2 gives 503 `monitoring_operator_required`. The zero-call assertion stays.
- `tests/test_quantitative_alerts.py`: `-103,0 +104`, `-131,2 +132,7`, `-138,0 +145`, `-171 +178,7`. The alert page text becomes IR1 `alert.current_support == 'unavailable'` and MR5 member text; `'unavailable'` stays asserted on `/inbox`.
- `tests/test_recent_monitoring.py`: `-242,0 +243`, `-244 +245`, `-262 +263,4`. The shell has no `A cushion`; after the restart MR5 gives `source_retention_unavailable` and a null body.
- `tests/test_s19_live_semantic.py`: `-366 +366`, `-372,2 +372,4`. `semantic_views.detail` becomes MR8 over HTTP with `'collection_saturated' in limitations`.
- `tests/test_s20_docs.py`: `-75,4 +75,2`. The English-page table must equal `['/investigations', '/investigations/{id}', '/insights/{id}']`.
- `tests/test_s20_monitoring_limits.py` (entry 18): `-203 +203` (`== 16` becomes `== 22`).
- `tests/test_s20_recent_owner.py` (entry 19): `-9 +9`, `-15 +14,0`, `-17 +16`, `-326 +324,0`, `-328,0 +327,2`, `-331 +331,4`, `-348 +351,3`, `-358,2 +363,4`. `recent_views` becomes MR5 over HTTP; the damaged values give the unreadable marker at their field (Known limits, item 4).
- `tests/test_s20_retirement.py` (entries 20 and 21): `-1 +1`, `-2,0 +3,4`, `-11 +14,0`, `-12,0 +16`, `-69,5 +73,3`, `-90,4 +92,8`, `-98,0 +105`, `-100 +107,5`, `-105 +116,4`, `-110,2 +124,22`, `-116,4 +150,3`, `-121,2 +154,10`, `-127,2 +168,2`, `-133 +174,7`, `-142 +189,9`, `-152 +206,0`, `-153,0 +208,3`, `-155 +212`, `-157 +214`. Entry 21 (`-11`, `-152`…`-157`): the promotion of the digits row comes first; then `captured_at='infinity'`; then `pytest.raises(StateUnreadable)` with the exact type and an unchanged digest.
- `tests/test_s21_history_routes.py` (entry 22, S22-Q1): `-3,2 +2,0` (`import re` and its blank line go, because the `re.search` moves to the MR5 fact and ruff refuses an unused import), `-21 +19` (`== 16` becomes `== 22`), `-28 +26,3` (`'<form' in page` becomes `'<section data-monitoring ' in page`; a new MR5 read of the same window inside the `served` block asserts `read_status == 200 and read['data']['topic_key'] == 'cushion'`, in place of the `href="/monitoring/topics/cushion"` search).
- `tests/test_semantic_alerts.py`: `-279,0 +280`, `-329,4 +330,11`. The semantic alert page becomes the inbox, the shell and IR1 controversy `current_support 'unavailable'` with no `quality_concern`.
- `tests/test_task_reads_http.py`: `-485 +485` (`len(calls) == 9` becomes `== 10`), `-489 +489` (`'smi_review/investigation_reads.py'` joins the path set).

Two edits add owner calls that the base fixture did not make: `AlertInvestigations(recent).migrate()` in the quantitative and semantic tests, because IR1 reads `monitoring_alert_investigations`.

## Protected paths changed

- The four AGENTS.md files above (contract "Protected: the four `AGENTS.md` files").
- The 16 existing test files above.
- `src/smi_review/app.py`, `http.py`, `catalogs.mjs`, `monitoring.mjs`, `monitoring-display.mjs` (shared files): additive, except the AC15 removals in `app.py` and the P24 fix in `monitoring-display.mjs`.

## Record

`dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base 1ca76ac785fa34728de4768471ac0b3a241f5586 --label S22-r1` at `6b8a7760`: `check_record: CHECK_FAILED`, exit 1, at the guard, as the ticket expects. Diagnostics (92): 55 ASSERTION_CHANGE, 32 TEST_CHANGE, 4 PROTECTED_CHANGE (the four AGENTS.md files), 1 EXCEPTION_GUARD_CHANGE (`tests/test_s20_retirement.py`, entry 21). Every test line is in the 16 contract-table files. There is no SUPPRESSION_ADDED, BROAD_EXCEPT_ADDED or other kind. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/6b8a7760edae-1798220972559590000-ae65fabca8a64e159d6dc397786f7a0b.json`.

Earlier run at `4ddba2a6`: `CHECK_FAILED`, exit 1, at the guard: 53 ASSERTION_CHANGE, 30 TEST_CHANGE, 4 PROTECTED_CHANGE (the four AGENTS.md files), 1 EXCEPTION_GUARD_CHANGE (`tests/test_s20_retirement.py:155`, entry 21). Every test line was in the 15 contract-table files of that time. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4ddba2a6f303-1798212189559694000-890b962f07f74324b9bc0eac29588b79.json`. The first run before it gave 2 SUPPRESSION_ADDED (`pytest.skip` in the E154 test); 4ddba2a6 removed them.

## Static stages after the guard

The guard stops `check.py --static` and the recorder. The later stages ran one at a time at `6b8a7760`: `ruff check src tests tools` "All checks passed!"; `lint-imports --no-cache` "Contracts: 11 kept, 0 broken."; `tools/check_docs.py` "Documentation links, physical ERD coverage and instruction symlinks passed. Documentation freshness passed."; `node tools/check_client.mjs` "Client catalogs passed: 4367 keys in EN/KO; 1666 references checked."; the Node stage is below.

## Full suite

One full run at `4ddba2a6` (`dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked pytest -q --tb=short`, Python 3.13.9): **6 failed, 8723 passed, 51 errors in 6316.52 s (1:45:16)**, exit 1. After the run, `a56f373f` adds one Node test, `dd84f7f7` edits one existing Python test (entry 22) and `6b8a7760` changes `.scratch`. No product code changed after the run, so I did not make a second full run; the edited test file and the route-set tests ran alone at the head (below).

- **1 failure from S22:** `tests/test_s21_history_routes.py::test_e01_e76_the_application_serves_mr10_and_keeps_the_installed_pages` (`assert 22 == 16` at line 21; `'<form' in page` at line 28). This was question S22-r1-Q1. After the S22-Q1 edit (dd84f7f7) the file gives 2 passed.
- **Database drop:** the other 5 failures and all 51 errors have one cause. The log holds 53 tracebacks of `psycopg.OperationalError: connection failed: connection to server at "127.0.0.1", port 6543 failed: server closed the connection unexpectedly`, and the 503 answers came in the same window. The laptop lid closed during the run. The tests: `test_decisions_regeneration.py::test_b3_r15_…` (503), `test_decisions_reply_budget.py::test_every_s12_reply_fits_…`, `test_decisions_transport.py::test_e41_…`, `test_discovery_rows.py::test_e13_…` (503), `test_research_reads.py::test_e10_e12_…` (503); the errors are in `test_decisions_request_identity.py` (36), `test_discovery_rows.py` (7), `test_decisions_retirement.py` (5) and one each in `test_decisions_regeneration.py`, `test_decisions_reply_budget.py`, `test_decisions_transport.py`.
- Rerun 1, the 8 affected files in one run at `a56f373f`: 3 failed, 55 passed, 56 errors in 206.84 s. The errors were again the connection drop.
- Then each file alone, through the wrapper, at `a56f373f` and `6b8a7760` (the Python tree of these files is the same):
  - `tests/test_research_reads.py` 20 passed; `tests/test_decisions_transport.py` 2 passed; `tests/test_discovery_rows.py` 28 passed; `tests/test_decisions_request_identity.py` 36 passed; `tests/test_decisions_retirement.py` 5 passed. An earlier pass alone right after a drop had given connection errors for these files; after a pause each passed.
  - `tests/test_decisions_regeneration.py`: 11 passed, `test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts` failed (503, then a drop at teardown), in each of two runs.
  - `tests/test_decisions_reply_budget.py`: 6 passed, `test_every_s12_reply_fits_for_every_admitted_input` failed (a drop), in each of two runs.
  - **These two S12 tests fail the same way at the S22 base.** In a temporary worktree at `1ca76ac7` (removed after the run): 1 failed, 2 errors in 162 s, with the same 503 and drops. They write 10,000 SQL rows or replies of about 200 kB, and the connection drops come after them. S22 does not change the S12 routes or `reply.read` and `reply.command`.
  - The S22-Q1 file and the route-set tests at `6b8a7760`: `tests/test_s21_history_routes.py` 2 passed; `tests/test_s20_monitoring_limits.py` 12 passed; `tests/test_decisions_commands.py` 70 passed.
- The drops: port 6543 is the Docker container `social-marketing-intelligence-postgres-1` (up 4 days, healthy). Its log has no FATAL, PANIC or "too many clients" line in the drop windows, so the connections close before they reach PostgreSQL (the Docker port forwarder). The other writer's managed run used the same server at the same time. I did not restart Docker.
- The seven tests that fail only under Python 3.14 (`tests/test_graph_pages.py` ×2, `tests/test_task_status.py` ×4, `tests/test_role_worktrees_round3.py` ×1) did not fail here: the interpreter was Python 3.13.9.

## Node

`node --test` over every `tests/client/*.test.mjs`, sorted, as `check.py` runs it, at `6b8a7760` (Node v25.2.1): **973 tests, 973 pass, 0 fail, 0 cancelled, 0 skipped**, exit 0, in 2325.8 s. This includes the S22 files `investigation-form.test.mjs` (20), `investigation-form-check.test.mjs` (58), `investigation-display.test.mjs` (7), `investigation-screen.test.mjs` (27), `investigation-parity.test.mjs` (13), `monitoring-missing-fields.test.mjs` (2) and `monitoring.test.mjs` (E114).

## mypy

`uv run --locked mypy` on the 9 changed Python files under `src/` (`smi_knowledge/queries/store.py`, `smi_monitoring/alerts/store.py`, `context/store.py`, `promotion/store.py`, `recent/documents.py`, `semantic/store.py`, `smi_review/app.py`, `http.py`, `investigation_reads.py`): "Success: no issues found in 9 source files". No file under `tools/` changed. The edited test `tests/test_s21_history_routes.py`: "Success: no issues found in 1 source file".

## Coverage counts

- 17 ACs: each has tests (table above).
- 156 edge rows E01–E156: a script found each row ID in one or more test names or test bodies. E147 was the last gap; a56f373f adds its screen test.
- 125 parity rows P01–P125: each has an M2 place in `investigation-parity.test.mjs` (P125 in `test_s22_parity.py`).
- 22 contract-table entries (17 of S22-Q2, entry 18, entries 19 to 21 of S22-Q2c, entry 22 of S22-Q1): edited as listed above.

## Contract names (gate lesson 1)

A script read the backticked names of the contract and searched `src/`. Every placed name exists: the module `smi_review/investigation_reads.py`, `InvestigationReads`, `M2_REASONS` (17 codes), the owner functions, the catalog namespaces `investigation.*` and `promotion.*`, the `data-` prefixes and the request ID prefixes `m2:investigation:` and `m2:promotion:`. The names that do not occur are file and line references, `<code>` placeholders and the four removed modules.

## Lessons applied

- Gate lessons 1–10 of the ticket: 1 (contract names, above); 3 (capped lists set their `*_truncated` flags; a damaged value is the marker at its own key, E14, E26–E28); 4 (the E113 scan holds every file of the contract); 5 (each named text is rendered and screen-tested; `investigation-display.test.mjs` proves no S22 key is unused; an unknown code shows the unknown text, E43); 6 (one lock order; barrier tests E64–E67, E56); 7 (the reducer interface in the module header and the client AGENTS.md); 8 (tolerant per-key reads, E25–E33); 9 (`window_damaged` follows S22-D2); 10 (the P24 fix swept every leaf of the same kind, `monitoring-missing-fields.test.mjs`).
- `harness/playbook/implementor.jsonl`: IMPLEM-017 (map each row and AC clause to a test before handoff; this found E147), IMPLEM-020 (rows above each cap: E06 sixty promotions, E08 twenty-five matches, E15 fifty unknowns), IMPLEM-022 (expected values from literals and SQL reads of the stored row, never the read under test: E11, E94), IMPLEM-023 (one shared predicate `explanation_state` and `window_damaged` for every read of one state), IMPLEM-014 (each AGENTS.md and docs sentence of the changed behaviour in the same change set).
- `harness/edge-case-catalog.md`: C2 composition-order (caps and lease bounds, E123, E153), C3 hostile-input (path IDs, query keys, payloads, E18–E24), C6 behaviour-change (E48 and the installed owner suites), C8 fixture realism (`m2.json` recorded from the live routes and checked by E92).

## Known limits

1. **Entry 22 (S22-Q1).** `tests/test_s21_history_routes.py::test_e01_e76_…` was not in the first contract table and failed because of S22. The coordinator decided option A; the contract table now has entry 22. The removed `import re` is part of that edit (ruff refuses an unused import).
2. **E102 cannot be built as written.** No installed producer pins a promoted copy in a current-knowledge comparison: the copy has no stable account key, so `smi_knowledge/queries/selection.py` counts it as `unresolved_account_members`. The E99 test checks R13 before and after each change instead (200, no copy observation in any candidate).
3. **`_max_age(scope)` in `src/smi_knowledge/queries/store.py`.** Without it a wrong-form stored `query_scope` raises a TypeError in the owner, and E26 cannot show only the scope marker. It is the one change outside the listed owners. No document names it.
4. **Unreadable values in entries 19 and 20.** The old pages showed a 5000-digit integer and `infinity` as raw text. The M1 and M2 reads give the unreadable marker. The edited assertions check the marker at the exact field and the readable rest of the record. The reviewer must judge whether this is "not weaker".
5. **Name `alert_assessment`.** The contract asks for "one alert existence read each" and names no function. The reads return the assessment ID that `save` needs.
6. **`catalogs.mjs` `declaredOther`.** An optional flag of the shared `missing` kind (3 lines). Existing callers do not set it. E47 needs it for a declared field outside the vocabulary (`fee`).
7. **Parity map.** P62 and P94 cannot be reached on a legacy page (the base masks each member that is not current; a retained volume alert always has a baseline). The map lists them as unreachable with the reason, and each has an M2 place. The frame rows P82, P83 and P125 are added to pages F and X. P125 compares the frame without the reviewer name and the title.
8. **E147 and E73.** When the IR1 lease ends, the alert panel drops the topic wording and the support value. The MR8 evidence panel of the same view keeps its own lease (E73), so its support value can stay until that lease ends. The test asserts both facts.
9. **Clock-shift subset.** Only E11, E12 and E56 carry `clock_sensitive`. The other S22 tests mix the bound Python clock with PostgreSQL `now()`, so they run in the normal suite only.
10. **The recent AGENTS.md is unchanged**, as the contract says ("No `AGENTS.md` of the recent and alert owners changes"). `capture_readable` and `window_damaged` are described in the context and promotion AGENTS.md files and in `docs/monitoring.md`.
11. **The base record cannot be made again.** `tests/fixtures/s22/make_legacy.py` needs the four removed modules. The committed pages and `MANIFEST.sha256` are the record.
12. **Python 3.14.** Seven old tests fail only under Python 3.14. They are not S22. This run used Python 3.13.9.
13. Element stubs prove state and DOM contracts only. The human browser check (EN/KO, focus, IME) stays in the "not run" checklist section for S25/S35.
14. **Two S12 tests and the database drops.** `test_decisions_regeneration.py::test_b3_r15_…` and `test_decisions_reply_budget.py::test_every_s12_reply_fits_…` fail on this machine now, at the S22 base too (see Full suite). They are not S22.

## Gate fix 1 (S22-gf1, S22-gf1b; decisions S22-GF3 and S22-GF4)

Defect P-1 of the holdout gate (AC4, S22-G8): one KB member of the pinned result is revoked (readable) and the stored policy of another member is damaged (`true`, `9`×5000 or `{"a":1}`). IR2 gave `unreadable`, showed the marker for `knowledge` and stored no flag. Expected: `withheld`, and the owner stores the flag.

Cause: `KnowledgeQueries.read` and `KnowledgeQueries.statuses` read each member through `IngestedEvidence.read`, which calls `policy_from_json` and raises for a damaged policy. One damaged member made the whole call raise, so `_knowledge` gave `(DAMAGED, DAMAGED)`, `permitted` was DAMAGED and no member was checked for lost support.

Commits:
- `18c248aa` test: failing tests first (`tests/test_s22_gate_fix.py`, 9 tests: 6 failed, 3 controls passed at that head).
- `5b8b26f4` fix: the new method `KnowledgeQueries.member_support` and `AlertInvestigations._lost_member`; 5 more tests; the document lines.

Fix:
- `src/smi_knowledge/queries/store.py`: new method `member_support(result_id, actor, *, include_synthetic, connection)` only (no existing line changed, S22-GF4). It reads the pinned `(observation_id, derivation_id, interpretation_ids)` of each member (first member of each observation ID), then one `IngestedEvidence.validity` call (a policy that cannot be read gives `readable: false` for that member only; FOR SHARE locks as before) and one `KnowledgeQueries.validity` call for the pinned claims. Result per member: `readable`, `can_process`, `can_display`, `can_retain`, `current`, `claims_supported`. It reads no source or interpretation value.
- `src/smi_monitoring/context/store.py`: `record` keeps `knowledge` as the unreadable marker (E27, E139 unchanged). When `knowledge` is DAMAGED, `lost` also takes `_lost_member`: a readable member that is revoked, denied, superseded or has a claim that is not supported is lost support. A member with an unreadable policy is damaged only for itself. `_lost_member` runs in a savepoint; a failure of the check finds no lost support (the state stays damage), and the not-found and synthetic refusals keep their meaning.

Class check (every place that reads the pinned result as a whole for a damaged-versus-lost decision):
- `AlertInvestigations.record`: fixed (the one decision point).
- `AlertInvestigations.read`, `investigate` (the installed results through `_legacy`), IR2 `InvestigationReads.investigation`: take the state from `record`; fixed through it (tests for IR2 and `read`).
- IR1 `alert_investigations` / `AlertInvestigations.page`: shows the stored flag only; it shows `withheld` after IR2 or `read` stores it (tested).
- `InvestigationReads._knowledge_owners`: makes no damaged-versus-lost decision. When `knowledge` is DAMAGED the shown set is empty and it returns `{}`; no change.
- The alert path (`_alert_lost`, `window_damaged`): already per dependency; the recent-capture variant of E139 passes unchanged.
- IC1 (`save`): reads no KB member; IC2, IR3, IR4: read no KB result; no change.

Tests (`tests/test_s22_gate_fix.py`, 14):
- IR2 + IR1 row, three damaged values (3); installed `read`, three damaged values (3); control: the same damage beside a kept member gives `unreadable` and no flag (3).
- Each kind of lost support beside a damaged member policy: revoked, display denied, superseded derivation, withdrawn claim (4). These 4 fail with the context store of `18c248aa` and pass with the fix (measured).
- `member_support` checks each member alone, and `statuses` still raises for the same result (1).

Documents (new lines only in the knowledge files, S22-GF4): `src/smi_knowledge/queries/AGENTS.md` (one paragraph after the alert-investigation paragraph), `docs/knowledge.md` (one paragraph after the `statuses` paragraph); `src/smi_monitoring/context/AGENTS.md` (the composition list and the damaged-window rule) and `docs/monitoring.md` (the damage paragraph). `src/smi_monitoring/context/AGENTS.md` is a protected path (PROTECTED_CHANGE expected at the next recorder run).

Checks:
- pytest through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB` at `5b8b26f4`: `tests/test_s22_*.py` (13 files, the new one included), `tests/test_alert_investigations.py`, `tests/test_lock_coordination_isolation.py`, `tests/test_quantitative_alerts.py`, `tests/test_s19_live_volume.py`, `tests/test_s19_r1_proofs.py`, `tests/test_s20_enablement.py`, `tests/test_semantic_alerts.py` (the tests that name the context owner) and `tests/test_knowledge_queries.py`: 502 passed, 0 failed, 0 errors in 493.48 s.
- ruff on the 3 changed Python files: all passed. mypy on the same 3 files: no issues.
- `tools/check_docs.py`: links, ERD coverage, symlinks and freshness passed.
- No client file changed, so no Node run. No full-suite run and no recorder run (the sign-off prep ticket runs them).
- No existing test changed.
