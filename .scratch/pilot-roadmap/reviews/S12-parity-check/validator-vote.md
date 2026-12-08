# S12 parity check — validator vote

role: validator · generation: 620152af738943a284965dd17829b9a0 · dispatch_id: S12-parity-check

## Step 0 (identity)

- `pwd`: /Users/makinarocks/smi-h2/sources/validator/620152af738943a284965dd17829b9a0/tree
- `git rev-parse HEAD`: df94398660a8ea4be5f8779f775e7d12a534515b (src, tests and docs are the same as 7a40948)
- `git branch --show-current`: (empty, detached HEAD)
- The short SHA 47ed054 resolves to `47ed05442ffe50e27d8986e4f37c1ebf2d7bb6f7`. The full SHA in the ticket (`47ed05442ffe7cf1…`) does not exist. I used the resolved SHA, as the ticket says to do.

## What I checked and ran

- I read the product diff 47ed054..7a40948 line by line: `reads.py` (`comparison_page`, `read_interpretation_view`), `history.py` (R9 route, R12 fields, R18, R19), `governed.py` (`_task`), `reply.py`, `faults.py`, `app.py`, and the client modules.
- I read the owner calls they reach: `interpretation_capability`, `list_catalogs`, `AcquisitionTasks.read`, `ResponsesRoute.document`, `ranking.configuration`, `_usage`.
- I compared the retired pages at 5460afe (`views.py`: `brief_form`, `campaign_page`, `comparison_page`, `shortlist_page`; `app.py` handlers).
- I read the full diff 5460afe..7a40948 of all 14 approved existing test files.
- Managed run `validator-20261208212949-74315`: `pytest tests/test_decisions_parity_reads.py` → 17 passed.
- `node --test` with `decisions.test.mjs`, `workspace.test.mjs` and `decisions-catalog.test.mjs` → 51 passed, 1 failed. The failing test, `e36 check_client.mjs …`, fails with an `EACCES` unlink error when it removes its temp copy. The copy keeps the read-only file modes of my worktree. This is my environment, not the product.
- Guard log of the check record: 5 PROTECTED_CHANGE (the 5 expected AGENTS.md paths), 199 ASSERTION_CHANGE and 49 TEST_CHANGE. All are in the 14 approved files. There is no other diagnostic. S12-decided says 48 TEST_CHANGE, but it was written for an earlier head. The extra line is in an approved file, so I do not report it.

### Item 1 result (new reads and screens): no defect found

- **R18.** No query is accepted (`_no_query`). The default is the configured value, else the first catalog, else null. At most 50 catalogs are listed, with `catalog_count` and `catalogs_truncated`. Only `catalog_id` is sent: no digest and no `recorded_by`. The read writes nothing; `list_catalogs` takes only an advisory transaction lock.
- **R19.** Pages are newest first by `(prepared_at, id)`. `limit` is 1–50. An unknown cursor or a cursor from another campaign gives `invalid_comparison_cursor`. The page budget comes from `ReplyShape` with the cursor of the last item it holds. Ranking `configuration` keeps only the six keys of `RANKING_CONFIGURATION_KEYS`, so the route scope, rates and bounds are not sent. A stored value that cannot be read gives `ranking_assessment_unreadable` (E92). The read is scoped to the workspace through `_campaign_row`.
- **R9 `interpretation_route`.** It sends only `status`, `execution_mode` and `reason`. There is no credential and no I/O. `brief_fits` measures it at its longest value.
- **R12.** `configuration` keeps only `model`, `model_version`, `method_version`, `schema_version` and `execution`; the stored document also has scope, rates and bounds, and these are dropped. `usage` keeps the six counts. Both use `_projected`, with null for null and the unreadable value otherwise.
- **R14 `disposition.task`.** It is `{execution_state, outcome, reason}` from `AcquisitionTasks.read`. This is the same source that the retired shortlist page used. It adds no row.
- **Client.** The R18 select, the setup guidance and the typed field on refusal work as specified. R19 lists the comparison links and the ranking items (status, reason, codes, `/costs/{operation_id}`, saved-result link, truncation note). R12 shows configuration, cost and usage. R14 shows the task state. The workspace link uses `briefs.at(-1)`, and the S10 overview orders by version ascending, so this is the newest brief. All values go into text nodes.

## Findings

### F1 — MAJOR — parity (AC15): the new brief form lost the catalog brand, product and criterion-value choices of the retired `GET /campaigns/new`

Pre-existing in this correction range: it is already present at 47ed054, and this correction did not fix it. It was introduced by S12; the base page had these choices.

- **Base:** `views.py` `brief_form` (5460afe) reads the catalog document.
  - `views.py:175`: a Brand `<select name="brand_id">` lists the catalog brands by name.
  - `views.py:178`: product checkboxes list the catalog products with name and specificity, grouped by brand.
  - `views.py:189`: the `catalog-values` datalist offers brands, products, topics and markers as criterion values (`views.py:150`).
  - The form also fills a default document: the first brand, its first product and one required relevance criterion.
