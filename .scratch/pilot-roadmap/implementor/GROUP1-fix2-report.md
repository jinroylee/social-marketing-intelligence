# G1-C2: the correction of an unstable test, and the second approval of the group

State: the correction is complete. The human must install the second approval.

- Base: `bfbf766daf7a55594767634d07d25413d9989eb8`. Correction: `1aca4862dd66a16174258c94b88db0c29b28e2e7`. The commit of this report adds only scratch files.
- Nothing is pushed. No full pytest run and no recorder run.

## Proof of the fault

The runtime saves its instance before its first tick, and the instance then reads as `running`. `last_tick_at` and `next_due` are empty until `record_tick` saves the first tick. The test could read the third instance in that time.

A pytest plugin outside the repository makes the first tick of the third runtime 3 s late (`GROUP1-fix2-evidence/late_third.py`, and `late_child_sitecustomize.py` for the child process). It changes no file of the repository.

| Test | Delay | Result | Run |
| --- | --- | --- | --- |
| before the correction | 3 s | failed at line 470: `TypeError: '>' not supported between instances of 'str' and 'NoneType'` | `implementor-20261230050912-14512` |
| after the correction | 3 s | passed | `implementor-20261230050934-14703` |

This is the line and the error of the group record.

## Changed lines

`tests/test_discovery_rows.py`, 2 lines added after line 450, no line removed:

```python
        # An instance reads as running before its first tick: wait for the tick, so the last two assertions compare saved values.
        third = until(lambda: states()[third['instance_id']] if states()[third['instance_id']]['last_tick_at'] else None, what='a tick')
```

- Each assertion and each limit stays: 6 s, 6.5 s, 0.2 s and the deadlines.
- The new wait has the form and the deadline of the wait for the fourth instance in the same test.
- **An equal fault, corrected by the same line:** `latest['next_due'] != third['next_due']`. With an empty `third['next_due']` this assertion passed and checked nothing. `record_tick` saves the two values in one transaction, so the later read has the two.
- **Other steps:** the test uses only the ID of the first and of the second instance. The loop reads `heartbeat_at`, which has a value from the start. The fourth instance already waits for its tick. No other step has this fault.

## Results on Python 3.13.9

The runs were one after the other, at the correction commit with a clean tree. No run lost its database connection.

| Run | Exit | Result | Time | Run ID |
| --- | ---: | --- | ---: | --- |
| 1 | 0 | 1 passed | 8.67 s | `implementor-20261230051002-14911` |
| 2 | 0 | 1 passed | 8.77 s | `implementor-20261230051013-15394` |
| 3 | 0 | 1 passed | 8.63 s | `implementor-20261230051023-15512` |
| 4 | 0 | 1 passed | 8.74 s | `implementor-20261230051034-15862` |
| 5 | 0 | 1 passed | 8.90 s | `implementor-20261230051045-16220` |
| 6 | 0 | 1 passed | 8.65 s | `implementor-20261230051056-16671` |
| 7 | 0 | 1 passed | 8.62 s | `implementor-20261230051106-17103` |
| 8 | 0 | 1 passed | 8.75 s | `implementor-20261230051117-17724` |
| 9 | 0 | 1 passed | 8.68 s | `implementor-20261230051128-18058` |
| 10 | 0 | 1 passed | 8.73 s | `implementor-20261230051138-18171` |
| whole file | 0 | 28 passed | 785.13 s | `implementor-20261230051149-18286` |

Ruff on `src`, `tests` and `tools` passes.

## Second approval

- Group base: `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`.
- Approval commit: `4095aba599323fdfac33b3c36a687593ee416125` on the local branch `approval/S28-M2-L1-D1-signoff-2`. Its parent is the correction commit. It adds only `tools/check_approvals.json`.
- Manifest SHA-256: `68c46066fab238e551c0d5ae23b8f89bcbaefe52970111e334aa9258d2c717df`
- One entry, 33 exact paths, no wildcard. The 32 paths of the first manifest have the same hashes, modes and rules.
- The new path is `tests/test_discovery_rows.py` with the rule `TEST_CHANGE`, mode `100644`.
- With no approval, the guard gives 59 diagnostics: the 58 of the first list and one for the new path.
- In the worktree, with the installed first approval, the guard gives exit 1 and one line: `tests/test_discovery_rows.py`, `TEST_CHANGE`.

Add this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "4095aba599323fdfac33b3c36a687593ee416125", "manifest_sha256": "68c46066fab238e551c0d5ae23b8f89bcbaefe52970111e334aa9258d2c717df", "decision_id": "S28-M2-L1-D1-signoff-2"}
```

## Synthetic verification

The guard ran against a temporary clone with its own Git common directory. The clone is removed. I did not open, create or write the real trust store.

| Case | Exit | Diagnostics |
| --- | ---: | --- |
| (a) the first approval only | 1 | 1, only `tests/test_discovery_rows.py` |
| (b) the two approvals | 0 | 0 |
| (c) the second approval only | 0 | 0 |
| (d) the two approvals, the second revoked | 1 | 1, the same line as (a) |

My first attempt at these cases had an incorrect manifest hash, from a shell error of mine. The guard refused it with `APPROVAL_INVALID` in (b), (c) and (d). The table shows the second attempt, with the correct hash.

## Lessons used

IMPLEM-007 (the fault shown with a forced failure) and IMPLEM-022 (the assertion that compared an empty value now has a value).
