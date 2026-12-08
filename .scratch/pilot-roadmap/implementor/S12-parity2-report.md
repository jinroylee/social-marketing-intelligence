# S12 parity correction 2: implementor report

## Goal

The new brief form must give a person the same choices as the retired `GET /campaigns/new` form (AC15 parity). The person must not need the internal catalog IDs to start a campaign. Binding rule: S12-P4 (`reviews/S12-constraints.md` line 37, decided in `answers/S12-parity2-ans-decisions.md`). Also: the migrated tests that the Validator named in F2 must hold the base assertions over loopback HTTP, with each forged key at the top level of the envelope too. F3 needs no change.

## Inputs

- `reviews/S12-parity-check/validator-vote.md` (control checkout): F1, F2, F3.
- `reviews/S12-constraints.md`: the tree copy is identical to the control copy after the fast-forward to `coord/pilot-roadmap` (`diff` gives no output), so there is no new commit for it.

## F1 change (S12-P4)

- Server, `src/smi_review/decisions/history.py` R18:
  - one optional query key `catalog_id` (`options_query`: not blank, at most 100 code points, `TEXT_BOUNDS['catalog_id']`); another key, a repeated key or a longer value is 400 `invalid_request`;
  - `catalog_id` in the reply: the query value, else the default catalog when it is registered, else null;
  - `brands` `{brand_id, name}`, `products` `{product_id, name, brand_id, specificity}`, `topics` `{topic_id, name}` and `markers` `{marker}`, in catalog order, each with a cap of 50, a count and a truncated flag (`_capped`, one function for the five lists);
  - names come from the owner read `KnowledgeStore.catalog`; aliases are not sent; an unknown `catalog_id` is 404 `not_found` with reason null (owner code `knowledge_catalog_not_found`);
  - the five lists are `reply.CappedList` entries of the R18 `ReplyShape`, so the S12-gate8 budget rule applies to each.
- `src/smi_knowledge/extraction.py`: `CAPTION_MARKERS = ("kana", "pr_marker", "qoo10_reference")`, the catalog-independent values that the caption rules give. R18 takes the marker list from this owner (IMPLEM-021); the retired form had a copy of it.
- Client, `src/smi_review/static/client/decision-briefs.mjs`:
  - a brand select by name (`data-brand-choice`) with a "typed ID" option, beside the typed `brand_id` field;
  - product checkboxes by name and specificity (`data-product-choice`, `data-brand`), beside the typed `product_ids` field;
  - a value datalist (`data-catalog-values`) of brand, product and topic names and the marker texts, linked from each criterion value field;
  - a truncation note per list (`data-truncated`) with the shown number and the count;
  - the starting document of the retired form (`startingBrief`): first brand, its first product, platform `tiktok`, one required `relevance` criterion (`product_mention`, else `brand_mention`);
  - a catalog change reads R18 with `catalog_id` again; only an unchanged starting document changes;
  - the revise form reads R18 with the catalog of the brief and offers the same choices, with no starting document;
  - a choice writes the typed field; the typed field stays the source of the draft.
- Text: `decision-text.mjs` (`SPECIFICITY_TEXT`, `MARKER_TEXT`, `CHOICE_TRUNCATED_TEXT`, labels) and 14 new EN and KO keys in `catalogs.mjs`.

## F2 change (tests only)

- `tests/test_shortlist_curation.py`: the R14 reads of the successor test, the first R14 read of the withdrawn-support test and the refused R6 of the display-denial test go through `served(...)` (loopback HTTP), as the base used `running(...)`. No assertion changed.
- `tests/test_campaign_regeneration.py`, `tests/test_recommendations.py`, `tests/test_campaign_coverage.py`, `tests/test_ranked_recommendations.py`: each forged key is also posted beside the four envelope keys, where the base posted it as a form field, and the assertion is 400 `invalid_request` (regeneration: also no `forged-authority` text in the error). The payload assertions stay.

## Tests (failing first: `5049ac2`)

- `tests/test_decisions_parity_reads.py`:
  - `test_s12_parity_brief_options_list_catalog_brands_and_products`: the beauty catalog by `catalog_id`; literal brands, products, topics and markers; counts; no alias; no new row.
  - `test_s12_parity_brief_options_cap_each_catalog_list_at_50_with_the_count`: 51 of each list (50 items, counts 51, flags true) and 50 of each (flags false).
  - `test_s12_parity_brief_options_of_an_unknown_catalog_are_not_found`.
  - `test_s12_parity_brief_options_with_an_unregistered_default_give_no_choices` and `test_s12_parity_brief_options_of_a_stored_catalog_that_fails_validation_are_unavailable` (added after `5049ac2`, for the two decisions below). The second one failed first with 400 `invalid_request`, because `campaign_fault` maps an owner code that starts with `invalid_` to 400. R18 now maps a catalog that the owner cannot read to 503 in `History._catalog`.
  - E91 tests: the expected replies have the new keys; the query cases are now "a key other than one valid `catalog_id`".
