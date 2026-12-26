# S27-r1 implementation report

Goal: a keyword task records and executes a finite acquisition plan, and a retention withdrawal purges the knowledge copies that tasks built.

Base `4e1fd3027f19a5752535dc59ecb6999ec661068b`. Ticket base `2f598bf80b807cba5cd3233719a988787ff4701a`. Code head `eaca29d0dfdc2b336abffead561375e39f8486e2`. Branch `integration/pilot-roadmap`. No merge of `coord/pilot-roadmap`. No push.

## Answered question (S27-r1-Q1, decision S27-D4)

The contract codes `recorded` and `registered` are also ordinary words in older T1 texts, so the test R4-C9 in `tests/client/tasks.test.mjs` failed. S27-D4 permits two more entries in the map `CODE_WORDS`, as an extension of T8. The edit is lines 661 and 662, after the entry `snapshot`:

```js
  ['recorded', 'EN task.state.published "... is not recorded yet"'],
  ['registered', 'EN task.interpretation.noCatalogs "No registered catalogs"'],
```

No other line of the map changed. An effect of the edit: this test does not find these two words if a screen shows them as raw codes.

## Commits (ticket base to code head, oldest first)

| Commit | Subject |
| --- | --- |
| 010d8d32 | chore(scratch): S27 constraints with the gapmerge decisions |
| ccbb9f88 | test(S27): record keyword tasks and the two Q16 cases with the base code |
| ea9531f3 | test(S27): a failed save keeps the frontier and a live checkpoint with a selection is refused (failing) |
| 50351da5 | fix(S27): a failed save keeps the run frontier; a live checkpoint with a selection is refused (S11-R2-C1, S11-R2-C3) |
| 2918279c | test(S27): the nickname fill cases read the detail step of the plan (failing) |
| ac312b63 | feat(S27): finite acquisition plans execute the broad and the detail step |
| d5640f6d | test(S27): task-built knowledge copies are purged by a call, a command and a fourth stage (failing) |
| 904b17cf | feat(S27): purge the copies of task-built knowledge runs after a retention withdrawal |
| 7bb4ddbf | test(S27): plan preparation, execution, stop classes, moves and bounds |
| f7f9d828 | test(S27): support comparison, recovery and tasks from before S27 |
| 4d8aa256 | test(S27): the plan reads, the step comparison and the task screen section |
| f0162cdc | feat(S27): the task screen shows the acquisition plan |
| b073f52e | test(S27): the documents, the module boundaries and the installed table count |
| ebd4b9c5 | docs(S27): acquisition plans, ADR 0028, the ERD and the owner instructions |
| f8c1d901 | docs(S27): the refused checkpoint includes one with no phase |
| 87386173 | fix(S27): the plan catalog uses the client constant for the shared code word |
| ff410496 | test(S27): each concurrent task gets the broad reply of its own target |
| 7b6c4a2f | docs(S27): the dictionary heading counts the three plan tables |
| a8a9dac2 | fix(S27): the task read gives its connection to the plan read |
| eaca29d0 | test(S27): recorded and registered are ordinary words of older task texts (S27-D4) |

## What changed

- `src/smi_tasks/plans/` (new): `codes.py`, `store.py`, `__init__.py`, `schema.sql` (three tables), `AGENTS.md`, `CLAUDE.md`.
- `src/smi_tasks/worker.py`, `store.py`, `status.py`, `discovery/history.py`, `lineage/__init__.py`, `supplementation/__init__.py`: the worker executes the plan; TR2 and the task read have `plan` in place of `supplementation`; one more failure code; `ProfileSupplementation` is removed.
- `src/smi_ingestion/runner.py`, `support/reader.py`, `cli.py`, `adapters/tiktok_keyword/__init__.py`: D6 (a failed save keeps the frontier; a checkpoint with a selection is refused), `known_pairs`, `reconcile-knowledge --task-runs`.
- `src/smi_knowledge/store.py`, `src/smi_runtime/runtime.py`: `reconcile_support_runs` and the fourth maintenance stage.
- `src/smi_review/static/client/tasks.mjs`, `catalogs.mjs`: the section "Acquisition plan", its display schema and its EN and KO texts.
- Documents of AC17, ADR 0028, the ERD and the dictionary.

