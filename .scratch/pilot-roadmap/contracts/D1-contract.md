# D1 contract

Lane: standard (no new table, API route, credential or live path; one command, one screen and documents. The configuration check of a live route does not change).

Status: before the plan gate. A text with the mark (Qn) has the recommended answer to question n of `implementor/D1-plan-notes.md`. An answer that differs changes the text.

base: set by the coordinator at implement time, after S28, M2 part B and L1. "Installed" means the state at that base. Line numbers are of `74027cf0`.

Source spec: `briefs/D1-operator-defects.md`, cited as "D1 §F1 to §F4" (facts) and "D1 §R1 to §R4" (requirements).

## Objective

An operator who follows the user guide on a new local database gets screens that answer, a campaign task command that works with a configuration file, a walkthrough with a result on each date, and a `/schedules` screen that states its times and its stopped instances clearly.

## Definitions used by this contract

- **Setup**: the commands of `docs/user-guide.md` section 2.2 on an empty schema. The only migration command is `smi-ingest migrate`.
- **Review tables**: `operational_review_packets` and `operational_review_records`.
- **Screens**: `/`, `/campaigns/ID/planning`, `/learning`, `/learning/packets/ID`, `/schedules`, `/tasks`, `/inbox`, `/costs`, `/proposals`, `/monitoring/topics`, `/knowledge/questions`, `/knowledge/search`, `/knowledge/graph`, `/investigations/new`, and `/readiness`.
- **Config S**: a version 1 file with `[offline]` `manifest` = the bundled `keyword-discovery-manifest.json`, `version` = `offline-keyword-v1`, and `[routes.brightdata_keyword]` `mode = "simulated"`, `enabled = true`. **Config P**: the same file with `mode = "provider"`.
- **Command C**: `smi-ingest [--config FILE] submit-campaign-task CAMPAIGN_ID --brief-id BRIEF_ID --purpose TEXT --request-id ID --offline-manifest examples/synthetic/json-manifest.json`.
- **Walkthrough W**: the commands of `docs/user-guide.md` sections 12.1 and 12.2 with the bundled proposal and the bundled keyword manifest.
- **Switch line**: one `[data-discovery-switch]` line of the activation panel of `/schedules`.

## Acceptance criteria

### AC1 — One setup command (D1 §R1)

- `smi-ingest migrate` also installs the review tables. The output stays `{"status": "migrated"}`.
- After the command, the schema has each table that a `CREATE TABLE` statement of a tracked `src/**/*.sql` file names.
- After the setup, no screen answers 503, and no registered `GET /api/v1` read answers 503 `unavailable`.
- The three conversation reads keep 503 `configuration_required` with the reason `conversation_persistence_disabled` when the file has no `[conversations]` storage (Q1).
- On a database that exists, the command adds only the tables that are absent. It changes no row, column, constraint or index of another table. A second run changes nothing.

### AC2 — The campaign task command with a configuration file (D1 §R2)

- Command C with Config S gives `accepted` and a task with the route `fixture-json` (Q2).
- The rule applies only when the command is `submit-campaign-task`, the operator gives `--offline-manifest` explicitly, and the keyword route of the file is enabled and simulated. For this invocation the keyword route is then not enabled. The file and all other commands keep their behavior.
- `compose` keeps the check `incompatible_route_mode`. A provider route keeps each of its gates and results.

### AC3 — A walkthrough with a result on each date (D1 §R3)

- The guide states the expected outcome of Walkthrough W: the first run in a workspace gives `usable_update` with one published post. An equal later run gives `no_usable_update`.
- Section 14 states that a schedule over the bundled corpus gives `no_usable_update` when its lookback does not include 2026-10-03. It sends the reader to Walkthrough W for a result on each date (Q3).
- The bundled corpus, its manifest, its digest and its proposal do not change.

### AC4 — The day bounds and the stopped instances (D1 §R4)

- The labels of `day_start` and `day_end` name no time zone: EN `Day start` and `Day end`, KO `하루 시작` and `하루 끝`. The value names its zone, as each other time of the screen does. Each of the two lines thus states exactly one zone, and it is the zone of its value (Q4).
- Stopped instances with an equal schedule switch value share one switch line. The line shows the switch value, the stopped state, the number of these instances in the list, and the "last recorded" time of the first of them in the DR3 order (the newest start) (Q5).
- One stopped instance alone keeps its installed line. Each running instance, each stale instance and each instance with an unreadable state or switch value keeps its own line.
- The health panel keeps one block for each instance. The DR3 reply does not change.

### AC5 — Documents

- The documents of the table "Documents" state the new behavior. No document tells the reader to do a separate migration of the review tables.

## Edge cases

