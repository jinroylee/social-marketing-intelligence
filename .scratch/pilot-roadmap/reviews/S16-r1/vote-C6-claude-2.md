# Vote C6 (voter claude-2)

Vote: REAL
Severity: MINOR (synthetic stored-value tamper only; E24-class damage)

Evidence (own probe at HEAD b3e11fbc, `V2-C6-claude-2-probe.py`, managed run review-20261219215456-65718, log `V2-C6-claude-2-output.log`):
DR1 `/schedules` after a DC1 save, `DELETE FROM scheduled_post_days` (fallback path), then SQL `jsonb_set(document,'{daily_allowance}',v)`:
```
V2C6 100000 200 current= 100000 limit= 100000 remaining= 100000
V2C6 100001 200 current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'} limit= 100001 remaining= 100001
V2C6 100000000000 200 current= {'state': 'unreadable', ...} limit= 10000000000000000000..len401 remaining= 10000000000000000000..len401
V2C6 0 200 current= {'state': 'unreadable', ...} limit= {'state': 'unreadable', ...} remaining= {'state': 'unreadable', ...}
V2C6 "50" 200 current= {'state': 'unreadable', ...} limit= {'state': 'unreadable', ...} remaining= {'state': 'unreadable', ...}
```
Cause: `src/smi_tasks/schedules/allowance.py:137` `limit = stored if type(stored) is int and stored > 0 else unreadable()` checks only `> 0`, not the owner bound 1-100,000.

Requirement: contract §AC14 (line 170): DR1 answers 200 and "the damaged field reads as the D1 unreadable value" for `keyword_schedule_configurations.document` ("each field of it that `_validate` refuses"); contract Definitions: `daily_allowance` 1-100,000. E24 explicitly lists `document.daily_allowance` = `10**400` -> "each damaged field the D1 unreadable value". The `read` docstring itself promises "a damaged cap of the configuration ... reads as the unreadable value". The same DR1 body shows the cap unreadable in `current` but as a real `limit`/`remaining` in `allowance`, an inconsistency.
Not E27: E27 covers `scheduled_post_days.allowance_limit` (the day row), not the document fallback. Not in the decided list.
Reachability: the no-day-row fallback is a normal path (a later day before its first tick/admission); the damaged value only arises via SQL tamper, so MINOR at most. PRE-EXISTING behaviour, but S16 AC14/E24 newly require it.
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
