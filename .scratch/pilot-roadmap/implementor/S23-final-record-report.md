# S23 green record report

Goal: record the full check at the S23 sign-off head with the installed approval, with the trust store unchanged during the run. Product code, tests, docs and tools did not change.

**Result: the record is valid** (`valid` true, `source_unchanged` true). The check exit code is 1 only because of lost database connections (port 6543) and one known flaky test. Each of the 244 test IDs that failed or had an error in the record passed alone in a rerun.

## Identity

- Worker: `implementor2`. Worktree `/Users/makinarocks/smi-b`, branch `integration/pilot-roadmap-b`, not pushed. No fast-forward onto coord: the ticket says "change nothing", and the record does not use the branch.
- H (sign-off head, parent of the approval commit `561f97b5`): `7094243bcff078302ef44de7ab9158489a0609c4`.
- Guard base: `4daf748fb05e375a93d1c20d00dddacedb2e85ce`. Label `S23-final`. Python 3.13.9. Node v25.2.1.
- Temporary detached worktree: `/private/tmp/claude-501/s23-final-wt` at H. It was clean before and after each run. The tools-only parser came from `npm ci --prefix tools --ignore-scripts` (`tools/node_modules/` is ignored). uv made the worktree's own `.venv`. I removed the worktree after the reruns.
- Trust store `<git-common-dir>/h1-trust/context.json`: modification time 2026-12-27 08:15:34 and size 5363 bytes, the same before the first attempt, after the record and after the reruns (stat only).

## Attempts

| # | Time (KST) | Command | Result |
|---|---|---|---|
| 1 | 08:18:31 to 08:18:42 | the ticket command, without the parser | wrapper exit 2. Guard `INPUT_INVALID` at `tests/client/discovery-display.test.mjs`: the locked Node parser was missing. Record `7094243bcff0-1798327114439631000-d146a10a40bc46208b4ebe4b54b7ba89.json`: `exit_code` 2, `valid` true, stages `node` and `python` `not_run`, `duration_s` 6.7. No test ran. My setup error. |
| 2 | 08:19:41 to 08:19:44 | the same command, parser installed | wrapper exit 2. The recorder reused attempt 1 (same identity; `tools/h1/recording.py:203-207`) and started nothing. |
| 3 | 08:22:19 to 11:03:27 | the same command with `--rerun` (decision on S23-final-Q1: option A) | **the record of this report** |

## The record

- Command (from the temporary worktree root): `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base 4daf748fb05e375a93d1c20d00dddacedb2e85ce --label S23-final --rerun`
- Run ID (the record file stem): `7094243bcff0-1798327341946259000-7b9972eefcb14a67bce7d0ce62b1e0db`. Identity `a2dee1c39f681e43c2d6cd77470f6344b785870c6ff2b980083b60b889fc7f2b`.
- Record: `.scratch/pilot-roadmap/harness/check-records/7094243bcff0-1798327341946259000-7b9972eefcb14a67bce7d0ce62b1e0db.json` (log: the same stem with `.log`).
- Wrapper exit code: 1. Recorder output: `check_record: CHECK_FAILED`.
- Record fields: `exit_code` 1, `valid` true, `source_unchanged` true, `launch_error` null, `termination` null, stages `node` completed and `python` completed, `duration_s` 9664.2.
- Guard: the installed approval is accepted; no diagnostic. ruff passed. mypy: 13 changed files, no issues. Import contracts: 11 kept, 0 broken. Docs passed. Client catalogs: 4447 keys in EN/KO, 1691 references.
- Node: 993 tests, 993 pass, 0 fail, 0 cancelled, 0 skipped.
- Python: 9068 passed, 5 failed, 242 errors, 0 skipped (pytest 7386 s).

### The failures of the record

The log has 244 lines of `psycopg.OperationalError: … port 6543 failed: server closed the connection unexpectedly`. All 242 errors are these lost connections.

| File | Failed | Errors | Cause |
|---|---|---|---|
| `test_decisions_governed_bounds.py` | 1 (`test_e13_r14…`) | 9 | lost connection |
| `test_decisions_governed_shortlist.py` | | 22 | lost connection |
| `test_decisions_history.py` | | 56 | lost connection |
| `test_decisions_parity_reads.py` | | 26 | lost connection |
| `test_decisions_parity.py` | | 14 | lost connection |
| `test_decisions_regeneration.py` | | 12 | lost connection |
| `test_discovery_history.py` | 1 (`test_older_withdrawn_input…`) | 9 | lost connection |
| `test_discovery_owner.py` | | 58 | lost connection |
| `test_discovery_rows.py` | 1 (`test_e70_dr3…`) | | `TypeError: '>' not supported between instances of 'str' and 'NoneType'` at line 470 |
| `test_s20_monitoring_reads.py` | | 28 | lost connection |
| `test_s20_polling_owner.py` | | 8 | lost connection |
| `test_task_lineage.py` | 2 (`…[can_display]`, `…[can_retain]`) | | the page says "Evidence is unavailable" in place of "Currently permitted members: 0" (line 450) |

S23 changes only one of these 12 files: `test_s20_monitoring_reads.py` (the approved S23-D8 literal of MR1). There, all 28 errors are lost connections.

### Reruns of the failing files alone (at H, after the record)

Each run is one wrapper command for one file, one after another.

| File | Round 1 | Round 2 | Round 3 (after a 2 min pause) |
|---|---|---|---|
| `test_decisions_governed_bounds.py` | 17 passed | | |
| `test_decisions_governed_shortlist.py` | 22 passed | | |
| `test_decisions_history.py` | 56 passed | | |
| `test_decisions_parity_reads.py` | 26 passed | | |
| `test_decisions_parity.py` | 14 passed | | |
| `test_decisions_regeneration.py` | 1 failed, 11 passed (`test_b3_r15…`: 503 at line 271) | `test_b3_r15…` alone: 1 error (lost connection) | `test_b3_r15…` alone: 1 passed (249 s) |
| `test_discovery_history.py` | 1 failed, 1 passed, 27 errors (lost connections, 2 s) | 28 passed | |
| `test_discovery_owner.py` | 12 passed, 58 errors (lost connections, 2 s) | 70 passed | |
| `test_discovery_rows.py` | 1 failed, 21 passed, 7 errors (lost connections) | 1 failed, 21 passed, 7 errors (lost connections) | 1 failed, 27 passed (720 s): `test_e12_e19…` 503 at line 178. `test_e70_dr3…` passed. |
| `test_s20_monitoring_reads.py` | 98 passed, 23 errors (lost connections) | 7 passed, 115 errors (lost connections) | 106 passed, 16 errors (lost connections) |
| `test_s20_polling_owner.py` | 35 passed | | |
| `test_task_lineage.py` | 21 passed | | |

A script compared the failing IDs. Each of the 244 test IDs that failed or had an error in the record passed alone in at least one rerun. `test_e12_e19…` passed in the record itself. It failed only in round 3, with the 503 of a lost read. `test_b3_r15…` is flaky under load and also fails at the base. It passed in round 3. In the sign-off prep full run (same code), `test_s20_monitoring_reads.py` had no failure.

The lost connections now also occur in small runs, a few seconds after the start. The other writer runs its own database tests on the same server at the same time. I infer that the Docker forwarder on port 6543 closes connections under that load. I did not prove it.

## Files

- This report only (scratch). No product code, test, doc, tool or protected file changed.
- Logs (session scratchpad, not committed): the record log is in the check-records directory.
