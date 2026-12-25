# S21 and S26 joint sign-off preparation report

Goal: prepare the human sign-off of the protected-path changes and of the edits of existing tests of S21 and S26. I installed no approval. Only the human product owner decides, and the real trust store was not opened, created or written.

- Guard base: `7987374145f72e799e5345429368349ca5390016` (the S26 ticket base).
- Sign-off head H': `abd984c62c624a011584f69b9d28534042027945`, local branch `signoff/S21-S26-head`, not pushed.

## Read this first

1. **One product defect was found and fixed after the review (`S26-post-review-fix`).** The Validator did not see this fix in its last check.
2. **Two edited S26 tests had an empty markup check.** S26-Q5 says that no assertion becomes weaker. This was not true for these two edits, and for the visible texts of the old cost pages. New tests do these checks now. See "Lost checks".
3. **Six groups of old facts are dropped or have another form.** See "Dropped facts".
4. **S26 changed one docstring that its contract keeps** (`tests/test_task_retirement.py:94`). It changes no assertion.
5. **The new sign-off test commit `0ddc7d44` is only on `signoff/S21-S26-head`.** The ticket put only the two fix commits on `integration/pilot-roadmap`. If coord does not also take `0ddc7d44`, the lost checks do not go into coord.
6. **The one full pytest run is red: 8204 passed, 2 failed, 7 errors.** The two files with these reports passed alone on a rerun (40 of 40). I found no product defect in them. See "Checks at H'".

## The head H'

M is `d0a7677d3aeecd0a5ccc4767c27db279d263295c` (the coord merge of `e4289bc4`, before the first S30 merge). On M, in this order:

| Original | On H' | Commit |
|---|---|---|
| `f2edcf3c`, `7131ba97` | `c4a0253e`, `a0a91a8a` | S21-R1-C1 test, fix |
| `89146fb2`, `26b5952a` | `cabbbb7c`, `b950a820` | S21-R1-C2 test, fix |
| `d96478ac`, `a4217087` | `7da57ab5`, `943e3564` | S21-R1-C4 test, fix |
| `b5ae73bf`, `8fe8160f` | `ae371d4f`, `2228f218` | S21-R1-C5 test, fix |
| `56f4f192` | `9cb4b777` | S21-R1-C3 test |
| `d36d1ed0`, `ef5b0632`, `53fc0dbb`, `2c91bdf6` | `2de2d26e`, `11355910`, `5f13270d`, `4aebfceb` | document tests of C3, C6, C7, C8 |
| `46fd9e20`, `fdf5f70f`, `634b3824`, `3db92554` | `f19c98f2`, `b7c410ef`, `3fa968fd`, `482e4a1a` | documents of C3, C6, C7, C8 |
| `517fcbf0` | `dc0356e0` | name in the C4 test |
| new | `0ddc7d44` | the lost checks of S26 |
| new | `7cbd5613`, `abd984c6` | `S26-post-review-fix`: test, fix |

`70348d17` is skipped, because it changes only `.scratch`. There was no conflict.

Proof that H' has no S30:

- `git diff 517fcbf0 dc0356e0`, without `.scratch`, lists 65 files. They are exactly the 65 files of the S30 merge `52f49f52`.
- `git ls-tree -r` finds no path with `learning` or `s30` outside `.scratch`. The only text match is a roadmap file name in `tests/test_graph_docs.py`.
- The later commits change only S26 files.

## S26-post-review-fix

- **What:** the cost detail screen showed `Commercial charge: The stored value cannot be read` for each synthetic operation. It now shows `No` (KO: `아니요`).
- **Why:** `src/smi_review/static/client/spending-display.mjs:131` declared the leaf as an amount. The owner writes `false` for a synthetic operation, null for a provider operation, or its unreadable sentinel (`src/smi_costs/store.py:465`). The leaf is now `none(YES_NO, 'notVerified')`. Null and the unreadable marker show the same texts as before.
- **How it was found:** I rendered real SR3 bodies to carry the old assertion `'No commercial charge' in page`. The recording `tests/client/spending-values.mjs` had the value from the start, but no test looked at this row.
- **Class check:** each boolean of each recorded S1 read has a yes or no leaf, and each boolean writer of the owner that no recording reaches (for example `commercial_invoice_verified`) has one too. No other leaf had the fault. A new test does this check for the recorded reads.

