# S20 round 1 summary

Base `cda051a85a061f876919d46fe15d09f1b7a24448`. Implementation head `3989a70f3d69286d8fe8ed5d3891f03fa3ceb08a` on integration/pilot-roadmap.

## Files

Product code:
- `src/smi_review/monitoring_reads.py` (new): the 15 M1 routes, their parsers, projections, refusals and offers.
- `src/smi_review/app.py`, `http.py`, `views.py`, `recent_views.py`, `alert_views.py`, `semantic_views.py`, `configuration/composition.py`: M1 composition, the seven shell URLs, retired pages and form routes, the product method versions.
- `src/smi_review/static/client/`: new `monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`; changed `api.mjs`, `catalogs.mjs`, `entry.mjs`; `static/review.css`.
- `src/smi_monitoring/recent/`: new `documents.py`, `rules.py`, `snapshot.py`; changed `route.py`, `store.py`.
- `src/smi_monitoring/polling/`: `route.py`, `store.py`.
- `src/smi_monitoring/alerts/` and `semantic/`: new `codes.py`; changed `store.py`, `__init__.py`; `semantic/method.py`.
- `src/smi_monitoring/store.py`: a bounded read and a count of investigations.
- `src/smi_ingestion/stored_json.py`, `src/smi_tasks/schedules/stored.py`: the tolerant stored-JSON reader is in the shared module.
- `tools/registry_literal_exceptions.toml` (protected): two entries.

Documentation:
- `docs/`: `local-review.md`, `monitoring.md`, `user-guide.md`, `architecture.md`, `development.md`, `roadmap.md`, `costs.md`, `client-review-checklist.md`, ADR 0019, ADR 0023.
- `implementation-roadmap/`: `README.md`, decision 002, `source/plan_source.json`, `traceability.json`, `traceability.md`.
- Six `AGENTS.md` files (protected): `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_monitoring/{recent,polling,alerts,semantic}/`.
- `.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md` (new).

Tests:
- New: `tests/test_s20_*.py` (12 files), `tests/s20_support.py`, `tests/client/monitoring*.mjs` (9 files), `tests/fixtures/s20/`.
- Changed: 15 existing files. `implementor/S20-r1-report.md` gives the exact lines.

No `schema.sql` file, configuration key or CLI command changed.

## Behaviour

- **Reads.** MR1 to MR9 return topics, one topic, its windows, one window, one capture, the assessment history, one assessment and the kept investigations. Each read uses one database moment. Lists have a cursor or a stated limit.
- **Commands.** MC1 configures a topic, MC2 activates it, MC3 pauses it, MC4 collects the offline file, MC5 assesses volume and MC6 assesses controversy. MC1, MC2 and MC4 check the version that the client sends. MC2 also needs `confirmed` true.
- **Activation checks.** MC2 refuses a first window that the worker could not collect. The CLI command keeps its earlier results.
- **Polling state.** The topic list and the topic view show the same state. A `stalled` topic has a reason.
- **Damaged stored values.** A field that cannot be read shows as unreadable, and the other fields stay. With unreadable settings, or with an unreadable enabled activation, MC2 and MC4 answer 409 `monitoring_state_unreadable`; MC1 and MC3 stay available.
- **Method versions (W02).** The product composition uses `distinct-post-volume-live-page-v1` and `bounded-quality-controversy-live-page-v1`. Stored rows keep their recorded version. This change is the separate commit `adf55e63`.
- **Screen M1.** The seven monitoring URLs open the client in English or Korean. The form keeps a draft, asks for confirmation before an activation, and shows the steps that are possible after an unknown result.
- **Retired.** The English topic, capture and assessment pages, and five form POST routes. The investigation and promotion pages stay.

## Checks at the implementation head

- Recorder `S20-r1`: record `3989a70f3d69-1798066445112645000-8f3a6b05af12417b9e82540cfd7e984e.json`, exit 1, `valid` true. Findings: 54 ASSERTION_CHANGE, 22 TEST_CHANGE, 7 PROTECTED_CHANGE. Test stages not run in the record.
- Full managed pytest on Python 3.14.9: 7,592 passed, 7 failed (run `implementor-20261224075458-81028`). The failures: `tests/test_graph_pages.py` x2, `tests/test_task_status.py` x4, `tests/test_role_worktrees_round3.py` x1.
- An earlier full run at `1007441c`: 7,591 passed, 8 failed. The additional failure was in `tests/test_s20_docs.py`; `3989a70f` changes that test.
- Node: 657 passed, 0 failed. `node tools/check_client.mjs`: pass.
- ruff, mypy (25 changed Python files), import contracts (11 kept) and the docs check: pass.
- Model checker: default profile 780,207 states to depth 8; deep profile 7,877,643 states to depth 12; both exhausted, no violation.

## Not done

- No live provider request and no browser check. The M1 checklist in `docs/client-review-checklist.md` has the state "not run".
