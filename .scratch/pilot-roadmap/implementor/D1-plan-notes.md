# D1 plan notes (implementor)

Status: plan only. No product code, test or tool changed. Written at `74027cf0`. The contract is `contracts/D1-contract.md`.

I reproduced each fact at the installed code with probes in a scratch copy outside the repository. The database probes ran through the managed wrapper. I made no provider call. Then I made a trial change in the same copy. The copy does not have S28, M2 part B or L1. Section 4 has the results.

## 1. Reproduction of the facts

| Fact | Result | Evidence |
| --- | --- | --- |
| F1 review tables | Reproduced, with one correction | After `smi-ingest migrate`, 112 of the 114 tables of `src/**/*.sql` exist. The two absent tables are `operational_review_packets` and `operational_review_records`. The pages `/learning` and `/campaigns/ID/planning` answer 200, because they are shells. Their reads answer 503 `unavailable` with the reason null: `/learning/packets`, `/learning/packets/ID` and `/learning/campaigns/ID`. The operator thus sees an unavailable screen. After `reviews.migrate()`, the first and third read answer 200 |
| F2 route mode | Reproduced | With a simulated keyword route: `{"status": "failed", "code": "incompatible_route_mode", "prerequisite": "routes.brightdata_keyword"}`, exit 1. With no file, with the route disabled and with a provider route: `accepted` |
| F3 corpus dates | Reproduced | Schedule with lookback 7. Clock 2026-10-04: `usable_update`, one post. Clock 2026-12-29: window 2026-12-21 to 2026-12-28, `no_usable_update`, 0 posts |
| F4 label | Reproduced in EN and KO | `Day start (UTC): 2026-10-04 00:00:00 (Asia/Seoul)` and `하루 시작 (UTC): 2026-10-04 00:00:00 (Asia/Seoul)`. The label is correct only when the zone of the screen is UTC |
| F4 repeated line | Reproduced | Six instances give six lines `Schedule component of each runtime instance: …`. Two stopped instances with an equal heartbeat give two equal lines. Others differ only in the "last recorded" time |

Two limits of the brief text:

- The guide already states that a seven-day scope "can correctly return no matches" (section 14). The defect is that it gives no path to a result.
- Three other reads also answer 503 after the setup: `/conversations`, `/conversations/ID` and `/conversation-turns/ID`. Their code is `configuration_required`, because conversation storage is off in the default configuration. No table is absent. (Q1)

## 2. Answers to the points that the ticket names

- **Migration commands.** `smi-ingest migrate` is the only general command (`src/smi_ingestion/cli.py:214-228`). It calls 11 owners. `tools/operational_quality.py` calls the review owner on each action. The server start does not migrate. The tests call the command or single owners. The documents name only `smi-ingest migrate`.
- **One command for all tables.** Yes. One more call, `app.reviews.migrate()`, closes the gap. The SQL has only `CREATE TABLE IF NOT EXISTS`. Row E2 compares the tables with the SQL files, so a later owner cannot be forgotten in the same way.
- **Partial or repeated migration.** The review tables were the only difference in an existing database. The rows, columns, constraints and indexes of the other tables were equal. A second run changed nothing. With one review table removed, the command made it again.
- **The check `incompatible_route_mode`** (`src/smi_review/configuration/composition.py:157`). It runs only for an enabled simulated keyword route. It protects one rule: a simulated keyword route runs only the keyword corpus, not supplied references. It does not examine a provider route.
- **Files that pin the corpus dates.** The response file, the digest in the manifest, the proposal window, guide sections 12.1 and 14. `tests/test_pilot_configuration.py:452` uses the bundled manifest but no date. Many tests make their own corpus.
- **Time zones on `/schedules`.** Each time value shows in the accounting zone and names it. With a zone that the browser refuses, the value shows in UTC with a note. Only the two day-bound labels name a zone.
- **Runtime rows.** The reply has the running instances first, then the others by newest start, at most 20 or all running ones. The activation panel gives one line for each. The health panel gives one block for each, with its ID.

## 3. Design and options that I did not take