| Branch | Failing test | Fix |
|---|---|---|
| `signoff/S21-S26-head` | `7cbd5613d24699dced71cb0c707b72a2c61288f4` | `abd984c62c624a011584f69b9d28534042027945` |
| `integration/pilot-roadmap` | `b760aa472347c43f36c248303b6f1523e2d5c5b9` | `9deb889d9a0c7c2df73547eaa3cf6b608bd5514e` |

Before the fix, 2 of the 6 tests of the file failed. After it, all S26 client tests pass: 50 on the sign-off branch, 49 on the integration branch. No existing test, contract row or catalog text changed.

## Approval request

- Approval commit: `d964492d2b6554047fd88fa25e67c699400eed73` on the local branch `approval/S21-S26-signoff-2026-12-25`, parent H', not pushed. It adds only `tools/check_approvals.json`.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S21-S26-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `00b6069346f64e782b25f8315420e795ddfa3d9aa966aba03c9934681b12ddcc`
- Schema: `schema_version` 1, one entry `S21-S26`, the full base SHA, 38 exact paths, no wildcard. Paths and rules come from the guard output. Hashes and modes come from the Git objects of the base and of H'.

| Owner | PROTECTED_CHANGE | TEST_CHANGE | ASSERTION_CHANGE | Total |
|---|---|---|---|---|
| S26 | 6 | 17 | 41 | 64 |
| S21 | 7 | 9 | 8 | 24 |
| S21, S26 | 2 | 2 | 2 | 6 |
| S20 | 1 | 2 | 1 | 4 |
| Total | 16 | 30 | 52 | 98 |

"S21, S26" means that both tickets changed the file. No path is S30 or of unknown owner. My S26-r1corr report counted `src/smi_runtime/AGENTS.md` as S26. That was wrong: it is S20.

