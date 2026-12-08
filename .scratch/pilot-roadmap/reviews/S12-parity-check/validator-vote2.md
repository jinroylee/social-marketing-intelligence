# S12 parity check 2 — validator vote

role: validator · generation: 61ae5576f9aa48648365dd663c41c0e8 · dispatch_id: S12-parity-check2

## Step 0 (identity)

- `pwd`: /Users/makinarocks/smi-h2/sources/validator/61ae5576f9aa48648365dd663c41c0e8/tree
- `git rev-parse HEAD`: 6e1758e716302b0cef34ac6c1ca48a9a17b53d03 (src, tests and docs are the same as 4499aa6; `git diff --stat 4499aa6 6e1758e` changes only `.scratch/`)
- `git branch --show-current`: (empty, detached HEAD)
- The range SHAs resolve as given: 7a4094870db3e351c56227d0cacf941a1b739510 and 4499aa6f0cb1b8f15847295e998d1f7ce03073a2. The range holds two corrections: S12-gate8 (9c8b90f, capped header lists) and S12-parity-P4 (5049ac2, cf2ca7a, 4499aa6).

## What I checked and ran

- I read the full product diff of the range: `history.py` (`options_query`, `brief_options`, `_catalog`, the `CappedList` declarations), `reply.py` (`CappedList`, `_located`, `_copied`, `_flagged`, `_slots`, `_fit`, `bounded`), `extraction.py` (`CAPTION_MARKERS`), `decision-briefs.mjs`, `decision-text.mjs`, `catalogs.mjs`, the AGENTS.md files and the docs.
- I read the owner calls that R18 reaches: `KnowledgeStore.catalog` (one SELECT, no write), `KnowledgeStore.list_catalogs` (advisory lock only), `Catalog.from_document` (raises `EvidenceError` for a stored document that fails validation), `faults.campaign_fault` (`knowledge_catalog_not_found` → 404 `not_found`, reason null) and the router query parse (`parse_qs(..., errors='strict')`).
- I compared the retired `brief_form` at 5460afe (`views.py`) with the new form.
- Managed run `validator-20261209023855-25689`: `pytest tests/test_decisions_parity_reads.py tests/test_decisions_reply_budget.py tests/test_shortlist_curation.py tests/test_campaign_coverage.py tests/test_campaign_regeneration.py tests/test_recommendations.py tests/test_ranked_recommendations.py` → 140 passed.
- `node --test tests/client/decisions.test.mjs` → 36 passed, 0 failed.
- A reproduction test of my own in the scratchpad (managed wrapper, F-new-1 below).
- I did not rerun the full suite: the check record (label S12-parity2, valid, guard stop) and the summary's full serial run are not contradicted.

### Item 1: the earlier findings

- **F1 (MAJOR, parity of the brief form): corrected.**
  - R18 accepts only one `catalog_id` (not blank, at most 100 code points; `TEXT_BOUNDS['catalog_id']` is 100); another key, a repeated key or a longer value is 400 (`options_query`, `history.py:83`).
  - R18 returns `catalog_id` and, of that catalog (else of the registered default, else none), `brands {brand_id, name}`, `products {product_id, name, brand_id, specificity}`, `topics {topic_id, name}` and `markers {marker}`, each capped at 50 with a count and a truncated flag (`_capped`). No alias is sent. The markers are the same three values as the retired datalist (`views.py` 5460afe: `kana`, `pr_marker`, `qoo10_reference`).
  - An unknown catalog is 404 `not_found`, reason null; a stored catalog that fails `Catalog.from_document` is 503 `unavailable`, reason null, with no catalog name in the body (tests E100 pass).
  - The five R18 lists are `CappedList` entries of the R18 `ReplyShape`, so the 1 MiB rule keeps them lists.
  - The client shows the brand select by name, the product checkboxes with name and specificity, the value datalist (brands, products, topics, markers by name), the typed fields, a truncation note per list with the shown number and the count, the starting document of the retired form (first brand, its first product, `tiktok`, one required `relevance` criterion), a new R18 read on a catalog change that replaces only an unchanged starting document, and the choices of the brief catalog in the revise form without a starting document. This matches S12-P4 and the AC13 client clause.
  - All names go into text nodes (`decision-ui.mjs:54-55`, `:89`: `textContent`); the client has no `innerHTML`. A name or ID that is not a string is filtered out or falls back to the ID (`choiceItems`, `nameOf`).
