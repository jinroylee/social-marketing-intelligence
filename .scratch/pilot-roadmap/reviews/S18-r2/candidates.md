# S18 round 2 candidates

Review head: `ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781` (product files equal to `e389df915a6ad9700a0b693a21e5d03e8bdb425c`). Baseline: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`.

Six distinct candidates: four proposed MAJOR and two clearly marked MINOR; one PRE-EXISTING. No votes are included in this file. Candidate IDs here are round-2 IDs, distinct from the accepted round-1 IDs.

The verifier and four fresh hunters produced no duplicate finding requiring a combined candidate. All six claims were checked against S18-decided.md: each states the new evidence, and none repeats the expressly open KnowledgeGraph.read.created_at instance, deferred browser execution, expected guard stop, or an already-fixed reproduction. C5 retains the accepted original MINOR severity and distinguishes its completed prescribed header correction from the broader residual class. C6 is conservatively synthetic-only MINOR.

Baseline checks were performed by the lead with git show and are recorded in baseline-checks.md. L4 reported NO CANDIDATES; its probe list is in hunt-L4.md. Hunt and verification coverage limitations remain in their respective reports; bounded probes are not claimed as exhaustive proof.

| Candidate | Lens | Primary tag | Proposed severity | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L1 | spec-intent | MAJOR | no |
| C2 | L1 | spec-intent | MAJOR | no |
| C3 | L1 | spec-intent | MAJOR | no |
| C4 | L2 | behaviour-change | MAJOR | no |
| C5 | verify | hostile-input | MINOR | yes |
| C6 | L3 | composition-order | MINOR | no |

## C1 — Ordinary page reads bypass their governed display deadlines

Lens: L1. Tag: spec-intent. Proposed severity: MAJOR. PRE-EXISTING: no.
Baseline check: both graph client modules are absent at 6ae04fc7; entry.mjs mounts no graph screen.
- Class: `spec-intent`, `composition-order`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph.mjs:477`, `:488`, `:506`, `:524`; `src/smi_review/static/client/graph-state.mjs:369`, `:399`.
- Expected: S18 AC7 uses the shared freshness utility; AC5 R9 and E63/E116 clear governed values on a withheld envelope. The shared contract (`implementation-roadmap/architecture-target.md:94`) says each response's deadline covers every known dependency expiry and known expiry clears dependent values immediately. `docs/local-review.md` D4 says clients fire at the earlier actual deadline, and expired metadata clears dependent rendered values.
- Actual: only a replay result reaches the freshness controller. Ordinary PR responses go directly from `read.done` to the reducer and DOM. Their `display_valid_until`, checked time and frontier never update or constrain the active lease. An Expand result with a shorter dependency deadline remains visible after that deadline. A subsequent ordinary `content_state: withheld` answer only sets target F4 and retains the expired node and selected inspector label; it never starts F9.
- Real input: a documented Expand/Load more user path. The reproduction uses the committed mounted-screen harness with the real transport, shared freshness utility, inspector and reducer. The short deadline represents a real owner output: `smi_knowledge/graph/pages.py:568` collects expiries only for support actually displayed in that page, and `graph_routes.py:105` passes them to `compose_governed`. A newly reached branch can therefore introduce an earlier support expiry than the seed. This does not require a malformed or unsupported envelope.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-page-lease.mjs
```

Literal output:

```text
before branch deadline {"shown":true,"withheld":null,"reads":2}
after branch deadline {"now":"2026-10-01T00:00:08.000Z","shown":true,"withheld":null,"reads":2}
after ordinary withheld {"shown":true,"withheld":null,"labelInInspector":true,"reads":3}
```

- All instances: the common ordinary `applyPage` path covers branch first pages from Expand or Filters, Load more, Retry and Reload, and seed Load more/Retry/Reload after F11. Successful pages all bypass their metadata; withheld pages all use the failure-only branch at line 369. Replay pages take the separate metadata aggregation path and are not this instance. The existing screen withheld tests exercise replay, which does reach freshness.
- Decided-list relationship: new evidence; this is neither the accepted barred-ID failure nor the accepted Back/close inspector-clear failure. No earlier decided claim says an ordinary PR may ignore its own deadline or withheld response.


## C2 — Successful recovery loses the root of a still-open detached branch

Lens: L1. Tag: spec-intent. Proposed severity: MAJOR. PRE-EXISTING: no.
Baseline check: both graph client modules are absent at 6ae04fc7; entry.mjs mounts no graph screen.
- Class: `spec-intent`, `composition-order`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph-state.mjs:662`, `:497`, `:501`; supporting owner behavior: `src/smi_knowledge/graph/pages.py:629` (`_walk` returns newly reached neighbors rather than the root).
- Expected: AC5 R1 / S18-G10 and E105 keep an open branch's root visible after its ancestor branch collapses. AC5 R9 correctly clears values during withholding; R10 and AC7 then recover the governed view after a successful revalidation. Keeping the branch open must not strand its still-permitted root after the lease recovers.
- Actual: expand A, expand its hop-2 entity m, collapse A, withhold, then successfully revalidate. `withhold` clears m's sole governed value (`rootValue`). Recovery restores a null root value only if some replayed page contains m's entity value. The remaining m branch returns q and the m–q relationship, not m's value. Seed has no m. F9 ends with `replayResult.ok === true`, but m remains absent, its relationship cannot draw, and its still-open branch has an unavailable root. Further replay of the same remaining targets cannot restore m.
- Real input: precisely the documented E105 exploration followed by the documented AC7 withheld/recovery sequence. The committed model world is used; its branch-root omission matches `_walk` in the real owner. No state injection or damaged stored data is needed.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-recovery.mjs
```

Literal output:

```text
before {"m":true,"q":true,"branches":1}
withheld withheld
recovered {"withheld":null,"m":false,"q":true,"branches":1,"rootValue":null,"replay":true}
```

- All instances: every open branch whose root is retained solely by its `rootValue`, after the membership that originally supplied that value has gone (ancestor collapse or replacement), goes through the same unconditional root clearing and conditional recovery. The same code handles all F9 reasons (`withheld`, `expired`, `invalid_metadata`, `unavailable`). Roots still present in a replayed seed or sibling page recover and are the near-miss class.
- Decided-list relationship: new event-pair evidence, distinct from accepted C1 (replay entries never finish) and C2 (removed IDs return). Here replay completes successfully and a permitted root fails to return.


## C3 — Enter on list action buttons selects the entity and cancels the button action

Lens: L1. Tag: spec-intent. Proposed severity: MAJOR. PRE-EXISTING: no.
Baseline check: both graph client modules are absent at 6ae04fc7; entry.mjs mounts no graph screen.
- Class: `spec-intent`, `test-gap`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph.mjs:1007`, `:1020`, `:1033`; affected button producers `:822` and `:828`.
- Expected: AC10/S18-G35 confines graph navigation keys to focus on the canvas or list row; AC10/S18-G34 and AC16 require keyboard/list traversal, pin, collapse, Load more and retry controls. A focused labelled HTML action button must retain its Enter activation.
- Actual: the key handler walks from every focused button to its ancestor row, treating that button as row focus. Enter dispatches `select` and calls `preventDefault`, canceling native button activation. Thus Enter on Expand, Pin, Unpin, Collapse, Load more, Retry and Reload performs none of the advertised action; it selects the row entity instead. This also changes selection unexpectedly when using an action button.
- Real input: Tab to an offered list action button and press Enter. The probe dispatches a cancelable keydown through the real mounted handler and runs native Enter's click only when keydown has not been canceled. The literal `defaultPrevented:true` proves the native activation is suppressed; no browser-specific timing or synthetic state is needed. Actual browser execution was not performed.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-row-enter.mjs
```

Literal output:

```text
{"control":"expand","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":false,"pinnedAfter":false,"pageReads":1,"selected":true}
{"control":"pin","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":false,"pinnedAfter":false,"pageReads":1,"selected":true}
{"control":"unpin","defaultPrevented":true,"branchesBefore":0,"branchesAfter":0,"pinnedBefore":true,"pinnedAfter":true,"pageReads":1,"selected":true}
{"control":"collapse","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":2,"selected":true}
{"control":"loadMore","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":2,"selected":true}
{"control":"retry","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":3,"selected":true}
{"control":"reload","defaultPrevented":true,"branchesBefore":1,"branchesAfter":1,"pinnedBefore":false,"pinnedAfter":false,"pageReads":3,"selected":true}
```

- All instances: the seven entity-row action button kinds above share this handler; all seven were independently exercised. Entity Select and relationship Select are intercepted too, but their action happens to match the row selection and is not an additional failure. Inspector and target-panel action buttons have no row ancestor and avoid the defect. Space activation remains possible, which limits the impact but does not make Enter perform the promised action.
- Decided-list relationship: accepted C3 addressed arrows with actual entity-row focus. This new evidence is Enter with focus on a nested action button, across every list action kind, and does not re-report the fixed arrow reproduction.


## C4 — One-neighbor branches falsely say they have no relationships or no items

Lens: L2. Tag: behaviour-change. Proposed severity: MAJOR. PRE-EXISTING: no.
Baseline check: graph_views.py:176–177 tests absence of relationships; a one-edge branch does not get the notice. The new graph client is absent at baseline.
- Class: `behaviour-change` (C6.11), with C8 fixture realism evidence.
- Severity: **MAJOR**.
- Input classification: **real**. The reproduction creates F1 with the real ingestion, canonical, knowledge and publication owners, saves through GC1, and reads PR over the loopback HTTP route. An account with one published post, or a first page bounded to one neighbor, is producible through documented callers.
- Location: `src/smi_review/static/client/graph.mjs:749` and `:750` (the `members <= 1` conditions; count computed at `:744`).
- Expected: contract AC14/P37 reserves “No permitted relationships match these traversal filters in this bounded selection” for the empty-relationships state. Contract E88 reserves `graph.branch.noItemsMore` for a first branch page **with no item** and a cursor. PR excludes the root from returned nodes and memberships (`src/smi_knowledge/graph/pages.py:515-522`; graph AGENTS.md says “returning the root as an item” is an antipattern). A page with one neighbor and one relationship must show those results without either empty notice.
- Actual: `renderTargets` sums branch `membership.entity_ids`, then treats counts zero **and one** as empty. Both a complete branch containing one relationship and a cursor-bearing branch containing one relationship display a false empty notice. The edge is visible at the same time.
- Every confirmed product instance: (1) the completed branch at line 749 (`branch_empty`), and (2) the first cursor-bearing branch at line 750 (`no_items_more`). They are the two sibling conditions with the same root-count assumption.
- Supporting test defect: the committed model world includes the root in branch membership (`tests/client/graph-state-check.mjs:52-56`, emitted at `:89`), and the rich parity world also does so (`tests/client/graph-parity.mjs:49-55`). The real PR producer does not include it. This explains why their one-neighbor cases do not expose the conditions.
- This is new evidence, not a decided round-1 finding: it uses real producer memberships and concerns the two empty notices, not C1–C8.

Reproduction artifacts: `probe_l2_db.py::test_l2_capture_one_neighbor_pages`, `l2-real-pages.json`, and `probe_l2_one_neighbor.mjs`, all beside this report. The Node probe feeds the captured real PR data unchanged except for the echoed request generation; it rebases only the envelope checked-at/lease timestamps to the fixed harness clock. All node, relationship and membership data are the actual route output.

Run the real producer capture:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/l2-tmp /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe_l2_db.py -k capture_one_neighbor
```

