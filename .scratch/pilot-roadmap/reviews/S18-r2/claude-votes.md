# S18 round 2 — all votes (C1 to C6)

Review head: `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781`. Two blind votes per candidate. This file only collects votes; it makes no tally decision.

- 3 votes come unchanged from the earlier lead session: C1 claude-1, C1 claude-2, C2 claude-1. 9 votes come from this session, each from a fresh subagent.
- C1, C2, C3, C4: both voters say REAL, MAJOR. C6: both say REAL, MINOR.
- C5 is split: claude-1 says REAL (MINOR), claude-2 says NOT REAL (MINOR if real). Both reproduced the PR 503. They differ on whether it breaks a requirement: claude-1 cites S17 contract AC6 and `docs/local-review.md:651`; claude-2 cites S18 AC17, the S18 "Out of scope" list and `docs/knowledge.md:533`.

| Candidate | Voter | Vote | Severity | Own reproduction | Source |
|---|---|---|---|---|---|
| C1 | claude-1 | REAL | MAJOR | yes | earlier session |
| C1 | claude-2 | REAL | MAJOR | yes | earlier session |
| C2 | claude-1 | REAL | MAJOR | yes | earlier session |
| C2 | claude-2 | REAL | MAJOR | yes | this session |
| C3 | claude-1 | REAL | MAJOR | yes | this session |
| C3 | claude-2 | REAL | MAJOR | yes | this session |
| C4 | claude-1 | REAL | MAJOR | yes | this session |
| C4 | claude-2 | REAL | MAJOR | yes | this session |
| C5 | claude-1 | REAL | MINOR | yes | this session |
| C5 | claude-2 | NOT REAL | MINOR | yes | this session |
| C6 | claude-1 | REAL | MINOR | yes | this session |
| C6 | claude-2 | REAL | MINOR | yes | this session |

---

<!-- full text of vote-C1-claude-1.md -->

# C1 — REAL, MAJOR

Independent reproduction at pinned HEAD `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781`; own_repro=true.

Expected: `implementation-roadmap/architecture-target.md:94` requires each response's deadline to cover every known dependency expiry and known expiry to clear dependent values immediately. `docs/local-review.md:1040` requires the earlier actual deadline and clearing dependent rendered values for expired metadata. S18 AC7 requires the shared freshness utility; AC5 R9 clears governed values on withhold.

Actual: ordinary page completions dispatch directly (`graph.mjs:477`, `:488`); freshness receives only replay completions (`:524`). Ordinary successful pages are admitted without their freshness metadata (`graph-state.mjs:399`), and ordinary withheld pages only set F4 (`:369`).

Command: `node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/c1-v1-page-deadline.mjs`

```text
before dependency expiry {"now":"2026-10-01T00:00:05.000Z","nodeVisible":true,"inspectorLabel":true,"withheld":null,"reads":2}
after dependency expiry {"now":"2026-10-01T00:00:08.000Z","nodeVisible":true,"inspectorLabel":true,"withheld":null,"reads":2}
after ordinary withheld page {"now":"2026-10-01T00:00:08.000Z","nodeVisible":true,"inspectorLabel":true,"withheld":null,"reads":3}
```

The branch response expires at `00:00:07`; its node and selected inspector label still render at `00:00:08`. The probe uses the committed mounted-screen harness, actual transport, freshness utility and reducer, with the documented Expand → select → Load more path. This is real reachable input: `smi_knowledge/graph/pages.py:566–569` collects expiry only for displayed support, so a newly displayed branch dependency may expire before the seed; `graph_routes.py:105–108` passes those expiries to `compose_governed`. No malformed envelope is needed.

The same ordinary `applyPage` path covers branch Expand/Filters, Load more, Retry and Reload, and seed Load more/Retry/Reload after F11. Replay paths are separate. This is new evidence beyond the decided barred-ID and inspector-on-close findings.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C1-claude-2.md -->

Vote: REAL — MAJOR. own_repro=true.

