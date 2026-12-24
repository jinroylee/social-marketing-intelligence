# S26-r1 implementation report (implementor2)

Ticket: S26-r1. Contract: `.scratch/pilot-roadmap/contracts/S26-contract.md` (22 ACs, E01–E161, P01–P60) and `reviews/S26-constraints.md` (S26-Q1..Q6, S26-G lines). Base: `7987374145f72e799e5345429368349ca5390016`. Branch: `integration/pilot-roadmap-b` (worktree `/Users/makinarocks/smi-b`). Not pushed.

## Commits (base..head, oldest first)

- `4b2ab5f0` chore(scratch): S26 implement ticket for the second writer
- `00e736f3` test(s26): record the base strict owner results over a producer-built ledger
- `201a1985` test(s26): tolerant owner views equal the strict reads and state their result items (failing)
- `df5665d5` feat(costs): one ledger computation for strict and tolerant reads, and the scope request claim
- `e87942f1` test(s26): read the blocked codes from ledger.allowance_figures (approved edit, :190)
- `429e3864` style(s26): lint fixes in the S26 ledger support and the tolerant read test
- `31f8a891` test(s26): SC1 scope selection, operator setting and SR1-SR4 reads (failing)
- `c2d8a67d` feat(spending): S1 reads SR1-SR4, scope selection SC1 and the spending operator setting
- `3e9b3f99` test(s26): damaged stored values through the S1 routes (failing for E34, E117)
- `88de0946` fix(costs): a damaged ceiling or reconciliation report is never shown as healthy
- `b1073ac5` test(s26): the cost.allowance agent tool (failing)
- `741af814` feat(tools): the read tool cost.allowance
- `a584646c` test(s26): ledger rules, statements, operator CLI, worst page, concurrency and competing workers
- `9098a9fc` fix(costs): keep the meter failure classification in the store (H3 R68)
- `b9e33e78` test(s26): scope form model checker, 25 mutations and journeys (failing)
- `cdbbba79` feat(client): the scope form reducer reduceSpending and offers
- `d4bf7220` test(s26): S1 screen, display schema, owner code sets and recorded values (failing)
- `c6688f29` feat(client): the S1 screen, its display schema and the spending catalog
- `5e4a8838` test(s26): legacy cost page fixtures from real owner rows and their manifest
- `7747ab8a` test(s26): parity P01-P60 of the retired cost pages, shell addresses and manifest (failing)
- `50f9e32f` feat(client): the fixed texts of the retired cost pages in the S1 screen
- `b9914530` feat(client): S1 money amounts show with the currency of their record
- `9bee157f` test(s26): the approved existing-test edits read SR1-SR4 in place of the cost pages
- `f8d10a85` feat(review): /costs, /costs/{id} and /tasks/{id}/costs serve the S1 shell; remove cost_views
- `e849f19c` test(s26): E150 focus after a rebuild; the competing reads use a thread pool
- `bca16ece` docs: S26 spending screen S1, scope selection, tolerant reads and ADR 0026
- `f2d24732` docs: S26 names that the freshness check reads; remove the stale MANIFEST allowance
- `700a64fd` test(s26): row tests for E60, E82-E85, E93, E109, E127, E128, E130, E140, E141, E152, E153
- `07664c24` docs(tests/client): restore AGENTS.md to the base text; the file is protected and not in the S26 change list

`4b2ab5f0` is the ticket commit of the coordinator (`.scratch` only). It is not part of the implementation.

## Files

90 files outside `.scratch` (42 added, 47 modified, 1 deleted).

