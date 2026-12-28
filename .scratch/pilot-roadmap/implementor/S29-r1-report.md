# S29-r1 implementor report: inbox and email notifications

## Identity

- Role: Implementor. Tickets: S29-r1, S29-r1b (S29-D6) and S29-r1c (S29-D7).
- Worktree: `/Users/makinarocks/smi-h2/sources/implementor/e1d07b3f77a94d10a867417780809382/tree`. Branch: `integration/pilot-roadmap`.
- Base: `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`. Code head: `e4d5d658d9b833933becad0cd500ff60390caa77`. The report and the summary come after this head.
- Python 3.14.9 (managed environment). No push and no merge.

## Commits

26 commits; 164 files changed, 18310 insertions(+), 260 deletions(-). In each part the test commit comes before its product commit. The two `fix` commits hold their tests.

- `b2621084` test(S29): record the base inbox pages, owner results and configuration digests (AC20, E15, E34, E157, E163)
- `2aec7d78` test(S29): the event ports of the five owners (AC2, E6-E13, E15, E111-E113)
- `1e01fe8c` feat(S29): event_refs and event_item on the five event owners (AC2)
- `06d4904d` test(S29): the notification owner, its delivery run and its mail transport (AC1, AC3, AC5-AC11)
- `3ad883f6` feat(S29): the notification owner smi_notifications with import contract I12 (AC1-AC3, AC5-AC11)
- `05502e50` test(S29): the channel configuration and the runtime component (AC4, AC12, AC15, E27-E36, E99-E103, E185, E188-E199, E238)
- `e738c85b` feat(S29): the channel configuration, its readiness and the runtime component notifications (AC4, AC12, AC15)
- `36969194` test(S29): the runtime component pins of the existing tests (T11, T12, T14, T20, T23, D2)
- `d666fd12` test(S29): the inbox reads and the inbox and channel commands (AC13, AC14; T16)
- `ddb3aa99` feat(S29): the inbox reads NR1 to NR3 and the commands NC1 to NC3 (AC13, AC14)
- `c885c064` test(S29): the N1 reducer model checker, 25 mutations and journeys (AC17, AC18)
- `b684cca4` feat(S29): the N1 command and read reducer (AC17)
- `e9609f2e` test(S29): the N1 display schema, the recorded bodies and the component and reason pins (AC16; T21, D1, D2)
- `e18a5f99` feat(S29): the N1 display schema and the EN and KO texts (AC16)
- `ff963607` test(S29): the N1 screen, the shell, the parity rows P1 to P34 and the moved inbox assertions (AC16, AC17, AC19, AC20, AC22; T1 to T10, T17)
- `a561206b` feat(S29): the inbox screen N1 with the inspector kind outcome_link; retire the English inbox pages (AC16, AC19, AC20)
- `85365f53` refactor(S29): name the inspector control showBeside, because inspect is a registered code
- `271a8c67` test(S29): the documents, the pinned counts and the S29 exceptions of the pinned files (AC21; T13, T19, T24, T26 to T30)
- `0e3cd1ee` docs(S29): the inbox N1, the email channel, ADR 0030 and the owner instructions (AC21)
- `debf42d0` docs(S29): describe the removed inbox view module without its name (AC20)
- `b5a6e301` test(S29): no broad handler and no skip in the new test files
- `742e45c8` fix(S29): the channel panel withholds at the end of its lease, and a 503 with a reason is a refusal (AC17, AC19; E149)
- `5aa5eae9` fix(S29): a time outside the UTC years fails alone, and send again follows the one rule for a damaged event time (AC3, AC10; E121, E202)
- `9d6b1612` test(S29): close the gaps of the coverage audit in the server tests, and give each absence check of the moved assertions a positive control
- `70c8e1ed` fix(S29): import contract I12 checks direct imports, as I9 does (AC2, E168; H5 R47)
- `e4d5d658` test(S29): the inbox read is the eleventh governed read (T31, S29-D7)

## Files