## Evidence for each AC

Each row has a test whose name holds the row number, or a named range. P1 to P7 are in `tests/client/task-plan.test.mjs`. E152 and E153 are the installed suites that the contract names.

| AC | Rows | Tests |
| --- | --- | --- |
| AC1 | 25 | `test_s27_plans.py` (moves E167–E180, digests), `test_s27_docs.py` (E154, E155, E219), `test_s27_legacy.py` |
| AC2 | 12 | `test_s27_plans.py`, `test_s27_recovery.py` |
| AC3 | 24 | `test_s27_plans.py`, `test_s27_recovery.py`, `test_s27_checkpoints.py` |
| AC4 | 39 | `test_s27_plans.py`, `test_s27_avoidance.py`, `test_supplementation.py` |
| AC5 | 25 | `test_s27_avoidance.py` |
| AC6 | 18 | `test_s27_reads.py`, `test_s27_recovery.py` |
| AC7 | 21 | `test_s27_recovery.py`, `test_s27_legacy.py`, `test_s27_plans.py` |
| AC8 | 10 | `test_s27_plans.py`, `test_s27_recovery.py` |
| AC9 | 10 | `test_s27_plans.py`, `test_s27_avoidance.py` |
| AC10 | 18 | `test_s27_legacy.py` with recorded rows of the base code in `tests/fixtures/s27/` |
| AC11 | 30 | `test_s27_reads.py`, `test_s27_legacy.py`, `test_task_status.py` |
| AC12 | 17 | `task-plan.test.mjs`, `tasks.test.mjs`, `test_task_parity.py`, `test_s27_reads.py` |
| AC13 | 13 | `test_s27_reconcile.py` |
| AC14 | 10 | `test_s27_reconcile.py`, `test_runtime_tick.py`, `test_runtime_maintenance.py` |
| AC15 | 5 | `test_s27_checkpoints.py` |
| AC16 | 9 | `test_s27_checkpoints.py`, `test_s27_reads.py` |
| AC17 | 6 | `test_s27_docs.py`, `tools/check_docs.py` |
| AC18 | 5 | `test_s27_docs.py`, `test_s27_legacy.py`, the installed suites |

E214 uses stubs for the five kinds of task in the client test. The owner reads of the same kinds are in `test_s27_reads.py` and `test_s27_legacy.py`.

## Existing test lines that changed (old lines → new lines against the base)

- `tests/client/tasks.test.mjs`: 28→28 60→60,4 309→312 316→319 339,4→342,10 345,2→354,2 348→357 350→359,2 352,3→362,3 355,0→366 649,0→661,2
- `tests/h3_registry_scan.py`: 77→77 
- `tests/test_conversation_docs.py`: 41→41 
- `tests/test_discovery_display.py`: 233→233 
- `tests/test_graph_pages.py`: 1268→1268 1836→1836 
- `tests/test_pilot_configuration.py`: 487→487 
- `tests/test_runtime_docs.py`: 24,0→25 110→111 114,2→115,3 
- `tests/test_runtime_health.py`: 260→260 
- `tests/test_runtime_maintenance.py`: 138→138 
- `tests/test_runtime_tick.py`: 517,0→518 598→599 
- `tests/test_s20_docs.py`: 140→140 
- `tests/test_s21_docs.py`: 96→96 
- `tests/test_s26_client_display.py`: 195→195 197,2→197,2 
- `tests/test_source_selection_live.py`: 304→304 317→317 
- `tests/test_supplementation.py`: 73,3→73,3 103,2→103,2 142→142 173,2→173,2 198→198 209→209 212→212 236→236 238→238 241→241 257→257 275→275 298,3→298,3 314→314 317,2→317,2 331,3→331,3 358→358 383→383 398→398 
- `tests/test_task_callers.py`: 44→44 
- `tests/test_task_parity.py`: 34→34 186→186,2 214,0→216,7 284,23→292,3 308,15→296,14 368,0→356 383→371,7 391,4→385,5 408,2→403,8 423,2→424,3 
- `tests/test_task_reads_http.py`: 19→19 
- `tests/test_task_status.py`: 197→197 544,0→545,8 551,0→560 554,0→564,10 569,2→588,3 577→597,2 603,2→624,3 606,2→628,2 618→640 624,2→646,3

