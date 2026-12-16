# S15 round 3: Validator vote

## Activation and method
- `pwd`: `/Users/makinarocks/smi-h2/sources/validator/df5002bebf724e6a8c6ed971b6bba6ef/tree`
- `git rev-parse HEAD`: `158498aa2c6cfebb90b416acd2b9688802bb00f5` (equal to the pin). `git branch --show-current`: empty (detached).
- `git diff a9a34f7e HEAD` on the product paths: empty.
- Client probes: my own script on a copy of the client at HEAD, with the `setup` and `twoTabs` helpers of `tests/client/conversations.test.mjs` (simulated transport). A second copy at `86a5c8de` gives the state before round 2. A third copy holds a trial correction. All copies are in my scratchpad, not in the tree.
- Server probes: my own pytest file through the managed wrapper, run `validator-20261216132838-62164`, 4 passed.
- Trial correction (C1 to C6): the probes of C1 to C6 gave the wanted result, and the 76 existing tests of `composer.test.mjs` and `conversations.test.mjs` passed. I did not run the other suites on it.

| ID | Vote | Severity | Input |
|---|---|---|---|
| C1 | REAL | MAJOR | real, short time window |
| C2 | REAL | MINOR | real, rare |
| C3 | REAL | MINOR | real, rare |
| C4 | REAL | MINOR | real, rare |
| C5 | REAL | MINOR | real, rare |
| C6 | REAL | MINOR | real, rare |
| C7 | REAL | MINOR | real |
| C8 | NOT REAL | - | real |
| C9 | NOT REAL | - | synthetic |
| C10 | REAL | MINOR | synthetic, pre-existing |

## C1: REAL, MAJOR
**Evidence (own).** `saves` = [expected_head, text, keepalive].
```
{"action":"load","order":"click,Enter","first":"CR2","sends":[[1,"Mine",0]],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"stored":"","v":2}
{"action":"load","order":"Enter,click","first":"CR2","sends":[[1,"Mine",0]],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"stored":"","v":2}
{"action":"load","order":"click,Enter","first":"CC2","saves":[[0,"Mine",false]],"box":"long unsent note of tab B","stored":"long unsent note of tab B","v":1}
```
The real owner takes the same commands (PostgreSQL): `{"c":"C1","mineSave":[409,"conflict","conversation_draft_conflict"],"receiptDraftVersion":1,"storedAfterSend":"note of B","emptySave":[200,"saved",null],"storedAfter":""}`.
With `conflictKeepMine` the stored draft also ends empty. That is correct: the person chose to replace the text of B, and then sent that text.

**Severity.** AC14 fails: "`conflictLoadSaved` reads CR2 and replaces the local text with the server text" (E93: "the box holds the CR2 text, no CC5"). The input is reachable: the screen shows both actions during a send. The person asked for the text, and it is lost in all tabs. I do not vote BLOCKER, because it needs both actions in one request time and the CR2 result before the CC2 receipt. It is not new in round 2 (same output at `86a5c8de`).

**Root cause.** `sendAccepted` (`composer.mjs:193-203`) assumes that the box still holds the sent text and that the observed pair is a text of this tab. A `loadSaved` result during the send breaks both assumptions.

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

## C2: REAL, MINOR
**Evidence (own).**
```
{"name":"delete all","then":"60s","box":"","stored":"x","saves":[[0,"x",false]]}
{"name":"undo","then":"60s","box":"note","stored":"note plus","saves":[[1,"note plus",false]]}
{"name":"undo","then":"pagehide","box":"note","stored":"note","saves":[[1,"note plus",false],[2,"note",true]]}
{"name":"control","then":"60s","box":"xy","stored":"xy","saves":[[0,"x",false],[1,"xy",false]]}
```
**Severity.** AC14 fails: "at most one save in flight, the newest text wins" (E71: "one more save 1,000 ms after the last input once `draftSaved` arrives"). The sentence "No save occurs when the local text equals the last saved or loaded text" does not excuse it: after the receipt, the last saved text is the other one. The input is reachable but rare: the text must return to exactly the old saved text in the time of one CC5. Each later input, thread leave or page leave repairs it (shown above), so MINOR.

