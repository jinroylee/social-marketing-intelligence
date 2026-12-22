# S18 round 2 accepted findings (reviews/S18-r2/)

Tally: `python3 tools/tally.py reviews/S18-r2` (2 Claude-voter votes and 1 Validator vote for each candidate; the Codex lead wrote the verify step, the hunts, the merge and 3 votes; a Claude fallback lead ran the other 9). No Answerer decision in this round. Harness v2.1 4.2: round 2 sends only accepted MAJOR and BLOCKER findings to the Implementor; accepted MINOR findings are known issues. Binding lines: reviews/S18-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MINOR | fix |
| C2 | MAJOR | MAJOR | fix |
| C3 | MAJOR | MAJOR | fix |
| C4 | MAJOR | MAJOR | fix |
| C5 | MINOR | - | rejected (2 of 3 NOT REAL) |
| C6 | MINOR | MINOR | known issue (MINOR) |

C1: the tally severity is MAJOR (two Claude voters) and the Validator votes MINOR (one level); the tally severity binds.

Answerer RULE line (binding; it settles the mechanism that the C2 instruction names):
- S18-R2-C2: The screen keeps the value of each open branch root in memory only, hidden (not cleared) while governed values are hidden, shows it again after a revalidation with no failed page when that branch page is `ok` or `empty`, removes it when that branch page is `root_unavailable`, and never stores it outside the screen memory.

The C2 instruction below is consistent with this rule (mechanism option (a)); options (b), (c) and (d) are superseded by the decision.

## Validator correction instructions (accepted MAJOR findings)

### C1 — Ordinary page reads bypass their governed display deadlines: tally MAJOR, Validator MINOR

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding: AT §Shared contract, AC7, R9): after an ordinary PR page applies (first, more, retry, reload, and the first pages that `filters` starts), the lease of the view `graph:<search_id>` ends no later than the `display_valid_until` of that page. At that time the freshness view sends `withhold('expired')`, and F9 starts by R9. An ordinary page never makes the lease longer. It starts no extra read (R7). The next replay with no failed page sets the lease from its own envelope (R10).
- A page that does not apply (stale, or a late page that only removes) changes no lease.
- The first pages of `filters` can apply while a replay runs and are not in that replay (R15). The end of that replay must not remove their earlier deadline.
- An ordinary page with `content_state` `withheld` (E63): clear all governed values through the same view. If the coordinator reads R8 as F4 for this case, leave it as it is and state that in the contract.
- Non-binding mechanism: add a method to the view of `createFreshness` that can only shorten the lease with the metadata of an applied page. Do not add a timer to `graph.mjs`: AC7 says "the screen has no other timer that reads", and the spec requires the shared utility.
- Regression tests to commit first, in `tests/client/graph.test.mjs`:
  1. `C1 AC7 an ordinary branch page with an earlier deadline ends the lease at that deadline`. Input: `setup()` with `server.page` that gives the seed 30 s and the branch of A a `display_valid_until` 5 s after START; settle; Expand A; `time.tick(5000)`. Expected: before the tick `ID.n` shows; after it `state.withheld === 'expired'`, no node, no row and no inspector value, and no PR read started by the page. Repeat for Load more.
  2. Control: a branch page with a later deadline than the lease does not extend it. With a lost network the screen withholds at the original 30 s.
  3. `filters` during a held replay: the new first page has the earlier deadline and applies, then the replay ends. Expected: withheld at the earlier deadline.
  If `freshness.mjs` changes, add a unit test for "shorten only" to its existing Node tests.
- Scope: `graph.mjs`, a small addition to `freshness.mjs`, and the reducer only if it must report that a page applied. Update `static/client/AGENTS.md`. No change to the other screens, the R10 envelope or the server.

### C2 — Successful recovery loses the root of a still-open detached branch: tally MAJOR, Validator MAJOR

