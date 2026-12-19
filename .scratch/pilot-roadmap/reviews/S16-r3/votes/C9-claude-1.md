# C9 vote (voter claude-1)

Vote: NOT REAL
Severity: MINOR (if counted at all; no behaviour differs from a reachable requirement)

Evidence:
- The candidate reads E24 "control 5,000 ... the controls read" as "a document field nested 5,000 deep reads as its value". No depth bound can give that result: every document field has an owner rule that refuses a nested list (AC14: "each field of it that `_validate` refuses" reads as the D1 unreadable value). `document_view` (src/smi_tasks/schedules/__init__.py:131-139) also makes a document with an extra key unreadable as a whole.
- Own probe: scratch-vote-C9-claude-1/probe_c9.py. It runs `document_view(stored.bounded_loads(...))` with the real bound and with the bound removed (MAX_DEPTH=1,000,000, DECODE_DEPTH=2,000,000):
  ```
  MAX_DEPTH=32 field=timezone depth=5000 -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} others_normal=True
  ... (daily_at, lookback_days, daily_allowance, keywords: the same)
  MAX_DEPTH=1000000 field=timezone depth=5000 -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} others_normal=True
  ... (daily_at, lookback_days, daily_allowance, keywords: the same)
  extra key -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
  ```
  So the result at depth 5,000 does not depend on MAX_DEPTH = 32. The hunter's probe uses `daily_allowance`, an integer field, so its output cannot tell the depth bound apart from the type rule.
- The only reading of "the control reads" that the contract can satisfy: DR1/DR2 answer 200, only that field is unreadable, and the other fields read normally. This is the C1 distinction: below the decoder limit the read was per field, and above it the read failed as a whole. The code meets that reading (others_normal=True above; test_discovery_damage.py field_cases has 5,000 as a per-field case).
- "control 5,000" is in the contract since c99d9799, before the baseline b1220cd7. Round 2 (6cb903ba) only added the 3.12/3.13/3.14 parenthetical. So "rewritten in round 2" is not accurate for this text.
- A test written from E24 that expects a 5,000-deep list to read as a value would also contradict AC14 and docs/local-review.md:404. Its existence is speculative, not a reachable product behaviour.

{"candidate":"C9","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
