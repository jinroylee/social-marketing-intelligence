# S15 round 3 candidates (no votes)

Head `158498aa2c6cfebb90b416acd2b9688802bb00f5`; baseline `0c17ac1c4cef7995c941dc4943cdbb42b757868c`. Sources: verify-r2.md (its one PARTIAL item), hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md. 12 raw items from the hunts and the verify step are 10 candidates after the merge (C2 and C4 each join two findings). No finding was dropped.

| ID | Lens finding | Class tag | Proposed severity | Input | PRE-EXISTING |
|---|---|---|---|---|---|
| C1 | L3-1 | composition-order | MAJOR | real | no |
| C2 | L1-1, L3-2 (merged) | composition-order | MAJOR by L1, MINOR by L3 | real | no |
| C3 | verify step, PARTIAL of accepted R2 C3 (MAJOR) | behaviour-change / composition-order | MAJOR (original severity of R2 C3 retained) | real | no |
| C4 | L1-2, L4-1 (merged) | behaviour-change / registry-drift | MAJOR by L4, MINOR by L1 | real | no |
| C5 | L3-3 | composition-order | MINOR | real | no |
| C6 | L3-4 | behaviour-change | MINOR | real | no |
| C7 | L4-2 | registry-drift | MINOR | real | no |
| C8 | L3-5; the same output in L4 "Considered and not reported" | behaviour-change | MINOR | real | no |
| C9 | L2-1 | hostile-input | MINOR | synthetic | no |
| C10 | L2-2 | hostile-input | MINOR | synthetic | yes |

## C1 — A conflict choice ("Load the stored draft") together with a send empties the stored draft of the other tab

