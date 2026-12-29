# S28 gap cards (product decisions after the edge-case review). Decide each. Short rules in ASD-STE100.
Ticket S28: one plan step collects one named kind of supplementary TikTok detail (profile metrics, or a post history of at most 10 posts) for one approved creator, with one paid request, inside finite cost and request bounds. Earlier decisions that bind: S28-Q3 (collect the four profile metrics, or post ID, author, address, time and five counts; mark each absent field as unavailable; collect no other text), S28-Q4 (the native ID must equal the approved ID and the profile URL or permalink must agree; a handle alone never identifies), S28-Q8 (on HTTP 202 stop with `provider_pending_unresumed`, no poll, no second request), S28-Q9 (a match stops the step at any age: an observed follower count for the profile kind; a retained posts-detail result with one observed post metric for the posts kind; a keyword-captured post is not a match), S28-Q10 (no detail request unless the operator set the policy version and field, bound the cost route, and a person approved the proposal). You may change the words of an earlier decision when a card asks for it; then say so in the RULE.

## S28-G-Q1 — When does a returned profile address agree with the approved address?
- (a) after the installed canonical form (`https`, host `tiktok.com`, `www` or `m`, one `@handle` part, query ignored), with an exact comparison of the handle with case.
- (b) the same, but the handle comparison ignores case.
- (c) the raw text must be equal.
- Recommendation of the examiner: (a). It is the installed nickname rule, it accepts the spellings that a provider adds, and it does not treat two handles of different case as one.

## S28-G-Q2 — Which names decide that a post-history step observed its field?
- (a) each requested name, as the contract (the author link alone gives `field_observed`).
- (b) only the five post metrics.
- (c) the five metrics or the publication time.
- Recommendation of the examiner: (b). The step result then agrees with the match rule of S28-Q9, and a response with no count ends `field_still_unknown`.

## S28-G-Q3 — What is the result of a post-history reply with an empty list?
- (a) a refused response (`source_failure`, `response_not_eligible`), as the contract.
- (b) a completed step with 0 records and `field_still_unknown`.
- Recommendation of the examiner: (b). An account with no post is a true answer of the source, not a source failure, and the task then ends without a failure code.

## S28-G-Q4 — Which state does a requested value get when it is absent, and when it is present but invalid?
- (a) absent is `not_returned` and invalid is `unavailable`, for metrics, time and address alike.
- (b) as the installed direct mapper: a metric follows (a), and a time or address is `not_returned` in both cases.
- (c) each absent or invalid value is `unavailable` (the literal text of S28-Q3).
- Recommendation of the examiner: (a). One rule for all eight names keeps the counts of `field_support` clear; then change E50 and state that "unavailable" in S28-Q3 has its plain meaning.

## S28-G-Q5 — What happens to approved proposals and stored results when S05 changes the requested names?
- (a) a change of the names needs a new policy version (`supplementary-detail-v2`); old approvals stop with `capability_unavailable`, and the reader keeps the name set of each version.
- (b) pin the digest of the detail entry in each new detail scope and stop a changed one with `source_capability_changed`.
- (c) no rule: old approvals run with the new names.
- Recommendation of the examiner: (a). It needs no new scope key and no new code, and each stored `field_support` stays readable under its version.

## S28-G-Q6 — Does a post that the direct adapter `brightdata-tiktok` retained stop a post-history step?
- (a) no: only a result of the detail route with the kind `post_history` matches.
- (b) yes: each `tiktok:public` post of the exact author with one observed post metric matches, from any route.
- Recommendation of the examiner: (b). The data is the same dataset and namespace, and a second paid request for it has low value; then change the words of S28-Q9 from "posts-detail result" to "post result in `tiktok:public`".

## S28-G-Q7 — May a new approved task send a detail request when an earlier task for the same target and kind ended with an unknown response?
- (a) yes, because a person approved it, and the plan shows the earlier unknown result in the avoidance counts.
- (b) no: the step stops until an operator reconciles the earlier operation.
- Recommendation of the examiner: (a). The approval is a deliberate act, so the retry is not blind; add one row and one sentence in the documents.

## S28-G-Q8 — Is the saved raw response in scope of "collect no other text"?
- (a) no: the payload is stored as received for provenance, under the source policy, and only the mapped names become facts.
- (b) yes: refuse a response that holds a key that was not requested.
- (c) yes: store a filtered copy.
- Recommendation of the examiner: (a). It is the installed rule of the nickname route; state it in `docs/source-integrations.md`.

## S28-G-Q9 — How many records does a post-history response use?
- (a) one record of the run for each response, as E3 (`records_used` 2), and the task coverage counts the response as one returned record.
- (b) one record for each mapped post in the run usage and in the coverage.
- Recommendation of the examiner: (a) for the run usage, because the runner counts observations; state in the contract and in `docs/tasks.md` that the post bound is a second limit, and give literal coverage values for E2, E3 and E44.

## S28-G-Q10 — Which task outcome and failure code follow a detail stop?
- (a) the installed rule: only `source_failure` gives `partial_update` with `supplementary_source_failure`; a refused response shows the issue code `normalization_failed`; a cost stop (`cost_operation_in_flight_or_uncertain`, `cost_allowance_exhausted`) gives `usable_update`.
- (b) each stop after a dispatch gives `partial_update` with `supplementary_source_failure`, for the two new kinds only.
- Recommendation of the examiner: (a). It keeps AC17 and adds no code; then correct E97 and add the literal outcome and code to E47, E48, E84 and E93.

## S28-G-Q11 — What happens to an active live schedule when the operator changes the one configured detail policy?
- Fact: the installed product stores the policy in the authority of each live schedule. After a change of the configured policy, the next tick refuses each active live schedule with `live_schedule_route_configuration_changed` until a person activates it again. The S28 contract says that schedules from before S28 run "with no refusal". S28-Q10 needs the operator to change the policy before the first detail request.
- (a) Keep the installed rule. A policy change stops each active live schedule with the visible reason, and a person activates again. Correct the contract sentence: schedules run with no refusal only while the configured policy stays unchanged. State it in the operator document.
- (b) A live schedule keeps the policy of its activation and runs with it after the configuration changes.
- (c) A policy change applies to each active schedule at the next tick with no new activation.
- Recommendation of the coordinator: (a). A person approved the old scope, so a wider paid scope must not start without a new activation; (b) needs a second policy source for each task; (c) widens paid scope silently.