- **Head:** `decision-briefs.mjs:122-123` gives `brand_id` and `product_ids` as typed text only. R18 (`history.py` `brief_options`) returns only catalog IDs. No client module or S12 read gives a brand or product ID or name (`git grep brands\|products` in `static/client` and `decisions` finds nothing).
- The migrated test shows the gap. `tests/test_review.py:151` `brief()` hard-codes `brand_id: "aprilskin"` and `product_ids: ["aprilskin-hero-cushion"]` as "the default document of the retired brief form". Through the new screen, a person must know these IDs from somewhere else.
- **Failure scenario:** on the new-brief screen, a marketer who does not know the catalog's internal IDs cannot choose a brand or product. A guessed ID gives 400 `brief_brand_not_found` or `brief_product_scope_invalid`.
- **Why it is not decided:** the S12-P1 card listed only the default catalog, the catalog choice and the setup guidance as the "old form facts". The brand, product and value choices were not put to the Answerer, and they were not dropped on purpose (AC15 names only the curation draft save as dropped).
- **Correction instruction, if accepted.**
  - **Behaviour:** the new-brief screen offers the brands and products of the selected catalog, and the criterion values (brands, products, topics), as the retired form did. Typed entry stays possible.
  - **Read:** binding is "same fields and actions" (AC15). The shape is non-binding: for example, extend R18 with `brands` `{id, name}` and `products` `{id, name, brand_id, specificity}` of the default catalog, with a count and a truncated flag at the AC8 list bounds (50 products). Register it through `reply.read` with code `campaign_brief_unreadable`.
  - **Failing regression test first:** `test_s12_parity_brief_options_list_catalog_brands_and_products` (R18 with the beauty catalog lists `aprilskin` and `aprilskin-hero-cushion` with their names). Also add the client test `s12-parity new brief offers the catalog brands and products` (R18 response with one brand and two products; the brand select and the product choices show them, and the draft keeps the chosen IDs).
  - **Scope:** no change to R1 or R2 validation; no new route unless the owner prefers one.
  - **Alternative:** a PRODUCT DECISION to drop the choices on purpose and record it in `docs/local-review.md`, as was done for the draft save.

### F2 — MINOR — tests (S12-Q11, E97): some migrated base assertions moved off loopback HTTP, or test forged keys only inside `payload`

Pre-existing: these lines were not changed by this correction, apart from the curation test.

- **HTTP to in-process.** Each of these base tests used `running(...)` (loopback HTTP). The head uses the in-process `decisions_support.Api`, which calls `app.api.handle` directly and skips the HTTP layer:
  - `tests/test_shortlist_curation.py:55` (R14 reads of the successor test)
  - `tests/test_shortlist_curation.py:95` (the first R14 read of the withdrawn-support test)
  - `tests/test_shortlist_curation.py:317` (the refused R6 of the display-denial test)

  E97 says "over loopback HTTP where the base used HTTP". The parity summary says each change "moves a call … to loopback HTTP".
- **Forged keys only in `payload`.** In the base tests, forged keys were extra top-level form fields beside `request_id`, `brief_id` and the expected versions. At the head they are put only inside `payload`:
  - `tests/test_campaign_regeneration.py:118-120`
  - `tests/test_recommendations.py:107-108`
  - `tests/test_campaign_coverage.py:56-57`
  - `tests/test_ranked_recommendations.py` (`task_approval` in `payload` only)

  The sign-off ticket named this as a weaker check. The curation test (`test_shortlist_curation.py`) was corrected to test both places; these four were not. Only R1 has an envelope extra-key test (`test_decisions_commands.py:153`).
- **Product behaviour is correct.** `commands.py:120` `envelope` refuses any key set other than the four envelope keys for every command (R8 `parse_accept` calls it). So this is test fidelity only.
- **Correction instruction, if accepted.** Use `served(...)` (HttpApi) in the three curation-test places. In the four tests, also post each forged key beside the four envelope keys and assert 400 `invalid_request`, as `test_shortlist_curation.py` already does. Change no product code.

### F3 — MINOR — AC13 wording: the inspector marks every caption `translation pending`, not only captions outside the reviewer locale

Not new behaviour: the base comparison page also marked every caption without a condition.

- **Head:** `workspace.mjs:299` adds the note for every `item.field === 'caption'`. The inspector read has no caption language, so the client cannot test the condition of AC13 ("a caption that is not in the reviewer locale").
- **Failure scenario:** a Korean caption seen in the KO locale shows "translation pending".
- **Correction instruction, if accepted:** either (a) state in AC13 and E96 that every caption is marked while no translation exists, or (b) add the caption language to the observed inspector item and mark only a different language. The test for (b): a KO caption in the KO locale has no `[data-translation-pending]`, and in the EN locale it has one. (b) is non-binding until the owner chooses it.

## Counts

BLOCKER 0 · MAJOR 1 (F1) · MINOR 2 (F2, F3)
