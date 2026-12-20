# S16-r4fix report (round 4 correction)

Inputs: `reviews/S16-r4/accepted.md` (C4 MAJOR, with the Validator correction instruction). C1, C2, C3 and C5 are known issues and are not touched. Step-back note: the section "Round 4" of `.scratch/pilot-roadmap/implementor/S16-stepback.md` (commit `e30b8491`, before the fix).

## Commits

| Finding | Test commits | Fix commit |
|---|---|---|
| C4 | `82cbd2d1` (failing regression), `b45aec50` (two mutations made exact) | `bcad34a8` |

Final code head: `bcad34a8`. Final test head: `b45aec50`.

## C4: the save-conflict recovery stays available while a command result is unknown

Root cause: two files decided which controls a state offers, and no check compared them. `renderStatus` in `discovery.mjs` rendered the conflict actions for every state with a conflict. The reducer acted on `loadCurrent`, `keepMine` and `reload` in every state with a conflict whose read was not open. A save conflict survives a later activate, deactivate or tick (`schedule-form.mjs`, kept as is). So when that command lost its response, the screen offered load current and keep mine next to the check and the resend, against AC11 R3 and S16-G4. The checker sent each event in each state, but it asserted only the results, not what a state offers.

Fix (`schedule-form.mjs`, `discovery.mjs`):
- New pure function `offers(state)`: the controls that a form state offers (`checkSaved`, `resend`, `save`, `activate`, `deactivate`, `tick`, `loadCurrent`, `keepMine`, `reload`, `addKeyword`, `removeKeyword`). It is the one rule for the controls of the form, the status panel, the activation and the tick.
- Reducer: `checkSaved`, `loadCurrent`, `keepMine`, `reload` and `addKeyword` act only when `offers` gives them. While `uncertain` is not null, the three recovery events start no read and change no field. The save conflict stays in the state.
- Reducer: a `loadCurrent` read that started while a command was in flight and that arrives after the result of that command became unknown does not resolve the conflict. R1 applies to the read, and the edits and the conflict stay (read `idle`). The actions show again after the check read succeeds. A `keepMine` read in that state already kept the conflict and sent nothing, as before.
- Screen: each control is enabled only when `offers` gives it. While `uncertain` is not null, the conflict text stays, and `loadCurrent`, `keepMine` and `reload` are not rendered. `save`, the activation and `tick` use `offers` in place of the local `busy` value (same result). The add-keyword control shows only when `offers` gives it.
- Not changed (scope limits of the instruction): R4 and R5 outside the unknown-result state (a recovery while a command is in flight stays offered), the rule that a save conflict survives another command, the resend logic (S16-R2-C2) and the `edited_since_send` logic (S16-R3-C1).

Checker (`tests/client/schedule-form-check.mjs`):
- `offerRule(state, offers(state))` in every reached state: an oracle written from the contract text, independent of the reducer guards:
  - "R3: a control other than the check and the resend is offered while a result is not known"
  - "R3: the check or the resend is not offered while a result is not known"
  - "R3: the check or the resend is offered with no unknown result, or the check while its read is open"
  - "R2: a command is offered while a command or a read of the form is open"
  - "R4: a recovery is offered that does not match the conflict"
  - "R4, R5: the recovery of a conflict is not offered, or is offered while its read is open"
  - "R9: a command is offered without its allowed action"
  - "R2, R9: a command with its allowed action is not offered while no command or form read is open"
  - "AC11: a row control does not match the keyword list"
