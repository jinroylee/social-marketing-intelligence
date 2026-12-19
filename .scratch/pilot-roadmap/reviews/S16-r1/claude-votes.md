# S16 review round 1 — Claude votes (C1 to C7)

Fourteen votes by fresh, independent voters (two for each candidate). C1 claude-1, C1 claude-2 and C2 claude-1 come from the earlier lead session (copied from inputs/prior/). The other 11 come from this continuation.

---

## vote-C1-claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC11 R1 requires a loaded response below last_read_seq to change nothing; R6 forbids older DR1 replacement; R9 forbids keepMine sending after allowed loses configure_schedule. These are explicit acceptance requirements (REVIEW.md BLOCKER).
- At schedule-form.mjs:239 and :251, resolveRead ignores apply's rejection. loadCurrent overwrites edited/base from the rejected response; keepMine uses that response's permissions/head and sends DC1 despite current allowed lacking configure_schedule.
- Real path: discovery.mjs:158-163 dispatches recovery DR1 responses even when adopt rejects them; the independent freshness DR1 at :642-657 can start later and finish first. Two other-tab settings saves/activation can produce the valid v2 offline and v4 live snapshots used below. No damaged state or invented caller is needed.
- Own probe builds every state through exported initialForm/reduceForm events: dirty v1, command conflict (or uncertainty), recovery seq1, freshness seq2 applied as v4 live, then older v2 offline response. It also confirms reload clears its conflict (:265-266) and checkSaved clears uncertainty (:223-227) before the stale apply rejection.
- This is new evidence beyond decided E90: an unapplied older recovery response follows the newer blocking read; the decided sequence concerns applied blocking/permissive reads.
- Pinned HEAD b3e11fbc has no diff from review code head 7b91a852 for either relevant client module; both modules are added in the review range.
- Command: node OUT/V-C1-1-response-order.mjs (exit 0; OUT/V-C1-1-response-order.log). Literal output:
```json
{"choice":"loadCurrent","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":{"kind":"save","current_version":2,"read":"pending"},"uncertain":null},"after":{"stored":4,"base":2,"edited":61,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
{"choice":"keepMine","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":{"kind":"save","current_version":2,"read":"pending"},"uncertain":null},"after":{"stored":4,"base":2,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[{"kind":"command","command":"save","requestId":"22222222-2222-4222-8222-222222222222","body":{"request_id":"22222222-2222-4222-8222-222222222222","expected_head":2,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":57,"keywords":[]}}}]}
{"choice":"reload","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":{"kind":"activate","current_version":2,"read":"pending"},"uncertain":null},"after":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
{"choice":"checkSaved","recoverySeq":1,"freshnessSeq":2,"before":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":"save"},"after":{"stored":4,"base":1,"edited":57,"seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
```

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}

---

## vote-C1-claude-2