- Lens finding: L3-1
- Class tag: composition-order
- Proposed severity: MAJOR
- PRE-EXISTING: no (file new in S15)
- File: `src/smi_review/static/client/composer.mjs:193-199` (`sendAccepted` empties `text`, then flushes against the known pair), with `:258-263` (the `conflictLoadSaved` result is applied while a send holds the lock) and `:126-140` (`trySend` does not look at `resolving`). The screen offers both: `conversations.mjs:460-465`.
- Expected: AC14 "`conflictLoadSaved` reads CR2 and replaces the local text with the server text"; E93 second case "load saved: the box holds the CR2 text, no CC5"; S15-G18; AC4 (a CC2 whose `draft_version` is not the current one does not change the stored draft). AC14 also has the rule of S15 r1 C2: "When its body carried an older draft version than the client knows, the server kept the saved text: after the receipt one CC5 with text `""` goes at the known version", which is written for an exact resend.
- Actual: the CR2 result puts the text of tab B in the box and makes its version the known version. The CC2 receipt has the same draft version, so `sendAccepted` empties the box and sends CC5 `""` at that version. The stored text of tab B is gone and no tab shows it.
- Input: REAL. Two tabs of one thread; tab B saves a draft; tab A types and gets the conflict; the person uses Enter and "Load the stored draft" (either order) and the CR2 result comes before the CC2 receipt. Simulated transport.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/conflict-choice-send.mjs` (`saves` = [expected_head, text, keepalive])
```
{"action":"load","order":"click then Enter","conflict":true,"boxAfterRead":"long note of tab B","box":"","sends":[[1,"Mine",0]],"saves":[[0,"Mine",false],[1,"",false]],"serverDraft":"","serverVersion":2}
{"action":"load","order":"Enter then click","conflict":true,"boxAfterRead":"long note of tab B","box":"","sends":[[1,"Mine",0]],"saves":[[0,"Mine",false],[1,"",false]],"serverDraft":"","serverVersion":2}
{"action":"load","order":"control: click, wait, no send","conflict":true,"boxAfterRead":"long note of tab B","box":"long note of tab B","sends":[],"saves":[[0,"Mine",false]],"serverDraft":"long note of tab B","serverVersion":1}
```
- Instances: `conflictLoadSaved`, both orders. `conflictKeepMine`, both orders, uses the same branch and also ends with the stored draft `""`; there the person chose to replace the text of B.

## C2 — A text that goes back to the last saved text while a CC5 is in flight is not saved

- Lens finding: L1-1, L3-2 (merged)
- Class tag: composition-order
- Proposed severity: MAJOR by L1, MINOR by L3
- PRE-EXISTING: no (file new in S15)
- File: `src/smi_review/static/client/composer.mjs:181` (`text === state.saved` cancels the timer and clears `due`, although `state.saving` holds another text) and `:215-220` (`draftSaved` saves again only with `due` or `leaving`).
- Expected: AC14 "Draft saves: one save 1,000 ms after the last input, at most one save in flight, the newest text wins" and "No save occurs when the local text equals the last saved or loaded text"; E71 (input during the save, then `draftSaved`: one more save 1,000 ms after the last input).
- Actual: no CC5 follows the receipt. The box holds the newest text, the stored draft keeps the older text, and a page load shows the older text. A later input or a page/thread leave repairs it.
- Input: REAL. Type, wait 1,000 ms so that CC5 starts, then delete or undo the text before the CC5 response. Simulated transport.
- Reproduction 1: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/probes/l1-return-to-saved.mjs`
```
{"original":"","box":"","serverText":"temporary","posts":["temporary"],"saving":null,"scheduledTimers":false}
{"original":"saved note","box":"saved note","serverText":"temporary","posts":["temporary"],"saving":null,"scheduledTimers":false}
```
- Reproduction 2: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/revert-during-save.mjs`; `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/controls.mjs`
```
{"name":"delete all","box":"","serverDraftAfter60s":"x","saves":[[0,"x",false]]}
{"name":"undo one word","box":"a stored draft","serverDraftAfter60s":"a stored draft plus","saves":[[1,"a stored draft plus",false]]}
{"name":"control: other text","box":"xy","serverDraftAfter60s":"xy","saves":[[0,"x",false],[1,"xy",false]]}
{"probe":"revert","stored":"x","boxAfterReload":"x","storedAfterPagehide":""}
```
- Instances: one branch; the saved text can be empty or not empty; every thread.

## C3 — A page leave during the CR2 read of "Keep my text" is lost: the follow-up CC5 has `keepalive` false

- Lens finding: verify step, PARTIAL of accepted R2 C3 (MAJOR)
- Class tag: behaviour-change / composition-order
- Proposed severity: MAJOR (original severity of R2 C3 retained)
- PRE-EXISTING: no (file new in S15)
- File: `src/smi_review/static/client/composer.mjs:271` (a choice in progress is excluded from the branch that keeps the leave intent) and `:264-265` (the completed "Keep my text" choice flushes in mode `timer`). Adapter: `conversations.mjs:182` (`pageLeave` for each thread in memory), `:224` (`readStoredDraft` also runs after a leave or close), `:234` (`saveDraft` passes `keepalive`).
- Expected: AC13 "On `pagehide`, on `visibilitychange` to hidden and on a click of a link that leaves the screen, the screen sends one CC5 at once when the local text differs from the last saved or loaded text (`keepalive: true`). This applies to each thread that the page holds in memory (S15 r2 C3)"; S15-G20.
- Other text that applies: the accepted correction instruction of R2 C3 (inputs/S15-r2-accepted.md) says "A thread with a save or a send in flight then makes its follow-up save with `keepalive: true`" and does not name a conflict-choice read. AC14 says "`draftConflict` stops automatic saves" and "a draft conflict drops the intent". Known limit in S15-decided.md: when the browser destroys the page while a CC5 or the CR2 read after a receipt is in flight, the newer text is not saved.
- Actual: the person selects "Keep my text"; its CR2 read is in flight; a page leave occurs; `pageLeave` keeps no intent; when the read returns, the CC5 goes with `keepalive` false.
- Input: REAL. Second tab saves a draft; the person types, gets the conflict, selects "Keep my text", and leaves before the CR2 response. Simulated transport.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/probes/verify-ui-probe.mjs` (`saves` = [expected_head, text, keepalive]; `inactive` = another thread is open)
```
{"case":"conflict keep mine read then pagehide","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then hidden","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then link","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then close","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then pagehide","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then hidden","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then link","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then close","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
```
- Instances: the four leave kinds, with the thread open and not open (8 cases).

## C4 — The CR2 read of a draft decision that finds the conversation deleted, expired or not found does not clear the thread

