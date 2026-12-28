# S28 gate A decisions

## S28-Q1
DECISION: (a)
RULE: Each task has at most one detail step, in position 2, and the policy field selects exactly one kind for that step.
WHY: The outcome asks for one named kind; two tasks for one creator is an acceptable pilot cost.

## S28-Q2
DECISION: (a)
RULE: Add a new capability entry `brightdata-tiktok-detail` and leave all installed entries and their digests unchanged.
WHY: The entry must state only what the step really does, and the nickname route must keep its meaning.

## S28-Q3
DECISION: (a)
RULE: Collect the four profile metrics, or the post ID, author, address, time and five counts; mark each absent field as unavailable, collect no other text, and keep the set provisional until S05.
WHY: One paid response already holds these values, and the spec does not name captions or biographies.

## S28-Q4
DECISION: (a)
RULE: Accept a row only when its native ID equals the approved native ID and its profile URL or permalink agrees; a handle alone never identifies the subject.
WHY: Evidence on the wrong creator is worse than missing evidence.

## S28-Q5
DECISION: (a)
RULE: Record the capture time and the measurement time as unknown, and record the retrieval time only in the coverage.
WHY: A cached value must not look fresh.

## S28-Q6
DECISION: (a)
RULE: Keep the posts that the provider returns, up to the record bound, without a filter by the broad publication window, and never state that the history is complete or in time order.
WHY: The person approves a look at one creator, not a second keyword query.

## S28-Q7
DECISION: (a)
RULE: Reserve one unit for each requested record: 1 for the profile kind and the requested number, at most 10, for the posts kind.
WHY: The reservation must agree with what the request can return.

## S28-Q8
DECISION: (a)
RULE: On HTTP 202, stop the step with `provider_pending_unresumed`, and do not poll or send the request again.
WHY: It is the installed rule, and it keeps the request count finite.

## S28-Q9
DECISION: (a), with a narrower match for each kind.
RULE: For the exact identity, a match is an observed follower count for the profile kind, or a retained posts-detail result with at least one observed post metric for the posts kind; a keyword-captured post is not a match for the posts kind, and a match stops the step at any age.
WHY: Another metric must not block the follower count, and one keyword post must not block the post history; no refresh, as in S27-Q5.

## S28-Q10
DECISION: (a)
RULE: Use the `brightdata_profile` permission, and send no detail request unless the operator set the policy version and field, the operator bound the detail cost route, and a person approved the proposal.
WHY: Three explicit actions prevent silent widening; revise to (b) if the owner gives source use for each dataset.

## S28-Q11
DECISION: (a)
RULE: Keep the six policy keys, and accept the two new field values only with their own policy version.
WHY: Smallest change, and old policies and schedules keep their meaning.

## S28-Q12
DECISION: (a)
RULE: Store the field support in one nullable JSON column, keep `broad-detail-plan-v1`, and read an old detail result as `legacy_unrecorded`.
WHY: The plan method does not change, and old results stay honest.

## S28-Q13
DECISION: (a)
RULE: For posts, map each valid row and give each other row an unresolved reason; accept or refuse a profile response as a whole, and refuse as a whole each response above the record bound.
WHY: One bad row must not waste a paid response, but a broken bound must stop.

## S28-Q15
DECISION: (a)
RULE: The A1 card shows the policy field and the route with catalog texts, and the proposal form names the kind and its record bound.
WHY: A person who approves a paid request must see what it collects and how much.
