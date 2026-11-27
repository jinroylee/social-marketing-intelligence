# S10 round 2 correction: neutral change summary

Base of this round: `a0a0523`. Ticket base: `8761748`. Finding: S10-R2-C1. Decision: S10-R2-Q1.

## Product code

- `src/smi_ingestion/support/dates.py` (new): `subject_published_at(assertions, subject_id)`. It returns the common value of the subject's `published_at` assertions with state `observed` when every one of them is text. Otherwise it returns `None`: no such assertion, values that differ, or a value that is not text.
- `src/smi_ingestion/support/__init__.py`: exports `subject_published_at`.
- `src/smi_ingestion/support/reader.py`, `IngestedEvidence.read(..., published_at=True)`:
  - Each returned assertion entry of a permitted member has `published_at`, from `subject_published_at` for that entry's `subject_id`.
  - The query reads the `published_at` assertions of the entries' subjects in the nominated derivation. It decodes a value only when `jsonb_typeof(value)` is `string`, and otherwise passes `None`.
  - The member-level `published_at` key is removed. Without the keyword the output is unchanged. The docstring is updated.
- `src/smi_campaigns/reads.py`, `_values`: each observed item takes `published_at` from its own assertion entry.

## Tests (new tests in `tests/test_workspace_inspector.py`; no test, helper or fixture that exists at the ticket base was edited)

- `test_multi_post_observation_items_carry_their_own_post_published_at`: cases `both_dated`, `second_not_returned`, `second_number`, `second_list`, `second_object` and `second_integer-5000-digits`. The helper `multi_post_observation` builds one current-knowledge observation of an account and two posts.
- `test_subject_published_at_binds_the_date_to_one_subject_and_text_only`.
- `test_read_without_published_at_keyword_adds_no_date_key`.

## Docs and contract

- `docs/local-review.md`: the observed `published_at` sentence (the item's own subject, text values only).
- `src/smi_ingestion/support/AGENTS.md`: one paragraph on `subject_published_at` and the keyword.
- `.scratch/pilot-roadmap/contracts/S10-contract.md`: the AC4 `observed` sentence, R111, and new rows R124 to R128.
- `.scratch/pilot-roadmap/reviews/S10-constraints.md`: copied from the control checkout (ends with S10-R2-Q1).
