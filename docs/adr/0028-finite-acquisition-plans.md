# Record a finite acquisition plan for each keyword task

Status: accepted for the local pilot.

## Context

A keyword task collects a broad sample of posts. An optional second request can fill one missing nickname. (A nickname is the display name on the public account page.) Before this decision, the task row held one JSON document for this second request only. The document did not record the broad request, a history of decisions or a closed class for a stop. A second route needs the same decisions: which support exists, what the next request adds, and which limit stops it.

## Decision

`smi_tasks.plans` owns one plan with one or two steps for each keyword task. Step 1 is the broad step. Step 2 is the detail step, and it exists only when the approved scope pins a value policy for a live task.

- The plan is a record inside the authority of the task. It gives no new authority. The approved scope, the human approval and the runtime gates do not change.
- The plan is finite. It has no loop, no expansion and no fallback route. A different step needs a new proposal, a new human approval and a new task.
- Three tables hold the plan, the present state of each step and one decision row for each state that a step reached. The decision rows are append-only.
- Each stop has one reason and one of eight stop classes. One function gives the class. A reason with no class raises before a write, so a new producer code cannot get a wrong class.
- The value estimate comes from the points of the operator. It is not a measurement. Selection by trend stays deferred.
- The worker compares retained support of the field by the exact native identity. A URL, a handle or an equal number in another namespace is not a match.

The old document stays in the task row as history. The code reads it and never writes it. A task from before this decision that is not finished gets a plan at its next run. The exception is a task whose attempt already has prepared publication support. It finishes with no plan row, and then its plan reads `legacy` or `not_recorded`.

## Consequences

- An operator can see why each step ran or stopped, in the owner read, in TR2 and on the task screen.
- Useful broad evidence publishes when the detail step stops.
- Two tasks with one target that run at the same time can each pay for one profile request of the nickname kind. For the profile counts and the bounded list of posts, they can each pay for one detail request of up to 10 units. No lock joins them. The ceiling of the shared cost scope bounds the spend.
- The step stores `field_support`: the counts of the response for each requested name. An old step reads as `legacy_unrecorded`, because no old row has these counts.
- A dispatched request with a lost response is never sent again.
- The plan establishes no live readiness, no market coverage and no equality of accounts.

## Alternatives

- One larger JSON document in the task row: rejected. It cannot hold an append-only history with one row for each state, and a damaged member can hide all steps.
- A general planner with open steps: rejected. The approval covers one query and one target. An open plan needs authority that no person gave.
- A lock for each target: rejected. It joins tasks of independent approvals, and the cost ceiling already bounds the spend.

[ADR 0016](0016-explicit-bounded-profile-supplementation.md) keeps the authority rules of the profile request. [The task contract](../tasks.md#acquisition-plans) gives the states, the reasons and the reads.