| Path | Owner | Guard | Change | Decision | S20 approval |
|---|---|---|---|---|---|
| `src/smi_costs/AGENTS.md` | S26 | P 1 | `ledger.py`, the tolerant reads, `configure_scope_request` | S26-Q5 | no |
| `src/smi_monitoring/AGENTS.md` | S21 | P 1 | names the `history/` owner | S21-Q5 | no |
| `src/smi_monitoring/alerts/AGENTS.md` | S21 | P 1 | `newest_for_windows` | S21-Q5 | an older content |
| `src/smi_monitoring/history/AGENTS.md` | S21 | P 1 | new file: the interval history owner | S21-Q5 | no |
| `src/smi_monitoring/history/CLAUDE.md` | S21 | P 1 | new link to `AGENTS.md` | S21-Q5 | no |
| `src/smi_monitoring/polling/AGENTS.md` | S21 | P 1 | `disabled_at` | S21-Q5 | an older content |
| `src/smi_monitoring/recent/AGENTS.md` | S21 | P 1 | `window_spans`, `history_frontier` and its clock limit | S21-Q5 | an older content |
| `src/smi_monitoring/semantic/AGENTS.md` | S21 | P 1 | `newest_for_windows` | S21-Q5 | an older content |
| `src/smi_review/AGENTS.md` | S21, S26 | P 1 | S21: `history_reads` (MR10). S26: `spending_reads`, `spending_scopes`, the S1 shell | S21-Q5, S26-Q5 | an older content |
| `src/smi_review/api/AGENTS.md` | S26 | P 1 | the S1 routes and the list of commands | S26-Q5 | no |
| `src/smi_review/configuration/AGENTS.md` | S26 | P 1 | `spending_operator` | S26-Q5 | no |
| `src/smi_review/static/client/AGENTS.md` | S21, S26 | P 1 | S21: the history panel. S26: the S1 modules | S21-Q5, S26-Q5 | an older content |
| `src/smi_review/tools/AGENTS.md` | S26 | P 1 | the tool `cost.allowance` | S26-Q5 | no |
| `src/smi_runtime/AGENTS.md` | S20 | P 1 | the source of the alert refusals (`bb0b95d2`) | S20 sign-off | this exact content |
| `tests/client/monitoring-form.test.mjs` | S20 | T 1, A 1 | null prototype of the topic map (S20-R2-C1) | S20 file, new after the S20 base | no |
| `tests/client/monitoring-harness.mjs` | S21 | T 1 | the MR10 answer in the stub routes | S21 table | no |
| `tests/client/monitoring.test.mjs` | S21 | T 5, A 5 | the MR10 read, the panel `stream`, the two selectors | S21 table, Q5b, Q5c, Q5d | no |
| `tests/h3_registry_scan.py` | S26 | T 1 | the consumer `spending_reads.py` | S26-Q5 | an older content |
| `tests/test_conversation_docs.py` | S26 | T 1, A 1 | 97 to 98 tables | S26-Q5 | no |
| `tests/test_cost_admission.py` | S26 | T 1, A 2 | page text to SR3 | S26-Q5 | no |
| `tests/test_cost_reconciliation.py` | S26 | T 1, A 6 | page text to SR3, SR4 and the notes | S26-Q5 | no |
| `tests/test_costs.py` | S26 | T 2, A 18 | page text to SR2, SR3, SR4 and the links | S26-Q5 | no |
| `tests/test_criteria_interpretation.py` | S26 | T 1, A 2 | page text to SR3 | S26-Q5 | no |
| `tests/test_decisions_commands.py` | S21, S26 | T 1, A 2 | the new routes in the count and the exact set | S21 table, S26-Q5 | an older content |
| `tests/test_discovery_display.py` | S26 | T 1 | the source function of the blocked codes | S26-Q5 | no |
| `tests/test_graph_pages.py` | S26 | T 2, A 2 | 97 to 98 tables | S26-Q5 | no |
| `tests/test_graph_screen.py` | S21, S26 | T 1 | six client modules in the exact set | S21 table, S26-Q5 | an older content |
| `tests/test_h3_registries_db.py` | S26 | T 2, A 2 | `cost_views.detail` to SR3 and the real screen | S26-Q5 | an older content |
| `tests/test_s19_regression_docs.py` | S21 | T 1 | five headings of the interval history | S21-D4 | an older content |
| `tests/test_s20_docs.py` | S26 | T 1, A 1 | 97 to 98 tables | S26-Q5 | no |
| `tests/test_s20_monitoring_limits.py` | S21 | T 1, A 1 | 15 to 16 monitoring routes | S21-D4 | no |
| `tests/test_s20_monitoring_reads.py` | S20 | T 1 | one more assertion on the list length (`afb02ac6`) | S20 file, new after the S20 base | no |
| `tests/test_semantic_alerts.py` | S26 | T 1, A 1 | page text to SR3 | S26-Q5 | an older content |
| `tests/test_task_lineage.py` | S26 | T 1 | page text to SR4 and SR3 | S26-Q5 | no |
| `tests/test_task_reads_http.py` | S21 | T 1, A 2 | 7 to 8 governed callers | S21 table | an older content |
| `tests/test_task_retirement.py` | S26 | T 2, A 6 | page text to SR4 and the real screen; one docstring | S26-Q5 | no |
| `tools/docs_freshness_allowlist.toml` | S26 | P 1 | one unused entry (`MANIFEST`) removed | S26 list | no |
| `tools/registry_literal_exceptions.toml` | S26 | P 1 | one entry: `conflict` in `spending-form.mjs` | S26 list | an older content |

P is PROTECTED_CHANGE, T is TEST_CHANGE, A is ASSERTION_CHANGE. "S20 approval" says what the old S20 manifest (base `cda051a8`) holds for the path. An approval applies only to its exact base, so this manifest lists each path again.

