# D1 contract gaps

Read-only examination of `contracts/D1-contract.md` against the brief, the constraints and the code at `d643c671` (coordinator branch) and `79efeaa4` (`integration/pilot-roadmap`, S28).
"S28:" before a path means the text of the S28 branch. Other line numbers are of the coordinator branch.
Short paths: `discovery` is `src/smi_review/static/client/discovery.mjs`, `catalogs` is `src/smi_review/static/client/catalogs.mjs`, `entrypoints` and `settings` are files of `src/smi_review/configuration/`, `runtime` is S28: `src/smi_runtime/store.py`, `guide` is S28: `docs/user-guide.md`.
M2 part B and L1 are not merged. Their effect is not examined.
No database test ran. One Python probe of `PilotConfig` and `compose` ran without a database. One Node probe read the display schema. All other results are from reading.

## 1. Gaps

| Gap | Catalog class or 'new' | Concrete input | Expected output per brief or code (cite file:line) | Why reachable |
| --- | --- | --- | --- | --- |
| G1 | C2.2, C8.4 | Instance A: start 09:00, stop 18:00. Instance B: start 12:00, stop 12:00. Both have the switch on | B is first in the DR3 order, because the order is `started_at DESC` (`runtime:62`). By AC4 the shared line shows 12:00. The time 18:00 of A is then not in the activation panel. D1 §R4 says "no instance state is hidden"; the health panel still shows it. E31 cannot find a wrong rule: its first time, 09:00, is also the newest time. Decide between the first and the newest time, and give the instances of E31 times where the two rules differ | `smi-runtime tick` can run while `smi-runtime run` runs. Each one records its own instance (guide:121). |
| G2 | C2.5, C6.1 | Command C with a file that has `[routes.brightdata_keyword]` `enabled = true` and no `mode` key | The route is simulated: the default of `mode` is `simulated` (`settings:142`). By AC2 the result is `accepted`. `effective_config` edits the raw document (`entrypoints:58`), where the `mode` key is absent. A test of the raw value `"simulated"` misses this file. The probe shows that this file gives `incompatible_route_mode` now. No row has it | `tests/test_pilot_configuration.py:451` uses this exact form. |
| G3 | C8.4 | E33, second case: two stopped instances with the switch value `"yes"` | The expected cell is wrong. The switch is a FLAG. A value that is not a boolean gives the *unreadable* text, `Stored value cannot be read` (`catalogs:10877-10878`, `:2663`). The *unknown* text, `Unknown value`, is only for a code outside its map. It is correct for the first case (`paused`) | The row itself is the input. A stored JSON value can have a wrong type. |
| G4 | C8.1 | E32: DR3 order stopped, running, stopped | DR3 cannot give this order. It puts each running instance before all others (`runtime:149`). The reachable cases are stopped-on, stopped-off, stopped-on, and stopped-on, stale, stopped-on. Use one of these. E30 also does not give the position of the stopped instance with the switch off, so it does not prove grouping of instances that are not adjacent | An operator changes the runtime components and changes them back. |
| G5 | C6.8, C8.4 | E34: "DR3 of E30, older than the stale bound" | An old `checked_at` in the DR3 stub changes nothing. The screen compares the clock with the time when the client received the last good DR3 answer (`discovery:588`, `:673`). Also, elapsed time alone does not draw the panel again. A DR1, DR3 or capability result does (`discovery:182`, `:669`, `:682`, `:687`). State the input as "DR3 gives no answer for more than the bound while the other reads continue", or "DR3 fails", as the installed E88 does | The row cannot pass with the literal input. |
| G6 | C8.1 | E6: "the same workspace" is E3: setup, sample import, one campaign | An import does not publish. A recommendation then has no candidate, and the shortlist has an empty selection (`src/smi_campaigns/store.py:472-476`). LC3 refuses an empty selection with `review_result_support_unavailable_or_empty` (`src/smi_review/quality/store.py:227`). Publication of source support only can also give an empty selection, because the criteria need caption interpretations (guide:423). State the input: the sample is published with its caption interpretations, and the shortlist has at least one selected candidate | The row as written does the documented steps of guide 4.1 and 4.3 only. |
| G7 | C6.9 | Command C with no file, then the same command and request ID with Config S | `task_request_conflict`, exit 1. The request digest includes the route version (S28: `src/smi_tasks/store.py:92-109`). It is `offline-fixture-v1` with no file and `offline-keyword-v1` with Config S. E17 covers only two equal commands. The new text of guide 4.4 says that the command "also works with `--config`". It must tell the reader to use a new request ID, or the reader gets the conflict | Guide 4.4 has the literal request ID `guide-task-1`. |
| G8 | C6.5, C4.8 | `smi-ingest migrate` on a database from before S13, or with an expired source policy | AC1 says that the command "changes no row, column, constraint or index of another table". The installed migration does change them. It adds columns, replaces checks (S28: `src/smi_tasks/schema.sql:78-92`, `src/smi_costs/schema.sql:105-106`) and adds event rows (S28: `src/smi_tasks/schema.sql:115`, `:172`). It also purges retrieval rows of an expired policy (`src/smi_ingestion/db.py:27-30`, `src/smi_ingestion/retrieval/lifecycle.py:35-38`). E7 has the correct limit: a schema that the installed command made. Put the same limit in AC1: "D1 adds no other change" | The guide tells the reader to migrate after each schema change (guide:69). |
| G9 | C8.4 | E22: a live keyword task, `run-live-discovery-task`, Config P with no authorization | "The installed refusal" is not a value, and the command does not refuse. The task goes to `waiting` with the reason `live_operation_authorization_required` and `resumable` true. No HTTP request occurs, and the exit code is 0 (S28: `src/smi_tasks/worker.py:510-512`; S28: `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:48-55`). A test that expects exit 1 fails | The row itself is the input. |
| G10 | C2.8 | 25 stopped instances with the switch on | DR3 gives 20 instances at most, with `instance_count` 25 and `instances_truncated` true (`runtime:15`, `:149`). The shared line says 20. AC4 says "in the list", but no row has more than 20, and the text of the count is not given. A text such as "20 stopped instances" is then false for the workspace. The health panel has the text "Showing {shown} of {count} instances." (`catalogs:2751`) | Each `smi-runtime tick` adds one stopped instance. |
| G11 | C8.4 | E30 and E36: the count text in EN and in KO | The contract gives literals for the two day labels, but none for the new count key. E30 says only "the count 3". A test must take the text from the implementation. Give the EN and KO text, its place in the line and its behavior for the count 1 (no text) | Each operator with two or more stopped instances sees it. |
| G12 | C8.3 | E3 and AC1: the closed list "Screens" | D1 §R1 says "each screen that the guide names". The list omits screens that the guide names: `/monitoring/topics/KEY`, `/monitoring/semantic-assessments`, `/monitoring/engagement-assessments`, `/monitoring/semantic-shift-assessments`, `/campaigns/ID/dataset-comparison`, `/investigations/ID`, `/insights/ID`, and the detail pages of proposals, tasks, inbox events, costs, answers, publications and query results. By reading, no table of these pages is absent after the setup. The gap is in the proof, not in a known failure | Guide:572, 600, 907, 942, 1048-1100. |

