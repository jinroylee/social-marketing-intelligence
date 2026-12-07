# S12 round 2 — merged candidates (review lead, Claude fallback)

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/19427d9bb56241558e051182e2e56bf4/tree`; HEAD `9ad03c9e63efad5312d2faa0f943820d946a6233` (= pinned SHA); branch output empty (detached). Code head `6cc92258862a8d694c039cad0c71bdcebaca074f`; ticket base `5460afeec3b5c26901d48767cdc8d208e706d04f`.

Sources merged: `verify-r1.md` (C6 PARTIAL, C8 PARTIAL, plan-gate PG1–PG5), `hunt-L1.md`, `hunt-L2.md`, `hunt-L2-completion.md`, `hunt-L3.md`, `hunt-L4.md`. The earlier `candidate-C2.md` / `candidate-C3.md` notes were partial notes of the previous lead; their content is included below under the new IDs C4 and C5.
Baseline checks used `git show 5460afe:<path>` and `git diff --stat 5460afe 6cc9225 -- <owner paths>` (records: `baseline-verifier-candidates.md`, `baseline-L2-candidates.md`, and the lead's checks noted per candidate).

Dropped / not candidates:
- PG2 (unlisted `*_not_found` owner code: 404 vs 503 ambiguity): decided by the accepted C9 instruction and E77 (404, reason null). No new evidence.
- PG5 (Q11 still shown as open in the contract status): decided (owner approval of S12-Q11 is in S12-decided.md).
- Expected guard diagnostics: none other reported.
- Verify C1, C2-text, C3-text, C4, C5, C7, C9, C10: FIXED (no candidate).

Summary: 7 candidates. Proposed severity: 3 MAJOR (C1, C2, C3), 4 MINOR (C4, C5, C6, C7). PRE-EXISTING: 1 (C4).

---

## C1 — Long publication dates (admitted, uncut) make R9, R13 and R14 fail with `response_too_large` at every page size

- Lenses: verify (C8 PARTIAL), L1 (S12-R2-L1-1), L2-completion (S12-R2-L2-1), L3 (S12-R2-L3-1).
- Tag: composition-order / response-size; spec-intent. PARTIAL of accepted round 1 MAJOR C8 (the C7 date exemption composes with the C8 budget).
- Proposed severity: MAJOR.
- Locations: `src/smi_review/workspace.py:36` (publication-date keys exempt from the text cut); `src/smi_review/decisions/commands.py:36` and `:80–101` (`check_brief`: no length bound on date spelling); `src/smi_campaigns/reads.py:1025` (complete date in the unpaged `result_statement.time_window`); `src/smi_review/decisions/history.py:69–78` (R9 exact projection); `src/smi_review/decisions/governed.py:130`, `:178` (page composed with all top-level data; no whole-response budget); refusal at `src/smi_review/api/contracts.py:237`.
- Expected: AC8 — R9 exact brief response ≤ 1,048,576 bytes; AC5/AC6 and S12-R1-C8 — a successful bounded R13/R14 page for the largest valid input, also at limit 1; text-cut definition, AC8, E80 and S12-R1-C67 — publication dates unchanged. R1/R2 accept any aware ISO timestamp (no length bound) below the request cap, so these rules must hold together.
- Actual: R1 accepts a brief whose date has a very long fractional part; R5 saves a shortlist; R9, R13 and R14 then return HTTP 500 `response_too_large` at `limit=1`, default 20 and `limit=23`. Paging cannot help: the date is outside the paged list.
- Reproductions (verbatim):
  - L1 (date alone, 1,046,000 fractional digits; both fields):
    ```sh
    PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -q -s /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L1_probe_dates.py
    ```
    ```text
    publication_from R1 request bytes 1046838
    publication_from R1 status 200
    publication_from R5 200
    publication_from R9 status 500 code response_too_large bytes 374
    publication_from R13?limit=1 status 500 code response_too_large bytes 374
    publication_from R14?limit=1 status 500 code response_too_large bytes 374
    publication_from R13 status 500 code response_too_large bytes 374
    publication_from R14 status 500 code response_too_large bytes 374
    publication_from R13?limit=23 status 500 code response_too_large bytes 374
    publication_from R14?limit=23 status 500 code response_too_large bytes 374
    (publication_to: identical results; R1 request bytes 1046836)
    2 failed, 1 warning in 4.46s
    ```
    Control: 600,000 fractional digits → 200 for R9/R13/R14.
  - L2-completion (two dates of 520,000 fractional digits each; R9 fits, R14 does not):
    ```sh
    PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L2c-probes.py::test_long_dates --basetemp=/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L2c-date-tmp
    ```
    ```text
    long-date write: HTTP 200; date codepoints 520026
    R9 200 1042643 None
    R5 200 generated
    R14?limit=1 500 374 {'code': 'response_too_large', ...}
    R14 500 374 {'code': 'response_too_large', ...}
    R14?limit=23 500 374 {'code': 'response_too_large', ...}
    ```
    Control: 300,000 digits → R14 200 at 1/default/23.
  - L3 (50 max-length criteria + date of 750,000 digits; request 973,994 bytes): R1 200, R9 `500 374 response_too_large`. Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/l3_probe_budgets.py` (test `test_l3_dates_and_exact_brief_response`).
  - Verify (50 legal criteria + two dates of 410,882 digits; request 1,046,528 bytes): R13 limit 1/default/23 → 500 (1,075,481 / 1,149,940 / 1,149,940 projected bytes); R14 → 500 (1,082,457 / 1,167,051 / 1,167,051); R9 → 500. Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/repro-budget-tmp /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/verify_more.py -k test_budget_legal_dates_and_criteria`.
- Input: real (documented public R1/R5 and GET routes; real F12 producers; no SQL tamper). The values are unusually long but accepted by the public parser and below the request cap; the browser date field is unrestricted text.
- PRE-EXISTING: no. At 5460afe `workspace.py` `_EXEMPT` has none of the four publication-date keys (dates were cut), and there is no `/api/v1` R9/R13/R14 route nor `governed.py`.
- New evidence vs decided C7/C8: the decided fixes cover a 3,000-digit E80 date and the 50-criterion E69/E78 page fixtures; this is the composition of the two corrections at a longer admitted date.
- All instances: `publication_from` and `publication_to`; R9; R13 and R14 at limit 1, default 20, limit 23; R1 and R2 share `check_brief` (R1 reproduced).

## C2 — Admitted JSON-escaped control characters in criteria make R14 default/max and R13 max pages exceed the 1 MiB budget

- Lenses: L2 (S12-R2-L2-1).
- Tag: hostile-input; composition-order / response-size. PARTIAL of accepted round 1 MAJOR C8 (R14 instance).
- Proposed severity: MAJOR.
- Locations: `src/smi_campaigns/reads.py:712–713` (`COMPARISON_PAGE_LIMIT = 23`, `SHORTLIST_PAGE_LIMIT = 23`, default 20); `src/smi_review/decisions/governed.py:169` (R14 builds the whole page before serialization).
- Expected: AC5, S12-R1-C8 and AC6 — each admitted R13/R14 page (default and maximum) returns 200 within 1,048,576 bytes for the largest valid brief. AC8 allows 50 criteria, IDs ≤ 100 code points, labels and values ≤ 500 code points; it does not forbid control characters, which JSON escapes as 6 bytes (`\u0001`) — more than the 4-byte emoji the correction tests use.
- Actual: a brief with 50 criteria, each ID 98 × U+0001 + 2-digit suffix and each label/value 500 × U+0001 (request 336,449 bytes), is saved by R1; R5 (deterministic, 23 real candidates) saves the shortlist; R14 limit 20 and 23 → 500 `response_too_large`; R13 limit 23 → 500.
- Reproduction (verbatim):
  ```sh
  PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L2-probe.py
  ```
  (test `test_control_character_page_budgets`)
  ```text
  control_request_bytes 336449
  control_start 200 None
  control_recommend 200 None
  control_selected_count 23
  control_read shortlists 1 200 384237 None
  control_read shortlists 20 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
  control_read shortlists 23 500 374 {'code': 'response_too_large', ...}
  control_read comparisons 1 200 375188 None
  control_read comparisons 20 200 1033612 None
  control_read comparisons 23 500 374 {'code': 'response_too_large', ...}
  ```
- Input: real per hunter (public R1/R5, F12 real producers `build_f12(..., large=19)`, no SQL tamper). Note for voters: whether control characters in criterion text are a realistic accepted input (vs synthetic) is part of the judgement.
- PRE-EXISTING: no (`SHORTLIST_PAGE_LIMIT`, `read_shortlist`, `governed.py` absent at 5460afe).
- New evidence vs decided C8: the corrected fixtures use 4-byte characters; this uses 6-byte escapes and fails at R14's default page.
- All instances: R14 limit 20, R14 limit 23, R13 limit 23. Controls 200: R14 limit 1, R13 limit 1 and limit 20.

## C3 — A selected additive interpretation (up to 20 generated criteria, IDs ≤ 500 code points + namespace) makes R13/R14 default/max pages exceed the budget

- Lenses: L3 (S12-R2-L3-2), L4 (S12-R2-L4-1).
- Tag: composition-order / response-size; registry-drift. PARTIAL of accepted round 1 MAJOR C8 (R14 instance).
- Proposed severity: MAJOR.
- Locations: `src/smi_campaigns/reads.py:712–713` (fixed page bounds), `:950` (criteria projection), `:982` (judgment references), `:1072–1084`, `:1095` (rationale references), `:1214–1217`; owner bounds `src/smi_campaigns/interpretation/__init__.py:41–56` (1–20 additions, each value ≤ 500 code points, ID prefixed `generated:<interpretation_id>:`); API limits only human IDs to 100 (`src/smi_review/decisions/commands.py:37`, `:99–102`); client `src/smi_review/static/client/decision-results.mjs:46` (`readAllSelected` always requests limit 23).
- Expected: AC1 permits R4/R5 with a succeeded additive interpretation; S12 §Scope / A01 require the journey to reopen its results; AC5/AC6 and S12-R1-C8 require each admitted page to fit 1 MiB; `docs/local-review.md:85` promises a worst R14 page of 23 items within 1 MiB. Page bounds must cover the largest admitted executable profile, including generated additions.
- Actual: 50 max human criteria + 20 generated additions (500-char ASCII IDs → 547 chars after namespacing) = 70 criteria. R3 succeeds; R4 and R5 save. R13 limit 23 → 500; R14 default 20 and 23 → 500. Limit 1 → 200. The curation dialog prefill (`readAllSelected`, limit 23) cannot open this shortlist.
- Reproductions (verbatim):
  - L3 (full route, simulated Responses transport, `max_output_tokens=10000`):
    ```sh
    PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/l3_probe_budgets.py
    ```
    (test `test_l3_interpretation_expands_page_payload`)
    ```text
    L3 model R3 200 succeeded None
    L3 model R13 1 200 281069 1 70 None
    L3 model R13 20 200 994668 20 70 None
    L3 model R13 23 500 374 0 0 {'code': 'response_too_large', ...}
    L3 model R5 200 generated None
    L3 model R14 1 200 290381 1 70 None
    L3 model R14 20 500 374 0 0 {'code': 'response_too_large', ...}
    L3 model R14 23 500 374 0 0 {'code': 'response_too_large', ...}
    ```
  - L4 (static lower bound: 50 human + 8 generated, emoji IDs; real validators/projections/serializer, no DB):
    ```sh
    PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/19427d9bb56241558e051182e2e56bf4/bin/python -B /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L4_budget_static.py
    ```
    ```text
    interpretation_status succeeded
    candidates page_size 20 required_fields_only_bytes 1068159 cap 1048576 over_budget True
    real_json_response_refusal 500 response_too_large
    selected page_size 20 required_fields_only_bytes 1072797 cap 1048576 over_budget True
    real_json_response_refusal 500 response_too_large
    (page_size 23: both over budget; page_size 1: both within)
    ```
- Input: real per hunters (model output within the installed owner's validated bounds; documented scripted path `docs/user-guide.md:1338–1353` and the simulated transport; no SQL tamper). Note for voters: whether 20 maximal generated additions on top of 50 maximal human criteria is a realistic model output is part of the judgement.
- PRE-EXISTING: no (governed page reads and page limits absent at 5460afe; the interpretation owner predates S12, the failure is its composition with the new page shapes).
- New evidence vs decided C8: the corrected fixtures use only 50 human criteria; this uses the installed interpretation selection path.
- All instances: R13 limit 23 (and default 20 in L4's emoji variant); R14 default 20 and limit 23; `readAllSelected` in the curation dialog; R8 successors pinned to such an interpretation reopen through the same projections (not separately reproduced).

## C4 — Native JSON owner loaders reached transitively by R13/R14/R15 turn an undecodable stored value into 503 `unavailable`

- Lenses: verify (C6 PARTIAL).
- Tag: hostile-input (stored value); behaviour-change. PARTIAL of accepted round 1 MINOR C6.
- Proposed severity: MINOR (synthetic SQL tamper; known-issue candidate).
- Locations: `src/smi_campaigns/reads.py:878` → `KnowledgeQueries.read`; `src/smi_knowledge/queries/store.py:139`, `:144`; `src/smi_tasks/campaigns/__init__.py:140`; `src/smi_review/decisions/governed.py:142`; `src/smi_tasks/notifications/store.py:64`, `:68`; `src/smi_tasks/store.py:502`; `src/smi_tasks/discovery/history.py:144`; `src/smi_ingestion/support/reader.py:373`, `:383`; `src/smi_knowledge/store.py:423`; `src/smi_knowledge/publications/store.py:198`.
- Expected: AC5 stored-value rule and the ticket's expanded C6 class: every S12 read returns 200 after an undecodable stored JSON value, with an unreadable marker for the affected value and other values unchanged.
- Actual: after a normal F12-tiktok completion and R8, 25 native JSON columns are on R9–R17 paths; a 5,000-digit integer in 22 of them gives HTTP 503 `unavailable` (one column at a time, restored after each). Columns → reads: `acquisition_attempts.{phases,publication_support,resumed_by}`, `acquisition_tasks.{coverage,scope,supplementation}`, `discovery_history.{failure,policy,query_scope,retrieval_context,support,usable_publication_ids}` → R14, R15; `field_assertions.value`, `knowledge_assertions.value`, `knowledge_publications.coverage`, `knowledge_runs.support`, `source_observations.{coverage,policy}` → R13, R14, R15; `knowledge_query_members.versions`, `knowledge_query_results.{coverage,query_scope,unknowns}` → R13, R14. Controls 200: `acquisition_tasks.{execution_actor,limits,progress}`.
- Reproduction (verbatim):
  ```sh
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/repro-loaders-tmp /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/verify_more.py -k test_native_json_inventory_and_tampers
  ```
  Literal result: `FAILED ::test_native_json_inventory_and_tampers` (`status == 200` assertion). Route-by-route output: `verify-native-json-inventory.json`; log `verify-more.log`; narrower 6-column reproduction `verify_probes.py`, `verify-transitive-loaders.json`, `verify-probes.log`.
- Input: synthetic (SQL tamper required) → MINOR at most.
- PRE-EXISTING: yes for the loader defect. `git diff --stat 5460afe 6cc9225` over `src/smi_knowledge/queries/store.py`, `src/smi_tasks/store.py`, `src/smi_tasks/discovery/history.py`, `src/smi_tasks/notifications/store.py`, `src/smi_ingestion/support/reader.py`, `src/smi_knowledge/store.py`, `src/smi_knowledge/publications/store.py` is empty (only `src/smi_tasks/campaigns/__init__.py` changed). At 5460afe `src/smi_campaigns/reads.py:270–294` already calls the same owner readers and `KnowledgeQueries` selects the same native columns (excerpts in `baseline-verifier-candidates.md`). The R13/R14/R15 API surface that exposes it is new.
- New evidence vs decided C6: decided C6 covers the five brief/interpretation columns (these pass); this is the transitive owner-column inventory.
- All instances: the 22 columns above on the listed reads.

## C5 — Wrong-type nested criterion fields in a stored brief executable profile stay "readable" and are emitted literally

- Lenses: L2 (S12-R2-L2-2).
- Tag: hostile-input (stored value).
- Proposed severity: MINOR (synthetic SQL tamper; known-issue candidate).
- Location: `src/smi_campaigns/reads.py:436` (`_readable_profile` checks only `id`, `label`, `kind` as strings and `required` as bool).
- Expected: AC5 stored-value rule — a key with the wrong type makes the whole stored value unreadable (200 with the documented unreadable object, `campaign_brief_unreadable` for a brief executable profile; other values unchanged). E79 / accepted C6.
- Actual: SQL sets `campaign_briefs.executable_profile.criteria[0].value` to `true`, `operator` to `42`, `importance` to `9007199254740992`; R13 and R14 return 200 and emit these values literally in `data.criteria`.
- Reproduction (verbatim):
  ```sh
  PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/L2-probe.py -k test_nested_tamper
  ```
  ```text
  tamper campaign_briefs value true
  tamper_read comparisons 200 list True None
  tamper_read shortlists 200 list True None
  tamper campaign_briefs operator 42
  tamper_read comparisons 200 list 42 None
  tamper_read shortlists 200 list 42 None
  tamper campaign_briefs importance 9007199254740992
  tamper_read comparisons 200 list 9007199254740992 None
  tamper_read shortlists 200 list 9007199254740992 None
  ```
  Full output: `/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/runs/review-20261208012548-34413/stdout.log`.
- Input: synthetic (SQL tamper; the brief writer does not produce these types) → MINOR at most.
- PRE-EXISTING: no (`_readable_profile`, `read_comparison`, `read_shortlist` absent at 5460afe; `baseline-L2-candidates.md`).
- New evidence vs decided C6: nested leaf types, not the whole-value cases.
- All instances: R13 and R14 `data.criteria` for `value`, `operator`, `importance`. R9 not asserted (leaf not printed).

## C6 — Revising a brief in the client splits and trims saved product IDs that contain a comma, newline or surrounding space

- Lenses: L3 (S12-R2-L3-3).
- Tag: behaviour-change; explicit-input; legacy parity.
- Proposed severity: MINOR.
- Location: `src/smi_review/static/client/decision-briefs.mjs:26` (`splitList` splits on `[,\n]` and trims), `:46` (`briefDraft` joins `product_ids` with `', '`), `:62` (`briefDocument` splits them again).
- Expected: AC13 revise screen and AC15 field parity keep the saved product selection unless the person edits it; `briefDraft`/`briefDocument` promise unchanged text. AC8 allows product IDs up to 100 code points with catalog membership checks; the catalog parser (`src/smi_knowledge/catalog.py:43–44`) and the API do not forbid commas, newlines or surrounding spaces.
- Actual: one saved ID `launch,2026` becomes `launch` and `2026` after an unchanged revise; `launch\n2026` likewise; ` launch-2026 ` becomes `launch-2026`. Editing an unrelated field then fails `brief_product_scope_invalid`, or silently changes the product scope if the split IDs exist.
- Reproduction (verbatim):
  ```sh
  node /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/l3_probe_product_ids.mjs
  ```
  ```text
  {"before":["launch,2026"],"after":["launch","2026"]}
  {"before":["launch\n2026"],"after":["launch","2026"]}
  {"before":[" launch-2026 "],"after":["launch-2026"]}
  ```
- Input: real but rare (catalog registration owner/CLI and R1 API accept such IDs; probe calls the exact client helpers that `openBriefForm` uses).
- PRE-EXISTING: no. At 5460afe `src/smi_review/views.py:176–178` renders one checkbox per product with the exact `product["id"]`, and `src/smi_review/app.py:72` takes `tuple(form.get("product_ids", []))` unchanged.
- All instances: `product_ids` in new and revised brief forms. (Platforms use the same splitter, but the legacy platform form already split comma text — pre-existing, not part of this candidate.)

## C7 — Contract AC2 contradicts itself on R7 as a request-conflict receiver after the C2 amendment

- Lenses: verify (plan gate PG1).
- Tag: docs / contract drift.
- Proposed severity: MINOR.
- Location: `inputs/S12-contract.md` AC2, bullet 6 vs bullet 7 (lines 86–87 of the staged contract).
- Expected: one consistent rule. S12-R1-C2 (decided): R7 records no request ID; its body is `{}`.
- Actual: bullet 6 lists "R6, R7 `shortlist_request_conflict`" among the commands that receive a 409 when another command holds the sent `request_id`; bullet 7 (added for S12-R1-C2) says "R7 is never the holder or the target of a request conflict". R7 sends no `request_id`, so bullet 6's R7 entry cannot apply.
- Reproduction: read the staged contract, `sed -n 86,87p /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/inputs/S12-contract.md`.
- Input: real (text).
- PRE-EXISTING: no (bullet 7 was added by the round 1 C2 contract amendment).
- Decided-list note: behaviour of C2 is decided (S12-R1-C2); this candidate is only the remaining text conflict, not a request to change behaviour. Verify recorded the behaviour as FIXED.
- All instances: AC2 bullet 6 R7 entry.
