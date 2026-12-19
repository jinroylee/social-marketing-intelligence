# Vote C3 (voter claude-1)

Vote: REAL
Severity: MINOR (reachable only by a SQL tamper of `route_authority`; no documented caller saves `{}`/`{"route":""}`)

Requirement: contract D1 unreadable value covers "a `route_authority` whose mode is `unreadable`"; AC14 bullet: DR1/DR2 "damaged field reads as the D1 unreadable value ... `route_authority` (mode `unreadable`; ...)"; E24 lists `route_authority` = `{}` with "each damaged field the D1 unreadable value". Mode predicate (contract l.20) classifies `{}` and objects without a non-empty string `route` as `unreadable`.
Code: `authority_view` (src/smi_tasks/schedules/__init__.py:152-156) returns any bounded dict unchanged, while `_version` (:416) computes `mode` via `configuration_mode`. Decided G1/E87 only settles mode/actions/replay, not the field projection, so this is new.
Own repro (pure projection, no DB) at b3e11fbc, through the managed wrapper:
`dbtest_lock.sh --managed review -- uv run --locked python -B OUT/V2-C3-claude-1-probe.py`
```
{"stored": {}, "mode": "unreadable", "dr2_mode": {"state": "unreadable", "code": "schedule_value_unreadable"}, "dr2_route_authority": {}}
{"stored": {"route": ""}, "mode": "unreadable", "dr2_mode": {"state": "unreadable", ...}, "dr2_route_authority": {"route": ""}}
{"stored": {"other": "value"}, "mode": "unreadable", "dr2_mode": {"state": "unreadable", ...}, "dr2_route_authority": {"other": "value"}}
{"stored": {"route": 5}, "mode": "unreadable", "dr2_mode": {"state": "unreadable", ...}, "dr2_route_authority": {"route": 5}}
{"stored": [], "mode": "unreadable", "dr2_mode": {...}, "dr2_route_authority": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"stored": {"route": "brightdata-tiktok-keyword"}, "mode": "live", "dr2_mode": "live", "dr2_route_authority": {"route": "brightdata-tiktok-keyword"}}
```
DR1 `configurations`/`current` use the same `_version` row projection (:388), so the same raw objects appear there. Existing test `test_ac14_e87_...` (tests/test_discovery_api.py:447) asserts only `mode`, not the `route_authority` field, so it does not catch this.
PRE-EXISTING tag: partly. The baseline returns `c['route_authority']` raw (baseline l.152), but the D1 routes and the unreadable-field rule are new in S16, so the S16 contract row E24 is what fails.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