Evidence:
- At pinned HEAD `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781`, my independent mounted-screen probe reproduced the deadline bypass and ordinary-withheld retention through the real transport, freshness controller, reducer and inspector.
- Expected: `implementation-roadmap/architecture-target.md:94` requires known expiry to clear dependent values immediately; `docs/local-review.md:1040` requires clients to fire at the earlier actual deadline. S18 contract AC5 R9 and E63/E116 require withheld envelopes to clear labels, shapes, edges and support immediately.
- Actual: `src/smi_review/static/client/graph.mjs:488` dispatches ordinary PR results directly; `:524` only returns replay results to freshness. `src/smi_review/static/client/graph-state.mjs:369` handles ordinary withheld as F4 while retaining members; `:399` admits ordinary pages without their validity metadata.
- Real reachable input class: Expand and Load more are documented user paths. The probe uses simulated server I/O, not a malformed envelope. `src/smi_knowledge/graph/pages.py:568` derives expiries from support actually displayed in each page; a newly reached branch can therefore have an earlier dependency expiry than its seed. `src/smi_review/graph_routes.py:105` sends those expiries into `compose_governed`.
- Class coverage: ordinary first pages from Expand/Filters and ordinary Load more/Retry/Reload (seed or branch, after a governed lease) share `applyPage`; replay has separate metadata aggregation. This is distinct from the decided barred-ID and Back/close inspector findings.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/c1-v2-probe.mjs`
- Literal output (exit 0):
```text
ordinary branch applied {"now":"2026-10-01T00:00:05.000Z","shown":true,"withheld":null,"inspectorLabel":true,"reads":2}
branch deadline passed {"now":"2026-10-01T00:00:08.000Z","shown":true,"withheld":null,"inspectorLabel":true,"reads":2}
ordinary withheld applied {"now":"2026-10-01T00:00:08.000Z","shown":true,"withheld":null,"inspectorLabel":true,"reads":3,"targetFailure":"withheld"}
```

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C2-claude-1.md -->

# C2 — REAL, MAJOR

Independent reproduction at `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781`; own_repro=true.
Expected: contract AC5 R1 / S18-G10 says an open branch root stays visible while that branch is open, including after its supplying branch collapses. E105 explicitly covers this exploration; R9 clears values during withholding, while R10 ends F9 after successful replay.
Actual: after E105, `withhold(expired)` then successful replay loses m and its m–q edge, although m's branch stays open and q returns. A second successful replay cannot recover m. The seed-supplied root control recovers.
Command: `node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/c2-v1-recovery.mjs`
Literal output:
```text
detached-before {"rootVisible":true,"neighborVisible":true,"edgeVisible":true,"branchOpen":true,"rootValuePresent":true,"withheld":null,"replayOK":true}
detached-after {"rootVisible":false,"neighborVisible":true,"edgeVisible":false,"branchOpen":true,"rootValuePresent":false,"withheld":null,"replayOK":true}
detached-second-replay {"rootVisible":false,"neighborVisible":true,"edgeVisible":false,"branchOpen":true,"rootValuePresent":false,"withheld":null,"replayOK":true}
seed-root-control {"rootVisible":true,"branchOpen":true,"replayOK":true}
```
Cause: `src/smi_review/static/client/graph-state.mjs:662` clears every root value; `:497–501` restores it only from remaining page values. The owner initializes `seen` with the root (`src/smi_knowledge/graph/pages.py:494`) and returns only newly reached nodes (`:629` onward), so replaying the root's own branch cannot supply that value.
Reachability: real documented user path E105 plus AC7 recovery, exercised with the committed Session/model world and no state injection; the owner's root omission matches the model. No SQL or live calls used.
Class coverage: every open root supplied solely by `rootValue` after ancestor collapse or membership replacement; all four withholding reasons share the unconditional clear. Roots supplied by replayed seed/sibling pages are the passing control.
This is distinct from the decided replay-nontermination and barred-ID defects: replay finishes successfully here and loses a permitted root. MAJOR: wrong result on a covered reachable path.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C2-claude-2.md -->

# Vote C2 — claude-2

Vote: REAL. Severity: MAJOR. Input: real (expand A, expand m, collapse A is E105; the lease then expires and recovers; no state injection).
Requirement: S18-G10 (constraints line 20) "An open branch keeps its root entity visible while it is open, also when the branch that brought that root collapses"; contract line 85 (AC5 R1) "The root of an open branch X stays visible while X is open"; R10 "A replay with no failed page ends F9".
Code: `graph-state.mjs:662` (`withhold` sets every `rootValue` null); `:497-502` (restored only if another target's page carries the root). Owner `pages.py:494` starts with `seen: [root]`, and `:515` builds the membership from returned nodes only, so the branch never returns its root. `pages.py:496` gives `root_unavailable` for a root that is not permitted, so `ok` means m is still permitted.
Probe (mine): `node OUT/voters/C2-2/probe.mjs`: reducer, then the mounted screen with the real freshness controller (reads lost for more than 30 s, then good). Full output in `out.txt`. Literal lines:
  CLAIM    before    {"entities":["A","B","m","q"],"mq":true,"branches":["m:ok:m@A"],"withheld":null,"ok":true}
  CLAIM    recovered {"entities":["A","B","q"],"mq":false,"branches":["m:ok:null"],"withheld":null,"ok":true}
  CLAIM x3 recovered {"entities":["A","B","q"],"mq":false,"branches":["m:ok:null"],"withheld":null,"ok":true}
  CTRL no withhold recovered {"entities":["A","B","m","q"],"mq":true,"branches":["m:ok:m@A"],"withheld":null,"ok":true}
  CTRL no collapse recovered {"entities":["A","B","m","n","q"],"mq":true,"branches":["A:ok:A@seed","m:ok:m@A"],"withheld":null,"ok":true}
  SCREEN before {"nodes":["A","B","m","q"],"mqEdge":true,"withheld":null,"order":["m"]}
  SCREEN network down past the lease {"nodes":[],"mqEdge":false,"withheld":"expired","order":["m"]}
  SCREEN recovered {"nodes":["A","B","q"],"mqEdge":false,"withheld":null,"order":["m"]}
  heading: 'Branch from Not shown now: collapsed, not loaded or not permitted.'
Counter-reading checked: R9 requires the clear, a visible item needs a "present governed value", and R10 removes "an ID that no replayed membership holds". These do not permit the result: R1 and G10 cover exactly a root that no membership holds, and the same replay without a withhold keeps m. The clear is correct; the missing recovery is the defect.
Reasoning: after a successful recovery a permitted root and its edge stay lost while the branch is open, and more replays do not restore them. Not BLOCKER: no data is lost, nothing is exposed, and the user can collapse the branch and expand A and m again. No overlap with S18-decided.md (round 1 C1 and C2 are different paths).
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C3-claude-1.md -->

# Vote C3 — claude-1

Vote: REAL. Severity: MAJOR. Input: real (Tab to a row button, press Enter; the buttons come from the normal list render).
Overlap: r1 accepted C3 is about arrows with focus on the row; this is Enter with focus on a nested button. Not decided or excluded in S18-decided.md.

Requirement text
- S18-contract.md:132 (AC10): "Keys act only when the focus is on the canvas or on a list row"; "Enter selects." S18-constraints.md:35 (S18-G35) states the same focus rule (not the Enter rule).
- S18-contract.md:134 (AC10): "Each row has every control that `offers` gives for its target (... Expand, Collapse ..., Pin or Unpin; ... Load more, Retry or Reload ...)" (S18-G34, raised for list-only and keyboard-only users).
- S18-contract.md:194: keyboard-only and list-only "traversal, evidence, pin, collapse, Load more, retry".

Code: graph.mjs:1007 climbs from the focused button to its `data-graph-row` ancestor; :1020-1022 dispatches `select`; :1033 calls preventDefault, which cancels the button's native Enter click.

Probe: `node OUT/voters/C3-1/probe.mjs` (own; real mounted screen; click follows keydown only if not cancelled). JSON trimmed to b=branches p=pinned r=pageReads:
  expand   Enter prevented=true  b0 p0 r1 -> b0 p0 r1, sel null->663a   | Space prevented=false b0->b1 r1->r2
  pin      Enter prevented=true  p0 -> p0, sel null->663a               | Space prevented=false p0->p1
  unpin    Enter prevented=true  p1 -> p1, sel null->663a               | Space prevented=false p1->p0
  collapse Enter prevented=true  b1 -> b1, sel null->663a               | Space prevented=false b1->b0
  retry    Enter prevented=true  r2 -> r2, sel null->663a
  loadMore Enter prevented=true  r2 -> r2, sel null->a7b2               | Space prevented=false r2->r3
  camera button (no row ancestor) Enter prevented=false (control)
Not run by me: branch Reload (same handler and row) and a real browser (the DOM shim models Enter's click from defaultPrevented).

Reasoning: focus on a button is not focus on the row, and "Enter selects" does not cover a button labelled Expand or Pin, so the offered control does the wrong thing with a standard activation key. Space and the e/p/c keys still work, so AC10 is not wholly blocked (not BLOCKER), but the wrong result is on an ordinary covered keyboard path, not a rare one (not MINOR).

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C3-claude-2.md -->

# Vote C3 — claude-2
Vote: REAL. Severity: MAJOR. Input: REAL (Tab to a list-row button that the screen offers, press Enter; a documented keyboard user path). own_repro: true.
Requirement:
- S18-contract.md:132 (AC10): "Keys act only when the focus is on the canvas or on a list row"; line 133: "Each pointer action has a labelled button."; line 134: "Each row has every control that `offers` gives for its target (... Expand, Collapse ..., Pin or Unpin; ... Load more, Retry or Reload ...)" (S18-G34, S18-G35).
- S18-contract.md:194 (AC16): "keyboard-only and list-only search, selection, traversal, evidence, pin, collapse, Load more, retry and fit". docs/local-review.md:638: "Each pointer action has a labelled button and a keyboard action."
Code: graph.mjs keydown handler (1003-1034): the `row` lookup walks from the focused BUTTON up to its `data-graph-row` ancestor; the Enter branch dispatches `select` and falls to `event.preventDefault()` (1033). FIELD_TAGS does not have BUTTON. A cancelled Enter keydown stops the native button click.
Command: node OUT/voters/C3-2/probe.mjs (own probe; real mounted screen; click follows only if keydown was not cancelled). Output, shortened to the changed fields:
  row Expand    Enter cancelled:true  branches 0 -> 0, reads 1 -> 1, sel null -> a7b2
  row Pin       Enter cancelled:true  pinned false -> false, sel null -> a7b2
  row Unpin     Enter cancelled:true  pinned true -> true, sel null -> a7b2
  row Collapse  Enter cancelled:true  branches 1 -> 1, sel null -> a7b2
  row Load more Enter cancelled:true  reads 2 -> 2, sel null -> a7b2
  row Retry     Enter cancelled:true  reads 2 -> 2, sel null -> a7b2
  the same six with Space: cancelled:false, each action runs (Expand 0 -> 1, Pin false -> true, Load more reads 2 -> 3), sel stays null
  CONTROL Load more in the targets panel (no row): Enter cancelled:false, reads 2 -> 3
Not tested by me: Reload (same `controlButton` and handler). No real browser was run; the cancel effect is the standard button activation rule.
Baseline: `git show 6ae04fc7:src/smi_review/static/client/graph.mjs` fails (file absent), so not PRE-EXISTING. S18-decided.md: C3 of round 1 was arrows on a focused row; not this case.
Reasoning: Enter on a labelled Pin, Collapse, Load more or Retry button silently does another action (select). Space, the row keys `e`/`p` and the targets panel are workarounds, so no control is fully unreachable and it is not a BLOCKER; but it is a wrong result on a common input that AC10 covers, so MAJOR and not MINOR.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C4-claude-1.md -->

# Vote C4 — claude-1
Vote: REAL. Severity: MAJOR. Input: REAL (F1 fixture posts made by the real owners, search saved through GC1, pages read through PR over loopback HTTP; the client's own default query for case 1).
Requirements: contract P37 (line 391): `graph.branch.empty` is the *Empty* text "No permitted relationships match ..." (AC14); the retired page showed it only for `if not graph['relationships']` (6ae04fc7 graph_views.py:176). Contract E88 (line 297): `noItemsMore` is for a "First branch page with no item and a cursor" (AC6). docs/knowledge.md:514: "The root is not an item."
Code: graph.mjs:744 sums `members.entities`, :749 and :750 test `members <= 1`. This assumes that the root is in the membership, but pages.py `page_ids` holds only returned nodes and omitted IDs.
Probe (own; files in voters/C4-1/):
 1. dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider -p conftest -c SRC/pyproject.toml --rootdir=SRC --basetemp=W/tmp W/test_v_c4.py  (run review-20261222104225-620, code 0)
  one_neighbour_A2 status ok nodes 1 rels 1 member_entities 1 root_in_membership False cursor False
  two_neighbours_A1 status ok nodes 2 rels 2 member_entities 2 root_in_membership False cursor False
  empty_A2_basis_human status empty nodes 0 rels 0 member_entities 0 root_in_membership False cursor False
  cursor_A1_nodes2 status ok nodes 1 rels 1 member_entities 1 root_in_membership False cursor True
 2. node W/client.mjs  (real mounted client on those pages; only the envelope times and the echoed generation are rebased; excerpt)
  one_neighbour_A2 edges 1 notices [["branch_empty","No permitted relationships match these traversal filters in this bounded selection."]]
  two_neighbours_A1 edges 2 notices []
  empty_A2_basis_human edges 0 notices [["branch_empty","No permitted relationships match ..."]]
  cursor_A1_nodes2 edges 1 notices [["no_items_more","This page has no items. More items can be loaded."],["more","Partial view: ... Shown: 1 entities, 1 relationships. ..."]]
Notes: cases 1 to 3 differ only in the count, so the defect is the `<= 1` limit. Case 4 used a page read with node_limit=2 (allowed by the filter panel); the harness click itself sent the default query. Two earlier runs of probe 1 failed on my import and fixture setup, not on the product.
Scope: both lines were already in the round 1 head cd2725b8, so the r1fix diff did not add them. S18-decided.md does not cover them.
Reasoning: an account with one post is an ordinary input, and with default settings the screen denies a relationship that it draws at the same time. This is a wrong result on input that the contract covers; the graph data itself is correct, so it is not a BLOCKER.
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C4-claude-2.md -->

# Vote C4 — claude-2

Vote: **REAL**. Severity: **MAJOR**. Input: **real** (posts published by the real owners, GC1 save, live PR route over loopback; the first case uses the untouched default filter panel). Not in S18-decided.md.

Requirements
- S18-contract.md:297 (E88): "First branch page with no item and a cursor" -> `graph.branch.noItemsMore`.
- S18-contract.md:391 (P37) and AC14 (:154): the empty text "No permitted relationships match these traversal filters in this bounded selection." At the baseline (`graph_views.py:176`) it shows only for `if not graph['relationships']`.
- docs/knowledge.md:514, branch page: "The root is not an item." `pages.py` `_walk` starts with `seen=[root]`, so `memberships` never holds the root.
Code: `graph.mjs:744` counts entity members; `:749` and `:750` test `members <= 1`, which is right only if the root is a member. `graph-state.mjs:305-307` copies the wire membership and adds no root.

Own probe (`OUT/voters/C4-2/test_probe_c4.py` + `client.mjs`; the mounted client GETs each page live from the route, only envelope times move to the fake clock):
`dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --basetemp=OUT/voters/C4-2/tmp OUT/voters/C4-2/test_probe_c4.py` (run review-20261222104518-6041, 1 passed). Output, query strings cut:
```
one neighbor, defaults:     route status=ok member_entities=1 member_rels=1 root_in=false cursor=false
  screen edges=1 notices=["branch_empty: No permitted relationships match these traversal filters in this bounded selection."]