## 2. Rows that are correct at the code

- **E1, E9, E10**: correct with one call of `app.reviews.migrate()`. Its two statements are `CREATE TABLE IF NOT EXISTS`.
- **E2**: correct. S28 has 114 `CREATE TABLE` statements in 26 files. By reading, only `src/smi_review/quality/schema.sql` has no caller in `smi-ingest migrate`.
- **E5**: `configuration_required` with the reason (`src/smi_review/conversation_reads.py:91`).
- **E7**: correct for its input. See G8 for the text of AC1.
- **E8**: correct. The tool calls the same `migrate()`, so the tables are equal.
- **E12, E13, E15 to E19**: correct with the change of AC2. The scope gets `selection_policy` only for keyword adapters. The abbreviation gives the same explicit destination. An absent file and the text `{` give `invalid_offline_route` with no path. The adapter check comes before the first insert.
- **E14**: the probe confirms that `compose` accepts `enabled = false` and `mode = "provider"` with the fixture manifest.
- **E20, E21**: `incompatible_route_mode` for `routes.brightdata_keyword`.
- **E23, E24**: the corpus has one record that matches the query, the subject and the interval of the bundled proposal. Its date is 2026-10-03. Walkthrough W has fixed dates, so the date of the run has no effect.
- **E25**: correct for a `daily_at` of 12:00 or earlier. See section 3.
- **E26**: the SHA-256 is equal to the literal on both branches. This check ran.
- **E27, E28, E29**: the value names its zone. For `Factory`, the installed test shows `(UTC)` (S28: `tests/client/discovery.test.mjs:207`).
- **E30**: four lines. **E35**: six blocks.
- **E36**: the locale change writes each label again (`relabel` in `discovery`). See G11 for the text.
- **E37**: a test can observe each row, because each row names a file and a section.
- **E6 and time**: the age of the sample does not empty the result. The default of `max_age_seconds` is no limit. See G6 for the input.

