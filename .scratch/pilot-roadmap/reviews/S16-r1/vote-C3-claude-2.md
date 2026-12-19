# Vote C3 (voter claude-2)

Vote: REAL
Severity: MINOR (reproduces only on SQL tamper; no documented caller writes `{}` or `{"route": ""}`, so the cap is MINOR)

Evidence (own reproduction at b3e11fbc, through the managed wrapper; probe `V2-C3-claude-2-probe.py`, log `V2-C3-claude-2-output.log`):
The probe uses save_settings, then change_activation live, then SQL `UPDATE keyword_schedule_configurations SET route_authority=<v>::jsonb WHERE version=2`, then GET /schedules, GET /schedules/configurations/2 and owner.read_configuration(2). Result: 4 passed.
```
{"stored": "{}", "dr1": 200, "dr1_mode": {"state": "unreadable", ...}, "dr1_current_route_authority": {}, "dr2": 200, "dr2_mode": {"state": "unreadable", ...}, ...}
{"stored": "{\"route\": \"\"}", "dr1": 200, "dr1_mode": {"state": "unreadable", ...}, "dr1_current_route_authority": {"route": ""}, ..., "dr2_route_authority": {"route": ""}, "owner_read_configuration": {"route": ""}}
{"stored": "{\"other\": \"x\"}", ..., "dr1_current_route_authority": {"other": "x"}, ..., "dr2_route_authority": {"other": "x"}, "owner_read_configuration": {"other": "x"}}
{"stored": "[]", ..., "dr1_current_route_authority": {"state": "unreadable", "code": "schedule_value_unreadable"}, ..., "dr2_route_authority": {"state": "unreadable", ...}}
```
Cause: `authority_view` (src/smi_tasks/schedules/__init__.py:156) returns any bounded dict unchanged. It does not use `configuration_mode`.

Requirement text:
- Contract line 50: the D1 unreadable value is for "... a `route_authority` whose mode is `unreadable` ...".
- Contract line 170: DR1, DR2 and DR3 give "the damaged field reads as the D1 unreadable value ... `route_authority` (mode `unreadable`; ...)".
- E24: "`route_authority` = `{}`, `[]`, `5` | DR1 and DR2 200; each damaged field the D1 unreadable value".

The `mode` field is correct. The `route_authority` field is not: `{}` (the first E24 input) is shown raw.

Not covered by decided: G1/E87/E105 decide only `mode`, `allowed_actions` and replay. The existing E87 tests never assert `route_authority` for `{}`. Only E98 (deep nesting) and `[]`/`5` hit the marker branch.

PRE-EXISTING: only in part. The baseline exposes the raw column, but the DR1/DR2 routes and this unreadable-field rule are new in S16.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
