# S16 round 3: Validator votes and correction instructions

- role: validator
- generation: 83d1d722c3d34ec2a50ee5505532fd2f
- dispatch_id: S16-r3-validate
- Activation:
  - `pwd`: /Users/makinarocks/smi-h2/sources/validator/83d1d722c3d34ec2a50ee5505532fd2f/tree
  - `git rev-parse HEAD`: 0b1e4925f3b3f6b772daab64cfce48deee7e410a (equals the pinned SHA)
  - `git branch --show-current`: empty (detached HEAD)
- Product files equal 4fc773fc.
- Probes are in `/private/tmp/claude-501/s/061469082662/scratchpad/r3/`: `c1.mjs`, `c2.mjs`, `c6.mjs`, `c7.py`, `c8.mjs` and `test_r3_probe.py` (C3, C4).
- Managed runs:
  - `validator-20261220052455-79233`: C3 and C4 on PostgreSQL, Python 3.14, macOS.
  - `validator-20261220052617-80136`: C7, no database use.
- I ran no full suite.

| ID | Vote | Severity | own_repro |
|---|---|---|---|
| C1 | REAL | MAJOR | yes |
| C2 | REAL | MINOR | yes |
| C3 | REAL | MINOR | yes |
| C4 | REAL | MINOR | yes |
| C5 | REAL | MINOR | yes |
| C6 | REAL | MAJOR | yes |
| C7 | REAL | MINOR | yes |
| C8 | REAL | MINOR | yes |
| C9 | REAL | MINOR | yes |

Root causes: each candidate has its own root cause. C5, C7 and C9 are all doc drift, but in three different documents, and each needs its own text fix.

---

## C1: REAL, MAJOR (PARTIAL of the accepted MAJOR S16-R2-C3)

**Severity.** The binding instruction of S16-R2-C3 says that "A DR1 read never replaces such an edit, whether it is the read after the receipt or a timer, focus or shared read during the command". AC11 R7 says "an edit made during the command stays". Both still fail on real input: operator clicks, a failed read, and concurrent reads on the `ThreadingHTTPServer`. Under the REVIEW.md partial-correction rule, the finding keeps MAJOR.

**Evidence.** `node .../r3/c1.mjs` runs the real reducer. State is shown after each event.
```
A1 tick:  edit 55 > save r1 > accepted v2 (read:1) > edit 50 [ess=true] > tick r2 [ess=false] > loaded seq1 v2 cap55 -> cap=55 dirty=false base=2
A2 readFailed: ... accepted v2 > readFailed > edit 50 > tick r2 > accepted > loaded v2 cap55 -> cap=55 dirty=false base=2
B accepted:  edit 55 > save r1 > readStarted(seq1) > edit 50 [ess=true] > accepted v2 (seq2)
             > loaded seq1 v1 cap50 -> cap=50 base=1 ess=null   > loaded seq2 v2 cap55 -> cap=55 dirty=false base=2
B duplicate: same final state (cap=55, dirty=false); base 2 -> 1 -> 2
control (r2 test order): ... loaded v2 cap55 -> cap=50 dirty=true base=2 (passes)
```
- Cause:
  - `send` (`schedule-form.mjs:128`) sets `edited_since_send = false` for every new command, also while the edit of the earlier save is still waiting for its post-receipt read.
  - `apply` (`:139`, `:144`) ends the fact at the first applied read with no command open, even when that read started before the receipt (B). The clean branch (`:148-152`) then sets `base_version` back from 2 to 1, under the receipt version.
- The committed checker has the same boundaries (`schedule-form-check.mjs:21-23`, `:133`, `:206`), so its default run cannot find either path.
- Instance A needs no special timing: the post-receipt read has no `waiting` purpose, so `busy` is false (`discovery.mjs:332`) and the command buttons stay enabled. After a `readFailed`, this window stays open until the next successful revalidation.