| Row | Catalog class | Input (concrete) | Expected output | AC |
| --- | --- | --- | --- | --- |
| E1 | C7 real entry | Empty schema; `smi-ingest migrate` | Exit 0, `{"status": "migrated"}`, both review tables exist | AC1 |
| E2 | C5 registry drift | Tables named in all tracked `src/**/*.sql` files, compared with the tables after E1 | The two sets are equal | AC1 |
| E3 | C7 real entry | Setup, the sample import and one campaign; GET of each screen through `compose` | No 503 | AC1 |
| E4 | C7 real entry | The same workspace; each registered `GET /api/v1` route, with a valid ID or an unknown UUID | No 503 `unavailable`. `/learning/packets` and `/learning/campaigns/ID` give 200 | AC1 |
| E5 | C2 composition | The same workspace, no `[conversations]` table; `GET /api/v1/conversations` | 503 `configuration_required`, reason `conversation_persistence_disabled` | AC1 |
| E6 | C7 real entry | The same workspace with one generated current-KB shortlist; LC3 exports a packet | A receipt. `/learning/packets` lists the packet | AC1 |
| E7 | C6 era | Schema that the installed command made, with rows; the new command | The review tables are new. The rows, columns, constraints and indexes of all other tables are equal | AC1 |
| E8 | C6 era | Schema where `tools/operational_quality.py` made the review tables, with one packet and one record | Both rows are equal after the command | AC1 |
| E9 | C2 order | The command two times | The schema and all rows are equal after the second run | AC1 |
| E10 | C6 partial state | Only `operational_review_packets` exists | The command adds `operational_review_records` | AC1 |
| E11 | C2 order | The server starts before the command; then the command; then `GET /api/v1/learning/packets` with no restart | 503 before, 200 after | AC1 |
| E12 | C7 real entry | Command C with Config S | Exit 0, `accepted`, `scope.route` is `fixture-json` | AC2 |
| E13 | C7 real entry | `run-offline-task` for the task of E12, with Config S and in a second case with no file | `completed`, `usable_update` for the first equal input of the workspace | AC2 |
| E14 | C2 pair | Command C with no file; with Config S and `enabled = false`; with Config P | `accepted` in each case, as installed | AC2 |
| E15 | C2 pair | Config S with a valid `[offline.selection]` table | `accepted`. The task scope has no `selection_policy` | AC2 |
| E16 | C1 text | Config S and the abbreviation `--offline-man` | The same result as E12 | AC2 |
| E17 | C2 order | Command C with Config S two times with one request ID | `accepted`, then `duplicate` with the same task ID | AC2 |
| E18 | C6 failure state | Config S; the flag names the keyword manifest; second case: no flag | `keyword_discovery_requires_explicit_proposal_scope`, exit 1, no task row | AC2 |
| E19 | C3 hostile input | Config S; the flag names an absent file; second case: a file with the text `{` | `invalid_offline_route`, exit 1, no task row, no path in the output | AC2 |
| E20 | C6 callers | Config S; `save-proposal … --offline-manifest examples/synthetic/json-manifest.json`; second case: `smi-review` with the same flag | `incompatible_route_mode`, `routes.brightdata_keyword`, as installed | AC2 |
| E21 | C6 callers | A file whose own `[offline]` `manifest` is `json-manifest.json` with the simulated keyword route enabled; `inspect-proposal`; second case: Command C with no flag | `incompatible_route_mode` | AC2 |
| E22 | C2 pair | An admitted live keyword task; `run-live-discovery-task` with Config P, which records no operation or source-use authorization | The installed refusal. No HTTP request | AC2 |
| E23 | C4.5 documented commands | Walkthrough W as written, on the date of the test run | `usable_update`, one published post with `published_at` 2026-10-03 | AC3 |
| E24 | C6 era | Walkthrough W again in the same workspace with new request IDs | `no_usable_update`, no new publication | AC3 |
| E25 | C8 fixture realism | Schedule `Asia/Seoul`, lookback 7, query `sunscreen review`, clock 2026-10-04T03:00:00Z; second case: clock 2026-12-29T04:00:00Z | `usable_update` with one post; second case: `no_usable_update` with 0 posts | AC3 |
| E26 | C4 doc drift | SHA-256 of `keyword-discovery-response.json` | `4b2447e0cf5d5a72969277b1fb79a8f7a4deefb34a405a5cd44317aea09c8955` | AC3 |
| E27 | C1 text | D1 stub schedule, zone `Asia/Seoul`, EN | `Day start: 2026-10-04 00:00:00 (Asia/Seoul)` and `Day end: 2026-10-05 00:00:00 (Asia/Seoul)` | AC4 |
| E28 | C1 text | The same in KO | `하루 시작: 2026-10-04 00:00:00 (Asia/Seoul)` and `하루 끝: 2026-10-05 00:00:00 (Asia/Seoul)` | AC4 |
| E29 | C1 text | Zone `UTC`; second case: zone `Factory`, which the browser refuses; EN and KO | The value ends with `(UTC)`. The second case also shows the installed zone note | AC4 |
| E30 | C2 composition | DR3 with one running, one stale and three stopped instances with the switch on, and one stopped instance with the switch off | Four switch lines: running, stale, one line with the count 3, one stopped line with the switch off and no count | AC4 |
| E31 | C2 order | The stopped instances of E30 have heartbeats 09:00, 09:00 and 08:00 UTC in the DR3 order | The shared line shows 09:00 in the zone of the screen | AC4 |
| E32 | C2 composition | The order stopped, running, stopped (both stopped with the switch on) | Two lines, in the order of the first instance of each line | AC4 |
| E33 | C3 hostile input | Two instances with the state `paused`; second case: two stopped instances with the switch value `"yes"` | One line for each instance, with the installed unknown text | AC4 |
| E34 | C6 state | DR3 of E30, older than the stale bound of the screen | The running line also shows "last recorded". The groups are the same | AC4 |
| E35 | C2 composition | E30, health panel | Six `[data-runtime-instance]` blocks | AC4 |
| E36 | C1 text | E30 in EN, then a change of the locale to KO | The count text and the labels are in KO. No `{` in the text | AC4 |
| E37 | C4.1 | Each row of the table "Documents" | The file has the new statement | AC5 |

