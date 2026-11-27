## H4-R0-1
DECISION: a, plus a known limit where the pinned value differs from the row
RULE: Keep each strategy to the character class that its catalog row names and state that limit in the row; give each rare character found one fixed-example test with the value the code gives now, and where that value differs from what the row names, also record it as a known limit with a backlog line.
WHY: A small, stable library keeps rare cases visible, and H4-Q4 says differences from documented behaviour are known limits, not silent pins.

## H4-R0-2
DECISION: a
RULE: Record items 1, 2, 3 and 5 as known limits with backlog lines, and exclude those inputs from the generated tests with the reason stated; for item 4, the test checks only that an empty path is refused, not the exact return value.
WHY: Items 1, 2, 3 and 5 break the catalog rows or let one file pass under two names. Item 4 is refused either way, and H4-Q4 keeps fixes out of H4.
