# S24-r1 summary

Base `b552ca933045fb33e94901b95754d109acc3104d`. Code head `b34af4d7b002`. Branch `integration/pilot-roadmap-b`. 32 commits; 101 files, 15039 insertions, 411 deletions.

## Modules

- New package `src/smi_monitoring/semantic/shift/`: `__init__.py`, `codes.py`, `method.py`, `validator.py`, `store.py`, `schema.sql`, and the pair `AGENTS.md` and `CLAUDE.md` (relative symlink).
- `SemanticShift` (`shift/store.py`) has the public members `migrate`, `model_ready` (property), `accepts_assessment`, `assess`, `assess_with_disposition`, `assessment`, `newest_for_windows`, `points`, `page`, `alert_assessment`, `read_alert` and `notifications`. The module function `store.message` gives the AC9 sentence.
- `shift/method.py` has `SemanticShiftDefinition`, `DEFINITION_BOUNDS`, `method_document`, `model_input`, `request_document`, `output_document`, `summary`, `change`, `language_comparable`, `evaluate`, `stored_definition`, `shift_damaged`, `eligibility`, `member_ids`, `input_digest` and `window_inputs`. `shift/validator.py` has `validate_coding` and `check_members`.
- `semantic/method.py` has the new public function `window_limitations`; `eligible` calls it. `semantic/store.py` has the new public functions `model_refusal` and `refusal_status`; `SemanticAlerts` calls them. `semantic/codes.py` has `SHIFT_METHOD_VERSION` and `SHIFT_LIVE_PAGE_VERSION`.
- `src/smi_monitoring/store.py`: the monitoring migration calls `SemanticShift(...).migrate()`.
- `src/smi_monitoring/context/store.py` and `schema.sql`: the alert kind `semantic_shift`; `shift_damaged` for this kind; the CHECK replacement runs in one idempotent `DO` block; `migrate()` calls the shift migration.
- `src/smi_review/configuration/settings.py` and `composition.py`: the optional table `[monitoring.semantic_shift]` with four integer keys; `PilotConfig.semantic_shift_definition`; the key enters the effective configuration and the digest only when the table is present.
- `src/smi_review/app.py`: `ReviewApp` builds `SemanticShift` with the definition, the clock, `PRODUCT_METHOD_VERSION` and the model route, transport and credential of the controversy owner; registers the history series `coded_negative_share` (unit `percent`) only with a definition; adds the shift notifications to the inbox; adds the shell addresses.
- `src/smi_review/monitoring_reads.py`: `METHODS['semantic_shift']`; the field `Method.claim`; `methods.semantic_shift` in MR1 and MR2; the action `assess_semantic_shift` (last); MC8; `M1_REASONS` gains `semantic_shift_definition_unconfigured` (55 codes).
- `src/smi_review/investigation_reads.py`: `METHODS` and `KIND_METHODS` gain `semantic_shift`. `M2_REASONS` stays at 17.
- `src/smi_review/inbox_views.py`: the label `Semantic shift X alert`.

## Routes

- New command MC8 `POST /api/v1/monitoring/assessments/semantic_shift` (M1 routes: 17).
- MR7 accepts `method=semantic_shift`. MR8 serves `GET /api/v1/monitoring/assessments/semantic_shift/{assessment_id}`. MR10 serves the series `coded_negative_share`.
- New shell addresses: `GET /monitoring/semantic-shift-assessments`, `GET /monitoring/semantic-shift-assessments/{id}`, `GET /monitoring/semantic-shift-alerts/{id}` (`/monitoring` patterns: 24).
- IR1, IR2 and IC1 accept the alert kind `semantic_shift`. The inbox link is `/monitoring/semantic-shift-alerts/<alert_id>`.

## Tables

- New: `monitoring_semantic_shift_assessments`, `monitoring_semantic_shift_requests`, `monitoring_semantic_shift_alerts` (installed tables: 107).
- Changed: the alert kind CHECK of the context owner table accepts `semantic_shift`.

## Client views

- `monitoring-form.mjs`: the command `assessSemanticShift`. `investigation-form.mjs`: the key grammar accepts `alert:semantic_shift:<UUID>`.
- `monitoring.mjs`: the topic panel `semantic-shift` (with no definition: the configuration text only, no control); the list view, the detail view and the alert view of the method; the history chart offers `coded_negative_share`; `readAddress` gives the not-found topic view for an unknown kind with an ID.
- `monitoring-display.mjs`: eight new code maps, `SHIFT_DEFINITION_TEXT` and the display schema `semantic_shift`.
- `catalogs.mjs`: 117 new keys in EN and in KO; six values changed (five semantic reason texts and `monitoring.historyDefinition.coded_negative_share`).
- `investigation.mjs`: `ALERT_KINDS` and `ALERT_PATHS` gain one entry each, plus one comment line. `monitoring-history-view.mjs`: `ASSESSED` gains one entry.

## Documents

