# S10 round 3 — hunt L4 (contracts and drift)

Range: `git diff 88dc5235a2a9 a7c72cdafca2 -- src tests tools docs pyproject.toml implementation-roadmap`, in TREE at 10fd76a.
Probe file: OUT/scratch-L4/test_probe_l4.py (logs: OUT/scratch-L4/probe1.log, probe2.log). I ran it through the managed review wrapper:
`dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider OUT/scratch-L4/test_probe_l4.py [-k unselected]`

Three candidates. All are MINOR (known-issue class under harness v2.1 4.2). I found no MAJOR or BLOCKER.

---

## S10-R3-L4-1 — doc-drift — MINOR

- **Files:** `src/smi_ingestion/support/reader.py:248` (docstring summary), `src/smi_ingestion/support/AGENTS.md:5` ("Read pinned IDs"), `src/smi_ingestion/support/AGENTS.md:25`, `docs/evidence-sets.md:9-12` ("reads ... by exact IDs"; "`read` validates the explicit `SupportReference` membership ... It returns the support that the process or display policy filters").
- **Expected:** these interface descriptions say that `IngestedEvidence.read` reads only the exact selected (pinned) IDs. Contract AC4 permits the date to come from "the item's subject's `published_at` field assertion ... in the member's derivation", so the behaviour is allowed. The interface docs must still say that the keyword path reads values outside the nomination.
- **Actual:** with `published_at=True`, `reader.py:334-339` reads `field_assertions` of the nominated derivation by `entity_id` and `field='published_at'`. It does not filter by `reference.assertion_ids`. It then returns those stored values on the selected entries. The docstring summary line, AGENTS.md:5 and docs/evidence-sets.md still describe an exact-ID read. AGENTS.md:25 says only "adds that date to each returned assertion entry by its `subject_id`". It does not say that the date assertion does not have to be selected or published.
- **Reproduction** (real input: the documented `KnowledgePublications.publish` path through the test helper `multi_post_observation`; the frozen fixture in the tree shows the same, because its support cites only `author_account` and `caption`):
  ```
  [unselected] selected ids ('188654c8-f66f-46a3-b5ee-8bb1be66c54f',) published_at assertion ids ['a0c1eed7-786e-4581-8adf-1db84ae49874', 'ce17371c-fe64-47bc-a892-b930dd73a6e4']
  [unselected] returned [('188654c8-f66f-46a3-b5ee-8bb1be66c54f', 'caption', '2025-01-01T00:00:00+00:00')]
  [frozen] support rows: author_account / caption of 7549049550934166804 only; item caption 7549049550934166804 2025-09-12T04:07:52+00:00
  ```
  A reference that holds only the post-a caption returns a value from a `published_at` assertion that is not in `assertion_ids`.
- **Instances:** the four doc locations above. This round rewrote the code path (`reader.py:333-339`) and the docstring paragraph, but not the summary line or AGENTS.md:5.
- **PRE-EXISTING:** no. At 8761748 there is no `published_at` keyword, and the exact-ID text was true. The keyword was added in S10 (093622d) and rewritten in this range.

---

## S10-R3-L4-2 — registry-drift / doc-drift — MINOR (synthetic divergence)

- **Files:** `src/smi_ingestion/support/AGENTS.md:25` ("`subject_published_at` ... is the one rule for the source publication date of a subject"), `src/smi_ingestion/support/dates.py:9-22`, compared with `src/smi_review/quality/sources.py:16-24` (`published_at(member, subject_id)`), `src/smi_knowledge/graph/store.py:156-161` (`_support`, `source_published_at`), `src/smi_knowledge/store.py:398` and `:464` (`read_interpretations` `published_at`).
- **Expected:** AGENTS.md:25 says that there is one rule. The round-2 accepted correction (S10-R2-C1 series rule) asked for "one shared rule (the repository already has one: `smi_review.quality.sources.published_at`) ... do not add one more ... variant". Constraint S10-R2-Q1 says that a non-text stored value is shown as null.
- **Actual:** the correction added a second subject-date rule with different semantics. The two existing ones were left in place:
  - `smi_review.quality.sources.published_at` and `smi_knowledge.graph.store._support` return a non-text observed value unchanged.
  - `subject_published_at` returns `None` for the same value.
  - `smi_knowledge.store.read_interpretations` (pre-existing) still takes the first observed `published_at` of the whole member, with no subject binding. This is the same sibling-borrow class as S10-R2-C1, but the inspector does not render it (`reads.py:_values` does not copy interpretation `published_at`).
