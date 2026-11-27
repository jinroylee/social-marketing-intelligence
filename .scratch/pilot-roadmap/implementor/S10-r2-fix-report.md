# S10 round 2 correction report (S10-r2-fix)

Goal: correct S10-R2-C1 with the accepted method. An observed item's `published_at` must be the date of the item's own subject, from one subject-date rule owned by ingestion. The round-2 MINOR findings stay known issues. The quality and graph copies of the rule and the two pre-existing instances are out of scope (Q2), and they are not changed.

Round base `a0a0523` (code head before this round `88dc523`). Ticket base `8761748`. Final code head `a7c72cd`.

## Lessons applied

- IMPLEM-011: this is the second correction of one class, so the method changes, as the step-back note `implementor/S10-stepback.md` describes. There is one total rule (`subject_published_at`) in place of a further member-level variant. The open points went to the Answerer and the coordinator before this round (Q1 to Q3).
- IMPLEM-002: the replaced predicate. The old rule took the first observed `published_at` of the whole derivation, by assertion ID.
  - For every subject that has exactly one observed text date and is the only dated subject of the observation, the old and new outputs are equal. This is the R111 frozen and current control, unchanged.
  - The new rule gives null in four cases where the old rule gave a date: a subject with no own date while a sibling has one, differing own dates, a non-text stored value, and the account subject of a multi-post observation.
  - Output without the keyword is unchanged: `test_read_without_published_at_keyword_adds_no_date_key`.
- IMPLEM-015 and catalog C3.7: the stored-JSONB boundary of the new query has the hostile values number, list, object and a 5,000-digit integer. Only JSON strings are decoded (`jsonb_typeof(value)='string'`), so the driver decode cannot raise.
- IMPLEM-020: the new query has no LIMIT and no page. Its input bounds it: at most 100 references, each with at most 1,000 assertions, and their distinct subjects.
- IMPLEM-017: each new row R124 to R128 has a test (table below).
- IMPLEM-001 and IMPLEM-003: the earlier S10 regressions (R1 to R123, GF1 to GF5) run in the focused managed set and in the one full serial suite.

## S10-R2-C1

- Test commit `5237ded` (`test(S10): failing regression for S10-R2-C1`). It adds:
  - `test_multi_post_observation_items_carry_their_own_post_published_at`, with `both_dated`, `second_not_returned` and the Q1 cases `second_number`, `second_list`, `second_object` and `second_integer-5000-digits`.
  - `test_subject_published_at_binds_the_date_to_one_subject_and_text_only`: none, one, several equal, several different, only not observed, another subject's date, non-text values, and one text with one number.
- Fix commit `a7c72cd` (`fix(S10): S10-R2-C1 bind each observed item's published_at to its own subject`):
  - New `src/smi_ingestion/support/dates.py` with `subject_published_at`, exported from `smi_ingestion.support`.
  - `IngestedEvidence.read(..., published_at=True)` puts `published_at` on each returned assertion entry by its `subject_id`. The member-level date is removed.
  - `reads._values` uses the item's own entry.
  - Updated in the same commit: the docstring, `docs/local-review.md`, `src/smi_ingestion/support/AGENTS.md`, the contract (AC4 `observed`, R111, R124 to R128), and the R128 control test `test_read_without_published_at_keyword_adds_no_date_key`. R128 passes before and after the fix, because the keyword-free output did not change.
- Response: fixed.

Failing at `5237ded`: 7 failed, 142 deselected in 3.67 s. These are the 6 multi-post cases and the unit test, which fails with `ImportError: cannot import name 'subject_published_at' from 'smi_ingestion.support'`. The assertion lines that the multi-post cases print (`--tb=short`):

```
E   assert {'12345'} == {'"2025-01-01...00:00+00:00"'}            # post-a shows post-b's number (derivation-level first value)
E   assert {'["2026-06-0...0:00+00:00"]'} == {'"2025-01-01...00:00+00:00"'}   # post-a shows post-b's list
E   assert {'"2025-01-01...00:00+00:00"'} == {'null'}             # post-b borrows post-a's date
E   assert (503 == 200)                                           # 5,000-digit integer fails the driver decode
FAILED …[both_dated]
FAILED …[second_not_returned]
FAILED …[second_number]
FAILED …[second_list]
FAILED …[second_object]
FAILED …[second_integer-5000-digits]
FAILED …test_subject_published_at_binds_the_date_to_one_subject_and_text_only
```

