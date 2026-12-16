# S15 round 3 — lens L3 (composition and regression)

Head 158498aa2c6cfebb90b416acd2b9688802bb00f5. Probes are in `l3-probes/`. `harness.mjs` is the `setup()` of `tests/client/conversations.test.mjs` (real `api.mjs`, `freshness.mjs`, `conversations.mjs`, `composer.mjs`) with a model server that applies the AC4 and AC9 rules of `conversations/store.py:322-339` and `save_draft`, including the head check. Transport is simulated; no browser was used.
`composer.mjs` and `conversations.mjs` do not exist at the baseline 0c17ac1c, so F1 to F4 are not at the baseline. `conversations/store.py` is also new in S15 (F5).

## S15-R3-L3-1 — MAJOR — composition-order — a conflict choice and a send together destroy the stored draft of the other tab
- Where: `src/smi_review/static/client/composer.mjs:193-199` (`sendAccepted` clears `text` and then flushes against the new pair) with `:258-263` (`conflictLoadSaved` result taken while the box is locked by a send) and `:126-140` (`trySend` does not look at `resolving`). The screen permits both orders: `conversations.mjs:460-465` shows the two actions while a send is in flight, and Enter works while a choice is open.
- Expected: AC14 "`conflictLoadSaved` reads CR2 and replaces the local text with the server text"; E93 "load saved: the box holds the CR2 text, no CC5"; S15-G18. AC4: a CC2 whose `draft_version` is not the current one does not change the draft.
- Actual: the CR2 result puts B's text in the box and sets `version` 1. The CC2 receipt then also has `draft_version` 1, so `sendAccepted` takes the "exact resend with an older version" branch: it empties the box and sends CC5 `""` at version 1. The stored text of tab B is gone and no tab shows it.
- Input: REAL. Two tabs of one thread; tab B saves a draft; tab A types, gets the conflict, and the person presses Enter and **Load the stored draft** (either order) while the CC2 receipt comes after the CR2 result.
- Reproduction: `node l3-probes/conflict-choice-send.mjs` (`saves` = [expected_head, text, keepalive])
```
{"action":"load","order":"click then Enter","conflict":true,"boxAfterRead":"long note of tab B","box":"","sends":[[1,"Mine",0]],"saves":[[0,"Mine",false],[1,"",false]],"serverDraft":"","serverVersion":2}
{"action":"load","order":"Enter then click","conflict":true,"boxAfterRead":"long note of tab B","box":"","sends":[[1,"Mine",0]],"saves":[[0,"Mine",false],[1,"",false]],"serverDraft":"","serverVersion":2}
{"action":"load","order":"control: click, wait, no send","conflict":true,"boxAfterRead":"long note of tab B","box":"long note of tab B","sends":[],"saves":[[0,"Mine",false]],"serverDraft":"long note of tab B","serverVersion":1}
```
- Instances: `conflictLoadSaved` in both orders (above). `conflictKeepMine` in both orders takes the same branch and also ends with stored draft `""` (same probe, action `keep`); there the person did choose to replace B, so that instance is weaker.
- Why the installed model check misses it: `tests/client/composer-check.mjs` has `acts: 0` by default, and with `--acts 1` it permits any write at the version of the choice, also after "load". With one added rule (a save must not replace a text that the person loaded and did not edit) it finds 208 states (`composer-check-l3.mjs`, output below).
- At the round 1 correction head 86a5c8de the same rule is also broken (20 states), so round 2 did not introduce it; it is the class of R2-C1 in a path that the correction did not cover.

