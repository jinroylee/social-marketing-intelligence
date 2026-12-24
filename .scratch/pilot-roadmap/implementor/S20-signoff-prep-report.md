# S20 sign-off preparation report

Goal: prepare the human sign-off of the S20 protected-path changes and of the edits of existing tests. The product code does not change. I installed no approval. Only the human product owner writes the real trust store.

Ticket base: `cda051a85a061f876919d46fe15d09f1b7a24448`. Start: `git merge --ff-only coord/pilot-roadmap` to `8ce10d9e`.

## Read this first

1. **The 8 protected paths are 7 `AGENTS.md` files and `tools/registry_literal_exceptions.toml`.** The ticket says 8 `AGENTS.md` files. The guard log that the ticket names (`31f95865`) has the same 8 paths, and the S20 contract lists the `.toml` entries, so I continued. No `CLAUDE.md` link changed.
2. **The seventh `AGENTS.md` file is `src/smi_runtime/AGENTS.md`.** S20-Q8 and the contract list six files. This one-sentence edit came with ticket S20-r2corr.
3. **The three docstring edits of round 1 (S20-R1-C8) are in `tests/test_s19_live_volume.py`, `tests/test_s19_live_semantic.py` and `tests/test_s19_r1_proofs.py`.** The ticket names `test_decisions_commands.py`, `test_graph_pages.py` and `test_graph.py`. S20 did not change the last two. The change of the first is an S20-Q8 entry.
4. **Two base assertions became empty** in `tests/test_s19_r1_proofs.py` (base lines 58 and 59). A new test does this check now. See "Lost checks".
5. **Five facts of the old pages are dropped or have another form.** See "Dropped facts".
6. **The one full pytest run is not green.** It has 10 failures and 38 errors. Seven failures are the known Python 3.14 failures. The other 41 tests passed when I ran their five files again. The cause is dropped database connections (partly inferred). See "The full pytest run is not green".

## Commits of this ticket

| Commit | Kind | Change |
|---|---|---|
| `54eaae041ab348926a20f3fb27a29fdbada43621` | step 5 | `test(S20): sign-off lost checks carried on the new screen`: new `tests/test_s20_signoff_checks.py`, three tests at the end of `tests/client/monitoring.test.mjs` (both are S20 files) |
| `58ebc1e2a301d5edd868d6ad022bebe57a94d0b6` | step 1 | the approval commit on `approval/S20-signoff-2026-12-25` (parent `54eaae04`) |
| this report | step 4 | `chore(scratch)` on `integration/pilot-roadmap`, after the approval commit |

The approval commit has the final code and test head as its parent. The report commit comes after it, because the report holds the SHA of the approval commit. The report commit changes only `.scratch/` files.

## Approval request

- Approval commit: `58ebc1e2a301d5edd868d6ad022bebe57a94d0b6` on the local branch `approval/S20-signoff-2026-12-25`. It is not pushed. It adds only `tools/check_approvals.json`. I made it with Git plumbing (`make_approval.sh`), so the branch, the index and the files of the worktree did not change.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S20-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `aec374c57024591a304dee8f495a4221c517df89e5be3a4ef552e209a9eb1783`
- Schema: `schema_version` 1, ticket `S20`, the full base SHA, 24 exact paths, no wildcard. The paths and rules come from the guard output at `54eaae04`. The hashes and modes come from the Git objects of the base and of `54eaae04`.

