# S15 r1b check record (Implementor)

Goal: record the product checks at the review head, with no change to any file.

- HEAD: `f58455d6be925fefa431f851806e0da227660be1`, after the fast-forward of `420442a0` to `coord/pilot-roadmap`. `git diff --stat 0c57794b HEAD -- . ':!.scratch'` is empty, so the product tree is the gate-fix head.
- Command: `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 0c17ac1c4cef7995c941dc4943cdbb42b757868c --label S15-r1b`.
- Run ID: `implementor-20261215163255-41743`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/f58455d6be92-1797319979279357000-a5de153bb5ce49a3ab81c415394a5fcc.json`. The record says `valid` true, and its `sha` is the HEAD above.
- Exit code: 1 (`CHECK_FAILED`), at the guard. Stages `node` and `python`: `not_run`.

## Diagnostics by rule

| Rule | Count |
| --- | --- |
| `ASSERTION_CHANGE` | 26 |
| `TEST_CHANGE` | 13 |
| `PROTECTED_CHANGE` | 0 |
| Other | 0 |

There are 39 diagnostics in total. The list is line-for-line identical to the S15-r1 record at `56e7e748`. All of them are on the existing-test lines of the contract Risk flags (S15-Q10). The S15-r1 report lists these lines.

| File | Lines (rule) |
| --- | --- |
| `tests/test_assistant.py` | 176 ASSERTION_CHANGE, 179 ASSERTION_CHANGE, 180 ASSERTION_CHANGE, 181 ASSERTION_CHANGE, 182 ASSERTION_CHANGE, 185 ASSERTION_CHANGE, 188 ASSERTION_CHANGE, 189 ASSERTION_CHANGE |
| `tests/test_assistant_enrichment.py` | 65 TEST_CHANGE, 75 ASSERTION_CHANGE, 107 ASSERTION_CHANGE, 111 ASSERTION_CHANGE, 114 ASSERTION_CHANGE |
| `tests/test_decisions_commands.py` | 403 TEST_CHANGE, 410 ASSERTION_CHANGE, 411 ASSERTION_CHANGE |
| `tests/test_decisions_docs.py` | 140 TEST_CHANGE, 145 ASSERTION_CHANGE |
| `tests/test_decisions_retirement.py` | 85 TEST_CHANGE |
| `tests/test_graph_pages.py` | 1261 TEST_CHANGE, 1265 ASSERTION_CHANGE, 1822 TEST_CHANGE, 1833 ASSERTION_CHANGE |
| `tests/test_operator_commands.py` | 362 TEST_CHANGE, 382 TEST_CHANGE, 419 ASSERTION_CHANGE, 421 ASSERTION_CHANGE |
| `tests/test_pilot_configuration.py` | 129 TEST_CHANGE, 142 TEST_CHANGE, 170 ASSERTION_CHANGE, 172 ASSERTION_CHANGE |
| `tests/test_pilot_retrieval.py` | 271 TEST_CHANGE, 302 ASSERTION_CHANGE, 304 ASSERTION_CHANGE, 305 ASSERTION_CHANGE |
| `tests/test_review.py` | 272 TEST_CHANGE |
| `tests/test_task_reads_http.py` | 475 TEST_CHANGE, 485 ASSERTION_CHANGE, 486 ASSERTION_CHANGE |