one neighbor then cursor:   route status=ok member_entities=1 member_rels=1 root_in=false cursor=true   (node_limit=2)
  screen edges=1 notices=["no_items_more: This page has no items. More items can be loaded.","more: Partial view: ... Shown: 1 entities, 1 relationships. ..."]
CONTROL two neighbors:      member_entities=2 member_rels=2 cursor=false -> screen edges=2 notices=[]
CONTROL zero, complete:     status=empty members 0/0 cursor=false -> notices=["branch_empty: ..."]
CONTROL zero, cursor:       status=empty members 0/0 cursor=true  -> notices=["no_items_more: ...","more: ..."]
```
Reasoning: an account with one post is ordinary input, and its branch says that no relationship matches while its edge is on the screen. The controls show that the two notices are correct for zero items and wrong only at exactly one; the committed client fixtures hide this because they put the root in the membership.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

<!-- full text of vote-C5-claude-1.md -->

# Vote C5 — claude-1

Vote: REAL. Severity: MINOR. Input: synthetic (only an SQL tamper gives a non-finite or year-10000 `queried_at`; the writer stores the clock time). PRE-EXISTING: yes.

Requirement relied on
- `.scratch/pilot-roadmap/contracts/S17-contract.md:112` (AC6): "No driver, loader or projection exception leaves `page`. [S17-G08]". Line 136 (AC9): "When stored search data cannot be read, the route answers HTTP 200 with `data` equal to exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`".
- `docs/local-review.md:651` states the same for PR. `pages.py` `_owner` docstring: "a stored value that the driver cannot decode fails the page closed".
- Weaker than the candidate says: the graph `AGENTS.md` paragraph and `docs/knowledge.md:533` promise this only for stored JSON and wrong shapes; `queried_at` is not JSON and is not in that list.

