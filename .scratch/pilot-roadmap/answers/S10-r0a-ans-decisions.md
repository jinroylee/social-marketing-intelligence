## S10-G3
DECISION: (a)
RULE: One member is one observation; the limit of 100, the exact total and the truncated flag all count observations.
WHY: A user reads evidence post by post, and a cut must never split a post from its interpretation.

## S10-G1
DECISION: (a)
RULE: A candidate with no support members returns a successful source-free response with the view state "empty" and all stored judgments unknown.
WHY: A known account with no post is a normal case, not an error, and nothing governed exists to protect.

## S10-G2
DECISION: (b)
RULE: When the member list is truncated, the body is withheld and the view states that it is withheld because the list is truncated.
WHY: It can never show a body that a hidden withdrawn member influenced; it can be relaxed later if large candidates are common.

## S10-G4
DECISION: (a)
RULE: A metrics-only observation is listed as a member with no assertion id and no observed item.
WHY: The member exists and the user must see it; an empty observed item would look like missing data.

## S10-G5
DECISION: (a)
RULE: A member whose policy has expired, or expires during the request, counts as withdrawn with the source-policy-denied reason, and the view deadline comes only from permitted members.
WHY: An expired member and a withdrawn member mean the same to the user: that source may not be shown.

## S10-G6
DECISION: (a)
RULE: The view shows one availability by the order unavailable (all members blocked), partial (some blocked), review required (only superseded), available, and lists the reason of each member.
WHY: One headline state is easy to read, and the member reasons keep the detail.

## S10-G7
DECISION: (a)
RULE: A member whose interpretation is no longer supported is unavailable with the existing superseded-review-required reason.
WHY: The user's next step is the same as for a superseded member, so no new reason is needed.

## S10-G8
DECISION: (a); this revises the earlier rule that lists the synthetic-evidence reason as a per-member reason.
RULE: A selection that contains a synthetic member is withheld as a whole with the synthetic-evidence-excluded reason.
WHY: A mix of synthetic and real evidence is a data fault, and the installed read already refuses it as a whole.