Literal probe output (managed run `review-20261222102600-79879`, exit 0):

```text
real_PR ended nodes=1 relationships=1 membership_entities=1 root_in_membership=False cursor=False
real_PR cursor nodes=1 relationships=1 membership_entities=1 root_in_membership=False cursor=True
.
1 passed, 2 deselected, 1 warning in 2.03s
```

Run the real mounted client:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe_l2_one_neighbor.mjs
```

Literal output:

```text
ended visible_edges=1 notices=[["branch_empty","No permitted relationships match these traversal filters in this bounded selection."]]
cursor visible_edges=1 notices=[["no_items_more","This page has no items. More items can be loaded."],["more","Partial view: more items can be loaded. Shown: 1 entities, 1 relationships. A bound was reached: Node bound reached."]]
```


## C5 — unreadable owner timestamp still makes the graph page 503

Lens: verify (accepted round-1 C5 class). Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: yes.
Real-or-synthetic: SQL-corrupted stored value, synthetic-only; exercised through a real fixture and public route. Original MINOR severity retained.
- **Origin:** accepted C5 stored datetime decode class.
- **Severity:** MINOR (retain original; not escalated).
- **Tag:** hostile-input / composition; **PRE-EXISTING: yes**.
- **Location:** `src/smi_knowledge/graph/pages.py:246–258`, reached from `:264` / `:322`; actual decode at `src/smi_knowledge/queries/store.py:139`.
- **Expected:** a damaged stored value reached by the graph read fails closed to `stored_state_unreadable` under the graph owner/page unreadability promise (graph AGENTS last paragraph, pages.py `_owner` docstring; harness C3.7). The requested full-class audit expressly includes owner reads and exempts only the decided `KnowledgeGraph.read.created_at` instance.
- **Actual:** psycopg's `TimestamptzLoader` raises `psycopg.DataError`, which `_owner` does not catch. GR1 is 200/ok; the PR that follows is 503/unavailable. The source-free header therefore opens normally but the screen's initial/revalidation read cannot obtain the unreadable page status.
- **Input realism:** real fixture produced by public owners, one SQL-corrupted stored timestamp, then real public HTTP calls. Corruption itself is synthetic (as were the accepted C5 regression inputs); no provider or unsupported direct caller is needed.
- **Proved instances:** `knowledge_query_results.queried_at` on the pinned query result, independently with `infinity`, `-infinity`, and `10000-01-01 00:00:00+00`. The owner probe (`verify-stored.log`) proves DataError for all three; the HTTP probe (`verify-stored-route.log`) proves GR1 200/ok followed by PR 503/unavailable for all three. Other owner datetime fields at the same exception boundary were inspected, but are not claimed as independently reproduced instances.
- **Baseline:** `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:src/smi_knowledge/graph/pages.py` has the identical `_owner` catch of `(ValueError, RecursionError)`; the pinned-query read already used `SELECT *` at baseline. This is inherited, newly evidenced in the expressly requested class audit.
- **Correction-scope caveat:** C5 explicitly scoped its implementation to `header` and forbade changes to `read/page`. Accordingly the narrow prescribed correction is complete. This candidate is a residual class instance with new evidence, not a claim that the implementor disobeyed that scope.

Reproduction source is the self-contained `OUT/test_verify_stored.py`. Re-run only its route cases (each creates/cleans an isolated fixture schema):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider --basetemp="$OUT/verify-tmp/pytest-route-repro" "$OUT/test_verify_stored.py" -k query_timestamp_route -q -s --tb=short
```

