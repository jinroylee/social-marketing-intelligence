# H2-accept-fix7 report — H2-A7 (the foreign-database waiter helpers block each other across concurrent suites)

## Activation
```
$ pwd
/Users/makinarocks/smi-h2/sources/implementor/1a05a042635841a6b68b635b5f453d4c/tree
$ git rev-parse HEAD
a8de9f66aa0b490c862a6817ca6b408372198dcb
$ git branch --show-current
integration/pilot-roadmap
```
This was a fresh session in a new managed writer generation, 1a05a042635841a6b68b635b5f453d4c. The test and fix commits come from the previous Implementor session (H2-accept-fix6). This session checked them, ran the regression again, ran the proof and the record, and wrote this report.

## Commits
- **Test:** 7f891a5483b9c99467c795178c97d25a3536e876 `test(H2): failing regression for A7`
- **Fix:** b79f64c6b32d0203018a2f025dce469a107f0a16 `fix(H2): A7 give each foreign-waiter run its own advisory lock with bounded cleanup`
- a8de9f6: fix6 logs (from the previous session).
- 060cd3ebca2f35a68a6535d499603493e978706f: the fix7 failing and passing logs. This is the recorded SHA.
- This commit: the report and the neutral summary.

This session changed no code, because the check found no gap (see below). All changes are test-only, in three files that were added after base b662c7a:
- `tests/foreign_advisory_support.py`
- `tests/test_lock_coordination_isolation.py`
- `tests/test_operational_reviews_isolation.py`

No application code, no test that existed at the base, no `tools/h1/` file and no `tools/role_worktrees/AGENTS.md` changed.

## Check against the A7 correction instruction

### (1) Concurrent runs do not share a lock
The helper `tests/foreign_advisory_support.py::foreign_waiters` holds the two-int advisory key `(holder backend pid, key)` in `postgres`:
- **Distinct per run.** A backend pid is unique among the server's live sessions, so two concurrent suites never hold or wait on the same lock.
- **Probes still match.** In `pg_locks` this lock shows `objid = key` (`classid` = pid, `objsubid` = 2). The pre-A5 any-database probes (`locktype='advisory' AND objid=<key> AND NOT granted`) therefore still see the foreign waiters. The three waiters still satisfy the "≥ 3 ungranted, one advisory" count. The contract tests below show both facts.
- **Own-database probes unchanged.** The probes in the probe sites listed below filter by `pid IN (… datname=current_database())` or by `database=…`. A lock in `postgres` is never in their database.
  - tests/test_quantitative_alerts.py:296
  - tests/test_semantic_alerts.py:521
  - tests/test_alert_investigations.py:329
  - tests/test_current_comparisons.py:235/244
  - tests/test_recommendations.py:176/186
  - tests/test_operational_reviews.py:386
- **No database change.** No database is created or dropped.

### (2) Every wait is bounded
| Wait | Limit |
|---|---|
| Connect | `connect_timeout` = 10 s on the probe, the holder, the waiters and the control session |
| Holder acquire | `lock_timeout` = 10 s |
| Waiters queueing | 10 s deadline, then an assertion |
| Release | Each waiter must take and release the lock within 10 s (`concurrent.futures.wait` with a deadline), then an assertion |
| Leftover waiters | `pg_cancel_backend`, then `pg_terminate_backend`. Each step waits 5 s. If any waiter is still running after that, an assertion fails |
| Executor | `shutdown(wait=False, cancel_futures=True)`. The executor is never joined without a limit |
| Overlap driver | Each step has a 10 s limit. If a step is late, the driver terminates only the backends this run opened that belong to its own database user. Run errors come back through futures |

**Residual limit (no change):** a waiter backend that survives `pg_terminate_backend` cannot be bounded in-process. psycopg's connection exit takes the connection lock, and the worker thread holds that lock. This needs a server that does not end a terminated backend, which is outside what a test can control. Before that point, the A7 assertion fails with a clear message.

### (3) Test-first regression
The test `test_A7_two_overlapping_runs_hold_and_release_within_deadlines` is in both isolation files. Run A holds its lock. Run B enters while A is inside. A exits while B is inside. Then B exits. This is how two role suites run the helper.

**Failing run.** I restored the three files from 7f891a5 in the working tree (the regression with the old helpers) and ran them through the managed wrapper:
- Run id: `implementor-20261119183504-71821`
- Result: `2 failed, 28 deselected in 22.07s`, exit 1
- Message: `AssertionError: run B did not enter while run A held its foreign lock within 10s`
- Log: `H2-accept-fix7-A7-failing.log`

