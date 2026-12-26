# S27 decided points, known limits and expected checks (do not re-report)

Ticket base `4e1fd3027f19a5752535dc59ecb6999ec661068b` (S30 signed-off head; the S27 branch holds S21, S26 and S30 and no S22 or S23 code). Code head to review: the pinned SHA of the routing note (`b489f000`; product code equals `f8e53694`; later commits change only .scratch).

## Decisions (they bind; text in S27-constraints.md)
S27-Q0 to Q16 (Answerer decisions on the plan questions), D6 (fold the S11 known issues R2-C1 and R2-C3 into AC15 and AC16), the S27-G lines of the decided gaps, S27-D1 (T14 to T16 edits allowed), S27-D2 (support of an unfinished earlier task is counted in `avoidance.unavailable`, not reused; the detail step continues), S27-D3 (a legacy broad step is imported `completed` only when its broad input is complete), S27-D4 (CODE_WORDS gets `recorded` and `registered`), S27-D5 (a run limit gives `partial_update` with the limit code; the first run issue code is the failure code; E54 number 101 dropped), S27-D6 (docs/tasks.md names `[--limit N]`; legacy step `decision` derives from its state).

## Known limits and not findings
- The contract counts 107, 211, 422 and 472 are for a tree with S22 to S24. This tree has S21, S26 and S30 only, so the tests have 101, 209, 418 and 468 (table and digest counts). The sums are set when the branches are merged: do not report them.
- Full Python runs of the Implementor (Python 3.14.9) at two heads: 9005 passed/9 failed/6 errors and 8969 passed/9 failed/44 errors. Seven failures are the known 3.14-only tests (tests/test_graph_pages.py x2, tests/test_task_status.py x4, tests/test_role_worktrees_round3.py x1). The others are lost database connections (port 6543; reruns alone pass). `tests/test_discovery_rows.py::test_e12_e19` is intermittent and also failed in a record before S27 (base abd984c6): not a finding unless the new code causes it.
- The recorder stops at the approval guard before sign-off (expected 115 diagnostics: 56 ASSERTION_CHANGE, 47 TEST_CHANGE, 1 PARAMETER_CHANGE at tests/test_task_status.py:602, 11 PROTECTED_CHANGE). Do not report the guard result.
- Existing tests edited under S27-Q0 and S27-D1 (T1 to T16) and the two lines of S27-D4 are approved at sign-off; review each edited line against its base line for a weaker assertion.
- Hidden holdout tests passed after gate fix 1 (Node 65 of 65, Python 564 of 564). Do not look for them.
- No live provider call exists in the tests (simulated external I/O only).

## Open items kept for the correction round
none yet.
