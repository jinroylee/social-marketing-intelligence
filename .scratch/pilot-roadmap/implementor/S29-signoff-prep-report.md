# S29 sign-off preparation

State: READY for the human decision. Nothing is installed in the trust store.

- Sign-off head: `2d859aefecbc87d005feaf758ba6f052dfadb7a2` on `integration/pilot-roadmap`. Guard base: `c9907d36323108068d39dfd58f07e2c929d9ffd3`.
- Product code is the code of `d5fb019d3d7a56031ae03653c9a58edddf576cf3`. The sign-off head adds scratch files and one new test file.
- `coord/pilot-roadmap` is not merged. Nothing is pushed.

## Read this first

1. **Four old checks became weaker.** The decisions say that no assertion becomes weaker. New tests now hold these checks, each with a mutation proof. See "Lost checks".
2. **Four facts are dropped.** The new inbox has no equal fact for them. See "Dropped facts". The most important one is D2: for two kinds of damage, the inbox now says "Current support unavailable" where the old page said "cannot be read".
3. **`pyproject.toml` has S29 changes, but the guard gives no line for it.** The manifest cannot cover it. S29-D6 says that the owner approves these lines, so read them below.
4. **The full pytest run is not green on this machine.** It has 7 failures. The ticket names all 7 as failures that occur only on Python 3.14. A full record with the same Python version will also fail in its Python stage, and then `tools/check.py` does not run the changed-line coverage. This occurred in the S27 final record.

## Approval request

- Approval commit: `4c6083344c027334a8dcb2b77ab4c34eedc5fbbe` on the local branch `approval/S29-signoff-2026-12-28`, parent `2d859aefecbc87d005feaf758ba6f052dfadb7a2`, not pushed. It adds only `tools/check_approvals.json`.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S29-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `a224a8bb6d45d7e5d7d566d3428422b7071ab153dadc431b6d0602261484326e`
- Schema: `schema_version` 1, one entry `S29`, the full base SHA, 49 exact paths, no wildcard. Paths and rules come from the guard output. Hashes and modes come from the Git objects of the base and of the sign-off head.
- Total: 143 findings: 13 PROTECTED_CHANGE (P), 55 TEST_CHANGE (T), 75 ASSERTION_CHANGE (A).

