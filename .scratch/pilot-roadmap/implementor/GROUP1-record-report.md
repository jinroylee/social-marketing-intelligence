# GROUP1 final record report (S28, M2, L1 and D1)

Goal: one full recorded check of the group with the installed approval. I changed no product code, test, document or tool.

**The record is valid but not green.** One of 12,803 Python tests failed. It passed in the rerun of its file. **The changed-line coverage stage did not run**, because `tools/check.py` stops when the Python stage fails.

| Fact | Value |
| --- | --- |
| HEAD | `c80118fb901bdc06389acaaea09f8f77530d896f`, branch `integration/pilot-roadmap-b` |
| Base | `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b` |
| Label | `S28-M2-L1-D1-final` |
| Record | `.scratch/pilot-roadmap/harness/check-records/c80118fb901b-1798557236882636000-b961894e405b4c91b28dad79d30fe80e.json` (the log has the same name with `.log`) |
| Identity | `58c0b1c04868d39f70c35f15ad332c7418f4e5ba029eaa66f964de9f94e82e86` |
| Result | `CHECK_FAILED`, `exit_code` 1, `valid` true, `source_unchanged` true, `launch_error` null, `termination` null |
| Attempts | one, 2026-12-30 00:13:54 to 04:52:43 KST |
| Python 3.13.9 | 12,802 passed, 1 failed, 0 errors, 0 skipped, 0 deselected, 0 xfailed |
| Node | 1,154 passed, 0 failed, 0 cancelled, 0 skipped |
| Changed-line coverage | no value |
| Duration | 16723 s (4 h 39 min) |

## Start checks

- The tree was clean, and `git merge --ff-only coord/pilot-roadmap` passed.
- The paths of the ticket have no difference from `b52bb4c6`.
- Python was 3.13.9. The tree had no untracked file and no `.hypothesis` directory.
- The guard against the base had the exit code 0.

## Stages

| Stage | Result | Duration |
| --- | --- | --- |
| guard | passed with the installed approval | not in the record |
| lint | passed | not in the record |
| types | passed, 26 changed files | not in the record |
| imports | passed, 12 contracts kept | not in the record |
| docs | passed | not in the record |
| client catalog | passed, 5,088 keys, 1,815 references | not in the record |
| Node | passed | 2,312 s |
| database | passed | not in the record |
| Python | **failed**, exit code 1 | 14,397 s |
| changed-line coverage | **did not run** | none |

## The failed test

`tests/test_discovery_rows.py::test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart`

| Run | Outcome |
| --- | --- |
| Record | failed at line 470: `TypeError: '>' not supported between instances of 'str' and 'NoneType'` |
| Rerun of the file alone, one time, at the same HEAD | `28 passed in 853.04s (0:14:13)`. The test passed |

- **No lost database connection.** The log of the record has no `OperationalError` and no "server closed the connection". The log of the rerun has 0 such messages.
- **Direct cause.** The value `last_tick_at` of the third runtime was null. The runtime writes its instance row with no tick time, and it adds the tick time after its first tick. The helper `started` of the test returns at the first state `running`, which can be before that tick. Then the test pauses the process and later compares the null value. I read this in the code. I did not reproduce it.
- **The group did not change these files.** `src/smi_runtime`, `tests/test_discovery_rows.py`, `tests/runtime_support.py` and `tests/test_runtime_process.py` are equal to those at the base.
- **It is a known intermittent failure.** `harness/backlog.md` line 219 names this test. The records `4daf748fb05e-…`, `7094243bcff0-1798327341946259000-…` and `c9907d363231-…` have the same error at the same line.

The four `depth10000` failures of the earlier tickets did not occur in this record.

## Ten slowest test files

The record has no times for test files.

## Notes

- The recorder writes to the control checkout. The commit of this report has copies of the seven record files.
- The coverage of this record cannot be calculated later, because the check deletes its coverage file at the end.
- I started no second record, as the ticket says.
