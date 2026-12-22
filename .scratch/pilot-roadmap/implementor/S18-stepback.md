# S18 step-back before the round 2 correction (harness v2.1 4.2)

Code head at the start: e389df91 (the S18-r1fix code). Findings: reviews/S18-r2/accepted.md C1–C4. The decision S18-R2-C2 (Answerer, option a) is binding for C2.

## Why BLOCKER and MAJOR findings stayed after round 1

- Round 1 fixed facts that the model held: replay entries (S18-R1-C1), barred IDs (S18-R1-C2) and list keys (S18-R1-C3). Each fix added an oracle for one fact of the reducer.
- Round 2 found facts that the model did not hold:
  - C1: the display deadline of an ordinary page. The reducer keeps no page metadata, and only the replay envelope goes to `createFreshness`. The checker has no lease and no clock, so no oracle can see a deadline.
  - C2: the value of the root of a detached branch. `withhold` cleared it, and no PR page gives the root as an item, so a good replay could not bring it back. The R10 oracle compared the visible set with the replayed memberships, which do not hold the root value. No oracle required that a permitted open root shows after F9.
- Round 2 also found screen faults that the checker cannot see, because the checker models only `graph-state.mjs`:
  - C3: the `keydown` handler of `graph.mjs` treats a button inside a list row as the row. Enter selects and cancels the button.
  - C4: `renderTargets` of `graph.mjs` counts the root as a member. The model world of the checker, the parity world and one screen test put the root in the branch membership, but the real PR route does not (E89). So the screen tests could not show the fault.
- Common cause: the method listed facts from the reducer state, not from the contract text, and it tested the screen only at the cases of the AC rows. Facts that live in the screen (lease, keys, notices) and facts that the fixtures did not copy from real output had no oracle.

## Method for round 2

1. List every state fact again from the contract text, with its start event and every end event. Two facts are new or changed:

   | Fact | Start | End events | Where it lives |
   |---|---|---|---|
   | Display deadline of the shown values | a replay with no failed page (R10 envelope); an applied ordinary page shortens it (C1) | the deadline time (`withhold('expired')`); a `withheld` ordinary page (`withhold('withheld')`, E63, F9); the next good replay sets a new deadline, but not later than the deadline of an ordinary page that applied while that replay ran (R15) | `freshness.mjs` view (lease); `graph.mjs` gives each applied ordinary page to the view; the reducer reports each applied ordinary page with a `lease` effect |
   | Branch root value (S18-R2-C2) | `expand` (the visible value of the root) | an applied policy page that removes the root ID (`root_unavailable`, or `restart_required` that lists it): removed for good; `collapse` of the branch; `open`, `close`, `popstate` with no search. A `withhold` hides it and does not end it | `targets[key].rootValue` in screen memory only |

2. Add a table-driven test for each control and key on each screen element, not only for the reducer: for C3, each list row button with Enter and Space; for C4, each branch status notice for one-neighbour and empty branches, in EN and KO.
3. Make the checker prove each reducer rule with a positive oracle and a mutation:
   - R1/R10: after a replay with no failed page, the root of each open branch without F3 and with no policy barrier is visible (C2).
   - R9: an ID that an applied policy page removes is not visible after that page, also when it is a branch root (C2, "removed for good").
   - R10: an applied ordinary page gives one `lease` effect with its envelope; a page that does not apply gives none (C1).
4. Copy fixtures from real route output: branch memberships without the root (E89), in the checker world, the parity world and the screen tests (C4).

## The checker

- Default profile: depth 10, at most 2,000,000 states. Budgets: expand 3, collapse 1, loadMore 2, retry 1, reload 1, filters 1, revalidate 1, withhold 1, withdraw 1, selection 1, clear 1, geometry 1, unpinning 1, camera 1, layout 1, language 1, lost 1. Last run (e389df91): 460,162 states, no violation.
- Exemptions:
  - The subsumption key leaves out the camera, the layout mode and the coordinates (R3, R4 and the AC9 unit tests check them on each transition).
  - A superseded read without a cursor is answered and lost once, then leaves the model.
  - Select, pin and drag fire only for n and r; expand only for A, B and m; `newSearch` and `listPage` are not fired as steps.
  - The withhold reason is only `expired` (the reducer does not branch on the reason after F11).
- Layers that the checker does not model: `graph.mjs` (DOM, key and pointer handlers, notices, list rows, inspector), `freshness.mjs` (lease, clock, timers), the transport and the server. Node screen tests through `graph-screen.mjs` (real freshness, real transport, fake clock) cover these layers.

## After round 3

Two method changes apply:

1. An oracle must not copy an exemption from the reducer. The R10 frontier count left out the two policy statuses, because the reducer left them out; the binding text (S18-G14) has no such exemption. Each exemption of an oracle must name the binding line that permits it (C1).
2. The list of render sites must include the references that stay in screen memory: label functions, listeners and closures. "Cleared from the screen" is not "cleared from memory". For each governed value, the test keeps a reference to its element, makes the element leave the screen and then checks that no later event writes into it (C6).
