# Vote C7 (voter claude-1)

Vote: NOT REAL
Severity: MINOR (only if a reader overrules E111; as filed, there is no defect)

Evidence:
- Own probe (OUT/probe-C7-claude-1/probe.mjs, via tests/client/graph-session.mjs Session at pinned HEAD), literal output:
  not_found same-read {"failed":"reload","retry":false,"reload":true}
  unavailable same-read {"failed":"retry","retry":true,"reload":false}
  invalid_request new-human-request {"failed":"reload","retry":false,"reload":true}
  So the observed behaviour is as the hunter describes: 404 not_found (same-read) offers Reload, not Retry.
- The server does emit 404 not_found with RETRY_SAME_READ (graph_routes.py:100 PR, :203 GR1), so the path is reachable.
- But the contract settles this exact case against the candidate. S18-contract.md E111 (bound to AC5 R8):
  "PR answers 400 `invalid_request` (retry kind `new-human-request`) for a branch; 404 `not_found`; 503 (`same-read`);
   a lost read ... | 400 and 404: `reload` offered, no `retry`; 503 and lost: `retry` offered; for the first seed read
   before F11: the error state F4 with the same control (S18-GF4)".
- The source of S18-G16, contract-gaps.md gap 16, names 404 `not_found` as one of the "non-retryable ones" that must
  stop offering retry. The G16 rule was written to remove Retry from 404, not to add it.
- The code comment at graph-state.mjs:324 cites E111 as the reason for the not_found exception, and
  tests/client/graph-state.test.mjs:120 checks E111 as written. The implementation follows the contract's
  acceptance row for this exact input.
- The R8 prose ("retry when the retry kind is same-read") and E111 do not agree word for word, because the server tags
  404 as same-read. The contract's specific acceptance row and the intent of gap 16 both choose Reload, so the cited
  requirement does not support the claim. If the lead thinks the R8/E111 wording needs a fix, that is a contract
  wording note, not an implementation defect.
{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
