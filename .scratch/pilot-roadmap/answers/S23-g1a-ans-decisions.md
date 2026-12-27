# S23-g1a decisions (Answerer)

## S23-G2
DECISION: a for the tie, b for the list order
RULE: Between two captures of one native post the smallest `capture_id` wins, then the smallest observation UUID, and `support_ids` lists observation UUIDs sorted by UUID, both in Python code-point order.
WHY: One fixed order that never depends on the database.

## S23-G11
DECISION: a
RULE: A median, an `increase` or a `ratio` is a JSON integer when it is whole and a float otherwise, and MR8 reads these keys with a number reader (a finite number from 0 to 10^15 for values, any finite number for `increase`).
WHY: A true half value must never show as unreadable.

## S23-G14
DECISION: a
RULE: A native post counts as one sample member (its newest in-band capture), `out_of_band` counts posts with no in-band capture, `missing` counts a post whose chosen capture has no value, an unknown time on any member of the window gives `measurement_time_unknown`, and three rows cover these inputs.
WHY: No post is counted twice, and it agrees with the S23-Q7 rule.

## S23-G15
DECISION: a
RULE: Native post identity is the exact string, so `0000123` and `123` are two posts, and the contract and the AGENTS.md state this.
WHY: It keeps the installed identity of the volume owner and the withdrawal table.

## S23-G18
DECISION: a
RULE: `assess` reads with purpose `process` and stores the real outcome when display is denied but process and retain are allowed, the read shows `current_support` `unavailable` with comparison null, and E37 becomes two rows (process denied, display denied only).
WHY: One rule for both owners, as in S22-G4.

## S23-G19
DECISION: a
RULE: Each member of each window decides `current_support`, and AC6 says "a member of either window".
WHY: The owner already reads every member, and the rule holds when the sample changes on a purge.