- For each control event that `offers(before)` does not give: "R2, R3: a control that is not offered started a read or a command, or changed the form". The only exception is the exact resend of R3 (a save or command event with the retained command).
- "R3: a recovery read resolved the conflict while a result was not known".
- The model keep-mine choice starts only while no result is unknown. A recovery read that resolves while a result is unknown is no recovery for the R1, R4 and R5 checks.
- Budget: unchanged (default depth 8, the same counts and alphabet).
- Mutations (each one fails the checker, with the rule it names):
  - "load current is offered while a result is not known" → R3 (other control offered).
  - "the resend is not offered" → R3 (not offered).
  - "the check is offered while its read is open" → R3 (offered with no unknown result, or while its read is open).
  - "save is offered while a command is in flight" → R2.
  - "reload is offered for a save conflict" → R4.
  - "keep mine is offered while its read is open" → R4, R5.
  - "save is offered without configure_schedule" → R9.
  - "tick is never offered" → R2, R9.
  - "remove is offered with no row" → AC11 row control.
  - "the reducer acts on load current and keep mine while a result is not known" (the C4 defect) → R2, R3 (not offered, did something).
  - "a load current read resolves the conflict while a result is not known" (own small budget) → R3 (recovery read). The fixed reducer passes that budget.
- `b45aec50`: two mutations were made exact so that each breaks only the rule that it names. The round 3 mutation "send resets the fact" changed the fact also at an ignored command event, and the new rule found that first. It now changes only a real send, and the checker finds R7 again. "load current is offered while a result is not known" also offered the control during its own read.

Tests:
- `tests/client/discovery.test.mjs`:
  - `E108b: after a save conflict, a lost command offers only the check and the resend`, for `activate`, `deactivate` and `tick`. It checks that `checkSaved` and `resend` show and that `loadCurrent` and `keepMine` do not; the conflict text stays. A click on the load current control that was rendered before the loss starts no `GET /schedules`. After `checkSaved` with a successful DR1 read, both actions show again, and the field still holds `55`.
  - A screen table of 12 states (version 0, no operator, unreadable mode, live mode, an unreadable keyword list, a save in flight, a lost save, a save conflict, a save conflict with its read open, a save conflict and a tick in flight, a save conflict and a lost tick, an activation conflict). Each control that is enabled in the DOM must be offered, and each offered control must be enabled (the mode one of activate and deactivate, for an operator).
- `tests/client/schedule-form.test.mjs`:
  - A table of 17 form states with the literal list of offered controls for each.
  - In every state of the table, each control that is not offered starts nothing and changes no field (except the exact resend).
  - C4 for `activate`, `deactivate` and `tick`: load current and keep mine are ignored, and the check shows them again with the edit kept.
  - An unknown result also ignores `reload` (a built state: the model cannot reach a command conflict and an unknown result together, because each command ends a command conflict).
  - A `loadCurrent` read and a `keepMine` read that resolve after the result became unknown keep the edits and the conflict.

Failing then passing:
- At `82cbd2d1` (pre-fix code): `node --test --test-skip-pattern='finds no broken rule' tests/client/schedule-form.test.mjs tests/client/discovery.test.mjs`: `tests 158, pass 89, fail 69`.
  - The E108b cases fail on the shown controls: `['loadCurrent', 'keepMine']` where `[]` is expected.
  - The checker runs and the table tests fail because `offers` is missing.
- Pre-fix reducer with the new `offers` (`checkForm({...head, offers: fixed.offers})`):
  - Depth 6, 268,535 states: "R2, R3: a control that is not offered started a read or a command, or changed the form" in 36 states. Shortest path: `save > bSaveEqual > apply > conflict > activate > lostRequest > keepMine`.
  - Depth 7, 1,299,501 states: the same rule in 540 states, and "R3: a recovery read resolved the conflict while a result was not known" in 18 states. Shortest path: `save > bSaveEqual > apply > conflict > activate > loadCurrent > lostRequest > serve > loaded`.
- After `bcad34a8`:
  - Reducer tests, without the checker runs: `tests 87, pass 87`.
  - Screen tests: `tests 41, pass 41`.
  - All 30 checker mutation tests pass after `b45aec50` (103 s, peak resident memory 440 MB).

Reviewer reproduction (IMPLEM-001):
- `L3-uncertain-recovery.mjs` was copied to the scratchpad with its imports changed to this tree.
- The original probe now stops at its click, because the control is absent.
- A variant clicks the control that was rendered before the loss, and prints whether the control is present. Each of the 6 instances gives `present: false, enabled: false, extraRead: 0, editedCap: 55`, and the unknown command stays.
- The round 3 reproductions all hold:
  - `probe-r7-stale-read.mjs` and `p1-stale-read-after-receipt.mjs`: cap 50, dirty, base 2.
  - `c2c3_probe.mjs`: every C2 row is "exact resend, edits kept".

