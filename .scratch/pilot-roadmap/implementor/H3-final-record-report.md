# H3 final record report

## Result

The recorder did not give a green record: **CHECK_FAILED, exit 1**. The record is valid, the guard reported no diagnostics, and lint, docs and Node passed. One Python timing test failed: 4097 passed, 1 failed. Per the ticket, I fixed nothing and did not rerun.

## Run

- HEAD: `51164c80389a471914a09c01e58882f08a8ce1f2` (integration/pilot-roadmap).
- Preconditions, checked before the run: `git status` clean, HEAD `51164c8`, and `git diff --stat 2a87ad2 HEAD -- . ':!.scratch'` empty.
- Command, from the worktree root: `PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 --label H3-final`
- Managed run id: `implementor-20261124135544-96019`, with the child exit code 1.
- Wrapper exit code: 1. The wrapper output is in `H3-final-record-evidence/recorder.log`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/51164c80389a-1795496146231685000-6ae9dae085644cfc9d5085ad2d67407d.json`. The script wrote it; I did not edit it.
- Lessons applied:
  - IMPLEM-003: the recorder ran through the shared entry point and the managed wrapper.
  - IMPLEM-007: one real run, with no stubs.

## Record contents

| Field | Value |
|---|---|
| `valid` | true |
| `exit_code` | 1 |
| `sha` | `51164c80389a471914a09c01e58882f08a8ce1f2` |
| `base_sha` | `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6` |
| `label` | H3-final |
| `source_unchanged` | true |
| `approval_context` | `1f7dac1d5ec424ea234de51965d1a823c5d020731737cf753e878d6e556d745d` |
| `stages` | python completed, node completed |
| Python counts | passed 4097, failed 1, errors 0, skipped 0, xfailed 0, xpassed 0, deselected 0 |
| Node counts | pass 53, fail 0, cancelled 0 |
| `duration_s` | 2537.9 |

## Stage output

- Guard: `comparison base=fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 head=working-tree-and-index`, with no diagnostics. The installed H3 approval covers all 19 earlier diagnostics.
- Ruff: `All checks passed!`
- Docs: links, ERD coverage and symlinks passed. `Documentation freshness passed.`
- Client catalogs: 51 keys in EN/KO, 54 references checked.
- Node: `ℹ tests 53`, `ℹ pass 53`, `ℹ fail 0`.
- Python:

```text
=================================== FAILURES ===================================
___________ test_c5_doubling_the_base_chain_depth_keeps_time_bounded ___________
tests/test_h3_docs_freshness.py:1478: in test_c5_doubling_the_base_chain_depth_keeps_time_bounded
    assert ratio <= 3
E   assert 3.735849056629069 <= 3
=========================== short test summary info ============================
FAILED tests/test_h3_docs_freshness.py::test_c5_doubling_the_base_chain_depth_keeps_time_bounded
1 failed, 4097 passed in 2533.32s (0:42:13)
check_record: CHECK_FAILED record=/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/51164c80389a-1795496146231685000-6ae9dae085644cfc9d5085ad2d67407d.json
```

## Notes on the failing test

- The test is `tests/test_h3_docs_freshness.py::test_c5_doubling_the_base_chain_depth_keeps_time_bounded` (IMPLEM-004, added in `b78fa12`, H3 round 1).
- It measures CPU time with `_cpu` for chain depths 4000 and 2000 in `tools/docs_freshness.py`, and it requires a ratio of at most 3. This run measured 3.74.
- Its code is unchanged since H3-fix5. Neither the fix6 code nor the sign-off commits touch it or the code it measures.
- It passed in the H3-fix6 run of all H3 files (`implementor-20261124075042-69997`) and in the full suite at `e1995b0` (`implementor-20261124075302-73755`, 4098 passed).
- These facts point to a timing bound that fails under load, not to a behaviour change. I have not verified this, and I changed nothing.
