# Vote C3 — claude-1

Vote: REAL
Severity: MINOR (synthetic input only)
own_repro: true

Evidence:
- Code at head: `worker.py:76` stops only on `allowance is None or allowance['remaining'] == 0`. `allowance.py:118-143` (head) gives `remaining = unreadable()` (a dict) when the no-day-row fallback has a cap outside 1-100,000 or an unreadable `accounting_timezone`. A dict is never `== 0`, so the gate passes. At b1220cd7 a cap <= 0 gave `remaining == 0` (gate stops) and a bad zone raised in `ZoneInfo(...)` before any POST. worker.py is unchanged in the range, so this is a behaviour change from the allowance.py edit.
- After the POST, `admit` with no day row calls `configure_day` with the same document: a cap <= 0 violates the schema CHECK, a bad zone raises in `ZoneInfo`. So the paid POST is made and its records are then refused, against docs/tasks.md:584 ("no HTTP and no cost commitment for that request") and the fail-closed intent of rule S16-R1-C6 (unreadable cap = unreadable state for commands).
- Own probe: scratch-vote-C3-claude-1/test_c3_vote.py, managed run review-20261220051519-69037 (source 0b1e4925), verbatim:
  ```
  VOTE-C3 rows of scheduled_post_days after save: 1
  VOTE-C3 no day row, cap 0: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 no day row, cap -5: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 no day row, cap "50": remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 no day row, zone Mars/Base: remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  VOTE-C3 day row with cap 0 refused by schema: CheckViolation new row for relation "scheduled_post_days" violates check constraint "scheduled_post_days_allowance_limit_check"
  1 passed, 4 warnings in 1.24s
  ```
  (`gate_stops` is the verbatim worker.py:76 condition over the head `read(..., connection=c)`.)
- Reachability: synthetic only. Save, activation and tick all call `configure_day` (schedules/__init__.py:259, 365, 486), so a day row exists in normal use (first output line), and the save/tick refuse an out-of-range cap. To reach the fallback you must delete the day row and hand-edit the stored document or zone. Per REVIEW.md this caps it at MINOR.

jsonl: {"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