Core reproduction, verbatim from that file:

```python
search_id = saved(client)
execute(f1.db, 'UPDATE knowledge_query_results SET queried_at=%s::timestamptz WHERE id=(SELECT query_result_id FROM knowledge_graph_searches WHERE id=%s)', (value, search_id))
header_status, header = client.get(f'{SEARCHES}/{search_id}')
page_status, page = client.get(f'{SEARCHES}/{search_id}/pages')
# value = infinity, -infinity, or 10000-01-01 00:00:00+00
# observed: header_status=200, header.data.status=ok; page_status=503, error.code=unavailable
```

The exploratory large-producer assertion in the same external file is **not a finding**: it returned 200/ok and did not establish the hypothesized server budget refusal; the repro command deselects it. All external probe failures are intentional expected-behavior assertions against the observed residual, not failures of committed regression tests.

Literal HTTP reproduction output (verify-stored-route.log):
```text
QUERY_TIME_ROUTE infinity GR1 200 ok PR 503 unavailable
QUERY_TIME_ROUTE -infinity GR1 200 ok PR 503 unavailable
QUERY_TIME_ROUTE 10000-01-01 00:00:00+00 GR1 200 ok PR 503 unavailable
3 failed, 4 deselected, 1 warning in 4.02s
```
The three failures are the probe's assertions of the required 200/unreadable result; committed regression tests did not fail.


