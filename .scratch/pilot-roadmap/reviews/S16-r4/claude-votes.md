# S16 round 4 — Claude votes (C1 to C5)

Two fresh, blind voters per candidate (claude-1, claude-2). The C4 votes come from the earlier lead session (inputs/prior/), copied unchanged. C1, C2, C3 and C5 were voted in this continuation (S16-r4-cont). Each voter had only its own candidate text and the neutral inputs, and each ran its own reproduction.

## C1 — claude-1 (vote-C1-claude-1.md)

# C1 — REAL, MINOR

own_repro: true

Requirement (S16-contract.md:112, AC11 "Field round trip"): "each keyword row shows `key`, `query` and `subject_ids` ... A field keeps its stored value until the user edits that field." The contract handles a stored U+000A in a subject (row note `discovery.form.subjectLineBreak`), but gives no such handling for `query`. It does not settle `query` line breaks as a product decision. Not in S16-decided.md or S16-known-issues.md (S16-R2-C4 covers only the subject line-break note).

Reachability: the owner rule `keyword_valid` (src/smi_tasks/schedules/__init__.py:88) accepts any `query` where `query.strip()` is nonblank and the length is at most 500. CR and LF are allowed, so DC1, the owner `configure` and any non-form client can store them. I did not rerun the DB producer myself. The read body I rendered is the hunter's real DC1→DR1 output (`native-real-read.json`), which I copied as data only.

Code: discovery.mjs:299-302 builds every `query` control as `<input type=text>` and assigns `input.value = value`. The HTML value sanitization of a text input removes CR and LF.

My own probe is voter-C1-claude-1/probe.html. It is a headless Chrome page that imports the real discovery.mjs and i18n.mjs, renders the read, and then types into row 3:
```
chrome --headless ... --dump-dom file://.../voter-C1-claude-1/probe.html | grep -o '<pre id="out">[^<]*'
{"tags":["INPUT:text","INPUT:text","INPUT:text"],"stored":["aster\nreview","aster\rreview","aster\r\nreview"],
 "shown":["asterreview","asterreview","asterreview"],"reducer":["aster\nreview","aster\rreview","aster\r\nreview"],
 "afterEditRow3":"asterreviewX","row1Untouched":"aster\nreview"}
```

Results:
- The control shows a value that differs from the stored query.
- An untouched row keeps the stored value in the reducer, so the pristine round trip holds.
- Any edit to that field silently drops the separator, and the occurrence scope changes with no notice.

Severity is MINOR because the input is rare, though a real producer can create it. Only a display mismatch and an edit that drops a character occur. A pristine form does not rewrite the document.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C1 — claude-2 (vote-C1-claude-2.md)

# C1 — REAL, MINOR
own_repro: true

Requirement: contract AC11 "Field round trip" (gap 14): "each keyword row shows `key`, `query` and `subject_ids` ... A field keeps its stored value until the user edits that field." The contract gives stored line breaks in subjects explicit handling (row note `discovery.form.subjectLineBreak`), so stored line breaks are meant to be shown faithfully. The owner rule `keyword_valid` (src/smi_tasks/schedules/__init__.py:89) accepts any query with `query.strip()` nonblank and len <= 500, so LF/CR are valid. Real producers: DC1, the Python owner `configure`, and documents saved at baseline through the JSON textarea. The new client form cannot produce such a query itself, so the input is rare but real.
Code: discovery.mjs:299-302 builds every `query` as `<input>` (type text) and assigns `input.value = value`. HTML value sanitization for text inputs removes LF and CR. No line-break note exists for `query`.