Code path: `pages.py` `_display` -> `_stored` -> `_owner` (catches `ValueError, RecursionError`) -> `KnowledgeQueries.read`, `SELECT * FROM knowledge_query_results`. `psycopg.DataError` is not a `ValueError`, so it leaves `page`.
Baseline: `git diff --stat 6ae04fc7..e389df91 -- src/smi_knowledge/graph/pages.py src/smi_knowledge/queries` shows no change.

Own probe: `OUT/voters/C5-1/test_vote_c5.py`, run review-20261222104355-3715 through the managed wrapper:
`dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --basetemp=$W/tmp -c pyproject.toml --rootdir=. -o pythonpath="src tests" -p conftest $W/test_vote_c5.py -q -s --tb=short`
```
control-untouched: GR1 200 ok | PR 200 ok | owner ok
control-year-9000: GR1 200 ok | PR 200 ok | owner ok
control-coverage-list: GR1 200 ok | PR 200 stored_state_unreadable | owner stored_state_unreadable
queried_at-infinity: GR1 200 ok | PR 503 code=unavailable | owner psycopg.DataError: timestamp too large (after year 10K): 'infinity' ValueError=False
queried_at-minus-infinity: GR1 200 ok | PR 503 code=unavailable | owner psycopg.DataError: timestamp too small (before year 1): '-infinity' ValueError=False
queried_at-10000: GR1 200 ok | PR 503 code=unavailable | owner psycopg.DataError: timestamp too large (after year 10K) ValueError=False
7 passed, 1 warning in 7.02s
```
(Lines shortened: the `PROBE` prefix and the null error fields are removed. The seventh case, search `created_at` infinity, gave GR1 200 stored_state_unreadable and PR 200 ok.)