## C6 — endpoint-ineligible relationships consume the held-ID cap

Lens: L3. Tag: composition-order. Proposed severity: MINOR. PRE-EXISTING: no.
Baseline check: git show 6ae04fc7:src/smi_review/static/client/graph-state.mjs reports the path is absent.

- Class: `composition-order`.
- Severity: **MINOR**. The small endpoint-loss sequence uses the committed model world's ordinary user path. The stress demonstration below uses synthetic PR fixtures; no PostgreSQL producer run establishes that exact 2,000-edge fixture, so the demonstrated user-facing cap failure is conservatively synthetic-only and MINOR.
- Location: `src/smi_review/static/client/graph-state.mjs:320`; related instances at `:104` and `:260`.
- Expected: S18 contract Definitions, Client bounds: “A held relationship ID is a relationship ID in a membership whose two endpoint IDs are held.” AC5 R12 further requires “a relationship with an endpoint that is not held is not held.” Consequently those relationships must not consume the 2,000 held-relationship budget when another page is admitted.
- Actual: `removeIds` removes entity references without removing incident relationship references unless their IDs are separately listed. `visible().held.relationships` includes every relationship reference, and `admit` counts every such reference before checking the incoming page's endpoints. After the unavailable root branch collapses, a relationship whose endpoint has no remaining held reference still consumes the cap. At the cap, a new page between held entities loses all its edges, gets `bound: true`, and loses Load more although none of the old relationships qualifies as held.
- Input classification: real event sequence for the small probe (`Expand A`, `Expand m`, a real owner-shaped `root_unavailable`, `Collapse m`); synthetic page fixtures for the cap-sized extension. The root-unavailable wire shape is also emitted by `src/smi_knowledge/graph/pages.py:495-502`: it lists only the unavailable root and no relationship IDs. The first-page failure may therefore remove an endpoint without identifying sibling relationships.
- Decided-list distinction: this is not a re-report of accepted C2. C2 bars additions from older responses. These probes deliver no stale addition: they show already-held, endpoint-ineligible relationship IDs consuming the R12 budget, followed by a newly sent valid page being cut. This is new evidence about budget composition.
- Baseline: not pre-existing; the baseline has no `graph-state.mjs`.

Reproduction 1 (small, real model event path):

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L3-small.mjs
```

Literal output:

```text
{"removedEntityHeld":false,"danglingRelationshipHeld":true,"danglingRelationshipVisible":false}
```

The probe uses the committed `Session` and `serve` helpers, not an injected reducer state.

Reproduction 2 (synthetic stress extension, each supplied branch page at the admitted 50-relationship bound; five branches, eight pages each):

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L3-held.mjs
```

Literal output:

```text
after removal {"heldEntities":7,"visibleEdges":0,"heldEdges":2000,"removedEntityHeld":false}
new branch {"visibleEdges":0,"newEdgeVisible":false,"bound":true,"loadMore":false}
```

All instances found: `visible` returns the unfiltered relationship membership set at line 104; `admit` uses the same unfiltered set at line 320, affecting both ordinary `applyPage` admission and replay admission through `replaceWithReplay`. The endpoint-loss precursor is shared `removeIds` at lines 260-269, reached by applied `restart_required`, applied `root_unavailable`, and late superseded `restart_required`. A subsequent collapse can end the unavailable root's final entity reference without reconciling those sibling relationships. One endpoint-aware held-set computation would cover these instances.
