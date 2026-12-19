# S16 round 2: Claude blind votes (C1 to C8)

Review HEAD `a98f08d3d0256daf459d4b1b8ad897703528531b`. Two fresh blind voters per candidate; 16 votes.
Nine votes are copied unchanged from the earlier lead session (inputs/prior/votes/); seven were run in this continuation (S16-r2-cont) by fresh independent subagents (no inherited context, not forks, at most three at a time) with voter-brief.md.

## C1-claude-1 (earlier session, copied)

Source file: `votes/C1-claude-1.md`

Vote: REAL
Severity: BLOCKER
own_repro: true

At review HEAD `a98f08d3d0256daf459d4b1b8ad897703528531b`, `tests/test_discovery_damage.py:67` assumes depth 10,000 must fail decoding, and lines 102–103 require whole-document unreadability. `pyproject.toml:5` supports Python >=3.12; the prepared interpreter is 3.14.9.
S16-Q7 and AC14 require each damaged field unreadable with other fields preserved; E24/E98 do not require this decoder failure. The owner follows that field-level rule when decoding succeeds, but the new committed test rejects it.
The input is real: the committed test itself constructs it and belongs to the documented all-collectable pytest check path (`docs/development.md`). The test is newly added in the supplied product range. REVIEW.md rates a failing check BLOCKER.

Independent DB reproduction (reservation granted by lead; released after completion):
`PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C1-claude-1/pytest-tmp tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable`
Run ID `review-20261220004848-83474`; exit 1. Literal output:
```text
E         Left contains 5 more items, first extra item: ('timezone', '[[[[[[[[[[[[[[[[[[[[[[[[', 'whole', 'AssertionError', "assert {'timezone': ...nce': 50, ...} == {'state': 'un...e_unreadable'}\n  \n  Left contains 5 more items:\n  {'daily_allow")
tests/test_discovery_damage.py:113: AssertionError
FAILED tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable
1 failed, 1 warning in 12.31s
```
Independent no-DB probe: prepared environment `bin/python -B voter-probes/C1-claude-1/depth_probe.py`; literal first two output lines: `Python 3.14.9` / `timezone whole_unreadable=False field_unreadable=True other_fields_preserved=True`. All five fields have the same three booleans; complete outputs are in `voter-probes/C1-claude-1/{pytest,depth_probe}.log`.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true,"evidence":"Managed run review-20261220004848-83474 on review HEAD fails the committed damage test in five whole-document expectations on supported Python 3.14.9; independent owner probe preserves every intact sibling."}

## C1-claude-2 (earlier session, copied)

Source file: `votes/C1-claude-2.md`

# C1 — claude-2
Vote: **REAL**. Severity: **BLOCKER**. own_repro=true.

