# S16 round 3 hunt: lens L4 (contracts and drift)

Head: 0b1e4925 (product range b1220cd7..4fc773fc). Probes are in `scratch-L4/` (venv for the probes in `scratch-L4/venv`, built `uv run --locked --offline --no-dev`; no database used, no live provider call).

None of these findings is on S16-decided.md, S16-known-issues.md, S16-r1-accepted.md or S16-r2-accepted.md.

---

## S16-R3-L4-1: the D1 display schema of a route authority silently drops `supplementation_policy`

- Class: registry-drift (owner shape vs client display schema). Parity drift against AC13 P23.
- Severity: MINOR. The input is real. MAJOR is arguable, because P23 is a gate for the retirement and the hidden key is an authority pin.
- Input: real. A documented operator path: `[offline.supplementation]` in pilot.toml (`docs/development.md:342,345`), then DC2 `live`. `docs/data-model.md:1581` says that `supplementation_policy` is "part of the execution digest and of the recorded schedule route authority".
- Where:
  - `src/smi_review/static/client/catalogs.mjs` (the `ROUTE_AUTHORITY` record, just above `DISCOVERY_DISPLAY`). Its keys are `route, route_version, manifest_hash, manifest_path, limits, capability, selection_policy, discovery_context`.
  - The producer is `src/smi_tasks/contracts.py:48-53` (`discovery_authority`) with `discovery_configuration` at lines 33-46. It adds `supplementation_policy` when `OfflineRoute.supplementation` is set, and `discovery_policy` when `OfflineRoute.discovery_policy` is set.
  - In `createDisplay` (catalogs.mjs, `case 'record'`), the record kind shows only the schema keys, so any other key is dropped with no marker.
  - Consumers: `discovery.mjs` `renderDetail` (DR2 detail, each field of `D.configuration`) and the DR1 `current.route_authority` (the same `ROUTE_AUTHORITY` kind).
- Expected:
  - Contract AC13 parity map P23: "DR2 detail with each document and authority value as a labelled field". The retired page showed the whole `route_authority` JSON.
  - E41: the "visited leaves equal the schema leaves" walk assumes that the schema covers every key of the owner output.
- Actual: a live authority with `supplementation_policy` shows on the D1 screen with no trace of that key. There is no unknown text and no unreadable text: the key is simply absent.
- Reproduction (no DB):
  1. `scratch-L4/probe_authority_keys.py` (a live manifest in `scratch-L4/live-manifest.json`, `OfflineRoute(..., supplementation=SupplementationPolicy())`, the default values of the settings composition):
     ```
     ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version', 'supplementation_policy']
     brightdata-tiktok-keyword {'version': 'missing-nickname-v1', 'field': 'nickname', 'route': 'brightdata-tiktok-profile', ...}
     ```
     `configuration_mode` of this value is `live`, so `authority_view` returns it unchanged in DR1 `current.route_authority` and in DR2.
  2. `node scratch-L4/probe_authority.mjs` (the same authority through `discoveryDisplay(DISCOVERY_DISPLAY.configuration.fields.route_authority, …)`):
     ```
     schema keys: route,route_version,manifest_hash,manifest_path,limits,capability,selection_policy,discovery_context
     text: Route: Live TikTok keyword search; Route version: v1; ... Input identity: (Response SHA-256: None; Provider: brightdata; Format version: f)
     mentions supplementation/nickname: false
     ```
- Instances:
  - (a) `supplementation_policy`: real input, through the documented config.
  - (b) `discovery_policy`: the same drop. It can be reached only through a trusted Python `OfflineRoute(discovery_policy=...)`; `settings.py:339` never sets it, so this instance is synthetic.
  - Both affect DR2 detail and DR1 `current`.
  - The parity fixture `legacy-schedules-live.html` holds no supplementation, so `tests/test_discovery_parity.py` (P23 only checks `'Configuration history' in html`) cannot catch this.

---

## S16-R3-L4-2: the timezone membership refusal is not at its contract position, and the effective order depends on the platform

- Class: registry-drift (the contract error order vs code).
- Severity: MINOR. Only the first refusal code changes; nothing is written in either order.
- Input: real. A curl caller of the documented DC1 (`docs/local-review.md` D1 commands). The client select offers only members.
- Where:
  - `src/smi_review/schedule_reads.py:160-161`: the step-8 parser check is only `readable_zone` (does `ZoneInfo` load the name).
  - The membership in `ACCOUNTING_TIMEZONES` is checked in the owner, `src/smi_tasks/schedules/__init__.py:310-312`. That is after the authority check (lines 286-287) and after the saved-request check (lines 300-305), and before the unreadable state and the head check.
- Expected:
  - Contract definitions, D1 request errors step 8 ("DC1 `timezone`: `invalid_keyword_schedule_timezone`") come before step 9 ("Then the owner order of AC4", which starts with authority).
  - S16-G2 puts the timezone as the last request error.
  - S16-G5 requires a closed list "that is the same on every platform, with exact case".
