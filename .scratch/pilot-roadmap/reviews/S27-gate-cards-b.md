# S27 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S27: "Plan finite field-capability acquisition steps and stop honestly". A task plans finite broad-plus-detail steps over declared route capability, reuses eligible evidence and stops with a visible reason. It replaces the legacy nickname planner. Already decided: the existing-test and protected-file edits that the contract lists are allowed by the coordinator (S27-Q0). Answer each question with the letter and one line of reason; say if you want another option.

## S27-Q10 — Old tasks and tasks in progress
- (a) No backfill. A terminal old task reads as `legacy` or `not_recorded`. A task in progress gets its plan at its next run and imports its saved decision.
- (b) A backfill writes a plan for each old task.
- (c) The old class finishes the old tasks.
- Recommendation: (a). (b) invents history, and (c) keeps two paths.

## S27-Q11 — The maintenance stage for task-built knowledge runs
- (a) A fourth stage with its own bound. Its count goes into `purged_interpretations`. One run changes at most 4 × `max_items`.
- (b) Share the bound of the dataset stage. The total stays 3 × `max_items`, but a dataset backlog can stop the new stage.
- (c) As (a), with a new column and a new health key.
- Recommendation: (a). Each installed stage has its own bound for the same reason (test `test_r63`). (c) adds DDL and D1 screen work for one number.

## S27-Q12 — The command for the operator
- (a) `smi-ingest reconcile-knowledge --task-runs [--limit N]`, exclusive with the dataset ID.
- (b) A new command `reconcile-task-knowledge`.
- Recommendation: (a). One command keeps one meaning, and the known-gap text names this command.

## S27-Q13 — The place of the pipeline view
- (a) A section of the task screen T1, from the member `plan` of TR2. No new route or screen.
- (b) A new governed read with the target and the support, and an inspector kind.
- Recommendation: (a). TR2 is source-free, so the profile URL and the native ID stay out of it. The approved proposal already shows both, and T1 links to it.

## S27-Q14 — Plan revisions
- (a) One plan with revision 1 for each task. A new scope makes a new task with its own plan. The column `revision` is there for S28 and later.
- (b) A new revision each time the remaining bounds change.
- Recommendation: (a). The bounds of each decision are in the decision row, so (b) stores the same fact two times.

## S27-Q15 — Base and order
- (a) Start S27 after S23 and S24 are installed. The table count is then 107.
- (b) Start at the current coordinator head. The count is then 101, and S23 and S24 change the same lines later.
- Recommendation: (a). S27 needs only S11, but `runtime.py`, `catalogs.mjs` and the count tests collide.

## S27-Q16 — Two installed results beside a detail step
As read: (1) a live reply with no record leaves the run incomplete, because `ProfileSupplementation.collect` changes `complete` to false and the runner then stops the loop on an empty batch. The task can end as a failure, but the same reply with no detail step is a complete empty result. (2) A failed broad record gives the detail reason `source_support_unavailable`, which reads as a policy loss.
- (a) Correct both in S27: `approved_profile_not_discovered` with `no_usable_update`, and `primary_source_failure`.
- (b) Keep both and record them as known issues.
- Recommendation: (a). The class of a stop must tell the true reason. These are inferences from the code. The first step of the implementation runs both cases at the base and records the result.
