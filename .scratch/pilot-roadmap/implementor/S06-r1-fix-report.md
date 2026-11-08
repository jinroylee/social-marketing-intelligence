# S06 correction round 1 report

## Findings addressed

The correction makes interpretation authorship reflect the execution that commits its outcome and keeps lineage reasons/counts truthful without exposing recovery data. Scope follows [the binding product-owner clarification](../answers/S06-r1-clarification.md) and [the validation instructions](../reviews/S06-r1-validation.md). The clarification brings F1 into scope despite the Validator's rejection and adds scalar lineage coverage to F2.

| Finding | Change | Evidence |
| --- | --- | --- |
| S06-R1-F1 | Input selection still pins exact support/catalog/digest/method/request, but establishes no interpretation producer. The current execution actor authors the run and the successful, `no_catalogs` or deterministic-failure outcome atomically. Local coverage replaces pending state only after the fenced transaction succeeds. Later publication/receipt recovery retains that committed producer. Receipt validation still requires exact support, claims, run lineage and producer; a missing producer cannot establish a valid receipt. Initial acquisition worker and resume history remain separate. | Before the product fix, the new regressions reported **12 failed, 6 passed in 13.03s**. Afterward, public callback, rollback, disconnect and process-death tests pass. The three-frontier recovery matrix covers each of `prepared`, `no_catalogs` and `interpretation_failed`; before the outcome commit it expects the successor, afterward the original committer. It checks knowledge recorder, publication/receipt producer, pinned catalogs/support, one receipt/event, acquisition count and separate initial/resume attribution. |
| S06-R1-F2 | The explicit lineage allowlist gains all seven installed S06 reasons. The unknown-code fallback remains `unclassified_failure`. Historical coverage uses one finite map for existing status and seven scalar counts, accepting only nonnegative JSON-safe integers. It excludes nested recovery metadata, IDs, catalogs and source wording. Early policy refusal remains interpretation failure with publication `not_reached`; later detection remains the original publication refusal. | Public worker-to-`TaskLineage.read` regressions preserve `invalid_interpretation_support` / `invalid_interpretation_value` with partial publication and `knowledge_support_changed` with early failure/no publication. They preserve earlier ingestion failure context, reconstructed source-free history, valid counts and rejection of negative, Boolean, nested, unapproved and oversized count values. Existing later-boundary refusal and arbitrary-code sanitization tests pass unchanged. |

The producer contract and both policy detection boundaries are updated in `docs/tasks.md`; the data-model description and task/lineage owner instructions match the installed behavior. No audit table, schema, stage, timeline, worker failure phase or policy exception-boundary change is introduced. Existing committed historical outcomes are preserved.

## Files changed

Captured using `git diff --stat 901f28d..HEAD -- . ':!.scratch'` at implementation commit `27c716191b6fb014c4bd5ee8c384536e2b6907cb`.

```text
 docs/data-model.md                     |  2 +-
 docs/tasks.md                          | 10 +++--
 src/smi_tasks/AGENTS.md                |  2 +-
 src/smi_tasks/lineage/AGENTS.md        |  2 +
 src/smi_tasks/lineage/__init__.py      | 22 +++++++++-
 src/smi_tasks/store.py                 |  2 +-
 src/smi_tasks/worker.py                | 21 +++++-----
 tests/test_automated_interpretation.py | 34 ++++++++++++---
 tests/test_task_concurrency.py         |  6 +--
 tests/test_task_lineage.py             | 76 ++++++++++++++++++++++++++++++++++
 tests/test_tasks.py                    |  4 +-
 11 files changed, 152 insertions(+), 29 deletions(-)
```

The final evidence commit adds this report, the issue Completion update and the named run artifacts only. Coordinator-owned state, dispatch, answer and review files were not staged or edited.

## Commands run and results

All database test commands use real local PostgreSQL and simulated external I/O, one test process at a time.

| Command | Result | Artifact |
| --- | --- | --- |
| `uv run --locked pytest tests/test_task_lineage.py::test_interpretation_failure_keeps_safe_reason_and_counts_in_lineage tests/test_task_lineage.py::test_early_support_refusal_remains_not_reached_in_lineage tests/test_task_lineage.py::test_interpretation_lineage_projects_only_bounded_known_scalar_counts tests/test_automated_interpretation.py::test_interpretation_interruptions_are_not_deterministic_failures_and_resume tests/test_automated_interpretation.py::test_crash_recovery_keeps_catalogs_claims_receipt_producer_and_no_acquisition -q --tb=short` | Before product fix: exit 1; **12 failed, 6 passed in 13.03s**. | `S06-r1-regression-before.log` and `.exit`. |
| `uv run --locked pytest tests/test_tasks.py tests/test_task_concurrency.py tests/test_task_lineage.py -q --tb=short` | Exit 0; **76 passed in 68.22s**. | `S06-r1-changed-tests.log` and `.exit`. |
| `uv run --locked pytest tests/test_automated_interpretation.py -q --tb=short` | Exit 0; **50 passed in 35.37s**. | `S06-r1-automated-tests.log` and `.exit`. |
| `uv run --locked python tools/check.py --static` | Exit 0; lint, documentation/ERD/symlinks, 51-key / 54-reference catalogs and **49 Node tests** pass. | `S06-r1-static.log` and `.exit`. |
| `uv run --locked python tools/check.py` | **Exit 0; 1,137 Python tests passed in 795.97s**, plus **49 Node tests**. Lint/docs/ERD/symlinks and catalogs pass. | `S06-r1-shared-check.log` and `.json`; own checked revision `27c716191b6fb014c4bd5ee8c384536e2b6907cb`, exit code 0. |

The complete shared check ran once, from `2026-11-08T00:22:33.896807+00:00` through `2026-11-08T00:35:50.711904+00:00`. Its wrapper directly recorded revision and exit status. It introduced no skips, xfails, deselection or weakened assertions. Only report/issue/log files follow the checked product revision.

## New commit SHAs

Implementation: `27c716191b6fb014c4bd5ee8c384536e2b6907cb`.

The final report/issue/log commit is supplied in the completion message. The checked product diff remains separate from that evidence commit.

## Remaining concerns

Both scoped findings are addressed and the complete shared check passed. No implementation concern is outstanding from this correction. Independent review round 2 follows this handoff; live-provider readiness and human semantic/language acceptance remain separately assigned. No push, live-provider execution or browser automation was performed.
