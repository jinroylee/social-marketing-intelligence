# S12-parity report

Dispatch: S12-parity. Base for the record: `5460afeec3b5c26901d48767cdc8d208e706d04f`. Binding rules: S12-Q11 (only the route calls change; the owner assertions stay), AC15 (retirement only after parity), and S12-P1, S12-P2 and S12-P3 (`reviews/S12-constraints.md`, identical in the tree).

Result codes: (a) restored, an assertion of the same strength on the new route or screen, over loopback HTTP where the base used HTTP; (b) parity gap, the product lost the behaviour, fixed in Part B with a failing regression test first; (c) not applicable, a contract clause or a decision removed the behaviour.

## Part B: product changes

- R18 `GET /api/v1/brief-options` (S12-P1): the configured `default_catalog_id`, else the first catalog, else null; at most 50 catalog IDs, with `catalog_count` and `catalogs_truncated`. The new-brief screen selects the default, offers the other catalogs, and shows the setup guidance when no catalog exists. (`src/smi_review/decisions/history.py`, `src/smi_review/decisions/__init__.py`, `src/smi_review/app.py`, `src/smi_review/static/client/decision-briefs.mjs`)
- R19 `GET /api/v1/campaigns/{id}/comparisons` (S12-P2, S12-P3): the comparison pages (newest first, `limit` 1 to 50, default 20, cursor reason `invalid_comparison_cursor`) and the 20 newest ranking assessments with status, reason, configuration, cost link and saved result, the count and the `truncated` flag. The campaign screen lists both. (`src/smi_campaigns/reads.py` `comparison_page`, `history.py`, `faults.py`, `decision-briefs.mjs`)
- R9 `interpretation_route`: the current model route state. `reply.brief_fits` measures it at its longest. (`history.py`, `reply.py`)
- R12 `configuration`, `operation_id` and `usage`. (`reads.py` `read_interpretation_view`, `history.py`)
- R14 `disposition.task`: the task execution state, outcome and reason. (`governed.py`, `decision-results.mjs`)
- Client only: the inspector caption note `translation pending`, and the workspace campaign detail link to the interpretation screen of the newest brief with the `campaigns.openPage` label. (`workspace.mjs`, `catalogs.mjs`)
- Every new read registers through `reply.read` with a `ReplyShape`; every new list has a cap and a count.
- Failing regression commits: `f30cc1a` (Python: brief options, campaign comparisons and model fields) and `3b7a730` (client screens).

## Part A: one line for each item

Item numbers follow "Test file changes" in `S12-signoff-prep-report.md`.

### Empty checks (2)

1. `test_review.py::test_http_rejections_offer_trusted_recovery_navigation`, "nothing saved": (a). The same header matrix is now also sent to R1 `POST /api/v1/campaigns`, the route of the retired brief form, over HTTP: the base status of each case, no rejected value echoed, `list_campaigns == []` after R1, and `/?view=new-brief` still opens.
2. `test_review.py::test_confirmation_requires_reviewer_acknowledgement_and_current_brief`, the acknowledgement check on a shortlist that does not exist: (a). R6 now targets a real saved revision over HTTP: 400 `human_review_acknowledgement_required`.

### Removed facts (14)

3. `invalid_selection_order`: (a). R6 orders by list position, so the only invalid order names one account two times; R6 over HTTP gives 400 `duplicate_selected_account` (`test_shortlist_curation.py`).
4. Translation pending: (b). The inspector shows the note (client test `inspector: a caption has the translation-pending note…`, `workspace.test.mjs`).
5. Original-source link: (a). `test_review.py` reads the S10 evidence read `/api/v1/evidence/candidates/{id}` over HTTP; each caption has a validated `Open original source` link (`source_link`).
6. "Recommend and save automatically": (a). R9 `allowed_actions` includes `recommend` over HTTP (`test_recommendations.py`).
7. "Compare current knowledge": (a). R9 `allowed_actions` includes `prepare_comparison` over HTTP (`test_current_comparisons.py`).
8. Support-manifest text: (a). R13 `coverage.retrieval` has the scope digest, the scan bound and the scanned publications, beside the exact candidate observation IDs (`test_current_comparisons.py`).
9. Recovered `expected_shortlist_version`: (a). R16 `body.expected_shortlist_version == 1` and `expected_brief_version == 1` (`test_campaign_regeneration.py`).
10. Publication reference not shown on the offer: (a). The R15 JSON holds no `/knowledge/publications/` reference and no publication ID (`test_campaign_regeneration.py`).
11. `startswith('/shortlists/')`: (a). R14 of the R8 receipt successor gives 200 with the same shortlist ID (`test_campaign_regeneration.py`).
12. "Reload current context": (a). Client test `s12-parity offer view: a 409 keeps the request ID; reload…` (`decisions.test.mjs`): the reload button reads R15 again and the next R8 is a new request with the current heads.
13. Campaign detail entry link and its label: (b). The detail links to `/?view=interpretation&campaign=<id>&brief=<newest>` with `campaigns.openPage` (`workspace.test.mjs`, client test `detail links to the campaign page…`).
14. New-campaign default catalog: (b). R18 over HTTP gives `default_catalog_id == 'new-default-catalog'` on the composed pilot server (`test_pilot_configuration.py`); `start()` in `test_review.py` checks the default over HTTP; client tests `s12-p1 new brief…`.
15. Draft 303 of `test_browser_forms_…` (`test_review.py`): (c). AC15 "Dropped on purpose: the draft save action of the legacy curation form"; no route saves a draft.
16. Draft 303 of `test_http_successor_form…` (`test_shortlist_curation.py`): (c). AC15, as item 15. The successor save itself is now also sent over HTTP (item 20).
17. Retry 303 of `test_withdrawn_support…` (`test_shortlist_curation.py`): (a). The refused save and its retry with the same request ID go over HTTP R6; each is 400 `selection_reason_or_support_unavailable`, neither echoes the reason, and no revision is added.

