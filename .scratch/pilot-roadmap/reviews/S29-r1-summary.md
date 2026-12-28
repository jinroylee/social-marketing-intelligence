# S29-r1 summary

Base `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`. Code head `e4d5d658d9b833933becad0cd500ff60390caa77`. Branch `integration/pilot-roadmap`. 26 commits; 164 files changed, 18310 insertions(+), 260 deletions(-).

## Modules

- New package `src/smi_notifications/`: `Notifications` (`migrate`, `sync`, `mark_read`, `configure_channel`, `reissue`, `purge`, `states`, `detail`, `channel_status`), `Delivery.run_due`, `SmtpTransport`, `SimulatedTransport`, the template `source-free-outcome-v1`, and the pair `AGENTS.md` and `CLAUDE.md`.
- New `src/smi_ingestion/event_pages.py` and `src/smi_monitoring/alert_events.py`. Five event owners have the new methods `event_refs` and `event_item`.
- New `src/smi_review/inbox_reads.py`. Deleted `src/smi_review/inbox_views.py`.
- `src/smi_review/configuration/`: the tables `[notifications.email]` and `[routes.email]`, and their readiness.
- `src/smi_runtime/`: the component `notifications` runs before `maintenance`.
- `pyproject.toml`: the package, contract I7 and the new import contract I12.

## Routes

- Reads: `GET /api/v1/inbox`, `GET /api/v1/inbox/{event_id}`, `GET /api/v1/notifications/channel`.
- Commands: `POST /api/v1/inbox/{event_id}/attention`, `POST /api/v1/notifications/channel`, `POST /api/v1/notifications/deliveries/{delivery_id}/reissue`.
- `/inbox` and `/inbox/{id}` give the shell of the client screen.

## Tables

New: `notification_preferences`, `notification_sources`, `notification_events`, `notification_attention`, `notification_deliveries`, `notification_attempts`, `notification_requests` (installed tables: 107 to 114).

## Client views

- New `inbox.mjs`, `inbox-form.mjs` and `inbox-display.mjs`; the inspector kind `outcome_link`.
- `freshness.mjs`: the option `leaseSourceFree`. `entry.mjs`: the mount `[data-inbox]`. `catalogs.mjs`: the inbox texts in EN and KO.

## Documents

New ADR 0030. Changed: `GLOSSARY.md`, `docs/README.md`, `docs/architecture.md`, `docs/client-review-checklist.md`, `docs/costs.md`, `docs/data-model.md`, `docs/development.md`, `docs/functional-requirements.md`, `docs/knowledge.md`, `docs/local-review.md`, `docs/monitoring.md`, `docs/roadmap.md`, `docs/source-integrations.md`, `docs/tasks.md`, `docs/user-guide.md`.

## Tests

- New: 13 `tests/test_s29_*.py` files, `tests/s29_support.py`, `tests/s29_child.py`, six `tests/client/inbox-*` files and `tests/fixtures/s29/`.
- Existing files changed: 37 test files, under T1 to T32, S29-D1, D2, D5, D6 and D7. The report lists the lines.

## Protected paths

`pyproject.toml`, `src/smi_monitoring/AGENTS.md`, `src/smi_monitoring/alerts/AGENTS.md`, `src/smi_monitoring/engagement/AGENTS.md`, `src/smi_monitoring/semantic/AGENTS.md`, `src/smi_monitoring/semantic/shift/AGENTS.md`, `src/smi_notifications/AGENTS.md`, `src/smi_notifications/CLAUDE.md`, `src/smi_review/AGENTS.md`, `src/smi_review/configuration/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_runtime/AGENTS.md`, `src/smi_tasks/notifications/AGENTS.md`, `tools/registry_literal_exceptions.toml`.

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/e4d5d658d9b8-1798434583357409000-fb1178e9993e45cbbee844bd08e2c54c.json` (head `e4d5d658`), exit code 1, 13 `PROTECTED_CHANGE`, 55 `TEST_CHANGE`, 75 `ASSERTION_CHANGE`.

## Test counts

- pytest: at `9d6b1612`, not at the code head: 11,424 passed, 11 failed, 91 errors, 10,668 s. At the code head: `test_task_reads_http.py`, `test_h5_static_tools.py`, `test_s29_screen.py`, 144 passed.
- Changed after `9d6b1612`: one line of `pyproject.toml`, `tests/test_task_reads_http.py` and two rows of the contract table.
- Node: 1,098 tests in 48 files, 1,098 pass, 0 fail, 0 skipped. It ran in three parts: 46 files with four workers (904 tests, 161 s); `graph-state.test.mjs` alone (74 tests, 281 s); `schedule-form.test.mjs` alone (120 tests, 2,717 s). An earlier run with five workers on a loaded machine had one failure: `graph-state.test.mjs`, test AC15 (depth 10), took 302 s and its limit is 300 s. Alone it passed two times.
