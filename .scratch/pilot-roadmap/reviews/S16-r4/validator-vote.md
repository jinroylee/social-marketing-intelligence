# S16 round 4 — validator vote (blind third voter)

role: validator · generation: 29dbe090e7d94e7fb6c2890114600add · dispatch_id: S16-r4-validate

## Activation

```text
pwd: /Users/makinarocks/smi-h2/sources/validator/29dbe090e7d94e7fb6c2890114600add/tree
git rev-parse HEAD: e136adcb47dc3afbbabfe52225034bebf21822d4   (equals the pinned SHA)
git branch --show-current: (empty, detached HEAD)
```

The product files equal 2e0c487b. `git status --short` was empty before and after all probes. All my probe files are in
`/private/tmp/claude-501/s/356021163218/scratchpad/v-s16r4/`. I wrote nothing in the tree.

## My own reproduction commands

- **P1, real PostgreSQL** (managed run `validator-20261220105246-43385`, exit 0, 4 passed). The probe uses the public D1 routes through `Api(app_for(...))` and the owner `configure`:
  `PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed validator -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked python -m pytest -p no:cacheprovider --rootdir=. -c pyproject.toml --basetemp=<scratch>/pytest-temp -q -s <scratch>/py/test_validator_probe.py`
- **P2, native Chrome**: headless Chrome mounts the real `discovery.mjs` with the real `api.mjs`, `freshness.mjs` and `i18n.mjs` on a real `document`. The stub fetch serves the DR1 body shapes that P1 printed. Command: `"Google Chrome" --headless=new --virtual-time-budget=5000 --dump-dom http://127.0.0.1:8765/probe.html?case=query|zone`. The server was a `python3 -m http.server` in the scratchpad (now stopped).
- **P3, Node**: `node <scratch>/c4-probe.mjs` uses the real client modules, the repository DOM stub, the clock and the stub server of `tests/client/discovery.test.mjs`.
- **P4, Node**: `node <scratch>/c5-probe.mjs` uses the real `catalogs.mjs` and `i18n.mjs`.

---

## C1 — The query control hides stored line breaks

**Vote: REAL · Severity: MINOR · own_repro: true**

Severity justification: AC11 says "each keyword row shows `key`, `query` and `subject_ids`", but the row shows a different text for a stored query. The input is real and reachable through DC1 (no tampering), but it is rare (a query with CR or LF). The stored value stays in the reducer until an edit, so no value changes without a user action. Thus MINOR ("wrong result on a rare reachable input").

Evidence:
```text
P1  C1 DC1: saved | DR1 queries: ["aster\nreview", "aster\rreview", "aster\r\nreview"]
P2  {"case":"query","tag":"INPUT","stored":["aster\nreview","aster\rreview","aster\r\nreview"],
     "shown":["asterreview","asterreview","asterreview"],"sentQueries":["asterreview!","aster\rreview","aster\r\nreview"]}
```
- The owner rule (`keyword_valid`, `src/smi_tasks/schedules/__init__.py:89`) accepts CR and LF in a query. The parser refuses only U+0000 and lone surrogates.
- `renderForm` (`src/smi_review/static/client/discovery.mjs:299-302`) creates an `<input>` for `query` and assigns the stored string. The native value sanitization of the input removes CR and LF.
- The three different stored queries show as the same text. When the user appends `!` to row 1, DC1 sends `asterreview!` and the hidden separator is lost. Rows 2 and 3 are not edited, so they keep their stored values (the E97 rule holds).
- The contract gives a note for a stored subject with a line break (`discovery.form.subjectLineBreak`), but it has no equivalent for a query. The E97 node test uses `tests/client/dom.mjs`, which does not sanitize, so the test cannot find this defect.

## C2 — A retained legacy timezone shows as blank in the settings form

**Vote: REAL · Severity: MINOR · own_repro: true**

Severity justification: Two contract rules fail. P13 puts "the accounting timezone in the settings form" as "a select of `accounting_timezones`". The time-zone definition and E103 (second case) keep a stored zone that is not in the list. The input is real but rare: a stored `Factory` (or `utc`, `asia/seoul`) from the trusted `configure` path, with no tampering. Only the display is wrong. The save still sends the stored zone and other panels show the name. Thus MINOR.

