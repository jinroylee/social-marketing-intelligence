# S16 final record report, second run

Goal: record the S16 product check a second time at the clean final head. The first record (`2428c6b8`, see `S16-final-record-report.md`) failed on one test that S16 did not change. Nothing in product code, tests, docs or tools changed.

## Preconditions

- `git status` was clean. `git merge --ff-only coord/pilot-roadmap` gave `6c06afa9`, with `.scratch` files only.
- `git diff --stat 6ae04fc7d86b72dc17950848e80fb9cbfa996219 HEAD -- . ':!.scratch'` was empty.
- No test, recorder or Node run was active on the machine when the run started.

## Record

| Field | Value |
|---|---|
| HEAD | `6c06afa947652430f82ae9b10aaeb304895f2006` |
| Command | `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base b1220cd785d158629ebc7ef236ce2ce43a1cfae5 --label S16-final` |
| Run id | `implementor-20261221022919-31577` |
| Wrapper exit code | 1 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/6c06afa94765-1797787762428429000-86afc820d1344b40937c13c89010c0b5.json` |
| Record exit code | 1 (CHECK_FAILED) |
| valid / source_unchanged | true / true |
| Stages | python completed, node completed |
| Python counts | 6,826 passed, 1 failed, 0 errors, 0 skipped |
| Node counts | 416 passed, 0 failed, 0 cancelled |
| Guard | no PROTECTED_CHANGE, TEST_CHANGE or ASSERTION_CHANGE line in the record log |
| Duration | 12,003 s (record `duration_s`). The pytest part took 9,836 s |

## Failing stage and test

- Stage: python.
- Test: `tests/test_h1_round6.py::test_runner_forwards_flushed_output_before_child_exit`. This is a different test from the first record's failure, `test_recorder_persists_flushed_output_before_child_exit`.
- Diagnostic: `tests/test_h1_round6.py:198` in `live_payload`, `group=os.getpgid(int(ready.read_text()))` raised `ValueError: invalid literal for int() with base 10: ''`. This is the same line and error as in the first record.
- Cause (from reading the test): the two tests share the helpers `producer` and `live_payload`.
  - `producer` (line 183) writes the signal file with `open(ready,'w')` and then `f.write(pid)`, so the file exists while it is still empty.
  - `live_payload` (lines 194–198) waits only until `ready.exists()` and then reads the content. On a loaded machine, it can read the file between the create and the write.
  - This is a timing race in the test helper, not a product fault and not the database connection error.
- S16 did not change this file (`git log b1220cd7..HEAD -- tests/test_h1_round6.py` is empty).
- The test passes alone: run `implementor-20261221022706-26025` (file only, managed lock, same content outside `.scratch`) gave 139 passed and 0 failed for `tests/test_h1_round6.py`.
- As the request says, I fixed nothing and did not rerun.

## Lessons applied

- IMPLEM-003: the record ran through the shared recorder entry point, not through direct pytest.
- IMPLEM-007: the documented record command ran once for real.
