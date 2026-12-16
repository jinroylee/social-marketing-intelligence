# S15 round 4 accepted findings (reviews/S15-r4/)

Tally: `python3 tools/tally.py reviews/S15-r4` (2 Claude voters of the lead and the Validator). Harness v2.1 4.4 and harness-v2 4.4 option 1 (run an extra round; recommended). Series note: rounds 1 to 4 accepted draft-state findings in `composer.mjs`; this correction changes the method from "compare the text" to "record the load as a fact".

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MAJOR | fix (partial of round 3 C1: an equal-text draft that the person loaded during a send is erased) |

## Validator correction instruction

**CORRECTION INSTRUCTION (C1; one root cause, one layer).**

- Binding behaviour (AC14, E93, S15-G18, AC4, accepted R3-C1):
  1. When the result of "Load the stored draft" arrives while a send is in progress, the stored draft stays, also when its text equals the sent text. This applies to `accepted` and `duplicate` receipts, each action order and each response order. No CC5 goes without a later input or send.
  2. At the end the box holds the stored text, or the conflict shows with its two actions.
  3. Keep the round 1 C2 result: an exact resend with an older version and no load during that send empties the sent text of this tab with one CC5 `""`.
  4. Keep the result of `conflictKeepMine` with a send (one CC5 `""`).
  5. Keep the AC14 "Observed draft" rule: with no load action, a stored text equal to the sent text is the known draft. Do not change that case.
- Layer: `src/smi_review/static/client/composer.mjs` only: `initialComposer`, the `loadSaved` branch of `logLoaded`, `sendAccepted`, and the local helper `unlocked`. Enter, the Send button and the receipt after `close()` (`conversations.mjs:196`) use the same reducer path, so `conversations.mjs` needs no change.
- Non-binding way (trialled): record the load as a fact, not as a text difference. Add a state field (for example `loaded`, false at the start). The `loadSaved` result sets it to `state.locked`. `sendAccepted` keeps `state.text` when it is true, else uses `""`. `sendAccepted` and `unlocked` set it to false. This replaces the comparison at line 197. Trial result: all 32 mounted runs and the 8 reducer runs are correct; the 78 tests of the two client test files and my matrix test pass (79); `composer-check.mjs --acts 1` gives 3,820,407 states and no violations.
- Failing tests to commit first:
  - `tests/client/conversations.test.mjs`, `E93: load the stored draft together with a send keeps an equal draft of the other tab`. Input (`twoTabs`): A types `Mine`; `server.otherTab('Mine')`; 1,000 ms pass; the conflict shows; hold CR2 and CC2; click `[data-conflict-load]` and press Enter in both orders; release CR2 first, then CC2 first; 5,000 ms pass. Expected: one turn `Mine`; stored `['Mine', 1]`; `draftSaves` is only `[[0, 'Mine', false]]`; the box holds `Mine` or the conflict shows. Second case with `twoTabs({lose: 'after'})` and a first Enter before `otherTab('Mine')`: the same with stored `['Mine', 2]`. Control `[data-conflict-keep]`: one more CC5 `""` at the stored version, and an empty box.
  - `tests/client/composer.test.mjs`, `E93: a draft loaded during a send stays when it equals the sent text`. Input: `input 'Mine'`, `draftDue`, `draftConflict`, `conflictLoadSaved`, `send r1` (and the opposite order), `logLoaded` with the `read` of the choice and `{state: 'saved', version: 1, text: 'Mine'}`, `sendAccepted {draftVersion: 1}`. Expected: no `saveDraft` effect; `text` is `Mine`; `locked` is false.
- Documents: the sentence in `src/smi_review/static/client/AGENTS.md` ("A draft that 'load the stored draft' puts in the box during a send is not the sent text: the receipt keeps it ...") already states the wanted behaviour. Change it only if the words no longer agree with the code.
- Non-binding, checker: `tests/client/composer-check.mjs` gives A and B different texts, so it cannot see C1. If tab B saves the text `a1`, the rule "a CC5 replaced the text of tab B" also reports the case of point 5 (no conflict action), which AC14 permits. The trial still gives that report. Do not add equal texts to the checker without an exception for that case.
- Scope limits: client only. No change of CC2, CC5, the receipt, the contract or the server. No new poll. Do not ignore Enter during a choice. Keep E89, E90, E93, E112 to E114, E117 and E118 green. Do not correct the known issues R3-C2 to R3-C10 here.