Evidence:
```text
P1  C2 DR1 timezone: Factory | in accounting_timezones: False | allowed: ['configure_schedule', 'change_activation', 'tick_schedule']
P2  {"case":"zone","stored":"Factory","shown":"","selectedIndex":-1,"disabled":true,"options":4,"zoneNote":false,
     "factoryShownElsewhere":true,"sentTimezone":"Factory","shownAfterEdit":""}
```
- `renderForm` (`discovery.mjs:276-283`) builds the options only from `accounting_timezones`, then sets `.value = 'Factory'`. The native select then has `selectedIndex` -1 and an empty value, and it is disabled at version 1 or higher. The operator sees a blank field that they cannot change.
- The save is correct: the reducer keeps `Factory` and DC1 sends `timezone: "Factory"`. The defect is display only.
- The test stub `ZONES` (`tests/client/discovery-values.mjs:22`) contains `Factory`, but the real DR1 never lists it (see P1). This difference hides the defect in the E109 test.
- Side note, not a finding: in Chrome 2026, `Intl` accepts `Factory`, so times show "(Factory)" with no `zoneUnsupported` note. The E109 premise holds for Node only.

### Correction instruction — one class for C1 and C2

Root cause (shared): `renderForm` assigns a stored string to a native control that cannot hold it. An `<input>` removes CR and LF. A `<select>` has no option for a value that is not in the closed list. The client tests use a DOM stub with no value sanitization, and a zone stub that does not match the real body.

- **Behaviour to reach** (binding: AC11 "Field round trip", AC13 P13, the time-zone definition and E103 second case):
  1. Query (`discovery.mjs` keyword rows): when a stored query contains U+000A or U+000D, the row shows a note in EN and KO, in the same way as the `discovery.form.subjectLineBreak` rule. The note stays until the user edits that query. `edited` keeps the exact stored value until that edit (this already works; do not change it). Non-binding: the key name (for example `discovery.form.queryLineBreak`). A `<textarea>` alone does not fix this, because a textarea changes CR and CRLF to LF.
  2. Timezone select: when `current.document.timezone` is a string that is not in `accounting_timezones`, add one option with that exact value to the select and select it. At version 1 or higher the select stays disabled. DC1 sends the stored value unchanged (this already works).
- **Failing regression test to commit first**: add it to `tests/client/discovery.test.mjs`. This file is new in S16, so S16-Q10b does not apply.
  - Name: `E97b, E103b: a stored query with a line break shows its note; a stored zone outside the closed list stays selected in the form`.
  - Input: `schedule()` with `current.document.keywords` queries `aster\nreview`, `aster\rreview` and `aster\r\nreview`. A second case has `current.document.timezone: 'Factory'` and `accounting_timezones: ['Africa/Abidjan', 'Asia/Seoul', 'UTC']`. Pass the list in the test; do not edit the shared `ZONES` stub, because that changes an existing fixture.
  - Expected: each of the 3 rows has the query note element. The select has an option whose value is `Factory`, that option is selected, and the select is disabled. A save after an edit of `daily_allowance` sends `timezone: 'Factory'` and the three stored queries unchanged.
  - Make the test fail on the native defect, not only on the missing element. A DOM-stub test cannot see sanitization, so assert the note and the option element.
  - Non-binding: also model `<input>` sanitization (remove CR and LF) and select-value resolution in `tests/client/dom.mjs`.
- **Scope limits**: change only `discovery.mjs` `renderForm`, plus `catalogs.mjs` for one note key in EN and KO with its `DISCOVERY_DISPLAY` and completeness entries. Do not change `schedule-form.mjs`, the owner rules, `ACCOUNTING_TIMEZONES` or the DR1 `accounting_timezones` (the S16-G5 closed list stays closed). Do not add a way to choose a non-member zone at version 0.

---

## C3 — A damaged, undisplayed field of a linked task makes DR1 answer 503

**Vote: REAL · Severity: MINOR · own_repro: true** (partly; see the last evidence bullet)

Severity justification: AC14 says "DR1, DR2 and DR3 answer 200 when a stored value that they decode is damaged: the damaged field reads as the D1 unreadable value and every other field reads normally". DR1 decodes the linked task through `AcquisitionTasks.read`, and one damaged task timestamp makes the whole DR1 answer 503. Every instance needs SQL tampering, so the input is synthetic only. Thus MINOR at most, by the voter rule.

