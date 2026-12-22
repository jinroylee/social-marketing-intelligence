# C1 — Ordinary page reads bypass their governed display deadlines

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
