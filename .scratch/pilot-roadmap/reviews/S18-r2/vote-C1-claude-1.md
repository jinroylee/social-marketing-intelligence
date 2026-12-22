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
