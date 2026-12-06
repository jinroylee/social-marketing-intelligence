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

## Gate fix 1 outcomes (already corrected; do not re-report a finding marked FIXED)
- GF1: every count, depth, position and list of a stored branch or seed `state` has an upper bound (see the "State bounds" paragraph of `docs/knowledge.md`); a value above it gives `invalid_graph_cursor`.
- GF2: `src/smi_review/api/AGENTS.md` names the three new codes, `graph_search_not_found` and `stored_state_unreadable`.
- GF3: the graph section of `docs/local-review.md` names the page manifest tables and the 900-second cursor life.
- GF4: contract row E33 was amended (the root is not an item).

## Expected guard result
- The check records stop at the guard stage with exactly 2 diagnostics: PROTECTED_CHANGE for `src/smi_knowledge/graph/AGENTS.md` and `src/smi_review/api/AGENTS.md`. They need the owner's sign-off at close. They are not findings. There is no TEST_CHANGE (no existing test changed). Any other guard diagnostic is a finding.

## Run notes
- Full serial run at the code head a3f8623 (after correction round 2): 5682 passed, 0 failed. At 29c0fa3 (after round 1): 5679 passed. At 50e5062 (before round 1): 5656 passed.

## Round 1 outcomes (corrected in round 1; verify them, do not re-report a finding that is FIXED)
- R1-C1: the contract order text and `docs/knowledge.md` state that the read of seed ordinal 0 comes before the scan-bound, cursor and branch-ID checks. The code did not change (Answerer decision S17-R1-C1).
- R1-C2: a `restart_required` page reports the same `bounds` limits as a normal page of its kind, with all counts 0 and all `reached` flags false (Answerer decision S17-R1-C2).
- R1-C3: a branch page reports `projection_members.actual` after the exact observation filter.
- R1-C4: a wrong-shaped stored query value (coverage, unknowns, query scope, member versions) gives `stored_state_unreadable`.
- R1-C5: `repeated_entity_ids` and the two `unavailable_ids` lists hold at most 2,000 IDs with a `list_truncation` count (Answerer decision S17-R1-C5).
- R1-C6: the data model states 92 installed tables with one dictionary row each; contract row E21 and its test say 92 (Answerer decision S17-R1-C6).
- The full text of each finding and its binding instruction is in S17-r1-accepted.md.

## Round 2 outcomes
- R2-C1: `omitted_oversize` on a seed page is capped. The ID lists of a page share one budget (`ID_BUDGET`) that is filled in a fixed order (Answerer decision S17-R2-C1). Verify it; do not re-report a finding that is FIXED.
- R2-C2 (KNOWN ISSUE, MINOR, not fixed): stored query values that only a SQL tamper can produce still get past the fail-closed page path in three ways: a nested `coverage` inspection count that is not a number, a wrong-typed known scope key (gives `invalid_graph_cursor`), and an unknown scope key that a seed page or a pinned replay accepts. Do not re-report these three instances unless you bring new evidence (say what). A new instance of another class is a finding.
- The full text of each finding is in S17-r2-accepted.md.
