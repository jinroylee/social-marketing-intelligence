# S27 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S27: "Plan finite field-capability acquisition steps and stop honestly". Decided already (do not reopen): S27-Q1 to S27-Q16 of reviews/S27-constraints.md (three task tables; `plan` replaces `supplementation`; installed operator points; eighth stop class `source_failed`; fill only for stale captures; exact avoidance identity; no expansion; Python `check_steps`; OSError at detail save gives `partial_update`; no backfill; maintenance fourth stage; and so on). Answer each card with the letter and one line of reason; say if you want another option.

## S27-G17 — State of a task in progress with no plan.
Options: (a) `not_started` for every non-terminal task with no plan; (b) a new state `pending_import`.
Recommendation: (a). Update AC11, T1 and the texts ("not started" is true until the next worker run).

## S27-G18 — Does support of an incomplete or failed earlier task match?
Options: (a) It matches only when the earlier task is terminal and its publication committed, or when the member is in the KB search (published). Else it counts in `avoidance.unavailable`. (b) It matches and `reusable` is false with a new reason `incomplete_prior_work` (eighth avoidance code). (c) It matches as now.
Recommendation: (a). It needs no new code, and it follows S27 §Failure. Add the three rows (collecting, failed, unpublished). If the owner wants the case to be visible, use (b) and add the code to E96, E108.

## S27-G19 — Is "the same approved target" the whole JSON or the native ID?
Options: (a) whole JSON (installed); (b) `native_id` only.
Recommendation: (b). S27-Q6 says identity is the native ID; a handle rename must not cause a second paid fill. Add rows: same ID with `@old` and `@new`.

## S27-G21 — Two tasks with one target at the same time.
Options: (a) accept: both may pay; the cost scope ceiling bounds the spend (document it); (b) an advisory lock on (workspace, native ID) from the avoidance check until the dispatch commit; (c) another request ID (changes AC7).
Recommendation: (a). A lock across a paid external call blocks other workers, and AC7 fixes the request ID. Add the row with expected "2 requests, both settled by the ceiling" and the doc sentence.

## S27-G25 — How does the contract treat reads that purge?
Options: (a) AC11 and E95 state the exception "except the lifecycle purge that the support owner does when a read finds a retention loss"; (b) the plan read uses a read mode of the support owner that purges nothing.
Recommendation: (a). Option (b) needs a new owner interface that the spec does not ask for.

## S27-G26 — Reason and class of the broad step for an unknown waiting code.
Recommended: reason `unclassified_wait` (the installed TR2 code), class null, no stored change.

## S27-G27 — Add `invalid_discovery_checkpoint` to `lineage.TASK_FAILURE_CODES`, with `task.code.invalid_discovery_checkpoint` in EN and KO and the runtime stored-reason set?
Options: (a) yes (one code; update `smi_tasks/AGENTS.md` rule, T5 count of failure codes if it counts them); (b) no, accept `unclassified_failure`.
Recommendation: (a). The contract then lists `lineage/__init__.py`, `catalogs.mjs` and the parity tests in "Interfaces touched" and in the existing-test list.

## S27-G29 — `check_steps` equality.
Recommended: exact string equality for query, route, field, target; list equality in the order of the scope for `subject_ids`; instants for the two times (text spelling is free); an unknown `kind` raises `invalid_acquisition_plan_steps`; a null-target detail step equals the plan step when the plan has one (change E61 so that it refuses only a non-null target); detail `limits` are compared with the task limits, as for the broad step; any actor of the workspace may call; a damaged scope gives `acquisition_plan_not_available`.

## S27-G31 — Clock source.
Recommended: database `now()` stamps `created_at`, `updated_at`, `recorded_at`; the worker clock (`now` of `prepare`) is only for capture age, as installed; add the rows with the worker clock 1 s behind and ahead.