**CORRECTION INSTRUCTION (C2).**
- Binding behaviour: while a CC5 is in flight, a text that differs from the text of that CC5 is an unsaved text, also when it equals the older saved text. One more CC5 follows 1,000 ms after the last input, after `draftSaved`. A text that equals the text in flight makes no second CC5.
- Layer: the `input` case of `composer.mjs` (line 181).
- Non-binding way (trialled): compare with `state.saving ? state.saving.text : state.saved`.
- Failing tests to commit first:
  - `tests/client/composer.test.mjs`, `E71: a text that returns to the saved text during a save is saved after it`. Input: an empty draft at version 0; `input 'x'`; `draftDue`; `input ''`; `draftDue`; `draftSaved {version: 1}`. Expected: the `input ''` gives `schedule`, and the last event gives one `saveDraft` with text `''` and `expectedVersion` 1. Second case: loaded text `note`, then `note plus`, then `note`.
  - Control: the text returns to the text in flight. Expected: one CC5 in total.
- Scope limits: reducer only. E71, E94 and the "at most one save" rule stay.

## C3: REAL, MINOR
**Evidence (own).** All 8 cases (four leave kinds, thread open and not open) give `"saves":[[0,"Mine",false],[1,"Mine",false]],"stored":"Mine"`. At `86a5c8de` the open thread has the same flag for `pagehide`, hidden and link. There, a thread that is not open, and `close()`, made no second CC5.

**Why REAL.** AC13: "the screen sends one CC5 at once when the local text differs from the last saved or loaded text (`keepalive: true`). This applies to each thread that the page holds in memory". S15-G18 stops automatic saves only "until the user chooses", and here the person has chosen. The sentence "a draft conflict drops the intent" is about a conflict that arrives after the leave.

**Severity.** The input is reachable but rare: a leave in the time of one CR2 read after a click. The CC5 goes in every case that I ran, and the stored text is correct. By reading, text is lost only when the browser ends the page during that later CC5.
I do not apply the rule "PARTIAL of an accepted MAJOR". The accepted class of R2 C3 is a page leave that does not reach a thread that is not open, with "a save or a send in flight". That class is corrected. This case has another cause (`composer.mjs:264-271`), and it also occurs in the open thread. If the coordinator reads the class as the full AC13 sentence, the rule gives MAJOR. The instruction is the same.

**CORRECTION INSTRUCTION (C3).**
- Binding behaviour: a page leave while the CR2 read of `conflictKeepMine` is in flight keeps its intent. When the read gives the stored version, the one CC5 of the local text goes with `keepalive: true`. At most one save is in flight.
- `conflictLoadSaved` sends nothing on a leave (E93 "no CC5").
- When the read of the action fails, the conflict stays (E117) and no save goes.
- Layers: `threadLeave`/`pageLeave`, the `keepMine` end of `logLoaded`, and `logFailed` in `composer.mjs`. `conversations.mjs` needs no change.
- Non-binding way (trialled): let `holds` accept `resolving === 'keepMine'`; flush with `next.leaving ?? 'timer'`; clear `leaving` in `logFailed`.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `AC13: a page leave during the read of "Keep my text" saves with keepalive`. Input (`twoTabs`, `PAGE_LEAVES`): a conflict; hold CR2; click `[data-conflict-keep]`; each of the four leaves, with C open and with C2 open; release CR2. Expected: the CC5 list is `[[0,'Mine',false],[1,'Mine',true]]`. Controls: no leave, and a thread switch only, give `false`; `[data-conflict-load]` gives no second CC5.
- Scope limits: the known limit of a page that the browser destroys stays.

## C4: REAL, MINOR
**Evidence (own).** State, box and number of turns:
```
{"action":"keep","end":"deleted","focus":false,"afterClick":[null,"Mine",1],"after15s":["deleted",null,0]}
{"action":"load","end":"notFound","focus":false,"afterClick":[null,"Mine",1],"after15s":["notFound",null,0]}
{"action":"keep","end":"deleted","focus":true,"afterClick":["deleted",null,0],"after15s":["deleted",null,0]}
```
`expired` is the same. At `86a5c8de` each click clears the thread, so round 2 caused this. The second caller also fails: for a save that waits after a receipt, the own CR2 read gives `deleted`, and the result is `{"open":true,"ownReads":1,"box":"late","state":null}`.