## S15-R3-L3-2 — MINOR — composition-order — a text that goes back to the saved text during a CC5 is never saved
- Where: `composer.mjs:181` (`text === state.saved` cancels the timer although `state.saving` holds another text) and `:219-220` (`draftSaved` saves again only with `due` or `leaving`).
- Expected: AC14 "one save 1,000 ms after the last input, at most one save in flight, the newest text wins". After the receipt the last saved text is the text of the CC5, so it differs from the box.
- Actual: no CC5 follows. The stored draft keeps the text that the person removed, and a page load shows it again. A later input or a page leave repairs it (control).
- Input: REAL. Type, stop 1,000 ms, then delete or undo the text before the CC5 response.
- Reproduction: `node l3-probes/revert-during-save.mjs`; `node l3-probes/controls.mjs`
```
{"name":"delete all","box":"","serverDraftAfter60s":"x","saves":[[0,"x",false]]}
{"name":"undo one word","box":"a stored draft","serverDraftAfter60s":"a stored draft plus","saves":[[1,"a stored draft plus",false]]}
{"name":"control: other text","box":"xy","serverDraftAfter60s":"xy","saves":[[0,"x",false],[1,"xy",false]]}
{"probe":"revert","stored":"x","boxAfterReload":"x","storedAfterPagehide":""}
```
- Instances: the empty saved text and a non-empty saved text. Both are this one branch. Also present at 86a5c8de. The model check misses it because each modelled input is a new text.

## S15-R3-L3-3 — MINOR — composition-order — the own send gives the next send a false head conflict
- Where: `composer.mjs:193-203` (`sendAccepted` does not take the new head) and `conversations.mjs:205` (the receipt `head` is dropped); `conversations.mjs:209` (`view.refresh` joins a CR2 read that started before the CC2).
- Expected: AC4 (the K1 receipt holds the new `head`; `conversation_head_conflict` is for `expected_head != head` after another send, E92); S15-G16 and E91 (the box accepts input after the receipt). The CC2 after an accepted CC2 of the same tab is not concurrent.
- Actual: until a CR2 read that started after the receipt returns, the next CC2 names the old head. It gets 409, and the screen tells a single user that another window added a turn. The text stays, and the next Enter after the CR2 read is accepted (control).
- Input: REAL. One tab, two quick questions, with a slow CR2 or with a revalidation or 3,000 ms poll in flight at the first send.
- Reproduction: `node l3-probes/second-send-head.mjs`, `controls.mjs`, `second-send-visible-turn.mjs`
```
{"name":"CR2 after the receipt is slow","sends":[[1,"question one",0],[1,"question two",null]],"accepted":1,"serverHead":2,"box":"question two","error":"Another window added a turn first. The log was read again. Send again to add your question after it."}
{"name":"a revalidation started before the send","sends":[[1,"question one",0],[1,"question two",null]],"accepted":1,"serverHead":2,"box":"question two","error":"Another window added a turn first. The log was read again. Send again to add your question after it."}
{"name":"control: CR2 returned","sends":[[1,"question one",0],[2,"question two",1]],"accepted":2,"serverHead":3,"box":"","error":null}
{"probe":"third Enter","sends":[[1,"one",0],[1,"two",null],[2,"two",1]],"accepted":2}
```
- Second effect of the joined read: the accepted turn is not in the log until the next CR2 read (while CC3 is held, the revalidation after 15 s): `{"sends":[[1,"question one",0]],"newTurnShowsAfterSeconds":15}`.

## S15-R3-L3-4 — MINOR — behaviour-change (wrong target) — a late refusal of a delete in thread A clears thread B and drops its unsent text
- Where: `conversations.mjs:284`: `deliberate` clears `thread.id`, the thread that is open when the response comes, not the thread of the command. The success path (`:626` in `deleteControls`) and `turnCommand`, `sendTurn` and `saveDraft` use the ID of the command.
- Expected: AC13 "When a CR2 read or a command of an open screen returns `conversation_deleted` ... the screen clears the thread": the thread of that command. Composer text stays per thread in memory.
- Actual: thread B closes with the text "This conversation is gone. Its owner chose to delete it.", and its composer memory is deleted. No leave-save goes, so text that the 1,000 ms save did not yet store is lost.
- Input: REAL but rare. Thread A was deleted in another tab or is expired; the person deletes it here, opens thread B from the rail before the response, and types.
- Reproduction: `node l3-probes/delete-other-thread.mjs`, `controls.mjs`
```
{"reason":"conversation_deleted","before":[true,"unsaved note in thread 2"],"openThread":null,"boxShown":null,"cleared":"This conversation is gone. Its owner chose to delete it.","c2Saves":0}
{"reason":"control: conversation_state_unreadable","before":[true,"unsaved note in thread 2"],"openThread":"c0000000-0000-4000-8000-000000000002","boxShown":"unsaved note in thread 2","cleared":null,"c2Saves":1}
{"probe":"C2 opened again","box":"","savesOfC2":0}
```
- Instances: CC6 with each of the `CLEARING` reasons (one code line; `conversation_deleted` was run). CC1 cannot return these reasons.

