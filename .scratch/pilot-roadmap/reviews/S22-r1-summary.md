# S22 round 1 summary

Base `1ca76ac785fa34728de4768471ac0b3a241f5586`. Code head `dd84f7f7`; branch head `6b8a7760` on integration/pilot-roadmap-b. The branch holds S22 only (decision S22-D5: no merge with coord).

## Files

Product code:
- `src/smi_review/investigation_reads.py` (new): `InvestigationReads` with IR1–IR4, IC1 and IC2, their parsers, `M2_REASONS` (17 codes), `m2_fault` and one `compose_governed` call. Owner request IDs `m2:investigation:<uuid>` and `m2:promotion:<uuid>`.
- `src/smi_monitoring/recent/documents.py`: `capture_readable` and `window_damaged` (the damaged-window rule S22-D2).
- `src/smi_monitoring/alerts/store.py`, `src/smi_monitoring/semantic/store.py`: `alert_assessment`.
- `src/smi_monitoring/context/store.py`: `explanation_state`, `AlertInvestigations.alert`, `save`, `page`, `record`; `investigate` and `read` are built on them.
- `src/smi_monitoring/promotion/store.py`: `promote_with_disposition`, `page`, `record`; `promote` is built on them.
- `src/smi_knowledge/queries/store.py`: `_max_age(scope)`.
- `src/smi_review/app.py`: the six M2 routes; one alternative added to `MONITORING_ADDRESS`; the five English monitoring page routes, the two form handlers, their error re-renders and imports removed. `src/smi_review/http.py`: three bundled modules.
- `src/smi_review/static/client/`: new `investigation.mjs`, `investigation-form.mjs` and `investigation-display.mjs`; changed `catalogs.mjs` (241 EN and 241 KO keys, two link texts, the optional `declaredOther` flag of the `missing` kind), `monitoring.mjs` and `monitoring-display.mjs` (an empty list with a none text shows that text).
- Removed: `src/smi_review/context_views.py`, `recent_views.py`, `alert_views.py`, `semantic_views.py`.

Documentation:
- `docs/`: `architecture.md`, `client-review-checklist.md` (new section "S22 investigation and promotion (M2)", state not run, 18 steps), `data-model.md`, `implementation-spec.md`, `knowledge.md`, `local-review.md` (new section "Alert investigation and promotion (M2)"), `monitoring.md`, `roadmap.md`, `user-guide.md`.
- `implementation-roadmap/traceability.md`.
- Four `AGENTS.md` files (protected): `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_monitoring/context/`, `src/smi_monitoring/promotion/`.

Tests:
- New: `tests/test_s22_*.py` (12 files), `tests/s22_support.py`, `tests/client/investigation*` (5 test files, the checker and the harness), `tests/client/monitoring-missing-fields.test.mjs`, `tests/fixtures/s22/` (`m2.json`, 21 legacy pages, `legacy-statuses.json`, `MANIFEST.sha256`, `make_legacy.py`).
- Changed (22 contract-table entries in 16 files): `tests/client/monitoring.test.mjs`, `tests/test_alert_investigations.py`, `tests/test_decisions_commands.py`, `tests/test_graph_screen.py`, `tests/test_live_recent.py`, `tests/test_monitoring_promotion.py`, `tests/test_quantitative_alerts.py`, `tests/test_recent_monitoring.py`, `tests/test_s19_live_semantic.py`, `tests/test_s20_docs.py`, `tests/test_s20_monitoring_limits.py`, `tests/test_s20_recent_owner.py`, `tests/test_s20_retirement.py`, `tests/test_s21_history_routes.py`, `tests/test_semantic_alerts.py`, `tests/test_task_reads_http.py`. `implementor/S22-r1-report.md` gives the exact lines.

## Behaviour

