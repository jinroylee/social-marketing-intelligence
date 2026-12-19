# S16 round 3 — hunt L3 (composition and regression)

Tree: HEAD 0b1e4925 (product head 4fc773fc). Base for before/after: b1220cd7.
Probe file: `scratch-L3/test_l3_probe.py` (with `scratch-L3/base_allowance.py` = `git show b1220cd7:src/smi_tasks/schedules/allowance.py`).
Probe run: managed wrapper, run `review-20261220050641-62907`, 3 passed. The literal probe output is quoted under each finding.

---

## S16-R3-L3-1 — The worker's live-POST allowance gate now passes when the allowance fallback is unreadable

- Class tag: behaviour-change (a consumer of a changed function)
- Severity: MINOR. The input is synthetic: the reproduction needs a hand-edited row (no `scheduled_post_days` row for the occurrence day, and a document `daily_allowance` outside 1–100,000). A tick always writes the day row first (`configure_day`), so no documented path reaches this.
- Location: `src/smi_tasks/worker.py:74-77` (unchanged consumer) with `src/smi_tasks/schedules/allowance.py:121-143` (changed in S16-R1-C6 and S16-R2-C1)
- Expected: the S16 changes to the allowance read do not change the worker gate. `docs/tasks.md:584` says: "Before every new scheduled live POST, the worker reopens the shared remaining new-post allowance of the occurrence day on its fenced connection. If the allowance is exhausted, the task waits visibly as `scheduled_daily_new_post_allowance_exhausted`." The contract scope of rule S16-R1-C6 covers the reads, save, activation and tick. It names no change to the worker gate.
- Actual: `ScheduledPostAllowance.read` now returns `remaining` as the dict `{'state': 'unreadable', ...}` when a fallback cap is outside 1–100,000, and also when the zone is unreadable. The gate is `if allowance is None or allowance['remaining'] == 0`. A dict is never `0`, so the gate lets the paid scheduled live POST continue. At the base, a fallback cap of 0 or below gave `remaining == 0`, and the worker stopped before the POST. At the base, an unreadable zone raised before the POST. `admit` still refuses the records later, but only after the POST was dispatched and metered.
- Reproduction (`scratch-L3/test_l3_probe.py::test_probe_c_worker_gate_value_of_the_allowance_fallback`: save at v1, `DELETE FROM scheduled_post_days`, `jsonb_set` of `daily_allowance`, then read the base module and the head module for the same day):
  ```
  PROBE-C cap 0: base remaining=0 gate_stops=True; head remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  PROBE-C cap -5: base remaining=0 gate_stops=True; head remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  PROBE-C cap 100001: base remaining=100001 gate_stops=False; head remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  ```
- Instances of the class: (1) `worker.py:76`, out-of-range cap in the fallback. (2) The same line with an unreadable `keyword_schedules.accounting_timezone` and no day row: `allowance.py:118-122` returns `limit` and `remaining` unreadable, but at the base `ZoneInfo(...)` raised before the POST. This instance comes from reading the code; I did not run it. Other consumers of the allowance read: `store.py:672` → `status._allowance` (T1) only projects the value and has no gate.

## S16-R3-L3-2 — The closed time-zone check (S16-G5) runs after authority and after the saved request, not with the request errors of S16-G2

- Class tag: composition-order
- Severity: MINOR. The input is real: `Factory` is the E103 row input, and a `curl` caller (the documented DC1 route) can send it. No row is written in any case, and only the returned code is different. Note: the contract's own exception ("accepted also when the stored name is not a member") depends on stored state, so the parser cannot run the whole check. The reorder is still observable in the two cases below.
- Location: `src/smi_review/schedule_reads.py:149-150` (step 8 checks only `readable_zone`, that is, `ZoneInfo`). The membership check is in `src/smi_tasks/schedules/__init__.py:310-312`, inside `_command`, after `require_schedule_operator` (:287) and after the saved-request lookup (:300-305).
- Expected: contract "D1 request errors", step 8 (DC1 `timezone`: `invalid_keyword_schedule_timezone`), comes before "9. Then the owner order of AC4" (authority, then the saved request). S16-G2 says: "Check errors in this fixed order and return only the first: request shape …, then time and timezone." E103 says that `Factory`, `posixrules`, `asia/seoul` and `utc` give 400 `invalid_keyword_schedule_timezone`.
- Actual: a zone that `ZoneInfo` loads but that is not in `ACCOUNTING_TIMEZONES` passes the parser. The result then depends on owner state:
  - On a server without the operator role, it is 503 `schedule_operator_authority_required`. A zone that `ZoneInfo` refuses gives 400 `invalid_keyword_schedule_timezone`.
  - With a request ID that is already used, it is 409 `schedule_request_conflict` instead of 400.
