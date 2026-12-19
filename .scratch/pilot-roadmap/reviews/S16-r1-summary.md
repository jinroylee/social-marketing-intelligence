# S16-r1 summary: discovery operations screen D1

- Ticket: S16-implement. Base `b1220cd785d158629ebc7ef236ce2ce43a1cfae5`. Code head `1c07319651e9351377f0c808e175b4c6021c7654`. Branch `integration/pilot-roadmap`.
- Full report: `.scratch/pilot-roadmap/implementor/S16-r1-report.md`.

## What changed

- The review server has the D1 reads DR1 `GET /api/v1/schedules`, DR2 `GET /api/v1/schedules/configurations/{version}` and DR3 `GET /api/v1/runtime/health`. It has the D1 commands DC1 `POST /api/v1/schedules/configuration`, DC2 `POST /api/v1/schedules/activation` and DC3 `POST /api/v1/schedules/tick`. The adapter is `src/smi_review/schedule_reads.py`.
- The legacy `/schedules` settings page and its form routes are removed (`schedule_views.py` is deleted). The client has the D1 screen (`discovery.mjs`) and the settings form (`schedule-form.mjs`), with EN and KO catalog keys.
- `ScheduledDiscovery` stores the request identity and the request digest of each DC1 save (partial unique index `keyword_schedule_configuration_request`). It reads damaged stored values as unreadable (`stored.py`) and keeps time zone rules in `timezones.py`.
- `RuntimeStore.health` reads stored times as text and adds `instance_count`.
- Docs: `docs/local-review.md`, `docs/tasks.md`, `docs/user-guide.md`, `docs/architecture.md`, `docs/data-model.md` (ERD), ADR 0015, `docs/client-review-checklist.md`, five AGENTS.md files and `implementation-roadmap/implementation-sequence.md`.

## Evidence

- ACs with tests: 16 of 16.
- Edge-case rows with a test that names the row: 111 of 114. E36 is evidenced by the guard record, and E64 by the unchanged `tasks.test.mjs` with a Node pass. E65 was not executed (the ticket forbids the control `.venv`).
- Check record S16-r1 at `1c073196`: exit code 1, CHECK_FAILED at the guard. The guard diagnostics are PROTECTED_CHANGE (7) and the test-edit diagnostics (ASSERTION_CHANGE 24, TEST_CHANGE 5) in the four approved edited test files.
- Static stages run by hand after the guard: lint, types (13 files), imports (11 contracts), docs and client catalog all exit 0.
- Full managed pytest: run 1 at `d585de38` had 2 failed and 6,804 passed (an H3 client registry scan and the S13 E62 text check); `f8f60279` fixes both. Run 2 at `f8f60279` (run `implementor-20261219165542-15448`): 1 failed, 6,805 passed. The failure was `test_ac5_the_partial_unique_index_is_installed`: its `pg_indexes` query had no schema filter. `1c073196` adds the filter; the 70 tests of `tests/test_discovery_owner.py` pass in a focused managed run. No third full run was made (the ticket allows two).
- Node stage: 306 passed, 0 failed at `d585de38`; at `f8f60279` 306 passed, 0 failed. `1c073196` changes one Python test only.

## Items for the reviewer

- `tools/docs_freshness_allowlist.toml` loses the entry for `docs/data-model.md` name `D1`. `tools/registry_literal_exceptions.toml` gains one entry (`schedule-form.mjs`, literal `conflict`): the contract names the form event and state field `conflict`, which has the spelling of an API code. Both protected files are outside contract line 350 and need product-owner approval.
- E29: the row expects `invalid_keyword_schedule`, but its input is above the document bound, and the defined order checks the bound first. The code keeps the defined order; the test asserts both cases.
- Existing-test edits are in `tests/test_schedules.py`, `tests/test_live_schedules.py`, `tests/test_schedule_allowance.py` and `tests/test_decisions_commands.py` under S16-Q10. The report lists their exact lines.
- The runtime interval for the stale bound comes from shell attributes, because DR3 has no interval: stale bound = 3 × runtime interval + revalidation interval.

## S16-gatefix

- E24/AC14: a damaged document field (a 5,000-digit integer, a wrong type, deep nesting) now reads as only that field unreadable; DR1 and DR2 answer 200. Before: 503.
- E24/E87/E98: the tick loads `route_authority` with the damage-aware decoder; a damaged or too deep authority is mode `unreadable`, and each tick refuses with `schedule_state_unreadable` before any write. Before: 503 at nesting 10,000.
- E90/R5: keep mine while a read blocks the save keeps the conflict and both actions; the first applied read that allows the save ends it and moves the base to its version. Before: the conflict was cleared, and a later save carried the base of the earlier load.
- Decisions 4a–4d applied (E29 two cases, E69 reachable combinations, the 4c Risk flag line, the gap-analysis planning snapshot).
- Evidence: `tests/test_discovery_damage.py` 8 passed; focused managed runs 321 and 55 passed; Node stage 311 of 311 (default checker budget 1,573,488 states; E90 budget 81,880 states, no broken rule); ruff, mypy, 11 import contracts, docs and client catalog pass. The full suite was not run (by the ticket).
- Report: `.scratch/pilot-roadmap/implementor/S16-gatefix-report.md`.

