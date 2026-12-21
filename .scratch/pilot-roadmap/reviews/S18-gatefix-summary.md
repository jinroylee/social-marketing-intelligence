# S18 gatefix summary

Scope: the gate decisions S18-GF1 to S18-GF13 of reviews/S18-constraints.md.

Commits on `integration/pilot-roadmap` after 37a3e62e:

- `9902be0d`: contract text for S18-GF1 to S18-GF13.
- `165658df`: tests (they failed on that commit).
- `f5a7b4a5`: code and docs.
- The next commit adds this summary and the implementor report.

## Changes by item

| Item | Code change | Where |
|---|---|---|
| S18-GF1 | A policy page in a replay sets the target membership to the pages that the replay applied before it, then applies the R9 removals. | `graph-state.mjs` `replayStep`, `replaceWithReplay` |
| S18-GF2 | `clientBoundNotices(state)`; the screen shows `graph.notice.clientBound` for 24 branches, 8 pages with a cursor and a held cut. | `graph-state.mjs`, `graph.mjs` `renderTargets` |
| S18-GF3 | The display engine gives `graph.code.unreadable` for null in a `required` code kind. Two graph code leaves stay optional (the attribute reason, the GC1 error reason). | `catalogs.mjs` `createDisplay`, `graph-display.mjs` |
| S18-GF4 | State fact `shown` (F11). Before F11: a withhold keeps F4; retry or reload of the seed starts the replay through the freshness view. | `graph-state.mjs`, `graph.mjs` `renderStatus`, `act` |
| S18-GF5 | None (test only). | `graph.test.mjs` |
| S18-GF6 | None (existing test `test_e124_*`). | `test_graph_display.py` |
| S18-GF7 | A control event without its target returns the same state and no effect. | `graph-state.mjs` `reduce`, `controlTarget`, `failureOnly` |
| S18-GF8 | None (test only). | `graph.test.mjs` |
| S18-GF9 | None (test and docs). | `test_graph_screen.py`, `docs/local-review.md`, `src/smi_review/AGENTS.md` |
| S18-GF10 | None (test and docs). | `test_graph_screen.py`, `docs/local-review.md` |
| S18-GF11 | `abortTarget` emits `abort` only for a replay read or for a search that ends. | `graph-state.mjs` |
| S18-GF12 | None (test only). | `graph-state.test.mjs`, `graph.test.mjs` |
| S18-GF13 | `popstate` with no valid search aborts the reads and resets the state. | `graph-state.mjs` |

## Model checker

- World: n and the root m are withdrawn together. New facts: `shown`, popstate with no search, control events without a target.
- Oracles changed: R2, R5, R6, R9, R10, R13.
- A superseded read with no cursor is probed once (answer and loss) and then leaves the model.
- Default profile: 422,365 states in 166.8 s, no violation.
- `GATE_MUTATIONS`: 5 entries (GF1 R10, GF4 R9, GF7 R13, GF11 R6, GF13 R2). The R6 and R10 entries of `MUTATIONS` use the new code text; R10 runs at depth 6.

## Existing test lines changed

- `graph-state.test.mjs`: E62 (rewritten for GF11), E63 and E66 (abort to no abort).
- `graph-display.test.mjs`: E34 (null basis to the unreadable text) and three lines that take the final period of that text.
- `graph.test.mjs`: E61 E117 (removed count 3 to 4 with the new world, and m leaves).

## Checks

- Recorder: CHECK_FAILED with 4 PROTECTED_CHANGE, 5 TEST_CHANGE and 42 ASSERTION_CHANGE (the S18 set).
- Node: 537 of 537 passed.
- check_client, check_docs, ruff, lint-imports and the client literal scan: pass.
- Focused pytest (test_graph_screen.py, test_graph_display.py, test_graph_parity.py): 133 passed after one correction of a new GF10 assertion.
- No full pytest run.

## Gatefix2 (S18-GF14, S18-GF15)

Commits: `a99ff413` (contract), `577715cb` (tests, failing), `958ed493` (code and docs), `4e3af7d8` (two tests require a non-empty set).

| Item | Code change | Where |
|---|---|---|
| S18-GF15 | At the end of a replay with no failed page, F4 of each target that the replay read is cleared. A failed replay clears no F4. A target that a policy page ended keeps F3 and `reload`. | `graph-state.mjs` `finishReplay` |
| S18-GF14 | None (contract and tests). | AC9, E65, E127; `graph-layout.test.mjs` |

- Checker: R10 has two new checks (a good replay leaves no F4; a failed replay ends no F4). `GATE2_MUTATIONS` has one entry (R10, depth 6).
- Default profile: 417,924 states in 164 s, no violation.
- Node (four graph files): 128 of 128 passed. Recorder: the S18 set (4, 5, 42).
- Existing test lines changed: none.
