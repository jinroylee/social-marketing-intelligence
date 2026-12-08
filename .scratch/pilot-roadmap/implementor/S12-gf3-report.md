# S12 gate fix 3 (S12-gate8): implementor report

## Goal

The campaign comparisons read (R19) replaced its whole `ranking_assessments` list with one unreadable value when the assessments did not fit the reply budget. The goal: every capped list in an S12 read header stays a list under the 1,048,576-byte budget, keeps the identity keys of its items, and reports truncation after the budget. Also: contract row E79 agrees with E94, and the mypy error at `tests/decisions_support.py:500` is fixed.

## Cause

`reply._shrink` (the reader rule) put the unreadable value in place of the largest top-level values of `data`. In R19, the 20 assessments with a stored ranking profile of about 200 kB each made `ranking_assessments` the largest value, so the read replaced the whole list. The read computed `ranking_assessments_truncated` before the budget, so the flag stayed false. The same rule applied to R9 `interpretations`, R15 `campaign.interpretations` and `actions`, and R18 `catalogs`.

## Change

- `src/smi_review/decisions/reply.py`: new `CappedList` (path, identity keys, count key, truncated key); `ReplyShape.lists` declares the capped lists of a read header. `_fit` replaces `_shrink` with three steps. (1) The largest values become the unreadable value of the shape code, largest first; inside a capped list only the item values that are not identity keys are candidates, and the count and truncated keys are never candidates. (2) If that is not sufficient, the oldest (last) item leaves, one at a time, from the list with the most items (then the largest last item). (3) Each truncated flag is set from the final list: true when it holds fewer items than the count. `bounded` uses `_fit` for the whole `data`, for the paged header and for a page item.
- `src/smi_review/decisions/history.py`: R9, R15, R18 and R19 declare their capped lists (identity keys: `interpretation_id`; `interpretation_id` and `request_id`; `catalog_id`; `assessment_id`, `comparison_id`, `shortlist_id`).
- `tests/decisions_support.py`: `sql` takes `str | psql.Composable` (type only; no behaviour change). mypy on this file now gives no error.
- Contract `contracts/S12-contract.md`: AC5 reply-budget clause (capped lists, S12-gate8); E79 now says that R12 returns `configuration` and `usage` and shows `campaign_brief_unreadable` for each tamper, as E94 and `test_e24_r12_and_r15_read_undecodable_stored_values_as_unreadable` already assert; E90 13 explicit inputs and the capped-list check; new row E99; E49 names E01–E99.
- Docs: `docs/local-review.md` (unreadable values paragraph, decision limits), `docs/campaigns.md` (reply budget), `src/smi_review/AGENTS.md` (reader rule, `CappedList`, antipatterns).

## Tests (failing first: `f949f62`)

- `tests/test_decisions_parity_reads.py::test_e99_campaign_comparisons_keep_the_ranking_assessment_list_under_the_reply_budget`: the finding's reproduction over HTTP (R4, 20 ranked R5 with no model route, the SQL profile tamper, R19). Expected values come from the R5 receipts and literals. Before the fix: `ranking_assessments` was `{"state": "unreadable", "code": "comparison_unreadable"}`.
- `tests/test_decisions_reply_budget.py::test_every_capped_header_list_is_declared_in_its_reply_shape`: structural; the declared lists of every registered GET route equal the literal set of five capped lists.
- `tests/test_decisions_reply_budget.py::test_every_capped_header_list_stays_a_list_under_the_reply_budget` (R9, R15, R18, R19): 20 items of 200 kB values (all items stay; at least one value unreadable, at least one kept); a count of 25 with small items (unchanged); identity values of 100 kB (shorter list, identity values unchanged, count unchanged, flag true; the R19 page item stays).
- Property test (E90): new explicit example `Case(tamper='assessments')` and `assessments` in the generated tamper set; each read of the walk checks that every `*_truncated` key is a declared capped list, that the list is a list with its identity keys, and that the flag is true exactly when the list holds fewer items than the count.
- Client (`tests/client/decisions.test.mjs`): the campaign screen with an assessment whose `configuration` is the `comparison_unreadable` value shows the unreadable text (consumer check, IMPLEM-001). It passed before the fix too: the client already handled that item shape.

## Step-back note (IMPLEM-011: second correction of the reply-budget class)

- Routes: R9–R19 (reads) through `reply.read` and one `bounded`; R1–R8 (commands) through `reply.command`. The capped-list rule is in the one function `_fit`, which every read passes.
- Fields of the class (a list with a count and a truncated flag): R9 `interpretations`; R15 `campaign.interpretations`, `actions`; R18 `catalogs`; R19 `ranking_assessments`. `git grep "_truncated'"` over `smi_review/decisions`, `smi_campaigns` and `smi_tasks/campaigns` finds no other. The property walk fails on any `*_truncated` key that is not declared.
- Other lists: paged lists (R10, R11, R13, R14, R17, R19 `comparisons`) keep the page rule. Lists with no count (R12 `human_criteria` and `generated_criteria`, R14 `successor_shortlist_ids`, item lists inside a candidate) are stored values: when one cannot fit, it is one unreadable value, as AC5 states.
- Layers: owner reads give the full newest-first list (at most 20 or 50); `history` builds counts; `reply._fit` fits the bytes and sets the flags; the client reads the list, the count and the flag.
- Exception kinds: `_fit` only measures and replaces JSON values; it raises nothing. A parent that is not an object (an unreadable `campaign`) has no list, so `_located` skips it.

## Lessons applied

IMPLEM-001 (earlier reproductions in the property test; client consumer on the new item shape), IMPLEM-011 (one boundary, structural test), IMPLEM-014 (docs and AGENTS.md sentences), IMPLEM-017 (E99 and E79 mapped to assertions), IMPLEM-019 (sibling lists R9, R15, R18), IMPLEM-020 (worst input sized in reply bytes), IMPLEM-022 (expected IDs from receipts, non-empty sets), IMPLEM-023 (truncated flags of every list from one function).

## Verification

- Static stages at the code head `9c8b90f`: ruff on the changed files passed; mypy on the 5 changed Python files gave no issues; `lint-imports` gave 11 contracts kept and 0 broken; `check_docs` passed. `check.py --static` runs at the head of the report commit (its guard compares against the previous commit); the result is in `result.md`.
- Targeted managed run at the code head (reply budget, parity reads, history): run `implementor-20261208213136-79085`, 81 passed.
- Full serial managed pytest at `9c8b90f`: run `implementor-20261208214350-98330`, 6012 passed, 0 failed, 0 errors, 5241.34 s.
- Node (`node --test tests/client/*.test.mjs`) at `9c8b90f`: 110 passed, 0 failed.
- Recorder `--base 5460afeec3b5c26901d48767cdc8d208e706d04f --label S12-gf3` at `9c8b90f`: run `implementor-20261208231120-90252`, record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/9c8b90f0aef7-1796739082940098000-16074fd469fd454086b27964e040e3e4.json`, exit code 1 (guard stop), valid true, source_unchanged true. Diagnostics: PROTECTED_CHANGE for the 5 AGENTS.md paths, and TEST_CHANGE / ASSERTION_CHANGE in the approved files only. The per-file counts are equal to the S12-parity record at `7a40948`. This dispatch changed no test file that existed at the base: `tests/decisions_support.py`, `tests/test_decisions_reply_budget.py`, `tests/test_decisions_parity_reads.py` and `tests/client/decisions.test.mjs` are S12 files.
