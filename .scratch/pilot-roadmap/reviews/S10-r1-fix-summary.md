# S10 round 1 correction: neutral change summary

Base of this round: `170e390`. Ticket base: `8761748`. Findings S10-R1-C1 to S10-R1-C13.

## Product code

- `src/smi_ingestion/support/reader.py`
  - `IngestedEvidence.read` has a new keyword `published_at` (default `False`). When it is `True`, each permitted member has `published_at`. Its value is the stored value of the first (by ID) `published_at` field assertion with state `observed` in the nominated derivation, or `None`. Without the keyword the result is unchanged.
  - `IngestedEvidence.validity` lists a policy expiry only when the policy permits display and retention.
- `src/smi_ingestion/evidence_sets/reader.py`
  - New public method `EvidenceSetReader.check_dataset(dataset_id, actor, *, include_synthetic, connection)`. It raises `evidence_set_not_found`, `synthetic_evidence_excluded` or `evidence_set_incomplete`, and reads no member or value. `validity` calls it.
- `src/smi_campaigns/reads.py`
  - `_values` takes `published_at` from `IngestedEvidence.read(..., published_at=True)`.
  - `read_candidate_evidence` reads `KnowledgeQueries.validity` before the ingestion validity. `display_ids` holds only the returned members whose interpretations are all supported.
  - For a frozen-dataset candidate with zero members, `read_candidate_evidence` calls `EvidenceSetReader.check_dataset`. A synthetic dataset gives the withheld `restricted` / `synthetic_evidence_excluded` result, and a manifest mismatch gives the withheld `unavailable` result.
  - `_decode` gives unreadable for a decoded value nested deeper than `STORED_DEPTH = 32`.
  - `_readable_body` requires a judgment `reason`, when present, to be a string.
  - `campaign_page` marks an item unreadable exactly when `_readable_brief(document)` is false.
- `src/smi_review/workspace.py`
  - `excerpt` is an iterative walk. Its cut rule depends on the path. String entries of human-text lists are cut, and the holding object lists the list key in `truncated_fields`. A `reason` is cut only inside a `judgments` or `conflicts` list. `*_ids` lists, `unknowns`, `product_ids`, `known_accounts` and `truncated_fields` are not cut.
  - `source_link` requires a non-empty `hostname`.
- `src/smi_review/api/contracts.py`
  - `owner_metadata_valid` returns `False` when `checked_at` or an expiry cannot convert to UTC, or when `checked_at + 300 s` overflows.
  - New constant `MAX_DISPLAY_AGE_SECONDS = 300`. `PresentationSettings` and `compose_governed` use it.
- `src/smi_review/views.py` and `src/smi_review/app.py`
  - `views.page` and `ReviewApp.page` have a keyword `translated` (default `False`). With `translated=True`, the body has no English workflow notice and is wrapped in `<div class="workspace-content">` without `lang="en"`. `GET /` uses `translated=True`.
- `src/smi_review/static/review.css`
  - `.workspace-content` has the same layout rules as `.legacy-content`.
- `src/smi_review/static/client/workspace.mjs`
  - `governedState` returns `'unavailable'` for any availability other than `available`, `partial` and `review_required`. In that state the inspector renders the member list and no observed, derived, human or conflict values.
  - The campaign detail has a link to `/campaigns/{id}` with the label key `campaigns.openPage`.
- `src/smi_review/static/client/catalogs.mjs`
  - New key `campaigns.openPage` (EN and KO).

## Tests (all new tests; no test, helper or fixture that exists at the ticket base was edited)

- `tests/test_workspace_inspector.py`: `test_real_candidate_observed_items_carry_stored_published_at` (frozen, current), `test_revoked_or_expired_member_purges_body_permanently` (revoked, expired), `test_blocked_member_expiry_does_not_bound_deadline` (retention-denied, interpretation-withdrawn), `test_zero_member_candidate_of_synthetic_or_incomplete_dataset_is_withheld` (synthetic, manifest-mismatch, no-defect), `test_detail_cuts_human_text_in_lists_and_judgment_reason` (two cases), `test_deeply_nested_stored_document_is_unreadable_not_503` (3 tampers × depths 1,200, 3,000, 10,000), `test_excerpt_walk_returns_at_doubled_depth_in_bounded_time`, `test_index_marks_brief_with_damaged_criteria_unreadable` (two cases), and four new rows of `test_source_link_validation`.
- `tests/test_workspace_gf1.py`: `test_unconvertible_owner_time_is_withheld` (2 owners × 3 inputs).
- `tests/test_workspace_http.py`: `test_root_index_is_not_marked_english`.
- `tests/client/workspace.test.mjs`: "unknown availability shows the unavailable state" and "detail links to the campaign page that holds the comparison and recommendation actions".

## Docs and contract

- `docs/local-review.md`: the date source of `published_at`, the display-withdrawn and retention-loss body rule, the expiry rule, the dataset-check order, the excerpt path rule, the stored depth bound, the owner time conversion rule, the index brief rule, the unknown-availability view state, the marketer path from `/` to `/campaigns/{id}`, the translated `GET /` body, the source link host rule, and the S10 inspector as the installed governed consumer. The S10 row of the "Later consumer" table is removed.
- `docs/user-guide.md`: the path from `/` to the campaign page.
- `.scratch/pilot-roadmap/contracts/S10-contract.md`: the Excerpt bound definition, AC1, AC3, AC4 (observed dates, envelope order, source links), AC5 (expiries, composition), AC7 (display-withdrawn and retention loss), R51, and the new rows R111 to R123.
- `.scratch/pilot-roadmap/reviews/S10-constraints.md`: copied from the control checkout (ends with S10-R1-C2 and S10-R1-C4).