Evidence:
```text
P1  C3 baseline: {'status': 200, 'kind': 'read', 'reason': None}
    C3 acquisition_tasks.submitted_at=infinity: {'status': 503, 'kind': 'error', 'reason': None}
    C3 acquisition_tasks.finished_at=infinity: {'status': 503, 'kind': 'error', 'reason': None}
    C3 restored: {'status': 200, 'kind': 'read', 'reason': None}
```
- The path is `ScheduleReads.schedule` (`src/smi_review/schedule_reads.py:215`) → `ScheduledDiscovery.read` → `_occurrence` (`src/smi_tasks/schedules/__init__.py:440`, `self.tasks.read(task_id, actor)`) → the full `SELECT *` of `AcquisitionTasks.read` (`src/smi_tasks/store.py:636`). DR1 projects only `task_id`, `status` and `outcome` (`schedule_reads.py:222`).
- The AC14 "This covers" list does not name the task, attempt or history tables. The general sentence of AC14 and catalog C3.7 ("existing owner loaders on the read path") do cover them. The defect existed before S16 in the owner read, but DR1 is the new public surface that turns it into a whole-response 503.
- My own reproduction covers `acquisition_tasks.submitted_at` and `finished_at`. For the attempt, history and `scope.schedule.accounting_day` instances (`allowance.py:123-124`, date overflow), I rely on the hunter's probe. The code path I read is consistent with it.

**Correction instruction**
- **Behaviour to reach** (binding: AC14 sentence 1; S16-Q7 "a field-level unreadable value for each damaged field and show all other fields normally"): when the linked-task read of one occurrence fails on a damaged stored value, DR1 still answers 200. That occurrence's `task` is `{task_id: <id>, status: <D1 unreadable>, outcome: <D1 unreadable>}`. Every other occurrence, the settings, the allowance, the history and the live authority read normally. The allowance fallback with an accounting day whose UTC bounds overflow gives `day_start`, `day_end`, `limit` and `remaining` as the D1 unreadable value. It does not raise.
- **Layers** (all three):
  1. Owner `ScheduledDiscovery._occurrence` (`src/smi_tasks/schedules/__init__.py:432-440`) catches the decode failure of `self.tasks.read` and returns `unreadable()` (from `.stored`) for `task`. Catch only the specific errors. Non-binding: `psycopg.DataError`, `ValueError`, `OverflowError`.
  2. Adapter `ScheduleReads.schedule` (`schedule_reads.py:219-222`) projects an unreadable `task` to the shape above. It must not raise `KeyError`.
  3. `ScheduledPostAllowance` fallback (`src/smi_tasks/schedules/allowance.py:123-124`) catches `OverflowError` from the bound computation and returns unreadable bounds and limit.
  - The client already has an unreadable leaf for each DR1 field (E41). Confirm that the task status and outcome leaves render the unreadable text.
- **Failing regression test to commit first**: `tests/test_discovery_damage.py::test_c3_7_damaged_linked_task_reads_as_an_unreadable_task_in_dr1` (this file is new in S16).
  - Input: DC1 `config()`, then DC3 tick (one occurrence and its task). Then, one at a time with a restore between cases: SQL `acquisition_tasks.submitted_at='infinity'`, `finished_at='infinity'`, and `scope` `{schedule,accounting_day}` = `"9999-12-31"`. After one `OfflineTaskWorker` run, also `acquisition_attempts.started_at='infinity'`, `discovery_history.decided_at='infinity'`, and one history jsonb column set to a 5,000-digit integer.
  - Expected: DR1 is 200 in each case. `occurrences[0].task.status` and `occurrences[0].task.outcome` are `{state: 'unreadable', code: 'schedule_value_unreadable'}`, and `task_id` is unchanged. `current`, `allowance` (except the overflow case), `configurations` and the other occurrence fields equal the baseline.
- **Scope limits**: do not change `AcquisitionTasks.read` or the history loader. They are S13 owners with other callers (the task screen, TR4), and their own damage behaviour is outside S16. Add no SQL to the D1 adapter. Do not change DR2 or DR3.

---

## C4 — Save-conflict recovery stays available while a command result is unknown

**Vote: REAL · Severity: MINOR** (the candidate proposes MAJOR) **· own_repro: true**

