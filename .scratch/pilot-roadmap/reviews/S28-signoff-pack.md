# S28 sign-off pack (2026-12-29)
## 1. Result
- The code of S28 is complete, reviewed and corrected at head `9e2a8d9b`. No BLOCKER and no MAJOR finding exists.
- One MINOR finding stays open as known issue S28-V1 (section 3.2).
- **S28 is closed (2026-12-30).** The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- No live call to the provider was made. The tests use simulated replies only.
- You pre-approved the sign-offs on 2026-12-24. This pack lists the protected edits and what you must look at.

## 2. What S28 gives a marketer
A **task** collects public posts for an approved request. Its first step finds posts for a keyword. S28 extends the second step, the **detail step**. This step reads more about one TikTok profile that a person approved. Bright Data, the data **provider**, supplies the data.

The operator selects one **detail kind** for the step:

| Kind | What the marketer gets |
| --- | --- |
| `nickname` | The display name of the account. This kind existed before S28. |
| `profile_metrics` (new) | The follower, following, like and video counts of the account. |
| `post_history` (new) | Up to 10 posts of the account. Each post can have its author, address, publication time, and play, like, comment, share and save counts. |

- A person approves the exact profile address and the **native ID** (the account number that TikTok gives). The reply must agree with both. A handle alone is not sufficient.
- One task collects one kind, with at most one detail request. A second kind needs a second proposal, approval and task.
- The task screen shows how many values the source returned, how many are absent and how many are not valid. An absent value is never shown as zero.
- The cost record reserves one **unit** for each requested record: 1 for the counts, up to 10 for the posts. The final charge is unknown until a person records it.
- If the detail step fails, the posts of the first step stay.

## 3. What you must look at
### 3.1 The two Korean sentences (S28-D11)
No test can prove that the two languages have the same meaning. Read both. The **publication window** is the time range of the keyword search.

| Key | EN | KO |
| --- | --- | --- |
| `task.planField.post_history` | Posts that the source returned (not a complete history; posts can be outside the publication window) | 출처가 반환한 게시물(전체 기록이 아니며 게시 기간 밖의 게시물이 있을 수 있음) |
| `task.planFieldSupport.no_rows_returned` | The source returned no posts. This does not show that the account has no posts. | 출처가 게시물을 반환하지 않았습니다. 계정에 게시물이 없다는 뜻은 아닙니다. |

### 3.2 Known issue S28-V1 (MINOR)
- **When**: the system sends a paid detail request and stops before it saves the reply. Then an operator withdraws the permission, or the first post loses its support. Then the task starts again.
- **What is wrong**: the screen gives the permission or the support as the reason. It must say that the result of the request is unknown. The next task for this profile shows 0 earlier unknown results. It must show 1.
- **Effect on a user**: a person can approve a new request and not know that an earlier one was possibly charged.
- **What stays correct**: the task does not send the request again. The reserved units stay in the cost record. A new task needs its own approval.
- **Status**: this result does not agree with AC8 of the contract. The coordinator put the correction in the backlog, for all three kinds together (S28-D12).

### 3.3 Product limits
| Limit | Meaning for the user |
| --- | --- |
| Duplicate key (S28-D9) | If the reply has one key two times in one record, the last value counts. |
| Match rule of `profile_metrics` (S28-Q9) | Before it pays, the system looks for an equal saved result. Only a saved follower count is a match. If a reply has no follower count, a later task can pay for the same profile again. |
| No refresh | A saved match stops a new request at any age. S28 does not refresh old counts and keeps no history of follower counts. |
| No return to an old build (G24) | After an operator connects the new route to a cost limit, a build from before S28 cannot migrate the database. The old migration stops and changes no row. |
| Late warning (G-Q13) | A person sees an earlier unknown result only in the plan, after the approval. The proposal does not show it. |
| Schedules stop (G-Q13) | A change of the detail kind, version or route stops each active live schedule at its next run. A person must activate each one again. |
| Schedules give no detail (E16) | A scheduled task has no approved profile. Its detail step stops, and its first step continues. |
| Post list | The list is not a complete history, and its order is not known. With the default limit of 10 records, a task asks for 9 posts, not 10. |
| Two tasks at one time | Two tasks for the same profile can each pay for one request. Only the cost limit bounds this spend. |
| One bad value (E48) | If a value that the system uses is too long or too deep to read, the system refuses the full reply. The request can still cost money. |
| Provider format (P1 to P4) | The request and the reply format come from older receipts and code. No live test of this route exists. Live use also waits for L1, because the first step must publish a post. |

## 4. Decisions S28-D1 to D12
| ID | Decision |
| --- | --- |
| D1 | The step on the task screen keeps its old line order. The new lines come directly after the source outcome. |
| D2 | The request function can have one optional input: the names that the approved policy version asks for. |
| D3 | The installed rule decides which post addresses are valid: three TikTok hosts and a query are valid; `http` and a fragment are not. |
| D4 | A row has a provider error only when `error` or `error_code` has a true value, or `status` is `error`. |
| D5 | An absent profile address is not a mismatch. The post address must then agree with the approved profile. |
| D6 | "Earlier" uses the submission time, then the task ID. The count looks at the 100 newest earlier tasks. |
| D7 | A saved reply count that does not agree with its request shows as unreadable. |
| D8 | A test proves that two workers on one task send one request and make one cost record. |
| D9 | The last value of a duplicate key counts (section 3.3). |
| D10 | Tests state the exact result for an empty reply and for a refused reply. |
| D11 | You read the two Korean sentences (section 3.1). |
| D12 | Finding V1 is known issue S28-V1 (section 3.2). |

