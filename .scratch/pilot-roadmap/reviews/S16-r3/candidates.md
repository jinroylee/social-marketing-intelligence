# S16 round 3 candidates (merged by the review lead)

Head under review: tree 0b1e4925 (product head 4fc773fc). Range: `git diff b1220cd785d158629ebc7ef236ce2ce43a1cfae5 4fc773fc53c2d6ff046753face076a3263b7f635 -- src tests tools docs pyproject.toml implementation-roadmap`.
Sources: `verify-r2.md`, `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md` (all in this directory). Probes: `scratch-verify/`, `scratch-L1/` to `scratch-L4/`.
PRE-EXISTING check: `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>` for each cited file. No votes in this file.
Decided list check: S16-decided.md, S16-known-issues.md (S16-R2-C4 to C8), S16-r1-accepted.md, S16-r2-accepted.md. None of C1 to C9 is a decided item; C1 is the remaining part of the accepted S16-R2-C3 (new evidence: two event orders that the r2 tests and the checker do not cover).

Round 3 is the last round: only accepted MAJOR and BLOCKER findings are corrected; accepted MINOR findings become known issues.

| ID | Lens(es) | Tag | Proposed severity | Input | PRE-EXISTING |
|---|---|---|---|---|---|
| C1 | verify (C3 PARTIAL), L1, L2 | spec-intent, test-gap (PARTIAL of accepted MAJOR S16-R2-C3) | MAJOR | real | no |
| C2 | L2 | text-unicode, behaviour (input focus) | MAJOR (hunter: may be MINOR) | real | no |
| C3 | L3 | behaviour-change | MINOR | synthetic | no |
| C4 | L3, L4 | composition-order, registry-drift | MINOR | real | no |
| C5 | L3 | doc-drift | MINOR | real | no |
| C6 | L4 | registry-drift (display schema) | MINOR (hunter: MAJOR arguable) | real | no |
| C7 | L4 | doc-drift (docstring, contract E42) | MINOR | real | no |
| C8 | L4 | registry-drift (copied literal) | MINOR | synthetic | no |
| C9 | L4 | doc-drift (contract E24) | MINOR | real (contract text) | no |

Counts: 9 candidates. MAJOR 2 (C1, C2), MINOR 7. PRE-EXISTING 0.

---

## C1 — An edit made after a save was sent is still replaced by a later DR1 read (PARTIAL correction of S16-R2-C3)

- Lenses: verify-r2 (C3: PARTIAL, instances A and B), L1 (S16-R3-L1-1), L2 (S16-R3-L2-1). L1-1 and L2-1 are the same defect as instance B.
- Tag: spec-intent, test-gap. REVIEW.md rule "severity of a partial correction": PARTIAL of an accepted MAJOR.
- Proposed severity: MAJOR.
- PRE-EXISTING: no. `src/smi_review/static/client/schedule-form.mjs` does not exist at b1220cd7 (new in the range).
- file:line:
  - `src/smi_review/static/client/schedule-form.mjs:128` (`send` sets `edited_since_send = false` for every new command).
  - `src/smi_review/static/client/schedule-form.mjs:138-156` (`apply`): `:139` rejects a read only by sequence number or `read.version < stored.version`, never against the receipt version; `:144` ends `edited_since_send` at the first applied read with no command open; `:148-152` sets `base_version` to the version of that read.
  - `src/smi_review/static/client/discovery.mjs:331` (`busy` = `in_flight || uncertain || waiting`: a pending post-receipt read is not busy, so the command buttons stay enabled).
  - Checker: `tests/client/schedule-form-check.mjs:21-23,133` (the R7 fact ends at the first applied read with no command open) and `:206` (the fact is reset at each new command).
