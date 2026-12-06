# S12 round-0 cards (gaps that need a product decision). Decide each. Short rules in ASD-STE100.
Context: S12 adds the public /api/v1 campaign journey. Every response must be at most 1 MiB (1,048,576 bytes) and answer HTTP 200 for a valid request. Decided already: brief text bounds are refused above the bound, never cut (S12-Q3); the exact brief read returns `original_input` in full (S12-X1).

## S12-G1 — Bound on criterion IDs
A criterion `id` has no length bound. One criterion with an ID of 600,000 characters makes the saved brief and its repeated structured profile larger than 1 MiB, so the exact read fails.
(a) Refuse a criterion `id` longer than 100 code points at the write, with a validation error.
(b) Use another bound (state it).
Proposal: (a).

## S12-G2 — A comparison larger than the response cap
A brief with 50 criteria of 500 characters each, compared with 100 creators, needs more than 1 MiB when every candidate repeats the criterion labels.
(a) Send the criteria once at the top of the comparison read; each candidate refers to a criterion by its ID. Page the candidates (1 to 50, default 20) so that every page stays below 1 MiB.
(b) Cut the number of candidates in a comparison to the number that fits, and mark the read truncated.
(c) Lower the bounds of the criteria so that all fit.
Proposal: (a).

## S12-G3 — Interpretation history in the exact brief read
Each interpretation request saves one outcome, and there is no limit. 30,000 requests for one brief make the exact brief read larger than 1 MiB.
(a) The exact brief read returns at most the newest 20 interpretation outcomes, with a count of all outcomes and a flag when it lists fewer. The full history stays readable by a paged read (1 to 50, default 20).
(b) Refuse a new interpretation request when a brief already has 1,000 outcomes.
(c) Both (a) and (b).
Proposal: (a).

## S12-G5 — Response to a save with `confirmed: false`
Decided already: without `payload.confirmed` true, nothing is saved. The response is not decided.
(a) HTTP 400 with the error code `invalid_request` and the `reason` key `human_review_acknowledgement_required`.
(b) HTTP 200 with a receipt that says `not_saved` and the same `reason`.
Proposal: (a); a request that saves nothing is not a success.