- Lens finding: L1-2, L4-1 (merged)
- Class tag: behaviour-change / registry-drift
- Proposed severity: MAJOR by L4, MINOR by L1
- PRE-EXISTING: no (file new in S15; the client before round 2, 86a5c8de, cleared the thread)
- File: `src/smi_review/static/client/conversations.mjs:223-228` (`readStoredDraft`).
- Expected: AC13 "When a CR2 read or a command of an open screen returns `conversation_deleted`, `conversation_expired`, `conversation_not_found` or a CR2 `state` `deleted` or `expired`, the screen clears the thread (log, composer and sources) and shows the catalog text of that state"; S15-G32; E106; `docs/local-review.md:723`.
- Other text that applies: E117 second case and AC14: when the read of the action fails, the conflict stays and the two actions show again.
- Actual: a CR2 body with `state` `deleted` or `expired` (and `draft` null), or the error `conversation_not_found`, becomes `logFailed`. The log, the box text and both conflict actions stay and no text says that the conversation is gone. The next timed CR2 revalidation clears the thread (15 s in the probe).
- Input: REAL. Tab A shows a draft conflict; tab B deletes the conversation, or its retention ends; the person in A selects one of the two actions. Simulated transport.
- Reproduction 1: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l4-probes/clear.mjs`
```
{"end":"deleted","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"deleted","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"expired","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"expired","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"conversation_not_found","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"conversation_not_found","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
```
- Control, the client at 86a5c8de: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l4-probes/clear-before-r2.mjs`
```
{"end":"deleted","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"deleted","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"expired","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"expired","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"conversation_not_found","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"conversation_not_found","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
```
- Reproduction 2: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/probes/l1-deleted-draft-read.mjs`
```
{"action":"load","kind":"deleted","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"load","kind":"expired","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"load","kind":"not-found","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"keep","kind":"deleted","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"keep","kind":"expired","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"keep","kind":"not-found","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
```
- Instances: both conflict actions (reproduced). The own CR2 read of a save that waits after a send receipt uses the same function (by reading only).

## C5 — After an accepted send, the next send of the same tab can get a false "another window added a turn" head conflict

- Lens finding: L3-3
- Class tag: composition-order
- Proposed severity: MINOR
- PRE-EXISTING: no (file new in S15)
- File: `src/smi_review/static/client/composer.mjs:193-203` (`sendAccepted` does not take the new head) and `src/smi_review/static/client/conversations.mjs:205` (the receipt field `head` is not passed on) and `:209` (`view.refresh` can join a CR2 read that started before the CC2).
- Expected: the K1 receipt holds `head` (contract line 48); AC4 and E92: `conversation_head_conflict` is for a head that another send moved; E91 and S15-G16: the box accepts input after the receipt.
- Other text that applies: AC14 "`sendConflict` (head) unlocks, keeps the text, reads CR2 again and uses the new head for the next send". AC14 does not say that `sendAccepted` takes the head.
- Actual: until a CR2 read that started after the receipt returns, the next CC2 names the old head, gets 409, and the screen says "Another window added a turn first". The text stays, and the next Enter after the CR2 read is accepted.
- Input: REAL. One tab, two quick questions, with a slow CR2 response, or with a revalidation or poll in flight at the first send. Simulated transport.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/second-send-head.mjs`; `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/controls.mjs`
```
{"name":"CR2 after the receipt is slow","sends":[[1,"question one",0],[1,"question two",null]],"accepted":1,"serverHead":2,"box":"question two","error":"Another window added a turn first. The log was read again. Send again to add your question after it."}
{"name":"a revalidation started before the send","sends":[[1,"question one",0],[1,"question two",null]],"accepted":1,"serverHead":2,"box":"question two","error":"Another window added a turn first. The log was read again. Send again to add your question after it."}
{"name":"control: CR2 returned","sends":[[1,"question one",0],[2,"question two",1]],"accepted":2,"serverHead":3,"box":"","error":null}
{"probe":"third Enter","sends":[[1,"one",0],[1,"two",null],[2,"two",1]],"accepted":2}
```
- Second effect: with a joined older read, the accepted turn is not in the log until the next CR2 read; `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/second-send-visible-turn.mjs`: `{"sends":[[1,"question one",0]],"newTurnShowsAfterSeconds":15}` (CC3 held).

## C6 — A late refusal of a delete in thread A clears thread B and drops its unsent text

- Lens finding: L3-4
- Class tag: behaviour-change
- Proposed severity: MINOR
- PRE-EXISTING: no (file new in S15)
- File: `src/smi_review/static/client/conversations.mjs:284` (`deliberate` clears `thread.id`, the thread that is open when the response comes).
- Expected: AC13 "When a CR2 read or a command of an open screen returns `conversation_deleted` ... the screen clears the thread (log, composer and sources)"; AC13 "Composer text, caret selection and scroll position stay per thread in memory between threads". `turnCommand`, `sendTurn`, `saveDraft` and the success path of the delete use the ID of the command.
- Actual: thread B closes with the text "This conversation is gone. Its owner chose to delete it." and its composer memory is deleted. Text that the 1,000 ms save did not yet store is lost.
- Input: REAL but rare. Thread A was deleted in another tab (or expired); the person deletes it here, opens thread B before the response, and types. Simulated transport.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/delete-other-thread.mjs`; `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/controls.mjs`
```
{"reason":"conversation_deleted","before":[true,"unsaved note in thread 2"],"openThread":null,"boxShown":null,"cleared":"This conversation is gone. Its owner chose to delete it.","c2Saves":0}
{"reason":"control: conversation_state_unreadable","before":[true,"unsaved note in thread 2"],"openThread":"c0000000-0000-4000-8000-000000000002","boxShown":"unsaved note in thread 2","cleared":null,"c2Saves":1}
{"probe":"C2 opened again","box":"","savesOfC2":0}
```
- Instances: one code line; CC6 with each `CLEARING` reason (`conversation_deleted` was run).

## C7 — The installed answer reason `cost_scope_not_found` has no catalog text

- Lens finding: L4-2
- Class tag: registry-drift
- Proposed severity: MINOR
- PRE-EXISTING: no as a missing catalog text (the owner emits the same code at the baseline, and the retired page printed the raw code)
- File: consumer `src/smi_review/static/client/catalogs.mjs:3955` (`CONVERSATION_ANSWER_REASON_TEXT`). Emitter `src/smi_costs/store.py:188`, through `execute_request` (`src/smi_campaigns/responses/__init__.py:140`) and `src/smi_assistant/store.py:156`, which stores it as the reason of a `blocked` answer.
- Expected: E38 "real owner output of every ... answer reason ...: catalog text at each leaf"; contract Risk section (line 328): the answer reasons include "the cost refusal and meter codes of `smi_costs.codes`"; AC13 "`answer.reason` and `missing_information` are code leaves with catalog text and a fallback".
- Other text that applies: E35: an unknown code (`future_reason`) gives the catalog fallback text. E107: "catalog text for each code, or the fallback text; no code token in element text".
- Actual: the screen shows "Reason: Unknown value" (KO "사유: 알 수 없는 값").
- Input: REAL. The model route is configured, `configure-cost-scope` was not run (`docs/user-guide.md:1126`), and a question that has published support is asked.
- Reproduction, owner on PostgreSQL: `pytest /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l4-probes/test_l4_probe.py` through the managed wrapper, 2 passed:
```
PROBE {"case": "no cost scope", "state": "unavailable", "status": "blocked", "reason": "cost_scope_not_found"}
```
- Reproduction, screen: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l4-probes/codes.mjs`
```
{"probe":"reason","locale":"en","reason":"cost_scope_not_found","lines":[["context_byte_limit","Reason: The context byte limit was reached"],["cost_scope_not_found","Reason: Unknown value"]]}
{"probe":"reason","locale":"en","reason":"cost_control_missing","lines":[["context_byte_limit","Reason: The context byte limit was reached"],["cost_control_missing","Reason: No cost control is configured for the model route."]]}
{"probe":"reason","locale":"ko","reason":"cost_scope_not_found","lines":[["context_byte_limit","사유: 맥락 바이트 한도에 도달함"],["cost_scope_not_found","사유: 알 수 없는 값"]]}
{"probe":"reason","locale":"ko","reason":"cost_control_missing","lines":[["context_byte_limit","사유: 맥락 바이트 한도에 도달함"],["cost_control_missing","사유: 모델 경로에 구성된 비용 통제가 없습니다."]]}
```
- Instances: `cost_scope_not_found` (reproduced); `cost_measurement_conflict` (`src/smi_costs/admission.py:172`), by reading only.

## C8 — The receipt of a duplicate CC2 always has `state` `accepted`

- Lens finding: L3-5; the same output in L4 "Considered and not reported"
- Class tag: behaviour-change
- Proposed severity: MINOR
- PRE-EXISTING: no (file new in S15)
- File: `src/smi_assistant/conversations/store.py:324-325` (`state='accepted'`); consumer `src/smi_review/static/client/conversations.mjs:206-208`.
- Expected: contract "K1 receipt": "`state` is a turn state or null"; AC7 "`turn_state` alone maps a turn and its answer read to `TURN_STATES`". The duplicate receipts of CC3 and CC4 give the current state.
- Other text that applies: AC4 "an exact replay is `duplicate` with the original turn"; `docs/local-review.md:100` "The same `request_id` with the same body returns the original receipt with `receipt.status: "duplicate"`".
- Actual: after a cancel or an answer, the replay receipt has `state` `accepted`. For a cancelled turn the client then sends a CC3 that gets 409, and shows the catalog text of that refusal. There is no second model call.
- Input: REAL. The CC2 response is lost, a CR2 read shows the turn, the person selects Cancel (or Prepare), then presses Enter on the same text (path of E89).
- Reproduction, PostgreSQL through the managed wrapper: `pytest /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/test_l3_duplicate_state.py`, 1 passed; then `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l3-probes/controls.mjs`
```
PROBE cancel 200 duplicate receipt state accepted | CR2 state cancelled | then CC3 409 conversation_turn_cancelled None
PROBE prepare 200 duplicate receipt state accepted | CR2 state complete | then CC3 200 None complete
{"probe":"duplicate of a cancelled turn","cc3":1,"status":"A person stopped this turn. It gets no answer.","turnState":"State: Stopped by a person"}
```
- Second independent observation: `PROBE {"case": "cancelled", "cr2_state": "cancelled", "cc2_replay": {"status": "duplicate", ..., "state": "accepted"}, "cc3": [409, "conversation_turn_cancelled"]}` (`/Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l4-probes/test_l4_probe.py`).
- Instances: this receipt only.

## C9 — A damaged stored context fails the port check after the preparation claim is committed

- Lens finding: L2-1
- Class tag: hostile-input
- Proposed severity: MINOR
- PRE-EXISTING: no (file new in S15)
- File: `src/smi_assistant/conversations/store.py:380-387` (the claim commits, then `QuestionContext(...)` is built), `:399-424` (`_fix_context` checks the ordinals and the total bytes only), `src/smi_assistant/context.py:59-67`.
- Expected: contract "Question context port": "A wrong shape raises `invalid_question_context` before any row"; `docs/knowledge.md:358`; the docstring of `_fix_context`: a stored context above the port bound is damaged state, refused "before any write, so the turn never starts a preparation that `ask` would refuse".
- Other text that applies: the contract sentence is about the port of `KnowledgeAssistant.ask`.
- Actual: with a stored member question of 4,001 bytes, two members with the same ordinal, or eleven included members, CC3 gives 400 (reason null) and `preparation_started_at` stays set. The retry gives 409 `conversation_turn_preparing`. No model call.
- Input: SYNTHETIC. These rows need SQL tampering; CC2 cannot produce them.
- Reproduction (PostgreSQL through the managed wrapper): `pytest -q -s /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/probes/test_l2_inputs.py`
```
.stored_context_question 4001 CR3 200 CC3 (400, None, None) started False -> True retry (409, 'conversation_turn_preparing', None) model_calls 0
.stored_context_question 1 CR3 200 CC3 (200, None, 'partial') started False -> True retry (200, None, 'partial') model_calls 0
.duplicate_context_ordinal CC3 (400, None, None) started False -> True retry (409, 'conversation_turn_preparing', None) model_calls 0
.context_member_count11 CC3 (400, None, None) started True retry (409, 'conversation_turn_preparing', None) model_calls 0
```
- Instances: the three shapes above.

## C10 — A damaged `knowledge_answers.selected_support_ids` gives 503 on CR2, CR3 and CR4

- Lens finding: L2-2
- Class tag: hostile-input
- Proposed severity: MINOR
- PRE-EXISTING: **yes** (`git show 0c17ac1c4cef7995c941dc4943cdbb42b757868c:src/smi_assistant/store.py`, lines 168, 169 and 189, has the same indexing; the S15 reads are a new way to reach it)
- File: `src/smi_assistant/store.py:237-238,260` (`usable` checks only `input_support_ids`; `findings` indexes `by_id` with the selected IDs), reached through `src/smi_assistant/conversations/store.py:505-509` and `src/smi_review/conversation_reads.py:307-325`.
- Expected: AC8: CR3 answers 200 for each turn state; the turn-state definition: an answer that the reader cannot read (a K1 unreadable value) is `unavailable`.
- Relation to the decided list: R2-C4 (known issue) is about damaged query, publication and evidence rows that give 503 on the same three reads. This input is a damaged answer row. Both are damaged stored values.
- Actual: with an unknown but valid UUID in `selected_support_ids`, the reader raises `KeyError`; CR2, CR3 and CR4 give 503.
- Input: SYNTHETIC. SQL tampering only; the validated model output cannot produce it.
- Reproduction (PostgreSQL through the managed wrapper): `pytest -q -s /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/probes/test_l2_inputs.py`, test `test_stored_selected_id`:
```
.stored_selected_id CR2 (503, None, None) CR3 (503, None, None) CR4 (503, None, None)
```
- Instances: CR2, CR3 and CR4, one shared owner line.
