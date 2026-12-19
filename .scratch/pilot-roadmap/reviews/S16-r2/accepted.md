# S16 round 2 accepted findings (reviews/S16-r2/)

Tally: `python3 tools/tally.py reviews/S16-r2` (2 Claude-voter votes and 1 Validator vote for each candidate; the Codex lead wrote verify-r1.md, the hunts, the merge and 9 votes; a Claude fallback lead ran the other 7 votes). Round 2 sends only accepted MAJOR and BLOCKER findings to the Implementor (harness v2.1 4.2). Accepted MINOR findings C4 to C8 become known issues (reviews/S16-known-issues.md). Binding lines: reviews/S16-constraints.md. No Answerer decision was needed: S16-Q7 (a damaged field reads as unreadable, field by field) is binding for C1.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | BLOCKER | BLOCKER | fix |
| C2 | BLOCKER | MAJOR | fix |
| C3 | BLOCKER | MAJOR | fix |
| C4 | MINOR | MINOR | known issue |
| C5 | MINOR | MINOR | known issue |
| C6 | MINOR | MINOR | known issue |
| C7 | MINOR | MINOR | known issue |
| C8 | MINOR | MINOR | known issue |

## Validator correction instructions

### C1 — The supported-Python damage test has a decoder-dependent oracle: REAL, BLOCKER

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



### C2 — The explicit resend does nothing after an edit of an uncertain save: REAL, MAJOR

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



### C3 — A reverted in-flight edit is replaced by the next DR1 read: REAL, MAJOR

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


