# S18 round 2: Validator vote

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/4a0bbd154dc9446fb801eb05d104dc99/tree`; `git rev-parse HEAD` = `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781` (equal to the pinned SHA); `git branch --show-current` = empty (detached HEAD).

| Candidate | Vote | Severity | Own reproduction |
|---|---|---|---|
| C1 | REAL | MINOR | yes |
| C2 | REAL (the correction needs a decision) | MAJOR | yes |
| C3 | REAL | MAJOR | yes |
| C4 | REAL | MAJOR | yes |
| C5 | NOT REAL (the 503 reproduces; no binding text requires another result) | - | yes |
| C6 | REAL | MINOR | yes |

The six candidates have six different root causes. My probes are in `probes/` next to this file. Node probes: `node probes/<name>.mjs`. Database probe: `test_v.py`, managed run `validator-20261222104416-4920`, 6 passed (the tests print; they assert only setup). An earlier managed run, `validator-20261222104404-3927`, stopped at collection with an import error of my probe file; it tested nothing. No real browser was run.

---

## C1 — Ordinary pages do not bound the display lease: REAL, MINOR

**Evidence.** `graph.mjs:471-489` sends an ordinary PR answer only to `dispatch`. Only `settle()` (`:523-530`) gives an envelope to `createFreshness`, and only for a replay. The reducer keeps no metadata of an ordinary page (`graph-state.mjs:399-405`).

`c1.mjs` (mounted screen, real freshness, branch page with `display_valid_until` at 5 s, the server drops the item after 5 s):
```text
ordinary online  n shown/withheld at 1s:true/null  15s:false/null
ordinary offline n shown/withheld at 1s:true/null  30s:false/unavailable
control: replay read the branch  1s:true/null  5s:false/expired  15s:false/null
ordinary withheld page: n shown true F9 null F4 {"retry":"retry","code":"withheld",...}
```
A real owner gives this input. `test_v.py::test_c1_real_expiry` (public owners, one support with a policy `expires_at`, loopback HTTP):
```text
seed governed ['A2'] lease seconds 30.0 expiries 0
branch A2 governed ['C3'] lease seconds 30.0 expiries 0
branch C3 governed ['B', 'A2'] lease seconds 11.4 expiries 1
```
**Requirement.** `architecture-target.md` §Shared contract, cited by AC7 and the spec: "`display_valid_until`, bounded by ... every known dependency expiry" and "A known invalidation or expiry clears dependent values immediately." `docs/local-review.md:1040`: "they fire at an earlier actual deadline."

**Severity.** The failing text is the AT sentence above, under AC7. The input is reachable but rare: a support that no replayed page showed must expire between the ordinary read and the next replay. With the default settings (15 s interval, 30 s maximum age) the value stays at most about 15 s too long online and 30 s offline. S18-A05 ("removal on the next successful revalidation") still holds. This is "wrong result on a rare reachable input".

**The `withheld` part is weaker.** E63 says "Envelope `content_state` `withheld`: every label ... cleared at once" and does not limit this to a replay. The F4 row and R8 do not name an ordinary withheld page. I found no real PR input that gives it, so I treat that arm as synthetic.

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

---

## C2 — The root of a detached open branch does not come back after F9: REAL, MAJOR

**Evidence.** `withhold` sets `rootValue: null` (`graph-state.mjs:662`). `finishReplay` restores it only from another visible membership (`:498-502`). PR never returns the root as an item (`pages.py` `_branch`, `seen: [root]`; the database probe shows `root in nodes/membership False False` for 3 real pages). So no replay read can give the value.

`c2.mjs`:
```text
collapse A true  before {m:'m@A', q:true, edges:1, open:1}
  good replay, no withhold {m:'m@A', q:true, edges:1, open:1}
  expired then good replay null true {m:null, q:true, edges:0, open:1}
  another good replay {m:null, q:true, edges:0, open:1}
