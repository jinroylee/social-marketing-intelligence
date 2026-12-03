## S17-R1-C1
DECISION: a
RULE: Keep the code; the contract order text and the docs state that the read of the first seed page comes first and its refusals can come before the scan-bound, cursor and branch-ID checks, and a test fixes this order.
WHY: The queries owner must not change in S17, and every outcome is still a refusal.

## S17-R1-C2
DECISION: a
RULE: A restart page reports the same limits as a normal page of the same kind, with all counts 0 and all "reached" flags false.
WHY: The page lists no item, so zero counts are true and simple.

## S17-R1-C5
DECISION: a
RULE: Cap the repeated-entity-ID list and the unavailable-entity-ID list at a fixed, documented number so that every page response stays at most 1,048,576 bytes, and give each capped list a count field and a "truncated" flag.
WHY: Every page must answer HTTP 200 within the size limit, and the count and flag keep the omission visible, as in S17-G02.

## S17-R1-C6
DECISION: a
RULE: Change the count in docs/data-model.md to the real number of installed tables (92), add the four missing dictionary rows, and amend the contract row and the test to match.
WHY: The docs must not state a false fact, and the fix is small.
