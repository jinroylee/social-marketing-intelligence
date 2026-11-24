# H3 final record report, second attempt

## Result

**RECORDED, exit 0.** The record is valid. The guard reported no diagnostics. Python passed 4098 and failed 0. Node passed 53 and failed 0. Nothing was edited.

## Preconditions

These held before the runs:

- `git status` was clean.
- HEAD was `50cab7598940b5743d06420d745c88112f367f43`. After `51164c8` it changes only `.scratch/pilot-roadmap/implementor/H3-final-record-*`.
- `git diff --stat 2a87ad2 HEAD -- . ':!.scratch'` was empty.

Lessons applied:
- IMPLEM-003: the shared recorder entry point, run through the managed wrapper.
- IMPLEM-007: real runs, with no stubs.

## Diagnostic: the timing test, 5 sequential runs

Each run used the same command through the managed wrapper: `uv run --locked python -m pytest -q tests/test_h3_docs_freshness.py -k test_c5_doubling_the_base_chain_depth_keeps_time_bounded`. The full output is in `H3-final-record-2-evidence/c5-diagnostic.log`.

| Run | Managed run id | Result | Wrapper exit |
|---|---|---|---|
| 1 | implementor-20261124144030-3375 | 1 passed (18.94 s, first start) | 0 |
| 2 | implementor-20261124144051-3622 | 1 passed (0.70 s) | 0 |
| 3 | implementor-20261124144053-3738 | 1 passed (2.78 s) | 0 |
| 4 | implementor-20261124144058-3875 | 1 passed (0.54 s) | 0 |
| 5 | implementor-20261124144100-3991 | 1 passed (0.62 s) | 0 |

The test prints its ratio only in the assertion message of a failure, so these passing runs do not show it.

## Recorder run

- Command, from the worktree root: `PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 --label H3-final --rerun`
- Managed run id: `implementor-20261124144109-4197`, with the child exit code 0.
- Wrapper exit code: 0. The output is in `H3-final-record-2-evidence/recorder.log`.
- Recorder output: `check_record: RECORDED record=...`
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/50cab7598940-1795498871829045000-16c2c4375b7f4a3686b7a83e276bfc1f.json`. The script wrote it; I did not edit it.

| Field | Value |
|---|---|
| `valid` | true |
| `exit_code` | 0 |
| `sha` | `50cab7598940b5743d06420d745c88112f367f43` |
| `base_sha` | `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6` |
| `label` | H3-final |
| `source_unchanged` | true |
| `approval_context` | `1f7dac1d5ec424ea234de51965d1a823c5d020731737cf753e878d6e556d745d` |
| `stages` | python completed, node completed |
| Python counts | passed 4098, failed 0, errors 0, skipped 0, xfailed 0, xpassed 0, deselected 0 (2480.69 s) |
| Node counts | pass 53, fail 0, cancelled 0 |
| `duration_s` | 2485.4 |
| `identity` | `51185f0c68b709628894f2bb5a9061ec282879db84b346287baac3a055528460` |

## Stage output

- Guard: `comparison base=fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 head=working-tree-and-index`, with no diagnostics.
- Ruff: `All checks passed!`
- Docs: links, ERD coverage and symlinks passed. `Documentation freshness passed.`
- Client catalogs: 51 keys in EN/KO, 54 references checked.
- Node: `ℹ tests 53`, `ℹ pass 53`, `ℹ fail 0`, `ℹ cancelled 0`.
- Python: `4098 passed in 2480.69s (0:41:20)`.

The first attempt (`H3-final-record-report.md`, record `51164c80389a-...-6ae9dae0...json`) stays as it was: CHECK_FAILED on the one timing test.
