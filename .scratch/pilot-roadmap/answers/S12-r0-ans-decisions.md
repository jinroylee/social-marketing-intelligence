# S12 round-0 Answerer decisions

## S12-G1
DECISION: (a).
RULE: Refuse a criterion `id` longer than 100 code points at the write with a validation error, and never cut it.
WHY: Same rule as S12-Q3; an ID is a short key, and 100 is easy to raise later.

## S12-G2
DECISION: (a).
RULE: The comparison read sends the criteria one time at the top, each candidate refers to a criterion by its ID, and the candidates come in pages (1 to 50, default 20) in rank order; with the largest valid input, each page must stay at or below 1 MiB, so lower the maximum page size if 50 does not fit.
WHY: The person sees every candidate through the pages, and no criterion bound changes.

## S12-G3
DECISION: (a).
RULE: The exact brief read lists at most the newest 20 interpretation outcomes, newest first, with the count of all outcomes and a flag when it lists fewer, and a paged read (1 to 50, default 20, newest first) returns the full history.
WHY: No request is refused, and the read stays bounded; a limit on outcomes is easy to add later if storage needs it.

## S12-G5
DECISION: (a).
RULE: A save request without `payload.confirmed` true returns HTTP 400 with the error code `invalid_request` and the `reason` key `human_review_acknowledgement_required`, and saves nothing.
WHY: A request that saves nothing is not a success, and this uses the S12-Q2 error form.
