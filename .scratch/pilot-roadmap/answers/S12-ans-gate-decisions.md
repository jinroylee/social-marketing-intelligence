# S12 plan-gate Answerer decisions

## S12-Q1
DECISION: (a).
RULE: Retire the current-knowledge-base journey routes and forms, keep only the frozen-dataset comparison form on a small old page, and open its result in the new comparison screen.
WHY: The spec composes only the current-KB comparison; this retires the journey and loses no capability.

## S12-Q2
DECISION: (a).
RULE: A refused campaign command returns an existing generic error code plus a `reason` key from a closed, documented list of campaign codes, and the shared code registry does not change.
WHY: The screen can say why a step failed, and the protected registry stays stable.

## S12-Q3
DECISION: (a), with refusal and a total bound.
RULE: Enforce the bounds of (a) on each brief write at the API, refuse a longer value or a longer list with a validation error (never cut the input), and bound any other brief list so that an exact brief read always stays at or below 1 MiB.
WHY: Silent cuts change what the person asked for, and the read must stay below the response cap.

## S12-Q4
DECISION: (a).
RULE: Add paged reads for brief history and shortlist history with a page size of 1 to 50 (default 20), and do not change the S10 overview.
WHY: "Only where needed" means the smallest set of new paged reads.

## S12-Q5
DECISION: (a).
RULE: Add a route on the shortlist ID that records the missing admission only when its state is `not_recorded`, returns the current state with no change in all other states, and never makes a second admission.
WHY: The person must be able to recover after a restart, and a retry must be safe to repeat.

## S12-Q6
DECISION: (a).
RULE: An unselected model input is a comparison candidate that is an actual input of the result (coverage or ranking) but is not in the selection; its withdrawal makes coverage and the ranking assessment unavailable or `review_required`, and the selected items do not change.
WHY: It follows "All actual inputs influence a model result, including unselected findings."

## S12-Q7
DECISION: (a).
RULE: S12 adds no agent tool, only a human can confirm a recommendation, and S14 and S15 own the tools.
WHY: Smallest scope; the tool work has its own tickets.

## S12-Q8
DECISION: (a).
RULE: Each request must name the method (`deterministic` or `ranked`) that the person chose, and the server has no default method.
WHY: It keeps the old behaviour, and a default is easy to add later but hard to remove.

## S12-Q9
DECISION: (a).
RULE: Cut text to 500 code points in governed reads and to 2,000 code points in source-free reads, and mark each cut value as truncated.
WHY: Less source text exposed; a limit is easier to raise later than to lower.

## S12-Q10
DECISION: (a).
RULE: The save command stores a recommendation only when a human actor sends it with `payload.confirmed` true; without that flag nothing is saved, and an agent or automation caller can never set it.
WHY: It keeps the old draft-then-confirm flow and the rule that confirmation is human only.
