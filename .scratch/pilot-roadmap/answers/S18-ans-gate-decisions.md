# S18 plan-gate decisions (Answerer)
## S18-Q1
DECISION: a
RULE: Build the layout and camera by hand as SVG in repository modules, with one DOM element and an accessible name for each node, and record the spike result and this engineering decision.
WHY: The spike cannot get the library here, (b) needs protected tool changes, and DOM nodes serve keyboard and screen-reader access best.

## S18-Q2
DECISION: a (revises S17-Q1/Q3 "no graph command route" and test E39)
RULE: Add GC1 `POST /api/v1/graph/searches` as a command with a request ID and a source-free result `{status, search_id}`.
WHY: Without it the legacy form cannot be retired, as the spec requires.

## S18-Q3
DECISION: a
RULE: Add GR1 `GET /api/v1/graph/searches/{search_id}` with the source-free header (created time, producer, method versions, query result ID, synthetic flag, saved filters).
WHY: Parity with the legacy page; no facts are dropped.

## S18-Q4
DECISION: a
RULE: On each freshness trigger, read the seed and each open branch again from the first page up to the applied page count under a new generation, and replace the old membership at once.
WHY: Withdrawals inside branches disappear without user action (S18-A05); the client bounds limit the cost.

## S18-Q5
DECISION: approve the listed values
RULE: Use 24 open branches, 8 pages per branch and for the seed, 2,000 held entity IDs, 2,000 held relationship IDs, list page 50 and camera scale 0.1 to 4, and keep geometry only in screen memory.
WHY: Bounded cost, and the client rules forbid browser storage.

## S18-Q6
DECISION: a
RULE: Register the two graph kinds into the shared `workspace.mjs` inspector through `registerInspectorKind`, and keep `workspace.mjs` free of graph imports.
WHY: The spec says the shared inspector owns the kinds.

## S18-Q7
DECISION: b
RULE: After parity, `POST /knowledge/graph` returns 404, `GET /knowledge/graph` serves the new screen, and `GET /knowledge/graph/{id}` redirects (303) to `/knowledge/graph?search={id}` with no legacy view.
WHY: The legacy view is removed, and old bookmarks stay valid, as in S15-Q8.

## S18-Q8
DECISION: a
RULE: GC1 refuses `captured_from` and `captured_to` longer than 40 characters before the owner call.
WHY: New searches cannot make the oversized echo; old ones stay as a recorded known issue.