| Path | Rules and guard counts | Decision |
|---|---|---|
| `src/smi_monitoring/alerts/AGENTS.md` | PROTECTED_CHANGE 1 | S20-Q8: snapshot interface, W02 accepted, `codes.py` |
| `src/smi_monitoring/polling/AGENTS.md` | PROTECTED_CHANGE 1 | S20-Q8: `require_runnable` and the attempt check |
| `src/smi_monitoring/recent/AGENTS.md` | PROTECTED_CHANGE 1 | S20-Q8: `snapshot(connection)` |
| `src/smi_monitoring/semantic/AGENTS.md` | PROTECTED_CHANGE 1 | S20-Q8: the same as `alerts` |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE 1 | S20-Q8: `monitoring_reads`, retired and kept pages |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE 1 | S20-Q8: the M1 client modules |
| `src/smi_runtime/AGENTS.md` | PROTECTED_CHANGE 1 | S20-r2corr: the source of the alert detect refusals |
| `tools/registry_literal_exceptions.toml` | PROTECTED_CHANGE 1 | contract, "Interfaces touched": two entries for `conflict` and `unavailable` |
| `tests/h3_registry_scan.py` | TEST_CHANGE 1 | S20-Q8 |
| `tests/test_decisions_commands.py` | TEST_CHANGE 1, ASSERTION_CHANGE 2 | S20-Q8 |
| `tests/test_graph_screen.py` | TEST_CHANGE 1 | S20-Q8 |
| `tests/test_h3_registries.py` | TEST_CHANGE 2, ASSERTION_CHANGE 2 | S20-Q8 |
| `tests/test_h3_registries_db.py` | TEST_CHANGE 1, ASSERTION_CHANGE 2 | S20-Q8 |
| `tests/test_live_recent.py` | TEST_CHANGE 1, ASSERTION_CHANGE 4 | S20-Q8 |
| `tests/test_pilot_configuration.py` | TEST_CHANGE 1 | S20-Q8 |
| `tests/test_quantitative_alerts.py` | TEST_CHANGE 3, ASSERTION_CHANGE 11 | S20-Q8 |
| `tests/test_recent_monitoring.py` | TEST_CHANGE 1, ASSERTION_CHANGE 8 | S20-Q8 |
| `tests/test_runtime_config.py` | TEST_CHANGE 1, ASSERTION_CHANGE 1 | S20-Q8 |
| `tests/test_s19_live_semantic.py` | TEST_CHANGE 1 | S20-R1-C8 docstring only |
| `tests/test_s19_live_volume.py` | TEST_CHANGE 4, ASSERTION_CHANGE 8 | S20-Q8; docstring S20-R1-C8 |
| `tests/test_s19_r1_proofs.py` | TEST_CHANGE 2, ASSERTION_CHANGE 5 | S20-Q8; docstring S20-R1-C8 |
| `tests/test_s19_regression_docs.py` | TEST_CHANGE 3, ASSERTION_CHANGE 1 | S20-Q8 |
| `tests/test_semantic_alerts.py` | TEST_CHANGE 1, ASSERTION_CHANGE 8 | S20-Q8 |
| `tests/test_task_reads_http.py` | TEST_CHANGE 1, ASSERTION_CHANGE 2 | S20-Q8 |

Totals: PROTECTED_CHANGE 8, TEST_CHANGE 25, ASSERTION_CHANGE 54 (87 findings). The findings are identical, line for line, to those of the record at `31f95865`. There is no finding of another rule.

## Trust entry for the human