- Expected (binding: AC11 R7, R1, S16-G3; S16-R2-C3 correction instruction in S16-r2-accepted.md): "Scope: an edit made after a save was sent, while it is in flight, uncertain, or between its `accepted` or `duplicate` receipt and the first DR1 read applied after that receipt. A DR1 read never replaces such an edit, whether it is the read after the receipt or a timer, focus or shared read during the command." "R7 sets `base_version` to the receipt version." AC11 R7: "an edit made during the command stays."
- Actual:
  - Instance A (verify-r2): after the receipt, the operator edits back to the stored value, then sends `tick`, `activate`, `deactivate` or `save` before the post-receipt read is applied. `send` clears the fact; the post-receipt read (v2, cap 55) replaces the edit (50). After a `readFailed`, the window stays open until the next successful revalidation.
  - Instance B (verify-r2, L1-1, L2-1): a timer/focus read starts while the save is in flight, the server answers it before the save commits (v1), and it arrives after the receipt (v2). `apply` accepts it, clears the fact and moves `base_version` back from 2 to 1; the post-receipt read v2 then replaces the edit. Same for a `duplicate` receipt and for an exact `resend` after `uncertain`.
  - The checker's R7 oracle has the same end conditions as the reducer, so its default run (2,052,837 states) finds no violation; with only the model boundary changed to the instruction's wording, it finds A at depth 6 and B at depth 7 inside the default alphabet and budget.
- Reproductions (verbatim):
  - verify-r2, `scratch-verify/c2c3_probe.mjs` (instance A; stored v1 cap 50; edit 55; save r1; accepted v2; edit back to 50; another command; the post-receipt read v2 cap 55):
    ```
      after edit back (tick)        {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":null,"uncertain":null,"ess":true}
      after tick sent               {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":"r2","uncertain":null,"ess":false}
      post-receipt DR1 v2 cap 55 -> {"cap":55,"dirty":false,"base":2,"stored_v":2,"in_flight":"r2","uncertain":null,"ess":false}
      (same result for activate, deactivate and save)
      readFailed, edit back, tick, tick receipt, its DR1 v2 -> {"cap":55,"dirty":false,"base":2,"stored_v":2,...}
    ```
  - verify-r2, instance B:
    ```
      after receipt v2                   {"cap":50,"dirty":false,"base":2,"stored_v":1,...,"ess":true}
      T1 (v1, served pre-commit) applied {"cap":50,"dirty":false,"base":1,"stored_v":1,...,"ess":null}
      post-receipt read v2 cap 55 ->     {"cap":55,"dirty":false,"base":2,"stored_v":2,...,"ess":null}
    ```
  - L1: `node /Users/makinarocks/smi-h2/outputs/review/a37e393814564692afc1d120925a7ba8/dispatches/S16-r3-review/scratch-L1/probe-r7-stale-read.mjs`:
    ```
    --- accepted
    edit 55                                      {"cap":55,"text":"55","dirty":true,"base":1,"stored":1,"ess":null}
    save r1 (in flight)                          {"cap":55,"text":"55","dirty":true,"base":1,"stored":1,"ess":false}
    timer read started seq 1                     {"cap":55,"text":"55","dirty":true,"base":1,"stored":1,"ess":false}
    edit back to 50 during the flight            {"cap":50,"text":"50","dirty":false,"base":1,"stored":1,"ess":true}
    accepted v2; receipt read seq 2              {"cap":50,"text":"50","dirty":false,"base":2,"stored":1,"ess":true}
    timer read seq 1 arrives (v1, cap 50)        {"cap":50,"text":50,"dirty":false,"base":1,"stored":1,"ess":null}
    receipt read seq 2 arrives (v2, cap 55)      {"cap":55,"text":55,"dirty":false,"base":2,"stored":2,"ess":null}
    --- duplicate
    (same lines; the final state is cap 55, clean, base 2)
    ```
  - L2: `node /Users/makinarocks/smi-h2/outputs/review/a37e393814564692afc1d120925a7ba8/dispatches/S16-r3-review/scratch-L2/p1-stale-read-after-receipt.mjs`:
    ```
    edit         {"cap":55,"base":1,"ess":null,"dirty":true,"stored":1} []
    save         {"cap":55,"base":1,"ess":false,"dirty":true,"stored":1} ["command:r1"]
    readStarted  {"cap":55,"base":1,"ess":false,"dirty":true,"stored":1} ["read:1"]
    edit         {"cap":50,"base":1,"ess":true,"dirty":false,"stored":1} []
    accepted     {"cap":50,"base":2,"ess":true,"dirty":false,"stored":1} ["read:2"]
    loaded       {"cap":50,"base":1,"ess":null,"dirty":false,"stored":1} []
    loaded       {"cap":55,"base":2,"ess":null,"dirty":false,"stored":2} []
    FINAL edited.daily_allowance = 55 dirty = false
    ```
  - Checker variants (verify-r2, `scratch-verify/run_variant.mjs` with `check-variant-A.mjs` / `check-variant-B.mjs`; real reducer, model boundary changed only):
    ```
    {"variant":"check-variant-A.mjs","depth":6,"states":67769,"violations":{"R7: a DR1 read replaced an edit made after the send":1}}
      editDifferent > save > editEqual > apply > accepted > save > serve > loaded
    {"variant":"check-variant-B.mjs","depth":7,"states":365192,"violations":{"R7: a DR1 read replaced an edit made after the send":1}}
      editDifferent > save > editEqual > timerRead > serve > apply > accepted > loaded > serve > loaded
    ```