**Severity.** AC13 fails: "When a CR2 read or a command of an open screen returns ... a CR2 `state` `deleted` or `expired`, the screen clears the thread" (S15-G32: "at its next read or command"). E117 second case does not excuse it: this read did not fail. The input is reachable but rare: a conflict must show, the thread must go, and the person must click before the next revalidation. A window `focus` event also reads CR2 and clears the thread first (`focus: true`). The thread clears at the next revalidation, at most 15 s later, so MINOR.

**CORRECTION INSTRUCTION (C4).**
- Binding behaviour: when the own CR2 read of a draft decision returns `state` `deleted` or `expired`, or the reason `conversation_deleted`, `conversation_expired` or `conversation_not_found`, the screen clears that thread and shows its `CLEARED_TEXT`. A read that fails for another reason keeps E117: the conflict and both actions show again.
- Layer: `readStoredDraft` in `conversations.mjs`. Use the existing `CLEARING`, `reasonOf` and `clearThread(entry.id, ...)`, which also handles a thread that is not open. After `close()`, do not change the DOM.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `E106: a draft decision that finds the thread gone clears it`. Input: a conflict; CR2 then gives `deleted`, `expired` (both with `draft` null) or the `conversation_not_found` error; click each action. Second case: after a receipt with the view read held, type `late`, let 1,000 ms pass, and the own read gives `deleted`. Expected without more time: `[data-conversation-state]` is `deleted`, `expired` or `notFound`; no composer and no turn show; no CC5 goes. Control: the error `unavailable` keeps the conflict and both actions.
- Scope limits: no new read and no new poll.

## C5: REAL, MINOR
**Evidence (own).** The stub refuses an old head as AC4 says:
```
{"name":"slow CR2","sends":[1,1],"head":2,"box":"two","msg":"Another window added a turn first. The log was read again. Send again to add your question after it.","afterThirdEnter":{"turns":2,"box":""}}
{"name":"joined older read","sends":[1,1],"head":2,"box":"two","msg":"Another window added a turn first. ..."}
{"name":"control","sends":[1,2],"head":3,"box":"","msg":null}
```
The real owner gives 409 `conversation_head_conflict` for the second send at the old head, and the first receipt holds `"head": 1`.

**Severity.** No row says that `sendAccepted` takes the head. The definition of CC2 and E92 reserve `conversation_head_conflict` for a head that another send moved, and the K1 receipt holds `head`. So the screen tells the person a false fact and refuses a correct follow-up ("sends follow-ups", Objective). The input is reachable but rare. The text stays and the next Enter works, so MINOR.

**CORRECTION INSTRUCTION (C5).**
- Behaviour: after an accepted or duplicate receipt, the next send of this tab uses a head that is not below the receipt `head`. E92 stays for a real conflict. A late CR2 read does not move the head back (`logLoaded` already has this rule).
- Layers: the two `sendAccepted` dispatches in `sendTurn` (`conversations.mjs:196` and `:205`), and the `sendAccepted` case of `composer.mjs`.
- Non-binding way (trialled): add `head` to the event and take the larger value. A receipt `head` that is not an integer changes nothing.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `AC14: a second send after the receipt uses the head of the receipt`. Input: a stub that refuses an old head and gives `head` in the receipt; hold the CR2 read after the receipt (second case: a revalidation that started before the send); send `one`, then `two`. Expected: `expected_head` 1 and 2, two turns, no conflict text. The `twoTabs` receipt must give `head: server.head`, because the default stub value is 1.
- Non-binding: the joined older CR2 read also shows the new turn late. No row gives a time for that.
- Scope limits: no server change.

## C6: REAL, MINOR
**Evidence (own).** [thread C2 open, its box, state text]:
```
{"why":"conversation_deleted","before":[true,"unsaved note in C2"],"after":[false,null,"deleted"],"savesC2":0}
{"why":"conversation_expired","before":[true,"unsaved note in C2"],"after":[false,null,"expired"],"savesC2":0}
{"why":"conversation_not_found","before":[true,"unsaved note in C2"],"after":[false,null,"notFound"],"savesC2":0}
{"why":"conversation_state_unreadable","before":[true,"unsaved note in C2"],"after":[true,"unsaved note in C2",null],"savesC2":1}
```
**Severity.** AC13 fails: "the screen clears the thread" means the thread of the command, and "Composer text ... stay per thread in memory between threads". The input is reachable but rare: the thread must already be gone, and the person must open another thread before the response. At most the text since the last save is lost, so MINOR.