T1 is `test_supplementation.py`, T2 `test_pilot_configuration.py`, T3 `test_source_selection_live.py`, T4 `test_task_callers.py`, T5 `test_task_parity.py`, T6 `test_task_reads_http.py`, T7 `test_task_status.py`, T8 `client/tasks.test.mjs`, T9 `h3_registry_scan.py`, T10 `test_runtime_tick.py`, T11 `test_runtime_maintenance.py`, T12 `test_runtime_docs.py`, T13 the four table-count files, T14 to T16 `test_runtime_health.py`, `test_discovery_display.py` and `test_s26_client_display.py`.

Two points for the reviewer of these lines:

- The contract gives the counts 107, 211, 422 and 472 for a tree that has S22 to S24. This tree does not have them. The counts here are 101 tables, 209 stored reasons, 418 runtime reasons and 468 monitoring reasons. The writer that merges second must set the sums.
- The guard reports one `PARAMETER_CHANGE` at `tests/test_task_status.py:602`. T7 names it: the damaged lists of G23 are added to the parameters, and each old value stays.

## Protected paths that changed

`AGENTS.md` of `smi_tasks`, `smi_tasks/supplementation`, `smi_tasks/discovery`, `smi_ingestion`, `smi_ingestion/adapters/tiktok_keyword`, `smi_knowledge`, `smi_runtime`, `smi_review`, `smi_review/static/client`, and the new pair `src/smi_tasks/plans/AGENTS.md` and `CLAUDE.md`. These are the nine files and the one pair of the Risk flags.

## Checks at the code head

Code head `eaca29d0dfdc2b336abffead561375e39f8486e2`, unless a line names a different commit. After `a8a9dac2` only `tests/client/tasks.test.mjs` changed (and this report and the summary). Python 3.14.9.

- **Recorder** (`tools/check_record.py --base 4e1fd302… --label S27-r1b`): exit code 1, `CHECK_FAILED` at the approval guard, as the ticket expects. The record is valid. The recorder did not start the Python stage or the Node stage. Record: `.scratch/pilot-roadmap/harness/check-records/eaca29d0dfdc-1798297994324507000-1c8478bff8254bda8eadb05aa87df989.json`. It has 115 diagnostics: 56 `ASSERTION_CHANGE`, 47 `TEST_CHANGE`, 1 `PARAMETER_CHANGE` and 11 `PROTECTED_CHANGE`. They name only the files of T1 to T16 and the instruction files above. The earlier record at `a8a9dac2` (label S27-r1, 114 diagnostics) is superseded.
- **Ruff** on `src`, `tests` and `tools`: passed. **mypy** on the 15 changed Python files of `src/` and `tools/`: no issues. **import-linter**: 11 contracts kept, 0 broken. **`tools/check_docs.py`**: passed. **`tools/check_client.mjs`**: passed.
- **Node suite**: 869 tests, 869 passed, 0 failed. `tests/client/tasks.test.mjs` alone: 23 of 23 passed. Before the S27-D4 edit, at `ff410496`, 868 passed and 1 failed (R4-C9).

### Full pytest runs (two of two used)

| Run | Code | Passed | Failed | Errors | Managed run |
| --- | --- | --- | --- | --- | --- |
| 1 | `ff410496` | 9005 | 9 | 6 | `implementor-20261226184751-62546` |
| 2 | `a8a9dac2` | 8969 | 9 | 44 | `implementor-20261226214444-29651` |

**No full run is green.** The causes are:

