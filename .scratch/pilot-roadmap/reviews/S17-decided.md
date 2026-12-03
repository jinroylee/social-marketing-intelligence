# S17 decided points (do not re-report unless you bring new evidence; say what)

Binding decisions: see S17-constraints.md (S17-L, Q1-Q7, G01, G02, G04, G05, G07, G08, G08b, E12, E16 and the lines that follow).

## Known limits (recorded; no fix in S17)
- KL1: a seed continuation by another actor or another `include_synthetic` value gives `invalid_graph_cursor` when a new seed ordinal must be pinned. The S07 continuation token binds the actor, kind, purpose, `include_synthetic` and the context digest. An ordinal that is already pinned works for all actors. (S17-E12 follow-up.)
- KL2: the E46 fixture seed entity has 4,041 bytes, not the 4,000 bytes that the row estimates. The test asserts `2500 <= size <= 4096` and `size * 2 > 4096`.
- KL3: the byte rule is per item in traversal order. A new endpoint node comes before its relationship (S17-E12).
- KL4: the traceability files stay as a planning snapshot (row E21).
- KL5: a seed-page restart uses the `page_issued` value of the issuing ordinal.
- KL6: a stored JSON tamper of the catalog association values has no row and is not on the G08 list.
- KL7: on the `restart_required` path, `seen` and `seen_edges` of a stored branch state have only the static bounds. The length of the seed `issued` list has only the static bounds. An ID in `issued` that is not a current match never reaches a result.
- KL8: the holdout tests and the gate-fix tests take about 265 s for the rows with more than 10,000 interpretation IDs.

## Gate fix 1 outcomes (already corrected; do not re-report a finding marked FIXED)
- GF1: every count, depth, position and list of a stored branch or seed `state` has an upper bound (see the "State bounds" paragraph of `docs/knowledge.md`); a value above it gives `invalid_graph_cursor`.
- GF2: `src/smi_review/api/AGENTS.md` names the three new codes, `graph_search_not_found` and `stored_state_unreadable`.
- GF3: the graph section of `docs/local-review.md` names the page manifest tables and the 900-second cursor life.
- GF4: contract row E33 was amended (the root is not an item).

## Expected guard result
- The check records stop at the guard stage with exactly 2 diagnostics: PROTECTED_CHANGE for `src/smi_knowledge/graph/AGENTS.md` and `src/smi_review/api/AGENTS.md`. They need the owner's sign-off at close. They are not findings. There is no TEST_CHANGE (no existing test changed). Any other guard diagnostic is a finding.

## Run notes
- Full serial run at the code head 50e5062: 5656 passed, 0 failed. Before gate fix 1, at 85b7c23: 5620 passed, 0 failed.
- Independent acceptance tests (314 cases) pass at the coord head after gate fix 1. You do not see them. Do not look for them.
