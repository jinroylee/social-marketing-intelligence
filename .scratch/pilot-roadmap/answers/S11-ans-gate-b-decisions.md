## S11-Q4
DECISION: a
RULE: Keep positions and omission reasons in the run's JSON checkpoint and rank inputs in each admitted observation's JSON coverage, with no table change, and have the read report rows without these keys as legacy unrecorded.
WHY: No field is added, old rows stay explicit as legacy unrecorded, and a table can still come later if queries need it.

## S11-Q6
DECISION: a
RULE: List all 11 installed routes in the registry, and state for each one whether it acquires records for tasks or only writes source observations.
WHY: The requirement asks for every existing adapter to be described truthfully, and S16 can filter.

## S11-Q7
DECISION: b
RULE: Serve the two reads at /api/v1/source-capabilities and /api/v1/source-capabilities/{route_id}, and leave /readiness unchanged.
WHY: A public path is hard to change later, so it should match the registry name and not suggest source records or posts.

## S11-Q8
DECISION: a
RULE: Apply the selection policy to live keyword results too, record their rank inputs, never raise the request size, and state in the docs that the live order ranks one record.
WHY: One rule for all routes keeps selection deterministic, and the request size is never raised.

## S11-Q9
DECISION: a
RULE: Put the capability pin inside a new discovery task's scope, and present the exact test and instruction-file changes for owner approval at sign-off.
WHY: Only this option meets the requirement, and the digest changes only for new scopes.
