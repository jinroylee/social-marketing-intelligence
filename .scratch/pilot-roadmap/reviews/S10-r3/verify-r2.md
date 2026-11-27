# Verification of S10-R2-C1 (round 3)

S10-R2-C1: FIXED

Head checked: code head `a7c72cdafca2` (review head `10fd76ae929e` has no src/tests/docs difference from it). Correction diff: `git diff 88dc5235a2a9 a7c72cdafca2 -- src tests docs` (7 files). Probe and logs: `OUT/scratch-verify/` (`test_probe_r2.py`, `probe-run2-stdout.log`, `named-pytest.txt`).

## Binding bullet 1: each `observed` item's `published_at` is the observed `published_at` of the item's own subject, in the member's derivation

- `src/smi_ingestion/support/reader.py:332-339`: inside the permitted-member branch (after the `can_{purpose}` check at :317-321), the query reads `field_assertions` `WHERE derivation_id=<reference.derivation_id> AND field='published_at' AND entity_id=ANY(<subjects of the returned entries>)`. Each returned entry then gets `published_at = subject_published_at(dates, f['subject_id'])`. `subject_id` is `f.entity_id` of the item's assertion (:296). The old derivation-level `ORDER BY id LIMIT 1` query and the member-level key are gone.
- `src/smi_ingestion/support/dates.py:9-22`: `subject_published_at` filters on `subject_id`, `field == 'published_at'` and `state == 'observed'`. It returns the common value only when every value is a `str`.
- `src/smi_campaigns/reads.py:376` (the only caller with `published_at=True`, found with `git grep published_at=True`) and `:398`: `'published_at': item['published_at']`, where `item` is the entry for that assertion ID (`:393-395`). Both modes go through this one `_values`. Only the derivation comes from a different place: `EvidenceSetReader.validity` for frozen and `IngestedEvidence.validity` for current (`reads.py:288-300`).
- Tests, through the managed wrapper (literal `-rA` output):
  ```
  PASSED tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at[both_dated]
  PASSED tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at[second_not_returned]
  PASSED tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at[second_number]
  PASSED tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at[second_list]
  PASSED tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at[second_object]
  PASSED tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at[second_integer-5000-digits]
  PASSED tests/test_workspace_inspector.py::test_real_candidate_observed_items_carry_stored_published_at[frozen]
  PASSED tests/test_workspace_inspector.py::test_real_candidate_observed_items_carry_stored_published_at[current]
  PASSED tests/test_workspace_inspector.py::test_subject_published_at_binds_the_date_to_one_subject_and_text_only
  PASSED tests/test_workspace_inspector.py::test_read_without_published_at_keyword_adds_no_date_key
  10 passed, 140 deselected, 1 warning in 4.92s
  ```
  (run `review-20261127155404-41792`). The control test passes unchanged in both modes.
