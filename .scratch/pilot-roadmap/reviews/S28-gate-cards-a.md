# S28 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S28: "Task-integrate one named supplementary detail route". User outcome (spec): a plan step can collect one named kind of supplementary detail evidence for an approved subject within finite cost and request bounds. Spec scope: one named route, default Bright Data profile and post detail fields (follower count, post metrics, post history window); `tiktok-web` only if the owner grants source use (not granted); oEmbed stays reference-only. Spec invariants: each step stays inside the approved parent scope and independent spending and novelty admission; namespaces from this route stay separate from keyword captures; a pending, ambiguous or failed response is never blindly retried; an unsupported field is explicitly unavailable. FR.md (progressive acquisition): start with broad discovery, then use supplementary routes selectively to add values to missing fields or to expand valuable records, and stop when more retrieval is not worth the cost. Installed base (S27): each keyword task has one finite plan with one broad step and one optional detail step (today: one nickname field), eight stop classes, and a comparison with existing support. The live field names are PROVISIONAL until the live probe S05 runs (the owner has not granted live authorization). Already decided by the coordinator (S28-Q14): the seven existing-test edits and seven AGENTS.md edits that the contract lists are allowed and are listed for the owner at sign-off. Answer each question with the letter and one line of reason; say if you want another option.

## S28-Q1 — Step position and parent scope.
- (a) One detail step in position 2. The policy field picks one kind for each task.
- (b) A third step, so one task collects the profile and the posts.
- (c) One step that makes two paid requests.
- Recommendation of the plan author: (a). It agrees with "one supplementary observation per step" and with the S27 tables. (b) changes the CHECK on `number`, the read rules and the request limits. (c) breaks the rule of one request for each step. Cost of (a): follower count and posts for one creator need two tasks, and each task pays for its broad request.

## S28-Q2 — Capability entry and digest.
- (a) A new entry `brightdata-tiktok-detail`.
- (b) Change the entry `brightdata-tiktok` to `task_supplementation`.
- (c) Extend `brightdata-tiktok-profile`.
- Recommendation of the plan author: (a). The 11 digests stay, and the entry says what the plan step does. With (b), the entry would claim limits (6 paid requests, 24 HTTP requests) that a step does not have. With (c), the digest and the meaning of the nickname route change.

## S28-Q3 — Field set (provisional).
- (a) Four profile metrics; post ID, author, address, time and five counts.
- (b) Only the follower count for the profile.
- (c) Also captions, biographies and nicknames.
- Recommendation of the plan author: (a). One paid response has the four metrics, and the installed mapper defines them. (c) adds text to the knowledge base that the spec does not name. The S05 row confirms or changes this set.

## S28-Q4 — Subject identity.
- (a) A post needs the approved native ID in `profile_id` or `author_id`, and the profile URL or permalink must agree.
- (b) A permalink with the approved handle is sufficient when the author ID is absent, as in the direct adapter.
- Recommendation of the plan author: (a). A handle can change its owner, and ADR 0016 says that a handle gives no identity.

## S28-Q5 — Capture time.
- (a) Capture and measurement time are unknown; the retrieval time is in the coverage.
- (b) The retrieval clock is the capture time, as in the direct adapter.
- Recommendation of the plan author: (a). It is the rule of the keyword and nickname routes, and a cached provider result cannot look fresh. Cost: freshness is always `unknown` for this route.

## S28-Q6 — Post history window.
- (a) The posts that the provider returns, at most the record bound, with no filter by the broad publication window.
- (b) Map only the posts inside that window.
- Recommendation of the plan author: (a). The broad window limits the query. The human approves the detail kind for one profile. (b) makes most paid rows unusable. No document claims that the window is complete or in time order.

## S28-Q7 — Bounds and charge.
- (a) One unit for each requested record: 1 for the profile, up to 10 for the posts; the binding holds 10.
- (b) One unit for each request.
- (c) Ten units for each detail request.
- Recommendation of the plan author: (a). The unit of the scope is `declared-record-bound`. (b) declares too little for ten posts. (c) reserves ten units for one profile record. The number 10 is the installed `_MAX_POSTS`.

## S28-Q8 — HTTP 202.
- (a) Stop with `provider_pending_unresumed`, no poll.
- (b) Poll the snapshot with the installed limits.
- Recommendation of the plan author: (a). It is the installed rule of the nickname step. (b) needs a stored handle, a wait state and more requests. Cost: a paid response can be lost when the provider answers late.

## S28-Q9 — Match with retained support.
- (a) One observed metric of the kind for the exact identity is a match, and each match stops the step.
- (b) Each requested name must be observed.
- (c) A stale or unknown match permits a new request.
- Recommendation of the plan author: (a). With (b), one absent `share_count` causes a new payment in each task. (c) is a refresh rule, and S27-Q5 decided against it for the detail step. Cost: a task cannot collect a second follower count for a creator. If the product needs a history of follower counts, a later ticket must add a refresh rule.

## S28-Q10 — Runtime permission.
- (a) Use the permission of `brightdata_profile`.
- (b) Add a route `brightdata_detail` with its own permission.
- Recommendation of the plan author: (a). Three separate actions stay necessary: the operator sets the policy version and field, the operator binds the detail cost route, and a human approves the proposal. (b) is stricter: a permission that was given for nicknames cannot cover posts. It changes the readiness key set and its pins (`tests/test_source_capabilities_api.py:222,229`, `tests/test_pilot_configuration.py`, `tests/fixtures/s29/base-configuration.json`). Choose (b) if the source-use permission is given for each dataset.

## S28-Q11 — Policy shape.
- (a) Keep the six keys and accept two more field values with their own version.
- (b) A new policy type with a record bound.
- Recommendation of the plan author: (a). Old digests and schedules do not change, and the closed readers of the policy keep their key set.

## S28-Q12 — Storage and version.
- (a) One nullable JSON column for the field support; `broad-detail-plan-v1` stays.
- (b) A new table with one row for each name.
- (c) A new plan method version.
- Recommendation of the plan author: (a). The plan method does not change. An old detail result reads as `legacy_unrecorded`.

## S28-Q13 — Partial response.
- (a) Map the valid rows, and give each other row an unresolved reason.
- (b) Refuse the whole response when one row is wrong.
- Recommendation of the plan author: (a) for posts. A profile response has one row, so it is accepted or refused as a whole. A response above the record bound is refused as a whole, because it breaks the declared bound.

## S28-Q15 — A1 card and proposal form.
- (a) The A1 card shows the policy field and route with catalog texts, and the form names the kind and its record bound.
- (b) Keep the raw codes on A1.
- Recommendation of the plan author: (a). The human approves a paid request, so the card must say what it collects.
