# S16 final record report

Goal: record the S16 product check at the clean final head after the owner approved S16 (decision `S16-signoff-2026-12-20`). Nothing in product code, tests, docs or tools changed.

## Preconditions

- `git status` was clean. `git merge --ff-only coord/pilot-roadmap` gave `2428c6b8`, with `.scratch` files only.
- `git diff --stat 6ae04fc7d86b72dc17950848e80fb9cbfa996219 HEAD -- . ':!.scratch'` was empty.

## Record

| Field | Value |
|---|---|
| HEAD | `2428c6b814c8e87cddcf6940ff068f25e682edc2` |
| Command | `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base b1220cd785d158629ebc7ef236ce2ce43a1cfae5 --label S16-final` |
| Run id | `implementor-20261220231756-13852` |
| Wrapper exit code | 1 |
| Record | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2428c6b814c8-1797776279120596000-7095276f92cb4319b51549b975e45df9.json` |
| Record exit code | 1 (CHECK_FAILED) |
| valid / source_unchanged | true / true |
| Stages | python completed, node completed |
| Python counts | 6,826 passed, 1 failed, 0 errors, 0 skipped |
| Node counts | 416 passed, 0 failed, 0 cancelled |
| Guard | no diagnostic in the record log: the installed S16 approval covers the 7 protected paths and the 4 edited test files |
| Duration | 11,330 s (record `duration_s`). The pytest part took 9,153 s |

## Failing stage and test

- Stage: python.
- Test: `tests/test_h1_round6.py::test_recorder_persists_flushed_output_before_child_exit`.
- Diagnostic: `tests/test_h1_round6.py:198` in `live_payload`, `group=os.getpgid(int(ready.read_text()))` raised `ValueError: invalid literal for int() with base 10: ''`.
- The test saw the `ready` file before the producer wrote its process id into it, so the file was empty. This is a timing race in the test harness. It is not the database connection error of the previous run.
- S16 did not change this file (`git log b1220cd7..HEAD -- tests/test_h1_round6.py` is empty).
- I fixed nothing, as the request says.

## Rerun of the failing file only

- Command: `dbtest_lock.sh --managed implementor -- uv run --locked python -m pytest -q -p no:cacheprovider tests/test_h1_round6.py` at the same HEAD.
- Run id `implementor-20261221022706-26025`: 139 passed, 0 failed, exit 0, 69 s.
- I did not rerun the whole record. The coordinator decides whether a second full record is necessary.

## Lessons applied

- IMPLEM-003: the record ran through the shared recorder entry point, not through direct pytest.
- IMPLEM-007: the documented record command ran once for real.