- Reproduction (`test_probe_a_non_member_zone_non_operator`, `test_probe_b_non_member_zone_reused_request_id`):
  ```
  PROBE-A non-operator DC1 timezone Factory -> (503, 'configuration_required', 'schedule_operator_authority_required')
  PROBE-A non-operator DC1 timezone Mars/Base -> (400, 'invalid_request', 'invalid_keyword_schedule_timezone')
  PROBE-B first DC1 -> {'status': 'saved', 'version': 1, 'mode': 'offline', ...}
  PROBE-B same id, timezone Factory -> (409, 'conflict', 'schedule_request_conflict')
  PROBE-B new id, timezone Factory -> (400, 'invalid_request', 'invalid_keyword_schedule_timezone')
  ```
- Instances of the class: every member of `zoneinfo.available_timezones()` outside the 597 (`Factory`, `localtime`, `posixrules`, `posix/*`, `right/*`), and every name that the host `ZoneInfo` loads (for example a case variant on a case-insensitive file system). Each one meets the same two orders. The client form cannot send them, because it uses a select of `accounting_timezones`.

## S16-R3-L3-3 — docs/tasks.md still describes the retired schedule views and live selection by save

- Class tag: doc-drift (stale prose)
- Severity: MINOR. The input is real: this is checked-in operator documentation.
- Location: `docs/tasks.md:394` and `docs/tasks.md:398`. Both lines are unchanged from base b1220cd7 (lines 394 and 398 there). They are not in the E34/E37 lists, so `tests/test_discovery_docs.py` does not check them.
- Expected: S16-Q1, AC4 and AC13. The save command never changes the mode, and a separate DC2 command with confirmation activates live. `schedule_views.py` is removed. The edited sibling lines `docs/tasks.md:396` and `:603` already describe the D1 screen and DC2.
- Actual:
  - :394 "The HTTP schedule views and task views render them together with independent hard limits …". The HTTP schedule views are removed, and the D1 client screen renders these values now.
  - :398 "The operator must explicitly select live execution and save its exact route authority, as a later section describes." This is the retired execution-mode select plus save. Since S16, a save never changes the mode and is refused while live. Live authority comes only from DC2 `live` (`change_activation`).
- Reproduction: `grep -n "HTTP schedule views\|must explicitly select live execution" docs/tasks.md` →
  ```
  394:The HTTP schedule views and task views render them together with independent hard limits ...
  398:GET never admits or executes. The default is visibly offline. The operator must explicitly select live execution and save its exact route authority, as a later section describes. ...
  ```
- Other instance, weaker: `docs/user-guide.md:730` (unchanged from base): "Most writes are bound to a request, but schedule configuration is protected by `expected_version` and **has no `request_id` parameter**." This is true for the Python `configure` example above it. But the same section (line 710) now sends the D1 save, and DC1 (`save_settings`) has a `request_id` with an exact-replay `duplicate`.

---

## Probes with no candidate

- `submit_scheduled` refactor into `_scheduled_route` (`src/smi_tasks/store.py`): the check order and the values are the same as at base (route None, snapshot, live gate, non-object authority, pre-S11 baseline, full compare, supplied-reference route). `snapshot()` turns `OSError` into `EvidenceError`, so `DR1 live_authority` cannot become a 503.
- Runtime consumer `smi_runtime/runtime.py:308-319` reads `tick()['schedule']['document']['daily_at']` and `accounting_timezone`. After a successful tick, the current document passed `document_readable` and the zone passed `readable_zone`, so `document_view` returns the plain fields. I found no behaviour change for real input.
- `tick` decoding through `bounded_loads` (`::text` columns): a jsonb `null` authority decodes to `None` as at base (offline context). Floats and integers decode as `json.loads` does, so the occurrence `route_authority` copy and the `scheduled_live_authority` comparison are unchanged.
- DC1 byte bound: `document_bytes` equals `contracts.encoded` (UTF-8, `ensure_ascii=False`, compact separators).
- Client `schedule-form.mjs` (`edited_since_send`, `resend`, `apply` version guard) and `discovery.mjs` (`commandEvent`, the handle reuse in `perform`, the `readStarted` sequence in `readSchedule`): I traced the R3/R7 compositions for refused, conflict, uncertain then check, and activation while dirty. I found no case that loses an edit or sends a second request ID for an exact resend.
- Docs freshness: `git grep` for `S16` future or pending wording, `schedule_views`, `keywords JSON`, `POST /schedules`, `execution mode`, `runtime_interval_seconds`. Only the lines of S16-R3-L3-3 are stale. `implementation-sequence.md:129` and `gap-analysis.md:38` are snapshot notes (decided).
