# Vote C7 (claude-2)

Vote: NOT REAL
Severity: MINOR

Evidence:
- Behaviour reproduced at pinned HEAD 9b654802: `graph-state.mjs:325` `errorRetry` maps `not_found` to `reload` even when the
  retry kind is `same-read`, and the server emits exactly that envelope (`graph_routes.py:100` PR and `:203` GR1:
  `ApiFault(NOT_FOUND, 404, RETRY_SAME_READ)`; baseline 6ae04fc `graph_routes.py:93` also emits it). Own run:
  `node --test --test-name-pattern=E111 tests/client/graph-state.test.mjs` (cwd OUT/probe-C7-claude-2, no source writes):
  "✔ E111 400 and 404 offer reload; 503 and a lost read offer retry" and
  "✔ S18-GF4 E111 E37 the first seed read: 404 offers reload ...". The test feeds errorEnvelope('not_found','same-read') -> 'reload'.
- But the claim that this is an "undocumented exception" is wrong. The contract itself requires it:
  S18-contract.md E111 (AC5 R8): "PR answers 400 `invalid_request` (retry kind `new-human-request`) for a branch; 404 `not_found`;
  503 (`same-read`); a lost read; the same answers for the first seed read | 400 and 404: `reload` offered, no `retry`;
  503 and lost: `retry` offered; for the first seed read before F11: the error state F4 with the same control (S18-GF4)".
- The intent behind S18-G16 says the same: contract-gaps gap 16 names "non-retryable ones (`invalid_request` with
  `new-human-request`, 404 `not_found`)" as the cases that must NOT get Retry; G16 was the fix for that gap.
- So the implementation follows the acceptance edge case E111 and the G16 intent. The only defect is a wording tension in
  the contract: R8's general sentence ("`retry` when the retry kind is `same-read`") does not name the 404 exception that
  E111 states, because the server labels 404 `same-read`. That is a contract/doc wording nit, not a behaviour that differs
  from the contract; the code comment at :324 even cites E111. If the lead treats it as anything, it is a MINOR doc
  clarification of R8, not a code change (changing the code to Retry would break E111).
- Practical effect: either control re-reads; Reload on an unknown/foreign search is the more honest recovery offer.

{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
