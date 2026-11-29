## S11-G1
DECISION: a
RULE: Order candidates with unknown inputs among themselves by source order.
WHY: They only fill room that known candidates leave, so a simple, stable order is enough.

## S11-G6
DECISION: a
RULE: Show a task that has a selection policy but no recorded selection yet as "not started" (zero ranked, no omissions), and use "legacy unrecorded" only for tasks admitted before S11.
WHY: A new task must not be labelled as old data.

## S11-G21
DECISION: a
RULE: For a candidate that cannot be assessed, record the rank inputs that are present (such as publication time and recency bucket), list only the missing ones as unknown, and keep it after all known candidates.
WHY: Present facts stay visible and absent ones stay explicit unknowns, as the requirement asks.

## S11-G27
DECISION: a
RULE: The operator sets the recency bucket width as a whole number of days from 1 to 366.
WHY: This is what "day buckets" means in S11-Q2, and it is simple to state in the docs.

## S11-G17
DECISION: a
RULE: When a run stops with a failure, give each remaining candidate the omission reason "not collected (run failed)".
WHY: Every left-out candidate keeps a reason, and the reason says what happened.
