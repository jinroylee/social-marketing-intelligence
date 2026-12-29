# D1 contract

Lane: standard (no new table, API route, credential or live path; one command, one screen and documents. The configuration check of a live route does not change).

Status: the decisions of `reviews/D1-constraints.md` are in this text. The lane becomes full if the build changes SQL, an `AGENTS.md` file or another protected file.

base: set by the coordinator at implement time, after S28, M2 part B and L1. "Installed" means the state at that base. Line numbers are of `74027cf0`.

Source spec: `briefs/D1-operator-defects.md`, cited as "D1 §F1 to §F4" (facts) and "D1 §R1 to §R4" (requirements).

## Objective

An operator who follows the user guide on a new local database gets screens that answer, a campaign task command that works with a configuration file, a walkthrough with a result on each date, and a `/schedules` screen that states its times and its stopped instances clearly.

## Definitions used by this contract

- **Setup**: the commands of `docs/user-guide.md` section 2.2 on an empty schema. The only migration command is `smi-ingest migrate`.
- **Review tables**: `operational_review_packets` and `operational_review_records`.
- **Screens**: each GET address that `ReviewApp._get` accepts, without the bundled assets. The addresses are the literal paths and the patterns in that method, `MONITORING_ADDRESS`, `INBOX_EVENT` and the four `*_ADDRESSES` tables of `views.py`. The test reads them from the code. An address with an ID uses the ID of a saved record when the workspace has one, else an unknown UUID.
- **Config S**: a version 1 file with `[offline]` `manifest` = the bundled `keyword-discovery-manifest.json`, `version` = `offline-keyword-v1`, and `[routes.brightdata_keyword]` `mode = "simulated"`, `enabled = true`. **Config P**: the same file with `mode = "provider"`.
- **Simulated keyword route**: `[routes.brightdata_keyword]` whose resolved mode is `simulated`. A file with no `mode` key has this mode.
- **Command C**: `smi-ingest [--config FILE] submit-campaign-task CAMPAIGN_ID --brief-id BRIEF_ID --purpose TEXT --request-id ID --offline-manifest examples/synthetic/json-manifest.json`.
- **Walkthrough W**: the commands of `docs/user-guide.md` sections 12.1 and 12.2 with the bundled proposal and the bundled keyword manifest.
- **Switch line**: one `[data-discovery-switch]` line of the activation panel of `/schedules`.

## Acceptance criteria

### AC1 — One setup command (D1 §R1)

- `smi-ingest migrate` also installs the review tables. The output stays `{"status": "migrated"}`.
- After the command, the schema has each table that a `CREATE TABLE` statement of a tracked `src/**/*.sql` file names.
- After the setup, no screen answers 503, and no registered `GET /api/v1` read answers 503 `unavailable`.
- The three conversation reads keep 503 `configuration_required` with the reason `conversation_persistence_disabled` when the file has no `[conversations]` storage.
- D1 adds only the two review tables to the effect of the installed command. On a schema that the installed command made, no row, column, constraint or index of another table changes. A second run changes nothing.

### AC2 — The campaign task command with a configuration file (D1 §R2)

- Command C with Config S gives `accepted` and a task with the route `fixture-json`.
- The rule applies only when the command is `submit-campaign-task`, the operator gives `--offline-manifest` explicitly, and the keyword route of the file is enabled and its resolved mode is `simulated`. For this invocation the keyword route is then not enabled. The file and all other commands keep their behavior.
- The request ID rule does not change. One request ID with another route version gives `task_request_conflict`.
- `compose` keeps the check `incompatible_route_mode`. A provider route keeps each of its gates and results.

### AC3 — A walkthrough with a result on each date (D1 §R3)

- The guide states the expected outcome of Walkthrough W: the first publication of this post in the workspace gives `usable_update` with one published post. An equal later run gives `no_usable_update`.
- Section 14 states that a schedule over the bundled corpus gives `no_usable_update` when its lookback does not include 2026-10-03. It sends the reader to Walkthrough W for a result on each date.
- The bundled corpus, its manifest, its digest and its proposal do not change.

### AC4 — The day bounds and the stopped instances (D1 §R4)

