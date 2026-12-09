# S13 round 1 summary (neutral)

Ticket: S13 task progress events, task reads TR1–TR4, task screen T1 and the retirement of the legacy task pages. Base `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Implementor report: `.scratch/pilot-roadmap/implementor/S13-r1-report.md`.

## What changed

- `smi_tasks` has a new table `task_progress_events` (PK `task_id, sequence`, UNIQUE `task_id, effect`, newest 1,000 events kept, one `snapshot` backfill for each legacy task). Admission writes `accepted`; the worker writes the other phases in the transaction of each effect.
- New owner reads: `AcquisitionTasks.page` (TR1), `AcquisitionTasks.status` (TR2), `AcquisitionTasks.events` (TR3) and `TaskLineage.current` (TR4).
- `smi_review.task_reads` serves `GET /api/v1/tasks`, `/tasks/{id}`, `/tasks/{id}/events`, `/tasks/{id}/lineage` through `reply.read` and the S12 reply budget.
- The client has the task screen T1 (`tasks.mjs`) and the inspector kind `task_lineage`.
- `GET /tasks` and `GET /tasks/{id}` serve the T1 shell. `GET /tasks/{id}/lineage` is 404 `record_not_found`. The task cost page also shows the current cost control and the operation details.
- Docs and five AGENTS.md files describe the behaviour.

## Points for the reviewer

- 16 existing test files changed: the 12 files of S13-Q3 and the five edits of S13-Q3b (three route calls, the installed table count 93, and the four TR routes in the S12 API route set). The guard reports 29 `TEST_CHANGE`, 16 `ASSERTION_CHANGE` and 5 `PROTECTED_CHANGE`, all in approved paths. One line, `tests/test_graph_pages.py:1265` (installed table count 92 → 93), is allowed by the coordinator and waits for the owner at sign-off. The report lists each `ASSERTION_CHANGE` line with its reason and gives the exact diff.
- Three moved assertions change their literal form: the origin text on T1, the TR2 JSON key `execution` in an in-process read, and 400 instead of 422 for a forged query key on TR4. One moved assertion reads TR4 instead of TR2 because of S13-G11.
- Parity gaps found during the migration and the first full run, closed in product code: T1 `status` and `outcome` facts; the inspector links only a publication whose current availability is `available`; TR2 `historical_coverage` keeps `scope` and `market_coverage` as closed values; the T1 supplementation title is "Selective supplementation".
- The first full run had 6 failures; the fixes and the S13-Q3b edits are in `cff0f8a`, `96990af`, `b79cdb9` and `65076e8`.
- E76 uses a real 4-second policy expiry because the support validity port is not bound to the verification clock.
- E29 literals were also run at the ticket base and passed, as evidence that the existing callers did not change.
- The three `implementation-roadmap` lines of E56 are kept with a stated reason (generated files).

## Results

- Recorder at `1e76572`: exit 1, the guard diagnostics above only.
- Full suite: run 2 at `65076e8`, 1 failed and 6254 passed; the one failure (line 1265) passes in a focused rerun at `1e76572` with the C6 test (2 passed). No third full run, by the coordinator's decision.
- Node: 132 of 132 pass; the client catalog check passes.

The report record section gives the paths and run ids.
