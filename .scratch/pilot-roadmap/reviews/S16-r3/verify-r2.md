# S16 round 3: verification of the round 2 corrections (C1, C2, C3)

Tree: `0b1e4925` (product head `4fc773fc`). Correction commits: `59bab723`, `6cb903ba` (C1); `6ac496ff`, `3b5a1eab` (C2); `dd9cf6d8`, `4fc773fc` (C3).
Probes: `scratch-verify/` next to this file. Every probe imports the real module by its absolute path. Python ran only through
`dbtest_lock.sh --managed review -- uv run --locked --python 3.1x ...`. The tree was not changed (`git status --short` is empty after the runs).

| Item | Verdict |
|---|---|
| C1: a document field nested 10,000 deep is field-level unreadable on 3.12, 3.13 and 3.14 | **FIXED** |
| C2: the explicit `resend` sends the retained command and keeps the edits | **FIXED** |
| C3: an edit made after a save was sent is never replaced by a later DR1 read | **PARTIAL**: two instances remain on real user paths, and the checker oracle has the same gap as the reducer |

---

## C1: FIXED

### All decodes of stored schedule jsonb (`git grep`)

The jsonb columns are `keyword_schedule_configurations.document`, `.route_authority` and `keyword_schedule_occurrences.context`
(`src/smi_tasks/schedules/schema.sql:11,17,30`). `git grep -n -E "keyword_schedule_occurrences|keyword_schedule_configurations|scheduled_post_admissions" -- 'src/*.py' 'tools/*.py'` finds them only in `src/smi_tasks/schedules/`. No other module of `src` or `tools` selects these tables; `smi_review/schedule_reads.py` calls only the owner.

| Site | Decoder at `4fc773fc` | Binding path |
|---|---|---|
| `__init__.py:299-308` `_command` (saved request, `_VERSION_SQL` current) | cursor `set_json_loads(bounded_loads, …)` | DC1, DC2 |
| `__init__.py:378-383` `read` (`_VERSIONS_SQL`, `_OCCURRENCES_SQL`) | cursor `bounded_loads` | DR1 |
| `__init__.py:408` `read_configuration` | cursor `bounded_loads` | DR2 |
| `__init__.py:426` `read_occurrence` | cursor `bounded_loads` | DR1 occurrence |
| `__init__.py:467-474` `tick` (`document::text`, `route_authority::text`, then `bounded_loads`) | `bounded_loads` | DC3, runtime tick |
| `allowance.py:127-128` `ScheduledPostAllowance.read` fallback | cursor `bounded_loads` | DR1 `daily_allowance` |
| `__init__.py:175` `require_occurrence` (`SELECT *`, `context`) | plain driver `json.loads` | not binding (exempt) |
| `allowance.py:48,58` `ScheduledPostAllowance.admit` (`SELECT *`, `context`; `document` and `route_authority` only when no day row exists) | plain driver `json.loads` | not binding (exempt) |

- The two plain loads are the exemptions that the C1 instruction keeps ("the `ast` structural test … must still find only the two named plain loads"). They are listed in `tests/test_discovery_damage.py:210-212`.
- They are still decoder-dependent. My probe shows that `json.loads` refuses a 10,000-deep value on 3.12/3.13 and decodes it on 3.14. Each one needs an SQL tamper: `require_occurrence` reads the context that its own tick transaction wrote. The `admit` document decode runs only for a legacy occurrence whose day has no row, because every save and tick calls `configure_day`.
- They are outside DR1, DR2, DC1–DC3 and the runtime tick. **Not counted against C1.**
- `marked_loads` is now named only in `stored.py`. The test at `tests/test_discovery_damage.py:281` checks this.

### Mechanism (`src/smi_tasks/schedules/stored.py:20-24,128-159`)

- `bounded_loads` scans the text with the tokenizer `"…"|[\[\]{}]`, so a bracket inside a string is not counted. It changes each container that opens at depth `DECODE_DEPTH + 1` (65) to `NaN`, and `marked_loads` then decodes `NaN` as `DAMAGED`.
- The decoder therefore never gets more than 64 levels, on any interpreter.
- `DECODE_DEPTH` (64) is greater than `MAX_DEPTH` (32). So each truncated field is still deeper than 32 and fails `bounded`, which makes it unreadable through the unchanged predicates `document_view`, `document_readable`, `authority_view` and `configuration_mode`.
- Text that is not balanced or not UTF-8 goes to `marked_loads` unchanged and becomes `DAMAGED`.

### Probe `scratch-verify/c1_probe.py` (no database)