- Product files added: `src/smi_ingestion/event_pages.py`, `src/smi_monitoring/alert_events.py`, `src/smi_notifications/AGENTS.md`, `src/smi_notifications/CLAUDE.md`, `src/smi_notifications/__init__.py`, `src/smi_notifications/codes.py`, `src/smi_notifications/contracts.py`, `src/smi_notifications/delivery.py`, `src/smi_notifications/schema.sql`, `src/smi_notifications/store.py`, `src/smi_notifications/template.py`, `src/smi_notifications/transport.py`, `src/smi_review/inbox_reads.py`, `src/smi_review/static/client/inbox-display.mjs`, `src/smi_review/static/client/inbox-form.mjs`, `src/smi_review/static/client/inbox.mjs`.
- Product files changed: `src/smi_ingestion/cli.py`, `src/smi_knowledge/publications/store.py`, `src/smi_monitoring/AGENTS.md`, `src/smi_monitoring/alerts/AGENTS.md`, `src/smi_monitoring/alerts/store.py`, `src/smi_monitoring/engagement/AGENTS.md`, `src/smi_monitoring/engagement/store.py`, `src/smi_monitoring/semantic/AGENTS.md`, `src/smi_monitoring/semantic/shift/AGENTS.md`, `src/smi_monitoring/semantic/shift/store.py`, `src/smi_monitoring/semantic/store.py`, `src/smi_review/AGENTS.md`, `src/smi_review/api/router.py`, `src/smi_review/app.py`, `src/smi_review/configuration/AGENTS.md`, `src/smi_review/configuration/composition.py`, `src/smi_review/configuration/entrypoints.py`, `src/smi_review/configuration/readiness.py`, `src/smi_review/configuration/settings.py`, `src/smi_review/http.py`, `src/smi_review/server.py`, `src/smi_review/static/client/AGENTS.md`, `src/smi_review/static/client/catalogs.mjs`, `src/smi_review/static/client/entry.mjs`, `src/smi_review/static/client/freshness.mjs`, `src/smi_review/static/review.css`, `src/smi_review/views.py`, `src/smi_runtime/AGENTS.md`, `src/smi_runtime/codes.py`, `src/smi_runtime/runtime.py`, `src/smi_runtime/store.py`, `src/smi_tasks/notifications/AGENTS.md`, `src/smi_tasks/notifications/store.py`.
- Product file deleted: `src/smi_review/inbox_views.py` (AC20).
- Documents: `GLOSSARY.md`, `docs/README.md`, `docs/adr/0030-source-free-external-notifications.md`, `docs/architecture.md`, `docs/client-review-checklist.md`, `docs/costs.md`, `docs/data-model.md`, `docs/development.md`, `docs/functional-requirements.md`, `docs/knowledge.md`, `docs/local-review.md`, `docs/monitoring.md`, `docs/roadmap.md`, `docs/source-integrations.md`, `docs/tasks.md`, `docs/user-guide.md`.
- New test files: `tests/client/inbox-display.test.mjs`, `tests/client/inbox-form-check.mjs`, `tests/client/inbox-form.test.mjs`, `tests/client/inbox-render.mjs`, `tests/client/inbox-screen.test.mjs`, `tests/client/inbox-values.mjs`, `tests/s29_child.py`, `tests/s29_support.py`, `tests/test_s29_client_display.py`, `tests/test_s29_client_values.py`, `tests/test_s29_commands.py`, `tests/test_s29_configuration.py`, `tests/test_s29_delivery.py`, `tests/test_s29_docs.py`, `tests/test_s29_notifications.py`, `tests/test_s29_owner_events.py`, `tests/test_s29_parity.py`, `tests/test_s29_reads.py`, `tests/test_s29_runtime.py`, `tests/test_s29_screen.py`, `tests/test_s29_transport.py`, and 37 files in `tests/fixtures/s29/`.

### Protected paths changed (approval at sign-off)

- `pyproject.toml`
- `src/smi_monitoring/AGENTS.md`
- `src/smi_monitoring/alerts/AGENTS.md`
- `src/smi_monitoring/engagement/AGENTS.md`
- `src/smi_monitoring/semantic/AGENTS.md`
- `src/smi_monitoring/semantic/shift/AGENTS.md`
- `src/smi_notifications/AGENTS.md`
- `src/smi_notifications/CLAUDE.md`
- `src/smi_review/AGENTS.md`
- `src/smi_review/configuration/AGENTS.md`
- `src/smi_review/static/client/AGENTS.md`
- `src/smi_runtime/AGENTS.md`
- `src/smi_tasks/notifications/AGENTS.md`
- `tools/registry_literal_exceptions.toml`

`pyproject.toml` has only the four edits of S29-Q0: the wheel packages (line 32), the root packages of the import check (240), the source list of contract I7 (288) and the new contract I12 (324-331). I12 has `allow_indirect_imports = true` (line 331), as I9 has: an indirect path through `smi_ingestion` does not break I12. `tools/registry_literal_exceptions.toml` has entries of new S29 files only (S29-D1).