- Seven failures in each run are the known Python 3.14.9 failures: `test_graph_pages.py` (2), `test_task_status.py` (4) and `test_role_worktrees_round3.py` (1).
- Run 1 found one S27 defect: `test_c6_data_model_count_and_dictionary_match_installed_tables`. The heading of the dictionary gave 15 tables and the section has 18. `7b6c4a2f` corrects it. The test passed after that, also in run 2.
- All other failures and errors have one message: "server closed the connection unexpectedly" from the database port. Run 1: `test_e12_e19` failed and 6 errors came in `test_discovery_rows.py`. Run 2: `test_e12_e19` and `test_e10_e12_journey_list_…` failed, and 44 errors came in `test_discovery_rows.py` (6), `test_research_reads.py` (7), `test_research_retirement.py` (3), `test_review.py` (26) and `test_workspace_inspector.py` (2).

### Reruns of the files that lost the connection

| Files | Code | Result |
| --- | --- | --- |
| `test_discovery_rows.py` | `7b6c4a2f` | 23 passed, 1 failed, 5 errors (same message) |
| `test_discovery_rows.py` | content of `a8a9dac2`, before the commit | 28 passed |
| `test_discovery_rows.py` | `a8a9dac2` | 23 passed, 1 failed, 5 errors (same message) |
| `test_research_reads.py`, `test_research_retirement.py`, `test_review.py`, `test_workspace_inspector.py` | `a8a9dac2` | 199 passed |
| the twelve suites that read `docs/data-model.md` | `7b6c4a2f` | 625 passed, 2 failed (known, Python 3.14.9) |
| the S27 suites and the task read suites | content of `a8a9dac2`, before the commit | 672 passed, 4 failed (known, Python 3.14.9) |

Each test that lost the connection has at least one pass on the content of `a8a9dac2`.

### `test_e12_e19` stays intermittent

The ticket lists this test as flaky. It passed one time and failed one time alone on the same code. It reads 100 tasks after each of 198 saves, and each task read opens some connections.

- S27 made this worse. The plan read opened one more connection for each task read. `a8a9dac2` removes that connection. Measured for one scheduled task: 4 connections before, 3 after. The other connections of the read are the ones of the base code.
- The test failed in the same way before S27: the record `abd984c62c62-1798191838864904000-…` in the control checkout has the same test, the same line and the same message.
- Probable cause, not proved: the number of new connections in a short time is too high for the local port range or for the Docker port of the database. I did not find why the later files of run 2 also lost the connection. I did not run this test on the base code.

## Failures that I found and fixed before the handoff

- The plan catalog had the plain key `unavailable` two times. That word is an API code, and the registry test refuses it. The catalog now uses the client constant (`87386173`).
- The two-call test of E195 gave broad replies in the order of arrival, so it failed when the second task was first. Each task now gets the reply of its own target (`ff410496`). Ten repeats passed.
- The dictionary heading in `docs/data-model.md` did not count the three new tables (`7b6c4a2f`).
- The plan read opened one more database connection for each task read (`a8a9dac2`).

## Known limits

- All provider traffic is simulated. This work establishes no live readiness and no quality for marketers.
- Two tasks with one target at the same time can each pay for one profile request. The cost ceiling bounds the spend. The contract accepts this.
- The Python stage ran on Python 3.14.9. The known failures that are not from S27 are listed above.
- No full run is green, and `test_e12_e19` stays intermittent. The two permitted full runs are used.

## Lessons applied

IMPLEM-007 and IMPLEM-014 (the documented commands run as written, E148). IMPLEM-008 (the retired-text, writer and import scans read the real tree). IMPLEM-010 (`--task-runs` and `check_steps` refuse before a database use or a write). IMPLEM-015 and IMPLEM-017 (each row maps to a named test). IMPLEM-016 (tasks from before S27 have their own rows and recorded fixtures). IMPLEM-019 (E56 and E82 were found in a last sweep of rows with no name). IMPLEM-020 (pages of 500 observations and the cap of 100 references have rows above the cap). IMPLEM-021 and IMPLEM-023 (one function gives each stop class, and the read and TR2 use the same step projection). IMPLEM-022 (the expected digests and counts are literals).

## Gate fix 1

Decisions S27-D5 and S27-D6. Code head `f8e53694`. The sections above describe `eaca29d0` and are not changed.

