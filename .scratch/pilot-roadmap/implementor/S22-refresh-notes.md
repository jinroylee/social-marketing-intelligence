# S22 refresh notes

Ticket: S22-refresh (contract only). The contract is `.scratch/pilot-roadmap/contracts/S22-contract.md`. The code is at `53b63288`, with S18, S19, S20, S21, S26 and S30 installed. This ticket changes no product code and no tests.

The drift report is `reviews/S22-drift.md` in the control checkout. The evidence column gives the file and line at `53b63288`.

## Step 1: drift items D01 to D17

| Item | Old text | New text | Evidence |
|---|---|---|---|
| D01 base | Status: "Checked against `d51020e7`; ... same as at `4a3df164` (S18, S19 and S20 installed; S21 planned, not installed)" | "refreshed against `53b63288` (S18, S19, S20, S21, S26 and S30 installed)", plus the separate line "base: set by the coordinator at implement time." No SHA is invented. | `git log` HEAD `53b63288` |
| D02 M1 reasons | "`MonitoringReads` keeps 15 routes and 54 reasons" | "keeps 15 routes and 53 reasons" | `monitoring_reads.py:81` (`len(M1_REASONS)` is 53); `tests/test_s20_monitoring_routes.py:100`; `tests/test_s20_client_display.py:104`; `MonitoringReads(...).routes()` gives 15 |
| D03 routes, tables | (the drift report says no drift) | The code is different from the report now. See N01, N02 and N03 below. | `tests/test_s20_monitoring_limits.py:203` is `== 16`; `tests/test_task_reads_http.py:485` is `== 9`; tables are 98 |
| D04 `window_readable` | Interfaces: "`window_readable` and `body_readable` do not change" (no word about the S20 r1 change) | Interfaces and the "Readable capture" definition: `window_readable` already refuses a damaged member `captured_at`, `published_at` or `imported_at`. The new predicate adds the other fields. The choice to compose `window_readable` is question Q1. | `src/smi_monitoring/recent/documents.py:46-57` |
| D05 `read_window_in_transaction` | Risk flag 1: "At `d51020e7` they save the row for a value with a wrong type and raise an unnamed exception for a value that cannot be decoded" | New Interfaces bullet "Reads that give text": the read uses `as_text=True`, so the damaged-window decision uses `snapshot(connection).window(...)`. Risk flag 1: at `53b63288`, `promote` raises `EvidenceError` `invalid_recent_x_time` for a time that Python cannot hold and publishes a 5,000-digit integer as digits. The wrong-type case keeps "at `d51020e7`, and not run again". | `recent/store.py:392`, `:407`; `tests/test_s20_retirement.py:146-158`; `promotion/store.py:51` |
| D06 `read_alert` | Context owner: no statement about the source of damage | "IC1, IR1 and IR2 find damage through `assessment(moment, id)` ... not through `read_alert`, which gives text" | `alerts/store.py:295`, `:354`, `:388-394`; `semantic/store.py:212`, `:270`, `:318`; `context/store.py:47-50` |
| D07 semantic damaged time | Alert owners: "`SemanticAlerts` handles a damaged capture time as an input that cannot be read, so its read does not raise." Risk flag "Semantic owner: at `d51020e7`, `SemanticAlerts.read_alert` raises `TypeError` ..." | Both removed. New AC1 bullet: MR8 and `read_alert` give `usable` false and `current_support` `unavailable` for such a time, with no purge. New AC4 bullet: IR2 tests the alert windows for damage before it takes the alert state as lost support, so the state is `unreadable`, not `withheld`. Risk flag 3 notes that `_read` stores the flag when the alert is not `usable`. | `tests/test_s20_monitoring_reads.py:388-402`; `context/store.py:102-106` |
| D08 entries 19 to 21 | "These 17 entries are the list of S22-Q2." with entry 18 only | A new table with entries 19, 20 and 21 (S22-Q2c), and the count line "S22 changes 21 existing test entries (17 of S22-Q2, entry 18, entries 19 to 21 of S22-Q2c)" | see D09, D10, D11 |
| D09 `test_s20_recent_owner.py` | Listed as "expected without change" | Entry 19: remove the `recent_views` import; each `recent_views.window` assertion goes to the window view over MR5 or to the shell; the owner assertions stay. The "without change" row now excludes entry 19. | `tests/test_s20_recent_owner.py:15`, `:320`, `:335`, `:353` |
| D10 `test_s20_retirement.py` r1 tests | Not in the contract | Entry 20: fixture `alerts`, the C3 and C4 page tests go to the shell, MR5, MR8, IR1 and IR2; the `/inbox` assertions stay | `tests/test_s20_retirement.py:104`, `:114`, `:125` |
| D11 promotion pin | Not in the contract | Entry 21: promote the digits capture before the time is damaged; the time case raises `StateUnreadable` in place of `EvidenceError` `invalid_recent_x_time`; no assertion is removed. See the note below. | `tests/test_s20_retirement.py:146-158` |
| D12 "expected without change" | "(read at `d51020e7`, not run for this plan)" | "(read at `53b63288`, not run for this plan; \"stays\" means unchanged from the S22 base)" | the S20 r1 edits are at the current head |
| D13 legacy render base | Parity header "Legacy render at `4a3df164`"; E93 "at the base commit" | "Legacy render at the S22 base"; E93 "at the S22 base commit (the base line above)". E154 needs no text change: it names no SHA. P04 and P98 already name the topic link. | contract lines of P04 and P98 |
| D14 stale doc lines | AC16 had no line list | AC16 names `docs/local-review.md:771` and `docs/user-guide.md:880` as lines that S22 rewrites, and keeps the phrases pinned by `test_user_guide_states_m1_pages_not_retired_pages`. E37 includes these lines. | `docs/local-review.md:771` (the report said 646; S21 added the MR10 section above it); `docs/user-guide.md:880`; `tests/test_s20_docs.py:145` |
| D15 caller rule | Promotion owner bullet: no caller rule | "The promotion owner stays the one caller of `recent.read_window_in_transaction(` ... The context owner and `investigation_reads.py` ... use `snapshot(connection)`." | `tests/test_s20_docs.py:155-165` |
| D16 client reducer | AC10: "Each adds one history entry." | Adds: a receipt that opens a view makes no second read of that key (R13 of M1, `receiptRead` and `openedSeq`); effect handlers get `(effect, effects)` | `static/client/monitoring.mjs:420-421`, `:588`, `:610-617` |
| D17 MR2, display | (no drift) | No change. All plan-notes reuse names still exist (scripted check of each name in its file). | `implementor/S22-plan-notes.md` reuse table |