At review HEAD `a98f08d3d0256daf459d4b1b8ad897703528531b`, `tests/test_discovery_damage.py:67,102–103` requires the whole document unreadable for each depth-10,000 field. `pyproject.toml:5` supports Python >=3.12. AC14 and S16-Q7 require damaged fields unreadable with unaffected fields preserved; neither requires decoder refusal at that depth.
My independent no-DB probe `voter-probes/C1-claude-2/depth_probe.py`, executed with the prepared review Python using `-B`, printed:
```text
Python 3.14.9
timezone: whole=False field=True siblings=True
daily_at: whole=False field=True siblings=True
lookback_days: whole=False field=True siblings=True
daily_allowance: whole=False field=True siblings=True
keywords: whole=False field=True siblings=True
```
After the lead granted exclusive DB reservation, I ran:
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C1-claude-2/pytest-tmp tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable
```
Literal output (full captured output: `voter-probes/C1-claude-2/pytest.log`; managed run `review-20261220004922-84164`, exit 1):
```text
E         Left contains 5 more items, first extra item: ('timezone', '[[[[[[[[[[[[[[[[[[[[[[[[', 'whole', 'AssertionError', "assert {'timezone': ...nce': 50, ...} == {'state': 'un...e_unreadable'}\n  \n  Left contains 5 more items:\n  {'daily_allow")
tests/test_discovery_damage.py:113: AssertionError
1 failed, 1 warning in 12.42s
```
The committed test itself produces this input on the documented pytest path, so it is real under REVIEW.md; the supported check-path failure meets its BLOCKER rule. The file is absent at baseline `b1220cd7`, confirmed with `git show` (exit 128).
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C2-claude-1 (earlier session, copied)

Source file: `votes/C2-claude-1.md`

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Review HEAD independently confirmed: `a98f08d3d0256daf459d4b1b8ad897703528531b`.
- AC11 R3 explicitly offers resend of the retained command with the same request ID and body; S16-G4 permits that resend. E108 only blocks a different save, so it does not authorize ignoring this separate resend action.
- `src/smi_review/static/client/schedule-form.mjs:165` tests the current edited document against the retained payload; explicit `resend` reaches this gate at line 306. The offered control dispatches that event at `discovery.mjs:220`; valid allowance edits remain enabled at line 266.
- The real path is save → unknown transport result → edit → offered resend. `discovery.mjs:42` maps unknown-external-response to `uncertain`. Editing during flight is also explicitly covered by R7/E75.
- Own probe uses a canonical UUID, valid schedule values and retained `configure_schedule` permission; no database or provider was used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C2-claude-1/resend.mjs`
- Literal output (exit 0):
```text
{"timing":"no-edit","originalCap":50,"allowed":true,"effects":[{"kind":"command","command":"save","requestId":"83f6213f-826f-4e59-a0b8-49330eb966ca","body":{"request_id":"83f6213f-826f-4e59-a0b8-49330eb966ca","expected_head":1,"payload":{"timezone":"UTC","daily_at":"09:00","lookback_days":7,"daily_allowance":50,"keywords":[]}}}],"uncertain":null,"editedCap":50}
{"timing":"after-uncertain","originalCap":50,"allowed":true,"effects":[],"uncertain":"83f6213f-826f-4e59-a0b8-49330eb966ca","editedCap":55}
{"timing":"during-flight","originalCap":50,"allowed":true,"effects":[],"uncertain":"83f6213f-826f-4e59-a0b8-49330eb966ca","editedCap":55}
```
- Expected for both edited cases: emit the original cap-50 command, retain cap-55 edits. Actual: no effect and uncertainty stays. This fails acceptance criterion AC11 on a documented user path, hence BLOCKER under REVIEW.md.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C2-claude-2 (earlier session, copied)

Source file: `votes/C2-claude-2.md`