| Commit | Subject |
| --- | --- |
| f8e53694 | fix(S27): a legacy step takes its decision from its state; the task guide names the full purge command (S27-D6) |
| 9080c911 | chore(scratch): S27 gate fix 1 contract lines, constraints copy and plan note |

The commit `9a0db91c` (S29 gap merge, scratch files only) is between `f1de998f` and `f8e53694`.

**Files.**

- `src/smi_tasks/plans/store.py:372`: `legacy_step` uses `decision_of(state)`. It does not copy the saved decision.
- `src/smi_tasks/plans/__init__.py:197-199`: the import of a legacy document still refuses a saved `decision` that is not `retrieve`, `stop` or null. Before the fix, the copied value did this check. Without the line, a task with such a document would make a profile request.
- `docs/tasks.md:974`: the sentence names `smi-ingest reconcile-knowledge --task-runs [--limit N]`. A second sentence says that the command without a limit purges all copies. `tests/test_runtime_docs.py:117` (T12) needs the short form, and that test did not change.
- `contracts/S27-contract.md`: one line in AC5 and in AC8 (S27-D5), the row E54, AC10 and AC11 (S27-D6), and the command in the documents list. `implementor/S27-plan-notes.md`: one line. `reviews/S27-constraints.md`: copy of the control checkout.

**Test lines.** Only files that S27 added:

- `tests/test_s27_legacy.py:191-201`, `test_ac11_the_decision_of_a_legacy_step_comes_from_its_state`: 30 cases, six states with five saved decisions, through the owner read and TR2. 22 cases failed before the fix. A state that no old document can have (`planned`, an unknown state) gives the unreadable marker.
- `tests/test_s27_legacy.py:161-165`, `test_e101_a_document_with_a_damaged_decision_makes_no_profile_request`: 2 cases. They passed before the fix and keep the refusal.
- `tests/test_s27_docs.py:37`: the phrase of the row E144 is the full command. It failed before the fix.

**S27-D5 against the code.** A temporary test, now removed, gave these results. The code agrees.

| Case | Outcome and failure code |
| --- | --- |
| request limit 1 | `partial_update`, `request_limit_reached` |
| record limit 1, page limit 1 | `partial_update`, `record_limit_reached` |
| detail reply HTTP 500 | `partial_update`, `supplementary_source_failure` |
| empty detail reply | `partial_update`, `normalization_failed` |
| matching task is number 101 and the knowledge search returns the match | `field_already_supported` |

The case "match is number 101" in `tests/test_s27_avoidance.py:177` stays. It removes the match from the knowledge search first, so the scan limit applies.

**Checks.**

- Focused tests, on the code of `f8e53694`: the eight S27 suites, `test_supplementation.py`, `test_task_status.py`, `test_tasks.py`, `test_runtime_docs.py`, `test_discovery_docs.py`, `test_h3_docs_freshness.py` and `test_h3_registries.py`: 1372 passed, 4 failed. The four failures are the known Python 3.14.9 cases `depth-10000` of `test_task_status.py`.
- Some of these files needed a second run. In four runs the database port closed connections ("server closed the connection unexpectedly"), and 44 to 426 tests of a run had an error. Each affected file passed when it ran in a smaller group. Between 1,400 and 5,100 local connections were in the state TIME_WAIT at that time. The cause is not proved.
- `tools/check.py --static --base 4e1fd302…` and the recorder (label S27-gf1): exit code 1 at the approval guard, as expected. 115 diagnostics as before: 56 `ASSERTION_CHANGE`, 47 `TEST_CHANGE`, 1 `PARAMETER_CHANGE`, 11 `PROTECTED_CHANGE`. The guard stops the run, so the later static stages did not start there. Ruff, mypy on the two changed files, import-linter (11 contracts), `tools/check_docs.py` and `tools/check_client.mjs` passed alone.
- Record: `.scratch/pilot-roadmap/harness/check-records/9080c911c745-1798303991130482000-b261e4ffe3ca46e69d01eb7e40a09e91.json`, valid, source unchanged.
- No client file changed, so no Node test ran. No full pytest run, as the ticket says.