Where the code differs from the drift report:

- D03: the report says "no drift". S21 added MR10 and S26 and S30 added more governed calls and a table, so the counts changed (N01 to N03).
- D14: the `docs/local-review.md` line is 771, not 646.
- D11: the report proposes "change the expected reason, no assert removed". In the test, both captures are damaged before the first `promote`. Under S22-G6 a damaged window refuses every selection, also a capture that is not damaged. So the digits promotion must come before the time damage. The digits case stays readable: `marked_loads` marks only the long number inside `acquisition`, and `acquisition` stays an object with a string `route` and a boolean `synthetic` (`src/smi_ingestion/stored_json.py:56-75`).

## Step 2: new drift since S20

| Item | Old text | New text | Evidence |
|---|---|---|---|
| N01 route count | Entry 18: "`/monitoring/`: 15 → 21" | "16 → 22 (... the 16 include MR10 of S21)" | `tests/test_s20_monitoring_limits.py:203` |
| N02 governed-call scan | "`tests/test_task_reads_http.py:485-488` count 7 → 8" | "`:485-489` count 9 → 10; add `smi_review/investigation_reads.py` to the path set" | `tests/test_task_reads_http.py:485-489` (the set has `history_reads.py` and `learning_reads.py`) |
| N03 table count | Risk flag, E36 and the "without change" row: "97" | "98", with the three pins in the row | `tests/test_conversation_docs.py:41`; `tests/test_graph_pages.py:1836`; `tests/test_s20_docs.py:140`; `docs/data-model.md:27` |
| N04 route union | "add the six S22 routes to the union and the count" | "add an `S22_ROUTES` set ... beside `S20_ROUTES`, `S21_ROUTES`, `S26_ROUTES` and `S30_ROUTES` (lines 431–432)" | `tests/test_decisions_commands.py:424-434` |
| N05 static files | "`tests/test_graph_screen.py`, `STATIC_FILES` add the three new client modules" | "`tests/test_graph_screen.py:468`, `STATIC_FILES` add the three new client modules to the 39 files" | `tests/test_graph_screen.py:468-480` |
| N06 composition | "`InvestigationReads` registers beside `MonitoringReads`"; "`smi_review/http.py` (three client modules)" | "beside `MonitoringReads` and `HistoryReads`"; "three client modules in `BUNDLED_ASSETS`" | `tests/test_graph_screen.py:486` imports `BUNDLED_ASSETS`; `src/smi_review/AGENTS.md` `history_reads` paragraph |
| N07 overlap | "Overlap: S21 changes `monitoring.mjs`, `app.py`, `http.py`, the catalogs and three of the tests below. The ticket that merges second adds both changes." | "Shared files of S21, S26 and S30: these tickets are installed. S22 adds to ... and keeps each S21, S26 and S30 entry. ... S22 does not change `navigation.json`." | `navigation.json:45-51` (prefix `/monitoring`) |
| N08 out of scope | "The history chart of S21" | "A change of the S21 history chart (MR10, `history_reads.py`, the `monitoring-history*.mjs` modules)" | `tests/test_graph_screen.py:476` |
| N09 `docs/development.md` | "at `d51020e7`" | "at `53b63288`" (checked: no sentence about the five pages, investigation or promotion) | `git grep` in `docs/development.md` |