## Documents

| File | New text states |
| --- | --- |
| `docs/user-guide.md` section 2.2 | The migration also installs the review packets, the conversations, the preferences, the runtime state and the notifications |
| `docs/user-guide.md` section 4.4 | The command also works with `--config`. The manifest of the flag then replaces the manifest of the file, and the simulated keyword route is not used for this command |
| `docs/user-guide.md` section 12.2 | The expected outcomes of Walkthrough W (AC3) |
| `docs/user-guide.md` section 14 | The expected outcome of a schedule over the bundled corpus, and the link to section 12 (AC3) |
| `docs/tasks.md`, "Local operation" | The rule of AC2 |
| `docs/evaluation.md`, "Operational result-review packets" | `smi-ingest migrate` installs the two review tables. The tool keeps its own `migrate()` call |
| `docs/local-review.md`, "D1 screen" | The shared switch line for stopped instances. The health panel keeps each instance |

## Interfaces touched

- `src/smi_ingestion/cli.py`: the command `migrate`.
- `src/smi_review/configuration/entrypoints.py`: `effective_config`.
- `src/smi_review/static/client/catalogs.mjs`: four label texts and one new key in EN and KO for the count.
- `src/smi_review/static/client/discovery.mjs`: the switch lines of `renderActivation`.
- No table definition, API route, reply, configuration key, error code or fixture changes.

## Existing tests that change

None. The rows get new files under `tests/` and `tests/client/`. These installed tests reach the change and stay unchanged:

- `tests/test_pilot_configuration.py:447-457` (`incompatible_route_mode`).
- `tests/test_graph_pages.py:1073` (the command is additive) and `:1829` (the table count of the data model).
- `tests/client/discovery.test.mjs:126,274,284` (the switch lines), `:196` (the day bounds), and `tests/test_discovery_parity.py:200` (the labels).
- `tests/test_decisions_retirement.py:110` and `tests/test_monitoring_planning.py:323,350`. They install the review tables for a fixture that does not use the command.
- `tests/test_s22_docs.py:309-315` pins `docs/development.md`. D1 does not change that document.

## Out of scope

- The layout, the separators and the long lists of the demo list (D1 §Out of scope).
- A tool that makes a corpus with other dates, and a change of the lookback bounds (Q3).
- The health rows of the monitoring screen M1 and the blocks of the health panel (Q5).
- A migration at the server start.
- The mode check of `save-proposal` and `smi-review`.

## Risk flags

- **Order of the build**: after S28, M2 part B and L1.
- **Shared files with S28**: `catalogs.mjs`, `docs/user-guide.md`, `docs/tasks.md`, `docs/local-review.md`.
- **Shared files with M2 part B**: `catalogs.mjs`, `docs/user-guide.md`, `docs/local-review.md`.
- **Shared files with L1**: `docs/tasks.md`.
- **Not shared**: `cli.py`, `entrypoints.py`, `discovery.mjs`, `docs/evaluation.md`.
- **Document checks**: `tests/test_s24_docs.py` and `tests/test_s29_docs.py` read the new sentences of the documents. The words "every", "never", "both" and "always" can make them fail.
- **Route version**: with Config S and no `--offline-route-version`, the task records the version `offline-keyword-v1` of the file. This is the installed rule for a file with the route disabled.
