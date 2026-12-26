# S23 correction round 1 (S23-r1corr): Implementor report

Goal: fix the accepted findings C1 to C4 of reviews/S23-r1 at their root cause, and do decision S23-D11, with no other change in behaviour.

Start: head `7d12af4d`, clean tree, branch `integration/pilot-roadmap-b`. I did not merge coord. Code head: `7afe7c44`. Contract head: `388f7067`.

Each finding has a failing-test commit first, then the fix commit. Each failing test failed before its fix for the reason that the candidate gives, and passes after the fix.

## C1 (MAJOR): a known missing value is hidden by an unknown time or a lost body

Commits: `f0b15e01` (failing test), `f73e9d7c` (fix).

Class: every place where an unrelated unknown-time capture or lost body suppresses a required limitation.

Instances found:

1. `src/smi_monitoring/engagement/method.py` `window_limitations`: one guard with two triggers (`measurement_time_unknown` and `source_support_unavailable`) put the `metric_value_missing` rule under it. Fixed: the `withhold` rule is now outside the guard. It applies to both windows and both versions, through all three callers of `window_result`: `evaluate` (assess and each read) and `EngagementAlerts.points` (history).
2. In the same guard, `engagement_sample_below_minimum` stays under the guard, as the correction instruction says (E37 and E39 need it). The contract does not decide a window with some unknown times and a known sample below the minimum, so I did not change that case.

Sibling checks:

- `evaluate` has no other guard. It joins the limitations of the pair and of each window.
- `EngagementAlerts._read` shows only `source_support_unavailable` when support is lost (S23-G20). That is decided behaviour and has no change. The stored list keeps `metric_value_missing`, because the read joins the stored list and the computed codes.
- `points` gives a null value for any window limitation, so an added code does not change a point.
- `docs/monitoring.md` and contract AC3 already state the rule ("the policy is `withhold`, and `missing` is more than 0"), so they need no change. Only the code comment changed.

Test: `tests/test_s23_engagement_statistic.py::test_e28_a_missing_value_is_listed_beside_an_unknown_time`, 8 cases (V1 and LIVE_PAGE × detection and baseline × an unknown time or a lost body). The input comes from `RecentMonitoring.poll`. The test removes the body as the retention rule does. Expected: `['measurement_time_unknown', 'metric_value_missing']` and `['metric_value_missing', 'source_support_unavailable']`. Before the fix: 8 failed. After: 8 passed.

## C2 (MINOR): an unreadable method name, significance or uncertainty leaves the comparison

Commits: `88ad9127` (failing test), `7f4b9e48` (fix).

Class: an unreadable method name, significance or uncertainty makes the comparison unreadable.

Instances found:

1. `src/smi_monitoring/engagement/store.py` `EngagementAlerts._read` checked only the version and the definition. Fixed: the new `_fixed_fields_readable` checks that `name`, `significance` and `uncertainty` equal `METHOD_NAME`, `SIGNIFICANCE` and `UNCERTAINTY`. If one does not, the read does not evaluate again, and `comparison` is null, as for an unreadable definition (E65). The stored outcome, the limitations and `current_support` stay.
2. All readers of the engagement owner go through `_read`: MR8, MR7 `page`, `newest_for_windows`, `points` (the comparison of a point), `read_alert` and `notifications`. Thus the one gate fixes all of them.

Sibling checks:

- `stored_definition` did not change. `smi_review/monitoring_reads.py` calls it with only `{'definition': ...}`, and `_newest` uses it for the S23-G21 rule, which compares only the definition.
- `message` reads `stored_version` only. It gives the support-lost sentence when the comparison is null, so the notification follows.
- The MR8 readers, the volume and controversy reads and the code lists did not change (AC15).
- `docs/monitoring.md:437` gets one sentence: a stored method document, definition, `name`, `significance` or `uncertainty` that is not the value that the owner writes also gives a null comparison.

Test: `tests/test_s23_m1_routes.py::test_e64_an_unreadable_method_field_withholds_the_comparison`, 18 cases (3 fields × `false`, `null`, `[]`, `{}`, `"unknown-code"`, field removed). Expected for each: MR8 200; the unreadable marker in that field only; comparison null; outcome `significant_change`; `current_support` `available`; limitations `[]`; evidence `counts_unavailable`; the notification has the support-lost sentence. Control in the same test: before the damage, baseline 3 and detection 15. Before the fix: 18 failed. After: 18 passed.