## S15-R3-L3-5 — MINOR — behaviour-change — the receipt of a duplicate CC2 always says `accepted`
- Where: `src/smi_assistant/conversations/store.py:324-325` (`state='accepted'` literal); consumer `conversations.mjs:206-208`.
- Expected: contract "K1 receipt": "`state` is a turn state or null"; AC7 "`turn_state` alone maps a turn and its answer read to `TURN_STATES`". The duplicate receipts of CC3 and CC4 give the real state.
- Actual: after a cancel or an answer, the replay receipt says `accepted`. The client then sends a CC3 for the cancelled turn and shows its 409.
- Input: REAL. The CC2 response is lost, a CR2 read shows the turn, the person selects Cancel (or Prepare), then presses Enter on the same text (E89 path).
- Reproduction (managed PostgreSQL run review-20261216130835-41702, `l3-probes/test_l3_duplicate_state.py`, 1 passed), then `controls.mjs` for the screen with that receipt:
```
PROBE cancel 200 duplicate receipt state accepted | CR2 state cancelled | then CC3 409 conversation_turn_cancelled None
PROBE prepare 200 duplicate receipt state accepted | CR2 state complete | then CC3 200 None complete
{"probe":"duplicate of a cancelled turn","cc3":1,"status":"A person stopped this turn. It gets no answer.","turnState":"State: Stopped by a person"}
```
- No second model call occurs. Instance: only this receipt.

## Not reported
- The keepalive value after a page leave while a conflict choice is open is in `prior/verify-r2.md`; I did not redo it.
- R2-C4, C5 and C7: no change of their code in round 2.

## Process note
One `git diff` of mine used a pathspec `*.md` that was too wide. It printed parts of files that I must not open (`.scratch/pilot-roadmap/answers/` S15 decision files, `.scratch/pilot-roadmap/implementor/S15-build-plan.md` and part of `S15-gatefix-report.md`). F1 to F4 were reproduced before that command. F5 was found after it, from `store.py` and the contract; the printed text did not name it. The lead should decide whether this matters for independence.

## Probes run
1. `conflict-choice-send.mjs` (F1, 6 cases with controls)
2. `revert-during-save.mjs` (F2, 3 cases)
3. `second-send-head.mjs` (F3, 3 cases), `second-send-visible-turn.mjs`
4. `delete-other-thread.mjs` (F4, 2 cases)
5. `controls.mjs` (F2 to F5)
6. `test_l3_duplicate_state.py` on managed PostgreSQL (F5). The first run, review-20261216130812-41015, stopped at an import error of the probe itself.
7. `composer-check-l3.mjs --inputs 2 --sends 2 --bsaves 1 --lost 0 --leaves 0 --pages 0 --polls 0 --acts 1`: the installed model check with a "go back to the saved text" input and two added rules. Output: `{"states":10180,"violations":{"the text in the box is not the stored draft":6,"the sent text stays the stored draft":1,"a head conflict and no other tab sent":476,"a save replaced the text of tab B that the person loaded and did not edit":208}}` (budget omitted). Lost requests, leaves and polls were 0 in this run. The same check with `--sends 1` ran on the composer of 86a5c8de.
8. Read only, no finding: the AR3 reads of the log turn and the standalone answer; the 34-byte reservation in `send` and `_fix_context`; `ask` without context; the retired routes and the removed modules; the K1 routes and `reply.command(first=)`; the inspector order. The docs of AC17 were read only in part (the long diffs were cut in my output: the end of `docs/local-review.md`, `docs/user-guide.md`, `docs/tasks.md` and `catalogs.mjs` were not read), and no grep of old numbers was run.
