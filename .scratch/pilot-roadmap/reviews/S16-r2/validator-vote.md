# S16 round 2 — Validator vote (blind third voter)

- Role: validator. Generation `98decaceaa364371a8d1b0060e75ae5a`. Dispatch `S16-r2-validate`.
- Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/98decaceaa364371a8d1b0060e75ae5a/tree`; `git rev-parse HEAD` = `a98f08d3d0256daf459d4b1b8ad897703528531b` (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD).
- The product files of the tree equal `c67f52ec`. Range `b1220cd7..c67f52ec`.
- Inputs read:
  - `candidates.md` and the staged `inputs/`.
  - `harness/templates/voter.md` and `harness/REVIEW.md`.
  - Product code and tests in the tree.
- Not opened: vote, hunt, candidate-C*, plan-gate or result files; the isolation list; the hunters' probe directories. Every reproduction below is my own.
- Probes are in `/private/tmp/claude-501/s/551487739498/scratchpad/` (`c1/`, `client/`, `c6/`, `c7/`, `c8/`). All database work went through `dbtest_lock.sh --managed validator` (runs `validator-20261220010428-3130`, `validator-20261220010435-3695`, `validator-20261220010548-5781` and `validator-20261220010904-7574`). I did not rerun the full suite.

Summary: 8 candidates. REAL 8: C1 BLOCKER; C2 and C3 MAJOR; C4, C5, C6, C7 and C8 MINOR. NOT REAL 0. PRODUCT DECISION 0. Every candidate has its own root cause; I merged none. C7 and C8 restate sentences that the round 1 correction instructions (S16-R1-C7 and S16-R1-C5) asked for, so the round 1 instruction text is part of their cause.

---

## C1 — The supported-Python damage test has a decoder-dependent oracle: REAL, BLOCKER

**Severity.** BLOCKER, because the check fails ("BLOCKER: … or the check fails"):
- `tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable` fails on the managed validator environment, Python 3.14.9.
- `pyproject.toml:5` (`requires-python = ">=3.12"`) supports that interpreter, and `uv run --locked` selects it.
- The input is real: a committed test on the ordinary pytest and check path.

**Evidence (own reproduction).**
```text
$ dbtest_lock.sh --managed validator -- uv run --locked python -c "import sys; print(sys.version)"   -> 3.14.9
$ dbtest_lock.sh --managed validator -- uv run --locked python -B -m pytest -q -p no:cacheprovider tests/test_discovery_damage.py
E   Left contains 5 more items, first extra item: ('timezone', '[[[[[[[[[[[[[[[[[[[[[[[[', 'whole', 'AssertionError', ...
FAILED tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable
1 failed, 11 passed, 1 warning in 18.70s
# json.loads('['*d+']'*d) on each installed interpreter:
3.14.9: 5000 decoded, 10000 decoded | 3.14.0: 10000 decoded | 3.13.9: 10000 RecursionError | 3.12.12: 10000 RecursionError
# managed environments: 49 x version_info 3.12.12, 49 x version_info 3.14 (pyvenv.cfg); CI .github/workflows/checks.yml:36 uses 3.13
# own owner probe on 3.14.9 (run validator-20261220010548-5781), each field at depth 10,000:
python 3.14.9
timezone field field_unreadable True others_kept True commands_refuse ok
daily_at field field_unreadable True others_kept True commands_refuse ok
lookback_days field field_unreadable True others_kept True commands_refuse ok
daily_allowance field field_unreadable True others_kept True commands_refuse ok
keywords field field_unreadable True others_kept True commands_refuse ok
```

**Cause.**
- `field_cases()` (`tests/test_discovery_damage.py:67`) hard-codes `'whole'` for depth 10,000 ("the decoder refuses the whole value").
- On 3.12 and 3.13, `marked_loads` (`src/smi_ingestion/stored_json.py:55`) catches `RecursionError` and returns `DAMAGED` for the whole document. `document_view` (`src/smi_tasks/schedules/__init__.py:125`) then returns the whole-document unreadable value.
- On 3.14, the decode succeeds. `stored.bounded` (depth > `MAX_DEPTH` 32) then marks only that field, and the commands still refuse.
- The staged green run passed because it ran on an interpreter that refuses the decode.

**Note on the same class (no new candidate).**
- On 3.12 and 3.13 the product shows the WHOLE document as unreadable for one field nested 10,000 deep.
- S16-Q7 says "The three owner reads give a field-level 'unreadable' value for each damaged field and show all other fields normally". E24 lists "`document` nesting depth 10,000" among the damage forms with "each damaged field the D1 unreadable value". No decided point allows the whole-document result.
- So the `'whole'` oracle asserts the implementation's own reading on the older interpreters. The 3.14 result is the contract result.

**CORRECTION INSTRUCTION (C1). Class: the decode-depth boundary of the stored document. Layers: the reader and the test oracle.**
- **Behaviour to reach (binding: S16-Q7, AC14, E24, E98).**
  - On every supported interpreter (3.12, 3.13 and 3.14), a document field nested 10,000 deep reads as only that field unreadable, in DR1 (`owner.read`) and in DR2 (`read_configuration`). The other four fields read normally. DC1, DC2 (both directions), DC3 and the runtime tick still refuse with `schedule_state_unreadable` and write nothing.
  - The result must not depend on the recursion limit of `json.loads`.
  - The `route_authority` depth-10,000 rows (E24, E98) keep their current result: one field, read as unreadable.
- **Non-binding mechanism.**
  - Decode the stored `document` one top-level key at a time inside the schedule owner, for example `SELECT key, value::text FROM jsonb_each(document)`, then `marked_loads` on each value. A refused decode then marks only its key.
  - Another option is an iterative depth pre-check on the text before `json.loads`.
  - Keep `document_view`, `document_readable`, `stored.bounded` and `marked_loads` as the single predicates.
  - The `ast` structural test of `tests/test_discovery_damage.py` must still find only the two named plain loads.
- **Failing regression test to commit first.** In `tests/test_discovery_damage.py`, change the depth-10,000 entries of `field_cases()` from `'whole'` to `'field'`. The test is new in S16, so this is not a Risk-flags line.
  - Remove the `'whole'` branch, or keep it only for the oversized whole-document rows.
  - Input: each `DOCUMENT_KEYS` member set to `nested(10_000)` by SQL.
  - Expected: `view[name] == version[name] == UNREADABLE`, the other fields equal `config()`, `version == view`, and `commands_refuse` passes.
  - The test must fail at the head on 3.12.12 or 3.13.9 (the managed environment and CI) and pass after the fix on both 3.12 and 3.14.
  - If the fix lands on only one interpreter, also run the file on the other one through the wrapper.
- **Scope limits.**
  - Keep the D1 unreadable value, the read bound `MAX_DEPTH`, the whole-document rule above `DOCUMENT_BYTES`, the E12 row and every command refusal unchanged.
  - Do not lower the depth of the damage case below the decoder limit to pass the test.
  - Do not pin the interpreter in `pyproject.toml` as the fix.
- If the lead or the Answerer prefers to keep the whole-document result on 3.12 and 3.13, that is a PRODUCT DECISION against S16-Q7. The minimal fallback is then a test that accepts exactly the decoder-dependent outcome, both versions AC14-valid. I do not recommend this fallback.

---

## C2 — The explicit resend does nothing after an edit of an uncertain save: REAL, MAJOR

**Severity.** MAJOR.
- AC11 R3 says "The screen then offers only `discovery.command.checkSaved` and the resend of the same command (same `request_id` and body)". E108 says "only `checkSaved` and the resend show".
- The resend control shows (`discovery.mjs:220`) and the form stays editable (`discovery.mjs:266`). After any edit, the control sends nothing.
- The input is real: a lost command response, then an edit, then a click on the offered resend.
- I classify it MAJOR, not BLOCKER. The path needs a lost response first, writes nothing wrong, and `checkSaved` stays as a recovery. It is a wrong result on a reachable input that the contract covers.

**Evidence (own reproduction).** `node scratchpad/client/reducer-probe.mjs <tree>`:
```text
{"case":"C2 uncertain save -> edit -> resend","commandsBefore":1,"resendEffects":[],"uncertainKept":"r1","edited":55}
{"case":"C2 control: no edit -> resend","resend":[["command","r1",50]]}
{"case":"C2 edit during flight -> uncertain -> resend","effects":[["command","r1"]]}   <- only the original send; the resend gives nothing
```

**Cause.**
- `reduceForm` `resend` (`schedule-form.mjs:305-306`) calls `command(next, effects, next.uncertain.kind, …)`.
- For a save, that function sends only when `canonical(formDocument(next)) === canonical(next.uncertain.body.payload)` (`schedule-form.mjs:165`).
- The checker (`tests/client/schedule-form-check.mjs` 158-165) checks only that a command sent during uncertainty is the exact one. It never checks that a resend sends.

**CORRECTION INSTRUCTION (C2).**
- **Behaviour to reach (binding: AC11 R2, R3, R7, R9; E108; E91).**
  - The event `resend`, while `uncertain` is not null and `in_flight` is null, sends exactly the retained command: `requestId = uncertain.request_id` and `body = uncertain.body`. This holds for `save`, `activate`, `deactivate` and `tick`, whatever the current form document is.
  - `edited`, `texts` and `fields_touched` do not change.
  - After an `accepted` or `duplicate` receipt of that resend, R7 applies: the edits made since then stay, and the form stays dirty against the next DR1 read when they differ from it.
  - R9 stays: a resend of a save while `allowed` lacks `configure_schedule` sends nothing and shows `discovery.form.liveBlocksSave`. This is the existing gate at `schedule-form.mjs:158`.
  - The `save` event while uncertain keeps its rule. A save of the uncertain document resends; any other save starts nothing (E108, R3 last sentence).
- **Non-binding.**
  - Route `resend` past the document-equality test. For example, give `command()` a flag, or handle `resend` directly.
  - Keep the guard on a pending recovery read (`waiting` other than `check`) unless the lead decides otherwise.
- **Failing regression test to commit first.** In `tests/client/schedule-form.test.mjs`, add `R3, E108: an explicit resend after an edit sends the retained command and keeps the edit`.
  - Input: `initialForm` at version 1 (cap 50, all three actions); `save {requestId: 'r1'}`; `uncertain`; `edit {field: 'daily_allowance', value: '55'}`; `resend`.
  - Expected: exactly one `command` effect with `requestId === 'r1'` and a body deep-equal to the first r1 body (`expected_head` 1, payload cap 50). `uncertain === null`, `in_flight.request_id === 'r1'`, and `edited.daily_allowance === 55`.
  - Then `accepted {receipt: {status: 'saved', version: 2}}` and `loaded` (its read seq, version 2, cap 50). Expected: `isDirty === true` and `edited.daily_allowance === 55`.
  - Second case: the edit happens while the save is in flight, before `uncertain`. The expected result is the same.
- **Checker.**
  - In `tests/client/schedule-form-check.mjs`, add the positive R3 assertion. On `resend` with `before.uncertain !== null`, `before.in_flight === null`, no pending non-check recovery read, and (for a save) `before.allowed` holding `configure_schedule`, `effects` must hold that exact command.
  - Add a mutation that makes `resend` inert, and expect the checker to fail on it.
- **Scope limits.**
  - Change only the `resend` path of `schedule-form.mjs`, the checker and the new test.
  - Keep the event alphabet, the default budget, E74 and E77, the E90 `release` rule and every server route unchanged.

---

## C3 — A reverted in-flight edit is replaced by the next DR1 read: REAL, MAJOR

**Severity.** MAJOR.
- AC11 R7 says "The form is clean only when `edited` equals the stored document of the next DR1 read; an edit made during the command stays". E75 says "the form stays dirty with the later edit".
- An explicit operator value is silently replaced. REVIEW names this as the first costly failure.
- The input is real: the fields stay enabled during a command.
- I classify it MAJOR, not BLOCKER. It needs the specific edit back to the pre-save value inside the window between the send and the next DR1 read.

**Evidence (own reproduction).** `node scratchpad/client/reducer-probe.mjs <tree>`:
```text
{"case":"C3 revert during save, accepted","beforeRead":50,"afterRead":55,"text":55,"stored":55,"dirty":false}
{"case":"C3 revert during save, duplicate","beforeRead":50,"afterRead":55,"text":55,"stored":55,"dirty":false}
{"case":"C3 control third value","afterRead":60,"dirty":true}
{"case":"C3 timer DR1 before receipt","inFlight":"save","afterRead":55,"dirty":false}
```

**Cause.** `apply()` (`schedule-form.mjs:133`) calls the form clean when `edited` equals the PREVIOUS stored document, then replaces `edited` (line 138). The checker checks R7 only at the receipt event (`schedule-form-check.mjs:145-147`).

**CORRECTION INSTRUCTION (C3).**
- **Behaviour to reach (binding: AC11 R7, R1, S16-G3; E75, E107).**
  - Scope: an edit made after a save was sent, while it is in flight, uncertain, or between its `accepted` or `duplicate` receipt and the first DR1 read applied after that receipt.
  - A DR1 read never replaces such an edit, whether it is the read after the receipt or a timer, focus or shared read during the command.
  - For that read, the form is clean only when `canonical(edited) === canonical(<document of that read>)`. Otherwise `edited`, `texts` and `fields_touched` stay, and the form is dirty.
  - All other R1 behaviour stays: a clean form with no edit since the send takes the read; R6 applies; R7 sets `base_version` to the receipt version.
  - The class covers every document field: `timezone`, `daily_at`, the integer fields, keyword `key`, `query` and `subject_ids`, and add or remove of a row.
- **Non-binding.**
  - Record the fact "edited since the send" in the reducer state, for example on `edit`, `addKeyword` and `removeKeyword` while `in_flight` or `uncertain` is set or a post-receipt read is pending. Use it in `apply()`.
  - Applying the same guard to edits during `activate`, `deactivate` and `tick` is optional.
- **Failing regression test to commit first.** In `tests/client/schedule-form.test.mjs`, add `E75, R7: an edit back to the stored value during a save stays after the next DR1 read`.
  - Input: `initialForm` at version 1 (cap 50); `edit daily_allowance '55'`; `save r1`; `edit daily_allowance '50'`; `accepted {receipt: {status: 'saved', version: 2}}`; `loaded` (seq of the read effect, version 2, cap 55).
  - Expected: `edited.daily_allowance === 50`, `fieldText(state, 'daily_allowance')` shows 50, `isDirty === true`, and `base_version === 2`.
  - Same for a `duplicate` receipt.
  - Same for `readStarted` plus `loaded` (version 2, cap 55) while the save is still in flight.
- **Checker.**
  - In `schedule-form-check.mjs`, add the R7 oracle at `loaded`. When an edit was made after the send of a save, and the applied read's document differs from `before.edited`, then `after.edited` equals `before.edited`.
  - The default alphabet already holds both edits (equal and different), `save`, `accepted` and the timer read. Add a mutation that restores the old clean test, and expect the checker to fail on it.
- **Scope limits.**
  - Change only `apply()` and the state it needs, the checker and the new test.
  - Keep `release`, the recovery-read rules of S16-R1-C1, the alphabet, the default budget and the existing E75 test (a third value) unchanged.

---

## C4 — An unrelated keyword edit hides the stored line-break note: REAL, MINOR

**Severity.** MINOR.
- AC11 Field round trip says "A stored subject that holds U+000A shows with the row note `discovery.form.subjectLineBreak`; it changes only when the user edits that field". E97 says "`"a\nb"` shows `discovery.form.subjectLineBreak`".
- The note disappears although that subject field was not edited.
- The input is real but rare: a subject with an embedded newline, admitted by the owner `configure`.

**Evidence (own reproduction).** `node scratchpad/client/screen-probe.mjs`, the real `mountDiscovery` with the test harness of `tests/client/discovery.test.mjs`:
```text
{"case":"C4 initial","note":true}
{"case":"C4 add another row","note":false,"subject":["a\nb"]}
{"case":"C4 edit query only","noteRightAfterEdit":true,"noteAfterRevalidation":false,"subject":["a\nb"],"touched":["keywords"]}
```

**Cause.**
- Every keyword edit, add and remove records the single touched name `keywords` (`schedule-form.mjs:216`, 290, 296).
- `renderForm` hides the note of every row when that name is present (`discovery.mjs:307`). The subject value itself stays unchanged.

**CORRECTION INSTRUCTION (C4).**
- **Behaviour to reach (binding: AC11 Field round trip; E97).**
  - A row shows `discovery.form.subjectLineBreak` exactly while the subject list of that row still holds a subject with U+000A. That is the stored value, because the user did not edit that subject field.
  - An edit of the key or query of any row, of another row's subject, or an add or remove of a row, does not hide the note of an unedited subject field.
  - An edit of that subject field ends the note, because the edited value splits at U+000A.
  - After a remove, the note follows its row, not the index.
- **Non-binding.** Decide the note from the edited row itself, for example `plain(keyword) && keyword.subject_ids.some(s => typeof s === 'string' && s.includes('\n'))`, instead of from `fields_touched` and the stored row at the same index.
- **Failing regression test to commit first.** In `tests/client/discovery.test.mjs`, add `E97: the subject line-break note stays when another field or row changes`.
  - Input: DR1 `current.document.keywords = [{key: 'k1', query: 'aster', subject_ids: ['a\nb']}]`.
  - (a) Click `addKeyword`. Expected: `[data-discovery-line-break="0"]` present.
  - (b) Type the row 0 query `changed`, then `revalidate()`. Expected: the note is present and `form.edited.keywords[0].subject_ids` deep-equals `['a\nb']`.
  - (c) Type the row 0 subject field `a`, then `revalidate()`. Expected: the note is absent.
- **Scope limits.**
  - Change only the note condition in `discovery.mjs` (and the reducer only if the chosen mechanism needs it).
  - Keep the E97 round trip, the `formDocument` output, the subject split rule and the existing E97 test unchanged.

---

## C5 — A DR1 `current` that is the unreadable marker crashes the form: REAL, MINOR

**Severity.** MINOR. This is the cap for synthetic input.
- AC10 says "Null, unreadable, wrong type and unknown code each have a catalog text". AC14 requires that reads of damaged stored values stay total.
- The marker reaches `data.current` only when a tampered oversized `route_authority` pushes DR1 over the reply budget. `reply._fit` (`src/smi_review/decisions/reply.py:149`) can replace the top-level `current` slot.
- No file in the tree and no documented path writes such an authority. The input is synthetic.

**Evidence.**
- Server side: I read the code of `_fit` and `_slots` (`current` is a top-level slot). For the DR1 envelope with the tamper I rely on the hunter's database probe. I did not rerun it.
- Client side (own reproduction), with the reducer exports and the real screen:
```text
{"case":"C5 current = unreadable marker","edited":"undefined","fieldText":"TypeError: Cannot read properties of undefined (reading 'timezone')",
 "fieldErrors":"TypeError: Cannot read properties of undefined (reading 'lookback_days')","formDocument":"ok",
 "edit":"TypeError: Cannot set properties of undefined (setting 'daily_at')"}
{"case":"C5 DR1 current marker","errors":[],"formEdited":"undefined",...}
C5 fieldText on the screen form: TypeError: Cannot read properties of undefined (reading 'timezone')
C5 shown input values: ["","","",""]
C5 typing in daily_at: ["TypeError: Cannot set properties of undefined (setting 'daily_at')"]
```
- The render error is swallowed by the `.catch` of `freshness.mjs:104`. The screen keeps empty stale inputs, shows no unreadable text, and every edit throws.

**Cause.** `storedOf` (`schedule-form.mjs:60-61`) reads `read.current.document` for every non-null `current`.

**CORRECTION INSTRUCTION (C5).**
- **Behaviour to reach (binding: AC10 total display, AC14).**
  - When DR1 `current` is not a plain object, as with the D1 unreadable value `{state: 'unreadable', code: 'schedule_value_unreadable'}`, these do not throw: `initialForm`, `reduceForm` (`loaded`, `edit`, `save`, `loadCurrent`), `fieldText`, `fieldErrors` and `formDocument`, and `renderForm` in `discovery.mjs`.
  - The form shows `discovery.form.unreadable`, `formDocument` returns null, and no DC1 is sent.
  - The other D1 panels render.
- **Non-binding.** Treat such a `current` like the existing E12 path, where its document is the D1 unreadable value. Or map it to a document whose five fields are the unreadable value, so the existing per-field notes (`discovery.mjs:286`, 294) render.
- **Failing regression test to commit first.**
  - In `tests/client/schedule-form.test.mjs`, add `AC10, AC14: a DR1 current that is the unreadable value gives a form that renders and sends nothing`.
    - Input: `initialForm({version: 1, current: {state: 'unreadable', code: 'schedule_value_unreadable'}, defaults: <defaults>, allowed_actions: [all three]})`, then the same read as a `loaded` event on a clean form, then `edit daily_at '10:00'` and `save {requestId: 'r'}`.
    - Expected: no exception, and `formDocument(state) === null`. The save gives no `command` effect.
  - In `tests/client/discovery.test.mjs`, mount with that DR1. Expected: an element `[data-discovery-unreadable]` exists and the activation panel renders.
- **Scope limits.** Client only. Keep `reply._fit`, the reply budget rule and every server read unchanged.

---

## C6 — The retained Python `configure` changes its first refusal: REAL, MINOR

**Severity.** MINOR.
- AC1 says "The owner `configure` does not change". E43 says "behaviour and stored rows as at `5967f3cb`".
- The refusal code for one input changes. The input is real but rare: an unknown timezone together with an invalid keyword, through the public Python `configure`.

**Evidence (own reproduction).** `python -I -B scratchpad/c6/probe.py`, which runs `ScheduledDiscovery._validate`, the first step of `configure` (`__init__.py:228`), against base and head. `_validate` at `5967f3cb` equals the base.
```text
== base                                          == head
Mars/Base + bad key    : invalid_keyword_schedule_timezone   | invalid_keyword_schedule
Mars/Base + blank query: invalid_keyword_schedule_timezone   | invalid_keyword_schedule
Mars/Base + no subjects: invalid_keyword_schedule_timezone   | invalid_keyword_schedule
UTC + each             : invalid_keyword_schedule            | invalid_keyword_schedule
```
- DC1 does not depend on this order. `configuration_command` (`src/smi_review/schedule_reads.py:149-162`) checks keywords before the timezone itself (S16-G2) before `save_settings` runs.

**CORRECTION INSTRUCTION (C6).**
- **Behaviour to reach (binding: AC1, E43, the definitions "The owner `configure` keeps its zone rule at `5967f3cb`").**
  - `configure` (both `live=False` and `live=True`) refuses in the order of `5967f3cb`:
    1. The document shape, `timezone` not a string, `daily_at`, `lookback_days`, `daily_allowance`, and `keywords` not a list or more than 10 entries → `invalid_keyword_schedule`.
    2. Then the zone → `invalid_keyword_schedule_timezone`.
    3. Then each keyword rule (item shape, key, query, subjects, duplicate key or normalized query) → `invalid_keyword_schedule`.
  - DC1 keeps the S16-G2 order through `configuration_command`, and E106 stays unchanged.
- **Non-binding.**
  - Restore the two-step order in `ScheduledDiscovery._validate`: the top-level fields and the keyword list type and count, then `readable_zone`, then `keywords_valid`. The order seen by a direct Python `save_settings` caller then follows, which the contract does not fix.
  - `document_readable` uses only the boolean.
  - Keep `readable_zone` as the zone predicate.
- **Failing regression test to commit first.** In `tests/test_discovery_owner.py` (new in S16, so not a Risk-flags line), add `test_e43_configure_keeps_its_refusal_order_for_an_unknown_timezone_and_an_invalid_keyword`.
  - Input: `scheduled(...)` owner; `configure(config(timezone='Mars/Base', keywords=[<keyword with key 'A!'>]), HUMAN, expected_version=0)`. Same with a blank query, and with `subject_ids: []`.
  - Expected: `EvidenceError('invalid_keyword_schedule_timezone')` each time, and no row.
  - Control: the same body through DC1 gives 400 `invalid_keyword_schedule`.
- **Scope limits.**
  - Do not edit `tests/test_schedules.py` or another existing test file (S16-Q10b).
  - Keep the DC1 parser order, `field_valid`, `keywords_valid` and the stored rows unchanged.

---

## C7 — The DR3 "newest 20 instances" prose misstates the running-first selection: REAL, MINOR

**Severity.** MINOR (doc drift that misstates behaviour).
- AC2 says DR3 is "the `RuntimeStore.health(now)` projection", and E14 says "20 instances, the 2 running first (owner rule)".
- The owner keeps every running instance first and has no hard cap of 20 while more than 20 run (`src/smi_runtime/store.py:149`, `(running + others)[:max(INSTANCE_LIMIT, len(running))]`).
- The input is real: separate `smi-runtime run` processes.

**Evidence (own reproduction).** `python -I -B scratchpad/c7/probe.py`: the real `RuntimeStore.health` with the connection stubbed, and rows in the `_INSTANCES_SQL` order (`started_at DESC`).
```text
21 running: instances=21 running=21 first=run-0 last=run-20
20 newer stopped + 1 older running: instances=20 running=1 first=old-running last=new-stopped-18
```

**Instances.**
- `docs/local-review.md:402`: "The newest 20 instances of `smi-runtime run`".
- `src/smi_runtime/AGENTS.md:15`: "beside the newest 20 instances". My round 1 instruction for S16-R1-C7 asked for this phrase.
- `docs/user-guide.md:131` names running-first correctly. Its "up to 20" is pre-existing and not part of this candidate.

**CORRECTION INSTRUCTION (C7).**
- **Behaviour to reach (binding: AC2, E14).** Both sentences describe the owner rule:
  - every running instance first;
  - then the newest other (stale or stopped) instances, up to 20 in total;
  - more than 20 running instances all stay listed;
  - `instance_count` counts every instance, and `instances_truncated` is `instance_count > len(instances)`.
- **Failing regression test to commit first.** In `tests/test_discovery_docs.py` (new in S16), add `test_dr3_docs_state_the_running_first_instance_rule`.
  - Input: the DR3 row of `docs/local-review.md` and `src/smi_runtime/AGENTS.md`.
  - Expected: neither text contains `newest 20 instances`, and each text names the running instances first (for example, it contains `running`).
- **Scope limits.**
  - Docs only. Keep the substrings `instance_count` and `RuntimeStore.instance_count()` required by `tests/test_discovery_docs.py:38` and :128.
  - `src/smi_runtime/AGENTS.md` is protected: list the change for the sign-off pack.
  - Do not change `RuntimeStore.health`.

---

## C8 — The DC3 retry sentence promises no new occurrence: REAL, MINOR

**Severity.** MINOR (doc drift that misstates behaviour).
- `docs/local-review.md:422` says "A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day)".
- The definitions say "DC3 is idempotent by day and keyword (owner rule); its `request_id` is required and not stored". E110 separates `before_daily_at` from a later tick that creates work.
- The input is real: a DC3 before the due time, then a retry after it on the same day.

**Evidence (own reproduction).** A database probe through `dbtest_lock.sh --managed validator`, run `validator-20261220010904-7574`. It uses the owner `tick(WORKER, readable_mode=True)` (the DC3 owner call) with a UTC schedule due 09:00 and an injected clock.
```text
C8 2026-10-04T08:59:00+00:00 created 0 reason before_daily_at
C8 2026-10-04T09:00:00+00:00 created 1 reason None
C8 2026-10-04T09:01:00+00:00 created 0 reason already_created_today
```

**Instances.**
- `docs/local-review.md:422`. My round 1 instruction for S16-R1-C5 asked for this sentence.
- `tests/test_discovery_docs.py:121-122` asserts the exact sentence, so the test pins the wrong text.
- The parenthetical also fails for `no_keywords`.

**CORRECTION INSTRUCTION (C8).**
- **Behaviour to reach (binding: the definitions "DC3 is idempotent by day and keyword (owner rule)", AC4, E17, E110).** The sentence says:
  - DC3 creates at most one occurrence for each keyword and accounting day;
  - a retry creates only the occurrences that are due and not yet recorded, so a retry after the due time can create work that an earlier `before_daily_at` tick did not;
  - a tick that creates nothing returns its `no_occurrence_reason` (`no_keywords`, `before_daily_at` or `already_created_today`).
  - Keep "DC3 requires its `request_id` and does not store it".
- **Failing regression test to commit first.** In `tests/test_discovery_docs.py`, change `test_d1_docs_dc3_receipt_is_acknowledged_only` (new in S16). Assert that the text no longer contains `with no new occurrence (`already_created_today` on the same day)` and that it contains `before_daily_at`. Keep its other assertions.
- **Scope limits.** Docs and that test only. Keep the AC16 phrases, the DC3 table row (`acknowledged` only) and the replay sentence naming DC1 and DC2. Do not change tick semantics.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
