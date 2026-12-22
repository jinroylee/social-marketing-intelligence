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