- The labels of `day_start` and `day_end` name no time zone: EN `Day start` and `Day end`, KO `하루 시작` and `하루 끝`. The value names its zone, as each other time of the screen does. Each of the two lines thus states exactly one zone, and it is the zone of its value.
- Stopped instances with an equal schedule switch value share one switch line. The line shows, in this order: the switch value, the stopped state, the newest "last recorded" time of these instances, and the count text.
- The count text is EN `{count} stopped instances in this list` and KO `이 목록의 중지된 인스턴스 {count}개`. The count is the number of these instances in the list of the reply. A line for one instance has no count text.
- The lines have the order of the first instance of each line in DR3. `data-discovery-switch` holds the index of the line.
- One stopped instance alone keeps its installed line. Each running instance, each stale instance, and each instance with a state, a switch value or a "last recorded" time that cannot be read keeps its own line with the installed text. The count of a shared line does not include it.
- The health panel keeps one block for each instance. The DR3 reply does not change.

### AC5 — Documents

- The documents of the table "Documents" state the new behavior. No document tells the reader to do a separate migration of the review tables.

## Edge cases

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| E1 | C7 real entry | Empty schema; `smi-ingest migrate` | Exit 0, `{"status": "migrated"}`, both review tables exist | AC1 |
| E2 | C5 registry drift | Tables named in all tracked `src/**/*.sql` files, compared with the tables after E1 | The two sets are equal | AC1 |
| E3 | C7 real entry | Setup, the sample import and one campaign; GET of each screen through `compose` | No 503. An address that the test reads from the code and that has no sample fails the test | AC1 |
| E4 | C7 real entry | The same workspace; each registered `GET /api/v1` route, with a valid ID or an unknown UUID | No 503 `unavailable`. `/learning/packets` and `/learning/campaigns/ID` give 200 | AC1 |
| E5 | C2 composition | The same workspace, no `[conversations]` table; `GET /api/v1/conversations` | 503 `configuration_required`, reason `conversation_persistence_disabled` | AC1 |
| E6 | C7 real entry | The same workspace; the sample is published with its supported caption interpretations; one generated current-KB shortlist with one selected candidate or more; LC3 exports a packet | 200, status `exported`. `/learning/packets` lists the packet | AC1 |
| E7 | C6 era | Schema that the installed command made, with rows; the new command | The review tables are new. The rows, columns, constraints and indexes of all other tables are equal | AC1 |
| E8 | C6 era | Schema where `tools/operational_quality.py` made the review tables, with one packet and one record | Both rows are equal after the command | AC1 |
| E9 | C2 order | The command two times | The schema and all rows are equal after the second run | AC1 |
| E10 | C6 partial state | Only `operational_review_packets` exists | The command adds `operational_review_records` | AC1 |
| E11 | C2 order | The server starts before the command; then the command; then `GET /api/v1/learning/packets` with no restart | 503 before, 200 after | AC1 |
| E12 | C7 real entry | Command C with Config S | Exit 0, `accepted`, `scope.route` is `fixture-json` | AC2 |
| E13 | C7 real entry | `run-offline-task` for the task of E12, with Config S; second case: a new workspace, and the run with no file | `completed`, `usable_update` in each case | AC2 |
| E14 | C2 pair | Command C with no file; with Config S and `enabled = false`; with Config P. Three request IDs | `accepted` in each case, as installed | AC2 |
| E15 | C2 pair | Config S with a valid `[offline.selection]` table | `accepted`. The task scope has no `selection_policy` | AC2 |
| E16 | C1 text | Config S and the abbreviation `--offline-man` | The same result as E12 | AC2 |
| E17 | C2 order | Command C with Config S two times with one request ID | `accepted`, then `duplicate` with the same task ID | AC2 |
| E18 | C6 failure state | Config S; the flag names the keyword manifest; second case: no flag | `keyword_discovery_requires_explicit_proposal_scope`, exit 1, no task row | AC2 |
| E19 | C3 hostile input | Config S; the flag names an absent file; second case: a file with the text `{` | `invalid_offline_route`, exit 1, no task row, no path in the output | AC2 |
| E20 | C6 callers | Config S; `save-proposal … --offline-manifest examples/synthetic/json-manifest.json`; second case: `smi-review` with the same flag | `incompatible_route_mode`, `routes.brightdata_keyword`, as installed | AC2 |
| E21 | C6 callers | A file whose own `[offline]` `manifest` is `json-manifest.json` with the simulated keyword route enabled; `inspect-proposal`; second case: Command C with no flag | `incompatible_route_mode` | AC2 |
| E22 | C2 pair | An admitted live keyword task; `run-live-discovery-task` with Config P, which records no operation or source-use authorization | Exit 0, status `waiting`, no outcome, reason `live_operation_authorization_required`, `resumable` true. No HTTP request (installed) | AC2 |
| E23 | C4.5 documented commands | Walkthrough W as written, on the date of the test run | `usable_update`, one published post with `published_at` 2026-10-03 | AC3 |
| E24 | C6 era | Walkthrough W again in the same workspace with new request IDs | `no_usable_update`, no new publication | AC3 |
| E25 | C8 fixture realism | Schedule `Asia/Seoul`, `daily_at` 09:00, lookback 7, query `sunscreen review`, clock 2026-10-04T03:00:00Z; second case: a new workspace and the clock 2026-12-29T04:00:00Z | `usable_update` with one post; second case: `no_usable_update` with 0 posts | AC3 |
| E26 | C4 doc drift | SHA-256 of `keyword-discovery-response.json` | `4b2447e0cf5d5a72969277b1fb79a8f7a4deefb34a405a5cd44317aea09c8955` | AC3 |
| E27 | C1 text | D1 stub schedule, zone `Asia/Seoul`, EN | `Day start: 2026-10-04 00:00:00 (Asia/Seoul)` and `Day end: 2026-10-05 00:00:00 (Asia/Seoul)` | AC4 |
| E28 | C1 text | The same in KO | `하루 시작: 2026-10-04 00:00:00 (Asia/Seoul)` and `하루 끝: 2026-10-05 00:00:00 (Asia/Seoul)` | AC4 |
| E29 | C1 text | Zone `UTC`; second case: zone `Factory`, which the browser refuses; EN and KO | The value ends with `(UTC)`. The second case also shows the installed zone note | AC4 |
| E30 | C2 composition | DR3 order: one running, one stale, then stopped-on, stopped-off, stopped-on, stopped-on ("on" and "off" are the schedule switch) | Four switch lines: running; stale; `Yes (Stopped)` with its time and `3 stopped instances in this list`; `No (Stopped)` with its time and no count text | AC4 |
| E31 | C2 order | Two stopped instances with the switch on, in the DR3 order: start 12:00 with the last record 12:00; start 09:00 with the last record 18:00 (UTC) | One line with the count 2. It shows 18:00 UTC in the zone of the screen | AC4 |
| E32 | C2 composition | The DR3 order stopped-on, stopped-off, stopped-on; second case: stopped-on, stale, stopped-on | Two lines in each case. The first line is stopped-on with the count 2 | AC4 |
| E33 | C3 hostile input | Two instances with the state `paused`; second case: two stopped instances with the switch value `"yes"` | One line for each instance, with no count text. First case: the state is `Unknown value`, KO `알 수 없는 값`. Second case: the switch is `Stored value cannot be read`, KO `저장된 값을 읽을 수 없음` | AC4 |
| E34 | C6 state | E30; then DR3 gives no answer for longer than the stale bound of the screen while the other reads continue | The running line also shows "last recorded". The groups and the counts are the same | AC4 |
| E35 | C2 composition | E30, health panel | Six `[data-runtime-instance]` blocks | AC4 |
| E36 | C1 text | E30 in EN, then a change of the locale to KO | The count text is `이 목록의 중지된 인스턴스 3개`, and the labels are in KO. No `{` in the text | AC4 |
| E37 | C4.1 | Each row of the table "Documents" | The file has the new statement | AC5 |
| E38 | C2 pair | Command C with a file as Config S that has `enabled = true` and no `mode` key | Exit 0, `accepted`, `scope.route` is `fixture-json` | AC2 |
| E39 | C2 order | Command C with no file; then the same command and request ID with Config S; then Config S with a new request ID | `accepted`; `task_request_conflict`, exit 1, no new task row (installed); `accepted` | AC2 |
| E40 | C2 composition | DR3 with 20 stopped instances with the switch on, `instance_count` 25 and `instances_truncated` true | One switch line with `20 stopped instances in this list`. The health panel has 20 blocks and its installed fields `Instance count: 25` and `More instances exist: Yes`, KO `인스턴스 수: 25` and `더 많은 인스턴스가 있음: 예` | AC4 |
| E41 | C3 hostile input | Three stopped instances with the switch on, in the DR3 order: a last record that cannot be read; a last record 18:00; a last record 08:30 (UTC). Second case: two such instances, both with a last record that cannot be read | Two lines: `last recorded at Stored value cannot be read` with no count text; then 18:00 UTC in the zone of the screen with the count 2. Second case: two lines with this unreadable text and no count text. In KO the text is `마지막 기록 시각: 저장된 값을 읽을 수 없음` | AC4 |