## 3. Texts with two possible readings

- **The number in `data-discovery-switch` after the grouping**: the index of the line, or the index of the first instance in DR3. The installed tests use 0 and 1 for two lines that do not group, so they pass with both.
- **E13, "in a second case with no file"**: the same task cannot run two times to `usable_update`. The second case needs a new workspace or schema.
- **E14, "`accepted` in each case"**: the three cases need three request IDs (see G7), or three workspaces.
- **AC3, "the first run in a workspace"**: the first run of Walkthrough W, or the first publication of this post. If a schedule of section 14 published the post before, the first run of W gives `no_usable_update`.
- **E25**: the row gives no `daily_at`. The clock is 12:00 in Seoul in the first case. A later `daily_at` gives no due occurrence.
- **E34, "older"**: see G5.
- **AC1, "a database that exists"**: a database of the last installed version, or of each older version. See G8.

## 4. Lists that are not complete

**Documents.**

- S28: `docs/development.md:439-444` says that explicit flags override the fields and that `--offline-manifest` maps to `offline`. AC2 adds one more effect of the flag: the simulated keyword route is off. D1 does not change this document, because `tests/test_s22_docs.py` pins it. State this in the contract: the exception is in `docs/tasks.md` and guide 4.4 only, or change the document and the pin.
- Guide:1486 (section 24) has the same rule, "Explicit flags override the corresponding file fields". It is not in the table.
- `src/smi_review/configuration/AGENTS.md` describes the overrides of `effective_config`. It is not in the table.
- S28: `docs/evaluation.md:131` says that Python callers call `migrate()` one time. The table names this section. The new text must also agree with this sentence and with guide:1457, which says that the tool migrates on each action. Both stay correct.

**Tests that reach the change.** The list says that no installed test changes. By reading, this is correct. These tests also reach the changed code and are not in the list:

- `tests/test_pilot_configuration.py:309` runs `submit-campaign-task` with `--config`. It is the nearest installed test to Command C. It has no keyword route.
- `tests/test_pilot_configuration.py:290` (override rules and digest) and `:833` (`migrate` without a database gives `database_error`).
- Tests that run the command `migrate`: `test_costs.py`, `test_runtime_cli.py`, `test_publications.py`, `test_knowledge.py`, `test_s29_notifications.py`, `test_discovery_docs.py`, `test_operator_commands.py`, `test_conversation_retention.py`, `test_pilot_retrieval.py`, `test_s20_docs.py`, `test_task_docs.py`.
- `tests/client/discovery.test.mjs`, the test of E88, holds the "last recorded" text that E34 uses.