- Real or synthetic: real. A: the buttons are enabled during the post-receipt read (`discovery.mjs:331`); `readFailed` is a documented event path. B: the review server is a `ThreadingHTTPServer` (`src/smi_review/server.py:21`); the freshness read is numbered at start and delivered on arrival (`discovery.mjs:644-657`); the contract checker models "delivered in any order with other reads". B depends on response timing.
- All instances:
  1. A with `tick`, `activate`, `deactivate`, `save` (for `save`, a later `conflict`/`refused` of r2 then loses the 50: the conflict keeps `edited` = 55).
  2. A after `readFailed` of the post-receipt read.
  3. B with `accepted`, with `duplicate`, and after an exact `resend` of an uncertain save.
  4. B's `base_version` regression 2 → 1 (`:152`): a save in that window sends `expected_head` 1 and gets a head conflict.
  5. Every document field (the REVERT_ROWS class: timezone, daily_at, integer fields, keyword key/query/subject_ids, add/remove row), since `apply` treats all fields alike.
  6. The checker oracle (`schedule-form-check.mjs:21-23,133,206`) encodes the reducer's boundaries instead of the binding rule.
- Related observation, not part of this claim (verify-r2 calls it a question of intent): the reducer also ends the fact on `conflict` and `refused` (`schedule-form.mjs:343,350`); after "edit 55, save, edit back to 50, conflict", a timer read v2 (cap 70) replaces the 50 while the conflict stays open. Side note (verify-r2): in window A, DC2 takes `expected_head = stored.version` (`schedule-form.mjs:116`) = 1, so an activation gets a head conflict.

---

## C2 — Each DR1 revalidation rebuilds every settings input, also while the operator types