Vote: REAL
Severity: BLOCKER
own_repro: true
Evidence:
- Review HEAD verified: a98f08d3d0256daf459d4b1b8ad897703528531b. The reducer is new in the specified product range.
- AC11 R3 requires the screen to offer “the resend of the same command (same `request_id` and body)”; S16-G4 permits that resend. AC11 R7 preserves edits made during a command.
- `src/smi_review/static/client/schedule-form.mjs:165` compares the current edited document with the retained payload even for explicit `resend` (`:305–306`), so a valid edit prevents emission.
- Reachable operator path: save cap 50, get an unknown response, edit cap to 55, click resend. `discovery.mjs:220` offers that button and `:266` leaves fields editable for operators. `configure_schedule` remains allowed throughout the probe.
- Independently reproduced both edit timings; unchanged form resends successfully. This is real user input, not database corruption or a synthetic-only state.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C2-claude-2/resend.mjs` (exit 0; prints observed results).
Literal output:
```text
{"timing":"no-edit","allowed":true,"expectedResendCount":1,"actualResendCount":1,"originalId":"00000000-0000-4000-8000-000000000001","originalCap":50,"editedCap":50,"uncertainRemains":false}
{"timing":"after-uncertain","allowed":true,"expectedResendCount":1,"actualResendCount":0,"originalId":"00000000-0000-4000-8000-000000000001","originalCap":50,"editedCap":55,"uncertainRemains":true}
{"timing":"during-flight","allowed":true,"expectedResendCount":1,"actualResendCount":0,"originalId":"00000000-0000-4000-8000-000000000001","originalCap":50,"editedCap":55,"uncertainRemains":true}
```
- Expected: one retained cap-50 command with the original request ID/body, preserving cap-55 edits. Actual: zero effects; uncertainty remains. AC11 R3 therefore fails (BLOCKER under REVIEW.md).
- The equality gate affects every canonical DC1 document change; DC2/DC3 bypass that condition. E108's prohibition on a different save does not prohibit this retained resend. R9's action-loss exception is not involved.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C3-claude-1 (earlier session, copied)

Source file: `votes/C3-claude-1.md`

Vote: REAL
Severity: BLOCKER
own_repro: true
Evidence:
- Review head: a98f08d3d0256daf459d4b1b8ad897703528531b.
- Contract AC11 R7 (S16-contract.md:122) explicitly requires that “an edit made during the command stays” and determines cleanliness against the next DR1 document.
- The ordinary operator sequence is stored cap 50 → edit 55 → save → edit back to 50 while pending → receipt → newest DR1 with saved cap 55.
- Independently reproduced both reducer receipt events and the mounted discovery screen using repository DOM fixtures and the real shared freshness controller. No DB or provider calls.
- Command: node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C3-claude-1/repro.mjs
- Exit: 0. Literal output:
```jsonl
{"path":"reducer","status":"accepted","sent":55,"before":50,"after":55,"stored":55,"dirty":false}
{"path":"reducer","status":"duplicate","sent":55,"before":50,"after":55,"stored":55,"dirty":false}
{"path":"mounted form with shared freshness","enabledDuringSave":true,"sent":55,"before":"50","after":"55","stored":55,"dirty":false}
```
- src/smi_review/static/client/schedule-form.mjs:133 treats equality with the previous stored document as clean; line 138 replaces the explicit post-submission edit with 55 and clears its touched state.
- The mounted field remains enabled while saving (discovery.mjs:266–284), so this is real operator input, not synthetic-only input. Expected edited cap after DR1 is 50 with dirty=true.
- This fails AC11 R7 and silently loses input: BLOCKER under REVIEW.md. The newest read is applied normally; this is distinct from the already corrected rejected recovery-read defect.
- The checker only tests R7 inside accepted/duplicate handling (tests/client/schedule-form-check.mjs:145–147), omitting preservation through the following loaded event.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}

## C3-claude-2 (earlier session, copied)

Source file: `votes/C3-claude-2.md`

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- Review HEAD independently confirmed as `a98f08d3d0256daf459d4b1b8ad897703528531b`; the reducer is new in the product range.
- Contract AC11 R7: “an edit made during the command stays”; E75 requires the later edit to remain dirty after the receipt and DR1.
- `src/smi_review/static/client/schedule-form.mjs:133` treats equality with the previous stored document as clean; line 138 then replaces the later edit with the new stored document.
- Independent command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C3-claude-2/repro.mjs` (exit 0).
- Literal output:
```jsonl
{"case":"reducer","response":"accepted","submitted":55,"beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"case":"reducer","response":"duplicate","submitted":55,"beforeRead":50,"afterRead":55,"stored":55,"dirty":false}
{"case":"mounted screen","fieldEnabledDuringSave":true,"submitted":55,"beforeRead":"50","afterRead":"55","stored":55,"dirty":false}
```
- The mounted-screen probe uses production `mountDiscovery` and `createFreshness`, repository DOM/DR1 fixtures, ordinary input/click events, and a delayed command response. Input is real: valid cap values entered through an enabled field.
- The newest v2 read is applied normally; no rejected recovery read is involved, so this differs from decided round-1 C1.
- R7 is checked only on the receipt transition at `tests/client/schedule-form-check.mjs:145-147`; the destructive transition is the subsequent `loaded` event.
- The documented acceptance criterion fails on reachable operator input, warranting BLOCKER under REVIEW.md. No database or shared suite was run; supplied records report 6,820 Python passes and the expected guard stop.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true,"evidence":"Independent reducer accepted/duplicate and mounted-screen probes preserve 50 until DR1, then replace it with submitted 55 and report dirty=false; violates AC11 R7 and E75 on enabled operator input."}

## C4-claude-1 (earlier session, copied)

Source file: `votes/C4-claude-1.md`

# C4 — REAL, MINOR