## Documents

| File | New text states |
| --- | --- |
| `docs/user-guide.md` section 2.2 | The migration also installs the review packets, the conversations, the preferences, the runtime state and the notifications |
| `docs/user-guide.md` section 4.4 | The command also works with `--config`. The manifest of the flag then replaces the manifest of the file, and the simulated keyword route is not used for this command. A command with another configuration needs a new request ID |
| `docs/user-guide.md` section 24, "File configuration and readiness" | After the sentence "Explicit flags override the corresponding file fields": the exception of AC2 |
| `docs/user-guide.md` section 12.2 | The expected outcomes of Walkthrough W (AC3) |
| `docs/user-guide.md` section 14 | The expected outcome of a schedule over the bundled corpus, and the link to section 12 (AC3) |
| `docs/tasks.md`, "Local operation" | The rule of AC2 |
| `docs/evaluation.md`, "Operational result-review packets" | `smi-ingest migrate` installs the two review tables. The tool keeps its own `migrate()` call |
| `docs/local-review.md`, "D1 screen" | The shared switch line for stopped instances. The health panel keeps each instance |

`docs/development.md` and `src/smi_review/configuration/AGENTS.md` do not change. Their rule for explicit flags stays true, and the exception of AC2 is in `docs/tasks.md` and in the guide.

