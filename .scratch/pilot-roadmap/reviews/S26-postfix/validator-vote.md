# S26 post-review fix: validator vote

NO FINDINGS

Step 0: pwd `/Users/makinarocks/smi-h2/sources/validator/c76b62fef7564043b125fb0324078fc3/tree`; HEAD `abd984c62c624a011584f69b9d28534042027945`; `git branch --show-current` printed nothing (detached HEAD).
Scope: commits 0ddc7d44, 7cbd5613, abd984c6.

## 1. The fix
- `src/smi_costs/store.py` (`_operation_view`, `actuals`) writes `commercial_charge` as false (synthetic basis), null (provider basis) or `UNREADABLE`. `none(YES_NO, 'notVerified')` (`spending-display.mjs:131`) accepts exactly these.
- Real SR3 bodies from PostgreSQL, rendered by the real screen module, 27 operations:
  false: "No" / "아니요"; null: "Not verified" / "확인되지 않음".
- Damaged `measurement_basis` of the stored scope (SQL): the marker, shown as "The stored value cannot be read" / "저장된 값을 읽을 수 없습니다".

## 2. The other leaves
- Probe `probe/test_probe.py` with `probe/walk.mjs` (result `probe/out.json`): real producers, then SR1 (operator and viewer), SR2 (all, first page of 2, one scope), SR3 (27 operations), SR4 and one SC1 receipt. Each leaf is compared by JSON type with its kind and rendered in EN and KO.
- States covered: paused, zero rate, past period, exhausted, over ceiling, lost response, guard refusal (known and unknown code), bound violation (synthetic and provider), deferred provider (open and reconciled), forecast-only (settled, violated, lost), very large amounts, a zero commitment, period years 0001 to 9999, a definition that differs.
- Result: 0 valid values shown as unreadable or as an unknown code, 0 type mismatches, 0 wire keys without a schema leaf, 0 missing required codes.
- Not visited by the probe: `error.reason` and `error.current_digest`; and the `operation_*` statement keys below an allowance view, which the owner writes only in the SR3 statement (visited there). The Node tests cover the error reasons.
- Not produced by the probe: a true truncation flag, task coverage `unknown`, a non-null `task_wait`. By reading: the flags are booleans in `spending_reads.py`, and `unknown` is in the `taskCoverage` map.
- The code maps equal their owner sets (`tests/test_s26_client_display.py`, 5 passed in a writable copy; see Runs).

## 3. The new tests
- Fix reverted in a scratch copy: both new tests of `spending-display-gf2.test.mjs` fail (26 pass, 2 fail). The second one names the 5 synthetic operations.
- The sign-off tests do not assert this leaf and are not expected to fail on the revert. Ten client mutations (`probe/mut.py`) were each caught: 7 by the Python sign-off tests, 1 by the markup test, 2 by the two fix tests.
- The seven Python sign-off tests: six failed under at least one mutation, and so did the seventh (`test_a_task_without_an_operation_shows_no_control_value`, mutation m7). No empty or always-true assertion found.

## 4. Existing tests
- `git diff dc0356e0 abd984c6 -- tests` has 0 removed lines. The three commits only add tests.

## Runs
- Node `tests/client/spending*.test.mjs`: 50 passed. `tools/check_client.mjs`: passed.
- Managed: `test_s26_signoff_checks.py`, `test_s26_client_display.py`, `test_s26_client_values.py`: 14 passed, 1 failed.
- The failure is `test_e127_the_drift_test_sees_a_new_guard_literal_in_a_copy_of_a_store`: `PermissionError` on its own copy of `src/smi_campaigns/store.py`. The managed validator worktree is read-only (mode 0444), and the test copies the mode. In a writable copy of the same HEAD the file gives 5 passed. It is not a product problem and not from these commits.
- The full suite was not run, as the ticket says.
