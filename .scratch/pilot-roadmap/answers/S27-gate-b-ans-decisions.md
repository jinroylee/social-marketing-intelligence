# S27 plan-gate decisions, part B (Answerer)

## S27-Q10
DECISION: a
RULE: There is no backfill, a terminal old task reads as `legacy` or `not_recorded`, and a task in progress gets its plan at its next run and imports its saved decision.
WHY: A backfill would invent history, and the old class would keep two paths.

## S27-Q11
DECISION: a
RULE: Task-built knowledge maintenance is a fourth stage with its own bound, its count goes into `purged_interpretations`, and one run changes at most 4 × `max_items`.
WHY: Each installed stage has its own bound, and a dataset backlog must not stop the new stage.

## S27-Q12
DECISION: a
RULE: The operator command is `smi-ingest reconcile-knowledge --task-runs [--limit N]`, exclusive with the dataset ID, and the known-gap text names it.
WHY: One command keeps one meaning.

## S27-Q13
DECISION: a
RULE: The pipeline view is a section of the task screen T1 from the member `plan` of TR2, with a link to the approved proposal and no new route or screen.
WHY: TR2 stays source-free, and the proposal already shows the profile URL and native ID.

## S27-Q14
DECISION: a
RULE: Each task has one plan with revision 1, a new scope makes a new task with its own plan, and the column `revision` stays for S28 and later.
WHY: The bounds of each decision are already in its decision row.

## S27-Q15
DECISION: a
RULE: S27 starts after S23 and S24 are installed, with a table count of 107.
WHY: `runtime.py`, `catalogs.mjs` and the count tests would collide.

## S27-Q16
DECISION: a
RULE: The first implementation step runs both cases at the base and records the result, and S27 corrects each confirmed case (`approved_profile_not_discovered` with `no_usable_update`; `primary_source_failure`).
WHY: The class of a stop must tell the true reason, and a fix rests on a confirmed case, not an inference.