- **Reads.** IR1 `GET /monitoring/alerts/{method}/{alert_id}/investigations`: the alert summary and a page of its investigations. IR2 `GET /monitoring/alert-investigations/{id}`: one investigation with its members, explanation, gaps and uncertainty. IR3 `GET /monitoring/windows/{id}/promotions`: a page of the promotions of a window. IR4 `GET /monitoring/promotions/{id}`: one promotion and its items. IR1 and IR3 are source-free with governed fields; IR2 is governed; IR4 is source-free.
- **Commands.** IC1 `POST /monitoring/alerts/{method}/{alert_id}/investigations` saves an investigation with existing knowledge. IC2 `POST /monitoring/windows/{id}/promotions` promotes 1 to 20 exact captures. An exact replay returns the saved result; a changed request with the same request ID is a conflict.
- **Damaged window.** A damaged window, capture or policy refuses new work with 409 `monitoring_state_unreadable`. An exact replay still answers. A damaged stored value shows as the unreadable marker at its own key.
- **Explanation state.** One order: lost support or a withheld source gives `withheld`, then damage gives `unreadable`, else `shown`.
- **Screen M2.** The window view (MR5 members with selection), the alert view (alert summary, MR8 evidence, the investigate form, IR1 rows), the investigation view and the promotion view, in the monitoring shell, in EN and KO. A model checker examines the command and selection reducer (depth 8, 55 mutations).
- **Retired.** The English pages of windows, volume alerts, semantic alerts, investigations and promotions. Their addresses serve the monitoring shell. The three form routes answer 404 and write no row. Parity commit `dace4ce4` comes before removal commit `6cea7b6c`.

## Checks at the branch head

- Recorder (label S22-r1, base 1ca76ac7) at `6b8a7760`: `CHECK_FAILED`, exit 1, at the guard. 55 ASSERTION_CHANGE, 32 TEST_CHANGE, 4 PROTECTED_CHANGE, 1 EXCEPTION_GUARD_CHANGE. Record `harness/check-records/6b8a7760edae-1798220972559590000-ae65fabca8a64e159d6dc397786f7a0b.json`.
- Static stages after the guard: ruff, lint-imports (11 kept, 0 broken), `tools/check_docs.py` and `tools/check_client.mjs` (4367 keys) pass. mypy on the 9 changed `src/` files and the edited test: no issues.
- Full pytest (one run, at `4ddba2a6`, Python 3.13.9): 6 failed, 8723 passed, 51 errors in 6316.52 s. One failure was the S22-Q1 test (2 passed after dd84f7f7). The other failures and the errors were database connection drops (port 6543).
- Files of the drops, each run alone: 5 files pass in full. `test_b3_r15_…` and `test_every_s12_reply_fits_…` fail; they fail the same way at the base 1ca76ac7.
- Node: 973 tests, 973 pass, 0 fail, 0 skipped, at `6b8a7760`.
- Coverage: 17 of 17 ACs, 156 of 156 edge rows and 125 of 125 parity rows have a test.

## Gate fix 1

- **Change.** When the KB result of an investigation cannot be read because the stored policy of one member is damaged, each other member is now checked alone. A readable member that is revoked, denied, superseded or has a claim that is not supported gives `withheld`, and the flag is stored. A member with a damaged policy is damaged only for itself. With damage alone the state stays `unreadable` and no flag is stored. `knowledge` stays the unreadable marker.
- **Files.** `src/smi_knowledge/queries/store.py` (new method `KnowledgeQueries.member_support`), `src/smi_monitoring/context/store.py` (`record` and `_lost_member`), `src/smi_knowledge/queries/AGENTS.md`, `docs/knowledge.md`, `src/smi_monitoring/context/AGENTS.md`, `docs/monitoring.md`, new test file `tests/test_s22_gate_fix.py` (14 tests).
- **Commits.** `18c248aa` (failing tests), `5b8b26f4` (fix).
- **Checks.** 502 passed, 0 failed (S22 tests, the tests that name the context owner, knowledge query tests). ruff, mypy and `tools/check_docs.py` pass.