## C3 (MINOR): a damaged alert time raises in notifications and /inbox gives 503

Commits: `4d041b0b` (failing test), `9abc5aed` (fix).

Class: a malformed stored time read with the ordinary cursor raises `psycopg.DataError` before the read boundary.

Instances found:

1. `src/smi_monitoring/engagement/store.py` `EngagementAlerts.notifications`: `l.created_at` was read with `connection.execute`. Fixed: the read uses `marked_cursor`, and `as_text(iso(...))` gives `UNREADABLE` for a time that Python cannot hold. The order (`created_at` descending, then ID), the limit of 100, the time source and the empty result with no table stay.

Sibling checks (every plain-cursor read in the engagement owner):

- `_installed`, `_count`, the saved request read (`request_digest`, `assessment_id`), the saved pair read (`id`), `requested` (`request_id`) and `alert_assessment` (`id`) read no stored time.
- `_read`, `_newest` and `page` already use `marked_cursor`. The validator showed that the same four damaged values in `recorded_at` give MR8 and paged MR7 with their cursors.
- `inbox_views.py` and the volume and semantic owners did not change.

Test: `tests/test_s23_app_routes.py::test_ac7_a_damaged_alert_time_keeps_the_inbox`, 4 cases (`10000-01-01T00:00:00Z`, `0001-01-01T00:00:00+05:00`, `9999-12-31T23:59:59-05:00`, `infinity`). Expected: one notification equal to the control entry except `created_at` = `smi_ingestion.stored_json.UNREADABLE`; `/inbox` 200 with one "X engagement alert" entry and its link. Control in the same test: the undamaged time is ISO text with a time zone. Before the fix: 4 failed with `psycopg.DataError`. After: 4 passed.

## C4 (MINOR): a deadline at a page boundary hides an unread pair

Commits: `edb3ae45` (failing test), `002655f9` (fix).

Class: a deadline at a page boundary reports `waiting` 0 although a later page holds unassessed work.

Instances found:

1. `src/smi_runtime/runtime.py` `LocalRuntime._engagement`: the walk returned when the deadline passed at the end of a page. Fixed: after the deadline no `assess` starts, and the walk reads the remaining pages (`collected_windows`, `read_topic`, `requested`) and adds each unassessed pair to `waiting`. This also applies to a deadline in the middle of a page: the pairs on the later pages now count too.
2. `LocalRuntime._volume` (`runtime.py:478-479`) has the same return. It exists at the ticket base `03400ef7` and is unchanged by S23. S23 AC8 says "The volume step does not change", so I did not change it. The coordinator can record it separately.

Sibling checks: the `tasks` step (`runtime.py:339`, `:364`) and the `polling` step (`runtime.py:429`) loop on a deadline condition and do not walk pages of collected windows; `schedule` has no deadline loop. `CALL_RULES`, the reason codes, `VOLUME_PAGE` and `RecentPolling.collected_windows` did not change. `docs/user-guide.md:127` ("Nothing new starts after `max_seconds`") stays true.

Test: `tests/test_s23_engagement_runtime.py::test_ac8_a_deadline_at_a_page_boundary_counts_the_unread_pair`, 2 cases. `page-boundary`: `VOLUME_PAGE` 2, three collected windows 60 minutes apart, the pair (window 2, window 1) assessed under its runtime request ID, the injected monotonic clock passes the deadline during the first `engagement.requested`. Expected: `attempted` 0, `waiting` 1, state `waiting`, no new row; the next tick gives `attempted` 1 and the assessment of window 3. `one-page-control`: all three windows on one page, the same deadline, the same expectations. Before the fix: `page-boundary` failed with `(0, 0, 'healthy')`, the control passed. After: 2 passed.

## D11: the MR8 ratio domain and the contract text edits

Commits: `a86fb09a` (failing test), `7afe7c44` (fix), `388f7067` (contract).