- Voter: claude-1; own_repro=true; input=real.
- Review head: a98f08d3d0256daf459d4b1b8ad897703528531b.
- Contract AC11 Field round trip (line 112) requires a stored subject containing U+000A to show `discovery.form.subjectLineBreak`; E97 (line 299) explicitly includes `"a\nb"` and editing only the query.
- Independently reproduced with the real mounted discovery client, shared freshness controller, repository DOM/clock fixtures and a stub DR1 response. No database used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C4-claude-1/probe.mjs` (exit 0).
- Literal output:
```jsonl
{"action":"initial","note":true,"subject":["a\nb"],"touched":[]}
{"action":"query edit then shared revalidation","note":false,"subject":["a\nb"],"touched":["keywords"]}
{"action":"add unrelated row","note":false,"subject":["a\nb"],"touched":["keywords"]}
{"action":"remove unrelated row","note":false,"subject":["a\nb"],"touched":["keywords"]}
{"action":"scalar edit control","note":true,"subject":["a\nb"],"touched":["daily_at"]}
```
- The subject remains byte-for-byte equal while its required explanatory note disappears after a query edit/revalidation, adding a row, or removing another row. Scalar edit control retains the note.
- Cause: `src/smi_review/static/client/discovery.mjs:307` suppresses every row's note when global `keywords` is touched; `schedule-form.mjs:216,290,296` set that value for keyword field edits and row additions/removals.
- Instances: every row's key/query/subject edit, addKeyword, and removeKeyword suppress the notes of untouched subject fields on the next rebuild.
- Severity MINOR: rare, documented and reachable stored subject value; this loses the explanation, not the stored subject.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"input":"real","probe":"/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C4-claude-1/probe.mjs"}

## C4-claude-2 (earlier session, copied)

Source file: `votes/C4-claude-2.md`

Vote: REAL
Severity: MINOR
own_repro: true

Contract AC11 Field round trip requires a stored subject containing U+000A to show the row note; E97 explicitly includes changing only its query while retaining that subject and note.
This is a rare reachable input: the owner keyword validator accepts nonblank subject strings containing U+000A (src/smi_tasks/schedules/__init__.py:92), and E97 specifies that owner-stored case.
At src/smi_review/static/client/discovery.mjs:307, the note is suppressed whenever any keyword field or row operation adds the global `keywords` touched marker.
Independent probe uses the real mountDiscovery, reducer, freshness controller, and repository DOM/read fixtures. No DB was needed.
Command: `node /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C4-claude-2/probe.mjs`
Literal output:
```jsonl
{"stage":"initial","note":true,"subject_ids":["a\nb"],"query":"sunscreen review"}
{"stage":"after addKeyword","note":false,"subject_ids":["a\nb"],"query":"sunscreen review"}
{"stage":"after query edit and revalidation","note":false,"subject_ids":["a\nb"],"query":"changed query"}
```
The untouched original subject survives both actions; its required explanatory warning disappears.
Scope: edits of key/query/subject in any row and add/remove row share this touched marker, suppressing every row's note on form rebuild.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C5-claude-1 (this continuation)

Source file: `votes/C5-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true