- Actual:
  - A non-member name that `ZoneInfo` loads (`Factory`, `posixrules`, and on a case-insensitive file system also `utc` and `asia/seoul`) passes the parser.
  - A non-operator then gets 503 `schedule_operator_authority_required` instead of 400 `invalid_keyword_schedule_timezone`.
  - A reused request ID gets 409 `schedule_request_conflict` instead of the 400.
  - A non-member that `ZoneInfo` refuses (`Mars/Base`) still gets the 400 at the parser.
  - So the first code for `utc` or `asia/seoul` depends on the case sensitivity of the host file system: on macOS here `ZoneInfo` loads them; on a case-sensitive Linux host it refuses them.
- Reproduction (no DB):
  1. `scratch-L4/probe_tz_order.py` (parser only, macOS host, `TZPATH ('/opt/miniconda3/share/zoneinfo', ...)`):
     ```
     'Factory'      member=False parser accepts -> owner decides (authority, saved request first)
     'asia/seoul'   member=False parser accepts -> owner decides (authority, saved request first)
     'utc'          member=False parser accepts -> owner decides (authority, saved request first)
     'Mars/Base'    member=False parser refuses: {'reason': 'invalid_keyword_schedule_timezone'}
     ```
  2. `scratch-L4/probe_tz_owner_order.py` (parser, then `save_settings` with the default reviewer, which has no schedule operator role, then `d1_fault`; `db=None` proves that no connection opens):
     ```
     'Factory'     -> HTTP 503 reason schedule_operator_authority_required
     'utc'         -> HTTP 503 reason schedule_operator_authority_required
     'asia/seoul'  -> HTTP 503 reason schedule_operator_authority_required
     'Mars/Base'   -> HTTP 400 reason invalid_keyword_schedule_timezone (parser)
     ```
  - The Linux result for `utc` and `asia/seoul` (400 at the parser) was not executed here. It follows from `readable_zone` on a case-sensitive zone path.
- Instances:
  - The `_command` docstring at `__init__.py:285` ("authority, the saved request, the timezone, unreadable state, …") documents the code order, which differs from contract step 8.
  - E103 tests only the operator case, where both orders give the same code.

---

## S16-R3-L4-3: `live_authority` `current` is documented as "the next tick admits it", but the tick can still refuse every occurrence

- Class: doc-drift (docstring and contract row E42 vs code).
- Severity: MINOR. The screen text `discovery.authority.current` ("Current: equal to the route of this server") is accurate; the overclaim is in the owner docstring and in E42.
- Input: real. The live manifest is an operator file, and `snapshot()` accepts `can_process: false`. DC2 `live` records such a manifest.
- Where: `src/smi_tasks/store.py:228-239` `scheduled_live_authority`. The docstring says "None when the next tick admits it, else its refusal code". The function runs only `_scheduled_route`. `submit_scheduled` then refuses at `store.py:291` (`source_policy_disallows_discovery`) when the manifest policy does not set `can_process` and `can_retain` to true.
- Expected: contract E42, "DR1 `live_authority` and the result of `submit_scheduled` at the next tick: equal on each version and day".
- Actual: DR1 shows `{state: current, reason: null}`, while each occurrence of each later tick is `refused` with `source_policy_disallows_discovery`.
- Reproduction (no DB): `scratch-L4/probe_live_authority.py scratch-L4/live-manifest-noprocess.json` records the authority as `change_activation(live=True)` would and calls `AcquisitionTasks.scheduled_live_authority` and the `submit_scheduled` policy gate:
  ```
  scheduled_live_authority -> None
  submit_scheduled policy gate passes -> False
  ```
- Instances:
  - The docstring at `store.py:229`.
  - Contract E42.
  - The contract definition "Live authority state" is narrower ("equals the authority that `submit_scheduled` builds now") and matches the code.

---

## S16-R3-L4-4: the client hard-codes the keyword limit instead of reading DR1 `keyword_limit`

- Class: registry-drift (one owner constant vs a copied literal).
- Severity: MINOR. There is no behaviour difference while `KEYWORD_LIMIT == 10`.
- Input: synthetic. A difference shows only if the owner constant changes.
- Where:
  - `src/smi_review/static/client/schedule-form.mjs:307` (`next.edited.keywords.length < 10`).
  - `src/smi_review/static/client/discovery.mjs:314` (`if (keywords.length < 10)` shows the add control).
  - DR1 `keyword_limit` is used only for the note text at `discovery.mjs:437`.
- Expected: contract definitions, "**Keyword limit**: `KEYWORD_LIMIT = 10`, one constant of the schedule owner, read by `_validate`, the parser and (through DR1) the client".
- Actual: the add control and the reducer use the literal 10, so DR1 `keyword_limit` and the enforced client limit can differ.
- Reproduction:
  ```
  $ git grep -n "keyword_limit\|< 10" -- src/smi_review/static/client/discovery.mjs src/smi_review/static/client/schedule-form.mjs
  src/smi_review/static/client/discovery.mjs:314:    if (keywords.length < 10) nodes.push(p.button(... 'addKeyword' ...
  src/smi_review/static/client/discovery.mjs:437:    ... limit = at(D.schedule, schedule, 'keyword_limit');
  src/smi_review/static/client/schedule-form.mjs:307:      if (Array.isArray(next.edited.keywords) && next.edited.keywords.length < 10) {
  ```