- Gap in the named test, which my probe closes: the named test covers the current mode only. Also, in the real current comparison the support cites only the `author_account` assertions of post-a and post-b (my probe's `SUPPORT`/`PROBE current/*` lines), so the account item is never cited there. The test's `by_entity.get('multi-account', {'null'})` passes when the account item is absent.

## Binding bullet 2: null when the subject has no such assertion, also when a sibling has one, in both modes

Probe `OUT/scratch-verify/test_probe_r2.py`, run through the managed wrapper (`review-20261127155332-40683`, `12 passed, 1 warning in 10.71s`). It uses one observation with an account (`handle`) and posts post-a and post-b (`author_account`, `caption`, `published_at`). Frozen mode builds a frozen dataset and candidate like the tests' `big_candidate`, and it cites every assertion of the observation, the account `handle` included. Current mode uses the tests' `multi_post_observation`, with a real publish and `prepare`. The variants are changed with SQL (synthetic input). Literal output, as (entity, field, published_at):

```
PROBE frozen/both_dated: [account handle null], [post-a author_account|caption|published_at 2025-01-01T00:00:00+00:00], [post-b author_account|caption|published_at 2026-06-06T00:00:00+00:00]
PROBE frozen/b_not_returned:   post-a ... "2025-01-01T00:00:00+00:00" x3; post-b author_account null, caption null, published_at null; account null
PROBE frozen/a_undated_b_dated: post-a null x3; post-b "2026-06-06T00:00:00+00:00" x3; account null
PROBE frozen/b_non_text (12345): post-a "2025-01-01..." x3; post-b null x3; account null
PROBE frozen/a_two_differ (non-binding): post-a null x4; post-b "2026-06-06..." x3; account null
PROBE frozen/b_date_not_cited: post-a author_account/caption "2025-01-01..."; post-b author_account/caption "2026-06-06..."; account null
PROBE current/both_dated: [["post-a", "author_account", "2025-01-01T00:00:00+00:00"], ["post-b", "author_account", "2026-06-06T00:00:00+00:00"]]
PROBE current/b_not_returned: [["post-a", "author_account", "2025-01-01T00:00:00+00:00"], ["post-b", "author_account", null]]
PROBE current/a_undated_b_dated: [["post-a", "author_account", null], ["post-b", "author_account", "2026-06-06T00:00:00+00:00"]]
PROBE current/b_non_text: [["post-a", "author_account", "2025-01-01T00:00:00+00:00"], ["post-b", "author_account", null]]
PROBE current/a_two_differ: [["post-a", "author_account", null], ["post-b", "author_account", "2026-06-06T00:00:00+00:00"]]
PROBE current/b_date_not_cited: [["post-a", "author_account", "2025-01-01T00:00:00+00:00"], ["post-b", "author_account", "2026-06-06T00:00:00+00:00"]]
```
(The full frozen lines are in `probe-run2-stdout.log`. Above, they are shortened by entity.) The results are as follows:
- No date is borrowed in either direction.
- The account item is null in both modes.
- The date binds even when the subject's own `published_at` assertion is not cited (`b_date_not_cited`). This agrees with "in the member's derivation".
- The non-binding "differing values → null" also holds.
- S10-R2-Q1: a non-text value gives null (the probe uses `12345`, and the named test covers number, list, object and a 5,000-digit integer). The reason is that the query decodes only `jsonb_typeof(value)='string'` (`reader.py:335-336`).

## Layers

- (1) `IngestedEvidence.read(..., published_at=True)`: replaced by a per-subject value under the same purpose check (`reader.py:317-339`). The date is on each assertion entry, and the member-level key is removed. Without the keyword, the output is unchanged (`test_read_without_published_at_keyword_adds_no_date_key` PASSED: no key on the member or on the entries, and the entries are equal after the key is removed). Contract R128 is met.
- (2) `reads.py:_values:398`: uses `item['published_at']`. Done.
- (3) Docs and contract:
  - The `reader.py:250-255` docstring is updated.
  - `docs/local-review.md:527` now names "the item's own subject" and states the null cases.
  - `src/smi_ingestion/support/AGENTS.md:25` is added.
  - In `OUT/inputs/S10-contract.md`, the AC4 `observed` sentence (line 72) now says "the item's subject's" and states that a sibling date gives null. R111 says "its own subject". The new rows R124-R128 are present.
  - "Separate dates" (line 88) still holds: no fallback to another date.
- Scope: only `reader.py` (keyword path), `_values`, the new `dates.py` and the `__init__` export changed. No support rows, `build_comparison`, historical membership or other callers of `read` changed (diff stat).

## Other paths that still take a derivation-level or sibling date (outside the S10 inspector and outside this finding's scope; all unchanged since ticket base 8761748)

- `src/smi_knowledge/store.py:398` and `:464` (`KnowledgeStore.read` / `read_interpretations`): an interpretation's `published_at` is the first observed `published_at` among the member's assertions, with no subject condition. `reads.py:382` calls `read_interpretations`, but `_values` does not copy `published_at` into `derived.interpretations` (`reads.py:400-402`). So the inspector does not expose it. It is a residual of the same class for other consumers of those reads.
- `src/smi_review/views.py:342` (legacy HTML `evidence_panel`): the first observed `published_at` of the member. This is not the S10 inspector.
- `src/smi_review/quality/sources.py:73`: the member-level `published_at(member)` returns None when there is more than one subject, so it is safe.

## Notes (not blocking the verdict)

- Series rule: the correction adds a new shared rule `smi_ingestion.support.subject_published_at`. It does not reuse `smi_review.quality.sources.published_at` or `smi_knowledge.graph.store._support`. It is subject-level (not one more derivation-level variant), and the contract names it as the one rule. However, the repository now has three near-identical subject-date rules. Only the new rule is text-only: the other two do not check the type.
- Failing-first was not executed against `88dc5235a2a9`: the tree is read-only and the wrapper runs the review head. By code reading, the old `reader.py:330-333` (`ORDER BY id LIMIT 1` per derivation, copied to every item at `reads.py:398`) gives one date to all post-a and post-b items, so `both_dated` and `second_not_returned` would fail.
- The staged check record `S10-r2-fix-check-record.json` shows `exit_code: 1` with both stages `not_run`. `S10-full-suite.log` ends `4791 passed`. I did not rerun the full suite, as the brief says.
