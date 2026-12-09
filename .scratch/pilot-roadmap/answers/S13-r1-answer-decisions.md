# S13 review round 1 Answerer decisions

## S13-R1-C2
DECISION: (a). S13-Q2 does not change.
RULE: Keep the design with no schema change, and state in AC1 and in the docs that an event identity is kept only while its event is retained.
WHY: No real path replays a commit after 1,000 later events, and a new table for that case costs more than it gives.

## S13-R1-C56
DECISION: (a). Same rules as S13-G20 and S13-G22.
RULE: Fix both in this ticket: the shared task reader reads the three wrong-type shapes as unreadable or empty so that TR2 and TR4 answer HTTP 200, and the scope and authority projections keep only values of the closed shape (known route and route-version values, and free text only where AC7 allows it).
WHY: The contract already promises this behaviour, the fix is small, and tampered text must not reach the public read.
