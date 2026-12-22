# S18-R2-L3-1 — endpoint-ineligible relationships consume the held-ID cap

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

Other probes/checks completed:

- Compared `KnowledgeGraph.search` and its callers, shared `mountWorkspace`, `entry.mjs`, `graph_routes.py`, `app.py`, assets and docs against `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>` / the full specified product diff. No additional regression candidate.
- Searched tracked docs/planning/module instructions for S18, old graph-route claims, future/planned language, and graph bounds/defaults. The traceability planning-snapshot qualification is explicit; no additional stale-prose candidate.
- `node --test --test-name-pattern '^C[1234678] ' tests/client/graph-state.test.mjs tests/client/graph.test.mjs tests/client/graph-display.test.mjs`: 18 passed, 0 failed, 0 cancelled. An earlier unanchored name pattern also matched AC15 and was interrupted; it is not failure evidence.
- Read the staged check record and full-suite outcome: 7,026 passed. No DB commands and no full-suite rerun.
- `git status --short` produced no output; source stayed unchanged.