- Lens: L2 (S16-R3-L2-2).
- Tag: text-unicode (IME composition), behaviour.
- Proposed severity: MAJOR (hunter's rating; the hunter notes it may be graded MINOR as browser-checklist material). The focus/IME loss is inferred from the replaced DOM node, not observed in a browser.
- PRE-EXISTING: no. `src/smi_review/static/client/discovery.mjs` does not exist at b1220cd7.
- file:line: `src/smi_review/static/client/discovery.mjs:652` (freshness `show` → `adopt(seq, read)`); `:124` (`adopt` true for every newer read with the same or higher version); `:182-184` (`renderSchedule` always calls `renderForm`); `:323` (`renderForm` → `p.fill(...)` replaces every input, select and textarea); `:155-156` (the `formChanged` guard, "an edit only updates its error marks, so the typed text and the caret stay", covers only the `dispatch` path).
- Expected: spec §Failure and recovery and S16-Q6/G3 (edits are preserved while a read revalidates); the module's own rule at `discovery.mjs:155` (the caret stays while the operator edits); `src/smi_review/static/client/AGENTS.md` ("Locale changes patch text/safe attributes ... preserving controls"; S15 precedent: composer text, caret and IME composition stay across reads).
- Actual: after one revalidation with an unchanged DR1 body, the query input the operator was typing in is removed from the document and replaced by a new element with the same value. By default this repeats every 15 s (`data-revalidation-interval-seconds`) and on focus/navigation revalidations.
- Reproduction (verbatim): `node /Users/makinarocks/smi-h2/outputs/review/a37e393814564692afc1d120925a7ba8/dispatches/S16-r3-review/scratch-L2/p3-revalidation-rebuilds-input.mjs` (real `mountDiscovery`, `createFreshness`, `createApi`, test DOM stub `tests/client/dom.mjs`, KO locale):
  ```
  after typing: same element = true  edited query = "선크림 리뷰 ㅊ"  DR1 reads = 1
  after revalidation: DR1 reads = 2  same element = false  old element still in the tree = false  query inputs in the tree = 1  new value = "선크림 리뷰 ㅊ"
  ```
- Real or synthetic: real (default revalidation while typing; unchanged server document).
- All instances: every control of `renderForm` (timezone select, `daily_at`, `lookback_days`, `daily_allowance`, each keyword `key`, `query`, `subject_ids`); also a post-receipt read (`discovery.mjs:160-161`) and a recovery read (these follow an explicit operator action).

---

## C3 — The worker's live-POST allowance gate passes when the allowance fallback is unreadable

- Lens: L3 (S16-R3-L3-1).
- Tag: behaviour-change (unchanged consumer of a changed function).
- Proposed severity: MINOR (synthetic input).
- PRE-EXISTING: no. `src/smi_tasks/worker.py:74-77` is unchanged in the range (`git diff --stat b1220cd7 4fc773fc -- src/smi_tasks/worker.py` is empty), but at b1220cd7 the fallback returned `remaining == 0` for a cap ≤ 0 and `ZoneInfo(...)` raised for an unreadable zone; the change in `allowance.py` makes the gate pass.
- file:line: `src/smi_tasks/worker.py:76` (`if allowance is None or allowance['remaining'] == 0:`) with `src/smi_tasks/schedules/allowance.py:118-143`.
- Expected: `docs/tasks.md:584`: "Before every new scheduled live POST, the worker reopens the shared remaining new-post allowance of the occurrence day on its fenced connection. If the allowance is exhausted, the task waits visibly as `scheduled_daily_new_post_allowance_exhausted`." S16-R1-C6 covers reads, save, activation and tick; it names no change to the worker gate.
- Actual: with no day row and a fallback cap outside 1–100,000 (or an unreadable zone), `remaining` is `{'state': 'unreadable', ...}`, which is never `0`, so the paid scheduled live POST proceeds; `admit` refuses the records only after the POST.
- Reproduction (verbatim): `scratch-L3/test_l3_probe.py::test_probe_c_worker_gate_value_of_the_allowance_fallback` (managed run `review-20261220050641-62907`; save v1, `DELETE FROM scheduled_post_days`, `jsonb_set` of `daily_allowance`, read with the base module `scratch-L3/base_allowance.py` and the head module):
  ```
  PROBE-C cap 0: base remaining=0 gate_stops=True; head remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  PROBE-C cap -5: base remaining=0 gate_stops=True; head remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  PROBE-C cap 100001: base remaining=100001 gate_stops=False; head remaining={'state': 'unreadable', 'code': 'schedule_value_unreadable'} gate_stops=False
  ```
- Real or synthetic: synthetic (needs a hand-edited row: no `scheduled_post_days` row for the day plus an out-of-range cap; a tick always writes the day row first via `configure_day`).
- All instances: (1) out-of-range fallback cap at `worker.py:76`; (2) unreadable `accounting_timezone` with no day row (code reading only, not run). `store.py:672` → `status._allowance` only projects the value (no gate).

---

## C4 — The closed time-zone membership check (S16-G5) runs after authority and the saved request, not at request-error step 8; the first code depends on the platform

- Lenses: L3 (S16-R3-L3-2), L4 (S16-R3-L4-2). Merged duplicate.
- Tag: composition-order, registry-drift.
- Proposed severity: MINOR (only the first refusal code differs; nothing is written).
- PRE-EXISTING: no. `src/smi_review/schedule_reads.py` and `src/smi_tasks/schedules/timezones.py` do not exist at b1220cd7.
- file:line: `src/smi_review/schedule_reads.py:149-150` / `:160-161` (step 8 checks only `readable_zone`, i.e. whether `ZoneInfo` loads the name); `src/smi_tasks/schedules/__init__.py:310-312` (membership in `ACCOUNTING_TIMEZONES`, inside `_command`, after `require_schedule_operator` at `:286-287` and the saved-request lookup at `:300-305`); docstring `__init__.py:285` states the code order.
- Expected: contract "D1 request errors" step 8 (DC1 `timezone`: `invalid_keyword_schedule_timezone`) before step 9 ("Then the owner order of AC4"); S16-G2 ("Check errors in this fixed order and return only the first: ... then time and timezone"); S16-G5 ("accept only zone names from a closed list that is the same on every platform, with exact case"); E103 (`Factory`, `posixrules`, `asia/seoul`, `utc` give 400 `invalid_keyword_schedule_timezone`). Note (L3): the contract's own exception (a zone equal to the stored zone is accepted) depends on stored state.
- Actual: a non-member name that `ZoneInfo` loads passes the parser; a non-operator gets 503 `schedule_operator_authority_required`, and a reused request ID gets 409 `schedule_request_conflict`, instead of 400. On a case-insensitive file system (macOS) `utc` and `asia/seoul` also load, so their first code differs by platform.
- Reproductions (verbatim):
  - L3 `scratch-L3/test_l3_probe.py` (`test_probe_a_non_member_zone_non_operator`, `test_probe_b_non_member_zone_reused_request_id`; managed run `review-20261220050641-62907`):
    ```
    PROBE-A non-operator DC1 timezone Factory -> (503, 'configuration_required', 'schedule_operator_authority_required')
    PROBE-A non-operator DC1 timezone Mars/Base -> (400, 'invalid_request', 'invalid_keyword_schedule_timezone')
    PROBE-B first DC1 -> {'status': 'saved', 'version': 1, 'mode': 'offline', ...}
    PROBE-B same id, timezone Factory -> (409, 'conflict', 'schedule_request_conflict')
    PROBE-B new id, timezone Factory -> (400, 'invalid_request', 'invalid_keyword_schedule_timezone')
    ```
  - L4 `scratch-L4/probe_tz_order.py` (macOS host):
    ```
    'Factory'      member=False parser accepts -> owner decides (authority, saved request first)
    'asia/seoul'   member=False parser accepts -> owner decides (authority, saved request first)
    'utc'          member=False parser accepts -> owner decides (authority, saved request first)
    'Mars/Base'    member=False parser refuses: {'reason': 'invalid_keyword_schedule_timezone'}
    ```
  - L4 `scratch-L4/probe_tz_owner_order.py` (default reviewer without the operator role; `db=None`):
    ```
    'Factory'     -> HTTP 503 reason schedule_operator_authority_required
    'utc'         -> HTTP 503 reason schedule_operator_authority_required
    'asia/seoul'  -> HTTP 503 reason schedule_operator_authority_required
    'Mars/Base'   -> HTTP 400 reason invalid_keyword_schedule_timezone (parser)
    ```
    (The Linux result for `utc` / `asia/seoul` was inferred, not run.)
- Real or synthetic: real (a `curl` caller of the documented DC1 route; the client select offers only members).
- All instances: every `zoneinfo.available_timezones()` member outside the 597 (`Factory`, `localtime`, `posixrules`, `posix/*`, `right/*`), and every case variant the host `ZoneInfo` loads; both the non-operator order and the reused-request-ID order. E103 tests only the operator case.

---

## C5 — docs/tasks.md (and docs/user-guide.md) still describe the retired schedule views and live selection by save

- Lens: L3 (S16-R3-L3-3). (L4 considered `docs/tasks.md:394` and did not report it because it "can be read as the D1 screen".)
- Tag: doc-drift (stale prose).
- Proposed severity: MINOR.
- PRE-EXISTING: no. The lines are unchanged since b1220cd7, but they were accurate there (the HTTP schedule views and the execution-mode select with save existed at the baseline); the change made them stale.
- file:line: `docs/tasks.md:394`, `docs/tasks.md:398`; weaker: `docs/user-guide.md:730`.
- Expected: S16-Q1, AC4, AC13 (the save never changes the mode; a separate DC2 command with confirmation activates live; `schedule_views.py` is removed). Sibling lines `docs/tasks.md:396` and `:603` already describe the D1 screen and DC2.
- Actual: :394 "The HTTP schedule views and task views render them together with independent hard limits …"; :398 "The operator must explicitly select live execution and save its exact route authority, as a later section describes." `docs/user-guide.md:730`: "schedule configuration is protected by `expected_version` and has no `request_id` parameter" — true for the Python `configure` example, but the same section (line 710) sends the D1 save, and DC1 has a `request_id` with exact-replay `duplicate`.
- Reproduction (verbatim): `grep -n "HTTP schedule views\|must explicitly select live execution" docs/tasks.md`:
  ```
  394:The HTTP schedule views and task views render them together with independent hard limits ...
  398:GET never admits or executes. The default is visibly offline. The operator must explicitly select live execution and save its exact route authority, as a later section describes. ...
  ```
- Real or synthetic: real (checked-in docs). Not in the E34/E37 lists, so `tests/test_discovery_docs.py` does not check them.
- All instances: `docs/tasks.md:394`, `docs/tasks.md:398`, `docs/user-guide.md:730` (weaker).

---

## C6 — The D1 display schema of a route authority silently drops `supplementation_policy`

- Lens: L4 (S16-R3-L4-1).
- Tag: registry-drift (owner shape vs client display schema), parity drift against AC13 P23.
- Proposed severity: MINOR (hunter: MAJOR arguable, because P23 gates the retirement and the hidden key is an authority pin).
- PRE-EXISTING: no. `catalogs.mjs` exists at b1220cd7, but `ROUTE_AUTHORITY` / `DISCOVERY_DISPLAY` do not (0 matches); the retired page at b1220cd7 showed the whole configuration as JSON (`schedule_views.py:47`, `json.dumps(configuration, ...)`).
- file:line: `src/smi_review/static/client/catalogs.mjs` (`ROUTE_AUTHORITY` record above `DISCOVERY_DISPLAY`: keys `route, route_version, manifest_hash, manifest_path, limits, capability, selection_policy, discovery_context`); `createDisplay` `case 'record'` shows only schema keys; producer `src/smi_tasks/contracts.py:33-53` (`discovery_configuration`, `discovery_authority` add `supplementation_policy` / `discovery_policy`); consumers `discovery.mjs` `renderDetail` (DR2) and DR1 `current.route_authority`.
- Expected: contract AC13 parity map P23 ("DR2 detail with each document and authority value as a labelled field"); E41 (visited leaves equal schema leaves); `docs/data-model.md:1581` (`supplementation_policy` is "part of the execution digest and of the recorded schedule route authority").
- Actual: a live authority with `supplementation_policy` shows with no trace of that key; no unknown or unreadable marker.
- Reproductions (verbatim):
  - `scratch-L4/probe_authority_keys.py` (live manifest `scratch-L4/live-manifest.json`, `OfflineRoute(..., supplementation=SupplementationPolicy())`):
    ```
    ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version', 'supplementation_policy']
    brightdata-tiktok-keyword {'version': 'missing-nickname-v1', 'field': 'nickname', 'route': 'brightdata-tiktok-profile', ...}
    ```
  - `node scratch-L4/probe_authority.mjs`:
    ```
    schema keys: route,route_version,manifest_hash,manifest_path,limits,capability,selection_policy,discovery_context
    text: Route: Live TikTok keyword search; Route version: v1; ... Input identity: (Response SHA-256: None; Provider: brightdata; Format version: f)
    mentions supplementation/nickname: false
    ```
- Real or synthetic: real for `supplementation_policy` (documented `[offline.supplementation]` in pilot.toml, `docs/development.md:342,345`, then DC2 `live`); synthetic for `discovery_policy` (`settings.py:339` never sets it).
- All instances: (a) `supplementation_policy` (real), (b) `discovery_policy` (synthetic); both in DR2 detail and DR1 `current`. The parity fixture `tests/fixtures/s16/legacy-schedules-live.html` has no supplementation.

---

## C7 — `scheduled_live_authority` docstring and contract E42 claim "the next tick admits it", but the tick can still refuse every occurrence

- Lens: L4 (S16-R3-L4-3).
- Tag: doc-drift (docstring and contract row E42 vs code).
- Proposed severity: MINOR (the screen text `discovery.authority.current` is accurate).
- PRE-EXISTING: no. `scheduled_live_authority` does not exist in `src/smi_tasks/store.py` at b1220cd7.
- file:line: `src/smi_tasks/store.py:228-239` (docstring at `:229`: "None when the next tick admits it, else its refusal code"; runs only `_scheduled_route`); refusal in `submit_scheduled` at `store.py:291` (`source_policy_disallows_discovery`).
- Expected: contract E42 ("DR1 `live_authority` and the result of `submit_scheduled` at the next tick: equal on each version and day"). The contract definition "Live authority state" ("equals the authority that `submit_scheduled` builds now") is narrower and matches the code.
- Actual: with a live manifest whose policy has `can_process: false`, DR1 shows `{state: current, reason: null}`, while each later tick refuses each occurrence with `source_policy_disallows_discovery`.
- Reproduction (verbatim): `scratch-L4/probe_live_authority.py scratch-L4/live-manifest-noprocess.json`:
  ```
  scheduled_live_authority -> None
  submit_scheduled policy gate passes -> False
  ```
- Real or synthetic: real (the live manifest is an operator file; `snapshot()` accepts `can_process: false`; DC2 `live` records it).
- All instances: the docstring `store.py:229`; contract row E42.

---

## C8 — The client hard-codes the keyword limit 10 instead of reading DR1 `keyword_limit`

- Lens: L4 (S16-R3-L4-4).
- Tag: registry-drift (copied literal).
- Proposed severity: MINOR (no behaviour difference while `KEYWORD_LIMIT == 10`).
- PRE-EXISTING: no (both files are new in the range).
- file:line: `src/smi_review/static/client/schedule-form.mjs:307` (`next.edited.keywords.length < 10`); `src/smi_review/static/client/discovery.mjs:314` (`if (keywords.length < 10)` shows the add control); DR1 `keyword_limit` used only for the note at `discovery.mjs:437`.
- Expected: contract definitions, "Keyword limit: `KEYWORD_LIMIT = 10`, one constant of the schedule owner, read by `_validate`, the parser and (through DR1) the client".
- Actual: the add control and the reducer use the literal 10.
- Reproduction (verbatim):
  ```
  $ git grep -n "keyword_limit\|< 10" -- src/smi_review/static/client/discovery.mjs src/smi_review/static/client/schedule-form.mjs
  src/smi_review/static/client/discovery.mjs:314:    if (keywords.length < 10) nodes.push(p.button(... 'addKeyword' ...
  src/smi_review/static/client/discovery.mjs:437:    ... limit = at(D.schedule, schedule, 'keyword_limit');
  src/smi_review/static/client/schedule-form.mjs:307:      if (Array.isArray(next.edited.keywords) && next.edited.keywords.length < 10) {
  ```
- Real or synthetic: synthetic (a difference shows only if the owner constant changes).
- All instances: the two literals above.

---

## C9 — Contract row E24 calls nesting depth 5,000 a "control" that reads, but the code and the tests read it as unreadable

- Lens: L4 (S16-R3-L4-5).
- Tag: doc-drift (contract text, edited in round 2 commit 6cb903ba).
- Proposed severity: MINOR.
- PRE-EXISTING: no (`stored.py` and the depth bound `MAX_DEPTH` are new in the range; the row was rewritten in round 2).
- file:line: `.scratch/pilot-roadmap/contracts/S16-contract.md` row E24 ("`document` nesting depth 10,000 (control 5,000; ...)" and "the controls read"); `src/smi_tasks/schedules/stored.py:18` (`MAX_DEPTH = 32`); `tests/test_discovery_damage.py:67` (`nested(5_000)` is a damage case: "deeper than the read bound"); the real control is `nested(MAX_DEPTH - 1)` at `tests/test_discovery_damage.py:154`.
- Expected: `docs/local-review.md:404` ("a value nested deeper than 32 levels … read as `{state: "unreadable", …}`"), consistent with the code.
- Actual: the contract row says depth 5,000 is a control that reads normally; the code reads it as unreadable, the same as depth 10,000.
- Reproduction (verbatim): `scratch-L4/probe_e24_control.py` (`document_view(bounded_loads(stored))`):
  ```
  MAX_DEPTH=32 depth=5000: daily_allowance -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} | lookback_days -> 7
  MAX_DEPTH=32 depth=10000: daily_allowance -> {'state': 'unreadable', 'code': 'schedule_value_unreadable'} | lookback_days -> 7
  ```
- Real or synthetic: real (contract text in the tree; a later independent test written from E24 would expect depth 5,000 to read).
- All instances: only E24.

---

## Verify items with verdict FIXED (not candidates)

- S16-R2-C1: FIXED on 3.12.12, 3.13.9 and 3.14.9 (verify-r2.md). The two plain loads (`require_occurrence`, `ScheduledPostAllowance.admit`) remain decoder-dependent but are the exemptions the C1 instruction keeps and are outside DR1, DR2, DC1–DC3 and the tick.
- S16-R2-C2: FIXED (verify-r2.md; 24/24 probe cases, R9 and E108 hold, the checker catches the extra mutants).
