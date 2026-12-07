# S12 holdout-gate Answerer decisions (round 1)

## S12-GC1
DECISION: (a).
RULE: Refuse an `expected_head` above 9,007,199,254,740,991 with HTTP 400 `invalid_request`, and save nothing.
WHY: The client must always be able to read the error body, and a stored count already has the same bound.

## S12-GC2
DECISION: (a).
RULE: The contract states that `result_statement.source_coverage` equals `data.coverage`, with the retrieval bound fields under `retrieval`.
WHY: One coverage shape in all places is easier for clients and keeps AC6.

## S12-GC3
DECISION: (a).
RULE: The contract states five keys for the R8 receipt: `status`, `regeneration_request_id`, `successor_shortlist_id`, `reason` and `disposition`, with `disposition` in the same shape as in R5 and R7.
WHY: The person must see when the successor is `not_recorded`, and the receipts stay consistent.

## S12-GC4
DECISION: (a).
RULE: The contract states that the shortlist read puts the action name `retry_discovery_admission` in `allowed_actions` and the R7 path in `data.links.retry_discovery_admission`.
WHY: Names in actions and paths in links is a clear split, and it meets AC9.
