# S23 decided points, known limits and expected checks (do not re-report)

Ticket base `03400ef7e483d04f492b765ee41441cfb0e66faf`; recorder base `4daf748fb05e375a93d1c20d00dddacedb2e85ce` (the signed-off S22 head). The S23 branch (second writer) holds S22 (signed off) and S23; it holds no S27 or S30 code. Code to review: the pinned SHA `7d12af4d838cee81545fb285be1fec9cc9b26167` (product code equals gate-fix head `46a1b675`; later commits change only .scratch).

## Decisions (they bind; text in S23-constraints.md)
S23-Q0 to Q12 (Answerer decisions on the plan questions and gaps), the S23-G lines (S23-G24b: one failed engagement item gives component state `healthy` with `failed` 1 and reason `runtime_item_failed`), S23-D6 (mutation count: the mutations installed at the implement head plus E-M1..E-M5), S23-D7 (count pins: table count 98 to 101, M1 route count 15 to 16, /monitoring/ pattern 22 to 23, M1_REASONS, runtime component list, live-page package set), S23-D8 (MR1 `methods.engagement` literal in tests/test_s20_monitoring_reads.py; `self.engagement = None` in tests/s20_support.py; route set in tests/test_decisions_commands.py), S23-D9 (ADR 0019 digest, MONITORING_HEADINGS, development.md pin compare, method_version count), S23-D10 (an incomplete live window with no retrieval time gives `collection_incomplete` and `measurement_time_unknown`; the exclusion sentence in docs/monitoring.md names its method; traceability state cells name S23).

## Known limits and not findings
- Full Python runs of the Implementor (Python 3.13.9): run 1 at b3c9e667: 9204 passed, 7 failed, 67 errors; run 2 at ad94f8d5: 8310 passed, 8 failed, 969 errors. Almost all errors are `psycopg.OperationalError` lost database connections (port 6543; reruns alone pass in 38 files). `tests/test_decisions_regeneration.py::test_b3_r15` is flaky under load and also fails at the base. Not findings.
- The recorder stops at the approval guard before sign-off (expected 82 diagnostics at ad94f8d5: 49 TEST_CHANGE, 25 ASSERTION_CHANGE, 8 PROTECTED_CHANGE (the AGENTS.md/CLAUDE.md paths)). Do not report the guard result.
- Existing tests edited under S23-Q0 and S23-D7 to D9 (26 files; the report lists every edit with lines) are approved at sign-off; review each edited line against its base line for a weaker assertion.
- Hidden holdout tests passed after gate fix 1 (Python 682, Node pending at the time of writing). Do not look for them.
- No live provider call exists in the tests.
- One run of the writer used a pytest batch without the database wrapper (default test database; each test uses its own random schema): noted, not a finding.

## Open items kept for the correction round
none yet.