Severity justification: AC11 R3 says "The screen then offers only `discovery.command.checkSaved` and the resend of the same command". With a retained save conflict, the screen also offers `loadCurrent` and `keepMine`. The input is real but rare: a 409 save conflict and then a lost response of a different command. The effect is limited. `keepMine` sends no command while the result is unknown (`schedule-form.mjs:287` blocks it), and `loadCurrent` replaces the edits only when the user clicks it. No command bypasses R2 and no stored data changes. Thus MINOR, not MAJOR.

Evidence (P3):
```text
{"kind":"activate","recovery":"loadCurrent","conflictShown":true,"commandSent":1,"offeredWhileUncertain":["checkSaved","resend","loadCurrent","keepMine"],"extraReads":1,"extraCommands":0,"allowanceField":"60","stillUncertain":true,"notice":null}
{"kind":"activate","recovery":"keepMine","conflictShown":true,"commandSent":1,"offeredWhileUncertain":["checkSaved","resend","loadCurrent","keepMine"],"extraReads":1,"extraCommands":0,"allowanceField":"55","stillUncertain":true,"notice":"discovery.form.liveBlocksSave"}
{"kind":"tick","recovery":"loadCurrent","conflictShown":true,"commandSent":1,"offeredWhileUncertain":["checkSaved","resend","loadCurrent","keepMine"],"extraReads":1,"extraCommands":0,"allowanceField":"60","stillUncertain":true,"notice":null}
{"kind":"tick","recovery":"keepMine","conflictShown":true,"commandSent":1,"offeredWhileUncertain":["checkSaved","resend","loadCurrent","keepMine"],"extraReads":1,"extraCommands":0,"allowanceField":"55","stillUncertain":true,"notice":"discovery.form.liveBlocksSave"}
```
- `renderStatus` (`discovery.mjs:222-230`) renders the conflict actions with no check of `form.uncertain`. `reduceForm` cases `loadCurrent` and `keepMine` (`schedule-form.mjs:383-395`) start a DR1 read while `uncertain` is set. `loadCurrent` replaces the edit (55 → 60), and the unknown command stays unresolved.
- `keepMine` sends nothing, but it shows `discovery.form.liveBlocksSave` ("cannot be saved while live activation is active") on an offline schedule. This text is wrong for this state.
- The conflict stays after another command by design (`schedule-form.mjs:214-215`). Only the offer during the unknown result is wrong.
- I did not reproduce the `deactivate` case. The hunter reports it, and it goes through the same render branch.

**Correction instruction**
- **Behaviour to reach** (binding: AC11 R3, S16-G4 "offers only 'check the saved state' … and permits a resend"): while `uncertain` is not null, the status panel shows no `loadCurrent`, `keepMine` or `reload` control, and `reduceForm` ignores those three events (no read starts and no field changes). The retained `conflict` stays in the state. Its actions show again after the `checkSaved` read succeeds, `uncertain` becomes null, and R1 applies to the read. The edits stay.
- **Layers**:
  1. `discovery.mjs` `renderStatus`: render the `form.conflict` action buttons only when `!form.uncertain`. Non-binding: keep the conflict text visible.
  2. `schedule-form.mjs` `reduceForm` cases `loadCurrent`, `keepMine` and `reload`: add the guard `next.uncertain === null`.
  3. `tests/client/schedule-form-check.mjs`: add an R3 assertion. In each reached state where `uncertain` is not null, `loadCurrent`, `keepMine` and `reload` give no effects and an unchanged state. Add a mutation that removes the reducer guard and expect the checker to fail. The AC11 checker must assert R1–R9.
- **Failing regression test to commit first**: `tests/client/discovery.test.mjs` (new in S16), name `E108b: after a save conflict, a lost command offers only the check and the resend`.
  - Input: `setup()`; type `daily_allowance` `55`; the save is answered 409 `schedule_configuration_conflict` (`current_head` 2); `confirm()`; the `activate` answer is `LOST`. A second case uses `tick` with `LOST`.
  - Expected while the result is unknown: `[data-action="checkSaved"]` and `[data-action="resend"]` are present, and `[data-action="loadCurrent"]` and `[data-action="keepMine"]` are absent. A dispatched `loadCurrent` starts no `GET /schedules`. After `checkSaved` with a successful DR1 read, `loadCurrent` and `keepMine` are present again, and the field still holds `55`.