- `tests/test_decisions_reply_budget.py`: the `CAPPED_LISTS` literal has the four new R18 lists, so the structural test and the parametrized capped-list test cover them; the property walk checks each `*_truncated` key of R18.
- `tests/client/decisions.test.mjs` (the last two cases added after `5049ac2`): the new-brief choices and the starting document; typed entry; truncated notes in KO and EN and a catalog change; a changed draft that stays and a brand-only catalog; a first read with no choices; the revise form.

## Lessons applied

IMPLEM-001 (the earlier R18 tests and the HTTP screen tests rerun on the new shape), IMPLEM-015 (each list one above its cap; the query value one above its bound), IMPLEM-017 (E100, E101 and the edited E91, E97, AC5, AC8, AC13 mapped to tests), IMPLEM-019 (the revise form, the sibling of the new-brief form), IMPLEM-020 (each new list in the one reply budget), IMPLEM-021 (one marker list at its owner), IMPLEM-022 (expected values are literals), IMPLEM-023 (one function builds the limit, count and flag of every R18 list).

## Decisions in this change

- A configured default catalog that is not registered gives `catalog_id` null and empty lists, not 404. So the screen still shows the setup guidance or the catalog choice, as before this change. Only an explicit unknown `catalog_id` is 404.
- A stored catalog document that the owner cannot validate gives 503 `unavailable` (the owner raises an unlisted code). This is the same result as R1 with that catalog.
- The R18 docstring names no row IDs (`4499aa6`). The docs freshness check splits `S12-P1` into names, so the name `P1` was in the corpus and the protected allowlist entry `P1` of `docs/data-model.md` became unused. I changed the docstring, not the protected allowlist.
- Marker names come from the client text map in the current locale. The server sends only the codes.

## Verification

Code head: `4499aa6`.

- Failing tests first: `5049ac2` gave 7 failed (the new R18 tests and the new client tests), as expected.
- Targeted managed runs at `cf2ca7a`: run `implementor-20261208232138-6670` (`test_decisions_parity_reads`, `test_decisions_reply_budget`, the commands, docs and parity tests) gave 142 passed. The F2 files and their consumers gave 234 passed. `test_decisions_parity_reads` after the 503 change gave 26 passed.
- First full serial managed run at `cf2ca7a`: run `implementor-20261208233725-26141` gave 1 failed and 6019 passed. The failure was `tests/test_h3_docs_freshness.py::test_r90_real_tree_passes_with_a_bounded_categorized_allowlist`, from the unused allowlist entry `P1` (see the decisions above). `4499aa6` corrects the docstring. After the correction, `tools/check_docs.py` exits 0 and the R90 test passes.
- Static check (`uv run --locked python tools/check.py --static`) at `4499aa6`: exit 0. Ruff passed; docs links, ERD, symlinks and docs freshness passed; client catalogs passed with 425 keys in EN/KO and 367 references; Node 115 pass, 0 fail, 0 cancelled.
- Full serial managed run at `4499aa6`: run `implementor-20261209010544-20002`, source SHA `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`, 6020 passed, 0 failed, 0 errors, 0 skipped, in 5271 s.
- Recorder `--base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-parity2` at `4499aa6`: run `implementor-20261209023351-13405`, record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4499aa6f0cb1-1796751233489512000-b3db363444784264879ffa4210f203cf.json`, exit code 1 (guard stop), valid true, source_unchanged true. Diagnostics: PROTECTED_CHANGE for the 5 AGENTS.md paths (`src/smi_campaigns`, `src/smi_review`, `src/smi_review/api`, `src/smi_review/static/client`, `src/smi_tasks/campaigns`), and TEST_CHANGE / ASSERTION_CHANGE in the 14 approved test files only. The per-file counts are equal to the S12-parity record (`7a40948`) and the S12-gf3 record (`9c8b90f`). A first recorder attempt (run `implementor-20261209023344-12995`) stopped with DIRTY_TREE, because this report and the summary were untracked; I moved them out of the tree for the recorded run and then put them back.