**CORRECTION INSTRUCTION (C1).** Class: the end of the "edited since the send of a save" fact, and the base version after a receipt. Layers: the reducer and the checker oracle.
- **Behaviour to reach** (binding: AC11 R1, R6, R7, S16-G3, the S16-R2-C3 instruction):
  1. An edit, an added row or a removed row made after a save is sent sets the fact. It counts while the save is in flight, while its result is unknown, and from its `accepted` or `duplicate` receipt until the first DR1 read applied after that receipt.
  2. The fact ends only at a `conflict` or `refused` of that save, or at the first DR1 read that is applied, that started after the receipt (its sequence number is at least the one of the receipt's read effect), and that arrives while no command is in flight or uncertain.
  3. Sending another command (`save`, `activate`, `deactivate` or `tick`) does not end the fact.
  4. While the fact holds, an applied read replaces `edited`, `texts` and `fields_touched` only when `canonical(edited) === canonical(<document of the read>)`. Otherwise the edits stay and the form is dirty against that read.
  5. After an `accepted` or `duplicate` receipt, no DR1 read sets `base_version` below that receipt version (R7: "sets `base_version` to the receipt version"; R6: an older response never replaces a newer one).
  6. All other R1 behaviour stays.
  7. The class covers every document field: `timezone`, `daily_at`, both integer fields, keyword `key`, `query` and `subject_ids`, and adding or removing a row.
- **Non-binding mechanism.**
  - Keep the sequence number of the receipt's read effect in the state, for example `receipt_seq`.
  - In `send`, write `false` only when the fact is not already `true`.
  - In `apply`, end the fact only when `seq >= receipt_seq` and no command is open, and never lower `base_version` below the last receipt version in the clean branch.
  - Out of scope and left to the lead (intent not settled): the fact also ends at `conflict` and `refused` (`:343`, `:350`). The DC2 `expected_head = stored.version` side note of the candidate is also not part of this instruction.
- **Failing regression tests first,** in `tests/client/schedule-form.test.mjs` (a new S16 file, so no Risk-flags line). Each starts from `initialForm` at version 1 with cap 50 and all three actions.
  - Test 1: `R7, S16-R2-C3: an edit after the receipt stays when another command starts before the post-receipt read`.
    - Input: edit `daily_allowance` to `'55'`; `save r1`; `accepted {receipt: {status: 'saved', version: 2}}`; edit `daily_allowance` to `'50'`; `tick r2`; `loaded` (the read of the receipt, version 2, cap 55).
    - Expected: `edited.daily_allowance === 50`, `isDirty === true`, `base_version === 2`.
    - Repeat the input with `activate`, `deactivate` and `save` in place of `tick`.
    - Repeat with `readFailed` of the post-receipt read placed before the second edit, then the tick, its receipt and its read (v2, cap 55).
  - Test 2: `R7, R6: a read that started before the receipt neither ends the edit fact nor lowers the base`.
    - Input: edit to `'55'`; `save r1`; `readStarted` (seq 1); edit to `'50'`; `accepted` v2 (read seq 2); `loaded` seq 1 (v1, cap 50); `loaded` seq 2 (v2, cap 55).
    - Expected: `base_version === 2` after each load; at the end, `edited.daily_allowance === 50` and `isDirty === true`.
    - Repeat with `duplicate`, and with an exact `resend` after `uncertain`.
- **Checker** (`tests/client/schedule-form-check.mjs`).
  - Model the fact from the events with the binding boundaries above. It starts at an edit after a save is sent. A new command does not end it. It ends at a conflict or refusal of that save, or at the first applied read that started after the receipt while no command is open.
  - Add the oracle "after a receipt, an applied read never sets `base_version` below that receipt version".
  - At the head (before the fix), the default budget must find both paths (A at depth 6 and B at depth 7 in the hunter's variants).
  - Add one mutation for each new rule: `send` resets the fact; a stale read ends the fact or lowers the base. Expect the checker to fail on each.
- **Scope limits.**
  - Change only `schedule-form.mjs` (`send`, `apply`, the `accepted` and `duplicate` branch), the checker and the new tests.
  - Keep the event alphabet, the default budget, `release` (E90), the S16-R1-C1 recovery rules, the R3 resend (S16-R2-C2), and the E74, E75, E77 and E107 tests unchanged.

---

## C2: REAL, MINOR

**Severity.**
- No contract row names focus, caret or IME state. S16 §Failure says "preserve input", and the typed value is preserved.
- The module documents that the form is rebuilt only when it changed (`discovery.mjs:153-154`: "an edit only updates its error marks, so the typed text and the caret stay"). The freshness path breaks that rule on every revalidation, on real input (the default interval is 15 s).
- The focus and IME loss is inferred from the replaced node; this DOM stub has no focus model. That makes it a wrong result on a reachable path, not one covered by a contract row, so MINOR rather than MAJOR.

**Evidence.** `node .../r3/c2.mjs`: the real `mountDiscovery`, `createFreshness`, `createApi`, the `tests/client/dom.mjs` stub, KO, an unchanged DR1 body.
```
after typing: same= true state query= "선크림 리뷰 ㅊ" DR1 reads= 1
after revalidation: DR1 reads= 2 same= false ... new value= "선크림 리뷰 ㅊ"
old node among descendants= false query inputs in tree= 1
```
- Cause: freshness `show` calls `adopt(seq, read)` (`discovery.mjs:657`), which is true for every newer read. `adopt` then calls `renderSchedule` and `renderForm` (`:179`), and `p.fill` replaces every input, select and textarea. The `formChanged` guard covers only `dispatch` (`:150`).

**CORRECTION INSTRUCTION (C2).**
- **Behaviour to reach.** This instruction goes beyond the contract rows; it is binding only to the module's own documented rule at `:153-154`.
  - A DR1 read that leaves the form state unchanged (`stored`, `edited`, `texts`, `allowed`, and the operator flag) replaces no form control. The other panels render the read.
  - A read that changes the edits of a clean form (R1) may rebuild the form.
- **Non-binding mechanism.** In `renderSchedule`, call `renderForm` only when `formChanged` or the operator flag differs from the last render. Otherwise call `renderFieldErrors` and `renderActions`.
- **Failing regression test first,** in `tests/client/discovery.test.mjs` (a new S16 file).
  - Name: `a revalidation with an unchanged DR1 keeps the input that the operator types in`.
  - Input: mount with `schedule()`; type a query into `[data-keyword-part="query"]`; `revalidate()`.
  - Expected: one more `GET /schedules`, the same element object at that selector, and its value kept.
- **Scope limits.** Change only the `discovery.mjs` render path. No reducer, catalog or server change.

---

## C3: REAL, MINOR (synthetic input)

**Severity.**
- `docs/tasks.md:584` says: "Before every new scheduled live POST, the worker reopens the shared remaining new-post allowance … If the allowance is exhausted, the task waits".
- With an out-of-range fallback cap, the gate at `worker.py:76` lets the POST through. At b1220cd7 it stopped for a cap of 0 or -5.
- The input needs a hand-edited row: DC1 and `configure` refuse a cap outside 1–100,000, and each tick writes the day row. That is synthetic input, so MINOR at most.

**Evidence.** `test_r3_probe.py::test_c3_gate_value_of_the_fallback` on PostgreSQL, run `validator-20261220052455-79233`. The probe deletes the day rows, then sets the cap with `jsonb_set`.
```
PROBE-C3 cap 0: limit={'state': 'unreadable', ...} remaining={'state': 'unreadable', ...} gate_stops=False
PROBE-C3 cap -5: ... gate_stops=False
PROBE-C3 cap 100001: ... gate_stops=False
PROBE-C3 cap 50: limit=50 remaining=50 gate_stops=False
```
At base, `allowance.py` computed `remaining = max(0, cap - used)`, which is 0 for a cap of 0 or -5, so the gate stopped.

**CORRECTION INSTRUCTION (C3).**
- **Behaviour to reach** (S16-R1-C6 consistency, `docs/tasks.md:584`): the worker starts no new scheduled live POST when the occurrence day's `remaining` is not an integer (the D1 unreadable value). The task waits visibly and writes no provider operation.
- **Non-binding.** Extend the condition at `worker.py:76` with `type(allowance['remaining']) is not int`. Raise the existing `LiveDiscoveryUnavailable('scheduled_daily_new_post_allowance_exhausted')`, or another code that is already in the closed wait set. A new code needs a decision about the registry and the docs.
- **Failing regression test first,** in `tests/test_discovery_damage.py` (a new S16 file).
  - Input: a live schedule; one tick; SQL deletes the `scheduled_post_days` row of the day and sets the configuration `daily_allowance` to 0 (a tamper row, as E24 allows).
  - Run the worker behind the `http_boundary` stub.
  - Expected: no provider request, and the task waiting with the chosen code.
- **Scope limits.** Change only `worker.py:76`. Do not change the allowance read, `admit`, the existing test files or the public codes.

---

## C4: REAL, MINOR

**Severity.**
- The contract's D1 request errors list step 8 ("DC1 `timezone`: `invalid_keyword_schedule_timezone`") before step 9 ("the owner order of AC4", which begins with authority).
- S16-G2 says to "return only the first".
- E103 lists `Factory`, `posixrules`, `asia/seoul` and `utc` as 400.
- A `curl` caller of the documented DC1 route reaches this (real input). Only the first refusal code differs, and nothing is written, so MINOR.

**Evidence.** `test_r3_probe.py::test_c4_first_code_of_a_non_member_zone`, run `validator-20261220052455-79233` on macOS:
```
non-operator 'Factory':     (503, 'schedule_operator_authority_required')
non-operator 'posixrules':  (503, 'schedule_operator_authority_required')
non-operator 'Mars/Base':   (400, 'invalid_keyword_schedule_timezone')
non-operator 'utc' / 'asia/seoul': (503, 'schedule_operator_authority_required')
operator same request id, 'Factory': (409, 'schedule_request_conflict')
operator new id, 'Factory' (head 1 and head 0): (400, 'invalid_keyword_schedule_timezone')
```
- Cause: the parser checks only `readable_zone` (`schedule_reads.py:160-161`). The membership check in `ACCOUNTING_TIMEZONES` runs inside `_command`, after `require_schedule_operator` (`schedules/__init__.py:287`) and the saved-request lookup (`:300`).
- Note: the contract's own exception, "a DC1 whose `timezone` equals the stored accounting timezone is accepted also when the stored name is not a member", needs stored state. A stateless parser cannot implement both sentences exactly.

**CORRECTION INSTRUCTION (C4).**
- **Behaviour to reach** (contract D1 request errors step 8, S16-G2, S16-G5, E103):
  - A DC1 `timezone` that is not a member of `ACCOUNTING_TIMEZONES` gives 400 `invalid_keyword_schedule_timezone`. This comes before authority and the saved request, for every caller.
  - The one exception is a name equal to the stored accounting timezone, which goes on to the owner.
- **Non-binding.** Step 8 checks membership first. Only for a non-member name, the adapter reads the stored accounting timezone through a public owner read (no SQL in the adapter) and passes the name on only when it is equal. The owner keeps its own check under the lock.
  - If the lead prefers a stateless step 8, that is a PRODUCT DECISION: keep the contract exception, or move the exception after authority.
- **Failing regression test first,** in `tests/test_discovery_api.py` (a new S16 file).
  - Non-operator DC1 with `timezone` `Factory`, and again with `posixrules`: expected 400 `invalid_keyword_schedule_timezone`.
  - Operator: save v1, then repeat the same `request_id` with `Factory`: expected 400 `invalid_keyword_schedule_timezone`.
  - Case variants (`utc`): expected 400 on every platform.
- **Scope limits.** Change the parser step 8 and add at most one read call. Keep the owner order, E103 and the stored-zone exception.

---

## C5: REAL, MINOR (doc drift)

**Severity.** S16-Q1 says "the save command stores settings only, never changes the mode … a separate command with an explicit confirmation changes the mode", and AC13 says "`schedule_views.py` is removed". `docs/tasks.md:398` still says "must explicitly select live execution and save its exact route authority", and `:394` still says "The HTTP schedule views". This is doc drift in checked-in docs, so MINOR.

**Evidence.**
```
$ sed -n 394p docs/tasks.md   -> "The HTTP schedule views and task views render them together with independent hard limits ..."
$ sed -n 398p docs/tasks.md   -> "... The operator must explicitly select live execution and save its exact route authority, as a later section describes. ..."
```
- Both lines are unchanged in the range; the change made them stale.
- `docs/user-guide.md:730` is not drift. Its sentence ("schedule configuration … has no `request_id` parameter") describes the Python `schedules.configure` example right above it, and `configure` really has no `request_id`.

**CORRECTION INSTRUCTION (C5).**
- **Behaviour to reach:**
  - `docs/tasks.md:394`: name the D1 screen (`/schedules`) and the task screen T1 in place of "The HTTP schedule views and task views".
  - `docs/tasks.md:398`: say that live activation is the separate DC2 command (`POST /api/v1/schedules/activation`, with confirmation), and that a settings save never changes the mode.
- **Failing regression test first:** add "The HTTP schedule views" and "must explicitly select live execution and save" to the removed phrases of `docs/tasks.md` in `PHRASES` of `tests/test_discovery_docs.py` (a new S16 file).
- **Scope limits:** docs only. Leave `docs/user-guide.md:730` unchanged.

---

## C6: REAL, MAJOR

**Severity.**
- AC13 parity map P23 requires "DR2 detail with each document and authority value as a labelled field". The recorded `supplementation_policy` of a live authority is not shown at all: no label and no unknown marker.
- This is reachable on real input. `[offline.supplementation]` is a documented pilot setting (`docs/development.md:342,345`; `settings.py:331-339`). `discovery_configuration` adds it to `discovery_authority()` (`contracts.py:37-40`), and DC2 `live` records it.
- The schedule-owner instructions say "Recorded schedule authority includes the pinned policy". The legacy page showed it in its history JSON.
- That is a wrong result on reachable input that the contract covers, so MAJOR. Under the tie rule, the tally takes the lower severity if the other votes differ.
- `discovery_policy` is synthetic (`settings.py:339` never sets it). It belongs to the same class.

**Evidence.** `node .../r3/c6.mjs`: `discoveryDisplay(D.configuration.fields.route_authority, …)` on the real DR2 stub plus a `SupplementationPolicy()` dict.
```
en schema keys: route,route_version,manifest_hash,manifest_path,limits,capability,selection_policy,discovery_context
en mentions supplementation/nickname/profile: false
ko mentions supplementation/nickname/profile: false
```
Cause: `createDisplay` `case 'record'` (`catalogs.mjs:4537-4541`) shows only the keys of the schema. `ROUTE_AUTHORITY` (`catalogs.mjs`, above `DISCOVERY_DISPLAY`) has no `supplementation_policy` or `discovery_policy` key.

**CORRECTION INSTRUCTION (C6).** Class: owner keys of a recorded route authority that the D1 display schema lacks. Layers: the client display schema and catalogs, and the schema-to-owner test.
- **Behaviour to reach** (binding: AC13 P23, AC10 "every visible text through `DISCOVERY_DISPLAY`", E41):
  - DR1 `current.route_authority` and DR2 `route_authority` show `supplementation_policy` as labelled fields, in EN and KO: `version`, `field`, `route`, `max_capture_age_seconds`, `expected_information_value` and `minimum_information_value` (the fields of `smi_tasks.supplementation.policy.SupplementationPolicy`).
  - They also show `discovery_policy` with the fields of `smi_tasks.discovery.policy.DiscoveryPolicy`.
  - A code value goes through a finite map with the unknown fallback.
  - Each new label is a `discovery.field.*` key in EN and KO.
- **Non-binding.** Add a test that renders the key set of `OfflineRoute.discovery_authority()`, with every optional policy configured, against `ROUTE_AUTHORITY`, so that a future owner key fails it.
- **Failing regression test first,** in `tests/test_discovery_display.py` (a new S16 file).
  - Input: build a live `OfflineRoute` with `supplementation=SupplementationPolicy()` and the live manifest fixture; run DC2 `live`; read DR2.
  - Expected: each key of `data.route_authority` is a key of `DISCOVERY_DISPLAY.configuration.route_authority`. The Node walk shows the `supplementation_policy` label and values in EN and KO, with no code token.
- **Scope limits.**
  - Change only `catalogs.mjs` (the schema, maps and EN/KO keys) and the S16 display tests.
  - No server or owner change, and no change to `authority_view`.

---

## C7: REAL, MINOR (doc drift: docstring and contract E42)

**Severity.**
- Contract row E42 says "DR1 `live_authority` and the result of `submit_scheduled` at the next tick: equal". The docstring at `store.py:229` says "None when the next tick admits it". Both are false for a live manifest with `can_process: false`, which is a real operator file that `snapshot()` accepts.
- The binding definition ("equals the authority that `submit_scheduled` builds now") and the screen text ("Current: equal to the route of this server") match the code. So this is doc drift only: MINOR.

**Evidence.** `c7.py`, run `validator-20261220052617-80136`:
```
can_process=True:  scheduled_live_authority -> None; submit_scheduled policy gate passes -> True
can_process=False: scheduled_live_authority -> None; submit_scheduled policy gate passes -> False (submit_scheduled raises 'source_policy_disallows_discovery')
```
The refusal is at `store.py:289-291`, after `_scheduled_route`.

**CORRECTION INSTRUCTION (C7).**
- **Behaviour to reach.** The documented claim equals the code:
  - The `store.py:229` docstring says "None when the recorded authority equals the authority that `submit_scheduled` builds now". It no longer says "the next tick admits it". It notes that the source policy gate of `submit_scheduled` is checked separately.
  - Contract row E42 is narrowed the same way (coordinator contract edit).
  - Non-binding alternative, only with a decision: include the policy gate in `scheduled_live_authority` (a new `out_of_date` reason `source_policy_disallows_discovery`). That changes DR1, so it needs the Answerer.
- **Failing regression test first:** none for the text-only fix. If the alternative is chosen: `tests/test_discovery_owner.py` with a live manifest `can_process: false`; expected DR1 `live_authority` `{state: 'out_of_date', reason: 'source_policy_disallows_discovery'}`.
- **Scope limits:** the docstring and the contract row only. No DR1 change without a decision.

---

## C8: REAL, MINOR (synthetic input)

**Severity.** The contract definitions say the keyword limit is "one constant of the schedule owner, read by `_validate`, the parser and (through DR1) the client". The client uses the literal 10 at `schedule-form.mjs:307` and `discovery.mjs:314`. A difference shows only if the owner constant changes; DR1 always sends 10. That is synthetic input, so MINOR.

**Evidence.** `node .../r3/c8.mjs`:
```
DR1 keyword_limit=3, rows before=3, rows after addKeyword= 4
```
`git grep` finds `keyword_limit` only at `discovery.mjs:437` (the note).

**CORRECTION INSTRUCTION (C8).**
- **Behaviour to reach:** the add control (`discovery.mjs:314`) and the `addKeyword` rule (`schedule-form.mjs:307`) use DR1 `keyword_limit`. Before the first read, or when the value is not a positive safe integer, they use no add control. A fallback of 10 is non-binding.
- **Non-binding:** keep `keyword_limit` in the reducer state from `initialForm` and `apply`.
- **Failing regression test first,** in `tests/client/schedule-form.test.mjs`: `initialForm` with `keyword_limit: 3` and three rows, then `addKeyword`. Expected: still three rows. The screen test expects no `[data-action="addKeyword"]` at three rows.
- **Scope limits:** the two literals and the state they need. Keep E09 (10 rows: no add control).

---

## C9: REAL, MINOR (doc drift in the contract text)

**Severity.**
- The approved contract row E24 says "`document` nesting depth 10,000 (control 5,000 …) … the controls read".
- The code reads depth 5,000 as unreadable: `stored.py:18` sets `MAX_DEPTH = 32`, and `tests/test_discovery_damage.py:67` treats 5,000 as damage. `docs/local-review.md:404` documents the same ("a value nested deeper than 32 levels … read as `{state: "unreadable", …}`").
- So the code and docs are consistent, and the contract row states a result the code does not have. A test written later from E24 would fail on correct code. MINOR.

**Evidence.**
```
$ sed -n 18p src/smi_tasks/schedules/stored.py           -> MAX_DEPTH = 32
$ grep -n "nested(5_000)" tests/test_discovery_damage.py -> 67: cases += [(name, nested(5_000)) ...]  # deeper than the read bound
docs/local-review.md:404 -> "... a value nested deeper than 32 levels ... read as {state: "unreadable", ...}"
```
- The real control is `nested(MAX_DEPTH - 1)` at `tests/test_discovery_damage.py:154`.

**CORRECTION INSTRUCTION (C9).**
- **Behaviour to reach:** row E24 names the control as depth 31 (`MAX_DEPTH - 1`, read normally) and names depth 5,000 and 10,000 as damage. This is a coordinator contract edit.
- **Failing regression test:** none (contract text only).
- **Scope limits:** no product or test change. The bound 32, `DECODE_DEPTH` and the S16-R2-C1 results stay.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
