# S19 round 3 summary

| | Commit |
|---|---|
| Base | `b1f744d27dc1ad14905acaeede913fd83a0e022c` |
| Previous head | `9e978c5` |
| Final code head | `f36f1923520f60842af14b837571980e9a76bc1e` |

## Changes

- **S19-R2-C1.** `RecentMonitoring.read_window_in_transaction` in `src/smi_monitoring/recent/store.py` runs its window query on a new cursor. That cursor's JSON loader keeps an integer with more than 4300 digits as its digit text; other integers decode as `int`, as before. A stored `acquisition.elapsed_seconds` integer of any digit count or sign gives `retrieval_bound_seconds: null` without an exception, and the class is `incomplete`. `metrics_retrieved_at` and `collection_saturated` keep their normal projection. The caller's connection adapters and the shared `Database` are unchanged.
- **S19-R2-C2.** In `docs/monitoring.md` §Configured quantitative volume assessments, line 233 gets one added sentence: under `distinct-post-volume-live-page-v1`, an unknown capture time does not by itself make a live window not assessable, because the sample class decides.

## Files

- `src/smi_monitoring/recent/store.py`
- `docs/monitoring.md`
- `tests/test_s19_r2_fixes.py` (new)

## Tests

`tests/test_s19_r2_fixes.py` has 10 cases:

- 4 oversized-integer cases
- 5 in-limit controls
- 1 assessment case

| Run | Result |
|---|---|
| At `c2dcf96` | 5 failed with `ValueError`; 5 controls passed |
| At `4246d40` | all 10 passed (219 passed with the earlier S19 and recent suites) |
| Full managed pytest at `f36f192` | 3337 passed (run `implementor-20261120121859-28724`) |
| Check record `S19-r3` | valid, exit code 1. The only diagnostics are three `PROTECTED_CHANGE` lines for the S19 AGENTS.md files. Test stages: `not_run` |

Ruff and `tools/check_docs.py` passed.
