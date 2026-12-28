# S24 green record report

Goal: record the full check at the S24 sign-off head with the installed approval, with the trust store unchanged during the run. Product code, tests, docs and tools did not change.

**Result: the record is valid** (`valid` true, `source_unchanged` true). The check exit code is 1. The causes are lost database connections (port 6543), the 4 known `depth10000` base failures and one timing failure (`test_e70_dr3…`). 176 different tests failed or had an error in the record. 172 of them passed alone in a rerun. The other 4 are the `depth10000` tests.

## Identity

- Worker: `implementor2`. Worktree `/Users/makinarocks/smi-b`, branch `integration/pilot-roadmap-b`, not pushed. At the start I ran `git merge --ff-only coord/pilot-roadmap` (`ff9ed870` to `c3785277`, scratch files only), as the last paragraph of the ticket says. The record does not use the branch.
- H (sign-off head, parent of the approval commit `0b4bbb8b`): `c9907d36323108068d39dfd58f07e2c929d9ffd3`.
- Guard base: `b552ca933045fb33e94901b95754d109acc3104d`. Label `S24-final`. Python 3.13.9. Node v25.2.1.
- Temporary detached worktree: `/private/tmp/claude-501/s24-final-wt` at H. It was clean before the record, after the record and after the reruns. The Node parser came from `npm ci --prefix tools --ignore-scripts`. I removed the worktree after the reruns.
- Trust store `<git-common-dir>/h1-trust/context.json`: modification time 2026-12-28 13:36:42 and size 5584 bytes, the same before the record, after the record and after the reruns (stat only).

## The record

- One attempt, 13:37:52 to 17:42:39 KST. `--rerun` was not necessary: the identity includes the approval context, so the earlier `S24-signoff` record at H has a different identity.
- Command (from the temporary worktree root): `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base b552ca933045fb33e94901b95754d109acc3104d --label S24-final`
- Run ID (the record file stem): `c9907d363231-1798432678578169000-8f8a18a018df40bf8d607a00a53c4d17`. Identity `16c4a579e35a6db260702fc386f31928e1aecf3e854f768eed9c82564c497ab4`.
- Record: `.scratch/pilot-roadmap/harness/check-records/c9907d363231-1798432678578169000-8f8a18a018df40bf8d607a00a53c4d17.json` (log: the same stem with `.log`).
- Wrapper exit code: 1. Recorder output: `check_record: CHECK_FAILED`.
- Record fields: `exit_code` 1, `valid` true, `source_unchanged` true, `launch_error` null, `termination` null, stages `node` completed and `python` completed, `duration_s` 14679.6.
- Guard: the installed approval is accepted; no diagnostic. ruff passed. mypy: 16 changed files, no issues. Import contracts: 11 kept, 0 broken. Docs passed. Client catalogs: 4668 keys in EN/KO, 1731 references.
- Node: 1047 tests, 1047 pass, 0 fail, 0 cancelled, 0 skipped.
- Python: 10490 passed, 10 failed, 170 errors, 0 skipped (pytest 12022.6 s).

### The failures of the record

The log has 175 `psycopg.OperationalError: … port 6543 failed: server closed the connection unexpectedly` results: all 170 errors and 5 of the 10 failures. 4 tests have a failure and a teardown error, so 180 result lines are 176 different tests. S24 changes none of these 8 files.

| File | Failed | Errors | Cause |
|---|---|---|---|
| `test_discovery_rows.py` | 2 | | `test_e12_e19…`: lost connection. `test_e70_dr3…`: `TypeError: '>' not supported between instances of 'str' and 'NoneType'` at line 470 (the third runtime had no tick yet). The S23 final record has the same failure at the same line. |
| `test_research_r1.py` | 1 | 11 | lost connection |
| `test_research_r1_display.py` | | 1 | lost connection |
| `test_research_reads.py` | | 20 | lost connection |
| `test_s27_plans.py` | 1 | 56 | lost connection |
| `test_s27_reads.py` | 2 | 82 | lost connection |
| `test_source_selection_gatefix2.py` | 3 (`test_gf7…[depth10000-…]`) | | `AttributeError: 'str' object has no attribute 'get'` at `src/smi_tasks/plans/__init__.py:230`. They fail at the base `b552ca93` too on Python 3.13.9. |
| `test_source_selection_tasks.py` | 1 (`test_r33…[depth10000]`) | | the same error, and it fails at the base too |

### Reruns of the failing files alone (at H, after the record)

One wrapper command at a time, 17:42 to 18:22 KST.

| File | Round 1 | Round 2 | Round 3 | Round 4 |
|---|---|---|---|---|
| `test_discovery_rows.py` | 1 failed, 22 passed, 6 errors (7 lost connections, from `test_e12_e19…` on) | the same: 1 failed, 22 passed, 6 errors | without `test_e12_e19…`: 27 passed. `test_e12_e19…` alone: 1 failed, 1 error (lost connections) | `test_e12_e19…` alone: **1 passed** (538 s) |
| `test_research_r1.py` | 28 errors (lost connections, 0.4 s; it started directly after `test_discovery_rows.py`) | 28 passed | | |
| `test_research_r1_display.py` | 2 passed | | | |
| `test_research_reads.py` | 20 passed | | | |
| `test_s27_plans.py` | 93 passed | | | |
| `test_s27_reads.py` | 179 passed | | | |
| `test_source_selection_gatefix2.py` | 3 failed, 111 passed (the same 3 `depth10000` tests) | | | |
| `test_source_selection_tasks.py` | 1 failed, 96 passed (the same `depth10000` test) | | | |

A script compared the failing IDs. 172 of the 176 tests passed alone in at least one rerun. The 4 others are exactly the known `depth10000` base failures.

`test_e12_e19…` is the least stable: it lost the connection in the record and in rounds 1, 2 and 3, and it passed only in round 4. It also passed on the same commit in the sign-off prep rerun (13:06 to 13:35 KST). Each failure was a lost connection; no assertion failed.

The cause of the lost connections is not proven. `test_e12_e19…` opens very many short connections. I counted the closed connections in TIME_WAIT on port 6543: 5335 after the failed round 3, and a maximum of 5710 during the passed round 4. Thus this count does not explain the failures.

## Files

- This report only (scratch). No product code, test, doc, tool or protected file changed.
- Rerun logs are in the session scratchpad and are not committed. The record log is in the check-records directory.