1. `src/smi_review/monitoring_reads.py`: the new reader `engagement_ratio` admits a finite number from 0 to 2×10^15. `ENGAGEMENT_COMPARISON['ratio']` is `_or_null(engagement_ratio)`. `amount` (`value`, `median_age_seconds`) keeps 0 to 10^15 and `difference` (`increase`) keeps any finite number.
2. Test `tests/test_s23_m1_routes.py::test_d11_the_maximum_ratio_reads_in_mr8`: real producer, baseline likes 0 and 1, detection likes 10^15 and 10^15, `minimum_sample_posts` 2. MR8 gives `significant_change`, baseline 0.5, detection 10^15 and the ratio `2000000000000000` (a JSON integer). The reader admits 2×10^15 and 2e15, and refuses 2×10^15+1, -1 and infinity. A `value` of 1.5e15 stays unreadable. Before the fix: failed (the ratio was the unreadable marker). After: passed.
3. Contract `contracts/S23-contract.md` (scratch):
   - AC9: the `ratio` reader reads 0 to 2×10^15, or null for a zero baseline (S23-D11). `value` and `median_age_seconds` keep 0 to 10^15.
   - AC10: `bound` is `exact` for a point with a value and null for a point with value null. A new line: a point has no age label of its own; the client tells a young-age point by the `sample_kind` `live_page_sample` of its interval (PG3). This is what `monitoring-history-view.mjs:22` does.
   - AC11: a young-age point is a point with a value whose interval `sample_kind` is `live_page_sample`.
   - E125 (b) and (c): `minimum_sample_posts` 2; the control at minimum 3 is E11 and E88 (PG2).
   - E127: `minimum_sample_posts` 2; the detection window (likes 4, 6) and its baseline window (likes 2, 3) are named; the control at minimum 3 is E11 and E88 (PG2).
   - The tests already used these values (`test_e125_ratio_boundary_with_minimum_increase_1`, `test_e127_*`, `test_e11_*`, `test_e88_*`), so no test changed.
4. PG4 to PG6 are backlog (S23-D11). No change.

## Existing tests

No existing test changed. The four changed test files are new in S23 (`git cat-file -e 4daf748f:<file>` fails for each): `tests/test_s23_engagement_statistic.py`, `tests/test_s23_m1_routes.py`, `tests/test_s23_app_routes.py`, `tests/test_s23_engagement_runtime.py`. Each change adds tests and one import line. No assertion was removed or made weaker.

## Files changed (`git diff --numstat 7d12af4d 388f7067`)

| File | + | − |
|---|---|---|
| `.scratch/pilot-roadmap/contracts/S23-contract.md` | 6 | 5 |
| `docs/monitoring.md` | 1 | 1 |
| `src/smi_monitoring/engagement/method.py` | 6 | 6 |
| `src/smi_monitoring/engagement/store.py` | 19 | 7 |
| `src/smi_review/monitoring_reads.py` | 7 | 2 |
| `src/smi_runtime/runtime.py` | 8 | 5 |
| `tests/test_s23_app_routes.py` | 22 | 1 |
| `tests/test_s23_engagement_runtime.py` | 32 | 0 |
| `tests/test_s23_engagement_statistic.py` | 27 | 1 |
| `tests/test_s23_m1_routes.py` | 43 | 0 |

## Checks (all at `388f7067` unless stated; each database command through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB`)

| Command | Result |
|---|---|
| `pytest tests/test_s23_*.py` (10 files, the four touched files included) | 464 passed, 0 failed, 0 errors (124 s) |
| `pytest tests/test_tasks.py tests/test_task_*.py tests/test_source_selection_tasks.py` (the task tests) | 468 passed (510 s) |
| `pytest tests/test_runtime_*.py tests/test_s20_monitoring_*.py tests/test_s19_regression_docs.py tests/test_s20_docs.py tests/test_s21_docs.py tests/test_s22_docs.py tests/test_graph_docs.py` (siblings of runtime.py, monitoring_reads.py and docs/monitoring.md) | 766 passed (227 s) |
| `tests/test_s27_*.py` | no such file on this branch (it holds no S27 code, S23-decided.md) |
| `ruff check` on the 8 changed Python files | passed |
| `mypy` on the 8 changed Python files | no issues |
| `tools/check_docs.py` | passed |
| `node tools/check_client.mjs` | passed, 4447 keys, 1691 references. No client file or catalog changed, so the Node suite is not required. |
| `check_record.py --base 4daf748fb05e375a93d1c20d00dddacedb2e85ce --label S23-r1corr` | record `388f7067a9e0-1798315541871548000-2db3ea36b6a74ae18d26a966c059cee6.json`: valid true, source_unchanged true, exit 1 at the guard. 49 TEST_CHANGE, 25 ASSERTION_CHANGE, 8 PROTECTED_CHANGE. The 82 diagnostic lines are identical to the gf1 record at `beada6f7` (S23 entries only; no new rule). |

The ticket does not run the full pytest suite.