### Moved from HTTP to a store or in-process call (6)

18. Concurrent retry and save (`test_review.py`): (a). Two concurrent R6 calls with one request ID over HTTP: one `confirmed`, one `duplicate`, one shortlist; the stale R6 gives 409 `shortlist_version_conflict` with the heads.
19. Brief conflict 409 (`test_review.py`): (a). R6 over HTTP after R2 gives 409 `brief_version_conflict`; `shortlist_version` stays 1.
20. Successor retry (`test_shortlist_curation.py`): (a). R6 saves only confirmed revisions (AC15), and the accounts of this fixture have no relevance support, so the owner refuses their confirmation. The idempotent successor retry is asserted over HTTP in `test_review.py::test_http_retry_and_stale_save…`: one successor of a saved revision sent two times with one request ID gives `confirmed`, then `duplicate`, one ID, and R14 `source_shortlist_id` equal to the source. The store replay in `test_shortlist_curation.py` stays.
21. Model provenance on the offer (`test_campaign_regeneration.py`): (b). R12 `configuration` over HTTP: `model_version` and `method_version` equal the saved values.
22. Model name and route-unavailable state (`test_criteria_interpretation.py`): (b). R12 `configuration.model` over HTTP, before and after restart; R9 `interpretation_route` `{status: unavailable, reason: model_route_unavailable}` after restart.
23. Monitoring setup save (`test_monitoring_planning.py`): (a). Setup confirms through HTTP R6 (`confirm_over_http`) in both planning tests.

### Other weaker lines

24. `test_review.py` start `GET /campaigns/new` 200: (a). `GET /?view=new-brief` 200 over HTTP.
25. `test_review.py::test_structured_profile…` `original_input` form field: (a). The new-brief screen over HTTP has `[data-input="original_input"]` (Node HTTP screen harness).
26. `test_review.py::test_missing_setup…` "Offline sample setup": (b). R18 over HTTP gives `catalogs == []` and a null default; the new-brief screen over HTTP shows the setup guidance and no form.
27. `test_review.py` 3 escaping checks: (a). Client test `ac13 screens build text nodes only…`; the JSON reads return the raw text.
28. `test_review.py` 4 re-rendered-form checks: (a). Client tests `e60` (KO/EN switch and 409 keep the draft) and the brief-bounds keep-input test.
29. `test_shortlist_curation.py` forged keys only in `payload`: (a). Each forged key is also sent beside the four envelope keys: 400 `invalid_request`.
30. `test_shortlist_curation.py` escaping and 5 re-rendered-form checks: (a). The same client tests as items 27 and 28.
31. `test_campaign_regeneration.py::test_stale_http_action…` request ID always new: (a). Client test of item 12: the request ID stays after a 409 and changes only after the reload. The three regeneration tests that used loopback at the base use loopback HTTP again.
32. `test_campaign_regeneration.py` `/inbox` link check on a page that is not retired: (a). The link check stays; AC13 names the offer screen URL.
33. `test_campaign_regeneration.py` escaping and 2 re-rendered-form checks: (a). Items 27, 28 and 31.
34. `test_current_comparisons.py` "seed-only": (a). R13 `discovery_seed_count == 1`, and R10 of the R13 brief names the `seed-only` known account over HTTP.
35. `test_current_comparisons.py` "not_assessed": (a). R13 `result_statement.time_window.max_age_seconds is None` (freshness with no threshold) and `source_as_of_unknown` on the candidate; this is the same fact.
36. `test_current_comparisons.py` escaping and 3 retry-form checks: (a). The raw native ID in JSON, item 27, and the R4 409 heads.
37. `test_criteria_interpretation.py::test_browser_unavailable_route…` in-process: (a). Loopback HTTP again.
38. `test_criteria_interpretation.py` forged approval 422 to 400: (a). AC3 maps every `invalid_*` refusal to 400; the check stays exact.
39. `test_criteria_interpretation.py` escaping, `Location` and retry echo: (a). R9 `original_input` raw, the R3 receipt interpretation ID read on R12, the 409 heads and item 28.
40. `test_ranked_recommendations.py` escaping and retry echo: (a). R9 `original_input` raw and the 409 heads; the campaign page facts "succeeded", the model version and "blocked · model_route_unavailable" now read on R19 `ranking_assessments` over HTTP.
41. `test_recommendations.py` escaping and retry echo: (a). The raw native ID on R14 and the 409 heads.
42. `test_campaign_coverage.py::test_worker_cost_refusal…` `cost_allowance_exhausted` on the shortlist: (b). R14 `disposition.task.reason == 'cost_allowance_exhausted'` over HTTP.
43. `test_pilot_configuration.py::test_shipped_file_server…` retired page GET: (a). R9 over HTTP gives 200 with `interpret_criteria`.
44. `test_pilot_configuration.py::test_catalog_default_change…` in-process interpretation post: (a). Loopback HTTP with the bootstrap CSRF token.
45. `test_operator_commands.py` retired page GET: (a). R9 over HTTP, as item 43.