## 5. Protected files and existing tests
Size from base `8cacd7d4` to `9e2a8d9b`: 59 files, 5,543 lines added, 153 removed. Product code without `AGENTS.md`: 18 files, 905 added, 89 removed. `tools/`, `pyproject.toml` and `implementation-roadmap/` did not change.

### 5.1 Seven `AGENTS.md` files (rules for the agents that change the code)
| File | Reason |
| --- | --- |
| `src/smi_costs/AGENTS.md` | States the 10-unit limit of the new route. |
| `src/smi_ingestion/adapters/AGENTS.md` | States the new request, collector and mapper. |
| `src/smi_review/AGENTS.md` | States the form sentence and the readiness rule for each kind. |
| `src/smi_review/static/client/AGENTS.md` | States the new members and texts of the task screen. |
| `src/smi_tasks/AGENTS.md` | Extends the nickname rule to each detail kind. |
| `src/smi_tasks/plans/AGENTS.md` | States the saved counts, the record limit and the check before a request. |
| `src/smi_tasks/supplementation/AGENTS.md` | States the three kinds and their policy versions. |

### 5.2 Existing tests (13 files, T1 to T13)
I read the full diff of the 13 files: 25 old lines are replaced, and no file is deleted. **No base assertion is removed or weaker.** T12 has one exemption that you must know.

| ID | File in `tests/` | Edit and reason | Weaker? |
| --- | --- | --- | --- |
| T1 | `test_source_capabilities.py` | Adds the new route with exact values; 11 routes become 12. One test name changes from "eleven" to "twelve". | No |
| T2 | `test_s27_docs.py` | The route count 11 becomes 12. The old digests stay. | No |
| T3 | `test_s27_reads.py` | Adds two step keys, two kinds, one route and four value sets. | No |
| T4 | `test_task_parity.py` | Adds the same keys and four new value checks. | No |
| T5 | `client/task-plan-values.mjs` | Test data gets the new members and values. | No |
| T6 | `client/task-plan.test.mjs` | Adds the new lines. Each old line stays. | No |
| T7 | `test_discovery_display.py` | One kind and one route become three kinds and two routes, all exact. | No |
| T8 | `client/research.test.mjs` | Adds two fields to an exact list. | No |
| T9 | `test_s27_signoff_checks.py` | Adds the two step keys to an exact set. | No |
| T10 | `s22_support.py` | The guard against network calls also blocks the new request. | No, stronger |
| T11 | `test_alert_investigations.py` | The same guard change as T10. | No, stronger |
| T12 | `client/tasks.test.mjs` | The check "no code word on the screen" skips the word `caption`. It is a new code and also an ordinary word. | No base check is lost. The new test E203 checks this word, but only on the plans of two cases. |
| T13 | `test_s22_docs.py` | Permits two exact new texts in `docs/development.md`. The rest stays fixed. | No |

### 5.3 Corrections in new S28 tests (these files did not exist at the base)
- **Two E48 inputs** (`test_s28_route.py`, `test_s28_plans.py`): for `post_history`, the unreadable value is now under `play_count`, not `followers`. Correction C1 permits an unreadable value under a key that the system does not use. The expected results stay.
- **Added cases** (`test_s28_reads.py`): the test of damaged saved counts gets four more cases for correction C2. No old case changed.

## 6. Review and test evidence
| Evidence | Head | Result |
| --- | --- | --- |
| Contract | — | 17 of 17 criteria and 134 of 134 rows have evidence |
| Review round 1 | `79efeaa4` | 4 findings, all MINOR, all accepted with 3 of 3 votes, all corrected |
| Focused check of the corrections | `9e2a8d9b` | C1 to C4 corrected; 0 BLOCKER, 0 MAJOR, 1 MINOR (V1, older than the corrections) |
| Hidden acceptance tests, browser | `9e2a8d9b` | 22 of 22 passed |
| Hidden acceptance tests, Python | `9e2a8d9b` | All 763 passed. In the first run, 8 files lost the database. Two repeats were not valid for the same cause. Then each file ran alone and passed (275 tests). |
| Full Python run | `79efeaa4` only | 12,046 passed, 9 failed, 3 errors |
| Full browser-code run | `a3545a04` | 1,134 of 1,134 passed; no browser code changed after it |
| Selected tests after the corrections | `9e2a8d9b` | 41 browser files: 840 passed. 223 Python files: 6 failures have no passing repeat; all 6 are on the Python 3.14 list. |
| Changed-line coverage | `9e2a8d9b` | 98.82 % (the rule is 90 %) |

- **The 9 failures of the full run**: 7 are on the known Python 3.14 list, 1 came from a leftover `.hypothesis` folder, and 1 came with a lost database connection, as did the 3 errors. The files of the last two groups passed in a second run. The 7 failures were not run at the S28 base.
- **Recorded check at `79efeaa4`**: it stopped at the approval guard, as expected. It named only the 7 `AGENTS.md` files and the files of T1 to T13. Its Python and browser stages did not run.

## 7. Closed
- The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- Closure: `reviews/GROUP-1-closure-note.md`.