### Lines changed in files that exist at the base

The line numbers are those of the code head.

| File | Lines |
|---|---|
| `pyproject.toml` | 32, 240, 288, 324-331 |
| `tests/client/discovery-display.test.mjs` | 34 |
| `tests/client/discovery.test.mjs` | 299 |
| `tests/test_assistant_enrichment.py` | 103, 105, 236-239 |
| `tests/test_campaign_regeneration.py` | 110-113, 269-272 |
| `tests/test_client_foundation.py` | 105-111 |
| `tests/test_completion_inbox.py` | 40, 55-66, 79-85 |
| `tests/test_conversation_docs.py` | 41 |
| `tests/test_decisions_commands.py` | 427-429, 439-440 |
| `tests/test_decisions_retirement.py` | 100-102, 116-119, 124 |
| `tests/test_graph_pages.py` | 1268, 1836 |
| `tests/test_graph_screen.py` | 480 |
| `tests/test_h5_static_tools.py` | 492, 494, 497 |
| `tests/test_quantitative_alerts.py` | 167-173, 182-183, 186-187 |
| `tests/test_runtime_acceptance.py` | 76-77 |
| `tests/test_runtime_docs.py` | 142 |
| `tests/test_runtime_health.py` | 197 |
| `tests/test_runtime_tick.py` | 515-517, 535, 604-605, 610 |
| `tests/test_s19_live_volume.py` | 504-512 |
| `tests/test_s20_docs.py` | 141 |
| `tests/test_s20_retirement.py` | 88-96, 180-182, 197-202 |
| `tests/test_s21_docs.py` | 96 |
| `tests/test_s22_docs.py` | 103, 247-262, 291, 293-297, 299-300, 302, 304 |
| `tests/test_s22_retirement.py` | 141-143, 145 |
| `tests/test_s23_app_routes.py` | 291-293, 311-319, 332-339, 359-366, 385-387 |
| `tests/test_s23_engagement_docs.py` | 16-17, 124, 127-129, 135-136 |
| `tests/test_s24_app.py` | 93-94, 96-97, 101-117, 334-339, 341, 353, 360, 385-390, 428, 454, 505-506 |
| `tests/test_s24_configuration.py` | 253 |
| `tests/test_s24_coverage.py` | 203-223, 228, 232-238 |
| `tests/test_s24_docs.py` | 275, 277 |
| `tests/test_s24_reads.py` | 195 |
| `tests/test_s24_runtime.py` | 18 |
| `tests/test_s26_client_display.py` | 195, 197-198 |
| `tests/test_s27_docs.py` | 102 |
| `tests/test_s27_signoff_checks.py` | 126-128 |
| `tests/test_semantic_alerts.py` | 324-328, 333-335 |
| `tests/test_source_capabilities_api.py` | 229 |
| `tests/test_task_reads_http.py` | 485, 489-490 |
| `tools/registry_literal_exceptions.toml` | 44-48 |

The entries are T1 to T32 with S29-D1, D2, D5, D6 and D7. T31 is `tests/test_task_reads_http.py` (the count 10 becomes 11 on line 485; `smi_review/inbox_reads.py` enters the set on lines 489-490; the `request_time` assertion is the same and is now on line 491). T32 is `tests/client/discovery.test.mjs:299` (the count of runtime components with a recorded time, 7 to 8). T18, T21 and T24 needed no edit. `tests/client/discovery-values.mjs` (second half of T22) needed no edit.
In the lines of T8 and T10 three tests also got a positive control (the number of shown items), and `tests/test_s24_app.py` has the expected support of each case as a literal.

## Per-AC evidence

238 edge rows: 236 have a test. The other two are checks on the repository:

- E231: the changed checks of T20 to T28 pass, and the import check gives `Contracts: 12 kept, 0 broken.`
- E235: see AC22.

### AC1

`Notifications.migrate` and `src/smi_notifications/schema.sql` (seven tables). `smi-ingest migrate` calls it after the event owners.

- `tests/test_s29_delivery.py`: E5.
- `tests/test_s29_notifications.py`: E1, E3, E4.
- `tests/test_s29_reads.py`: E2, E5.

### AC2

`event_refs` and `event_item` of `CompletionInbox`, `Alerts`, `SemanticAlerts`, `EngagementAlerts` and `SemanticShift`, through `src/smi_ingestion/event_pages.py` and `src/smi_monitoring/alert_events.py`.

