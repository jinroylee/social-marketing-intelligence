# C5 — REAL, MINOR
own_repro: true

Requirement (S16-contract.md E40): "every `EvidenceError(...)` call in the functions that `submit_scheduled` and `require_occurrence` reach (`smi_tasks.store`, `smi_tasks.contracts`, `smi_tasks.schedules`, the route snapshot, ...)" -> "EN and KO catalog text for each code". The route snapshot (`OfflineRoute.snapshot`, contracts.py:111) calls `smi_ingestion.adapters.local.parse_time`, which raises `EvidenceError("timestamp_requires_timezone")`. `_scheduled_route` (store.py:246) calls `route.snapshot()`; `scheduled_live_authority` returns `error.code`; the tick stores `error.code` as the refused reason.

Probe 1 (own; managed run review-20261220104633-37685, no DB use): real `OfflineRoute(...).snapshot()` on an operator live manifest, only `policy.expires_at` varied:
  {"expires_at": "2026-12-31T00:00:00Z", "snapshot": "ok"}
  {"expires_at": "2026-12-31T00:00:00", "refusal": "timestamp_requires_timezone"}

Probe 2 (own; `node voter-C5-claude-2/probe.mjs`, real catalogs.mjs + createI18n):
  {"code":"timestamp_requires_timezone","mapped":false}
  {"locale":"en","live_authority":"State: Out of date: ...; Reason: Unknown value","known_reason_control":"...; Reason: Invalid live discovery route."}
  {"locale":"ko","live_authority":"상태: 오래됨: ...; 사유: 알 수 없는 값","known_reason_control":"...; 사유: 라이브 탐색 경로가 올바르지 않습니다."}

`git grep -n timestamp_requires_timezone -- src tests docs` finds only ingestion emitters, no catalog entry. tests/test_discovery_display.py `occurrence_refusals()` builds its call table only from three smi_tasks files, so it never visits `parse_time`.
Not in S16-decided/known-issues/accepted lists. DISCOVERY_OCCURRENCE_REASON_TEXT is new in the range (baseline count 0), so not pre-existing.

Severity: MINOR. Reachable by a real operator action (hand-editing the live manifest file to a naive ISO expiry), but rare; the screen degrades to the defined unknown fallback text, no wrong state, command or data loss.
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
