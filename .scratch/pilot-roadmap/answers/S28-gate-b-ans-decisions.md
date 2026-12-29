# S28 gate B decisions

## S28-G-Q1
DECISION: (a)
RULE: Put the returned and the approved profile address in the installed canonical form, and accept them only when the handles are equal, with case.
WHY: One address rule for all detail kinds; the native ID stays the main check.

## S28-G-Q2
DECISION: (b)
RULE: A post-history step gives `field_observed` only when at least one mapped post has at least one observed value of the five post metrics; otherwise it gives `field_still_unknown`.
WHY: The step result and the match rule must say the same thing.

## S28-G-Q3
DECISION: (b)
RULE: An empty post list completes the step with 0 records and `field_still_unknown`, and the text says that the source returned no posts, not that the account has no posts.
WHY: An empty answer is a true answer of the source, not a failure.

## S28-G-Q4
DECISION: (a)
RULE: For all requested names, an absent value is `not_returned` and a present but invalid value is `unavailable`; this replaces the word "unavailable" for absent fields in S28-Q3.
WHY: A maintainer must see the difference between "not sent" and "sent but not usable".

## S28-G-Q5
DECISION: (a)
RULE: A change of the requested names needs a new policy version, an approval under an old version stops with `capability_unavailable` before a request, and stored results are read with the name set of their own version.
WHY: A person approved a specific set of names, and old results must stay readable.

## S28-G-Q6
DECISION: (b)
RULE: For the posts kind, a match is a retained post in `tiktok:public`, from any route, with the exact native author ID and at least one observed post metric; this replaces "posts-detail result" in S28-Q9, and a keyword-captured post stays no match.
WHY: A second payment for the same data has low value.

## S28-G-Q7
DECISION: (a)
RULE: The same task never sends the request again after an unknown response, but a new task with its own approval and spending admission may send it, and its plan shows the earlier unknown result.
WHY: A new approval is a deliberate act, not a blind retry.

## S28-G-Q8
DECISION: (a)
RULE: Store the raw response as received under the source policy, and make facts only from the requested names; "collect no other text" in S28-Q3 applies to facts, not to the stored response.
WHY: Provenance needs the original response, and the nickname route already works this way.

## S28-G-Q9
DECISION: (a)
RULE: Count one record in the run usage and in the coverage for each response with at least one mapped post, count 0 for an empty list, and state in the documents that the post bound is a second, separate limit.
WHY: It keeps the installed count and agrees with S28-G-Q3.

## S28-G-Q10
DECISION: (a)
RULE: Keep the installed outcome rule for the two new kinds: only `source_failure` gives `partial_update` with `supplementary_source_failure`, a cost stop gives `usable_update`, and the stop reason stays visible in each case.
WHY: The broad result stays usable, and all detail kinds behave the same.

## S28-G-Q11
DECISION: (a)
RULE: A change of the configured detail policy stops each active live schedule with the visible reason until a person activates it again; the contract limits "no refusal" to an unchanged policy, and the operator document states this effect.
WHY: A wider paid scope must not start without a new human decision.