| Path | Guard | Change | Decision |
|---|---|---|---|
| `src/smi_monitoring/AGENTS.md` | P 1 | one paragraph: `alert_events.py` holds the shared part of the event ports | contract file list |
| `src/smi_monitoring/alerts/AGENTS.md` | P 1 | one paragraph: `event_refs` and `event_item` | S29-D6 |
| `src/smi_monitoring/engagement/AGENTS.md` | P 1 | the same two methods | contract file list |
| `src/smi_monitoring/semantic/AGENTS.md` | P 1 | the same two methods | S29-D6 |
| `src/smi_monitoring/semantic/shift/AGENTS.md` | P 1 | the same two methods | contract file list |
| `src/smi_notifications/AGENTS.md` | P 1 | new file: the rules of the notification owner | contract file list |
| `src/smi_notifications/CLAUDE.md` | P 1 | new link to `AGENTS.md` (mode 120000) | contract file list |
| `src/smi_review/AGENTS.md` | P 1 | `inbox_reads` and the N1 shell replace the old inbox pages | contract file list |
| `src/smi_review/configuration/AGENTS.md` | P 1 | the table `[notifications.email]` | contract file list |
| `src/smi_review/static/client/AGENTS.md` | P 1 | the section of the screen N1 | contract file list |
| `src/smi_runtime/AGENTS.md` | P 1 | the component `notifications` | contract file list |
| `src/smi_tasks/notifications/AGENTS.md` | P 1 | the event port of the task owner | contract file list |
| `tools/registry_literal_exceptions.toml` | P 1 | one entry: the literal `conflict` in `inbox-form.mjs` | T25 |
| `tests/client/discovery-display.test.mjs` | T 1 | see below | T22 |
| `tests/client/discovery.test.mjs` | T 1, A 1 | see below | T32 |
| `tests/test_assistant_enrichment.py` | T 2 | see below | T3 |
| `tests/test_campaign_regeneration.py` | T 2, A 1 | see below | T2 |
| `tests/test_completion_inbox.py` | T 1, A 15 | see below | T1 |
| `tests/test_conversation_docs.py` | T 1, A 1 | see below | T19 |
| `tests/test_decisions_commands.py` | T 1, A 2 | see below | T16 |
| `tests/test_decisions_retirement.py` | T 1, A 4 | see below | T4 |
| `tests/test_graph_pages.py` | T 2, A 2 | see below | T19 |
| `tests/test_graph_screen.py` | T 1 | see below | T17 |
| `tests/test_h5_static_tools.py` | T 1, A 2 | see below | T20 |
| `tests/test_quantitative_alerts.py` | T 1, A 3 | see below | T5 |
| `tests/test_runtime_acceptance.py` | T 1, A 1 | see below | T23 |
| `tests/test_runtime_docs.py` | T 1, A 1 | see below | T13 |
| `tests/test_runtime_health.py` | T 1, A 1 | see below | T12 |
| `tests/test_runtime_tick.py` | T 3 | see below | T14 |
| `tests/test_s19_live_volume.py` | T 1, A 2 | see below | T7 |
| `tests/test_s20_docs.py` | T 1, A 1 | see below | T19 |
| `tests/test_s20_retirement.py` | T 2, A 4 | see below | T8 |
| `tests/test_s21_docs.py` | T 1, A 1 | see below | T19 |
| `tests/test_s22_docs.py` | T 2, A 3 | see below | T19, T29 |
| `tests/test_s22_retirement.py` | T 1, A 2 | see below | T9 |
| `tests/test_s23_app_routes.py` | T 4, A 6 | see below | T10 |
| `tests/test_s23_engagement_docs.py` | T 4, A 3 | see below | T27 |
| `tests/test_s24_app.py` | T 7, A 8 | see below | T10 |
| `tests/test_s24_configuration.py` | T 1, A 1 | see below | S29-D2, D5 |
| `tests/test_s24_coverage.py` | T 1 | see below | T30 |
| `tests/test_s24_docs.py` | T 1, A 2 | see below | S29-D2, D5 |
| `tests/test_s24_reads.py` | T 1, A 1 | see below | S29-D2, D5 |
| `tests/test_s24_runtime.py` | T 1, A 1 | see below | S29-D2, D5 |
| `tests/test_s26_client_display.py` | T 1 | see below | T15 |
| `tests/test_s27_docs.py` | T 1, A 1 | see below | T28 |
| `tests/test_s27_signoff_checks.py` | T 1 | see below | S29-D2, D5 |
| `tests/test_semantic_alerts.py` | T 1, A 3 | see below | T6 |
| `tests/test_source_capabilities_api.py` | T 1 | see below | T11 |
| `tests/test_task_reads_http.py` | T 1, A 2 | see below | T31 |

### Two changed files without a guard line

| File | Why the guard gives no line | In the manifest |
|---|---|---|
| `pyproject.toml` | The guard protects only the subtrees `tool.pytest` and `tool.ruff` of this file. S29 changes neither. `docs/development.md` says: "This rule alone does not protect unrelated pyproject sections" | no |
| `tests/test_client_foundation.py` (T26) | S29 only adds one independent test (lines 105-111) and changes no old line. The guard permits independent additions | no |

The manifest must cover exactly the paths and rules that the guard reports. Thus it does not cover these two files, and no question is open.

The S29 changes of `pyproject.toml` (S29-Q0, S29-D6, S29-D7) are:

- `src/smi_notifications` in the wheel packages
- `smi_notifications` in the root packages of the import contracts
- `smi_notifications` in the source list of contract I7
- the new contract I12: the notification owner imports no product package except `smi_ingestion`. It has `allow_indirect_imports = true`.

## Trust entry for the human

