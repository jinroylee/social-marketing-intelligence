# C5 — REAL, MINOR

own_repro: true

Evidence:
- Contract E40: every `EvidenceError(...)` reached from `submit_scheduled` (list includes "the route snapshot") needs "EN and KO catalog text for each code"; the fallback is for "an unknown stored reason". AC8/E111 show the reason text of an out-of-date live authority.
- Path (read at e136adcb): `OfflineRoute.snapshot` (contracts.py:111-112) calls `smi_ingestion.adapters.local.parse_time(policy['expires_at'])`, which raises `EvidenceError("timestamp_requires_timezone")` (local.py:19). `EvidenceError` subclasses `Exception`, not `ValueError`, so the snapshot's `except (OSError, ValueError, TypeError)` does not rewrite it. `scheduled_live_authority` (store.py:229-240) returns `error.code`; the tick stores `error.code` as the refused reason (schedules/__init__.py:516-517).
- Test gap: `occurrence_refusals()` (tests/test_discovery_display.py:110) builds its call table only from three smi_tasks files, so it does not follow `parse_time` into smi_ingestion.

Own probe 1 (no DB; `uv run --locked --no-dev`, env in my work dir): live manifest with policy.expires_at, `OfflineRoute(p).snapshot()`:
```
{"expires_at": "2026-12-31T00:00:00Z", "snapshot": "ok"}
{"expires_at": "2026-12-31T00:00:00", "refusal": "timestamp_requires_timezone"}
```
Own probe 2 (`node voter-C5-claude-1/probe.mjs`, real catalogs.mjs + i18n.mjs, `live_discovery_disabled` as a control):
```
{"mapped":false,"control_mapped":true}
{"l":"en","live_authority":"Unknown value","occurrence":"Unknown value","control":"Live discovery is not enabled on this server."}
{"l":"ko","live_authority":"알 수 없는 값","occurrence":"알 수 없는 값","control":"이 서버에서는 라이브 탐색이 활성화되지 않았습니다."}
```
Reachability: an operator edits the live manifest file. That is a real operator action, not DB tampering. I did not repeat the hunter's DB tick run. The producer and the storage path are direct, as quoted above.
Severity: the operator gets a vague message but no data is wrong. The input is rare. Not in the decided list, the known issues or the accepted lists (R3-C6 is about authority fields, not this code). So MINOR.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