`<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "58ebc1e2a301d5edd868d6ad022bebe57a94d0b6", "manifest_sha256": "aec374c57024591a304dee8f495a4221c517df89e5be3a4ef552e209a9eb1783", "decision_id": "S20-signoff-2026-12-25"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory. I did not open, create or write the real `h1-trust/`. The clone is removed. The full output is in `S20-signoff-prep-evidence/synthetic-verification.log`.

| Case | Exit | Findings |
|---|---|---|
| 1. No S20 approval | 1 | 87 (8, 25, 54) |
| 2. With the S20 approval | 0 | 0 |
| 3. `S20-signoff-2026-12-25` revoked | 1 | 87 (8, 25, 54); the 8 PROTECTED_CHANGE paths are the 8 paths of the manifest |

## Changed lines of the existing tests

Source: `git diff cda051a8 HEAD -- tests`. 16 existing files changed; no file is deleted or renamed. Classes: **R** route call, **T** text source, **S** expected status or code, **C** count or set, **V** expected method version or decision text, **O** other (import, docstring, comment, new check).

### S20-Q8: the retired pages and forms

`tests/test_recent_monitoring.py`

| Base lines | New lines | Class | Change |
|---|---|---|---|
| none, 220 | 5, 221-222 | O | imports |
| 223-225 | 225-229 | R, T | the page has `Market monitoring` in place of `Recent X`; new exact list of topic keys from MR1 |
| 226-231 | 230-233 | R, S | form save to MC1; 303 to 200; the redirect becomes the topic address |
| 232-237 | 234-240 | R, S | form poll to MC4; 303 to 200; the redirect becomes `receipt.window_id` |
| 238, 240 | 238-243 | R, O | window page as before; new MR5 checks of the text and the market coverage |
| 244-245 | 249-253 | R, T | `source_retention_unavailable` in the page to the exact MR6 `state`; the text is absent from the page and from MR6 |
| 246-249 | 254-258 | R, S | forged `actor_id` 422 to 400; wrong CSRF token 422 to 403; new check without a token 403; wrong Origin stays 403 |
| 251-255 | 260-265 | R, T | the window link in the page to the exact MR3 list and the MR2 last collection |

`tests/test_live_recent.py`

| Base lines | New lines | Class | Change |
|---|---|---|---|
| 279, 287-288 | 279-280, 288-290 | O, R | imports; page status 200 and MR2 |
| 290 | 292 | T | the heading `Periodic X polling` to one enabled activation |
| 291-292 | 293-294 | T | window link and cost link in the page to the exact pair of IDs of the only attempt |
| 293 | 295 | T | the credential is absent from MR2 in place of the page (lost check L2) |
| 294 | 296 | R | the client URL |

`tests/test_quantitative_alerts.py`

| Base lines | New lines | Class | Change |
|---|---|---|---|
| none, 104, 130, 326 | 3-4, 105, 107, 140-141, 346 | O | imports |
| 120-125 | 123-135 | R, T | `unavailable` in the assessment page to the MR8 `current_support` and `comparison` null; the alert page check stays; new MR6 check |
| 135-147 | 146-160 | R, S, T | form to MC5; 303 to 200; `1 → 4` in the page to the exact MR8 counts `(1, 4)`; the post text in the assessment page to MR5 of the window (dropped fact D3) |
| 153-158 | 166-178 | R, T | after the withdrawal: MR7 and MR8 for the assessment; the inbox and alert page checks stay |
| 332-339 | 352-362 | R, S, T | the six forged fields: 422 `invalid_form` to 400 `invalid_request` with the reason; the inputs in the page to the request ID in the answer (L5, D2) |
| 341-347 | 364-370 | R, S, T | 303 to 200; the same redirect to the same assessment ID; 409 stays, with the exact reason and request ID |

`tests/test_semantic_alerts.py`

| Base lines | New lines | Class | Change |
|---|---|---|---|
| none, 282 | 4, 283-284 | O | imports |
| 295-300 | 297-302 | R, T | the page with `provisional` to status 200 and an empty MR7 list (L4) |
| 302-304 | 304-309 | R, S, T | the six forged fields, as in the volume test (L5, D2) |
| 305-311 | 310-318 | R, S, T | 303 to 200; the page texts to the exact `change_status`, excerpt and position of MR8 |
| 313-316 | 320-323 | T, R | the cost link to the exact `operation_id` |
| 321-325 | 328-340 | R, T | after the withdrawal: MR8 `current_support`; `quality_concern` is absent from MR8 without its `result_statement`, which has the name with the count null (L4, D4) |

`tests/test_pilot_configuration.py` 358-359 to 358-360 (R): the settings come from the MR1 `defaults` and not from the form. The values 17 and 72 stay.

`tests/test_h3_registries.py`

| Base lines | New lines | Class | Change |
|---|---|---|---|
| 651-658 | 651-654 | T | the escaped raw reason in the page to the text `Unrecognized value` with the raw code in `data-value` (L3, D1) |
| 664-669 | 659-664 | T | each raw code in the page to its text and its code in `data-value`; new check that the list is not empty (D1) |

`tests/test_h3_registries_db.py` 129, 146-151 to 129, 146-150 (R, T): the escaped reasons in the page to the exact set and count of MR2 reasons (L3).

### S20-Q8: counts and sets

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `tests/test_decisions_commands.py` | 417-418 | 408-414, 424-425 | C | the 15 S20 routes in the count and the exact set |
| `tests/test_graph_screen.py` | none | 475 | C | three client modules in the exact set of assets |
| `tests/test_task_reads_http.py` | 485, 488 | 485, 488 | C | 6 to 7 callers; `smi_review/monitoring_reads.py` in the exact set |
| `tests/h3_registry_scan.py` | 80 | 80 | C | the `polling` consumer `recent_views.py` to `monitoring_reads.py` |

### S20-Q8: the accepted live-page method versions (S20-Q1)

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `tests/test_runtime_config.py` | 198 | 198 | V | the product volume version |
| `tests/test_s19_live_volume.py` | 439 | 439-443, 445 | V | no `method_version` argument in `src` to exactly three product arguments, each `PRODUCT_METHOD_VERSION` |
| | 461, 465 | 466-467, 471 | O, V | imports; the versions of the review application |
| | 470-477 | 476-481 | R, S | form to MC5; 422 `invalid_form` to 400 `invalid_monitoring_request` |
| | 481-486 | 485-490 | R, S, V | query field: one of 303, 404, 422 to exactly 400; 303 to 200; the set `{V1}` to the list `[LIVE]` |
| | 490, 494-498 | 494-495, 499-504 | O, R, T | the page texts to the exact MR8 limitations and version |
| `tests/test_s19_r1_proofs.py` | 39, 45-54 | 39-40, 46-52 | O, R, S, V | form to MC6; 422 to 400; the version of the application |
| | 56 | 54-55 | R, S | the query field had no status check; now 400 and no row |
| | 58-59 | 57-58 | V | the live-page version. The history is now empty (L1) |
| `tests/test_s19_regression_docs.py` | 23-24 | 23-24 | V | the two SHA-256 values of the amended ADRs |
| | none | 82-87 | O | `app.py` may have exactly the two owner constants. Without this block, the base check fails |
| | 113 | 119 | V | the status line of decision 002 |

### S20-R1-C8: docstrings of round 1

`tests/test_s19_live_volume.py:3-4`, `tests/test_s19_live_semantic.py:4-6` and `tests/test_s19_r1_proofs.py:3-5` (O). Each docstring said "W02 is open". Each now says that W02 is accepted (S20) and that `ReviewApp` selects the live-page version. These edits change no assertion.

## Expected results that changed

| Old value | New value | Where |
|---|---|---|
| 303 and a redirect | 200 and a receipt | each save, poll and assessment command |
| 422 `invalid_form` | 400 `invalid_request`, reason `invalid_monitoring_request` (null for `actor_id`) | forged fields |
| 422 for a wrong CSRF token | 403 | `test_recent_monitoring.py` |
| one of 303, 404, 422 for a query field | 400 | `test_s19_live_volume.py` |
| `Recent X` | `Market monitoring` | shell page of the topics |
| `distinct-post-volume-v1` | `distinct-post-volume-live-page-v1` | product compositions |
| `bounded-quality-controversy-v1` | `bounded-quality-controversy-live-page-v1` | review application |
| no `method_version` argument in `src` | three, each the owner constant | `test_s19_live_volume.py` |
| 6 governed callers | 7 | `test_task_reads_http.py` |
| ADR 0019 `94cdbcb9…`, ADR 0023 `8c002e73…` | `dfc3a767…`, `f006cc1e…` | `test_s19_regression_docs.py` |
| `Status: open, actual human direction pending. Ask at plan start.` | `Status: resolved. The product owner accepted the three rules on 2026-12-02 (decision D8).` | `test_s19_regression_docs.py` |

## Base assertions removed, weakened or made empty

These two rules are wider by decision S20-Q1, and the new tests are exact: `test_s19_live_volume.py` base line 439 (no version argument in `src`) and the version check of `app.py` in `test_s19_regression_docs.py`.

### Lost checks, now in new tests

I did not edit an existing test. Each new check failed with a short temporary mutation, and I then restored the product file.

| ID | Old assertion | What was lost | New test | Mutation that made it fail |
|---|---|---|---|---|
| L1 | `all(record['method']['version'] == V1_CONTROVERSY for record in history)` and `LIVE_CONTROVERSY not in json.dumps(history)` | **made empty**: the old form ignored the query field and saved one record; MC6 refuses it, so `history` is `[]` | `test_the_product_records_a_controversy_assessment_only_with_its_own_version` | the application does not pass the version |
| L2 | `'dummy-secret' not in html` (topic page) | weakened: only MR2 is checked | `test_no_topic_or_window_response_holds_the_provider_credential`: the shell, the window page and five reads, with their headers | the text in the shell |
| L3 | `'<script>' not in page`, `'<script>live_x_unavailable</script>' not in page` | removed: no test put an attempt reason with markup in the real screen | client test `sign-off: a stored unknown reason with markup …` | the raw text shown; a `script` element made |
| L4 | `'provisional' in page.lower()` (list page) and `'quality_concern' not in page` (after the withdrawal) | removed; weakened | client test `sign-off: the controversy list names its results provisional …` | the word removed from the catalog; a position shown without support |
| L5 | `baseline in page and detection in page and 'protected-volume' in page`, `window in page and 'browser-semantic' in page` | weakened: the answer has only the request ID | client test `sign-off: a refused assessment keeps the window IDs …`: both forms, 400 and 409 | a refusal or a conflict clears the inputs; one request ID for each command |

The other page texts (headings, links, counts, excerpts, limitations, versions, support state) have an equal check in `tests/client/monitoring-parity.test.mjs`. That file compares the recorded old pages with the new screen.

### Dropped facts

| ID | Exact old assertion | The screen now | Contract row |
|---|---|---|---|
| D1 | `html.escape(reason) in page`; `f'· {reason}' in recent_views.topic(...)`; `f'· {html.escape(reason)}' in page`; `'invalid_form' in page`; `'detection_request_conflict' in page` | a raw code is not visible text. The screen shows the text of the code, or `Unrecognized value`. The raw code is only in `data-value` | E56, P96 |
| D2 | `'protected-volume' in page`; `'browser-semantic' in page` | after a refusal, the form does not keep the request ID. The next command has a new ID. Only a resend of an unknown result keeps it | P85 |
| D3 | `'A cushion &lt;sample&gt;' in page` (assessment page) | the assessment view shows a summary of each window. The post text shows in the inspector after the user selects the window | P110 |
| D4 | `'quality_concern' not in page` (after the withdrawal) | the summary still has the label "Quality concerns" with the value "None". It shows no count, no position and no excerpt | E107 |
| D5 | `form(page, '/monitoring/topics')['settings'][0]` | the form has six labelled fields and no JSON field | P07 |

## Checks at the final code head

All results are for `54eaae041ab348926a20f3fb27a29fdbada43621`, with a clean worktree.

| Check | Result |
|---|---|
| `ruff check src tests tools` | passed |
| mypy, changed Python files | no issues in 26 source files |
| import contracts (`lint-imports`) | 11 kept, 0 broken |
| `tools/check_docs.py` | passed |
| `check_client` | passed: 3,326 keys in EN and KO, 1,320 references |
| recorder, `--label S20-signoff` | exit 1, `CHECK_FAILED` at the guard, as expected: 8 PROTECTED_CHANGE, 25 TEST_CHANGE, 54 ASSERTION_CHANGE |
| Node stage, `tests/client/*.test.mjs` | exit 0: 671 tests, 671 passed, 0 failed, 0 skipped, 2,451 s |
| full serial managed pytest, one run | **exit 1: 7,604 passed, 10 failed, 38 errors**, 6,339 s. See below |
| the five files with unexpected failures, run again | 73 passed: 61 (four files) and 12 (`test_decisions_regeneration.py`) |

Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/54eaae041ab3-1798132573068849000-3c9fbe5f7b674192b0b21029c22c7898.json`

### The full pytest run is not green

Run `implementor-20261225021901-30926`. I did not start a second full run.

- **Seven failures are the known Python 3.14 failures**, and the list is exact: `test_graph_pages.py` 2, `test_task_status.py` 4, `test_role_worktrees_round3.py` 1. They are not S20. See `S18-interpreter-evidence.md`.
- **All 38 errors** have the same text: `connection to server at "127.0.0.1", port 6543 failed: server closed the connection unexpectedly`. They are in `test_research_reads.py`, `test_research_retirement.py`, `test_review.py`, `test_runtime_monitoring.py` and `test_decisions_regeneration.py`.
- **Two more failures** have the same text: `test_research_reads.py::test_e10_e12_journey_list_is_capped_counted_and_a_subset_of_the_proposal_pages` and `test_runtime_monitoring.py::test_volume_authority_is_only_the_configured_automation[human]`.
- **The last failure** is `test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts`: 503 in place of 200.

Later runs at the same commit:

| Run | Files | Result |
|---|---|---|
| `implementor-20261225040513-86726` | the five files | 11 passed, 1 failed (`test_b3_r15…`, 503), 62 errors (dropped connections after that test) |
| `implementor-20261225040743-87508` | `test_decisions_regeneration.py` | 11 passed, 1 failed (`test_b3_r15…`, 503) |
| two diagnostic runs with a timing plugin from the scratchpad | `test_b3_r15…` only | one failed with a teardown error, one passed (207 s) |
| `implementor-20261225041608-16673` | the other four files | 61 passed |
| `implementor-20261225041741-24596` | `test_decisions_regeneration.py` | 12 passed (224 s) |

`test_b3_r15…` failed in four of six runs today. It passed in the full runs at `1007441c` and `3989a70f`.

**Measured.** `test_b3_r15…` opens 30,187 database connections. `CampaignStore.read_shortlist_context` (`src/smi_campaigns/store.py:826`) opens one connection for each interpretation, the test makes 10,001 interpretations, and the action reads them three times. The Postgres log has no crash, restart, memory or "too many clients" message for the drops. S20 did not change `src/smi_campaigns`, `src/smi_ingestion/db.py`, this test, its support file or `conftest.py`.

**Inferred, not proved.** The connection rate makes the Docker port forward drop connections, and the drops then reach the tests that follow. The 503 does not name its cause. The errors near 55 % of the full run are far from this test. A pytest process of another session, started at about 03:07 during the full run, used the same Postgres server. That is a possible cause.

**For the owner.** This is an old weakness outside S20. I did not change it, because this ticket permits no product change. Until it has its own ticket, a full run can fail in the same way.

## Lessons applied

- IMPLEM-002: each old assertion is listed as kept, carried or dropped.
- IMPLEM-007: each script of this ticket ran for real, with the refused case and the revoked case.
- IMPLEM-017 and IMPLEM-022: each new check has a mutation that makes it fail. The expected values are literals or recorded responses.