- New: `docs/adr/0029-jointly-coded-semantic-shift.md`.
- Changed: `GLOSSARY.md`, `docs/README.md`, ADR 0004, ADR 0020, `docs/architecture.md`, `docs/client-review-checklist.md`, `docs/costs.md`, `docs/data-model.md`, `docs/development.md`, `docs/evaluation.md`, `docs/functional-requirements.md`, `docs/local-review.md`, `docs/monitoring.md` (new section "Provisional semantic shift with a baseline"), `docs/roadmap.md`, `docs/source-integrations.md`, `docs/user-guide.md`.
- Changed roadmap files: decision 002, `plan_source.json`, `gap-analysis.md.tmpl`, `gap-analysis.md`, `traceability.json`, `traceability.md`.
- Changed AGENTS files: `src/smi_monitoring/AGENTS.md`, `context/AGENTS.md`, `history/AGENTS.md`, `semantic/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`.
- Scratch: `.scratch/pilot-roadmap/implementor/S24-record.py`, `.scratch/pilot-roadmap/implementor/S24-record-base.json`.

## Tests

- New Python files: `tests/s24_support.py` and fourteen `tests/test_s24_*.py` files (`app`, `client_values`, `configuration`, `coverage`, `docs`, `eligibility`, `execution`, `investigations`, `m1_routes`, `method`, `reads`, `results`, `runtime`, `validator`).
- New Node files: `tests/client/monitoring-shift.test.mjs`, `tests/client/monitoring-shift-values.mjs`, `tests/client/investigation-form-shift.test.mjs`.

## Existing-test edits by entry

25 files that exist at the base. The report lists each hunk with its lines.

- T1: `tests/test_s20_monitoring_routes.py` route list. T2: `M1_REASONS` 54 → 55 in `test_s20_monitoring_routes.py`, `test_s20_docs.py`, `test_s21_docs.py`, `test_s21_history_read.py`, `test_s20_client_display.py`. T3: `/monitoring` patterns 23 → 24 in `test_s21_history_routes.py`, `test_s20_monitoring_limits.py`.
- T4: `test_s20_client_display.py` owner and statement sets. T5: `test_s20_docs.py` MC8 and two addresses. T6: no edit. T7: `tests/s20_support.py` keyword `semantic_shift`. T8: `test_s21_client_display.py` versions 3 → 4. T9: `test_graph_pages.py:1836` 104 → 107. T10: `test_s22_docs.py` M2 addresses.
- T11: `test_s20_client_values.py` and `tests/client/monitoring-values.mjs` recordings. T12: `tests/client/monitoring-form-check.mjs`, `monitoring-form.test.mjs`. T13: `tests/client/investigation-form-check.mjs`, `investigation-form.test.mjs`.
- T14: 104 → 107 tables in `test_conversation_docs.py`, `test_graph_pages.py:1268`, `test_s20_docs.py`, `test_s21_docs.py`, `test_s22_docs.py`. T15: `test_s20_docs.py` routes 16 → 17. T16: `test_s20_monitoring_limits.py` `[6, 19, 19, 10]`. T17: `test_s19_regression_docs.py` heading list.
- T18: `test_s20_monitoring_reads.py` `methods` object. T19: `test_s23_m1_routes.py` methods list. T20: `tests/client/monitoring.test.mjs:62` panel list. T21: `test_s22_docs.py` `semantic/AGENTS.md` compare. T22: `test_s22_docs.py` development insertion compare.
- S24-D3: `test_s19_regression_docs.py` `method_version` count 3 → 4; count pins in `test_s23_engagement_docs.py` and `test_s27_docs.py`; the S12 route set of `test_decisions_commands.py` gains MC8.

## Protected paths

`src/smi_monitoring/AGENTS.md`, `src/smi_monitoring/context/AGENTS.md`, `src/smi_monitoring/history/AGENTS.md`, `src/smi_monitoring/semantic/AGENTS.md`, `src/smi_monitoring/semantic/shift/AGENTS.md`, `src/smi_monitoring/semantic/shift/CLAUDE.md`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`.

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/b34af4d7b002-1798393383924830000-7fb7137e7ab74ef2ac3b924d1dbc8300.json` (head `b34af4d7`), exit code 1, 8 `PROTECTED_CHANGE`, 53 `TEST_CHANGE`, 29 `ASSERTION_CHANGE`.

## Full suite and Node stage

Full suite at `abee71cc`: 5 failed, 10,651 passed. `test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` failed (94 routes, sum 93); `b34af4d7` changes its route set; the file alone: 70 passed. Four `depth10000` tests in `test_source_selection_gatefix2.py` (3) and `test_source_selection_tasks.py` (1) failed alone and also fail at `b552ca93` with the same error.

Node stage (`node --test` on every `tests/client/*.test.mjs`, as `tools/check.py` runs it; Node v25.2.1; at `b34af4d7`): 1046 tests, 1046 pass, 0 fail, 0 cancelled, 0 skipped; 2,200.5 s. Exit 0.
