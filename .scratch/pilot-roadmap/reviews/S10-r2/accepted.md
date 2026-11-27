# S10 round 2: accepted findings

Tally (reviews/S10-r2/tally.txt): C1 REAL x3 MAJOR (Validator MAJOR). C3, C4, C5, C7 REAL x3 MINOR; C6 REAL x2 + Validator NOT REAL -> MINOR; C2 and C8 REAL x2 + one PRODUCT DECISION, MINOR.
Harness v2.1 4.2: round 2 corrects only accepted MAJOR and BLOCKER findings. C2-C8 are recorded as known issues (reviews/S10-known-issues.md), not corrected.
Round 1 verification (reviews/S10-r2/verify-r1.md): 12 FIXED, 1 PARTIAL (S10-R1-C6 -> C3, MINOR, known issue).

SERIES RULE (v2.1 4.2): S10-R1-C1 and S10-R2-C1 are the same class (the source of an observed item's `published_at`) in the same files (src/smi_ingestion/support/reader.py, src/smi_campaigns/reads.py). The correction must change the method: bind the date to the item's own subject with one shared rule (the repository already has one: `smi_review.quality.sources.published_at(member, subject_id)`, and `tests/test_graph.py:308`); do not add one more derivation-level variant.

## S10-R2-C1 — `published_at` of an observation that holds several posts is one post's date, shown on every observed item (tally MAJOR / Validator MAJOR / ticket MAJOR)
Fact: `src/smi_ingestion/support/reader.py:330-333` takes the first observed `published_at` of the whole derivation (`ORDER BY id LIMIT 1`, no entity condition); `src/smi_campaigns/reads.py:398` copies it to every item. Real input: the installed TikTok web profile and Bright Data posts mappers put several posts in one observation, and `prepare_current_comparison` takes any published observation.
- Behaviour (binding: AC4 `observed`, AC4 Separate dates, S10-R1-C1):
  - For each returned `available` member, each `observed` item has `published_at` equal to the stored value of the `published_at` field assertion with `state: "observed"` of the item's own subject, in the member's derivation. The item's own subject is the `entity_id` of the item's assertion (`subject_id` in the `IngestedEvidence.read` assertions).
  - When that subject has no such assertion, the value is null, also when a sibling subject of the same observation has one. This applies in both comparison modes.
  - Non-binding: when one subject has several observed `published_at` values that differ, give null, as `smi_review.quality.sources.published_at` does.
- Layers:
  - (1) `IngestedEvidence.read(..., published_at=True)` in `src/smi_ingestion/support/reader.py` replaces the derivation-level `LIMIT 1` query with a per-subject value, read under the same purpose check. Non-binding shape: put `published_at` on each returned assertion entry, only with the keyword. Output without the keyword stays unchanged for every existing caller.
  - (2) `src/smi_campaigns/reads.py:_values` uses the date of the item's own subject.
  - (3) Same change: the docstring of `reader.py:249-253`, `docs/local-review.md:527`, the contract AC4 `observed` sentence ("that observation's" becomes "the item's subject's") and R111 plus a new row.
- Failing test first: `tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at`, parametrized `both_dated` and `second_not_returned`.
  - Input: `current_campaign(stack)`, then one observation with entities `ExternalKey('test','public','account','multi-account')` (field `handle`) and posts `post-a` and `post-b`. Each post has `author_account` (the account dict), `caption` and `published_at` (`2025-01-01T00:00:00+00:00` and `2026-06-06T00:00:00+00:00`). In case 2, post-b's `published_at` is `not_returned` with value None. Publish it with `KnowledgePublications.publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, ...)`, call `prepare(store, campaign)`, and inspect the candidate whose support holds that observation.
  - Expected: each item's `published_at` is the observed date of its assertion's own entity. The post-a item is `2025-01-01T00:00:00+00:00`. The post-b item is `2026-06-06T00:00:00+00:00` in case 1 and null in case 2.
  - Control: `test_real_candidate_observed_items_carry_stored_published_at` (frozen and current) passes unchanged. Its fixture support cites only content-entity assertions, and the current case adds the date on the cited entity.
- Scope: `IngestedEvidence.read` (keyword path only) and `_values`. Do not change support rows, `build_comparison`, historical membership or the other callers of `IngestedEvidence.read`.