- `tests/test_s29_notifications.py`: E14.
- `tests/test_s29_owner_events.py`: E6, E7, E8, E9, E10, E11, E12, E13, E15.
- `tests/test_s29_screen.py`: E168.
- No test: E231 (see E231 and E235 below).

### AC3

`Notifications.sync`. A time outside the UTC years fails alone (commit `5aa5eae9`).

- `tests/test_s29_delivery.py`: E196.
- `tests/test_s29_notifications.py`: E16, E17, E18, E19, E20, E21, E22, E23, E24, E169, E170, E201, E202, E203, E204.
- `tests/test_s29_reads.py`: E22, E25, E26, E237.
- `tests/test_s29_runtime.py`: E196.

### AC4

`check_channel` in `contracts.py`; `[notifications.email]` and `[routes.email]` in `configuration/settings.py`.

- `tests/test_s29_configuration.py`: E27, E28, E29, E30, E31, E32, E33, E34, E35, E36, E185, E188, E189, E190, E191, E192.
- `tests/test_s29_delivery.py`: E186, E187.
- `tests/test_s29_transport.py`: E187.

### AC5

`Notifications.configure_channel` and `ChannelSettings.state`.

- `tests/test_s29_commands.py`: E37, E48, E172, E173, E227.
- `tests/test_s29_configuration.py`: E133, E192.
- `tests/test_s29_delivery.py`: E44, E46, E186, E212.
- `tests/test_s29_docs.py`: E171.
- `tests/test_s29_notifications.py`: E24, E37, E38, E39, E40, E41, E42, E43, E45, E47, E48, E49, E106, E169, E170, E172, E173.
- `tests/test_s29_reads.py`: E26.

### AC6

`delivery_key`, `reissue_key`, `message_id` and the pinned version and message digest of `Notifications.sync`.

- `tests/test_s29_configuration.py`: E191.
- `tests/test_s29_delivery.py`: E50, E51, E54, E207, E213.
- `tests/test_s29_notifications.py`: E4, E16, E45, E52, E53, E105, E213.
- `tests/test_s29_reads.py`: E54, E215.
- `tests/test_s29_screen.py`: E167.

### AC7

`template.py`, template `source-free-outcome-v1`; the literal SHA-256 of one message for each language.

- `tests/test_s29_configuration.py`: E189.
- `tests/test_s29_delivery.py`: E214.
- `tests/test_s29_notifications.py`: E55, E57, E59, E214.
- `tests/test_s29_reads.py`: E56, E215.
- `tests/test_s29_screen.py`: E58.

### AC8

`transport.py`: `SmtpTransport` against a stub server on 127.0.0.1, both securities, one case for each reply of the result table.

- `tests/test_s29_delivery.py`: E5, E174, E187.
- `tests/test_s29_reads.py`: E5.
- `tests/test_s29_transport.py`: E60, E61, E62, E63, E64, E65, E66, E67, E68, E69, E70, E71, E174, E175, E176, E177, E178, E179, E180, E181, E182, E184, E187.

### AC9

`Delivery.run_due`.

- `tests/test_s29_delivery.py`: E44, E72, E73, E74, E75, E76, E77, E78, E79, E80, E81, E82, E83, E84, E85, E86, E174, E183, E195, E196, E200, E206, E207, E212, E222.
- `tests/test_s29_reads.py`: E86.
- `tests/test_s29_runtime.py`: E196.
- `tests/test_s29_transport.py`: E68, E174.

### AC10

`Notifications.reissue` and `can_reissue`. The offer and the command use one rule for a damaged event time (commit `5aa5eae9`).

- `tests/test_s29_commands.py`: E87, E93, E121.
- `tests/test_s29_delivery.py`: E76, E91.
- `tests/test_s29_notifications.py`: E59, E87, E88, E89, E90, E92, E93, E121, E193, E228, E229.

### AC11

`Notifications.mark_read`.

- `tests/test_s29_commands.py`: E94, E95, E96.
- `tests/test_s29_notifications.py`: E94, E95, E96, E97, E201.
- `tests/test_s29_reads.py`: E98.

### AC12

The runtime component `notifications` in `src/smi_runtime/runtime.py`; `Notifications.purge`.

- `tests/test_s29_configuration.py`: E100.
- `tests/test_s29_delivery.py`: E102.
- `tests/test_s29_notifications.py`: E104, E105, E106, E223, E224.
- `tests/test_s29_runtime.py`: E99, E100, E101, E102, E103, E194, E197, E198, E199, E238.
- `tests/test_s29_screen.py`: E167.
- No test: E231 (see E231 and E235 below).