## Trust entry for the human

`<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "d964492d2b6554047fd88fa25e67c699400eed73", "manifest_sha256": "00b6069346f64e782b25f8315420e795ddfa3d9aa966aba03c9934681b12ddcc", "decision_id": "S21-S26-signoff-2026-12-25"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory. The clone is removed. Output: `S21-S26-signoff-prep-evidence/synthetic-verification.log`.

| Case | Exit | Findings |
|---|---|---|
| 1. No approval | 1 | 98 (16 P, 30 T, 52 A) |
| 2. With the approval | 0 | 0 |
| 3. Decision ID revoked | 1 | 98; the 16 protected paths are the 16 of the manifest |

One earlier try used a wrong manifest hash because of a shell error of mine. The guard refused it with APPROVAL_INVALID, exit 1.

## Changed lines of the existing tests

Source: `git diff 79873741 abd984c6 -- tests`. 22 existing files changed; none is deleted or renamed. Classes: **R** route call, **T** text source, **S** expected status or code, **C** count or set, **O** other.

### S26 (S26-Q5)

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `test_cost_admission.py` | none, 139 | 138, 140 | O | imports |
| | 174-176 | 175-177 | R, T | the cost page to SR3: enforcement basis, amount and currency |
| `test_cost_reconciliation.py` | 194 | 194-195 | O | imports |
| | 226-230 | 227-233 | R, T | two pages to SR3 and SR4: billing state, known bound, currency |
| | 231-235 | 234-239 | R, T | the two limit sentences to the note names and the null and false leaves; evidence ID and zero amount from SR3 |
| `test_costs.py` | none, 319 | 215, 327-328 | O | imports |
| | 229-242 | 230-247 | R, T | the detail, list and task pages to SR3, SR2 and SR4; the links from the real screen |
| | 250-252 | 255-260 | R, S | the page status 404 to the read status 404 with its exact reason; new check that no shell has the amount |
| | 332-338 | 341-349 | R, T | the coverage word, `Unknown`, `True` and the sentence to the SR3 leaves |
| `test_criteria_interpretation.py` | 502-504 | 502-504 | R, T | the provider sentence, and two texts that must be absent, to two SR3 leaves |
| `test_h3_registries_db.py` | 8, 67 | 66-67 | O | imports |
| | 86-88 | 86-92 | R, T, S | the old view to SR3 and the real screen; the reason of 5,000 characters becomes the unreadable marker |
| `test_semantic_alerts.py` | 321-322 | 321-322 | R, T | `0.175` in the page to the SR3 amount |
| `test_task_lineage.py` | none, 175-176 | 130, 176-180 | R, O | the task cost page to SR4 and the two SR3 bodies |
| | 181-182 | 185, 187-190 | T | three sentences to the SR3 limit leaves |
| `test_task_retirement.py` | 94 | 94 | O | docstring |
| | 105, 108-114 | 96, 106-118 | R, T | the task page to SR4 and the real screen |
| | 121-125 | 122-131 | R, T, S | the empty text to `[]` and `unknown`; the page status 404 to the read status 404 with its reason |
| `h3_registry_scan.py` | 76 | 76 | C | consumer `cost_views.py` to `spending_reads.py` |
| `test_discovery_display.py` | 190 | 190 | T | the source function `_allowance` to `allowance_figures` |
| `test_conversation_docs.py`, `test_s20_docs.py` | 41; 140 | 41; 140 | C | 97 to 98 tables |
| `test_graph_pages.py` | 1268, 1836 | 1268, 1836 | C | 97 to 98 tables |

### S21 and S26 in one file

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `test_decisions_commands.py` | none, 424-425 | 415-417, 427-428 | C | S21: one route. S26: five routes. The set stays exact |
| `test_graph_screen.py` | none | 476-477 | C | three client modules of each ticket. The set stays exact |

### S21 (the contract table, Q5b, Q5c, Q5d, D4)

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `client/monitoring-harness.mjs` | none | 14, 42 | O | import; the MR10 stub answer |
| `client/monitoring.test.mjs` | 58-59, 61 | 59-60, 62 | C | the MR10 read and the panel `stream` in the exact lists |
| | 121 | 142-150 | O | "each field is disabled" to "each field except the two read-only selectors"; new check that these two change no form and send no command |
| | none | 375 | O | the revoked MR10 answer |
| | 449 | 479 | C | 8 to 9 reads |
| | 552 | 582 | C | the MR10 read in the exact list |
| `test_s19_regression_docs.py` | none | 29 | C | five headings; the comparison stays exact |
| `test_s20_monitoring_limits.py` | 203 | 203 | C | 15 to 16 routes |
| `test_task_reads_http.py` | 485, 488 | 485, 488-489 | C | 7 to 8 callers; `history_reads.py` in the exact set |

### S20 (examined at the S20 sign-off or added after its base)

| File | Base lines | New lines | Class | Change |
|---|---|---|---|---|
| `client/monitoring-form.test.mjs` | none, 127 | 92-143, 179 | O | two new tests (S20-R2-C1); the expected topic map has no prototype |
| `client/monitoring.test.mjs` | none | 68-87, 778-820 | O | new tests only (S20-R2-C1, S20 sign-off) |
| `test_s20_monitoring_reads.py` | none | 296 | O | one more assertion |

## Expected results that changed

| Old value | New value | Where |
|---|---|---|
| page status 404 for a foreign or unknown operation or task | read status 404, `cost_operation_not_found` or `cost_task_attribution_not_found`; the page is 200 | `test_costs.py`, `test_task_retirement.py` |
| a stored reason of 5,000 characters in the page | `{state: unreadable, code: spending_value_unreadable}` | `test_h3_registries_db.py` |
| 97 installed tables | 98 | four checks |
| 7 governed callers | 8 | `test_task_reads_http.py` |
| 15 monitoring routes | 16 | `test_s20_monitoring_limits.py` |
| 8 reads | 9 | `monitoring.test.mjs` |

## Lost checks, now in new tests

I edited no existing test for this. The new tests are in `tests/test_s26_signoff_checks.py` (7) and at the end of `tests/client/spending.test.mjs` (1). Both are S26 files that do not exist at the base. The Python tests render real bodies of a real ledger with the real client module. Each test failed under a temporary mutation (11 mutations), and I restored the product file each time.

| ID | Old assertion | What was lost | New test | Mutation that made it fail |
|---|---|---|---|---|
| L1 | `'<script>assumption</script>' not in page` (`test_costs.py:237`), `'<b>cost_scope_paused</b>' not in page` (`test_h3_registries_db.py:88`) | **made empty**: the new check looks for the tag only in link addresses | client test `sign-off: stored markup in an assumption or an admission reason …` | a tag in a text makes an element |
| L2 | `'Enforced synthetic monetary ceiling' in page`, `'No commercial charge' in page`, `'Synthetic measured amount: 0.375 USD' in page`, `'Known charge bound: 0.125 USD' in page`, `'0.175' in costs_page`, `'Outstanding commitments: Unknown' in page` | weakened: only the JSON or a note name | `test_a_measured_operation_shows_its_amounts_…` | the sentence removed; the currency removed |
| L3 | `'Synthetic measured amount: Unknown' in page`, `'Unknown cost: True' in page`, `'Forecasts: 5 USD' in …`, `'No enforced monetary ceiling' in page` | weakened: only the JSON | `test_a_forecast_and_a_meter_failure_…` | unknown shown as 0; a ceiling claimed |
| L4 | `'Synthetic measured amount: 0 USD' in page` | weakened: only the JSON | `test_a_measured_zero_…` | zero shown as unknown |
| L5 | `'Provider-reported usage valued at explicit configured rates' in html`, `'Synthetic measured amount' not in html and 'No commercial charge.' not in html` | removed for the screen | `test_a_provider_operation_…` | the synthetic label for each operation |
| L6 | `'simulated-confirmed-not-billed' in page` | weakened: only the JSON | `test_a_reconciliation_shows_its_evidence` | another label |
| L7 | the bound, status, billing and limit lines of the task cost page; `'Newest 100 exact task operations'` | weakened: a few keys and note names | `test_the_task_view_shows_the_control_…` | the note removed; the limit sentences removed |
| L8 | `'Current cost control' not in page` (task with no operation) | weakened: only `allowances == []` | `test_a_task_without_an_operation_…` | the empty text changed |

The S21 edits lose no check. The one wider rule (base line 121) has its own exact check in the same test.

## Dropped facts

| ID | Exact old assertion | The screen now | Contract row |
|---|---|---|---|
| D1 | `'Current cost control'` (`test_task_retirement.py:108`) | no such heading; the values are in the rows and allowances | P54 |
| D2 | `'Current cost control' not in page` | with no operation, no control value shows, but the two limit sentences always show | P33, P34, P54 |
| D3 | `page.count('Cost detail') == 1`; `'2.5'`, `'1000'`, `'pending-report-v1'`, `'missing-report-v1'` in `cost_page` (task page) | the task view shows a summary; provenance and full detail are on the linked operation page | P09 |
| D4 | `request(url, path=f'/costs/{oid}')[0] == 404`; the same for the task page of a foreign and of an unknown task | the page is 200; the read is 404 and the screen shows the not-found text | P59 |
| D5 | `html.escape(value, quote=True) in page or html.escape(value) in page`, for 5,000 characters | the text "The stored value cannot be read" | S26-Q5 table; stored text has at most 200 characters |
| D6 | `'final_measurement_recorded' in page`; `word in page`; `f'Bound status: {…}'`; `f'Billing state: {…}'` | the text of the code; the raw code is not visible text | P29, P30, P39 |

## Checks at H'

| Check | Result |
|---|---|
| Recorder (`--base 7987374145f72e799e5345429368349ca5390016 --label S21-S26-signoff`) | exit 1, CHECK_FAILED at the guard, as expected without the approval. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/abd984c62c62-1798184871212944000-7497080cc4de43989ba00c2be381e86f.json` |
| Guard | 98 findings: 16 P, 30 T, 52 A |
| Lint, types of the changed files, import contracts, documents, client catalog | pass (11 contracts kept, 0 broken; 3841 keys, 1480 references) |
| Full serial managed pytest, run `implementor-20261225164836-58223` | **exit 1: 8204 passed, 2 failed, 7 errors**, 5991.77 s, Python 3.13.9 |
| Rerun of the two files alone, run `implementor-20261225182846-84413` | exit 0: 40 passed, 697.41 s |
| Node, all client test files | exit 0: 772 passed, 0 failed, 0 skipped |

The recorder stopped at the guard. Thus the record does not hold a full green check. After the human installs the approval, the recorder must run again at the head that is signed off.

Detail of the full run:

- The 9 reports are in `tests/test_decisions_regeneration.py` (1 failure, 1 error) and `tests/test_discovery_rows.py` (1 failure, 6 errors).
- 8 of the 9 are `psycopg.OperationalError`: the server closed the connection on port 6543.
- The other one is `test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts`: status 503 in place of 200 (`tests/test_decisions_regeneration.py:271`). The same test then had a connection drop at its teardown. I infer that a drop also caused the 503. The log does not show the cause of the 503. The test passed on the rerun.
- I did not do a second full run, as the ticket tells.
- The seven tests that fail only on Python 3.14 passed, because this run used Python 3.13.9.

## Lessons applied

- IMPLEM-002: each old assertion is listed as kept, carried or dropped.
- IMPLEM-007: each script ran for real, with the refused and the revoked case.
- IMPLEM-017 and IMPLEM-022: each new check has a mutation that makes it fail, and its expected values are literals.
- IMPLEM-019: the class of the defect was checked over each leaf, not only the one that failed.
