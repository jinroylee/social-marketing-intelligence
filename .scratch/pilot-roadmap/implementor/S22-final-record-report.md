# S22 green record report

Goal: record the full check at the S22 sign-off head with the installed approval. Product code, tests, docs and tools did not change.

**Result: the record is not valid.** It has two independent causes:

1. Python stage: 4 failed and 16 errors. All are lost database connections on port 6543, or the result of one.
2. `source_unchanged` is `false`. The trust store changed during the run (see "Why source_unchanged is false").

I fixed nothing and did not run the record again (ticket rule).

## Identity

- Worker: `implementor2`. Worktree `/Users/makinarocks/smi-b`, branch `integration/pilot-roadmap-b`, not pushed. No fast-forward onto coord (decision S22-D5; the record does not use the branch).
- H (sign-off head, parent of the approval commit `1c48f078`): `4daf748fb05e375a93d1c20d00dddacedb2e85ce`.
- Guard base: `1ca76ac785fa34728de4768471ac0b3a241f5586`. Label `S22-final`. Python 3.13.9.
- Temporary detached worktree: `/private/tmp/claude-501/s22-final-wt` at H. It was clean before the run, and I removed it after the reruns. The tools-only parser came from `npm ci --prefix tools --ignore-scripts`. uv made the own `.venv` of the worktree.

## The record

- Command (from the temporary worktree root): `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base 1ca76ac785fa34728de4768471ac0b3a241f5586 --label S22-final`
- Time: 10:23:36 to 13:12:00 KST. The record gives `duration_s` 10099.9.
- Wrapper exit code: 2. Recorder output: `check_record: RECORD_INVALID`.
- Record: `.scratch/pilot-roadmap/harness/check-records/4daf748fb05e-1798248218948686000-033cc5f0e7024da2b58818309cbe1e6d.json` (identity `dce28343…`; the run ID is the record file stem).
- Record fields: `exit_code` 1, `valid` false, `source_unchanged` false, `launch_error` null, `termination` null, stages `node` completed and `python` completed.
- Guard, ruff, mypy (9 changed files), import contracts (11 kept, 0 broken), docs and client catalogs (4367 keys, 1666 references) passed. The guard accepted the installed approval and printed no diagnostic.
- Node: 973 tests, 973 pass, 0 fail, 0 cancelled, 0 skipped.
- Python: 8823 passed, 4 failed, 16 errors, 0 skipped (pytest 7744 s).

### Failing Python tests in the record

| Test | Cause |
|---|---|
| `test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts` | failed with 503 and an error at teardown: lost connection |
| `test_discovery_rows.py::test_e12_e19_the_owner_maximum_document_with_full_history_fits_and_every_listed_version_reads` | failed at line 172 (`configure` loop) and an error at teardown: lost connection |
| `test_discovery_rows.py::test_e18…`, `test_e42…`, `test_e68…`, `test_e80…` | errors: lost connection |
| `test_discovery_rows.py::test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart` | failed at line 470: `TypeError: '>' not supported between instances of 'str' and 'NoneType'` (`last_tick_at` is null). It ran after the lost connections of the same file, and it passed in the file rerun. |
| `test_graph_pages.py::test_e28_failed_seed_continuation_rolls_back_and_a_retry_pins_once` | failed and an error: lost connection in `evidence.start_run` |
| `test_graph_pages.py::test_e10_synthetic_visibility`, `test_ac8_result_statement_has_the_ten_items`, `test_e22_migrate_command_is_additive_and_repeatable`, 6 cases of `test_e13_malformed_query_is_refused_before_the_owner` | errors: lost connection |

The log has 18 lines of `server closed the connection unexpectedly`. S22 changes none of these 3 test files (`git diff --stat 1ca76ac7 4daf748f` is empty for them) and nothing under `src/smi_tasks`.

### Reruns of the failing files alone (at H, after the record)

| File | Result |
|---|---|
| `tests/test_decisions_regeneration.py` | 1 failed, 11 passed, 1 error (76 s): `test_b3_r15…` lost the connection again |
| `tests/test_discovery_rows.py` | 1 failed, 23 passed, 5 errors (147 s): lost connection at line 172 (`test_e12_e19…`) and after it. `test_e70…` passed. |
| `tests/test_graph_pages.py` | 180 passed (564 s) |

Earlier today (sign-off prep, at H with the same code), `test_e12_e19…` passed alone (529 s), and `test_decisions_regeneration.py` passed in a file rerun. Thus each failing test has passed at least once. The lost connections now also occur in small runs on this database. I infer that the Docker forwarder on port 6543 for `H2_IMPLEMENTOR2_DB` is not stable under the connection count of `test_e12_e19…`. I did not prove it.

## Why source_unchanged is false

`tools/h1/recording.py:254` sets `source_unchanged` to `clean(repo) and HEAD == sha and trust context digest == the digest at the start`. After the run, the worktree was clean and HEAD was H. The trust store `<git-common-dir>/h1-trust/context.json` has the modification time 2026-12-26 12:11:45, and a backup `context.json.bak-20261226121145` exists. That time is inside the run (10:23 to 13:12). Thus the trust digest changed during the run, and the record cannot be valid even without the lost connections. I read only the file times; I did not open the trust store.

## What a valid record needs

- The trust store must not change during the full run (about 2 h 50 min).
- The database connections must stay up for `test_e12_e19…` and `test_b3_r15…`.
- Then a rerun of the record (`check_record.py … --label S22-final --rerun`). I do not start it without a decision.
