# S12 known issues (accepted findings that were not corrected)

Source: review rounds 2 to 4 (harness v2.1 section 4.2: MINOR findings in rounds 2 and later are recorded, not corrected; 4.4: only MINOR findings open -> CLOSED WITH KNOWN ISSUES). Evidence: reviews/S12-r2/, S12-r3/ and S12-r4/ (candidates.md, claude-votes.md, validator-vote.md). Each item has a correction instruction in the validator-vote.md of its round.

## Round 4
- **S12-R4-C1 (MINOR):** the reply budget keeps a very large header value and makes the small values of the first item unreadable. A publication date with about 1,039,785 decimal places (R1 accepts it) makes the support manifest and the evidence of the first selected item show as unreadable on the shortlist read.
- **S12-R4-C2 (MINOR, synthetic SQL tamper):** when a list arrives as the unreadable value, the brief and result screens stop drawing (`decision-briefs.mjs`, `decision-results.mjs`).
- **S12-R4-C3 (MINOR, pre-existing):** a regeneration request that is refused still leaves a claimed request and a row in the action history.
- **S12-R4-C4 (MINOR, synthetic SQL tamper, pre-existing):** a stored decimal that is too large for a floating-point number makes the exact brief read fail.

## Round 3
- **S12-R3-C8 (MINOR, pre-existing, rare provider output):** model text that cannot be stored leaves an interpretation `in_progress` with no end.
- **S12-R3-C11 (MINOR, synthetic SQL tamper):** the screen has no text for `candidate_identity_unreadable` and shows "undefined".

## Round 2
- **S12-R2-C1 (MINOR):** very long publication dates (about 180,000 decimal places). After round 3 the reads no longer fail; the header values show as unreadable.
- **S12-R2-C4 (MINOR, synthetic):** native JSON owner loaders give 503 on an undecodable stored value.
- **S12-R2-C5 (MINOR, synthetic):** wrong-type nested profile fields stay readable.
- **S12-R2-C6 (MINOR):** the client splits product IDs when the user revises a brief.
- **S12-R2-C7 (MINOR, wording):** the AC2 R7 text differs from the behaviour.

## Parity checks after round 4 (reviews/S12-parity-check/)
- **S12-PC-F3 (MINOR, same as the retired page):** the inspector marks every caption "translation pending", not only captions outside the reviewer locale.
- **S12-PC2-F1 (MINOR):** `GET /api/v1/brief-options?catalog_id=%00` (a NUL character) gives 503 in place of 400 `invalid_request`.
- The parity checks also found and fixed a MAJOR parity gap (the brand, product and value choices of the new-campaign form) and weakened test assertions; both are corrected (S12-parity, S12-parity2).

## Gate and plan time
- The R14 `data.links` retry link appears only in the R5, R7 and R8 results (holdout gate 4).
- Round 1 MINOR findings that were corrected are not listed. Limits that the plan states are in reviews/S12-decided.md.