- **AC2.** `effective_config` turns the simulated keyword route off for one invocation of `submit-campaign-task` with an explicit flag. `submit_campaign` accepts only `fixture-json` manifests, so the keyword route has no use in this command. `compose` stays unchanged. A refusal with a hint is the other option of R2. It is weaker: without `--config`, the operator loses the database, workspace and evidence folder of the file, and the command has no workspace flag.
- **AC2, relax `compose`.** This changes the check for the server and for each command. I do not recommend it.
- **AC3.** A frozen corpus with true dates cannot be in a lookback of at most 30 days on each date. New dates in the file would be false, or the capture time would be in the future. A walkthrough with an explicit window has no such limit.
- **AC4, group in the API.** The reply is also the input of M1 and of the health panel. The grouping is a display rule, so it stays in the client.
- **Migration at the server start.** ADRs and the guide state that the start does not migrate.

## 4. Trial change

- The change was one line in `cli.py`, four lines in `entrypoints.py`, the labels and one key in `catalogs.mjs`, and a grouping step in `discovery.mjs`.
- The probes of E1 to E5, E7, E9 to E12, E14 to E21, E23 to E25, E27 to E30, E32, E33 and E35 gave the expected output. E7, E10, E14 and E21 are covered in part or by an equivalent state. E13 ran with the file and in one case with no file.
- Not run: E6, E8, E22, E26, E31 with its exact order, E34, E36 and E37.
- `tests/test_pilot_configuration.py`, `tests/test_runtime_cli.py` and `tests/test_discovery_docs.py` passed together with the first probes (121 passed). A selection of the discovery, CLI, operator, document and graph migration tests passed (64 passed, 180 not selected).
- Client tests: 42 of 48 files passed. Six files did not finish in the time that I gave them, so they have no result: `schedule-form`, `graph-state`, `monitoring-form`, `investigation-form-shift`, `learning-form` and `learning-screen`. The trial does not change the modules that they are named for. Some of them examine many event orders and have long time limits.
- The full suite and `tools/check.py` did not run.

## 5. Questions

**D1-Q1. Which 503 answers must the setup remove?**
- A (recommended): the 503 `unavailable` answers of absent tables. The conversation reads keep 503 `configuration_required`, because the operator turns storage on in the file.
- B: turn conversation storage on by default. This saves the questions of users with no decision of the operator.

**D1-Q2. Does the command of fact 2 work, or does it refuse with a hint?**
- A (recommended): it works. The simulated keyword route is off for this one invocation.
- B: it refuses, and the output names the command without `--config`. That command uses another configuration.

**D1-Q3. Which walkthrough shows a result on each date?**
- A (recommended): the proposal walkthrough of guide section 12, with its explicit window. Section 14 states the empty result and sends the reader there. Documents only.
- B: a tool that writes a copy of the synthetic corpus with dates near today. The scheduled path then also shows a post. This is a new feature, and its dates are invented. The brief excludes new features.
- Note: with A, the `/schedules` path itself still gives no post after the lookback leaves October 3. If R3 means that path, R3 and "no new feature" cannot both be true, and the owner must select B or change R3.

**D1-Q4. How does the line of a day bound state its zone?**
- A (recommended): the label has no zone, and the value names it. This is the form of each other time on the screen. No installed test changes.
- B: the label also names the zone of the value, for example `Day start (Asia/Seoul)`. This is the literal text of R4. The zone then shows two times in one line, and the protected test `tests/test_discovery_parity.py:200` needs an edit.

**D1-Q5. Where do the stopped instances share a line?**
- A (recommended): in the activation panel only. The health panel keeps one block for each instance, because each block has its own ID and times.
- B: also in the health panel, with a control that opens the blocks. This is a new control.

## 6. Small points

- `docs/development.md` says that `--offline-manifest` maps to `offline`. This stays true. The exception of AC2 goes to `docs/tasks.md` and the guide, because `tests/test_s22_docs.py` pins `docs/development.md`.
- With Config S, the task of Command C records the route version `offline-keyword-v1` of the file. A file with the route disabled gives the same value today. I propose no change.
- For an absent or damaged manifest, the output with Config S has the code `invalid_offline_route` and no `prerequisite` key. This is the output with no file today.
