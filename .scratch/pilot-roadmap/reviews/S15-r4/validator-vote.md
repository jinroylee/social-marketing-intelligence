# S15 round 4: Validator vote

Source `6d02155b11932470c8859212fac2941bf45e633f`; product files equal `badbc5f5` (`git diff --stat badbc5f5 HEAD -- src tests docs tools` is empty).
All probes ran on copies of `static/` and `tests/client/` in my scratchpad. No database test was necessary. The full suite did not run again.

## C1: REAL, MAJOR (PARTIAL of the accepted MAJOR R3-C1)

### Own reproduction

1. Reducer, my own script (`reducer-probe.mjs`): `input 'Mine'`, `draftDue`, `draftConflict`, then load and send in each order, stored draft `Mine` at version 1, receipt `draftVersion: 1`.
   ```text
   {"b":"Mine","sendFirst":false,"first":"read","savesAfterConflict":[[1,""]],"box":"","conflicted":false}
   {"b":"Mine","sendFirst":true,"first":"read","savesAfterConflict":[[1,""]],"box":"","conflicted":false}
   {"b":"other","sendFirst":false,"first":"read","savesAfterConflict":[],"box":"other","conflicted":false}
   {"b":"other","sendFirst":true,"first":"read","savesAfterConflict":[],"box":"other","conflicted":false}
   ```
   With the receipt first, no save goes and the box keeps the text, for both texts.
2. Mounted screen, my own matrix with the tracked `setup` and `twoTabs` helpers: receipt accepted or duplicate, load or keep, Enter or the Send button, each action order, each response order (32 runs). HEAD: `8 orders erased the loaded draft`, exit 1. The 8 are: load, CR2 first, for both receipts, both action orders and both send controls.
   ```text
   {"kind":"accepted","action":"load","via":"enter","sendFirst":false,"first":"read","turns":1,"stored":["",2],"later":[[1,"",false]],"box":"","conflict":false}
   {"kind":"duplicate","action":"load","via":"enter","sendFirst":true,"first":"read","turns":1,"stored":["",3],"later":[[2,"",false]],"box":"","conflict":false}
   ```
3. Cause: `composer.mjs:197` finds "the box changed during the send" from a text comparison. A loaded draft with the same text as the sent text gives no difference. The box becomes `""`, `saved` is `Mine`, and `flush` (line 201) saves `""` at the version of tab B.
4. Baseline: `composer.mjs` is not in `0c17ac1c` (exit 128). The defect is not pre-existing.

### Requirement and severity

- Binding sentence (accepted R3-C1, item 1): "When the person selects 'Load the stored draft' and also sends, in each order and with each response first, the stored draft stays. No CC5 goes without a later input." E93: "load saved: the box holds the CR2 text, no CC5". The sentence has no exception for equal text.
- Reachable: yes, real input. Two tabs of one thread with the same typed text, and the ordinary conflict action. It is not synthetic.
- Severity in one sentence: E93/AC14 fails ("load saved: the box holds the CR2 text, no CC5") on input that the normal two-tab screen can produce, and the REVIEW.md partial-correction rule keeps MAJOR when "the rest of the class still fails the same binding sentence on real input".

### Points against, for the tally

- Without the partial rule I would give MINOR: equal text in two tabs is rare, the response order must be CR2 first, and the erased text is also the text of the saved turn, so no unique words are lost.
- AC14 also says that, when the body carried an older draft version, "after the receipt one CC5 with text `""` goes at the known version (S15 r1 C2)". Read alone, this allows the result. It does not refute C1: the same sentence also covered the distinct-text case, which round 3 accepted, and item 3 of that instruction limits it to "the sent text of this tab". The result also depends only on the response order (CC2 first keeps the draft), so the present code does not apply either reading consistently.

### CORRECTION INSTRUCTION (C1; one root cause, one layer)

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

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
```
