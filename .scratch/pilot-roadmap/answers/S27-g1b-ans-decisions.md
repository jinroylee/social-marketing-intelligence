# S27-g1b decisions (Answerer)

## S27-G17
DECISION: a
RULE: A non-terminal task with no plan has the state `not_started`, and AC11, T1 and the texts say so.
WHY: "Not started" is true until the next worker run, and no new state is needed.

## S27-G18
DECISION: a
RULE: Support of an earlier task matches only when that task is terminal and its publication committed, or when the member is in the KB search, else it counts in `avoidance.unavailable`, and three rows cover collecting, failed and unpublished tasks.
WHY: Unfinished prior work is never reused (S27 §Failure), and the count keeps it visible.

## S27-G19
DECISION: b
RULE: "The same approved target" means the same `native_id`, and rows cover one ID with `@old` and `@new`.
WHY: Identity is the native ID (S27-Q6), and a handle rename must not cause a second paid fill.

## S27-G21
DECISION: a
RULE: Two tasks with one target at the same time may both pay, the cost scope ceiling bounds the spend, the docs state this, and one row expects two requests that the ceiling settles.
WHY: A lock across a paid external call would block other workers.

## S27-G25
DECISION: a
RULE: AC11 and E95 state the exception "except the lifecycle purge that the support owner does when a read finds a retention loss".
WHY: A read mode that purges nothing needs a new owner interface that the spec does not ask for.

## S27-G26
DECISION: the recommendation
RULE: An unknown waiting code gives the broad step reason `unclassified_wait` with class null and no stored change.
WHY: A waiting step has not stopped, so it has no stop class.

## S27-G27
DECISION: a
RULE: `invalid_discovery_checkpoint` joins `lineage.TASK_FAILURE_CODES` and the runtime stored-reason set with `task.code.invalid_discovery_checkpoint` in EN and KO, and the contract lists the touched interfaces and existing tests.
WHY: A known failure must not show as `unclassified_failure`.

## S27-G29
DECISION: the recommendation
RULE: `check_steps` uses exact strings for query, route, field and target, scope-order lists for `subject_ids`, instants for the two times, `invalid_acquisition_plan_steps` for an unknown `kind`, equality of a null-target detail step with a plan step that has one (E61 refuses only a non-null target), task limits for detail `limits`, any workspace actor, and `acquisition_plan_not_available` for a damaged scope.
WHY: Each comparison has one stated rule.

## S27-G31
DECISION: the recommendation
RULE: Database `now()` stamps `created_at`, `updated_at` and `recorded_at`, the worker clock is only for capture age, and rows cover a worker clock 1 s behind and 1 s ahead.
WHY: One clock orders the stored history.