- **Scope limits**: do not change R4 or R5 outside the unknown-result state. Keep the rule that a save conflict survives another command (`schedule-form.mjs:214-215`). Do not change the resend logic (S16-R2-C2) or the `edited_since_send` logic (S16-R3-C1).

---

## C5 — `timestamp_requires_timezone` from the route snapshot has no D1 catalog text

**Vote: REAL · Severity: MINOR · own_repro: true** (producer and catalog; I did not repeat the hunter's end-to-end tick)

Severity justification: Row E40 requires "EN and KO catalog text for each code" of every `EvidenceError(...)` reached from `submit_scheduled` and `scheduled_live_authority`, and the route snapshot is named in that row. AC8 requires "the catalog text of `live_authority.reason`". The route snapshot emits a code that has no text. The input is real but rare: an operator edits a live manifest so that `policy.expires_at` has no offset, with no tampering. Thus MINOR.

Evidence:
```text
P1  C5 snapshot refusal: timestamp_requires_timezone     (OfflineRoute(<live manifest, expires_at "2026-12-31T00:00:00">).snapshot())
P4  {"code":"timestamp_requires_timezone","mapped":false,"mappedNeighbour":true,"enKey":[],"koKey":[]}
    {"locale":"en","live_authority_reason":"Unknown value","known_code_text":"Invalid live discovery route."}
    {"locale":"ko","live_authority_reason":"알 수 없는 값","known_code_text":"라이브 탐색 경로가 올바르지 않습니다."}
```
- `OfflineRoute.snapshot` (`src/smi_tasks/contracts.py:111-112`) imports and calls `smi_ingestion.adapters.local.parse_time`. That function raises `EvidenceError("timestamp_requires_timezone")` (`local.py:19`). An `EvidenceError` passes through the `except (OSError, ValueError, TypeError)` at `contracts.py:126` unchanged.
- `scheduled_live_authority` (`store.py:228-239`) returns that code. `DISCOVERY_OCCURRENCE_REASON_TEXT` (`catalogs.mjs:5492`) has no entry for it.
- `occurrence_refusals()` (`tests/test_discovery_display.py:110`) builds its call table only from three `smi_tasks` files. Its traversal stops at the imported `parse_time`, so E40 passes while the code has no text.

**Correction instruction**
- **Behaviour to reach** (binding: E40, AC8, AC10 "Every visible text comes from `catalogs.mjs`"):
  1. Add `timestamp_requires_timezone` to `DISCOVERY_OCCURRENCE_REASON_TEXT`, with the key `discovery.occurrenceReason.timestamp_requires_timezone` in EN and KO. Then `DISCOVERY_DISPLAY.schedule.fields.live_authority.fields.reason` and the occurrence `reason` show this text, not the fallback.
  2. Make the E40 set complete. `occurrence_refusals()` must also follow the functions that the route snapshot calls in other modules (at least `smi_ingestion.adapters.local.parse_time`), so the code is in the computed set and the existing E40 catalog assertion covers it.
- **Failing regression test to commit first**: in `tests/test_discovery_display.py` (new in S16), add `test_e40_the_route_snapshot_refusal_of_parse_time_is_in_the_owner_set`. Input: `occurrence_refusals()`. Expected: it contains `'timestamp_requires_timezone'`. This fails now. Then the existing E40 test fails on the missing catalog entry until item 1 is done.
  - Also add a Node assertion in the discovery display test. `discoveryDisplay(DISCOVERY_DISPLAY.schedule.fields.live_authority.fields.reason, 'timestamp_requires_timezone').text(t)` must not equal the `Unknown value` fallback in EN, nor `알 수 없는 값` in KO.
- **Scope limits**: do not change `parse_time`, the route snapshot or the owner. Do not add the code to `D1_REASONS`: it is an occurrence and authority reason, not a D1 route error. A DC2 that gets this code stays 503 `unavailable` with reason null, by the D1 reasons fallback rule. Non-binding: when the traversal is extended, report any other cross-module code it finds as a separate finding. Do not fix such codes silently in this correction.

---

## Summary

| Candidate | Vote | Severity | own_repro | Shared root |
|---|---|---|---|---|
| C1 | REAL | MINOR | true | class A (with C2): native controls cannot hold a stored value |
| C2 | REAL | MINOR | true | class A |
| C3 | REAL | MINOR | true | — |
| C4 | REAL | MINOR | true | — |
| C5 | REAL | MINOR | true | — |

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