collapse A false: expired then good replay {m:'m@A', q:true, edges:3, open:2}
mounted, 45 s network loss, network back: m false, q true, edges 0, withheld null,
  titles ['Entity matches', 'Branch from Not shown now: collapsed, not loaded or not permitted.']
```
**Requirement.** S18-G10: "An open branch keeps its root entity visible while it is open, also when the branch that brought that root collapses." R1 and E105 say the same. After F9 ends the branch is open, the server permits the root, and the root and its edges stay away permanently.

**Severity.** S18-G10 / R1 fails ("stays visible while X is open") on real input: Expand, Expand a found entity, Collapse the first branch, then lose the server for longer than the lease (30 s). E105 plus the AC7 deadline is a documented path. This is a wrong result on a reachable input that the contract covers.

**The mechanism is not settled.** Each simple correction touches another binding line, so I ask for an Answerer decision before the fix:
- (a) Keep the root value in the reducer during F9, not visible, and show it again only after the replay page of that branch is `ok` or `empty`. This conflicts with R9 "clears every governed value at once" and with the spec line "No offline evidence cache."
- (b) Read the root again with an extra PR read (for example from a neighbour). This conflicts with R10 (the same number of pages, at most 200 reads), and a filtered or empty branch has no neighbour to read from.
- (c) Return the root value in PR. This conflicts with AC17 ("the PR route give the same results as at the base").
- (d) End the branch when its root value is lost. S18-G10 then holds, because the branch is not open, but the F2 end events do not list this, and the user loses context.

Related fact for that decision (`x.mjs`): also with no withhold, the detached root value is never read again. After a good replay `q` shows `q@new` and `m` still shows the old `m@A`. A solution that reads the root again corrects both. Solution (a) corrects only C2.

**CORRECTION INSTRUCTION (C2)**
- Behaviour (binding: R1, S18-G10, R10): when a replay with no failed page ends F9, each open branch whose root the replay found permitted (branch page `ok` or `empty`) shows its root, and each of its relationships with two visible endpoints. The cause of F9 (`withheld`, `expired`, `invalid_metadata`, `unavailable`) makes no difference. While F9 holds, no value shows (R9, S18-G21). A root whose replay page is `root_unavailable` does not come back (R9, S18-GF1), and the barriers of S18-R1-C2 stay.
- The mechanism comes from the Answerer decision. Change the contract line that it touches (R9, R10 or the F2 table) in the same commit. If the decision is (d), the expected result below changes to "the branch is closed, its members leave, and the live region says so".
- Regression tests to commit first:
  1. `tests/client/graph-state.test.mjs`, `C2 E105 R10 the root of a detached open branch is visible after F9 ends`. Input: `new Session().start().expand('A').expand('m')`, collapse `key('A')`, `withhold` with reason `expired`, `revalidate`, answer every read. Expected: `withheld === null`, `ID.m` in `visible(state).entities`, `REL.mq` in `visible(state).relationships`. Run it for each of the 4 reasons.
  2. Controls: no entity is visible while F9 holds; with `world.withdrawn = true` before the replay, `ID.m` is not visible.
  3. `tests/client/graph.test.mjs`: the mounted case with the network lost for 45 s and then restored. Expected: m, q and one edge show, and the branch title has the label of m.
  4. `tests/client/graph-state-check.mjs`: add to the R1 or R10 oracle that after a replay with no failed page the root of each open branch without F3 is visible. Add one mutation that fails with it.
- Scope: `graph-state.mjs` (`withhold`, `finishReplay`, `target`), the tests, the contract line, and ADR 0025 and `static/client/AGENTS.md` if the state shape changes. No server change unless the decision is (c).

---

## C3 — Enter on a button inside a list row selects the row: REAL, MAJOR

**Evidence.** `graph.mjs:1007` finds the row from any descendant of the row. `:1020-1022` dispatches `select`, and `:1033` calls `preventDefault`, which stops the native activation of the button.

`c3.mjs` (keydown through the mounted handler; a click follows only when the keydown is not prevented) prints `[defaultPrevented, effect]`:
```text
"Enter" row   {"pin":[true,false],"expand":[true,0],"loadMore":[true,0],"collapse":[true,1],"selection":"entity"}
"Enter" panel {"loadMore":[false,1],"collapse":[false,0],"selection":null}
" "     row   {"pin":[false,true],"expand":[false,1],"loadMore":[false,1],"collapse":[false,0],"selection":null}
```
I ran 4 of the 7 button kinds. The other 3 (Unpin, Retry, Reload) use the same handler and the same two producers (`:817-824`).

**Requirement.** AC10: "Each row has every control that `offers` gives for its target." AC16: "keyboard-only and list-only search, selection, traversal, evidence, pin, collapse, Load more, retry and fit." AC10 also says that keys act "only when the focus is on the canvas or on a list row". A focused button is a control of its own.

**Severity.** AC10 and AC16 fail for Enter ("keyboard-only ... pin, collapse, Load more, retry") on real input: Tab to a row button and press Enter. The action does not run, and the selection and the URL change. Space, the row keys `e`, `p` and `c`, and the target panel still work, so no function is lost. That makes it MAJOR and not BLOCKER.

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding: AC10, AC16, S18-G34, S18-G35): when the keydown target is a button inside a list row, Enter is left to the button: no `select` from the row handler and no `preventDefault`. Enter with the focus on the row itself, or on the canvas or a node, still selects.
- Non-binding: apply the same guard to Space, which works now. Whether arrows, `e`, `p` and `c` act from a focused row button is not decided here; keep the present behaviour.
- Regression test to commit first: `tests/client/graph.test.mjs`, `C3 AC10 AC16 Enter on a list row button runs that button`. The DOM shim has no native activation, so the test sends a cancelable `keydown` and clicks only when `defaultPrevented` is false. Input: for each of `expand`, `pin`, `unpin`, `collapse`, `loadMore`, `retry` and `reload` in a state that offers it, press Enter on the button in `row('e:' + ID.A)`. Expected: `defaultPrevented === false`, the effect of the control, and `state.selection === null`. Controls: Enter on the row itself selects the entity; Enter on an `r:` row selects the relationship; Enter on a canvas node still selects (existing test at `graph.test.mjs:609`).
- Scope: the `keydown` handler of `graph.mjs`, the test, and the checklist line in `docs/client-review-checklist.md` if it names the key. No reducer change.

---

## C4 — A branch with one neighbour shows an empty-state notice: REAL, MAJOR

**Evidence.** `graph.mjs:749` and `:750` use `members <= 1`, which is correct only if the root is in the membership. The real PR does not put it there (`pages.py` `page_ids` holds only returned nodes and omitted entities).

`test_v.py::test_c4_c2_one_neighbour_pages` (real owners, loopback HTTP):
```text
A2 ended   200 ok nodes 1 rels 1 member entities 1 root in nodes/membership False False cursor False
A1 bounded 200 ok nodes 1 rels 1 member entities 1 root in nodes/membership False False cursor True
C3 two     200 ok nodes 2 rels 2 member entities 2 root in nodes/membership False False cursor False
```
`c4.mjs` (the same shape in the mounted screen; the first `more` belongs to the seed):
```text
1 neighbour, ended   edges 1 notices more,branch_empty
1 neighbour, cursor  edges 1 notices more,no_items_more,more
2 neighbours, ended  edges 2 notices more
0 neighbours, ended  edges 0 notices more,branch_empty
0 neighbours, cursor edges 0 notices more,no_items_more,more
```
**Requirement.** P37 (AC14): the empty state "No permitted relationships match these traversal filters in this bounded selection." The base shows it only for `if not graph['relationships']`. E88 (AC6): "First branch page with **no item** and a cursor".

**Severity.** AC14/P37 and AC6/E88 fail: the screen says "No permitted relationships match" next to a permitted relationship. The input is real and common (an account with one post). This is a wrong result on a reachable input that the contract covers.

**CORRECTION INSTRUCTION (C4, one root cause, two conditions)**
- Behaviour (binding: P37, E88): `graph.branch.empty` shows for a branch with no cursor only when its applied pages hold no relationship and no entity other than the root. `graph.branch.noItemsMore` shows only for a first page with a cursor that holds no item other than the root. The seed condition at `:748` does not change.
- Non-binding: count member entities without `item.root`, plus member relationships. This is correct with and without the root in the membership. When the client bound cut every item of the page, do not show `graph.branch.empty`; the `client_bound` notice gives the reason.
- Regression tests to commit first, in `tests/client/graph.test.mjs`:
  1. `C4 P37 a branch with one neighbour shows no empty notice`. Input: Expand A answered with nodes `[n]`, relationships `[An]`, membership `{entity_ids: [ID.n], relationship_ids: [REL.An]}` and cursor null. Expected: one edge and no `branch_empty` notice.
  2. `C4 E88 a first page with one neighbour and a cursor shows no noItemsMore notice`. The same page with a cursor. Expected: no `no_items_more`; `more` and Load more show.
  3. Controls: the same two pages with an empty membership show `branch_empty` and `no_items_more`.
- Fixtures (binding: E89 "client stubs copy real route output"): the new tests must use a membership without the root. `serve` and `branchPages` in `tests/client/graph-state-check.mjs`, the E88 test at `graph.test.mjs:794` and the world of `tests/client/graph-parity.mjs` put the root in the membership. Remove it there, and rerun the checker and its mutations. If that changes the checker state count, update the recorded evidence. Do not weaken an oracle.
- Scope: the two conditions in `renderTargets`, the tests and the fixtures. No server, reducer or catalog change.

---

## C5 — Undecodable `queried_at` gives PR 503: NOT REAL as an S18 finding

**Evidence.** The behaviour reproduces (`test_v.py::test_c5`):
```text
infinity                 GR1 200 ok PR 503 unavailable
-infinity                GR1 200 ok PR 503 unavailable
10000-01-01 00:00:00+00  GR1 200 ok PR 503 unavailable
2026-10-01 00:00:00+00   GR1 200 ok PR 200 ok   (control)
```
No binding text requires another result:
- AC17: "`KnowledgeGraph.read`, `KnowledgeGraph.page` and the PR route give the same results as at the base." The candidate states that the base has the same behaviour, and the S18 diff does not touch `pages.py`. A change here would break AC17.
- AC13 lists the damaged-value promises: GR1 (E50–E54, E103), GC1 (E55) and the screen (E31–E37). It has no PR row for a stored timestamp.
- `docs/knowledge.md:533` gives the closed list for the page status: stored JSON (`scope`, `query_scope`, `coverage`, `unknowns`, `versions`, cursor `state`) and wrong shapes. It names no timestamp column.
- S18-decided.md keeps the same class for `KnowledgeGraph.read` open "because the S18 scope does not change `search`, `read` or page".

The candidate relies on the docstring of the private method `_Page._owner` ("a stored value that the driver cannot decode"). That text is wider than the code, but it is not a documented interface and it is not from S18. The input is SQL corruption only. The screen fails closed: it shows an error state with Retry and no governed value. I suggest that the coordinator record it as a known issue of the page owner (S17).

**CORRECTION INSTRUCTION (C5, only if the tally accepts it)**
- First get a decision that changes AC17, because the fix changes a PR result. Without it, make no code change.
- Behaviour then: a used query result whose `queried_at` the driver cannot decode gives HTTP 200 with `data` exactly `{search_id, workspace_id, status: 'stored_state_unreadable', checked_at}`, and writes no row. Each value that decodes gives the same page as now.
- Non-binding: catch `psycopg.DataError` in `_Page._owner`. Check first that this does not hide a database failure that must stay 503.
- Regression test to commit first: `tests/test_graph_screen.py`, `test_r2_c5_pr_undecodable_queried_at_is_200_unreadable`, with `infinity`, `-infinity` and `10000-01-01 00:00:00+00` set on `knowledge_query_results.queried_at` of the pinned result. Expected: as above. Control: an unchanged row gives `ok`.
- Scope: `src/smi_knowledge/graph/pages.py` `_owner`, the test and `docs/knowledge.md:533`. No change to `KnowledgeQueries` (AC17: "`KnowledgeQueries` does not change").

---

## C6 — Relationships without a held endpoint count against the cap: REAL, MINOR

**Evidence.** `admit` (`graph-state.mjs:320`) and `visible().held` (`:95`, `:104`) count every relationship reference. `removeIds` (`:260-271`) removes only the listed IDs.

`c6.mjs`:
```text
restart on A: n held false Bn counted true A status restart_required
dangling 2000 visible edges 0 bound true  loadMore false
dangling 1999 visible edges 1 bound true  loadMore false
dangling 1998 visible edges 2 bound false loadMore true
```
The first line needs no `root_unavailable` and no collapse: a `restart_required` page of A that lists n leaves the relationship B–n of the sibling branch B. The real owner lists only the relationships that the restarted branch itself returned (`pages.py` `_branch`, `gone`), so a sibling relationship can stay.

**Requirement.** Definitions, Client bounds: "A held relationship ID is a relationship ID in a membership whose two endpoint IDs are held." R12: "a relationship with an endpoint that is not held is not held", and relationships apply "up to the relationship bound".

**Severity.** R12 fails, but the user sees a wrong result only near 2,000 relationship IDs, and only until the next replay. No file in the tree and no run shows that size with real data; my cap input is a synthetic page of about 2,000 relationships. Synthetic input is MINOR at most.

**CORRECTION INSTRUCTION (C6)**
- Behaviour (binding: Definitions, R12): the 2,000 bound counts only relationship IDs whose two endpoints are held. This applies to the ordinary admission (`applyPage`) and to the replay commit (`replaceWithReplay`), because both use `admit`, and to `visible(state).held`.
- Second invariant, also R12 ("No event makes a held set exceed the client bounds"): when a later read brings a removed entity back, its old relationships become held again. `x.mjs` shows this now: `removed: Bn visible false counted true`, then `n back through A: Bn visible true`. A fix that only skips such IDs in the count could then pass 2,000. The held set must stay at or below 2,000 after that event too.
- Non-binding mechanism: compute one endpoint-aware held set and use it in `visible` and `admit`. For the second invariant, either drop a relationship reference when its endpoint stops being held, or count the relationships that a new entity makes held again. If references are dropped, state in the contract that the relationship comes back with the next replay.
- Regression tests to commit first, in `tests/client/graph-state.test.mjs`:
  1. `C6 R12 a relationship without a held endpoint does not use the relationship bound`. Input as in `c6.mjs`: B holds 2,000 relationships B–n; a `restart_required` page of A removes n; `reload` of A returns k and 2 relationships A–k with a cursor. Expected: both relationships visible, `bound === false`, `loadMore` offered for A.
  2. `C6 R12 an entity that comes back does not lift the held set above the bound`. Continue test 1 with a page sent after the removal that contains n. Expected: `visible(state).held.relationships.size <= BOUNDS.relationships`, and each counted ID has two held endpoints.
  3. Controls: the existing E115 test does not change; 2,000 relationships with held endpoints still give `bound === true`.
  4. The R12 oracle of `tests/client/graph-state-check.mjs` (`:526-538`) counts raw memberships. Make it use the contract definition.
- Scope: `graph-state.mjs` (`visible`, `admit`, and `removeIds` or `collapse` if references are dropped) and the tests. No change to the bounds, the barriers of S18-R1-C2 or the generations.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"-","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