Reasoning: the page breaks the S17 AC6 sentence, and the damaged JSON control shows the intended result. It is not an S18 regression: S18 AC17 and "Out of scope" keep `KnowledgeGraph.page`, `KnowledgeQueries` and the PR route as at the base, so a correction needs a scope decision or a known-issue record, not an S18 fix by default. `S18-decided.md` lists only the `KnowledgeGraph.read` `created_at` instance, so this instance is not a duplicate.
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

<!-- full text of vote-C5-claude-2.md -->

# Vote C5 — claude-2
**Vote: NOT REAL** (as an S18 finding). Severity if real: MINOR. Input: synthetic (SQL-written `queried_at`; the owner writes `datetime.now(timezone.utc)`, queries/store.py `search`).
**The behaviour claim is correct; the requirement claim is not.** I reproduced the 503 with my own probe.
Requirement text:
- S18-contract.md:200 (AC17): "`KnowledgeGraph.read`, `KnowledgeGraph.page` and the PR route give the same results as at the base. ... `KnowledgeQueries` does not change."
- S18-contract.md:442 (Out of scope): "A change of `KnowledgeGraph.read`, `KnowledgeGraph.page`, `KnowledgeQueries` or the PR route".
- S18-contract.md AC13: the 200-never-503 rule is for GR1; the PR bullet covers only how the screen renders a page. S18-r1-accepted.md C5 scope: "Do not change `search`, `read`, `page`, the PR route".
- docs/knowledge.md:533 lists what gives `stored_state_unreadable` on a page: stored JSON (`scope`; `query_scope`, `coverage`, `unknowns`; `versions`; cursor `state`) or a wrong shape. No timestamp column. graph/AGENTS.md (last paragraph), which the candidate cites, also says "a stored JSON value". `queried_at` is TIMESTAMPTZ.
- `git diff 6ae04fc7 ee302765 -- src/smi_knowledge/graph/pages.py src/smi_knowledge/queries` is empty: the result equals the base, as AC17 requires.
Text for the other reading: the `_owner` docstring (pages.py:247, "a stored value that the driver cannot decode fails the page closed"), docs/local-review.md:651 ("When stored search data cannot be read") and catalog C3.7 are broader. They are an S17 or later-ticket matter; they do not override AC17.
Probe: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$SRC/tests dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -p conftest -c $SRC/pyproject.toml --rootdir=$SRC --basetemp=$OUT/voters/C5-2/tmp $OUT/voters/C5-2/test_c5_probe.py -q -s --tb=short` (run review-20261222104630-7588; `retry_kind` and later error keys cut here)
```text
C5 control: GR1 200 ok | PR 200 ok | owner ok
C5 max_ok: GR1 200 ok | PR 200 ok | owner ok
C5 inf: GR1 200 ok | PR 503 {'code': 'unavailable', ... | owner psycopg.DataError mro_valueerror=False dataerror=True
C5 neg_inf: GR1 200 ok | PR 503 {'code': 'unavailable', ... | owner psycopg.DataError mro_valueerror=False dataerror=True
C5 y10000: GR1 200 ok | PR 503 {'code': 'unavailable', ... | owner psycopg.DataError mro_valueerror=False dataerror=True
C5 json_coverage: GR1 200 ok | PR 200 stored_state_unreadable | owner stored_state_unreadable
6 passed, 1 warning in 6.70s
```
Reasoning: the contract fixes the page result at the base result, and the detailed page contract limits the unreadable status to stored JSON, so the inherited 503 breaks no S18 requirement. It is worth a known-issue line for the S17 page owner, next to the decided `KnowledgeGraph.read` instance (S18-decided.md names `read`, not this one).
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

<!-- full text of vote-C6-claude-1.md -->

# Vote C6 — claude-1

Vote: REAL. Severity: MINOR. Input: synthetic for the wrong result (page fixtures at the cap); the precursor needs only the committed model world.
Requirement (OUT/inputs/S18-contract.md): line 25, Client bounds: "A held relationship ID is a relationship ID in a membership whose two endpoint IDs are held." Line 96, R12: only "A page that would exceed them" is cut; "a relationship with an endpoint that is not held is not held."
Code: `graph-state.mjs` `admit` adds every `page.members.relationships` ID to `heldRelationships` with no endpoint test. `removeIds` leaves a relationship of a removed entity in the membership unless its ID is listed.
Reach: `restart_required` lists only the relationships that its own branch saw (`src/smi_knowledge/graph/pages.py`, `seen_edges`), so relationships of sibling branches stay. This path needs no `root_unavailable` and no collapse; it is a second route to the state that the candidate describes.
Probe (own): `node OUT/voters/C6-1/probe.mjs` (committed `Session`; at most 50 relationships a page, at most 8 pages a branch). I did not run or open the finder's probes. Literal output:

    P1 {"status":"restart_required","nHeld":false,"countedRel":3,"definitionHeld":0}
    P2 removal
      full {"hubHeld":true,"counted":2000,"definitionHeld":2000,"visibleEdges":2000}
      after restart_required {"hubHeld":false,"counted":1950,"definitionHeld":0,"visibleEdges":0}
      new branch, 100 valid edges sent {"hubHeld":false,"counted":2000,"definitionHeld":50,"visibleEdges":50}
       {"bound":true,"cursor":"d2","loadMoreOffered":false,"notice":1}
      after next revalidation {"hubHeld":false,"counted":100,"definitionHeld":100,"visibleEdges":100}
       {"bound":false,"loadMoreOffered":true}
    P2 control (last 2 lines)
      new branch, 100 valid edges sent {"hubHeld":true,"counted":150,"definitionHeld":150,"visibleEdges":150}
       {"bound":false,"cursor":"d2","loadMoreOffered":true,"notice":0}

Reasoning: with 50 relationships held by the definition, a valid page of 50 loses every relationship, shows the bound notice and loses Load more, which R12 does not allow. It stays MINOR: the cap state is synthetic, no withdrawn value shows, and a later good revalidation corrected it in the probe.
Overlap: S18-decided.md has no decision on this. Round 1 C2 is about late additions of removed IDs. The baseline has no `graph-state.mjs`, so it is not pre-existing.
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

<!-- full text of vote-C6-claude-2.md -->

# Vote C6 — claude-2

Vote: REAL. Severity: MINOR. Input: synthetic for the cap effect (hand-built pages); the precursor (a dangling relationship that is still counted) reproduces with the committed model world.
Requirement (inputs/S18-contract.md):
- Line 25, Client bounds: "held relationship IDs ≤ 2,000 ... A held relationship ID is a relationship ID in a membership whose two endpoint IDs are held."
- Line 96, R12: only "A page that would exceed them" is cut; "a relationship with an endpoint that is not held is not held."
Code: `graph-state.mjs` `admit` adds every `page.members.relationships` ID to `heldRelationships` with no endpoint check. It checks endpoints only for the incoming page. `removeIds` keeps a relationship whose endpoint it removed. `pages.py:495-502` gives `root_unavailable` with `relationship_ids: []`, so the client gets no list of those edges.
Own probe: `node OUT/voters/C6-2/probe.mjs` (5 branches x 8 pages x 50 edges, the owner page bound; M is withdrawn, Expand M, `root_unavailable`, Collapse M, then Expand Z with 5 new edges and a cursor). Literal output:

    {"hub":true,"heldM":false,"countedByCode":2000,"heldByContract":1995,"visibleBefore":1995,"newEdgesShown":0,"bound":true,"loadMore":false,"notice":1}
    {"hub":false,"heldM":true,"countedByCode":1995,"heldByContract":1995,"visibleBefore":1995,"newEdgesShown":5,"bound":false,"loadMore":true,"notice":0}
    {"model":"root_unavailable","mHeld":false,"danglingCounted":1}
    {"afterReplay":true,"danglingCounted":0}

Line 1 is the claim. Line 2 is the control with the same 1,995 qualifying edges and no edge to M. Lines 3 and 4 use the committed `Session`/`serve` model world, without a fixture page.
Reasoning: with 1,995 held relationships by the contract definition, 5 more reach exactly 2,000, so R12 permits all 5. The code shows none, reports the client bound and removes Load more.
Limits: the effect needs about 2,000 relationships on the screen plus a withdrawal between replays. In the model world the next successful replay removed the dangling ID. No case exceeds the bound or shows a wrong edge. I ran no database producer for this volume.
Decided list: no overlap. C2 of round 1 bars additions from older reads; here the Z read is sent after the removal. S18-Q5 fixes the number, not this count. Not PRE-EXISTING by the candidate's baseline check (I did not repeat it).

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## Vote lines

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