## Interfaces touched

- `src/smi_ingestion/cli.py`: the command `migrate`.
- `src/smi_review/configuration/entrypoints.py`: `effective_config`.
- `src/smi_review/static/client/catalogs.mjs`: four label texts and one new key in EN and KO for the count.
- `src/smi_review/static/client/discovery.mjs`: the switch lines of `renderActivation`.
- No table definition, API route, reply, configuration key, error code or fixture changes.

## Existing tests that change

None. The rows get new files under `tests/` and `tests/client/`. These installed tests reach the change and stay unchanged:

- `tests/test_pilot_configuration.py:447-457` (`incompatible_route_mode`), `:290` (the overrides and the digest), `:309` (`submit-campaign-task` with `--config`) and `:833` (`migrate` with no database gives `database_error`).
- Tests that run the command `migrate`: `tests/test_costs.py`, `tests/test_runtime_cli.py`, `tests/test_publications.py`, `tests/test_knowledge.py`, `tests/test_s29_notifications.py`, `tests/test_discovery_docs.py`, `tests/test_operator_commands.py`, `tests/test_conversation_retention.py`, `tests/test_pilot_retrieval.py`, `tests/test_s20_docs.py` and `tests/test_task_docs.py`.
- `tests/test_graph_pages.py:1073` (the command is additive) and `:1829` (the table count of the data model).
- `tests/client/discovery.test.mjs:126,272,284` (the switch lines), `:197` (the day bounds), `:331` (E88, the "last recorded" text), and `tests/test_discovery_parity.py:200` (the labels).
- `tests/test_decisions_retirement.py:110` and `tests/test_monitoring_planning.py:323,350`. They install the review tables for a fixture that does not use the command.
- `tests/test_s22_docs.py:309-315` pins `docs/development.md`. D1 does not change that document.

## Out of scope

- The layout, the separators and the long lists of the demo list (D1 §Out of scope).
- A tool that makes a corpus with other dates, and a change of the lookback bounds.
- The health rows of the monitoring screen M1 and the blocks of the health panel.
- A migration at the server start.
- The mode check of `save-proposal` and `smi-review`.

## Risk flags

- **Order of the build**: after S28, M2 part B and L1.
- **Shared files with S28**: `catalogs.mjs`, `docs/user-guide.md`, `docs/tasks.md`, `docs/local-review.md`.
- **Shared files with M2 part B**: `catalogs.mjs`, `docs/user-guide.md`, `docs/local-review.md`.
- **Shared files with L1**: `catalogs.mjs`, `docs/tasks.md` and `docs/user-guide.md`.
- **Not shared**: `cli.py`, `entrypoints.py`, `discovery.mjs`, `docs/evaluation.md`.
- **Document checks**: `tests/test_s24_docs.py` and `tests/test_s29_docs.py` read the new sentences of the documents. The words "every", "never", "both" and "always" can make them fail.
- **Route version**: with Config S and no `--offline-route-version`, the task records the version `offline-keyword-v1` of the file. This is the installed rule for a file with the route disabled.
