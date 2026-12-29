# D1 round 1 decisions

## D1-r1-C1
DECISION: (a)
RULE: D1 does not change for simultaneous first runs of `smi-ingest migrate`, and the backlog gets one item for one lock around the full setup command.
WHY: No requirement covers simultaneous runs, no data is lost, one repeat succeeds, and (b) corrects only a part of the problem; this agrees with D1-G8.
