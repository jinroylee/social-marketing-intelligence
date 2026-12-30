# L1 sign-off pack (2026-12-29)

## 1. Result

- The code of L1 is complete and reviewed at head `228bb037`. The review found no BLOCKER, no MAJOR and no MINOR finding.
- **L1 is closed (2026-12-30).** The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- The build and its tests made no live call to the provider.
- You pre-approved the sign-offs on 2026-12-24. This pack lists the protected edits and what you must look at.

## 2. What L1 corrects

A live TikTok keyword search found posts, but the system published none of them. The cause: Bright Data, the data provider, puts the **display name** of the creator in the field `profile_username`. The system read this field as the **handle** (the name in the profile address) and refused the post, because the two did not agree.

| Before | After |
| --- | --- |
| The handle comes from `profile_username`. | The handle comes from `account_id`. It must agree with the handle in the post address. |
| A display name that differs from the handle stops the post. | A display name causes no conflict. |
| Only a `/video/` address is valid. | A `/photo/` address is also valid. |
| The system waits 10 seconds before it asks again if the search is ready. | It waits 30 seconds. The provider needs more than one minute, thus the task uses fewer requests. |
| The screens call `profile_username` "Account username". | The screens call it "Account display name". |

## 3. What you must look at

### 3.1 The new texts

| Screen | EN | KO |
| --- | --- | --- |
| Conversation and graph | Account display name | 계정 표시 이름 |

### 3.2 Product limits

| Limit | Meaning for the user |
| --- | --- |
| The display name is not stored as a field (Q1) | You see the handle, not the display name. The follower count and the region of the search result are also not stored. A later ticket can add them. |
| An old refused post stays refused (E20) | The system does not read old refused results again. A new search can find the post. |
| A known post can appear as new one time (E39) | The rules have a new version. An equal post is published one more time under this version. |
| The cost of a repeated status request is not known (Q7) | Each request reserves its own amount. The real charge comes from the provider. |
| Photo posts are not proven with real data | The probe returned no `/photo/` address. |
| No live test after the correction | The live test is a row of ticket S05. It needs a new request limit from you. |

## 4. Protected files and existing tests

One `AGENTS.md` changes: `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`. It states the new source of the handle and the version rule. I read the full diff of the nine test files. **No check is lost without a replacement.** One check is reversed on purpose: `test_live_discovery.py` refused a post with another `profile_username`. Now it refuses a post with another `account_id`, and a new test accepts each display name. The edited tests wait 30 seconds and do not find a shorter delay; new tests check the exact times.

| File in `tests/` | Edit and reason |
| --- | --- |
| `test_live_discovery.py` | The test post gets `account_id` and a different display name. The delay is 30 seconds. The mapper is v2. |
| `test_live_schedules.py` | The delay is 30 seconds. |
| `test_s27_avoidance.py` | The handle moves to `account_id`. |
| `test_s27_checkpoints.py` | The wait is 30 seconds, not 20. |
| `test_s27_plans.py` | The handle moves to `account_id`. |
| `test_s27_reads.py` | The wait is 30 seconds, not 20. |
| `test_source_capability_receipts.py` | The test post gets `account_id`. |
| `test_source_namespaces.py` | The test post gets `account_id`. The mapper is v2. |
| `fixtures/s28/plans.json` | Eight byte limits are 32 lower, because the test post is 32 bytes longer. |

## 5. Review and test evidence

| Evidence | Head | Result |
| --- | --- | --- |
| Contract | — | 7 criteria and 44 rows; the writer reports a test for each |
| Review round 1 (Codex Sol, four examiners) | `228bb037` | No finding |
| Validator examination | `228bb037` | Clean result confirmed: 7 of 7 criteria met, no finding. 853 + 289 + 112 tests passed, and its own comparison with the real old software gave no error. 2 other tests failed only because its folder is read-only; they pass in a writable copy. |
| Hidden acceptance tests | `228bb037` | Browser 5 of 5, Python 112 of 112 |
| Selected Python tests | `228bb037` | 7,823 passed. 29 files lost the database, ran again alone and passed (1,704 tests). 4 failures are on the known Python 3.14 list and are also at the base. |
| Selected browser-code tests | `228bb037` | 848 of 848 passed |
| Changed-line coverage | `228bb037` | 100 % (20 of 20 lines; the rule is 90 %) |

I corrected two faults in the hidden tests before this result: a Korean text that is correct on the screen, and a helper that read a task before its first run. The hidden tests need Python 3.14.

## 6. Closed
- The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- Closure: `reviews/GROUP-1-closure-note.md`.