- **F2 (MINOR, tests): corrected.** `tests/test_shortlist_curation.py` uses `served(...)` (loopback HTTP) in the three named places, and every base assertion stays (re-indented only). The four named tests also post each forged key beside the four envelope keys and assert 400 `invalid_request`. No assertion was removed.
- **F3 (MINOR, AC13 wording of `translation pending`): not changed** (the summary says "F3: no change"). It is not in S12-known-issues.md or S12-decided.md. I carry it below as open so that the coordinator can record it; it is not a new defect.

### Item 2: the correction range in general

- Correctness: the gate8 `_fit` keeps a capped list a list, makes item values (not identity keys) unreadable first, removes the last item only when that is not sufficient, and sets each truncated flag after the budget; E99 passes and the structural budget tests pass.
- Secrecy: R18 sends only IDs, names, specificity and marker codes from the human catalog; no source content, credential, alias or internal path. The 503 body names no catalog value.
- A read that changes stored state: none. `KnowledgeStore.catalog` is one SELECT; the R18 tests assert an unchanged `snapshot` (beauty case, 404 case).
- Empty and error states: no catalog → setup guidance; unregistered default → `catalog_id` null and empty catalog lists; refused R18 on a catalog change → the error in the notice and the typed fields.
- One new defect: F-new-1 below.

### Item 3: parity at the final head

None missing. The brand, product and criterion-value choices and the starting document of the retired `GET /campaigns/new` form are now present. The other fields of the retired form (original input, objective, target market, platforms, criteria with kind, value, operator, unknown handling and required, add-criterion, known accounts, campaign dates, budget, currency, audience detail, publication from/to) are in the new form. The parity of the retired campaign, comparison and shortlist pages was found complete in the earlier check, and this range does not change those screens.

### Item 4: base assertions in the approved test files

None removed, weakened or made empty. In this range the approved files only gain assertions (coverage, regeneration, recommendations, ranked) or move calls to loopback HTTP with every assertion kept (curation). The check record reports the same per-file guard counts as the S12-parity record, which the earlier check read in full.

## Findings

### F-new-1 — MINOR — R18 answers 503 "retry the same read" for a `catalog_id` that holds U+0000

New in this range (the `catalog_id` query key was added by S12-parity-P4).

- **Where:** `src/smi_review/decisions/history.py:90-97` `options_query` checks only blank and length. The value goes to `KnowledgeStore.catalog` (`src/smi_knowledge/store.py:94`), psycopg refuses a string with NUL (`psycopg.DataError`), and `_catalog` (`history.py:146`) maps every `psycopg.Error` to `unavailable()`.
- **Reproduction** (managed wrapper, scratchpad test `test_v_r18_nul.py`, migrated schema, no catalog needed):
  - `GET /api/v1/brief-options?catalog_id=%00` → 503 `{"code": "unavailable", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}`
  - `GET /api/v1/brief-options?catalog_id=k%00x` → the same 503
  - control: `?catalog_id=k-missing` → 404 `not_found`
- **Failure scenario:** a malformed request is reported as a server fault that tells the caller to retry the same read; the retry can never succeed. The S12 rule is that parsers validate every query key before an owner call, and the writer rule refuses U+0000 with 400 for body strings. The UI never sends such a value (it sends only listed catalog IDs), so the impact is small.
- **Correction instruction, if accepted:**
  - Behaviour: R18 refuses a `catalog_id` that holds U+0000 with 400 `invalid_request`, reason null, before any owner call. (A lone surrogate cannot arrive: the router decodes the query with `errors='strict'`.)
  - Failing regression test first: add `'?catalog_id=k%00x'` and `'?catalog_id=%00'` to the parametrize list of `test_e91_brief_options_refuse_a_query_other_than_one_catalog_id` in `tests/test_decisions_parity_reads.py`; expected `(400, 'invalid_request', None)`.
  - Scope: `options_query` only (for example, the same check as the writer rule); no change to `_catalog`, to other reads or to the contract text other than adding the U+0000 case to the S12-P4 query clause and to E91 (non-binding wording).

### F3 (carried, not new) — MINOR — pre-existing — the inspector marks every caption `translation pending`

Unchanged since the earlier check: `workspace.mjs` adds the note for every caption, because the inspector read has no caption language (AC13 says "a caption that is not in the reviewer locale"). The base comparison page did the same. The correction instruction of the earlier vote stands (either state the unconditional mark in AC13/E96, or add the caption language and mark only a different language). Listed only so that it is recorded as a known issue or decided; it is not a defect of this range.

## Counts

BLOCKER 0 · MAJOR 0 · MINOR 2 (F-new-1 new; F3 carried, pre-existing)
