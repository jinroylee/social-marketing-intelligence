# S22 green record report, second run

Goal: record the full check at the S22 sign-off head with the installed approval, with the trust store unchanged during the run (decision on S22-final-Q1: option B). Product code, tests, docs and tools did not change.

**Result: the record is valid** (`valid` true, `source_unchanged` true). The check exit code is 1 only because of one lost database connection in a file that S22 does not change. That file passes alone.

## Identity

- Worker: `implementor2`. Worktree `/Users/makinarocks/smi-b`, branch `integration/pilot-roadmap-b`, not pushed. No fast-forward onto coord (decision S22-D5; the record does not use the branch).
- H (sign-off head, parent of the approval commit `1c48f078`): `4daf748fb05e375a93d1c20d00dddacedb2e85ce`.
- Guard base: `1ca76ac785fa34728de4768471ac0b3a241f5586`. Label `S22-final2`. Python 3.13.9.
- Temporary detached worktree: `/private/tmp/claude-501/s22-final2-wt` at H. It was clean before the run and after the run, and I removed it after the rerun. The tools-only parser came from `npm ci --prefix tools --ignore-scripts`.

## The record

- Command (from the temporary worktree root): `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base 1ca76ac785fa34728de4768471ac0b3a241f5586 --label S22-final2`
- Time: 13:29:05 to 16:31:40 KST. The record gives `duration_s` 10949.3.
- Wrapper exit code: 1. Recorder output: `check_record: CHECK_FAILED`.
- Record: `.scratch/pilot-roadmap/harness/check-records/4daf748fb05e-1798259349596512000-0851d67d99524610b8348064ab0d6e22.json` (identity `08fbffc5…`; the run ID is the record file stem).
- Record fields: `exit_code` 1, `valid` true, `source_unchanged` true, `launch_error` null, `termination` null, stages `node` completed and `python` completed.
- Guard (the installed approval is accepted; no diagnostic), ruff, mypy (9 changed files), import contracts (11 kept, 0 broken), docs and client catalogs (4367 keys, 1666 references) passed.
- Node: 973 tests, 973 pass, 0 fail, 0 cancelled, 0 skipped.
- Python: 8839 passed, 1 failed, 1 error, 0 skipped (pytest 8552 s).
- Trust store: modification time 2026-12-26 12:11:45 and size 4921 bytes, the same before and after the run. I read only the file data, not the store.

### The failing test

- `tests/test_decisions_regeneration.py::test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts`: failed with 503 at line 271, and an error at teardown: `psycopg.OperationalError: … port 6543 failed: server closed the connection unexpectedly`. This is the only lost connection in the log.
- S22 does not change this file (`git diff --stat 1ca76ac7 4daf748f -- tests/test_decisions_regeneration.py` is empty).

### Rerun of the failing file alone (at H, after the record)

- `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked pytest -q --tb=short tests/test_decisions_regeneration.py`: exit 0, 12 passed (384 s), no lost connection.

## Compared with the first run

The first record (`S22-final`, `4daf748fb05e-1798248218948686000-…json`) was invalid because the trust store changed at 12:11:45 during that run, and it had 4 failed and 16 errors from lost connections. This run had a frozen trust store and only one lost connection.
