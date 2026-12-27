DONE
S23-r1corr (implementor2). Head 85040188 (branch integration/pilot-roadmap-b; code head 7afe7c44; contract head 388f7067). Not pushed; coord not merged. Tree clean.
Report: .scratch/pilot-roadmap/implementor/S23-r1corr-report.md. Neutral summary: .scratch/pilot-roadmap/reviews/S23-r1corr-summary.md.

Findings (failing-test commit, then fix commit):
- C1: f0b15e01 / f73e9d7c. window_limitations adds metric_value_missing under withhold whatever other limitation applies (both guard triggers: unknown time and lost body; both windows; both versions). The sample-minimum guard stays. 1 instance (the one guard); callers evaluate and points covered. Test test_e28_a_missing_value_is_listed_beside_an_unknown_time: 8 failed before, 8 passed after.
- C2: 88ad9127 / 7f4b9e48. EngagementAlerts._read withholds the comparison when the stored name, significance or uncertainty is not the AC4 value; outcome, limitations, current_support stay. 1 gate covers MR8, MR7, newest, points, read_alert and notifications. docs/monitoring.md:437 gets one sentence. Test test_e64_an_unreadable_method_field_withholds_the_comparison: 18 failed before, 18 passed after.
- C3: 4d041b0b / 9abc5aed. notifications reads with marked_cursor and gives UNREADABLE for a created_at that Python cannot hold; /inbox stays 200. 1 instance; the other plain-cursor reads of the owner read no stored time. Test test_ac7_a_damaged_alert_time_keeps_the_inbox: 4 failed (psycopg.DataError) before, 4 passed after.
- C4: edb3ae45 / 002655f9. LocalRuntime._engagement starts no assess after the deadline and reads the remaining pages to count unassessed pairs as waiting. Instance 2, _volume (runtime.py:478-479), is pre-existing at 03400ef7 and unchanged (S23 AC8); not changed. Test test_ac8_a_deadline_at_a_page_boundary_counts_the_unread_pair: page-boundary failed (0, 0, 'healthy') before, 2 passed after.
- D11: a86fb09a / 7afe7c44 / 388f7067. MR8 engagement_ratio reader admits 0 to 2×10^15; value and median_age_seconds keep 0 to 10^15. Real-producer test test_d11_the_maximum_ratio_reads_in_mr8 (baseline [0,1], detection [10^15,10^15], minimum 2): ratio 2000000000000000; failed before, passed after. Contract edits: AC9 ratio line, AC10 null-point bound and the live_page_sample young-age rule (PG3), AC11, E125 b/c and E127 minimum_sample_posts 2 with the counterpart window and the E11/E88 control (PG2). PG4 to PG6 backlog, no change.

Existing tests: none changed (the 4 changed test files are new in S23).
Files modified (10): .scratch/pilot-roadmap/contracts/S23-contract.md, docs/monitoring.md, src/smi_monitoring/engagement/method.py, src/smi_monitoring/engagement/store.py, src/smi_review/monitoring_reads.py, src/smi_runtime/runtime.py, tests/test_s23_app_routes.py, tests/test_s23_engagement_runtime.py, tests/test_s23_engagement_statistic.py, tests/test_s23_m1_routes.py (+ report and summary).

Checks (all DB commands through dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB):
- tests/test_s23_*.py (10 files): 464 passed, 0 failed, 0 errors.
- task tests (test_tasks.py, test_task_*.py, test_source_selection_tasks.py): 468 passed.
- runtime, S20 monitoring reads and docs tests (test_runtime_*.py, test_s20_monitoring_*.py, test_s19_regression_docs, test_s20/s21/s22_docs, test_graph_docs): 766 passed.
- tests/test_s27_*.py: none on this branch (no S27 code here).
- ruff and mypy on the 8 changed Python files: passed, no issues.
- tools/check_docs.py: passed.
- node tools/check_client.mjs: passed (4447 keys). No client file or catalog changed; Node suite not required.
- Recorder check_record.py --base 4daf748f --label S23-r1corr at 388f7067: record 388f7067a9e0-1798315541871548000-2db3ea36b6a74ae18d26a966c059cee6.json, valid true, source_unchanged true, CHECK_FAILED exit 1 at the guard; 49 TEST_CHANGE, 25 ASSERTION_CHANGE, 8 PROTECTED_CHANGE; the 82 lines are identical to the gf1 record (S23 entries only).
Full pytest suite not run (the ticket excludes it).
