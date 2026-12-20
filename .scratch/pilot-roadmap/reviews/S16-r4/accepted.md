# S16 round 4 accepted findings (reviews/S16-r4/)

Tally: `python3 tools/tally.py reviews/S16-r4` (2 Claude-voter votes and 1 Validator vote for each candidate; the Codex lead wrote verify-r3.md, the hunts, the merge and the C4 votes; a Claude fallback lead ran the other 8 votes). Series note: rounds 1 to 4 accepted findings in the form reducer and the screen state (`schedule-form.mjs`, `discovery.mjs`). Harness v2.1 4.4: round 4 was the extra round; the accepted MAJOR C4 is corrected and then confirmed by a focused Validator check (as in S15). Accepted MINOR findings C1, C2, C3 and C5 become known issues (reviews/S16-known-issues.md). No Answerer decision was needed (AC11 R3 and S16-G4 are binding).

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MINOR | MINOR | known issue |
| C2 | MINOR | MINOR | known issue |
| C3 | MINOR | MINOR | known issue |
| C4 | MAJOR | MINOR | fix (SPREAD of one level: the two Claude voters MAJOR, the Validator MINOR) |
| C5 | MINOR | MINOR | known issue |

## Validator correction instruction

### C4 — Save-conflict recovery stays available while a command result is unknown: REAL, MAJOR (Validator: MINOR)

**CORRECTION INSTRUCTION (C4).**
- **Behaviour to reach** (binding: AC11 R3, S16-G4 "offers only 'check the saved state' … and permits a resend"): while `uncertain` is not null, the status panel shows no `loadCurrent`, `keepMine` or `reload` control, and `reduceForm` ignores those three events (no read starts and no field changes). The retained `conflict` stays in the state. Its actions show again after the `checkSaved` read succeeds, `uncertain` becomes null, and R1 applies to the read. The edits stay.
- **Layers**:
  1. `discovery.mjs` `renderStatus`: render the `form.conflict` action buttons only when `!form.uncertain`. Non-binding: keep the conflict text visible.
  2. `schedule-form.mjs` `reduceForm` cases `loadCurrent`, `keepMine` and `reload`: add the guard `next.uncertain === null`.
  3. `tests/client/schedule-form-check.mjs`: add an R3 assertion. In each reached state where `uncertain` is not null, `loadCurrent`, `keepMine` and `reload` give no effects and an unchanged state. Add a mutation that removes the reducer guard and expect the checker to fail. The AC11 checker must assert R1–R9.
- **Failing regression test to commit first**: `tests/client/discovery.test.mjs` (new in S16), name `E108b: after a save conflict, a lost command offers only the check and the resend`.
  - Input: `setup()`; type `daily_allowance` `55`; the save is answered 409 `schedule_configuration_conflict` (`current_head` 2); `confirm()`; the `activate` answer is `LOST`. A second case uses `tick` with `LOST`.
  - Expected while the result is unknown: `[data-action="checkSaved"]` and `[data-action="resend"]` are present, and `[data-action="loadCurrent"]` and `[data-action="keepMine"]` are absent. A dispatched `loadCurrent` starts no `GET /schedules`. After `checkSaved` with a successful DR1 read, `loadCurrent` and `keepMine` are present again, and the field still holds `55`.
- **Scope limits**: do not change R4 or R5 outside the unknown-result state. Keep the rule that a save conflict survives another command (`schedule-form.mjs:214-215`). Do not change the resend logic (S16-R2-C2) or the `edited_since_send` logic (S16-R3-C1).


