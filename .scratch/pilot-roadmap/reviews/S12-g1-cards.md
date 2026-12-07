# S12 holdout-gate cards (round 1). Decide each. Short rules in ASD-STE100.
Context: the hidden tests found places where the contract is silent and the implementation chose. Choose the rule.

## S12-GC1 — A head above the client safe-integer bound
Facts: `expected_head` is an integer of at least 1. The client parser accepts only safe integers (up to 9,007,199,254,740,991) in `error.expected_head` and `error.current_head`. Today a stale head of 10^400 gives HTTP 409 `brief_version_conflict` and echoes 10^400 in `error.expected_head`. The client cannot read that error body. A stored count already has the same bound.
(a) Refuse an `expected_head` above 9,007,199,254,740,991 with HTTP 400 `invalid_request`, and save nothing.
(b) Keep the 409 and echo the value.
Proposal: (a).

## S12-GC2 — Shape of `source_coverage` in the result statement (AC7)
Facts: AC6 puts the bound fields under `coverage.retrieval`. The result statement `source_coverage` today returns the same object as `data.coverage`.
(a) State this in the contract: `result_statement.source_coverage` equals `data.coverage` (the retrieval fields stay under `retrieval`).
(b) Flatten the bound fields into `source_coverage`.
Proposal: (a).

## S12-GC3 — The R8 receipt
Facts: AC4 lists four receipt keys for R8: `status`, `regeneration_request_id`, `successor_shortlist_id`, `reason`. The implementation adds a fifth key `disposition` (same shape as in R5 and R7), because the successor can be `not_recorded`.
(a) State five keys in the contract, with `disposition`.
(b) Remove `disposition` from the R8 receipt.
Proposal: (a).

## S12-GC4 — Where the R7 path is shown
Facts: AC9 says the shortlist read "includes `retry_discovery_admission` with the R7 path". Today `allowed_actions` holds the name, and `data.links.retry_discovery_admission` holds the R7 path.
(a) State this in the contract: the name in `allowed_actions`, the path in `data.links.retry_discovery_admission`.
(b) Put the path in `allowed_actions`.
Proposal: (a).