Instances found by the class check (every control against every reachable state):
- C4: `loadCurrent` and `keepMine` after an unknown `activate`, `deactivate` or `tick` (6 instances, as in the candidate). `reload` has the same guard; no reachable state has a command conflict and an unknown result.
- A `loadCurrent` read that started while a command was in flight and that resolves after the result became unknown replaced the edits and ended the conflict. The checker found this at depth 7. It is fixed with the R1 rule above.
- `loadCurrent`, `keepMine` and `reload` were rendered enabled while their own read was open, and the reducer ignored them. They are now rendered disabled.
- The add-keyword control was rendered for an unreadable keyword list, and the reducer ignored it. It is no longer rendered.
- No other instance: `save`, `activate`, `deactivate`, `tick`, `checkSaved`, `resend` and `removeKeyword` already matched `offers` in every state of the two tables and of the default checker budget.
- Edit fields are offered in every form state, as before. The screen disables them for a reader without the operator role.

Docs: `docs/local-review.md` (the save-conflict sentence) and `src/smi_review/static/client/AGENTS.md` (`offers` as the one rule for the controls).

## Checks

| Check | Result |
|---|---|
| Node stage (`node --test tests/client/*.test.mjs`) at `b45aec50` | 415 passed, 0 failed, 0 cancelled, 2,236 s, peak resident memory 4.82 GB. Default budget 5,850,736 states, E90 711,949, S16-R1-C1 5,567, each with no broken rule |
| ruff (`src tests tools`) | pass |
| mypy on changed files | no Python file changed |
| import contracts | 11 kept, 0 broken |
| `tools/check_docs.py` | pass |
| `node tools/check_client.mjs` | pass, 1,955 keys in EN/KO, 657 references |
| full serial pytest | not run (the request defers it to the sign-off run) |

## Guard and record

- Recorder run `implementor-20261220115411-15255` at `b45aec50` (`--base b1220cd785d158629ebc7ef236ce2ce43a1cfae5 --label S16-r4fix`): exit 1 at the guard, `valid: true`, `source_unchanged: true`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/b45aec501d40-1797735254112239000-24b062a34d8640a39ed33120288a2c80.json`.
- Diagnostics (only the expected ones):
  - PROTECTED_CHANGE 7: `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_runtime/AGENTS.md`, `src/smi_tasks/schedules/AGENTS.md`, `tools/docs_freshness_allowlist.toml` and `tools/registry_literal_exceptions.toml`.
  - TEST_CHANGE 5 and ASSERTION_CHANGE 24, all in the S16-Q10 list (`test_decisions_commands.py`, `test_live_schedules.py`, `test_schedule_allowance.py` and `test_schedules.py`).

## Scope

- Product files: `src/smi_review/static/client/schedule-form.mjs`, `src/smi_review/static/client/discovery.mjs`. No server or owner change.
- Test files (all S16 files): `tests/client/schedule-form-check.mjs`, `tests/client/schedule-form.test.mjs`, `tests/client/discovery.test.mjs`.
- Docs: `docs/local-review.md`; the protected instruction file `src/smi_review/static/client/AGENTS.md` (already in the S16 protected list).
- No existing-test edit outside the S16 files. The S16-Q10 lines and the line 340–341 import are unchanged.

## Lessons applied

- IMPLEM-001: the C4 reproduction and every round 3 reproduction ran again on the fixed code.
- IMPLEM-011: step-back note first, one total boundary (`offers`) with a structural check in the all-orders checker.
- IMPLEM-014: the docs and AGENTS.md sentences on the conflict actions changed in the fix commit.
- IMPLEM-017: each new checker assertion has one mutation that fails the checker. The default budget keeps every user action.
- IMPLEM-022: the expected offers in the tables are literals, not the output of `offers`.
- IMPLEM-023: one shared predicate (`offers`) for the screen and the reducer, with table rows on which both agree.
