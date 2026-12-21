# C7 — not_found same-read errors offer Reload instead of Retry

Baseline check: graph-state.mjs is absent at the baseline. Baseline PR emits not_found/same-read, but the new graph reducer introduces the exception.

Decided-list check: G16 explicitly binds controls to retry kind. No decided not_found exception exists.

### Evidence S18-R1-L3-3

- Class: behaviour-change
- Location: `src/smi_review/static/client/graph-state.mjs:325`.
- Expected: AC5 R8: "The control is `retry` when the retry kind is `same-read`, and `reload` for each other retry kind (S18-G16)." The installed PR mapping (`graph_routes.py:100`) and new GR1 mapping (`:203`) both emit `not_found` with `same-read` for an unknown/foreign search.
- Actual: `errorRetry` adds an undocumented exception for `not_found` and offers Reload. The real reachable unknown-search deep link therefore lacks the specified Retry control. Both operations happen to reread the header, so this is a minor recovery-contract mismatch rather than a data-loss claim.
- All instances found: GR1 missing-search failure and PR missing-search failure, both through `errorRetry`. `tests/client/graph-state.test.mjs:120` explicitly expects the undocumented exception and therefore cannot detect it.
- Reproduction: the same probe sends the exact real GR1 `not_found`/`same-read` envelope to a pending header token; no fabricated state or synthetic-only producer value.

Literal relevant output:

```text
not_found same-read {"retry":false,"reload":true}
```