Git common directory: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`

Add this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "4c6083344c027334a8dcb2b77ab4c34eedc5fbbe", "manifest_sha256": "a224a8bb6d45d7e5d7d566d3428422b7071ab153dadc431b6d0602261484326e", "decision_id": "S29-signoff-2026-12-28"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory, with the final approval commit. The clone is removed. I did not open the real trust store. Full output: `S29-signoff-prep-evidence/synthetic-verification.log`.

| Case | Exit | Findings |
|---|---|---|
| 1. No approval | 1 | 143 (13 P, 55 T, 75 A) |
| 2. With the approval | 0 | 0 |
| 3. Decision ID revoked | 1 | the same 143; the 13 protected paths are exactly those of the manifest |

## Changed lines of the existing tests

`S29-signoff-prep-evidence/changed-lines.txt` has each changed line with its number and its entry: 37 files, 118 lines removed, 277 lines added. No file is deleted or renamed.

Classes: **R** route call, **T** text source, **S** expected status or code, **C** count or set, **O** other.

Most of the inbox changes have one cause. The address `/inbox` now serves a shell without data. Thus the tests open the reads NR1 to NR3 and the real screen (N1) through the new helper `open_inbox`, in place of the page text.

### Contract entries T1 to T19

| Entry | File | Base lines | Class | Change |
|---|---|---|---|---|
| T1 | `test_completion_inbox` | 54-63, 76-82 | R, T | each text of the page is read from N1. The absent texts are checked on the shell, the reads and the screen |
| T2 | `test_campaign_regeneration` | 110, 111; added 269-272 | R, T | the offer link and the publication link come from the links of N1. The absent texts are also checked on N1 |
| T3 | `test_assistant_enrichment` | 234; added 103, 105 | R, T | the absent texts are also checked on N1. One new line checks that the event opens |
| T4 | `test_decisions_retirement` | 100, 101, 115-117, 122 | R, T | the three links come from N1. A new line checks that no retired address is a link |
| T5 | `test_quantitative_alerts` | 167-169, 180, 181 | R, T | "1 → 4 distinct X posts" became the two labelled counts 1 and 4 |
| T6 | `test_semantic_alerts` | 324-326, 331, 332 | R, T | "Provisional automated" became "provisional automated signal" |
| T7 | `test_s19_live_volume` | 504-507 | R, T | the sentence of the lower bound became four labelled facts |
| T8 | `test_s20_retirement` | 88-91, 189, 190 | R, T, S | two sentences became labelled facts. The text of a damaged value became two named texts |
| T9 | `test_s22_retirement` | 141, 142, 144 | R, T | the links come from NR1 and N1 |
| T10 | `test_s23_app_routes` | 291, 292, 310-314, 346, 347, 366, 367 | R, T, S | the labels, the facts of the sentences and the order of the list |
| T10 | `test_s24_app` | 94, 95, 315, 316, 318, 330, 337, 362, 400, 401, 477 | R, T, S | the same for the semantic shift |
| T11 | `test_source_capabilities_api` | 229 | S | the email row of the readiness: installed, no missing prerequisite. Each other value stays |
| T12 | `test_runtime_health` | 197 | C | the component `notifications` |
| T13 | `test_runtime_docs` | 142 | O | the old sentence about email must now be absent |
| T14 | `test_runtime_tick` | 532, 605; added 515-517, 604, 605 | C | three call sites and one stub owner of `notifications` |
| T15 | `test_s26_client_display` | 195, 197, 198 | C | three digests and counts |
| T16 | `test_decisions_commands` | 436, 437; added 427-429 | C | the six S29 routes |
| T17 | `test_graph_screen` | added 480 | C | three static modules |
| T18 | `test_s20_client_display` | none | | no edit was necessary: the test computes its sets |
| T19 | `test_conversation_docs` 41, `test_graph_pages` 1268 and 1836, `test_s20_docs` 141, `test_s21_docs` 96, `test_s22_docs` 103 | | C | 107 tables became 114 |

### S29-D1 (T20 to T26)

| Entry | File | Base lines | Class | Change |
|---|---|---|---|---|
| T20 | `test_h5_static_tools` | 492, 494, 497 | C | 11 import contracts became 12. The name of the test changed from eleven to twelve |
| T21 | `test_discovery_display` | none | | no edit was necessary |
| T22 | `client/discovery-display.test.mjs` | 34 | C | two leaves for `notifications` |
| T23 | `test_runtime_acceptance` | 76 | C | `notifications` is `disabled` |
| T24 | `test_s26_docs` | none | | no edit was necessary: the count is computed |
| T25 | `tools/registry_literal_exceptions.toml` | added 5 lines | O | one entry for a new S29 file |
| T26 | `test_client_foundation` | added 105-111 | O | one new test |

### S29-D2 and S29-D5 (T27, T28 and the pins of S24 and S27)

| Entry | File | Base lines | Class | Change |
|---|---|---|---|---|
| T27 | `test_s23_engagement_docs` | 16, 17, 124, 127, 128, 134, 135 | C | the component list, 114 tables and two phrases. A list without both optional components must have both "Add" texts |
| T28 | `test_s27_docs` | 102 | C | 114 tables |
| | `test_s24_configuration` 253, `test_s24_reads` 195, `test_s24_runtime` 18 | | C | the component `notifications` |
| | `test_s24_docs` | 275, 277 | C | 114 tables |
| | `test_s27_signoff_checks` | 126-128 | C | three digests and counts |

### S29-D6 (T29, T30), S29-D7 (T31, T32) and S29-D8

| Entry | File | Base lines | Class | Change |
|---|---|---|---|---|
| T29 | `test_s22_docs` | 279, 285, 287, 288 | O | two AGENTS files equal their base after the one S29 paragraph is removed. Each paragraph occurs one time |
| S29-D5, D8 | `test_s22_docs` | 290, 292; added 252-261 | O | `docs/development.md` equals its base after the exact S29 texts are put back |
| T30 | `test_s24_coverage` | 207; added 203-223, 232-238 | O | `test_semantic_alerts.py` equals its base after the two T6 changes are put back |
| T31 | `test_task_reads_http` | 485, 489 | C | 10 governed calls became 11, with `smi_review/inbox_reads.py` |
| T32 | `client/discovery.test.mjs` | 299 | C | 7 components became 8 |

S29-D3, D4 and D9 change no existing test.

## Expected results that changed

| What | Old value | New value | Entry |
|---|---|---|---|
| Installed tables | 107 | 114 | T19, T27, T28, D5 |
| Runtime components | 6 | 7: `notifications` before `maintenance` | T12, T14, T23, T27, D5 |
| Components with a recorded time in the client test | 7 | 8 | T32 |
| Import contracts | 11 (I1 to I11) | 12 (I1 to I12) | T20 |
| Governed read calls | 10 | 11 | T31 |
| API routes | the set of the base | the same set and six S29 routes | T16 |
| Static client files | the set of the base | the same set and three modules | T17 |
| Readiness, email route, `installed` | `false` | `true` | T11 |
| Readiness, email route, `missing_prerequisites` | `["email_transport_uninstalled"]` | `[]` | T11 |
| "Email transport stays uninstalled." in the architecture | present | absent | T13 |
| Stored reasons | 211 | 226 | T15 |
| Client reason keys, `discovery.runtimeReason` | 422 | 452 | T15 |
| Client reason keys, `monitoring.storedReason` | 472 | 502 | T15 |
| The same three sets without `invalid_discovery_checkpoint` | 210, 420, 470 | 225, 450, 500 | S27 check |
| Order of the inbox | by method: volume, semantic, engagement, shift | one list: newest first, then the greatest event ID (AC13) | T10 |
| Text of a damaged value in the inbox | `<unreadable stored json>` | "The current finding of this alert cannot be read." or "Current support unavailable; no current claim" | T8 |
| Text of a shift alert with a damaged `synthetic` flag or a damaged post ID | "Current derived finding cannot be read." | "Current support unavailable; no current claim" | T10, see D2 |

## Lost checks, now in new tests

I edited no existing test for this. The new tests are in `tests/test_s29_signoff_checks.py` (4 tests). The file does not exist at the base.

| ID | Old check | What was lost | New test | Mutations that made it fail |
|---|---|---|---|---|
| L1 | T10: the order of the labels on the page (`test_s23_app_routes.py:312,313`, `test_s24_app.py:315,316`) | weakened: the new lines check the order of the read NR1. The labels of the screen are sorted before the comparison | `test_t10_the_screen_shows_the_items_in_the_order_of_the_read` | M1 |
| L2 | T5, T7, T8, T10: the sentence says that an event occurred ("threshold crossed", "share increased") | weakened: the new lines check only the values | `test_t5_t7_t8_t10_each_alert_item_states_its_method_and_that_the_alert_was_created` | M2, M3 |
| L3 | T13: the architecture makes a statement about email (`test_runtime_docs.py:142`) | reversed: the new line checks only that the old sentence is gone. An architecture without a statement about email would pass | `test_t13_the_architecture_states_the_email_channel_in_place_of_its_absence` | M4 |
| L4 | T15 and the S27 check: the digests of three sets | weakened: a new digest does not show which codes changed. An old code could leave | `test_t15_without_the_new_codes_the_three_sets_equal_the_base` | M5, M6, M7 |

The proof: under each of the 7 mutations, the named test fails. After the restore, the 4 tests pass. Script and output: `S29-signoff-prep-evidence/mutate.py`, `mutations.txt`. No new test shows a product defect.

### Checks that became empty but have a replacement in the same test

The shell of `/inbox` has no data. Thus these old "text is absent" checks can no longer fail on it. The edited test makes the same check on NR1 and N1.

| Old line that stays | Replacement in the same test |
|---|---|
| T2: the loop over `/inbox` and the event page | the N1 content is added to the page text before the checks |
| T5: `'1 → 4' not in page` for `/inbox` | no facts in NR1, and no detection count on N1 |
| T8: the two loops with `'9' * 5000` and `DAMAGED` for `/inbox` | the same texts are checked on the reads and on N1 |
| T4: `href="…"` patterns on the event page | the new line checks each link of N1 |

### Unedited tests that became weaker

The contract says that these two tests stay without a change. Their line checks only status 200. The shell gives 200 for each event ID and for a list that cannot be read.

| Test | Where the check is now |
|---|---|
| `test_conversation_http.py:152`: the event of an enrichment opens | `test_assistant_enrichment.py:105` opens the event of the same type of journey and compares the event ID |
| `test_decisions_retirement.py:52`: `/inbox` opens | each test with `open_inbox` reads the list. `test_s29_parity.py` compares 20 database states with the old pages |

## Dropped facts

| ID | Exact old assertion | N1 now | Contract row |
|---|---|---|---|
| D1 | `SENTENCES['v1'] in page` with "Synthetic sample **matched-age** engagement threshold crossed: median likes 3 → 15." (`test_s23_app_routes.py:347`) | N1 shows "Measured post age". This is the same text as for the newer method version. The inbox no longer shows the difference between the two versions | P17 |
| D2 | `expected in page` with "Retained semantic shift X alert. Current derived finding **cannot be read**." for the cases `synthetic` and `member` (`test_s24_app.py:362`) | N1 shows "Current support unavailable; no current claim". The cases `version` and `judgments` keep "cannot be read" | P18, AC13 |
| D3 | `expected in page` with "Current derived finding unavailable; **original input support was lost**." for the case `withdrawn` (`test_s24_app.py:362`) | N1 shows "Current support unavailable; no current claim". It does not say that the original support was lost | P18 |
| D4 | "**X recent-search sample** volume threshold crossed: 2 → at least 10 distinct X posts" (`test_s19_live_volume.py:506`) and "X recent-search sample young-age engagement threshold crossed" (`test_s23_app_routes.py:347`) | N1 shows "Supplied X sample". It does not say that the sample comes from a recent search | P14, P17 |

The owner messages keep the words of D1 to D4. The tests still check these messages through `notifications(actor)`. The old order by method is not a dropped fact: AC13 replaces it.

## Checks

All at `2d859aefecbc87d005feaf758ba6f052dfadb7a2`. The Python version is 3.14.9.

| Check | Result |
|---|---|
| ruff, `src tests tools` | passed |
| mypy, the 29 changed files of `src` and `tools` | passed |
| mypy, the 52 changed and new files of `tests` (`tools/check.py` does not check these) | 23 errors in 6 files, none in the new test file: 6 in `test_s26_client_display.py` on lines from before S29, 17 in five S29 test files (missing annotations and narrow types) |
| lint-imports | 12 kept, 0 broken |
| check_docs, check_client | passed (5024 keys in EN and KO) |
| Guard | exit 1, 143 findings: 13 P, 55 T, 75 A. The same lines as the record of S29-r2corr. The new tests add none |
| Recorder, label `S29-signoff` | CHECK_FAILED at the guard, as expected without an approval. Run `implementor-20261228193951-70933` |
| Full managed pytest run, serial, one run | exit 1: 11,540 passed, 7 failed, 0 errors, 0 skipped in 11,479 s (3 h 11 min). The 7 failures are known, see below. Run `implementor-20261228194314-75240` |
| Node stage, 48 files | 1,125 passed (931, 74 and 120 in three groups), 0 failed, 0 skipped |

Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2d859aefecbc-1798454396469342000-2865fb55f68f47cf9e0af556b582c9f6.json`

### Failures of the full run

All 7 failures are the known failures on Python 3.14.9. They have the same test IDs as in `S27-final-record-report.md`:

- `tests/test_graph_pages.py::test_e16_undecodable_manifest_state_fails_closed[depth_10000]`
- `tests/test_graph_pages.py::test_e53_e57_unreadable_stored_json_fails_the_whole_page_closed[depth_10000-knowledge_query_results-coverage]`
- `tests/test_role_worktrees_round3.py::test_composed_and_derived_long_paths_keep_unsupported_path[status]`
- `tests/test_task_status.py::test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-phases]`
- `tests/test_task_status.py::test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-resumed_by]`

S29 changed none of these tests. In `test_graph_pages.py` it changed only two table counts, in other tests. I did not run the 7 tests with a different Python version, so the cause is the statement of the ticket and not my measurement.

- No database connection was lost. Thus I ran no file again.
- The intermittent test `test_e12_e19` passed. The test `test_e232`, which needs Acorn, passed.
- No S29 test file has a failure.

## Lessons applied

- IMPLEM-002: each old assertion is listed as kept, carried or dropped.
- IMPLEM-007: each script ran for real, with the refused and the revoked case.
- IMPLEM-017 and IMPLEM-022: each new check has a mutation that makes it fail.
