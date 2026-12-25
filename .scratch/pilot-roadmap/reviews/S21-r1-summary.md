# S21 round 1 summary

Base `747f505bb0b7d0706a203d44afdca66a5838e9c7`. Implementation head `5e7433cff68f67851f55b25515b1a969a793ce82` on integration/pilot-roadmap. The range also has commits of S26 and S30 from `coord/pilot-roadmap`; this summary covers S21 only.

## Files

Product code:
- `src/smi_monitoring/history/` (new): `store.py`, `intervals.py`, `codes.py`, `__init__.py`, `AGENTS.md`, `CLAUDE.md`.
- `src/smi_monitoring/recent/snapshot.py`: `window_spans` and `history_frontier`.
- `src/smi_monitoring/polling/schema.sql`, `store.py`: the nullable column `disabled_at` and the read `schedule`.
- `src/smi_monitoring/alerts/store.py`, `semantic/store.py`: `newest_for_windows`.
- `src/smi_review/history_reads.py` (new), `app.py`, `http.py`, `monitoring_reads.py`.
- `src/smi_review/static/client/`: new `monitoring-history.mjs`, `monitoring-history-view.mjs`, `monitoring-history-display.mjs`; changed `monitoring.mjs`, `catalogs.mjs`; `static/review.css`.

Documentation:
- `docs/`: `monitoring.md`, `local-review.md`, `architecture.md`, `data-model.md`, `roadmap.md`, `user-guide.md`, `client-review-checklist.md`.
- Seven existing `AGENTS.md` files (protected) and one new `AGENTS.md`/`CLAUDE.md` pair.

Tests:
- New: `tests/test_s21_*.py` (7 files), `tests/s21_support.py`, `tests/client/monitoring-history*.mjs` (5 files).
- Changed: `tests/test_decisions_commands.py`, `tests/test_graph_screen.py`, `tests/test_s19_regression_docs.py`, `tests/test_s20_monitoring_limits.py`, `tests/test_task_reads_http.py`, `tests/client/monitoring-harness.mjs`, `tests/client/monitoring.test.mjs`.

One column is added. No table, configuration key, CLI command or dependency is added. The count of installed tables is 98.

## Behaviour

- **Read.** MR10 (`GET /api/v1/monitoring/topics/{topic_key}/history`) returns one page of intervals of a topic with one metric, newest first. Query keys: `metric`, `from`, `to`, `cursor`, `limit` (1 to 50, default 12). The answer is governed.
- **Intervals.** A row is a window, an attempt with no window, a run of due ends or a gap. Each row has a status, and a reason when it is not collected.
- **Unreadable windows.** A window is unreadable when its documents, its source policy or the settings of its pinned revision cannot be read. Lost support has priority.
- **Metrics.** `posts` and `controversy_inputs` have a method. `matched_age_likes` and `coded_negative_share` are declared with no method. `MonitoringHistory.register` adds a series at composition time.
- **Cursor.** A cursor is refused after a change of its scope, or of a policy or a capture body of the windows that it still has to show.
- **Stop time.** Each form of `deactivate` writes `disabled_at` one time. Stops before this change have null.
- **Long targets.** A `from` value that makes the target longer than 8,192 bytes gives 400 `invalid_request` with no key `reason`. Each other bad time gives 400 with reason null.
- **Panel.** The M1 topic view has the panel `stream` after the attempts: metric and page size, an SVG chart, a legend, page buttons, a summary with ten items and a table. Texts are in English and Korean, and times are in UTC.
- **Selection.** A point or a table row sets `?window=`. The inspector shows the evidence.
- **Lease.** The chart, the summary and the table use one freshness entry, and they are removed together when it ends.

## Tests

- Rows with a test: 171 of 172 by name. ACs with a test: 17 of 17.
- Full managed pytest at the implementation head: 8,108 passed, 7 failed, exit 1, 7,226 s (run `implementor-20261225101813-82046`). The 7 failures are the known Python 3.14 failures. No server connection was lost.
- Node: 762 tests: 762 passed, 0 failed, 0 cancelled, 0 skipped, exit 0, 2,409 s, at the final code head.
- Recorder `S21-r1b`: exit 1 at the guard. S21 findings: 9 PROTECTED_CHANGE, 11 TEST_CHANGE, 10 ASSERTION_CHANGE. S26 findings from the merge: 4 TEST_CHANGE, 2 ASSERTION_CHANGE.
