# Group sign-off pack: S28, M2, L1 and D1 (2026-12-29)

The four ticket packs give the details: `S28-signoff-pack.md`, `M2-signoff-pack.md`, `L1-signoff-pack.md`, `D1-signoff-pack.md`. This page lists only what is common to the group.

## 1. State

- All four tickets are built and reviewed. The recorded head is `16331f58`.
- No BLOCKER and no MAJOR finding is open. One MINOR known issue is open: S28-V1.
- The full recorded check is green. The four tickets closed on 2026-12-30.

## 2. The approval

- You pre-approved the sign-offs on 2026-12-24. The approval entry `S28-M2-L1-D1-signoff` is installed. The earlier 26 entries did not change, and a backup of the file exists.
- It covers 32 exact files: 12 protected files and 20 existing test files. The guard refuses each other change.
- D1 needs no approval.

| Note | Check that existed before | Now |
| --- | --- | --- |
| N1 (L1) | A post with a display name that is not the handle is refused. | Reversed on purpose. The handle in `account_id` is checked in its place. |
| N2 (L1) | The next request waits 10 seconds. | 30 seconds. New tests check the exact time on both sides. |
| N3 (S28) | No code word shows on the screen. | The new code `caption` is exempt, because it is also an ordinary word. One new test checks it on two cases. |

## 3. One extra correction (G1-C1)

- This is outside the four tickets. You did not ask for it, so please look at it.
- **What**: one line in `src/smi_tasks/plans/__init__.py` (from ticket S27). A damaged saved checkpoint stopped the task with a program error. Now the task gives the normal refusal.
- **Why now**: four known tests failed on Python 3.13 because of this line. The group rule says that a failed stage blocks closure.
- **Check**: 595 of 595 tests of the seven affected files pass on Python 3.13 and on 3.14. The Validator had no finding.

## 4. One corrected test (G1-C2)

- **What**: `test_e70` in `tests/test_discovery_rows.py`. The test starts, kills and freezes a real program. It read the state of the program before the first cycle, and later it compared an empty time value.
- **Change**: one more wait of two lines (one is a comment). No check and no time limit changed. The product did not change.
- **History**: the test failed at random since ticket S16. It stopped the first recorded check.
- **Approval**: this is one more existing test file, so there is a second approval entry, `S28-M2-L1-D1-signoff-2`. The Coordinator decided the edit under your standing order.

## 5. The recorded check

| Record | Result |
| --- | --- |
| First, 2026-12-30 00:13 to 04:52, Python 3.13 | Not green. Browser code 1,154 of 1,154. Python 12,802 of 12,803, `test_e70` failed. The coverage stage did not run. |
| Second, 2026-12-30 05:27 to 10:06, Python 3.13 | **Green, all ten stages.** Browser code 1,154 of 1,154. Python 12,803 of 12,803. Changed-line coverage 99.23 % (651 lines, 5 missing; the limit is 90 %). |

- Python 3.13 is the version of the CI. The earlier records used Python 3.14, where seven other known tests fail. The seven failures existed before this group. They stay in the backlog.