### AC13

`InboxReads.page`, `event` and `channel`. Measured: one NR1 page with 25 tasks took 0.373 s (one run, simulated data, machine under load).

- `tests/client/inbox-display.test.mjs`: E230.
- `tests/client/inbox-screen.test.mjs`: E211, E217, E230.
- `tests/test_s29_commands.py`: E121.
- `tests/test_s29_configuration.py`: E100.
- `tests/test_s29_delivery.py`: E54, E211.
- `tests/test_s29_notifications.py`: E116, E119, E120, E121, E193, E205.
- `tests/test_s29_owner_events.py`: E111, E112, E113.
- `tests/test_s29_reads.py`: E54, E98, E107, E108, E109, E110, E111, E113, E114, E115, E116, E117, E118, E205, E210, E211, E217, E219, E220, E226, E230, E237.
- `tests/test_s29_runtime.py`: E100.
- `tests/test_s29_screen.py`: E58, E217, E218.

### AC14

`InboxReads.mark`, `configure` and `reissue`.

- `tests/test_s29_commands.py`: E37, E48, E87, E93, E95, E122, E123, E124, E125, E126, E127, E128, E129, E172, E173, E208, E209, E221, E227.
- `tests/test_s29_delivery.py`: E200.
- `tests/test_s29_notifications.py`: E37, E48, E87, E93, E95, E122, E123, E127, E129, E172, E173, E208, E209, E221.
- `tests/test_s29_reads.py`: E117.

### AC15

`configuration/readiness.py` and `composition.py`; `ReviewApp` gets no credential value.

- `tests/test_s29_client_display.py`: E131.
- `tests/test_s29_configuration.py`: E130, E132, E133.
- `tests/test_s29_docs.py`: E131.

### AC16

`inbox.mjs`, `inbox-display.mjs`, the shells of `views.py` and the inspector kind `outcome_link`.

- `tests/client/inbox-display.test.mjs`: E135, E136, E137, E139, E225, E230, E236.
- `tests/client/inbox-screen.test.mjs`: E138, E139, E140, E141, E211, E217, E225, E230, E236.
- `tests/test_s29_client_display.py`: E136, E216.
- `tests/test_s29_client_values.py`: E165, E166.
- `tests/test_s29_delivery.py`: E211.
- `tests/test_s29_docs.py`: E232.
- `tests/test_s29_reads.py`: E211, E217, E225, E230.
- `tests/test_s29_screen.py`: E134, E217.

### AC17

`inbox-form.mjs`: `reduceInbox`, `inboxEvent`, `offers`.

- `tests/client/inbox-form.test.mjs`: E145, E146, E148.
- `tests/client/inbox-screen.test.mjs`: E144, E147.

### AC18

`tests/client/inbox-form-check.mjs`. Default profile (depth 7): 382,039 states, 1,177,275 transitions, 11.4 s, rules R1 to R10. Deep profile (depth 10): 1,762,120 states, 4,473,015 transitions, 61.4 s; its event budget has no failed read, so it does not exercise R6. Both are exhausted and find no broken rule. Each of the 25 mutations breaks its stated rule.

- `tests/client/inbox-form.test.mjs`: E142, E143.
- `tests/test_s29_client_values.py`: E165.

### AC19

`inbox.mjs` with `freshness.mjs`. The channel panel has a lease of the maximum age (commit `742e45c8`).

- `tests/client/inbox-screen.test.mjs`: E149, E150, E151, E152.
- `tests/test_s29_reads.py`: E110.

### AC20

`inbox_views.py` is deleted; rows P1 to P34 in `tests/test_s29_parity.py`.

- `tests/test_s29_parity.py`: E153, E157.
- `tests/test_s29_screen.py`: E154, E155, E156, E218.

### AC21

The documents below; `tests/test_s29_docs.py`.

- `tests/test_s29_client_display.py`: E131.
- `tests/test_s29_delivery.py`: E222.
- `tests/test_s29_docs.py`: E131, E158, E159, E160, E161, E162, E233, E234.

### AC22

The base answers in `tests/fixtures/s29/`. E235: a script compared the source text of the 15 functions that AC22 names at the base and at the head with `ast`; result: exit code 0, 15 of 15 equal.

- `tests/test_s29_configuration.py`: E34.
- `tests/test_s29_delivery.py`: E86.
- `tests/test_s29_owner_events.py`: E15.
- `tests/test_s29_reads.py`: E25, E86.
- `tests/test_s29_screen.py`: E163, E164.
- No test: E235 (see E231 and E235 below).