Checked with no change needed:

- Each `tests/...::test_...` name in the contract exists (scripted). `test_e105…` and `test_e52…` are prefixes of `tests/test_s20_enablement.py:37` and `tests/test_s20_docs.py:125`.
- The files of AC16 exist. Row T27 is at `docs/implementation-spec.md:84`. ADR 0021 and ADR 0022 exist. `tools/registry_literal_exceptions.toml` exists.
- Parity rows P59 and P80 exist in `tests/client/monitoring-parity.test.mjs`. `tests/client/monitoring-harness.mjs` still builds the stub routes in `routes()` and exposes `setup({server, command, ...})`.
- The monitoring client modules (`monitoring.mjs`, `monitoring-display.mjs`) still have each name of the plan-notes reuse table. The S21 modules `monitoring-history*.mjs` are not in the S22 reach.
- `M2_REASONS` has 17 codes. Five of them are also in the 53 `M1_REASONS` (`monitoring_window_not_found`, `monitoring_state_unreadable`, `invalid_monitoring_request`, `invalid_monitoring_cursor`, `monitoring_operator_required`). The contract keeps them as shared codes; S22 adds no code to `M1_REASONS`. Checked by import of `M1_REASONS`.

## Out of the ticket scope (for the coordinator)

- The holdout files (`s22B_support.py` constants `HASH_BASE` and `CONTRACT_BASE`, the UNCHANGED and ALLOWED_PY lists, `s22B_parity.py:679`) need the same base and entries 19 to 21. This ticket is contract-only, so it does not touch them.
- The plan notes `implementor/S22-plan-notes.md` still list `sync`, `openRead` and `monitoringEvent`. The names exist. The `open` handler signature is now `(effect, effects)`; the contract AC10 records this.

## Questions

### Q1: does the damaged-window predicate compose `window_readable`?

`window_readable(window)` (`recent/documents.py:46`) gives false for more than the contract definition of a damaged window. It also refuses a damaged `window_start`, `window_end` or `imported_at` of the window row, a missing or damaged `coverage.collection_status`, and a whole `configuration`, `coverage` or `acquisition` document that cannot be read. The contract says: "A damaged value in the `coverage` or the `acquisition` of the window row does not make the window damaged." The volume owner refuses an assessment with this same predicate (`alerts/store.py:269`, `:312`), and the history owner uses it (`history/store.py:288`).

- Option A: compose `window_readable(recorded_window(window))` and add the capture fields. The definition of a damaged window then also includes the three window times, `collection_status` and a whole unreadable document. One damage rule for MR8, MR10, IC1 and IC2.
- Option B: keep the contract definition. The new predicate uses only the member time check of `window_readable` and its own checks. IC1 and IC2 then accept a window that the volume owner refuses.

Recommendation: Option A. It gives one rule for each owner, and a single damaged number inside `coverage` or `acquisition` still does not make the window damaged (`recorded_window` drops it). If the coordinator takes A, the "Damaged window" definition gets the sentence: "The predicate composes `window_readable(recorded_window(window))`; a damaged window time, `coverage.collection_status` or a whole document that cannot be read also makes the window damaged."