Own probe: my own page imports the real discovery.mjs and i18n.mjs and renders a DR1 body whose first query I changed to "voter\nprobe two" (the body shape is from the hunter's real DR1 read). It runs in headless Chrome, then appends "!" to the first query and dispatches `input`.
Command: Chrome --headless --allow-file-access-from-files --virtual-time-budget=1500 --dump-dom file://.../voter-C1-claude-2/probe.html
Literal output (voter-C1-claude-2/result.txt):
{"tag":"INPUT","type":"text","stored":["voter\nprobe two","aster\rreview","aster\r\nreview"],"shown":["voterprobe two","asterreview","asterreview"],"retainedBeforeEdit":["voter\nprobe two","aster\rreview","aster\r\nreview"],"lineBreakNotes":0,"afterAppend":"voterprobe two!"}

Assessment: an untouched form keeps the stored query, because the reducer retains it, so a save with no edit is not damaged. But the control shows a different query than the stored one: three distinct stored queries all appear as "asterreview", and no note marks this. Any edit of that field silently removes the line break, which the operator did not see and did not change. This differs from the AC11 "shows ... query" requirement. I found no decided or known-issue entry for query line breaks; S16-R2-C4 covers only the subject note. Severity is MINOR (REVIEW.md: wrong result on a rare reachable input). No SQL tampering is needed, but only API, owner or legacy producers create the input.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 — claude-1 (vote-C2-claude-1.md)

# C2 — REAL, MINOR
own_repro: true

Requirement: contract "Accounting time zones" keeps a stored zone that is not in ACCOUNTING_TIMEZONES ("A DC1 whose timezone equals the stored accounting timezone is accepted also when the stored name is not a member"); E103/E109 second case: stored zone `Factory` saved through owner `configure`. AC11 field round trip: "A field keeps its stored value until the user edits that field." P13: `discovery.form.timezone` (a select of `accounting_timezones`).
Code: discovery.mjs:276-283 builds options only from `accounting_timezones` (597, `Factory` absent), then sets `input.value = 'Factory'`; select also disabled at version >= 1.

My probe: headless Chrome loads voter-C2-claude-1/probe.html, which mounts the real discovery.mjs with the DR1 body of a real owner-configured `Factory` schedule (copied from the hunter's producer output; producer path is the contract's own E103/E109 setup).
Command: Google Chrome --headless --allow-file-access-from-files --virtual-time-budget=2000 --dump-dom file://.../voter-C2-claude-1/probe.html
Output:
{"stored":"Factory","selectValue":"","selectedIndex":-1,"options":597,"disabled":true,"edited":"Factory","dirty":false,"factoryCountInPageText":5}

Conclusion: reducer state keeps `Factory` (edited = Factory, not dirty, so a DC1 save would still send `Factory` and E103 holds). Only the display is wrong: the settings field shows blank and disabled for a valid, contract-retained stored value. The name still shows elsewhere (allowance panel `allowance.accounting_timezone` = Factory), which limits impact. Severity MINOR: rare legacy state, display-only, no data loss and no wrong command. The literal P13 text ("a select of accounting_timezones") does not require a blank field for a retained value; the field round-trip intent points to showing the stored value (for example one extra option for the stored name).
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 — claude-2 (vote-C2-claude-2.md)

# C2 — REAL, MINOR
own_repro: true

Requirement: contract S16-G5 / E103 keep a stored non-member zone (`Factory`, "saved through the owner `configure`") and accept a DC1 equal to it; P13 maps the retired settings item "IANA accounting timezone" to `discovery.form.timezone` (a select of `accounting_timezones`); AC11 "A field keeps its stored value until the user edits that field". Baseline schedule_views.py used a text input that showed the stored zone.
Producer: real. `configure` keeps the `ZoneInfo` rule (`python3 -c "import zoneinfo;print(zoneinfo.ZoneInfo('Factory'))"` -> `Factory`), and E103/E109 use this exact state. `Factory` is not in DR1 `accounting_timezones` (check: `False`).
Code: discovery.mjs:276-283 builds options only from `accounting_timezones`, then sets `input.value = 'Factory'`.
My probe (own HTML page, headless Chrome, real `mountDiscovery`, DR1 body from the owner read; control = same body with Asia/Seoul):
  chrome --headless --dump-dom file://.../voter-C2-claude-2/probe.html?case=factory|seoul
  RESULT {"case":"factory","stored":"Factory","value":"","selectedIndex":-1,"disabled":true,"options":597,"storedNameInPageText":true}
  RESULT {"case":"seoul","stored":"Asia/Seoul","value":"Asia/Seoul","selectedIndex":311,"disabled":true,"options":597,"storedNameInPageText":true}
So the settings form shows a blank, disabled timezone field for the stored legacy zone, and shows a member correctly.
Why MINOR: the problem is display only. The reducer keeps `Factory` (the hunter reports an unchanged save), and the page still names the zone in the allowance panel:
  <span data-discovery-value="allowance.accounting_timezone">Factory</span>
The input is rare legacy state.
Side note, not part of this vote: in this Chrome build the times showed "(Factory)" and not UTC. That is an E109 question that is separate from C2.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C3 — claude-1 (vote-C3-claude-1.md)

# C3 — REAL, MINOR
own_repro: true

Requirement: contract AC14 "DR1, DR2 and DR3 answer 200 when a stored value that they decode is damaged: the damaged field reads as the D1 unreadable value and every other field reads normally."; constraint S16-Q7 "field-level unreadable value ... show all other fields normally"; catalog C3.7 "Cover every loader on the read path, including existing owner loaders that decode in the database driver ... Cover the stored values of the producers that the read reaches through an owner, not only the task row". DR1 (`src/smi_review/schedule_reads.py:214`) calls `ScheduledDiscovery.read`, whose `_occurrence` (`src/smi_tasks/schedules/__init__.py:440`) does a full `self.tasks.read(task_id, actor)` but DR1 projects only `task_id`, `status`, `outcome`. Not in S16-decided.md or S16-known-issues.md.

Own probe (voter-C3-claude-1/probe_c3.py: real fixture, save_settings + tick, real `/api/v1/schedules` route via `Api(app_for(...))`; one SQL change at a time, then restore), managed run review-20261220104522-35951, exit 0:
```
control {"status": 200, "kind": "read", "reason": null, "occ0_task": {"task_id": "3d0c9921-...", "status": "queued", "outcome": null}}
submitted_at=infinity {"status": 503, "kind": "error", "reason": null, "occ0_task": null}
restored {"status": 200, "kind": "read", "reason": null, "occ0_task": {"task_id": "3d0c9921-...", "status": "queued", "outcome": null}}
scope.schedule.accounting_day=9999-12-31 {"status": 503, "kind": "error", "reason": null, "occ0_task": null}
restored2 {"status": 200, "kind": "read", "reason": null, "occ0_task": {"task_id": "3d0c9921-...", "status": "queued", "outcome": null}}
```
A damaged, undisplayed linked-task field makes the whole DR1 a 503: settings, allowance and configuration history are lost too. That is not field-level handling.

Severity: the input is synthetic. `submitted_at` is written by the owner at submit time, and `scope.schedule.accounting_day` comes from the tick's current day. No documented producer writes `infinity` or year 9999, so only SQL tampering reaches it. REVIEW.md: synthetic only, so MINOR at most. PRE-EXISTING in part: at the baseline, `_occurrence` already called `tasks.read`. The DR1 route and its AC14 200 guarantee are new in this range.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C3 — claude-2 (vote-C3-claude-2.md)

# C3 — REAL, MINOR

own_repro: true

Evidence:
- Requirement: contract AC14 "DR1, DR2 and DR3 answer 200 when a stored value that they decode is damaged: the damaged field reads as the D1 unreadable value and every other field reads normally"; S16-Q7 (field-level unreadable); catalog C3.7 "Cover every loader on the read path, including existing owner loaders ... Cover the stored values of the producers that the read reaches through an owner, not only the task row". The AC14 enumeration does not list linked-task fields, but the general clause and C3.7 cover them; DR1 (new in this range: src/smi_review/schedule_reads.py absent at b1220cd7) shows only task_id/status/outcome yet `_occurrence` (schedules/__init__.py:440) calls the full `self.tasks.read`.
- Own probe: voter-C3-claude-2/probe.py (real fixture, save_settings + tick, real /schedules router via Api(app_for(...)), one SQL change at a time, restore), managed run review-20261220104514-35443, exit 0:
    baseline 200 read None occ_task={"task_id": "2cba3ae5-...", "status": "queued", "outcome": null}
      owner.read ok
    submitted_at=infinity 503 error None occ_task=null
      owner.read raises DataError timestamp too large (after year 10K): 'infinity'
    restored 200 read None occ_task={... "status": "queued", "outcome": null}
    scope.schedule.accounting_day=9999-12-31 503 error None occ_task=null
      owner.read raises OverflowError date value out of range
    restored2 200 read None occ_task={... "status": "queued", "outcome": null}
- So one damaged, undisplayed linked-task field turns the whole DR1 into 503, and settings, allowance and history are lost. This is the opposite of field-level handling. I did not rerun the attempt/history cases; I accept them as the same class (same full-row owner loaders).
- Severity: the input exists only after SQL tampering. `submitted_at` comes from the database clock and `accounting_day` from the tick clock, so no real command path makes infinity or year 9999. This is synthetic input, so MINOR at most (REVIEW.md). PRE-EXISTING applies only in part: the owner loaders are at baseline, but DR1 is a new read that reaches them.
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C4 — claude-1 (vote-C4-claude-1.md)

# C4 — REAL, MAJOR

own_repro: true
Binding: S16-contract.md AC11 R3 offers only checkSaved and exact resend while uncertain; S16-G4 agrees.
At discovery.mjs:222-230, save-conflict actions render independently of uncertain; schedule-form.mjs:383-393 also permits both events.
Independent mounted-client probe uses createApi, freshness, translator, documented DR1-shaped fixtures, normal DOM events and network loss after a simulated commit. No reducer state was injected.
Reachable sequence: edit cap 55; another tab saves cap 60; save conflicts; DR1 revalidates; activate/tick loses response. For deactivate, another tab activates before DR1 revalidation.
Both buttons remain enabled. loadCurrent discards cap 55 for 60 without resolving the uncertain command; keepMine reads and preserves uncertainty. No extra command is sent.
All six command/recovery combinations reproduce. This is real user/network input, not damaged stored state; no decided/known finding covers this composition.
Command: `node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/voter-C4-claude-1/probe.mjs` (exit 0).
Literal own output:
```text
{"kind":"activate","recovery":"loadCurrent","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":60,"uncertain":"activate","sends":2}
{"kind":"activate","recovery":"keepMine","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":55,"uncertain":"activate","sends":2}
{"kind":"deactivate","recovery":"loadCurrent","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":60,"uncertain":"deactivate","sends":2}
{"kind":"deactivate","recovery":"keepMine","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":55,"uncertain":"deactivate","sends":2}
{"kind":"tick","recovery":"loadCurrent","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":60,"uncertain":"tick","sends":2}
{"kind":"tick","recovery":"keepMine","extraOffers":["loadCurrent","keepMine"],"extraReads":1,"cap":55,"uncertain":"tick","sends":2}
```
No DB/full-suite run; source remained unchanged (`git status --short` empty).
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C4 — claude-2 (vote-C4-claude-2.md)

Vote: REAL
Severity: MAJOR
own_repro: true
Evidence:
- AC11 R3 explicitly offers only checkSaved and the exact resend while uncertain; S16-G4 confirms that recovery boundary.
- discovery.mjs:222 renders the retained conflict independently of uncertainty; schedule-form.mjs:383 and :389 start the two recovery reads without an uncertainty guard.
- I independently authored voter-C4-claude-2/probe.mjs, mounting the real API client, freshness controller and D1 module with repository owner-shaped fixtures.
- Reachable sequence: edit 50→55; another tab saves 60; save receives documented 409; DR1 revalidates; activate/tick loses its response. Deactivate first revalidates another tab's live activation.
- Both recovery controls remain enabled. Each adds one DR1 read; loadCurrent replaces the edit with 60 and clears the conflict while the later command remains uncertain.
- All six instances reproduce: activate/deactivate/tick × loadCurrent/keepMine. This composition is absent from the supplied known/decided list; it differs from prior exact-resend and edited-since-send findings.
- Command: node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/voter-C4-claude-2/probe.mjs
- Exit: 0. Literal own output:
```text
{"command":"activate","recovery":"loadCurrent","enabled":true,"extraGet":1,"extraPost":0,"cap":60,"unknown":"activate","conflict":null}
{"command":"activate","recovery":"keepMine","enabled":true,"extraGet":1,"extraPost":0,"cap":55,"unknown":"activate","conflict":"save"}
{"command":"deactivate","recovery":"loadCurrent","enabled":true,"extraGet":1,"extraPost":0,"cap":60,"unknown":"deactivate","conflict":null}
{"command":"deactivate","recovery":"keepMine","enabled":true,"extraGet":1,"extraPost":0,"cap":55,"unknown":"deactivate","conflict":"save"}
{"command":"tick","recovery":"loadCurrent","enabled":true,"extraGet":1,"extraPost":0,"cap":60,"unknown":"tick","conflict":null}
{"command":"tick","recovery":"keepMine","enabled":true,"extraGet":1,"extraPost":0,"cap":55,"unknown":"tick","conflict":"save"}
```
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C5 — claude-1 (vote-C5-claude-1.md)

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

## C5 — claude-2 (vote-C5-claude-2.md)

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

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