**CORRECTION INSTRUCTION (C6).**
- Binding behaviour: a clearing refusal of CC6 clears the conversation that the command names, and no other. Its composer memory goes. The open thread, its text and its scheduled save stay.
- Layer: `deliberate` in `conversations.mjs:270-291`. Give it the conversation ID of CC6, and none for CC1. The retry button must pass the same ID.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `AC13: a late refusal of a deletion clears only its own thread`. Input: hold CC6 of C; open C2; type `unsaved note in C2`; release CC6 with each of the three `CLEARING` reasons; 1,000 ms pass. Expected: C2 stays open with its text, one CC5 of C2, and no cleared text. Control: C still open gives the cleared text.
- Scope limits: client only. A refresh of the rail is non-binding.

## C7: REAL, MINOR
**Evidence (own).** Real owner: `{"c":"C7","prepare":[200,"prepared","unavailable"],"status":"blocked","reason":"cost_scope_not_found","modelCalls":0}`. Screen: `{"locale":"en","code":"cost_scope_not_found","inMap":false,"text":"Unknown value"}`, KO `알 수 없는 값`. Control `cost_control_missing`: "No cost control is configured for the model route."

**Severity.** E38 fails: "real owner output of every ... answer reason ...: catalog text at each leaf". The Risk flags list the reason codes of `execute_request`, which passes this code on. The fallback of E35 and E107 is for codes that are not known. The input is real: a configured model route before `configure-cost-scope`. The state `unavailable` is correct and no raw code shows; only the reason is not useful, so MINOR.

**CORRECTION INSTRUCTION (C7).**
- Binding behaviour: `cost_scope_not_found` has an EN and a KO text in `CONVERSATION_ANSWER_REASON_TEXT`, with the same keys in both catalogs. The unknown-code fallback stays.
- Class: check each `cost_codes.*` that `UsageAccounting.begin_operation` and the operation adapters can raise through `execute_request`. By reading, `cost_measurement_conflict` (`src/smi_costs/admission.py:172`) is also possible, when a final report arrives during the call. Give it a text too. Codes that need a wrong internal call can keep the fallback.
- Layers: `catalogs.mjs` (the map, its comment, EN and KO keys `conversation.answerReason.*`). No owner change.
- Failing tests to commit first: `tests/client/conversations.test.mjs`, in the E107 group: `cost_scope_not_found` and `cost_measurement_conflict` give their own EN and KO text, not `conversation.value.unknown`. `tests/test_conversation_display.py`: a turn prepared with a route whose `scope_id` is not configured gives `blocked` with `cost_scope_not_found`, and that code is in the map.
- Scope limits: no new public reason and no change of `smi_costs.codes`.

## C8: NOT REAL
**Evidence (own, PostgreSQL).**
```
{"act":"cancel","sameAsFirstExceptStatus":true,"again":["duplicate","accepted"],"cr2":"cancelled","cc3":[409,"conflict","conversation_turn_cancelled"],"extraModelCalls":0}
{"act":"prepare","sameAsFirstExceptStatus":true,"again":["duplicate","accepted"],"cr2":"complete","cc3":[200,"duplicate","complete"],"extraModelCalls":0}
```
The output is as claimed, but no requirement says that it is wrong.
- The duplicate is the original receipt with another `status`. AC4: "an exact replay is `duplicate` with the original turn". `docs/local-review.md:100` gives the same rule for the S12 commands: "returns the original receipt".
- "`state` is a turn state or null": `accepted` is a turn state. The text does not say the current state.
- AC7 binds CR2 and CR3 to `turn_state` ("CR2 and CR3 call it"), not a receipt.
- E89 wants a CC3 after the duplicate. For a cancelled turn it gets 409, and the screen shows the correct text: "A person stopped this turn. It gets no answer." The log shows `cancelled`.

**CORRECTION INSTRUCTION (only if accepted; non-binding).** Give the current `turn_state` in the duplicate receipt of CC2 through the existing `Conversations._state`, with no change of `turn_id`, `head` or the request digest. Test first in `tests/test_conversations.py`: replay CC2 after CC4 gives `state` `cancelled`, after CC3 the answer state, and before both `accepted`. E89 must stay: a turn that did not start still gets one CC3.