- Added (42): `docs/adr/0026-operator-scope-selection-and-tolerant-spending-reads.md`, `src/smi_costs/ledger.py`, `src/smi_review/spending_reads.py`, `src/smi_review/spending_scopes.py`, `src/smi_review/static/client/spending-display.mjs`, `src/smi_review/static/client/spending-form.mjs`, `src/smi_review/static/client/spending.mjs`, `tests/client/spending-form-check.mjs`, `tests/client/spending-form.test.mjs`, `tests/client/spending-render.mjs`, `tests/client/spending-values.mjs`, `tests/client/spending.test.mjs`, `tests/fixtures/s26/MANIFEST.sha256`, `tests/fixtures/s26/base-owner-results.json`, `tests/fixtures/s26/legacy-detail-forecast.html`, `tests/fixtures/s26/legacy-detail-meter-failure.html`, `tests/fixtures/s26/legacy-detail-provider.html`, `tests/fixtures/s26/legacy-detail-reconciled.html`, `tests/fixtures/s26/legacy-detail-synthetic.html`, `tests/fixtures/s26/legacy-detail-task.html`, `tests/fixtures/s26/legacy-index-empty.html`, `tests/fixtures/s26/legacy-index-two.html`, `tests/fixtures/s26/legacy-statuses.json`, `tests/fixtures/s26/legacy-task-none.html`, `tests/fixtures/s26/legacy-task-truncated.html`, `tests/fixtures/s26/legacy-task-two.html`, `tests/fixtures/s26/legacy-task-unknown.html`, `tests/fixtures/s26/make_legacy.py`, `tests/s26_ledger.py`, `tests/s26_support.py`, `tests/test_s26_agent_tool.py`, `tests/test_s26_client_display.py`, `tests/test_s26_client_values.py`, `tests/test_s26_competing_workers.py`, `tests/test_s26_damage.py`, `tests/test_s26_docs.py`, `tests/test_s26_owner_unchanged.py`, `tests/test_s26_parity.py`, `tests/test_s26_reads.py`, `tests/test_s26_rules.py`, `tests/test_s26_scope_command.py`, `tests/test_s26_tolerant_reads.py`
- Modified: `docs/README.md`, `docs/architecture.md`, `docs/client-review-checklist.md`, `docs/costs.md`, `docs/data-model.md`, `docs/development.md`, `docs/evaluation.md`, `docs/local-review.md`, `docs/user-guide.md`, `implementation-roadmap/traceability.md`, `src/smi_costs/AGENTS.md`, `src/smi_costs/schema.sql`, `src/smi_costs/store.py`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/api/contracts.py`, `src/smi_review/app.py`, `src/smi_review/configuration/AGENTS.md`, `src/smi_review/configuration/composition.py`, `src/smi_review/configuration/entrypoints.py`, `src/smi_review/configuration/operator.py`, `src/smi_review/configuration/settings.py`, `src/smi_review/http.py`, `src/smi_review/server.py`, `src/smi_review/static/client/AGENTS.md`, `src/smi_review/static/client/catalogs.mjs`, `src/smi_review/static/client/entry.mjs`, `src/smi_review/tools/AGENTS.md`, `src/smi_review/tools/__init__.py`, `src/smi_review/views.py`, `tests/h3_registry_scan.py`, `tests/test_conversation_docs.py`, `tests/test_cost_admission.py`, `tests/test_cost_reconciliation.py`, `tests/test_costs.py`, `tests/test_criteria_interpretation.py`, `tests/test_decisions_commands.py`, `tests/test_discovery_display.py`, `tests/test_graph_pages.py`, `tests/test_graph_screen.py`, `tests/test_h3_registries_db.py`, `tests/test_s20_docs.py`, `tests/test_semantic_alerts.py`, `tests/test_task_lineage.py`, `tests/test_task_retirement.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml`
- Deleted: `src/smi_review/cost_views.py`

## Build order (as the ticket gives it)

1. Owner table and ledger: `smi_costs/ledger.py` (strict and tolerant decoders, the sentinel `UNREADABLE`, one arithmetic for strict and tolerant reads), `cost_scope_requests` in `smi_costs/schema.sql`, `configure_scope_request`/`scope_request`, the tolerant views (`00e736f3`, `201a1985`, `df5665d5`, `e87942f1`, `429e3864`).
2. Operator setting: `[review].spending_operator`, `--spending-operator` (`31f8a891`, `c2d8a67d`).
3. SR1–SR4 and SC1: `smi_review/spending_reads.py`, `smi_review/spending_scopes.py` (`31f8a891`, `c2d8a67d`, `3e9b3f99`, `88de0946`, `a584646c`, `9098a9fc`).
4. Agent tool `cost.allowance` (`b1073ac5`, `741af814`).
5. Client reducer and model checker (`b9e33e78`, `cdbbba79`).
6. Screen, display schema and catalogs (`d4bf7220`, `c6688f29`, `50f9e32f`, `b9914530`).
7. Legacy retirement after the parity tests: fixtures `5e4a8838`, parity (failing first) `7747ab8a`, approved existing-test edits `9bee157f`, retirement `f8d10a85`.
8. Docs and ADR 0026, last (`bca16ece`, `f2d24732`), then the row tests that the final row audit found unnamed (`700a64fd`).

Test-first: each feature commit follows a failing test commit (marked "(failing)").

## Per-AC evidence

| AC | Tests |
|---|---|
| AC1 Shell addresses | `test_s26_parity.py::test_ac1_e147_*`, `::test_e109_*`; `client/spending.test.mjs` AC1 tests |
| AC2 SR1 | `test_s26_reads.py` (SR1, E05, E11, E16, E21, E64, E138, E145) |
| AC3 SR2 | `test_s26_reads.py` (E06–E10, E17, E18, E40, E118, E134, E135, E137, E139, E146) |
| AC4 SR3 | `test_s26_reads.py` (E14, E105, E108, strict keys and statement) |
| AC5 SR4 | `test_s26_reads.py` (E13, E161, SR4 allowances) |
| AC6 Ledger and damage | `test_s26_tolerant_reads.py`, `test_s26_owner_unchanged.py` (E57, E62, E63 against `fixtures/s26/base-owner-results.json`), `test_s26_damage.py` (E28–E39, E116–E126, E156) |
| AC7 SC1 | `test_s26_scope_command.py` (E01–E04, E22–E27, E58, E66–E80, E94, E111–E115, E129, E131, E132, E155) |
| AC8 Operator setting | `test_s26_scope_command.py` (E25, E58, E112, E113) |
| AC9 No browser authority | `test_s26_scope_command.py` (forged keys, router refusals, E130 client side in `spending.test.mjs`), `test_s26_rules.py` |
| AC10 Reconciliation and recovery | `test_s26_rules.py`; `spending.test.mjs` E83 |
| AC11 Classifications | `test_s26_rules.py` |
| AC12 Allowance and statement | `test_s26_rules.py`, `test_s26_tolerant_reads.py`, `test_s26_damage.py` |
| AC13 Competing workers | `test_s26_competing_workers.py`; `test_s26_rules.py` concurrency |
| AC14 S1 screen | `spending.test.mjs` (E93, E147, E150) |
| AC15 Display schema and code texts | `test_s26_client_display.py` (owner sets, G17/E127, E128), `test_s26_damage.py::test_e60_e127_*`, `spending.test.mjs` (E98) |
| AC16 Command state model | `spending-form.test.mjs`, `spending.test.mjs` (R4, R5, R6, S26-G20, E130) |
| AC17 Model checker | `spending-form-check.mjs` + `spending-form.test.mjs` (25 mutations; default and deep profiles) |
| AC18 Freshness | `spending.test.mjs` (E82, E83, E84, E85, E140, E141, E159) |
| AC19 Agent tool | `test_s26_agent_tool.py` |
| AC20 Retirement and parity | `test_s26_parity.py` (P01–P60, E81, E147, E158 manifest) |
| AC21 Fixtures and stubs | `test_s26_client_values.py` + `client/spending-values.mjs` (recording from real rows), `fixtures/s26/make_legacy.py` |
| AC22 Documents | `test_s26_docs.py` (E152, E153); approved count edits; `tools/check_docs.py` passes |

Counts: 22 of 22 ACs have tests. 161 of 161 E rows are named by at least one test (audit: every `E<n>` of the contract table matched in the S26 test files and the edited existing tests). 60 of 60 parity items are checked (`test_e81_every_parity_item_has_a_check`).

## Existing-test edits (S26-Q5), exact lines (`git diff -U0 7987374 HEAD`)

- `tests/h3_registry_scan.py`: base 76 → head 76
- `tests/test_conversation_docs.py`: base 41 → head 41
- `tests/test_cost_admission.py`: base 137,0 → head 138; base 139 → head 140; base 174,3 → head 175,3
- `tests/test_cost_reconciliation.py`: base 194 → head 194,2; base 226,2 → head 227,4; base 229,7 → head 232,8
- `tests/test_costs.py`: base 214,0 → head 215; base 229 → head 230,2; base 231,12 → head 233,15; base 250,3 → head 255,6; base 319 → head 327,2; base 332 → head 341,2; base 334,5 → head 344,6
- `tests/test_criteria_interpretation.py`: base 502,3 → head 502,3
- `tests/test_decisions_commands.py`: base 414,0 → head 415,2; base 424,2 → head 426,2
- `tests/test_discovery_display.py`: base 190 → head 190
- `tests/test_graph_pages.py`: base 1268 → head 1268; base 1836 → head 1836
- `tests/test_graph_screen.py`: base 475,0 → head 476
- `tests/test_h3_registries_db.py`: base 8 → head 7,0; base 67 → head 66,2; base 86,3 → head 86,7
- `tests/test_s20_docs.py`: base 140 → head 140
- `tests/test_semantic_alerts.py`: base 321,2 → head 321,2
- `tests/test_task_lineage.py`: base 129,0 → head 130; base 175 → head 176; base 176,0 → head 178,3; base 181,2 → head 185; base 183,0 → head 187,4
- `tests/test_task_retirement.py`: base 94 → head 94; base 95,0 → head 96; base 105 → head 106,2; base 108,7 → head 110,9; base 117,0 → head 122; base 121 → head 126; base 123,3 → head 128,4

Lines outside the stated ranges, all inside a listed test or its file: local import lines (`test_costs.py:215`, `test_cost_reconciliation.py:194-195`, `test_cost_admission.py:138,140`, `test_task_lineage.py:130`, `test_task_retirement.py:96`), the docstring of the listed test (`test_task_retirement.py:94`), the `S26_ROUTES` constant of the listed E64 union (`test_decisions_commands.py:415-416`) and the removal of the unused `import html` (`test_h3_registries_db.py:8`, ruff F401 after the `cost_views` import left). No assertion of an owner fact was removed; each listed fact is asserted against SR1–SR4 and the rendered client text. `tests/test_discovery_display.py:190` reads `allowance_figures` in `ledger.py` (approved).

## Protected paths changed

- `src/smi_costs/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/configuration/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_review/tools/AGENTS.md` (contract §Instruction files; CLAUDE.md symlinks unchanged).
- `tools/registry_literal_exceptions.toml`: one entry, `spending-form.mjs` literal `conflict` (the reducer event and fact F5 of AC16, not an API code). Listed for sign-off as the contract requires.
- `tools/docs_freshness_allowlist.toml`: one entry removed (`docs/user-guide.md` name `MANIFEST`). Not in the contract list. Cause: the contract names `tests/fixtures/s26/make_legacy.py` and `MANIFEST.sha256`; `make_legacy.py` is in the non-test corpus of the freshness check (a `tests/*.py` file whose name does not start with `test_`), so `MANIFEST` is now a real token and the check fails with "Unused docs freshness allowlist entry". Removing the unused entry is the fix the check asks for. Needs owner sign-off.
- The 15 existing test files above (S26-Q5).

## Deviations from the contract text

1. `src/smi_review/spending_scopes.py` is a new module that the contract file list does not name. Reason: import contract I10 forbids `ReviewApp` to import a configuration parser, and SC1 and `configure-cost-scope --section` must share one path; the shared function lives here and `configuration.operator` calls it.
2. `ApiFault` has a new optional `data` (str→str) in `api/contracts.py`; `error_envelope` puts it in the envelope `data`. SC1 `cost_definition_changed` carries `current_digest` there, not in `error`, because `api.mjs` (not to change) refuses unknown `error` keys. `DETAIL_KEYS` is unchanged.
3. The allowance view has extension keys beyond the strict `allowance` read (statement and counts) as the S1 reads need them; the strict reads are unchanged (E57, E62, E63).
4. `store._operation_figures` passes `cost_codes.METER_FAILURE_REASONS` to `ledger.operation_figures` (keyword `meter_reasons`), so the H3 rule R68 count of the subset stays 1 (`9098a9fc`).
5. `tests/fixtures/s26/legacy-statuses.json` is an extra fixture: the base statuses of the trailing-slash, query and HEAD variants, recorded by `make_legacy.py` before the removal.
6. HEAD statuses are compared through `ReviewApp.handle` (405 at base and head). The real server answers 501 for HEAD at base and head alike; that layer did not change.
7. E33: a damaged `commitment_ids` value gives the unreadable marker and an empty resolved list; the unresolved count stays the marker, never zero.
8. E85: the S1 test proves that the S1 task view stays and that S1 sends no TR4 read; the removal of the support values on a withheld TR4 is the shared inspector behavior (tested in `tasks.test.mjs` E47 and `discovery.test.mjs` E113).
9. `tests/client/AGENTS.md` was edited and then restored (not in the contract list) in `07664c24`.

## Record

- Path: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/07664c2426a0-1798142721663312000-e909f547a6254102ae6959100ab37a32.json`
- Head `07664c2426a0118798680112fb7b456ab2aeac1a`, base `7987374145f72e799e5345429368349ca5390016`, label `S26-r1`.
- Result: `CHECK_FAILED`, exit code 1, `valid: true`, `source_unchanged: true`. The guard stops the run, so the later stages are `not_run`.
- Diagnostics: 43 ASSERTION_CHANGE, 19 TEST_CHANGE (the approved S26-Q5 lines above) and 8 PROTECTED_CHANGE (the paths below). There are no other diagnostics.
- The static check (`SMI_CHECK_BASE=7987374… tools/check.py --static`) gives the same 43/19/8 and nothing else.

## Full suite

One full run (serial, no `--parallel`), through the database wrapper. Python 3.13.9.

- Run at head `f2d24732`: 7781 passed, 6 failed, 109 errors in 6024.63 s, exit 1.
- Cause of all 6 failures and 109 errors (111 unique test ids): the test PostgreSQL connection dropped during the run. 114 tracebacks say `psycopg.OperationalError: connection failed: connection to server at "127.0.0.1", port 6543 failed: server closed the connection unexpectedly`. The remaining failure (`test_decisions_regeneration.py::test_b3_r15_*`) got a 503 in the same window. The failures come in groups in non-S26 files (test_research_*, test_review.py, test_lock_coordination_isolation.py and others). This agrees with the note in `tools/check.py` (decision H5-N1) that the Docker port forwarder drops connections.
- Focused rerun of exactly those 111 test ids, at head `700a64fd`, through the wrapper: 111 passed, 0 failed, 0 errors in 873.44 s, exit 0.
- All S26 test files at the final head: `tests/test_s26_damage.py`, `test_s26_client_display.py`, `test_s26_parity.py` and `test_s26_docs.py` give 113 passed. They were edited after the full run had collected them.
- I did not do a second full run. The ticket allows two, but the rerun answers the question at a lower cost.
- The seven tests that fail only on Python 3.14 (test_graph_pages.py x2, test_task_status.py x4, test_role_worktrees_round3.py x1) do not fail here, because this interpreter is 3.13.9. They are not S26.

## Node

Run as `tools/check.py` runs it, at head `07664c24`: `node tools/check_client.mjs`, then `node --test` on the sorted `tests/client/*.test.mjs`. Node v25.2.1.

- Client catalogs: pass, 3710 keys in EN/KO, 1397 references checked.
- `node --test`: 700 tests, 700 pass, 0 fail, 0 cancelled, 0 skipped, in 2443.7 s, exit 0. An earlier run at `f2d24732` gave 694 of 694. The 6 more tests are the new `spending.test.mjs` rows E82, E83, E84, E85, E93 and E130.

## mypy

`types` stage (mypy 2.4.1 on the changed Python files): 14 files, "Success: no issues found". Lint (ruff) passes; import-linter: 11 contracts kept, 0 broken; `tools/check_docs.py`: links, ERD, symlinks and freshness pass.

## Model checker seconds

- Default profile (depth 8): states 4,748, transitions 18,556, exhausted, 0.201 s (wall 0.23 s).
- Deep profile (`--deep`, depth 12): states 844,883, transitions 2,654,296, exhausted, 39.73 s (wall 39.80 s). The state counts equal the earlier measurement (37.9 s), so the time measures the same search.

## Known limits

- HEAD at the real server is 501 at base and head (see deviation 6).
- E85 inspector part is covered by the shared inspector tests, not by a combined S1 + inspector test.
- The browser, layout, CJK and screen-reader checks stay with the human checklist (`docs/client-review-checklist.md`, "S26 spending (S1)").
- S21 E105 and S22 state 97 installed tables; S26 states 98 (G43). The ticket that merges second updates the count text and reruns the docs tests.
- `test_semantic_alerts.py:321-322` is also edited by S22; the ticket that merges second keeps both changes.
