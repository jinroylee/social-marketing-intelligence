# Vote C3 — claude-2

Vote: REAL
Severity: MINOR (synthetic only: needs a hand-deleted `scheduled_post_days` row plus a tampered cap or zone)
own_repro: true

Evidence
- `src/smi_tasks/worker.py:76` stops a new scheduled live POST only on `allowance is None or allowance['remaining'] == 0`. At head `allowance.py:141` gives `remaining = unreadable()` (a dict) whenever the fallback limit is not an int, and `:118-122` gives an unreadable limit for an unreadable zone. A dict never equals 0, so the gate passes and the paid POST proceeds.
- Base b1220cd7: fallback cap 0/-5 gave `remaining == 0` (gate stops); unreadable zone raised in `ZoneInfo(...)` (task fails, no POST). Head is fail-open on the same input. (Base also let cap 100001 through, so that sub-case is not a regression.)
- Contract rule S16-R1-C6 / AC14 make an out-of-range cap and an unreadable zone "unreadable state" that save, activation and tick refuse; `docs/tasks.md:584` makes the worker reopen the allowance before every new scheduled POST. Passing an unreadable allowance as "not exhausted" is outside that intent.
- Reachability: with a day row present the gate reads the column `allowance_limit integer NOT NULL CHECK (allowance_limit > 0)` (schema.sql:50), always an int; my control shows it. save/tick always write the day row via `configure_day`, and no code deletes day rows (`git grep scheduled_post_days -- src`). So only tampered/legacy data reaches the fallback: synthetic.

Own reproduction: scratch-vote-C3-claude-2/test_vote_c3_probe.py, managed run review-20261220051626-70692 (source_sha 0b1e4925):
```
VOTE-C3 control (day row from save): limit=50 remaining=50 gate_stops=False
VOTE-C3 no day row, cap 0: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
VOTE-C3 no day row, cap 100001: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
VOTE-C3 no day row, cap "50": remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
VOTE-C3 no day row, zone Mars/Base: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
1 passed, 3 warnings in 1.24s
```
(gate_stops is the literal predicate of worker.py:76.)

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