## C9: NOT REAL
**Evidence (own, PostgreSQL).**
```
{"shape":"question_4001","first":[400,"invalid_request",null],"started":true,"retry":[409,"conflict","conversation_turn_preparing"],"answers":0,"calls":0,"cr3":"preparing"}
{"shape":"duplicate_ordinal", ... the same}
{"shape":"eleven", ... the same}
{"shape":"control","first":[200,"prepared","partial"],"started":true,"retry":[200,"duplicate","partial"],"answers":1}
```
The output is as claimed, but it follows the contract.
- AC6: "Otherwise it fixes the context (AC5), sets `preparation_started_at` ..., and commits. Then it calls `KnowledgeAssistant.ask`". "When `ask` raises, CC3 answers by the K1 reason rule ... The turn keeps `preparation_started_at`, so its state is `preparing` and then `interrupted`". An `invalid_` code is 400 with reason null.
- "A wrong shape raises `invalid_question_context` before any row" is the rule of the `ask` port. There is no answer row (`answers` 0).
- AC5 names one damaged context that is refused before a write: "a stored context above 16,384 item bytes". The `_fix_context` docstring is about the same bound. `docs/knowledge.md:406` adds bounds, ordinals out of range and a damaged `cancelled_at`. None of the three shapes is in these lists.
- The input is synthetic: it needs SQL changes. CC2 refuses 4,001 bytes, the ordinals are unique, and the window has at most 10 turns. There is no 503, no model call and no cost.

**CORRECTION INSTRUCTION (only if accepted; MINOR at most; non-binding).** Build the `QuestionContext` inside the transaction of `prepare`, before the first UPDATE, and map its refusal to `conversation_state_unreadable`. Test first in `tests/test_conversations.py`, beside `test_ac5_prepare_refuses_a_stored_context_over_the_port_bound_before_any_write`: the three shapes give 409 `conversation_state_unreadable`, an equal `snapshot` and no model call. No change of `QuestionContext` or `ask`.

## C10: REAL, MINOR (pre-existing owner line)
**Evidence (own, PostgreSQL).** Status of CR2, CR3 and CR4: `{"c":"C10","before":[200,200,200],"selectedUnknown":[503,503,503],"inputUnknown":[200,200,200]}`. An unknown ID in `input_support_ids` is already handled (`usable` false). Only `selected_support_ids` is not checked.

**Severity.** AC8 fails: "CR3 answers 200 for each turn state", and for a damaged answer row E26 wants "no exception at the driver, loader or projection". The input is synthetic (SQL changes only), so MINOR at most. The indexing is in the baseline too (`git show 0c17ac1c:src/smi_assistant/store.py`, line 189). R2-C4 is about other rows, so this is not a repeat, but the result is the same kind of known issue.

**CORRECTION INSTRUCTION (C10).**
- Binding behaviour: CR2, CR3 and CR4 answer 200 when a stored selected ID is not a support fact of the pinned query. No finding shows for that answer, and its turn state is `unavailable`.
- Layer: `KnowledgeAssistant.read` in `src/smi_assistant/store.py`. Non-binding way: `usable` also needs each selected ID in `by_id`, as it does for the input IDs. I did not trial this. Note that CR3 then gives `withheld_reason` `answer_source_withdrawn` by its definition (`succeeded` and `usable` false).
- Failing test to commit first: `tests/test_conversation_unreadable.py`, `test_e26_an_unknown_selected_support_id_reads_unavailable`. Input: an answered turn; SQL sets `selected_support_ids` to one random UUID. Expected: CR2, CR3 and CR4 200; state `unavailable`; `findings` `[]`. Control: the untouched answer stays the same.
- Scope limits: no change for readable values and no new public reason. R2-C4 and R2-C5 stay known issues.

## Root causes
- No two candidates have one root cause. C1, C2 and C3 are three separate conditions in `composer.mjs`. C4 is in `readStoredDraft`, C5 in the receipt event, and C6 in `deliberate`.
- C1 and C2 are again draft-state defects of the series of rounds 1 and 2. C1 is the only one that loses a stored text of another tab. If C1 goes back to the Implementor, I suggest (non-binding) to extend `composer-check.mjs` as C1 says and to add one move "A returns to the saved text". With these two changes the check finds C1 and C2 at HEAD, and no violation with the trial correction.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"NOT REAL","severity":null,"own_repro":true}
{"candidate":"C9","voter":"validator","vote":"NOT REAL","severity":null,"own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