Evidence (probes in voter-probes/C5-claude-1/; own tamper variants, not the hunter's 'payload' string):
$ PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --confcutdir=$D --basetemp=$D/tmp $D/test_c5_voter.py   (run review-20261220010029-97094)
VARIANT A authority-array: 200 mode= live current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
VARIANT B operator_id: 200 mode= offline current= {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
CONTROL: 200 current keys= ['digest', 'document', 'operator_id', 'recorded_at', 'route_authority', 'version']
3 passed, 3 warnings in 1.80s
(A: route_authority = {route:'r', items: 12,000 x 100-char strings}; B: operator_id = repeat('o',1100000). reply._fit replaces the largest
 top-level DR1 slot, here `current`, with the marker; `current` is not a capped-list parent in DR1_SHAPE.)
$ node voter-probes/C5-claude-1/client-probe.mjs   (real reducer exports + real mountDiscovery, test DOM)
== dr1-control.json ...  fieldText(daily_at) ok: "09:00"  edit daily_at ok  screen errors: 0
== dr1-operator-id.json current= {"state":"unreadable",...} allowed= ["configure_schedule","change_activation","tick_schedule"]
  edited: undefined
  fieldText(daily_at) THROWS TypeError: Cannot read properties of undefined (reading 'daily_at')
  fieldErrors THROWS TypeError: Cannot read properties of undefined (reading 'lookback_days')
  edit daily_at THROWS TypeError: Cannot set properties of undefined (setting 'daily_at')
  screen errors: 1 Cannot read properties of undefined (reading 'timezone') @ schedule-form.mjs:71:66)
== dr1-authority-array.json: same four throws, screen errors: 1 (schedule-form.mjs:71:66)
Cause: schedule-form.mjs:61 storedOf takes read.current.document for any non-null current, so the marker gives document undefined.
Requirement: contract AC10 "one total display function. Null, unreadable, wrong type and unknown code each have a catalog text";
AC14 DR1 answers 200 with the damaged value read as the D1 unreadable value. The server output is in contract shape, the D1 client is not total over it.
Synthetic: real producers cannot reach it. DOCUMENT_BYTES=262,144 makes a larger document unreadable at the read layer (well below
the ~1 MiB read_data_budget), and discovery_authority()/the operator ID are bounded. Only SQL tampering puts `current` over budget -> MINOR cap.
Not pre-existing: schedule-form.mjs and schedule_reads.py are new files in b1220cd7..c67f52ec (git diff --stat: +371, +314).
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Two own SQL tamper variants (oversized live route_authority array, oversized operator_id) make DR1 return 200 with current = the D1 unreadable marker via reply._fit, and the real schedule-form reducer and mountDiscovery then throw TypeError at schedule-form.mjs:71 (fieldText), fieldErrors and edit; this breaks the total-display requirement of AC10, but only on synthetic input."}

## C5-claude-2 (this continuation)

Source file: `votes/C5-claude-2.md`

Vote: REAL
Severity: MINOR
own_repro: true

Evidence (own variant: a live authority with an oversized `limits` member instead of the hunter's `payload`; my own Node probe; HEAD a98f08d3):
$ dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s -p no:cacheprovider --confcutdir=$P --basetemp=$P/tmp $P/test_c5_v2.py
  (SQL: UPDATE keyword_schedule_configurations SET route_authority=jsonb_build_object('route','r1','limits',repeat('z',1200000)); then GET /schedules)
  1 passed, 3 warnings in 1.30s
$ python3 -c '...dr1-v2.json...'  ->  mode live current {'state': 'unreadable', 'code': 'schedule_value_unreadable'} bytes 12685
$ node $P/node_c5_v2.mjs
  DR1 current: {"state":"unreadable","code":"schedule_value_unreadable"}
  initialForm stored.document: undefined edited: undefined
  fieldText THROWS TypeError: Cannot read properties of undefined (reading 'daily_at')
  fieldErrors THROWS TypeError: Cannot read properties of undefined (reading 'lookback_days')
  isDirty -> false
  formDocument -> null
  screen errors: 1 TypeError: Cannot read properties of undefined (reading 'timezone')
  daily_at inputs: 1 lookback inputs: 1
  control fieldText -> undefined      (control: current is a record whose document is the marker: no throw)
Cause: schedule-form.mjs:61 `storedOf` reads `read.current.document` for any non-null current. The reply budget
(decisions/reply.py `_fit`) replaces the largest value, here the whole `current`, with the D1 unreadable marker.
The form then holds an undefined document, and `fieldText` (:71) throws inside discovery.mjs:282 renderForm, so the render stops.
Requirement: AC10 "one total display function ... Null, unreadable, wrong type and unknown code each have a catalog
text"; AC14 DR1 answers 200 and the damaged field reads as the D1 unreadable value. The server does this, but the screen crashes on it.
Severity: needs a SQL-tampered authority over the DR1 byte budget. No documented producer writes that (route snapshot is
bounded; the document over its bound becomes `current.document` unreadable, not `current`, see E12), so input is synthetic -> MINOR at most.
Not pre-existing: `git show b1220cd7:src/smi_review/static/client/schedule-form.mjs` -> "exists on disk, but not in 'b1220cd7'".
Probe files: $P = .../S16-r2-cont/voter-probes/C5-claude-2/ (test_c5_v2.py, node_c5_v2.mjs, dr1-v2.json, node-out.txt).
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"With my own SQL variant (live authority with a 1.2 MB limits member), DR1 returns 200 and current is the unreadable marker; storedOf then gives an undefined document, and fieldText/fieldErrors and mountDiscovery throw TypeError; the input is synthetic, so the severity is MINOR."}

## C6-claude-1 (earlier session, copied)

Source file: `votes/C6-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true
Evidence:
- Contract AC1: “The owner `configure` does not change.” E43 preserves existing configure behavior and stored rows; the fixed error order is expressly DC1 in the contract definitions.
- `docs/tasks.md:323` documents the public Python configure caller. Two invalid document fields are reachable there; this is a rare refusal-result regression, with neither result writing rows.
- At review HEAD a98f08d3, `src/smi_tasks/schedules/__init__.py:212` validates keyword contents before the timezone; baseline b1220cd7 validates timezone before keyword contents.
- Independent command: `python3 -B /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C6-claude-1/repro.py`
- Probe executes the unchanged ASTs for configure, _validate, and their validation helpers from baseline/head, with only actor/authority and an unreachable database boundary substituted.
Literal output:
```text
invalid timezone + invalid key, live=False: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid key, live=True: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid query, live=False: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid query, live=True: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid subject_ids, live=False: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
invalid timezone + invalid subject_ids, live=True: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
DB connect calls: 0
```
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C6-claude-2 (this continuation)

Source file: `votes/C6-claude-2.md`

Vote: REAL
Severity: MINOR
own_repro: true

Requirement: contract AC1 "The owner `configure` does not change"; E43 "Existing callers of `configure` ... behaviour and stored rows as at `5967f3cb`" (5967f3cb is an ancestor of baseline b1220cd7; schedules/__init__.py identical between them). The DC1 keyword-before-timezone order (S16-G2, contract D1 request errors 6-8) is specified for the D1 save command, not for the retained Python `configure` (docs/tasks.md:323 documents it as a public owner call).
Code: baseline `_validate` checks `ZoneInfo(timezone)` before the per-keyword loop; head `_validate` (src/smi_tasks/schedules/__init__.py:209-215) runs `all(field_valid(name, ...) for name in DOCUMENT_KEYS[1:])` (keywords included) before `readable_zone(timezone)`.
Probe (own; real baseline file from `git show b1220cd7:...` and head module, psycopg stubbed, actor/authority stubbed; refusal is before any DB access):
$ PYTHONDONTWRITEBYTECODE=1 python3 -B voter-probes/C6-claude-2/probe.py voter-probes/C6-claude-2/base_schedules_init.py
configure live=False bad tz + bad key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=True bad tz + bad key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + blank query: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + empty subject_ids: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + non-dict item: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + dup key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure live=False bad tz + good keywords (control): base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule_timezone
configure live=False good tz + bad key (control): base=invalid_keyword_schedule head=invalid_keyword_schedule
configure live=False bad tz + bad daily_at (control): base=invalid_keyword_schedule head=invalid_keyword_schedule
(live=True rows identical; full log in voter-probes/C6-claude-2/probe.log)
Assessment: reachable through the documented Python `configure` with a real operator mistake (unknown zone plus a bad keyword), so input is real. Only the refusal code changes; neither version writes a row, accepted documents are unaffected. Wrong result on a rare reachable input -> MINOR. No DB command was run (not needed).
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own probe running baseline (b1220cd7) and head configure shows unknown timezone plus any per-keyword failure now raises invalid_keyword_schedule instead of invalid_keyword_schedule_timezone for live False and True, contrary to AC1/E43 'configure does not change'; refusal only, no rows."}

## C7-claude-1 (this continuation)

Source file: `votes/C7-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true
Evidence (own no-database probe calling the real RuntimeStore.health at a98f08d3; connection I/O stubbed, rows ordered by started_at DESC as _INSTANCES_SQL does):
$ cd tree && PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- uv run --locked python -B voter-probes/C7-claude-1/probe_c7.py
A: shown=20 first=old-running last=new-stopped-18 old-running-shown=True equals-newest-20=False omitted=['new-stopped-19']
B: shown=21 running=21 INSTANCE_LIMIT=20
(case A: 1 running instance started 30 days ago + 20 newer stopped instances; case B: 21 running instances)
Code: src/smi_runtime/store.py:149  selected = (running + others)[:max(INSTANCE_LIMIT, len(running))]
DR3 passes this projection through unchanged: src/smi_review/schedule_reads.py:280-287 (runtime_health).
Doc claims (both new in the range; baseline has no DR3 row and no S16 sentence; `git show b1220cd7:...| grep -c` = 0 for each):
  docs/local-review.md:402  "(DR3) | The newest 20 instances of `smi-runtime run` ..."
  src/smi_runtime/AGENTS.md:15  "DR3 adds that count as `instance_count` beside the newest 20 instances."
Requirement: contract E14 "20 instances, the 2 running first (owner rule)"; AC2 "the `RuntimeStore.health(now)` projection ... keys do not change".
docs/user-guide.md:131 already states the owner rule correctly ("each running instance ... then the newest stopped and stale instances, up to 20").
Result: the set shown is not the newest 20 (case A shows a 30-day-old running instance and drops the 20th newest), and it is not capped at 20 (case B shows 21).
Reachability: real input. Case A needs one long-running service instance plus 20 later ad hoc starts that stopped; case B needs 21 concurrent processes (rare).
Severity: REVIEW.md "MINOR: ... doc drift that misstates behaviour". No behaviour change is requested; only the two sentences are wrong.
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own probe of the real RuntimeStore.health shows DR3 selects running instances first (an old running instance displaces the 20th newest) and returns 21 instances when 21 run, so the new 'newest 20 instances' sentences in docs/local-review.md:402 and src/smi_runtime/AGENTS.md:15 misstate the owner rule that contract E14 preserves."}

## C7-claude-2 (this continuation)

Source file: `votes/C7-claude-2.md`

Vote: REAL
Severity: MINOR
own_repro: true

Evidence (own probe at a98f08d3; calls the real `RuntimeStore.health`, with only the row I/O stubbed, no database):
$ cd OUT/voter-probes/C7-claude-2 && PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.12 --with 'psycopg[binary]' python -B probe_selection.py
A 1 old running + 20 newer stopped: total=21 shown=20 running_shown=1 first=old-running equals_newest20=False old_running_in_newest20=False
B 21 running: total=21 shown=21 running_shown=21 first=run-20 equals_newest20=False old_running_in_newest20=False
C E14 2 running + 23 stopped: total=25 shown=20 running_shown=2 first=run-1 equals_newest20=False old_running_in_newest20=False
(The stub keeps `_INSTANCES_SQL` ORDER BY started_at DESC. `_HELD` returns held=true. Running rows have a fresh heartbeat and stopped_at NULL.)

Source:
- src/smi_runtime/store.py:149 `selected = (running + others)[:max(INSTANCE_LIMIT, len(running))]` selects running instances first and has no hard cap when more than 20 instances run.
- docs/local-review.md DR3 row: "The newest 20 instances of `smi-runtime run`". src/smi_runtime/AGENTS.md:15: "beside the newest 20 instances". Both are new in this range.
- Contract E14: "20 instances, the 2 running first (owner rule)". docs/user-guide.md correctly says "each running instance ... then the newest stopped and stale instances, up to 20".
- Case C (the contract's own E14 shape) already shows a set that is not the newest 20. Case A needs only one long-lived running instance and later short-lived runs, which is a real operational state.
Why MINOR: documentation drift only. The API behaviour and `instances_truncated` are correct, and no data is lost or misreported.
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own no-database probe of the real RuntimeStore.health shows running-first selection (old running instance listed ahead of newer stopped ones, 21 running all shown), contradicting the new 'newest 20 instances' prose in docs/local-review.md DR3 and src/smi_runtime/AGENTS.md:15."}

## C8-claude-1 (this continuation)

Source file: `votes/C8-claude-1.md`

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Doc at HEAD a98f08d3, docs/local-review.md:422 (absent at baseline b1220cd7, `grep -c` = 0): "A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day)." The first clause matches contract AC4 ("DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored"). The second clause is a universal claim that the owner does not keep. src/smi_tasks/schedules/__init__.py:493-524 checks only for an earlier occurrence row per (day, keyword) when `now >= due`. It does not check for an earlier acknowledgement of the request.
- Own probe (different from the hunter's: Asia/Seoul, 2 keywords, public DC1 then DC3 with one identical body sent 3 times):
  voter-probes/C8-claude-1/test_c8_retry.py
  PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<tree>/src:<tree>/tests uv run --locked --project <tree> python -B -m pytest -p no:cacheprovider -s -q --basetemp=<probe>/tmp <probe>/test_c8_retry.py
  (first attempt: wrapper `busy`; retried after 30 s, run review-20261220010222-99846, source_sha a98f08d3)
  C8PROBE {"at_utc": "2026-10-04T23:30:00+00:00", "created": 0, "http": 200, "reason": "before_daily_at", "status": "acknowledged"}
  C8PROBE {"at_utc": "2026-10-05T00:05:00+00:00", "created": 2, "http": 200, "reason": null, "status": "acknowledged"}
  C8PROBE {"at_utc": "2026-10-05T00:10:00+00:00", "created": 0, "http": 200, "reason": "already_created_today", "status": "acknowledged"}
  1 passed, 1 warning in 1.32s
- All three ticks fall on accounting day 2026-10-05 KST. The identical retry at 09:05 KST creates 2 occurrences, and the reason is null, not `already_created_today`. The code behaviour is correct under AC4/E110. Only the doc sentence misstates it: the parenthetical holds only after an earlier tick of that day created the occurrences.
- Input is real: an operator resends a lost-response DC3 later in the same day through the documented public route. No tampering is needed.
- Severity is MINOR by REVIEW.md ("doc drift that misstates behaviour"). The doc misleads, but no data is wrong and no AC fails. The wording came from the R1-C5 correction instruction. This is new evidence against that wording, not a repeat of the original duplicate-status finding, which is fixed.
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"An own managed probe at a98f08d3 sent one identical DC3 body on 2026-10-05 KST: before_daily_at/0, then 2 created/null at 09:05, then already_created_today/0, so the docs/local-review.md:422 claim that a retry returns no new occurrence misstates the AC4/E110 per-day-and-keyword owner rule."}

## C8-claude-2 (this continuation)

Source file: `votes/C8-claude-2.md`

Vote: REAL
Severity: MINOR
own_repro: true

Evidence (own probe voter-probes/C8-claude-2/test_c8_voter.py; Asia/Seoul, daily_at 09:00, 2 keywords, one DC3 body resent unchanged; differs from hunter's UTC/1-keyword probe):
$ PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$T/src:$T/tests uv run --locked python -B -m pytest -p no:cacheprovider -s -q --basetemp=$P/tmp $P/test_c8_voter.py
managed run review-20261220010146-99105, source_sha a98f08d3d0256daf459d4b1b8ad897703528531b
PROBE {"created": 0, "http": 200, "reason": "before_daily_at", "status": "acknowledged", "utc": "2026-10-04T23:30:00+00:00"}
PROBE {"created": 2, "http": 200, "reason": null, "status": "acknowledged", "utc": "2026-10-05T01:00:00+00:00"}
PROBE {"created": 0, "http": 200, "reason": "already_created_today", "status": "acknowledged", "utc": "2026-10-05T01:05:00+00:00"}
1 passed, 1 warning in 1.29s
(08:30 KST first send, 10:00 KST identical resend, same accounting day 2026-10-05: the resend creates 2 occurrences.)

Doc (head a98f08d3, docs/local-review.md:422): "A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day)."
Baseline b1220cd7: sentence absent (count 0) -> not PRE-EXISTING; introduced by the C5 correction.
Requirement: contract "DC3 is idempotent by day and keyword (owner rule); its request_id is required and not stored"; AC4/E110 and the no-occurrence order (no_keywords, before_daily_at, already_created_today); E91 only promises "at most one occurrence for each keyword and day".
Code: src/smi_tasks/schedules/__init__.py:493-495 checks per keyword/day for a prior occurrence; :524 picks no_keywords / before_daily_at before already_created_today. The retry is not tied to its first acknowledgement.
Judgment: behaviour follows the contract; the doc's colon clause overgeneralizes "idempotent by day and keyword" into "no new occurrence" and a fixed reason. A lost-response resend across the due time (E91's scenario) is a real operator path, so the doc misleads.
Not PRODUCT DECISION: the C5 instruction dictated the doc wording, not tick semantics; the contract settles the semantics and the doc must describe them. Doc-only drift, no data or safety effect -> MINOR.
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own managed probe at a98f08d3: an identical DC3 resend (same request_id) at 10:00 KST after an 08:30 KST before_daily_at acknowledgement creates 2 occurrences, contradicting docs/local-review.md:422 'no new occurrence (already_created_today on the same day)', while the behaviour matches contract AC4/E110."}

## Vote lines

```jsonl
{"candidate": "C1", "voter": "claude-1", "vote": "REAL", "severity": "BLOCKER", "own_repro": true}
{"candidate": "C1", "voter": "claude-2", "vote": "REAL", "severity": "BLOCKER", "own_repro": true}
{"candidate": "C2", "voter": "claude-1", "vote": "REAL", "severity": "BLOCKER", "own_repro": true}
{"candidate": "C2", "voter": "claude-2", "vote": "REAL", "severity": "BLOCKER", "own_repro": true}
{"candidate": "C3", "voter": "claude-1", "vote": "REAL", "severity": "BLOCKER", "own_repro": true}
{"candidate": "C3", "voter": "claude-2", "vote": "REAL", "severity": "BLOCKER", "own_repro": true}
{"candidate": "C4", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C4", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C8", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C8", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
```