**CORRECTION INSTRUCTION (C2)**
- Behaviour (binding: R1, S18-G10, R10): when a replay with no failed page ends F9, each open branch whose root the replay found permitted (branch page `ok` or `empty`) shows its root, and each of its relationships with two visible endpoints. The cause of F9 (`withheld`, `expired`, `invalid_metadata`, `unavailable`) makes no difference. While F9 holds, no value shows (R9, S18-G21). A root whose replay page is `root_unavailable` does not come back (R9, S18-GF1), and the barriers of S18-R1-C2 stay.
- The mechanism comes from the Answerer decision. Change the contract line that it touches (R9, R10 or the F2 table) in the same commit. If the decision is (d), the expected result below changes to "the branch is closed, its members leave, and the live region says so".
- Regression tests to commit first:
  1. `tests/client/graph-state.test.mjs`, `C2 E105 R10 the root of a detached open branch is visible after F9 ends`. Input: `new Session().start().expand('A').expand('m')`, collapse `key('A')`, `withhold` with reason `expired`, `revalidate`, answer every read. Expected: `withheld === null`, `ID.m` in `visible(state).entities`, `REL.mq` in `visible(state).relationships`. Run it for each of the 4 reasons.
  2. Controls: no entity is visible while F9 holds; with `world.withdrawn = true` before the replay, `ID.m` is not visible.
  3. `tests/client/graph.test.mjs`: the mounted case with the network lost for 45 s and then restored. Expected: m, q and one edge show, and the branch title has the label of m.
  4. `tests/client/graph-state-check.mjs`: add to the R1 or R10 oracle that after a replay with no failed page the root of each open branch without F3 is visible. Add one mutation that fails with it.
- Scope: `graph-state.mjs` (`withhold`, `finishReplay`, `target`), the tests, the contract line, and ADR 0025 and `static/client/AGENTS.md` if the state shape changes. No server change unless the decision is (c).

### C3 — Enter on list action buttons selects the entity and cancels the button action: tally MAJOR, Validator MAJOR

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding: AC10, AC16, S18-G34, S18-G35): when the keydown target is a button inside a list row, Enter is left to the button: no `select` from the row handler and no `preventDefault`. Enter with the focus on the row itself, or on the canvas or a node, still selects.
- Non-binding: apply the same guard to Space, which works now. Whether arrows, `e`, `p` and `c` act from a focused row button is not decided here; keep the present behaviour.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C3 AC10 AC16 Enter on a list row button runs that button`. The DOM shim has no native activation, so the test sends a cancelable `keydown` and clicks only when `defaultPrevented` is false. Input: for each of `expand`, `pin`, `unpin`, `collapse`, `loadMore`, `retry` and `reload` in a state that offers it, press Enter on the button in `row('e:' + ID.A)`. Expected: `defaultPrevented === false`, the effect of the control, and `state.selection === null`. Controls: Enter on the row itself selects the entity; Enter on an `r:` row selects the relationship; Enter on a canvas node still selects (existing test at `graph.test.mjs:609`).
- Scope: the `keydown` handler of `graph.mjs`, the test, and the checklist line in `docs/client-review-checklist.md` if it names the key. No reducer change.

### C4 — One-neighbor branches falsely say they have no relationships or no items: tally MAJOR, Validator MAJOR

**CORRECTION INSTRUCTION (C4, one root cause, two conditions)**
- Behaviour (binding: P37, E88): `graph.branch.empty` shows for a branch with no cursor only when its applied pages hold no relationship and no entity other than the root. `graph.branch.noItemsMore` shows only for a first page with a cursor that holds no item other than the root. The seed condition at `:748` does not change.
- Non-binding: count member entities without `item.root`, plus member relationships. This is correct with and without the root in the membership. When the client bound cut every item of the page, do not show `graph.branch.empty`; the `client_bound` notice gives the reason.
- Regression tests to commit first, in `tests/client/graph.test.mjs`:
  1. `C4 P37 a branch with one neighbour shows no empty notice`. Input: Expand A answered with nodes `[n]`, relationships `[An]`, membership `{entity_ids: [ID.n], relationship_ids: [REL.An]}` and cursor null. Expected: one edge and no `branch_empty` notice.
  2. `C4 E88 a first page with one neighbour and a cursor shows no noItemsMore notice`. The same page with a cursor. Expected: no `no_items_more`; `more` and Load more show.
  3. Controls: the same two pages with an empty membership show `branch_empty` and `no_items_more`.
- Fixtures (binding: E89 "client stubs copy real route output"): the new tests must use a membership without the root. `serve` and `branchPages` in `tests/client/graph-state-check.mjs`, the E88 test at `graph.test.mjs:794` and the world of `tests/client/graph-parity.mjs` put the root in the membership. Remove it there, and rerun the checker and its mutations. If that changes the checker state count, update the recorded evidence. Do not weaken an oracle.
- Scope: the two conditions in `renderTargets`, the tests and the fixtures. No server, reducer or catalog change.