I restored the files to HEAD after the run.

**Passing run at a8de9f6.** Both isolation files in full, through the managed wrapper:
- Run id: `implementor-20261119183541-72359`
- Result: `32 passed in 257.93s`, exit 0
- Log: `H2-accept-fix7-A7-passing.log`

This run includes all A4/A5 tests and the contract tests:
- `test_A7_foreign_waiters_still_match_any_database_probes`: any-database count ≥ 3, own-database count 0.
- `test_A7_foreign_waiter_still_matches_a_key_only_probe`.

### (4) Other fixed-key helpers I checked
- **`tests/test_operational_reviews_isolation.py::foreign_waiter`** (key 937438, `postgres`): it had the same pattern. It now uses the shared helper with one waiter and has its own A7 overlap regression.
- **`tests/test_lock_coordination_isolation.py::foreign_waiters`** (keys 937430, 937431, 937432, 140014, 150015, `postgres`): it now uses the shared helper.
- **Fixed advisory keys in the role's own database (`stack`/DSN database), not shared between roles:**
  - `tests/test_quantitative_alerts.py` (937430)
  - `tests/test_semantic_alerts.py` (937431)
  - `tests/test_alert_investigations.py` (937432)
  - `tests/test_current_comparisons.py` (140014)
  - `tests/test_recommendations.py` (150015)
  - `tests/test_operational_reviews.py` (937438)
  - `tests/test_ranked_recommendations.py` (937490)
  - `tests/test_monitoring_promotion.py` (`hashtext(gate)`)
- **`tests/test_role_worktrees*.py`, `tests/role_worktrees_support.py`:** these tests use only controlled or synthetic connections (`dbname=<role>` fixtures, fake `psycopg.connect`) and no real shared database.
- **`tools/role_worktrees/database.py`:** the advisory locks for the managed run's lock probe and lease are tool code, not a test helper. They are out of scope for a test-only change, and the scope check left them unchanged.
- **Search used:** `git grep` for `'postgres'`, `template1`, `dbname` overrides, `make_conninfo`/`conninfo_to_dict` and `pg_advisory*` under `tests/`, `tools/` and `src/`. No other test connects to a database shared between roles.

## Managed proof run
Command:
```
dbtest_lock.sh --managed implementor -- uv run --locked python tools/check.py \
  --base b662c7a346cda5e62b6013fac5a0904d6905162c \
  --events-file /Users/makinarocks/smi-h2/outputs/implementor/1a05a042635841a6b68b635b5f453d4c/dispatches/H2-accept-fix7/proof.events.jsonl
```
It was started with VIRTUAL_ENV set to the control checkout's `.venv`.

| Field | Value |
|---|---|
| run_id | `implementor-20261119184015-74135` |
| status / origin | `child` / `child` |
| child code | 0 |
| wrapper exit | 0 |
| duration | 2209 s |
| source_sha | a8de9f66aa0b490c862a6817ca6b408372198dcb |
| lock_probe | three acquisitions true, `fourth_review` false, cleanup true |
| guard | `base=b662c7a…`, exit 0, no diagnostic |
| lint, docs, client_catalog, database stages | exit 0 |
| Node | 49 tests, 49 pass, 0 fail, 0 cancelled |
| Python | `3112 passed in 2199.59s` |
| frames | `finish` offset 7905 = `stdout.log` size 7905 bytes (no pre-runner output) |

Run output: `/Users/makinarocks/smi-h2/outputs/implementor/1a05a042635841a6b68b635b5f453d4c/runs/implementor-20261119184015-74135/`

## Product record
Command (in the writer, on clean commit 060cd3e):
```
uv run --locked python tools/check_record.py --base b662c7a346cda5e62b6013fac5a0904d6905162c --label H2-accept-fix7
```
- exit 0, `check_record: RECORDED`, valid true, `source_unchanged` true
- record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/060cd3ebca2f-1795083453401969000-90a2d4f17b69471a8b54e9ba78b6ed05.json`
- sha 060cd3ebca2f35a68a6535d499603493e978706f, base b662c7a
- guard clean (no diagnostic)
- Python: 3112 passed, 0 failed, 0 errors, 0 skipped, 0 deselected
- Node: 49 pass, 0 fail, 0 cancelled
- both stages completed; duration 2332 s