The probe covers each `DOCUMENT_KEYS` field as a list and as an object at depths 31, 32, 33, 63, 64, 65, 66, 1,000, 5,000, 9,937, 9,938, 10,000, 16,000 and 100,000 (140 cases). It also covers `keywords[0].subject_ids` at depths 10,000 and 16,000, and `route_authority` as a list, an object and `{"route":…,"x":<list>}` at depths 32 to 100,000. Literal output (the same on each interpreter except the last-but-four line):

```
python 3.12.12 DECODE_DEPTH 64 MAX_DEPTH 32
document field cases 140 not field-only-unreadable or readable: {}
keywords.subject_ids depth 10000 -> keywords unreadable: True others intact: True
keywords.subject_ids depth 16000 -> keywords unreadable: True others intact: True
route_authority list-in-object 10000 mode unreadable view unreadable True bounded False
route_authority object 10000 mode unreadable view unreadable True bounded False
route_authority list 100000 mode unreadable view unreadable True bounded False
whole doc list 10000 -> True
marked_loads(10_000 field) is DAMAGED (whole): True      <- 3.12.12 and 3.13.9; "False" on 3.14.9 (the old decoder dependence)
tricky string preserved: True
unbalanced -> DAMAGED | not json -> DAMAGED
memoryview ok: True
```

- The same output came from 3.13.9 and 3.14.9: `document field cases 140 … {}`, and every `route_authority` row was `mode unreadable view unreadable True`.
- The depth rule holds for each document field, for objects as well as lists, and for `route_authority`. The `route_authority` result is unchanged from before the fix: one field, read as unreadable (E24, E98).

### Database test on each interpreter (through the wrapper)

`uv run --locked --python 3.1x pytest -q -p no:cacheprovider tests/test_discovery_damage.py`:

```
3.12: 15 passed, 1 warning in 28.33s
3.13: 15 passed, 1 warning in 20.37s
3.14: 15 passed, 1 warning in 17.23s
```

- The oracle (`tests/test_discovery_damage.py:64-72,97-114`) has no `'whole'` branch. Each of the 82 cases asserts `view[name] == version[name] == UNREADABLE`, the other four fields equal to `config()`, and `version == view`. It then runs `commands_refuse`: DC1, DC2 offline and live, DC3 `readable_mode` and the runtime tick, each refused with no row changed.
- Depths 10,000 and 16,000 are included. This covers the binding on all three interpreters and does not depend on the decoder.

---

## C2: FIXED

- **Code.** `reduceForm` `resend` at `schedule-form.mjs:326-327` calls `command(…, true)`. In `command` (`:169-187`), `same` is true when `resend` is set (`:178`), so the document comparison is skipped. `send(…, id, body, true)` (`:184`) sends `uncertain.request_id` and `uncertain.body` and keeps `edited_since_send`.
- **Gates.** R9 still applies before the resend (`:171-175`). The pending recovery-read guard (`:170`) is kept, as the instruction allows. A `save` event while uncertain still compares the document (`:178`).
- **Screen.** `discovery.mjs:220` dispatches `{type: 'resend'}`. `:167-172` reuses one `api.command` handle per request ID.

### Probe `scratch-verify/c2c3_probe.mjs`

The probe covers each kind (`save`, `activate`, `deactivate`, `tick`) in 6 states: an edit after `uncertain`, an edit in flight, a check that failed, a check pending, `addKeyword` + `removeKeyword`, and an invalid integer text. 24 of 24 cases print `OK exact resend, edits kept`: one command effect with `requestId 'r1'` and a body deep-equal to the retained body, `edited` unchanged, `in_flight.request_id === 'r1'` and `uncertain === null`. Other lines:

```
R9 save resend while live: no resend discovery.form.liveBlocksSave
E108 other commands while uncertain: [ 'r1' ]
```

On the pre-fix reducer `6cb903ba` (`scratch-verify/c2c3_probe_pre_r2fix.mjs`), the 6 `save` cases print FAIL. The fix closes all of them.

### Checker

The positive R3 oracle is at `schedule-form-check.mjs:165-173`. Its gate is `uncertain`, no command in flight, no pending recovery read other than a check, and `configure_schedule` for a save. Extra mutants (`scratch-verify/mutants.mjs`, committed checker, depth 7, `firstOnly`):

```
resend sends the current form document: CAUGHT R3: the resend did not send the retained command | save > editDifferent > lostRequest > resend
resend resets edited_since_send: CAUGHT R7: a DR1 read replaced an edit made after the send | save > editEqual > timerRead > bSaveDifferent > lostRequest > resend > serve > loaded
resend reloads the stored document into the form: CAUGHT R3: the resend changed the edits | editDifferent > save > lostRequest > resend
```

`resend` is in the alphabet (budget 1). The committed mutant "R3: the resend is inert" is in `schedule-form.test.mjs` `ROUND2_MUTANTS`.