Counts: a = 36, b = 7, c = 2.

## Contract

`contracts/S12-contract.md`: AC1 rows R18 and R19; AC8 clauses S12-P1, S12-P2, S12-P3 and the R9, R12 and R14 fields; the AC5 unreadable codes of R18 and R19; an AC13 parity bullet; E64 and E77 name R1–R19; 8 new rows E91–E98 (limit 12); Risk flags "8 commands and 11 reads".

## Verification

Commits of this task: `f30cc1a` and `3b7a730` (failing regressions), `487fb6e` (fix and Part A), `931abf4` (docstrings), `7007c38` (client literal), then the `chore(scratch)` commit of this report.

- Full suite, serial, one run (`dbtest_lock.sh --managed implementor -- uv run --locked pytest -q -p no:cacheprovider`) at `487fb6e`: run `implementor-20261208101504-82573`, 6006 tests, 6005 passed, 1 failed, 0 errors, 0 skipped, in 5155 s (1:25:55). The failure: `tests/test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module` (the literal `'unavailable'` in the new route state code of `decision-briefs.mjs` and `decision-text.mjs`).
- Fixed in `7007c38`: the screen uses the server `route.status`, and `ROUTE_TEXT` uses the shared `UNAVAILABLE` key of `freshness.mjs`. Rerun at `7007c38`: `tests/test_h3_registries.py` 372 passed, 0 failed.
- `931abf4` changes two docstrings only (the `P1` token made the protected docs-freshness allowlist entry for `docs/data-model.md` unused). Rerun of `tests/test_h3_registries.py` and `tests/test_h3_docs_freshness.py` before `7007c38`: 713 passed, 1 failed (the registry test above), so the docs freshness tests pass.
- Targeted serial run before the full run: the 13 changed test files, 368 tests, 361 passed, 7 failed (a wrong expected reason, a table that the review fixture does not create, the R1 status of one header case, and the successor fixture of item 20). After the fixes, `tests/test_review.py` and `tests/test_shortlist_curation.py` again: 35 passed, 0 failed.
- Node stage (`node --test tests/client/*.test.mjs`) at `7007c38`: 109 tests, 109 passed, 0 failed, 0 cancelled. `node tools/check_client.mjs`: 411 keys in EN/KO, 353 references.
- Static stages one by one at the code head (the guard stops `check.py --static` first, as expected, because the S12-Q11 approval is not installed): ruff passed; import contracts 11 kept, 0 broken; `tools/check_docs.py` passed. mypy on the Python files changed since the base gives 1 error, `tests/decisions_support.py:500` (`Composed` for `str`); this task does not change that file (last change `9f27584`).
- `check.py --static` and the recorder (`--base 5460afe… --label S12-parity`) run at the head of the report commit; their results are in `result.md`.
- Known limit: the full suite ran at `487fb6e`. The later code commits change two docstrings and two client lines; the tests that read them were rerun as stated above.

## Lessons applied

- IMPLEM-017: each new contract row and each Part A item maps to a named assertion.
- IMPLEM-020: R18 has a row with 51 catalogs and R19 a row with 22 assessments, both more than the cap.
- IMPLEM-022: the expected values are literals (`new-default-catalog`, `model_route_unavailable`, `cost_allowance_exhausted`, the model names), not the result of the implementation's query.
- IMPLEM-014: `docs/local-review.md`, `docs/campaigns.md`, `docs/architecture.md` and four AGENTS.md files state R18, R19 and the new fields in the same commit set.
- IMPLEM-003 and IMPLEM-007: the full suite runs through the managed lock wrapper; the static check and the recorder run through their shared entry points.
- IMPLEM-001: after each fix, the failing tests and the earlier reproductions in the same files were run again.
