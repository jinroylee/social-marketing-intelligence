# Vote C6 — claude-1

Vote: REAL
Severity: MINOR (synthetic stored-value tamper only; PRE-EXISTING: baseline b1220cd7 allowance.py:112 took `document['daily_allowance']` as the limit unchecked)

Evidence (own reproduction at b3e11fbc, managed wrapper, review DB):
- Requirement: AC14 "the damaged field reads as the D1 unreadable value ... covers `keyword_schedule_configurations.document` (each field of it that `_validate` refuses)"; owner rule `daily_allowance` 1–100,000 (contract §Definitions, `field_valid` -> `_count(value, 1, 100_000)`); E24 lists `10**400` for `document.daily_allowance`. The `ScheduledPostAllowance.read` docstring itself promises "a damaged cap of the configuration ... reads as the unreadable value".
- Code: `src/smi_tasks/schedules/allowance.py:137` `limit = stored if type(stored) is int and stored > 0 else unreadable()` — no upper bound, so `remaining` is derived from the damaged cap.
- Probe: `OUT/V2-C6-claude-1-probe.py`, log `OUT/V2-C6-claude-1-probe.log`. Save config (Asia/Seoul) on 2026-10-04, SQL-set `document.daily_allowance`, then move the clock to the next local day (no day row exists yet: the natural fallback, no row deletion needed), read owner.read and DR1 over loopback:
```
CASE 100001 day_rows= ['2026-10-04'] accounting_day= 2026-10-05 | DR1 current.document.daily_allowance= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} | DR1 allowance.limit= 100001 remaining= 100001 | owner.read daily_allowance.limit= 100001
CASE 100000000000 ... | DR1 current.document.daily_allowance= {'state': 'unreadable', ...} | DR1 allowance.limit= 100000000000...(401 chars) remaining= 100000000000...(401 chars)
CASE -5 ... | DR1 allowance.limit= {'state': 'u...(60 chars) remaining= {'state': 'u...(60 chars)
CASE "50" ... | DR1 allowance.limit= {'state': 'u...(60 chars) remaining= {'state': 'u...(60 chars)
CASE 50 ... | DR1 current.document.daily_allowance= 50 | DR1 allowance.limit= 50 remaining= 50
5 passed in 2.13s
```
- Same DR1 body marks the document cap unreadable but shows 100001 / 10**400 as the actual limit and remaining; negative and text controls are correctly unreadable. Not E27 (that row is `scheduled_post_days.allowance_limit`, a different stored value). Reachable only by SQL tamper of the stored document, so MINOR.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