The comments are mine. The `--tb=short` run did not print the case name next to each line, so I matched the lines to cases by their values.

Passing at `a7c72cd`:

- The new tests and the R111 controls: 9 passed, 140 deselected.
- The inspector, current, GF1, publications, knowledge-queries, graph, operational-reviews and current-comparison suites: 294 passed. `tests/test_graph.py` and `tests/test_operational_reviews.py` cover the out-of-scope copies, which are unchanged.

## New rows and their proof

| Row | Test |
| --- | --- |
| R124 | `test_multi_post_observation_items_carry_their_own_post_published_at[both_dated]` |
| R125 | `…[second_not_returned]` |
| R126 | `…[second_number]`, `…[second_list]`, `…[second_object]`, `…[second_integer-5000-digits]` |
| R127 | `test_subject_published_at_binds_the_date_to_one_subject_and_text_only` |
| R128 | `test_read_without_published_at_keyword_adds_no_date_key` |
| R111 (amended) | `test_real_candidate_observed_items_carry_stored_published_at[frozen\|current]`, unchanged and passing |

## Not changed (scope)

- `smi_review.quality.sources.published_at` and `smi_knowledge.graph.store._support` still hold their own copies of the rule (Q2; logged in `harness/backlog.md`).
- `smi_knowledge/store.py:398` and `:464`, and `smi_ingestion/retrieval/candidates.py:_within_publication_window` (Q2).
- The `value` of a returned assertion entry is still decoded by the driver as before. A tampered huge integer in a cited assertion `value` is pre-existing and outside this finding.

## Checks

- Static checks, run directly. The guard stops `tools/check.py --static` before the other tools, as in earlier rounds.
  - ruff on `src`, `tests` and `tools`: all checks passed.
  - mypy on the 4 changed product files: no issues.
  - import-linter: 11 contracts kept.
  - `check_docs.py`: links, ERD, symlinks and freshness passed.
  - `check_client.mjs`: 117 keys, 121 references.
  - Node: 68 passed.
- Guard: `tools/check.py --static --base 8761748` reports the same 9 diagnostics as S10-r1-fix, and no other diagnostics. They are 7 PROTECTED_CHANGE (AGENTS.md, including `src/smi_ingestion/support/AGENTS.md`, which is on the contract's protected-change list per S10-Q9), plus `tests/test_review.py:384` TEST_CHANGE and `:394` ASSERTION_CHANGE (the approved line). No existing test, helper or fixture at the ticket base was edited.
- Focused managed run at `a7c72cd` (`implementor-20261127135947-53956`): **1225 passed**, 0 failed. It covered all S10 files, `test_review`, `test_client_foundation`, `test_h3_registries`, `test_h3_docs_freshness`, `test_cli`, `test_campaigns`, `test_current_comparisons`, `test_evidence_sets`, `test_publications`, `test_knowledge_queries`, `test_graph` and `test_operational_reviews`.
- Recorder at `a7c72cd`, label S10-r2-fix, base `8761748e049098b66ea1279e871ea9cefd6d027e`, managed run `implementor-20261127141017-64016`.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/a7c72cdafca2-1795756220653846000-173ab84db4024d3c8e259c8a2a7235e9.json`.
  - Wrapper child code 1 (`CHECK_FAILED`). Record `valid: true`, `exit_code: 1`, stages `{node: not_run, python: not_run}`. The only diagnostics are the 9 above.
- Full serial managed pytest at `a7c72cd`: managed run `implementor-20261127141036-64557`, `uv run --locked pytest -q --tb=short`. Result: **4791 passed**, 0 failed, 0 errors, in 3696.54 s (1 h 1 min 37 s). Wrapper exit 0. The run was not stopped. That is 8 tests more than the 4783 of S10-r1-fix: the 6 multi-post cases, the unit test and the R128 control.
