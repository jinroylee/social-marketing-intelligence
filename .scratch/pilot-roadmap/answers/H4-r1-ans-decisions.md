## H4-R1-C7
DECISION: a
RULE: Keep the C2.1 and C1.6 strategies as they are, and make contract rows E9 and E6 state which part of the catalog row is generated and which part is fixed examples; add no new strategies.
WHY: Each row has a strategy that meets the spec, H4-R0-1 already allows a narrower class when the row states it, and the product results are correct.

## H4-R1-C8
DECISION: a
RULE: Limit the E29 check to the H4 change itself, so that a later ticket that mentions the library in any AGENTS.md or docs page does not fail the shared check.
WHY: Later tickets are expected to use the library and document it, and C4.4 applies only to the change range.