E171: the 15 tests of E16, E37 to E39, E41, E42 and E167 pass with `SMI_TEST_CLOCK_SHIFT_DAYS` 0 and 90. An invalid value of the variable stops the collection, so the variable reaches the tests.

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/e4d5d658d9b8-1798434583357409000-fb1178e9993e45cbbee844bd08e2c54c.json`; status `CHECK_FAILED`, exit code 1. The recorder stops at the guard with 13 `PROTECTED_CHANGE`, 55 `TEST_CHANGE` and 75 `ASSERTION_CHANGE` lines. Each line names a file of the two lists above. The guard gives no line for two changed files of these lists: `pyproject.toml` and `tests/test_client_foundation.py`. The later stages did not run in the recorder, so they ran directly (next section).

## Checks at the code head

- Static stages, run directly: lint, import contracts (12 kept, 0 broken), documents and catalogs (5,025 keys in EN and KO) pass.
- mypy on the 29 changed Python files under `src/` and `tools/`: no issues.
- Full pytest run: at `9d6b1612`, not at the code head: 11,424 passed, 11 failed, 91 errors, 10,668 s. The table gives the cause of each failure. S29-D7 decided that there is no third full run here; the sign-off ticket runs one at the sign-off head.
- After the full run three things changed: one line of `pyproject.toml` (commit `70c8e1ed`, contract I12), T31 (commit `e4d5d658`) and the T31 and T32 rows of the contract table. T32 itself is older than the full run. No product Python, SQL or client file changed.
- At the code head: `tests/test_task_reads_http.py`, `tests/test_h5_static_tools.py` and `tests/test_s29_screen.py` give 144 passed; `tests/client/discovery.test.mjs` gives 42 of 42.

| Cause in the full run | Count | Result now |
|---|---|---|
| Lost database connections (`test_conversations`, `test_discovery_rows`, `test_criteria_interpretation`, `test_cost_admission`, `test_cost_reconciliation`, `test_costs`) | 91 errors, 2 failures | The six files, run again at `9d6b1612`: 141 passed |
| Known failures on Python 3.14 (`test_graph_pages` 2, `test_task_status` 4, `test_role_worktrees_round3` 1) | 7 failures | Not S29; they still fail |
| `test_h5_static_tools.py::test_r47_ingestion_to_monitoring_checks_direct_imports_only`: I12 also failed for an indirect path | 1 failure | Corrected in `70c8e1ed` with no test edit; passes |
| `test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time`: the count of governed reads | 1 failure | T31; passes |

- Node (all files before `70c8e1ed`; no client file changed after it): 1,098 tests in 48 files, 1,098 pass, 0 fail, 0 skipped. It ran in three parts: 46 files with four workers (904 tests, 161 s); `graph-state.test.mjs` alone (74 tests, 281 s); `schedule-form.test.mjs` alone (120 tests, 2,717 s). An earlier run with five workers on a loaded machine had one failure: `graph-state.test.mjs`, test AC15 (depth 10), took 302 s and its limit is 300 s. Alone it passed two times.

## Defects found and corrected in this part

- `sync` kept the original zone of an event time. A time near the year 1 or 9999 then raised in the database call for the whole page. The tests failed before the correction.
- `reissue` refused a damaged event time, but the read offered the control. The tests failed before the correction.
- The channel panel had no time limit after failed reads.
- A 503 answer with a reason counted as an uncertain result in the client.
- Two mypy errors in `src/smi_tasks/notifications/store.py`.

## Known limits

- E221: an integer longer than 4,300 digits is refused by the shared body reader before the route. The answer is 400 `invalid_request` with a null reason, not `invalid_notification_payload`.
- E218: the shells of the monitoring alerts do not carry the ID; their screen reads the address (S13, S20 and S22).
- NC1 registers an event through `event_item`. An owner that raises there gives a 503.
- `freshness.mjs` is shared by all screens. It got the option `leaseSourceFree`. Only the channel panel uses it. A lease timer now starts before `show`, not after it.
- During this part the test database server dropped connections several times while test runs of other worktrees used it. Each affected group passed when I ran it again. In the full run this gave 91 errors and 2 failures in six files.
- Real mail delivery is not tested. S31 owns it.

## Lessons applied

IMPLEM-014 (documents in the same change set), IMPLEM-017 (map of rows to tests), IMPLEM-022 (literal expected values) and IMPLEM-023 (one rule for the offer and the command).
