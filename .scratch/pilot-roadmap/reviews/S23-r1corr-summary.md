# S23 correction round 1: summary

Head `388f7067` (code head `7afe7c44`), base `7d12af4d`. Each item has a failing test commit, then a fix commit.

- C1: under the `withhold` policy, a post with no `like_count` now gives `metric_value_missing` also when another post of the window has an unknown time or no body. The sample-minimum rule does not change.
- C2: when the stored method `name`, `significance` or `uncertainty` is not the value that the owner writes, the engagement reads show no comparison. The outcome, the limitations and the support state stay. The notification has the support-lost sentence.
- C3: a stored engagement alert time that Python cannot hold shows the unreadable text in its notification. `/inbox` stays available.
- C4: when the time budget of a tick ends at a page boundary, the engagement step counts the unassessed pairs of the later pages as waiting. It starts no assessment after the budget. The volume step does not change.
- D11: MR8 reads an engagement ratio from 0 to 2×10^15. A new test uses real windows at this maximum. The contract has the edits of S23-D11 (AC9 ratio reader, AC10 point bound and young-age label, AC11, E125, E127).
- Docs: `docs/monitoring.md` has one more sentence about the unreadable method fields.
- No existing test changed.
- Checks: 464 S23 tests, 468 task tests and 766 runtime, read and docs tests passed. Ruff, mypy, check_docs and the client catalog check passed. The recorder stops at the guard with the same 82 S23 diagnostics as before.
