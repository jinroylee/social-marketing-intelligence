# S23 known issues (MINOR, left open at close)

Source: the focused Validator check of the round 1 corrections (reviews/S23-r1check/validator-vote.md; head 85040188). Both need a damaged stored method field that no producer writes.

## V1 — an unreadable method field hides `assessment_input_changed` (MINOR, synthetic; new in the C2 fix)
- Where: `src/smi_monitoring/engagement/store.py:248` (`_read`: `_fixed_fields_readable` gates the whole evaluation branch, so the digest comparison does not run).
- Effect: with an unreadable stored `name`, `significance` or `uncertainty` and a changed input, the read gives comparison null and limitations `[]`; it should keep `["assessment_input_changed"]` (AC6, G20). Before the C2 fix the limitation showed.
- Correction hint: evaluate whenever the definition is readable and set only `comparison` to null for the unreadable field.

## V2 — the C2 docs sentence says more than the code does (MINOR, synthetic; doc drift)
- Where: `docs/monitoring.md:437`.
- Effect: the sentence on the withheld comparison lists keys that stay readable in cases where V1 hides one.
- Correction hint: fix with V1 or narrow the sentence.

Decision S23-D12 (coordinator): known issues, not fixed in S23 (the same pattern as S22 V1 to V4); no further review round.