- **Reproduction** (synthetic for the divergence: the installed adapters write only text dates; `tiktok_keyword` requires `isinstance(create_time, str)`, and `bright_data._published_at` returns `str | None`):
  ```
  [rules] subject_published_at -> None | smi_review.quality.sources.published_at -> 12345
  ```
  The input is `[{'subject_id': 's', 'field': 'published_at', 'state': 'observed', 'value': 12345}]`.
- **Instances:** sources.py:16, graph/store.py:156, knowledge/store.py:398, knowledge/store.py:464 (the last two are PRE-EXISTING and outside the range). The AGENTS.md "one rule" sentence is in the range.
- **PRE-EXISTING:** the AGENTS.md claim and `dates.py` are new (no). The other rules exist at 8761748 (yes).

---

## S10-R3-L4-3 — test-drift (test that asserts the implementation's reading, not the contract) — MINOR

- **Files:** `tests/test_workspace_inspector.py:1214` (`assert by_entity.get('multi-account', {'null'}) == {'null'}`) and `tests/test_workspace_inspector.py:927-930, 958` (`stored_published_at` and its use in `test_real_candidate_observed_items_carry_stored_published_at`).
- **Expected:**
  - Contract R124 and R125: "account items null". The test must produce an account item for this clause to have an effect.
  - Contract R111 (round 2 text): "each observed item ... has `published_at` equal to the stored value of its own subject".
- **Actual:**
  1. The candidate support of the R124 fixture never cites the account's `handle` assertion. Its support rows are only the `author_account` assertions of post-a and post-b. Thus `by_entity.get('multi-account', {'null'})` always takes the default, and the "account items null" clause of R124 and R125 is not tested on the inspector path.
  2. The R111 test at line 958 asserts, for every observed item, `item['published_at'] == stored_published_at(db, observation_id)`. That helper is the old observation-wide rule: the first observed `published_at` by assertion ID, over all derivations, with no subject. This assertion passed on the round-1 code that S10-R2-C1 rejected. On a multi-post observation it disagrees with the contract.
- **Reproduction** (real input: the documented publish/prepare path):
  ```
  [multi] support rows: [{"field": "author_account", "native_id": "post-a"}, {"field": "author_account", "native_id": "post-b"}]
  [multi] item author_account post-a 2025-01-01T00:00:00+00:00
  [multi] item author_account post-b 2026-06-06T00:00:00+00:00
  [multi] observation-level helper stored_published_at = 2026-06-06T00:00:00+00:00
  ```
  - No `multi-account` item exists.
  - The R111 helper returns post-b's date for the observation. If the R111 line-958 check ran on this observation, it would fail on the correct post-a item.
- **Mitigation:** the subject binding is still covered elsewhere. `test_multi_post_observation_items_carry_their_own_post_published_at` (post-a and post-b, `second_not_returned`) and the unit test `test_subject_published_at_binds_the_date_to_one_subject_and_text_only` fail on the old code. For this reason the finding is MINOR.
- **PRE-EXISTING:** no. Both tests were added in S10: line 1214 in this range, and line 958 in round 1, not changed in this round.

---

## Probes run and nothing found

- **Emitters and consumers of the new per-entry `published_at`:** `git grep published_at -- src`. The only `published_at=True` caller is `src/smi_campaigns/reads.py:376`. It reads `item['published_at']` at :398. No consumer reads the removed member-level key, and the client `workspace.mjs:61` reads the per-item key.
- **Existing callers of `IngestedEvidence.read`:** `smi_knowledge/publications/store.py` (6 calls), `queries/store.py:187` and `smi_knowledge/store.py:159,177`. None passes `published_at`. The output without the keyword is unchanged (R128 test; the code path is untouched outside `if published_at:`).
- **Same subject, equal second observed date** gives the value. **Differing second date** gives null (probe1 `[equal]` and `[differ]`). **Non-text and 5,000-digit values** are covered by the range tests, and the CASE/`jsonb_typeof` query does not decode them.
- **Purpose check:** the date query runs only in the permitted-member branch (`reader.py:323-339`), under the caller's purpose (display from reads.py).
- **Docs:** `docs/local-review.md:527` matches the code (own subject, differing values give null, non-text gives null). `src/smi_ingestion/support/CLAUDE.md` is a relative symlink to `AGENTS.md`. The export list `__all__` matches `__init__.py` imports.
