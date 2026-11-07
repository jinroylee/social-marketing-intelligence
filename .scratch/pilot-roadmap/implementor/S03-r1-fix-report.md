# S03 correction round 1

## Findings addressed

V1 requires the shipped operator JSON to preserve the fixed owner diagnosis `recent_x_capture_conflict`. The correction adds only that literal to `REASONS`, retaining the generic fallback for unknown text. It changes no owner, schema, receipt model or retry logic.

`test_capture_conflict_preserves_owner_reason_and_fences_retry` uses the existing operator helpers, real PostgreSQL and fake `OpenerDirector.open`. The fake response returns two records with native ID `12345`, different source text, empty public metrics, `meta.result_count = 2` and publication time from the request's `start_time`. The test verifies exit 1, status `discarded`, the exact owner reason in JSON and persisted polling state, empty stderr, no response text or sentinel in captured diagnostics/logs, and a retry with the same result and HTTP count still 1.

## Files changed

`git diff --stat a6543fe..HEAD` at the delivered tree follows.

```text
 .../pilot-roadmap/implementor/S03-r1-fix-report.md | 46 ++++++++++++++++++++++
 .../pilot-roadmap/issues/03-operator-commands.md   |  5 +++
 src/smi_review/configuration/operator.py           |  2 +-
 tests/test_operator_commands.py                    | 36 +++++++++++++++++
 4 files changed, 88 insertions(+), 1 deletion(-)
```

- `src/smi_review/configuration/operator.py` adds the one safe reason literal.
- `tests/test_operator_commands.py` adds the focused public-operation regression.
- The issue Completion section and this report record correction evidence.

## Commands run and results

All database runs are sequential. External HTTP is fake; no live provider was called.

| Command | Result |
| --- | --- |
| `uv run --locked python -m pytest tests/test_operator_commands.py::test_capture_conflict_preserves_owner_reason_and_fences_retry -q`, before fix | Exit 1, **1 failed in 1.24 seconds**. Failure is exactly the expected `operator_command_failed` versus `recent_x_capture_conflict` mismatch, after the persisted-reason and retry-fencing assertions passed. |
| Same focused command, after fix | Exit 0, **1 passed in 1.49 seconds**. |
| `uv run --locked python -m pytest tests/test_operator_commands.py -q` | Exit 0, **28 passed in 15.62 seconds**. |
| `uv run --locked python tools/check.py` | Exit 0, **1026 passed in 697.18 seconds**. Ruff, documentation/ERD/instruction-symlink checks and real PostgreSQL preflight passed. Run once after the operator tests. |

The original supervised execution was confirmed through tool session `18279`, which completed with exit code 0. The supervisor returns the shared check's status; its final completion heartbeat is `msg_03fe957e8690`. No full-suite rerun was performed on re-engagement.

Raw command output is retained locally in `S03-r1-regression-before.log`, `S03-r1-regression-after.log`, `S03-r1-operator.log` and `S03-r1-shared-check.log` under this directory. Per the dispatch staging boundary, logs are not staged.

## New commit SHAs

Product correction is committed at `0085486011796b773bd1dfbc2dd0a18bb1455c80` on `integration/pilot-roadmap`. Starting HEAD was `a6543fe`, whose product state matched `3123432`. This report and the resolved issue Completion section are committed separately; the evidence commit identifier is supplied in `worker_done`. No push was performed.

## Remaining concerns

No additional product concern was found within the assigned correction. Independent re-review and the original separately gated live/provider and human acceptance remain. The generic unknown-reason fallback remains in place.
