# S15 round 3 accepted findings (reviews/S15-r3/)

Tally: `python3 tools/tally.py reviews/S15-r3` (2 Claude voters of the fallback lead and the Validator for each candidate). No Answerer decision. Harness v2.1 sections 4.2 and 4.4: round 3 corrects only accepted MAJOR and BLOCKER findings; the step-back note after round 2 changed the method, so one more round runs for the open MAJOR. Every accepted MINOR finding is a known issue (reviews/S15-known-issues.md).

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MAJOR | fix |
| C2 | MINOR | MINOR | known issue |
| C3 | MINOR | MINOR | known issue |
| C4 | MINOR | MINOR | known issue |
| C5 | MINOR | MINOR | known issue |
| C6 | MINOR | MINOR | known issue |
| C7 | MINOR | MINOR | known issue |
| C8 | MINOR | - | known issue |
| C10 | MINOR | MINOR | known issue |
| C9 | rejected (2 of 3 NOT REAL) | - | none |

## Validator correction instruction

**CORRECTION INSTRUCTION (C1).**
- Binding behaviour (AC14, E93, S15-G18, AC4):
  1. When the person selects "Load the stored draft" and also sends, in each order and with each response first, the stored draft stays. No CC5 goes without a later input.
  2. At the end the box holds the stored text, or the conflict shows again with its two actions.
  3. Round 1 C2 stays: an exact resend with an older version still empties the sent text of this tab with one CC5 `""`.
  4. `conflictKeepMine` together with a send keeps its present result.
- Layer: `sendAccepted` in `composer.mjs`.
- Non-binding way (trialled): when `state.sending` is set and `state.text !== state.sending.body.input`, the box changed during the send. Only a `loadSaved` result can do that, because a locked box refuses input. Keep `state.text` in place of `""`. The existing `flush` then finds no unsaved text.
- Do not only ignore Enter during a choice: the AC14 list of send conditions does not name that case.
- Failing tests to commit first:
  - `tests/client/conversations.test.mjs`, `E93: load the stored draft together with a send keeps the draft of the other tab`. Input (`twoTabs`): B saves `NOTE_OF_B`; A types `Mine`; 1,000 ms pass; the conflict shows; hold CR2 and CC2; click `[data-conflict-load]` and press Enter, in both orders; release CR2 first, and then CC2 first; 5,000 ms pass. Expected: one turn `Mine`; the stored text is `NOTE_OF_B` at version 1; the only CC5 is `[0, 'Mine', false]`; the box holds `NOTE_OF_B`, or the conflict shows.
  - `tests/client/composer.test.mjs`: the same order on the reducer. Expected: no `saveDraft` effect after `sendAccepted`.
- Non-binding: `tests/client/composer-check.mjs` cannot see this defect. Its default budget has `acts: 0`, and `apply` sets `w.chosen` for both actions. Set `w.chosen` at the choice only for `keepMine`. After a load, set it only when the person types or sends in an unlocked box. With this change and `--acts 1` the check finds C1 at HEAD and no violation with the trial correction.
- Scope limits: client only. No change of CC2, CC5 or the receipt. Keep E89, E90, E93, E112 to E114 and E117 green.

