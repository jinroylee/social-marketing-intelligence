# S12 review round 2 Answerer decision

## S12-R2-C2
DECISION: (a). This refines S12-G2 and S12-R1-C8; the page size range (1 to 23, default 20) stays.
RULE: A comparison or shortlist page holds at most `limit` items and stops before the next item would take the response above 1 MiB, holds at least one item, and returns `next_cursor` so that the next page continues from the first item it did not hold; with the largest valid input, one item and the page header must always fit within 1 MiB.
WHY: It covers both reproduced cases and future ones, and no bound on what a person can type changes.
