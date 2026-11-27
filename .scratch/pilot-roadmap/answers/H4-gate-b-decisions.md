## H4-Q4
DECISION: a
RULE: Record each product defect that the generated tests find as a known limit with a backlog line, keep the tests to documented behaviour, and add no product fix and no expected-failure marker in H4.
WHY: Fixes are new product behaviour, which is out of scope, and H4-L keeps src/ unchanged.

## H4-Q5
DECISION: a
RULE: Add one parametrized test on the real PostgreSQL database that stores each tamper value with SQL and checks what the database read returns.
WHY: The catalog row requires SQL on real PostgreSQL, and about 12 fast queries is a small cost.

## H4-Q6
DECISION: a
RULE: Pin Hypothesis to one exact version: the newest release that is at least two weeks old and passes the dependency audit.
WHY: This matches the other exact development pins and keeps the recorded run repeatable.