# C1 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC11 R1 requires a `loaded` event below `last_read_seq` to change nothing; R6 forbids an older DR1 response replacing a newer one. R9 forbids save/keep-mine commands after the applied allowed actions lose `configure_schedule`.
- Independently reproduced at pinned HEAD `b3e11fbcb33f47eb1c1da55674abcfbdb09ac77d`; the affected reducer/caller files are identical to review code head `7b91a8525e000b1b5d15b267eb20f26ebcfd82fa`.
- `schedule-form.mjs:239` and `:251` ignore the false result of `apply`. The load-current branch overwrites editor/base from the rejected read; keep-mine uses its old permissions/head and sends DC1.
- Real user event order: edit/save/conflict, request recovery DR1 sequence 1, independently start freshness DR1 sequence 2, receive newer live version 4 first, then receive the recovery's offline version 2. `discovery.mjs:158–166` starts recovery directly; `:635–654` independently starts and dispatches freshness reads. No fabricated damaged state is needed.
- This is new evidence beyond decided E90: its fix covers applied blocking/permissive reads, whereas this response is rejected as stale by `apply`.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/V-C1-2-recovery.mjs` (exit 0). Literal output for the two decisive branches:
```json
{"purpose":"loadCurrent","recoverySeq":1,"timerSeq":2,"before":{"stored":4,"base":1,"allowance":55,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":"save","uncertain":null},"after":{"stored":4,"base":2,"allowance":60,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[]}
{"purpose":"keepMine","recoverySeq":1,"timerSeq":2,"before":{"stored":4,"base":1,"allowance":55,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":"save","uncertain":null},"after":{"stored":4,"base":2,"allowance":55,"last_read_seq":2,"allowed":["change_activation","tick_schedule"],"conflict":null,"uncertain":null},"effects":[{"kind":"command","command":"save","requestId":"22222222-2222-4222-8222-222222222222","body":{"request_id":"22222222-2222-4222-8222-222222222222","expected_head":2,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":55,"keywords":[]}}}]}
```
- The same probe also confirms stale reload clears its conflict and stale check-saved clears uncertainty; full literal output is in `V-C1-2-recovery.log`. The load-current/keep-mine failures independently establish this vote.
- Severity follows REVIEW.md: the real-input behavior violates acceptance criterion AC11. The server may refuse the obsolete DC1, but the client has already replaced the editor/base or issued a forbidden command.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}

---

## vote-C2-claude-1

Vote: REAL
Severity: BLOCKER
Own reproduction: true

Evidence:
- Contract AC14 explicitly requires DC1, DC2 live and DC3 on unreadable current state to return 409 `schedule_state_unreadable` and write no row; its document definition includes documents above 262,144 bytes. E12 explicitly permits this state through retained `configure`.
- Independent probe creates a 358,097-byte owner-valid document using four keywords with 30 distinct 499-code-point subjects each. It saves through `configure`, with no SQL tampering. This is real input through the documented owner interface, not synthetic-only input.
- At `src/smi_tasks/schedules/__init__.py:143`, `document_readable` calls only `_validate`; unlike `document_view`, it omits the document-byte bound. Both `_command` (:313) and `tick` (:473) therefore admit the unreadable document.
- Ran `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/V-C2-1-probe.py` after the lead's exclusive DB grant. Exit 0; run `review-20261219214637-50140`. Literal output is retained in `V-C2-1-output.log`.
```json
{"encoded_bytes": 358097, "command_readable": true}
{"action": "save", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "save", "status": 200, "result": {"status": "saved", "version": 2, "mode": "offline", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}, "error": null, "configuration_count": 2, "occurrence_count": 0}
{"action": "activation", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "activation", "status": 200, "result": {"status": "activated", "version": 2, "mode": "live", "created_occurrence_ids": null, "missed_days_not_replayed": null, "no_occurrence_reason": null}, "error": null, "configuration_count": 2, "occurrence_count": 0}
{"action": "dc3", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "dc3", "status": 200, "result": {"status": "acknowledged", "version": 1, "mode": "offline", "created_occurrence_ids": ["85e07e41-ca6c-4a36-8b3f-165548d411af", "f911edcf-a4ec-4c49-aa52-1b7434ac38e9", "1ccb742f-fa03-4c23-b478-5bdd52e3d7be", "93e8ea93-b9de-4403-83fa-46f2316fc0fd"], "missed_days_not_replayed": 0, "no_occurrence_reason": null}, "error": null, "configuration_count": 1, "occurrence_count": 4}
{"action": "runtime", "read_status": 200, "current_document": {"state": "unreadable", "code": "schedule_value_unreadable"}}
{"action": "runtime", "created": 4}
```
- AC14 demonstrably fails on admitted owner input, meeting REVIEW.md's BLOCKER definition. My probe independently covers DC1, DC2 live, DC3 and runtime tick; DC2 offline shares the omitted current-document check. This is new byte-bound evidence beyond the decided malformed-field/deep-nesting corrections.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}

---

## vote-C2-claude-2

# Vote C2 — claude-2

Vote: REAL
Severity: BLOCKER (AC14 fails on real input; REVIEW.md: "an acceptance criterion fails")

Evidence (own probe at b3e11fbc, owner calls only, no HTTP, no provider):
`PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- python -B OUT/V2-C2-claude-2-probe.py`
(managed run review-20261219215310-61526, exit 0; log OUT/V2-C2-claude-2-output.log). Each case: fresh stack, owner `configure` (unchanged, E12 producer) of 10 keywords x 30 subjects of 500 code points with U+0001, then one command:
```
dc1 bytes 928846 view {'state': 'unreadable', 'code': 'schedule_value_unreadable'} document_readable True
DC1 save_settings OK {'status': 'saved', 'version': 2}
dc2off ... DC2 offline ERR schedule_activation_unchanged
dc3 ...    DC3 tick(readable_mode) OK {'created_occurrences': 10}
runtime ...runtime tick OK {'created_occurrences': 10}
```
Requirement: contract AC14 lists "the whole document above the document bound" as a damaged value that reads unreadable, and
"DC1, DC2 `live` and DC3 on a schedule whose current state is unreadable are 409 `schedule_state_unreadable` and write no row."
AC4 order (contract line 74): `schedule_state_unreadable` (current ... document ... unreadable) comes before the command rules, so
DC2 offline should also give `schedule_state_unreadable`, not `schedule_activation_unchanged`. Constraint S16-Q4: "a larger stored
document reads as 'unreadable'". E12 makes this input real (owner `configure`, pre-S16 stored rows).
Cause: `document_view` (src/smi_tasks/schedules/__init__.py:135) applies DOCUMENT_BYTES, but `document_readable` (:143), used by
`_command` (:314) and `tick` (:473), only calls `_validate`, which has no byte bound. Not in the decided list.
Note: contract line 78 words the runtime `tick` refusal as "fails `_validate`", so the runtime-tick instance alone is arguable;
DC1 (row written) and DC3 (10 occurrences written) violate AC14 directly.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}

---

## vote-C3-claude-1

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

---

## vote-C3-claude-2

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

---

## vote-C4-claude-1

# Vote C4 (voter claude-1)

Vote: REAL
Severity: MINOR (it reproduces only with an SQL tamper: `keyword_schedules.current_version` has no foreign key to `keyword_schedule_configurations` in `src/smi_tasks/schedules/schema.sql:5`, and no documented caller writes a dangling pointer)

Evidence: I wrote my own probe at pinned HEAD b3e11fbc. It is `V2-C4-claude-1-probe.py`, and I ran it through `dbtest_lock.sh --managed review -- uv run --locked python -B ... pytest -p no:cacheprovider`. The probe saves v1 through the public `owner.configure`, then runs `UPDATE keyword_schedules SET current_version=7`. Literal output from `V2-C4-claude-1-probe.log`:
```
DR1 200 {"version": 7, "mode": "offline"} current.version= 1
DC3 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
DC1 409 {"code": "conflict", "phase": "command", "retry_kind": "operator-reconciliation", "next_action": "reconcile", "reason": "schedule_state_unreadable"}
RUNTIME_TICK TypeError 'NoneType' object is not subscriptable
```
Requirement:
- Contract AC4: "DC3: mode `unreadable` or an unreadable current state is 409 `schedule_state_unreadable`".
- AC14: "DC1, DC2 `live` and DC3 on a schedule whose current state is unreadable are 409 `schedule_state_unreadable` and write no row".
- The AC4 command order counts a "current version ... unreadable" as `schedule_state_unreadable`.

What the code does:
- `_command` (DC1/DC2) treats `current is None` as damaged (line ~313), so DC1 correctly gives 409.
- `tick()` reads `configuration['document']` at line 468 right after `fetchone()` with no None guard. So DC3 gives 503 `unavailable`, which tells the caller to retry an uncertain result, not 409 with the named reason.
- The runtime caller gets a raw `TypeError` and not the owner refusal code that AC4 adds to `OWNER_REFUSAL_CODES`.

The two paths that share this state are inconsistent, and DR1 reports `version` 7 while `current.version` is 1.

Pre-existing: partly. The baseline `tick` also dereferenced without a guard (baseline line 200). But the DC3 route and its 409 contract are new in S16, so the 503 on DC3 is a new contract deviation.

The decided list has no matching point.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## vote-C4-claude-2

# Vote C4 — claude-2

Vote: REAL
Severity: MINOR (reachable only by SQL tamper of `keyword_schedules.current_version`; synthetic input caps it at MINOR)

Evidence (own reproduction at pinned HEAD b3e11fbc, managed run review-20261219215416-63906, exit 0;
probe `V2-C4-claude-2-probe.py`, log `V2-C4-claude-2-output.log`): public `configure` v1, then SQL
`UPDATE keyword_schedules SET current_version=77`, then DR1, DC3, runtime `owner.tick(WORKER)`, DC1 head 77:
```
{"probe": "DR1", "http_status": 200, "version": 77, "current_version": 1}
{"probe": "DC3", "http_status": 503, "error": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
{"probe": "runtime_tick", "error": "TypeError", "message": "'NoneType' object is not subscriptable"}
{"probe": "DC1_head77", "http_status": 409, "error": {"code": "conflict", ..., "reason": "schedule_state_unreadable"}}
```
Cause: `src/smi_tasks/schedules/__init__.py:468` `document = marked_loads(configuration['document'])` with no
`configuration is None` guard; `_command` (DC1/DC2) does treat `current is None` as damaged (line ~312), so the
owner's own paths disagree.
Requirement: contract AC4 order lists `schedule_state_unreadable` for "current version, document, accounting
timezone or `last_tick_at` unreadable"; DC3 "an unreadable current state is 409 `schedule_state_unreadable`";
E98 says the owner tick refuses with `schedule_state_unreadable` "(never `ValueError` or 503)". DC3 here gives
503 with an uncertain-result retry, and the runtime tick raises a non-owner exception (not in OWNER_REFUSAL_CODES).
PRE-EXISTING: baseline b1220cd7 line 195-200 also dereferences `configuration['document']` unguarded; the
D1 DC3 503 surface is new in S16. No decided point covers a dangling current_version.
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## vote-C5-claude-1

# Vote C5 — voter claude-1

Vote: REAL
Severity: MINOR (documentation drift; the code follows the contract, the docs overclaim)

Evidence (pinned HEAD b3e11fbc):
- Contract "Request identity": "DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored." AC4: DC3 "returns `acknowledged`".
- docs/local-review.md:420 (new in range): DC3 receipt status "`acknowledged` or `duplicate`"; :422 (new, unscoped): "An exact replay of a request ID returns `duplicate` with the saved version. The same request ID with another body is a request conflict."
- src/smi_review/schedule_reads.py:301-306 `tick` ignores `command['request_id']` and always emits `receipt('acknowledged', ...)`.
- Own probe V2-C5-claude-1-probe.py (ReviewApp + public DC1, then DC3 three times with one identical body):
  `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -c pyproject.toml --rootdir . --basetemp=$OUT/V2-C5-claude-1-pytest -q -s $OUT/V2-C5-claude-1-probe.py`
  run review-20261219215323-62122, literal output:
  DC1 200
  DC3 first 200 acknowledged 1 1 None
  DC3 replay 200 acknowledged 1 0 already_created_today
  DC3 replay2 200 acknowledged 1 0 already_created_today
  1 passed
- So DC3 never returns `duplicate`, and a changed DC3 body under the same request ID can never be a request conflict (ID not stored). Both doc statements are wrong for DC3. Ordinary retry input, reachable; impact limited to docs (AC16/C4 docs-agree-with-implementation), no behavior or data harm, hence MINOR. Not pre-existing: baseline lacks the D1 table. Not covered by S16-decided.md.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## vote-C5-claude-2

# Vote C5 — claude-2

Vote: REAL
Severity: MINOR (doc-drift; code conforms to the contract, the installed operator doc overclaims)

Evidence:
- Contract, Definitions "Request identity": "DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored." Contract AC4 DC3: "Else it returns `acknowledged` ..."
- New in review range (absent at baseline b1220cd7): `docs/local-review.md:420` DC3 row "`acknowledged` or `duplicate`"; `:422` unscoped "An exact replay of a request ID returns `duplicate` with the saved version. The same request ID with another body is a request conflict."
- Code at b3e11fbc `src/smi_review/schedule_reads.py:301-306`: `tick` never passes `request_id` to the owner and always builds `receipt('acknowledged', ...)`.
- Own probe (`V2-C5-claude-2-probe.py`, real API router, real PostgreSQL via managed wrapper, run review-20261219215403-63370):
  PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -c pyproject.toml --basetemp=OUT/V2-C5-claude-2-pytest -q -s OUT/V2-C5-claude-2-probe.py
  V2-C5 DC3 first: http=200 status=acknowledged version=1 created=1 reason=None
  V2-C5 DC3 replay: http=200 status=acknowledged version=1 created=0 reason=already_created_today
  V2-C5 DC1 control: first=saved replay=duplicate
  1 passed
- So DC3 never emits `duplicate`, and the same DC3 request_id with another body cannot be a request conflict (nothing is stored). The doc row and the unscoped replay sentence disagree with both code and contract (AC16 docs-agree-with-implementation). Reachable by an ordinary client retry; no damaged input. Impact is limited to documentation (no data or safety effect), so MINOR.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## vote-C6-claude-1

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

---

## vote-C6-claude-2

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

---

## vote-C7-claude-1

# Vote C7 (claude-1)

Vote: REAL
Severity: MINOR

Evidence (own reproduction at pinned HEAD b3e11fbc, managed run review-20261219215521-66728, source_sha b3e11fbcb33f...):
- Doc: `src/smi_runtime/AGENTS.md:15` (and its `CLAUDE.md` symlink): "`RuntimeStore.health` ... adds `instance_count` (every instance of the workspace) beside the newest 20 instances."
- Contract AC2 (S16-contract.md:65): "`instance_count` (new owner read `RuntimeStore.instance_count()` ...) ... The keys of `RuntimeStore.health` do not change."
- Contract Risk flags (S16-contract.md:359): "exact `health` keys and empty value: the keys stay; the counts are a separate read".
- Code: `src/smi_runtime/store.py:134-158` returns only `instances`, `maintenance`, `next_due`; `instance_count()` is a separate method at 160-165; `src/smi_review/schedule_reads.py:283-287` (DR3) joins the two reads.
- Probe `V2-C7-claude-1-probe.py` (stub connection on the E44 no-runtime-tables path; no DB writes), run via
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B V2-C7-claude-1-probe.py`:
```
health keys: ['instances', 'maintenance', 'next_due']
instance_count(): 0
KeyError: 'instance_count'
```
Assessment: the owner-interface instruction misattributes the count to `health`, contradicting the contract's explicit "keys do not change" rule; an agent following it would read a key that does not exist. The AC16 phrase-table check (substring `instance_count`) still passes, so this is wording drift with no runtime impact: MINOR.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## vote-C7-claude-2

# Vote C7 — voter claude-2

Vote: REAL
Severity: MINOR (doc-drift in an owner AGENTS.md; no runtime behaviour wrong; DR3 and docs/local-review.md:402 are correct)

Evidence:
- Claim, `src/smi_runtime/AGENTS.md:15` (and its `CLAUDE.md` symlink) at b3e11fbc: "`RuntimeStore.health` ... and adds `instance_count` (every instance of the workspace) beside the newest 20 instances."
- Contract AC2: "`instance_count` (new owner read `RuntimeStore.instance_count()`, all instances of the workspace) ... The keys of `RuntimeStore.health` do not change." Interfaces: "`RuntimeStore.health` reads damaged stored values ... (keys unchanged)".
- Code: `src/smi_runtime/store.py:158` returns only `instances`, `maintenance`, `next_due`; `instance_count()` is a separate method (160-165); the join is in `src/smi_review/schedule_reads.py:284-286`.
- AC16 only requires the substring `instance_count` in that AGENTS.md, so the phrase test passes while the sentence names the wrong public read.
- Own probe (`V2-C7-claude-2-probe.py`, no-runtime-tables path of AC2/E44, run with the managed wrapper, run review-20261219215619-67621):
  cmd: dbtest_lock.sh --managed review -- uv run --locked python -B OUT/V2-C7-claude-2-probe.py
  health keys: ['instances', 'maintenance', 'next_due']
  instance_count(): 0
  'instance_count' in health: False
  'instance_count' in health source: False
- Baseline b1220cd7 had no such sentence (the S16 paragraph is new), so it is not PRE-EXISTING. The decided list does not cover it.
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