---

## C3: PARTIAL

### What is fixed

- **Code.** The state fact `edited_since_send` is set to `false` at each new send (`schedule-form.mjs:128`) and to `true` by `edit`, `addKeyword` and `removeKeyword` (`:230,310,317` via `markEdited`). While it is true, `apply` (`:141-143`) treats the form as clean only when `edited` equals the read document.
- **Instruction cases (probe).**

```
instruction case (accepted)   {"cap":50,"dirty":true,"base":2,"stored_v":2,...}
instruction case (duplicate)  {"cap":50,"dirty":true,"base":2,"stored_v":2,...}
```

- On `6cb903ba` the same input gives `"cap":55,"dirty":false`.
- The unit tests `REVERT_ROWS` cover `timezone`, `daily_at`, both integer fields, keyword `key`, `query` and `subject_ids`, and an added or removed row.
- The extra mutants are all caught by the committed checker:

```
an edit while uncertain is not recorded: CAUGHT R7 … | save > timerRead > bSaveDifferent > lostRequest > editEqual > serve > loaded
an edit while in flight is not recorded: CAUGHT R7 … | save > editEqual > timerRead > bSaveDifferent > serve > loaded
a receipt clears the fact: CAUGHT R7 … | editDifferent > save > editEqual > apply > accepted > serve > loaded
```

### Remaining instance A (NOT FIXED): another command between the receipt and the first applied DR1 read ends the fact

- **Rule.** The binding scope includes an edit made "between its `accepted` or `duplicate` receipt and the first DR1 read applied after that receipt", and says "a DR1 read never replaces such an edit".
- **Cause.** `send` (`:128`) sets `edited_since_send = false` for any new command. If the operator sends `tick`, `activate`, `deactivate` or another `save` after the receipt and before the post-receipt read is applied, the fact is erased.
- **Result.** The post-receipt read then finds `edited == stored(v1)` (`unchanged`, `:142`) and replaces the edit.

Probe output (stored v1 cap 50; edit 55; save r1; accepted v2; edit back to 50; another command; the post-receipt read v2 cap 55):

```
  after edit back (tick)        {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":null,"uncertain":null,"ess":true}
  after tick sent               {"cap":50,"dirty":false,"base":2,"stored_v":1,"in_flight":"r2","uncertain":null,"ess":false}
  post-receipt DR1 v2 cap 55 -> {"cap":55,"dirty":false,"base":2,"stored_v":2,"in_flight":"r2","uncertain":null,"ess":false}
  (same result for activate, deactivate and save)
  readFailed, edit back, tick, tick receipt, its DR1 v2 -> {"cap":55,"dirty":false,"base":2,"stored_v":2,...}
```

- **Save case.** For `save`, the second save carries the reverted edit as its payload. The edit is still replaced on the form while r2 is in flight. If r2 then gets `conflict` or `refused`, the value 50 is lost: the conflict keeps `edited` = 55, and "keep mine" would send 55.
- **Input is real.**
  - `discovery.mjs:331` computes `busy` as `in_flight || uncertain || waiting`. A pending post-receipt read is not `waiting`, so the tick, activation and save buttons are enabled while that read is in flight.
  - The `readFailed` variant shows that the window stays open until the next successful revalidation (the fact is not cleared by a failed read). This is a documented event path (`discovery.mjs:160,650`), not only a short race.
- **Pre-existing behaviour.** The same output comes from `6cb903ba`. This is a residual instance of the accepted class, not a new regression.

### Remaining instance B (NOT FIXED): a timer, focus or shared read started during the command and applied after the receipt ends the fact

- **Rule.** "A DR1 read never replaces such an edit, whether it is the read after the receipt or a timer, focus or shared read during the command."
- **Cause.** `apply` clears the fact at the first applied read with no command in flight or unknown (`:144`). It does not check whether that read started before the receipt, and it accepts a read whose version is below the receipt version: the older-read test (`:139`) compares with `stored.version`, which the receipt does not move.
- **Sequence.**
  1. A timer read T1 starts during the save.
  2. The owner serves T1 before r1 commits (v1, equal to the reverted edit).
  3. T1 arrives after the receipt. It is "the first applied read" and makes the form clean, with `base_version` going back from 2 to 1 (contrary to R7 "`base_version` = the receipt version").
  4. The real post-receipt read then replaces the edit.

```
  after receipt v2                   {"cap":50,"dirty":false,"base":2,"stored_v":1,...,"ess":true}
  T1 (v1, served pre-commit) applied {"cap":50,"dirty":false,"base":1,"stored_v":1,...,"ess":null}
  post-receipt read v2 cap 55 ->     {"cap":55,"dirty":false,"base":2,"stored_v":2,...,"ess":null}
```

