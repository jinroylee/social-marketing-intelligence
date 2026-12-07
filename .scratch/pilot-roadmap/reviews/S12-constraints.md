# S12 constraints (neutral; binding decisions of the plan gate)

- S12-Q1: Retire the current-knowledge-base journey routes and forms, keep only the frozen-dataset comparison form on a small old page, and open its result in the new comparison screen.
- S12-Q2: A refused campaign command returns an existing generic error code plus a `reason` key from a closed, documented list of campaign codes, and the shared code registry does not change.
- S12-Q3: Enforce the bounds of (a) on each brief write at the API, refuse a longer value or a longer list with a validation error (never cut the input), and bound any other brief list so that an exact brief read always stays at or below 1 MiB.
- S12-Q4: Add paged reads for brief history and shortlist history with a page size of 1 to 50 (default 20), and do not change the S10 overview.
- S12-Q5: Add a route on the shortlist ID that records the missing admission only when its state is `not_recorded`, returns the current state with no change in all other states, and never makes a second admission.
- S12-Q6: An unselected model input is a comparison candidate that is an actual input of the result (coverage or ranking) but is not in the selection; its withdrawal makes coverage and the ranking assessment unavailable or `review_required`, and the selected items do not change.
- S12-Q7: S12 adds no agent tool, only a human can confirm a recommendation, and S14 and S15 own the tools.
- S12-Q8: Each request must name the method (`deterministic` or `ranked`) that the person chose, and the server has no default method.
- S12-Q9: Cut text to 500 code points in governed reads and to 2,000 code points in source-free reads, and mark each cut value as truncated.
- S12-Q10: The save command stores a recommendation only when a human actor sends it with `payload.confirmed` true; without that flag nothing is saved, and an agent or automation caller can never set it.
- S12-X1: The exact brief read (`GET /api/v1/briefs/{id}`) returns `original_input` in full (up to 20,000 code points) with no cut and no truncated mark, and the S12-Q9 cut rule applies to all other text.
- S12-G1: Refuse a criterion `id` longer than 100 code points at the write with a validation error, and never cut it.
- S12-G2: The comparison read sends the criteria one time at the top, each candidate refers to a criterion by its ID, and the candidates come in pages (1 to 50, default 20) in rank order; with the largest valid input, each page must stay at or below 1 MiB, so lower the maximum page size if 50 does not fit.
- S12-G3: The exact brief read lists at most the newest 20 interpretation outcomes, newest first, with the count of all outcomes and a flag when it lists fewer, and a paged read (1 to 50, default 20, newest first) returns the full history.
- S12-G5: A save request without `payload.confirmed` true returns HTTP 400 with the error code `invalid_request` and the `reason` key `human_review_acknowledgement_required`, and saves nothing.
- S12-E57: Synthetic support never counts in a successor; when the only support for a criterion is synthetic, the successor lists the criterion as `unknown` and the read states that synthetic support was excluded, and row E57 is tested with non-synthetic published interpretations made by the normal ingestion and publication owners.
- S12-E39: The test seam that fails an admission counts calls over the whole server life (1-based). Row E39 server 1 fails the first and the second admission call (`fail_calls` {1, 2}), so that R5 and the second brief both end `not_recorded`.
- S12-L: Run S12 in the full lane.
