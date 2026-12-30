# GROUP1 second final record report (S28, M2, L1 and D1)

Goal: one full recorded check of the group with the installed approvals. I changed no product code, test, document or tool.

**The record is valid and green.** All stages passed, and the changed-line coverage is 99.23 %.

| Fact | Value |
| --- | --- |
| HEAD | `16331f58ea469b10d33cac713fc55fc602a627c9`, branch `integration/pilot-roadmap-b` |
| Base | `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b` |
| Label | `S28-M2-L1-D1-final` |
| Record | `.scratch/pilot-roadmap/harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json` (the log has the same name with `.log`) |
| Identity | `faf28576563522c9e4091a1a49c89852dade2f40f74c7921de798d68730cf5bc` |
| Result | `RECORDED`, `exit_code` 0, `valid` true, `source_unchanged` true, `launch_error` null, `termination` null |
| Attempts at this HEAD | one, 2026-12-30 05:27:07 to 10:06:12 KST |
| Python 3.13.9 | 12,803 passed, 0 failed, 0 errors, 0 skipped, 0 deselected, 0 xfailed |
| Node | 1,154 passed, 0 failed, 0 cancelled, 0 skipped |
| Changed-line coverage | 99.23 %: 651 lines, 5 missing. The limit is 90 % |
| Duration | 16,741 s (4 h 39 min) |

## Start checks

- The tree was clean, and `git merge --ff-only coord/pilot-roadmap` passed.
- The paths of the ticket have no difference from `6afafcd9`.
- Python was 3.13.9. The tree had no untracked file and no `.hypothesis` directory.
- The guard against the base had the exit code 0.

In `src`, `tests`, `tools` and `docs`, the only difference from the first record (`c80118fb`) is two new lines in `tests/test_discovery_rows.py`.

## Stages

| Stage | Result | Duration |
| --- | --- | --- |
| guard | passed with the installed approvals | not in the record |
| lint | passed | not in the record |
| types | passed, 26 changed files | not in the record |
| imports | passed, 12 contracts kept | not in the record |
| docs | passed | not in the record |
| client catalog | passed, 5,088 keys, 1,815 references | not in the record |
| Node | passed | 2,284 s |
| database | passed | not in the record |
| Python | passed | 14,443 s |
| changed-line coverage | passed | not in the record |

## Coverage

Of the 24 changed product files that the stage lists, 22 have 100 %. The other two:

| File | Coverage | Missing lines |
| --- | --- | --- |
| `src/smi_ingestion/adapters/bright_data.py` | 98.5 % | 775, 776, 973 |
| `src/smi_tasks/plans/__init__.py` | 97.9 % | 313, 391 |

The stage measures Python only. It has no value for the changed `.mjs` files.

## Failures

None, so no test file ran again. The log has no lost database connection.

`tests/test_discovery_rows.py::test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart`, which failed in the first record, passed.

## Ten slowest test files

The record has no times for test files.

## Notes

- The recorder writes to the control checkout. The commit of this report has exact copies of the files of this record.
- The tree and HEAD were the same before and after the run.