- **Input is real but depends on timing.** The freshness timer or focus revalidation runs during a save (`discovery.mjs:644-657`). Its response arrives after the DC1 response while the owner served it before the commit. The contract alphabet models this order ("DR1 timer or focus read ×2, each with an older or a newer response order"). The same output comes from `6cb903ba`.

### The checker does not test the binding rule for A and B (its oracle copies the reducer boundary)

- **Default run.** `node tests/client/schedule-form-check.mjs` gives `{"states":2052837,"violations":{}}` (9 min 52 s).
- **Why A and B pass.** The model fact `phase` is reset at every new command (`schedule-form-check.mjs:206`: `if (before.uncertain === null) w.phase = {edited: false};`). It ends at the first applied read with no open command (`:133`). These are exactly the reducer boundaries, so the R7 oracle (`:130-132`) cannot see instances A and B.
- **The states are inside the budget.** I copied the checker to scratch and changed only the model boundary (`scratch-verify/make_variants.mjs`, `run_variant.mjs`; the reducer is the real one):
  - Variant A: a new command does not reset a fact that already holds an edit.
  - Variant B: the fact ends only at a read whose sequence number is at or above the post-receipt read.

```
{"variant":"check-variant-A.mjs","depth":6,"states":67769,"violations":{"R7: a DR1 read replaced an edit made after the send":1}}
  editDifferent > save > editEqual > apply > accepted > save > serve > loaded
{"variant":"check-variant-B.mjs","depth":7,"states":365192,"violations":{"R7: a DR1 read replaced an edit made after the send":1}}
  editDifferent > save > editEqual > timerRead > serve > apply > accepted > loaded > serve > loaded
```

Both counterexamples use only the default alphabet and budget: depth at most 8, `save` ×2, `editEqual` ×1, `editDifferent` ×1, `timerRead` ×1. The gap is in the oracle, not in the budget or the alphabet.

- **Against the instruction.** The C3 instruction gives the oracle as "When an edit was made after the send of a save, and the applied read's document differs from `before.edited`, then `after.edited` equals `before.edited`", with no end at a new command. The committed oracle adds the reducer's end conditions.
- **Alphabet limits (not defects).** The checker alphabet has `edit` of `daily_allowance` only. `addKeyword` and `removeKeyword` are not in the contract alphabet; the per-field unit tests `REVERT_ROWS` cover them.

### Adjacent point (for the lead; I do not count it in the verdict)

- **Behaviour.** The reducer also ends the fact at `conflict` and `refused` (`:343,350`; the module doc at `:22-25` says so). After "edit 55, save, edit back to 50, `conflict`", a timer read v2 (cap 70) replaces the 50 with 70 while the save conflict stays open and still offers load current and keep mine:

```
  conflict then timer read v2 cap 70 -> {"cap":70,"dirty":false,"base":2,"stored_v":2,...}
    conflict still open: {"kind":"save","current_version":2,"read":"idle"}
```

- **Rule question.** By the literal C3 scope ("an edit made … while it is in flight … a DR1 read never replaces such an edit") and R4 ("`conflict` keeps `edited`"), this can be in scope. By S16-G3 and R1, the form is clean, because its values equal the stored v1 document. The same output comes from `6cb903ba`. This is a question of intent, not a confirmed defect.

### Side observation (outside C2 and C3)

In instance A with `activate` or `deactivate`, the DC2 body takes `expected_head = stored.version` (`schedule-form.mjs:116`), which is still 1 before the post-receipt read, while the owner is at 2. So an activation sent in this window gets a head conflict. This is pre-existing and is not part of C2 or C3.

## Committed client tests at the head

- `node --test tests/client/schedule-form.test.mjs`: `tests 70, pass 70, fail 0`. This includes the C2 and C3 regression tests and the two `ROUND2_MUTANTS`.
- `node tests/client/schedule-form-check.mjs` (default budget): `states 2052837, violations {}`.

## Files

- `scratch-verify/c1_probe.py`: bounded decode and depth rule per field and `route_authority` (run on 3.12.12, 3.13.9, 3.14.9).
- `scratch-verify/c2c3_probe.mjs`: C2 resend matrix, C3 instruction cases, instances A and B, the adjacent conflict and refused point.
- `scratch-verify/c2c3_probe_pre_r2fix.mjs` and `schedule-form.6cb903ba.mjs`: the same probe on the reducer before the fix.
- `scratch-verify/mutants.mjs`: 6 extra C2 and C3 mutants against the committed checker (all caught).
- `scratch-verify/make_variants.mjs`, `check-variant-A.mjs`, `check-variant-B.mjs` and `run_variant.mjs`: the checker with the binding boundary, which finds A and B in the default budget.
