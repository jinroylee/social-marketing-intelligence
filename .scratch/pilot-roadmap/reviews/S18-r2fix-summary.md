# S18 round 2 correction: summary of changes (neutral)

Base of the round: e389df91 (S18-r1fix code). Findings: reviews/S18-r2/accepted.md C1–C4. Decision: S18-R2-C2 (Answerer, option a). C5 (rejected) and C6 (known issue) are not changed.

| Commit | Kind | Change |
|---|---|---|
| 5a76f2be | note | `.scratch/pilot-roadmap/implementor/S18-stepback.md` |
| ffea7296 | test | C3: Enter and Space on each list row button; controls |
| d0577dbb | fix | C3: `graph.mjs` keydown handler; client AGENTS.md; `docs/client-review-checklist.md` |
| bb215c0a | test | C4: one-neighbour branch notices in EN and KO; controls |
| 47f66712 | fix | C4: `graph.mjs` `renderTargets`; fixtures without the root in branch memberships; R10 oracle held set; client AGENTS.md |
| 8fdc4e4b | test | C2: reducer and mounted tests; R10 and R9 checker oracles |
| 569ba219 | fix | C2: `graph-state.mjs` `withhold`; contract R1, R9 and AC15; ADR 0025; client AGENTS.md; two mutations |
| 1648e1d5 | test | C1: mounted, reducer and freshness tests; R10 checker oracle |
| f169479a | fix | C1: `freshness.mjs` `shorten`; `graph-state.mjs` `lease` effect; `graph.mjs`; contract AC5 effects, AC7 and AC15; client AGENTS.md; `docs/local-review.md` D4; one mutation |
| 3ee52161 | test | C3: the select button of a relationship row |

## Behaviour after the change

- C1: each ordinary PR page that applies (first, more, retry, reload, the first pages of `filters`, and policy pages) gives the reducer effect `lease` with its envelope. The screen gives the envelope to `shorten` of the freshness view `graph:<search_id>`. The lease ends no later than the earlier of the page's `display_valid_until` and its `checked_at` plus the maximum age. A later deadline does not extend the lease. Missing or inconsistent metadata gives `withhold('invalid_metadata')`. An ordinary page with `content_state` `withheld` gives `withhold('withheld')` (F9). A read that was pending when `shorten` ran sets a lease that ends no later than that deadline. Replay pages, stale pages, late pages of a superseded read, errors and lost reads give no `lease` effect.
- C2: `withhold` keeps the value of each open branch root in screen memory, hidden while F9 holds. A replay with no failed page shows it again. A policy page that removes the root ID removes the value.
- C3: Enter and Space on a button inside a list row go to that button. The row handler does not select and does not call `preventDefault`. Enter on the row, on a relationship row and on a canvas node selects as before. Arrows, `e`, `p` and `c` from a row button do not change.
- C4: `graph.branch.empty` (no cursor) and `graph.branch.noItemsMore` (first page with a cursor) show only when the branch pages hold no relationship and no entity other than the root. A branch whose items the client bound cut shows no `graph.branch.empty`. The seed condition does not change.

## Test fixtures and checker

- Branch memberships without the root: `serve` in `tests/client/graph-state-check.mjs`, two pages in `tests/client/graph-parity.mjs`, the E88 test in `tests/client/graph.test.mjs`, four pages in `tests/client/graph-state.test.mjs`, one page in `tests/client/graph-layout.test.mjs`.
- R10 oracle: each open branch root is in the held set (R1).
- New oracles: R10 `lease` effect (C1); R10 root of each open branch without F3 and without a policy barrier is visible after a replay with no failed page (C2); R9 an ID that a policy page removes is not visible after it (C2).
- New mutations (`R2FIX_MUTATIONS`): S18-R2-C1 (R10, depth 3), S18-R2-C2 hidden (R10, depth 10), S18-R2-C2 removed (R9, depth 6).
- `tests/client/freshness.test.mjs`: three new tests for `shorten`; no existing line changed.