- Instances: the two literals above. A related item is `INTEGER_FIELDS` (`schedule-form.mjs:35`), which copies the owner bounds 1–30 and 1–100,000. The contract does not require these bounds through DR1, so that item is not a finding.

---

## S16-R3-L4-5: contract row E24 calls nesting depth 5,000 a "control" that reads, but the code and the tests read it as unreadable

- Class: doc-drift (the contract row E24, which round 2 edited, vs the code and the tests).
- Severity: MINOR. This is a contract text defect: a later independent test written from E24 would expect a depth-5,000 field to read.
- Input: real (the contract text in the tree).
- Where:
  - `.scratch/pilot-roadmap/contracts/S16-contract.md` row E24: "`document` nesting depth 10,000 (control 5,000; the same result on Python 3.12, 3.13 and 3.14, S16-R2-C1)" and "the controls read".
  - The round 2 commit 6cb903ba rewrote this row and kept "control 5,000".
- Expected (the code and the other docs):
  - `stored.MAX_DEPTH = 32` (`src/smi_tasks/schedules/stored.py:18`).
  - `docs/local-review.md:404`: "a value nested deeper than 32 levels … read as `{state: "unreadable", …}`".
  - `tests/test_discovery_damage.py:67`: `cases += [(name, nested(5_000)) for name in DOCUMENT_KEYS]      # deeper than the read bound`, which is a damage case, not a control.
- Actual: a document field nested 5,000 deep reads exactly as one nested 10,000 deep (unreadable), so it is no control.
- Reproduction (no DB): `scratch-L4/probe_e24_control.py` (`document_view(bounded_loads(stored))`):
  ```
  MAX_DEPTH=32 depth=5000: daily_allowance -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} | lookback_days -> 7
  MAX_DEPTH=32 depth=10000: daily_allowance -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} | lookback_days -> 7
  ```
- Instances: only E24. The control that the tests use is `nested(MAX_DEPTH - 1)` (`tests/test_discovery_damage.py:154`).

---

## Checks that found no drift

- `D1_REASONS` (22 codes):
  - Each code has an owner or parser emitter: `git grep` of each literal in `src/*.py`.
  - The `d1_fault` tiers equal the contract and `docs/local-review.md` 426-434.
  - `DISCOVERY_REASON_TEXT` has 22 entries in contract order, and each `discovery.reason.*` key is in EN and KO.
- Other code lists:
  - `RECEIPT_STATUSES`, `LIVE_AUTHORITY_STATES` and `NO_OCCURRENCE_REASONS` vs their catalog maps.
  - The runtime component names and states (8, with `unrecognized`) vs `smi_runtime.codes`.
  - `OWNER_REFUSAL_CODES` gains `schedule_state_unreadable`.
- Display schema vs owner keys:
  - DR3 instance, component and maintenance keys vs `RuntimeStore.health` and `_instance`.
  - The allowance keys vs `ScheduledPostAllowance.read`.
  - The `selection_policy` keys.
- Docs and catalogs:
  - The labels and the EN/KO texts of the client review checklist vs the catalogs: all 13 labels match exactly (`scratch-L4/probe_labels.mjs`).
  - `docs/local-review.md` 390-452 vs `schedule_reads.py`, `__init__.py`, `stored.py`, `allowance.py`, `schedule-form.mjs`: the S16-R2-C2 and C3 sentences, `edited_since_send`, `release`, R9 and the resend.
  - `src/smi_tasks/schedules/AGENTS.md`: `bounded_loads` on every cursor and `::text` decode, DECODE_DEPTH 64, and the two plain loads.
  - `src/smi_review/static/client/AGENTS.md`: the lifecycle of `edited_since_send` equals `schedule-form.mjs:126-144,343,350`.
  - `src/smi_review/AGENTS.md` and `api/AGENTS.md`, `src/smi_runtime/AGENTS.md`.
  - The `data-model.md` ERD and `schema.sql`.
  - `tools/registry_literal_exceptions.toml` (only `schedule-form.mjs` holds the literal `conflict`).
  - The runtime interval path (`defaults.runtime_interval_seconds` → composition → `ReviewApp` → `discovery_shell`).
- Stale references: no stale `/schedules` form, keywords JSON or `execution_mode` text in `docs/`, AGENTS.md or `implementation-roadmap/`.
- Not reported:
  - DR1 docs omit `live_discovery_enabled`: an omission, not a false statement.
  - `docs/tasks.md:394` "HTTP schedule views": it can be read as the D1 screen.
  - The DR3 "newest 20" prose: this is known issue S16-R2-C7.
