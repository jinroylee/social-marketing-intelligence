# S24 decided points, known limits and expected checks (do not re-report)

Ticket base and recorder base `b552ca933045fb33e94901b95754d109acc3104d` (integration head I1: S19 to S23, S26, S27, S30 and S22 in one tree). Review head `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a` (code head `b34af4d7`). Python 3.13.9.

## Decisions (they bind; text in S24-constraints.md)
S24-Q0 to Q15, the S24-G lines, S24-D1 (composed pilot gives no model route), D2 (entries T14 to T17), D3 (count and pin lines read from the real base: 107 tables, 17 M1 routes, 55 reasons), D4 (T18, T19: the MR1 `methods` pins gain `semantic_shift`), D5 (T20: the topic panel list; no definition shows only the configuration text; the two one-line map additions in investigation.mjs and monitoring-history-view.mjs are additive), D6 (T21, T22: the semantic/AGENTS.md pin and the development.md insertion), D7 (three owner codes without wire answer need no catalog text).

## Known limits and not findings
- Four tests fail at the base on Python 3.13.9 and are not S24: tests/test_source_selection_gatefix2.py gf7 depth10000 (3 ids) and tests/test_source_selection_tasks.py r33 depth10000 (`AttributeError` at src/smi_tasks/plans/__init__.py:230). S24 changes no file there.
- The recorder stops at the approval guard before sign-off (expected at b34af4d7: 90 diagnostics: 53 TEST_CHANGE, 29 ASSERTION_CHANGE, 8 PROTECTED_CHANGE (7 AGENTS.md and the new shift/CLAUDE.md link)). Do not report them.
- Existing tests edited under S24-Q0 and D1 to D6 (25 files; entries T1 to T22) are approved at sign-off; review each edited line against its base line for a weaker assertion.
- Full Python run of the Implementor at abee71cc: 5 failed, 10651 passed (4 base failures above and one route-count pin fixed in b34af4d7). Node 1046/1046.
- Hidden holdout tests passed after the gate (Python 800 passed, 1 skipped (E86 needs record files); Node 159/159). Do not look for them. All 80 Python and 73 Node first-run failures were holdout defects except one contract gap (D7).
- No live provider call exists in the tests; the model transport is simulated.
- `readAddress` of monitoring.mjs gives the not-found view for an unknown alert or assessment kind (E153); the E62 test does not race two answers (the client freshness layer sends one request per key at a time).

## Open items kept for the correction round
none yet.
