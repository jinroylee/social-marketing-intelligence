# S15 round 3: blind votes (2 fresh voters for each candidate)

Each vote is copied verbatim from `votes/`. No voter saw another vote.

## C1 claude-1

# C1, voter claude-1: REAL, MAJOR

Own probe at 158498aa: the real screen (`mountConversations`, `api.mjs`, `composer.mjs`) and a stub server with the version rules that I read in `store.py` (`send` empties the draft only at the current version; `save_draft` gives 409 at another version).
Command: `node OUT/voter-probes/C1-claude-1/probe.mjs` (`turns` = [input, draft_version], `saves` = [expected_head, text], `first` = the response that arrives first)
```
{"action":"load","order":"click-enter","first":"CR2","conflict":true,"mid":"TAB B NOTE","box":"","turns":[["Mine",0]],"saves":[[0,"Mine"],[1,""]],"stored":"","version":2}
{"action":"load","order":"click-enter","first":"CC2","conflict":true,"mid":"","box":"TAB B NOTE","turns":[["Mine",0]],"saves":[[0,"Mine"]],"stored":"TAB B NOTE","version":1}
{"action":"load","order":"enter-click","first":"CR2","conflict":true,"mid":"TAB B NOTE","box":"","turns":[["Mine",0]],"saves":[[0,"Mine"],[1,""]],"stored":"","version":2}
{"action":"load","order":"enter-click","first":"CC2","conflict":true,"mid":"","box":"TAB B NOTE","turns":[["Mine",0]],"saves":[[0,"Mine"]],"stored":"TAB B NOTE","version":1}
{"action":"load","order":"click-only","first":"CR2","conflict":true,"mid":"TAB B NOTE","box":"TAB B NOTE","turns":[],"saves":[[0,"Mine"]],"stored":"TAB B NOTE","version":1}
```
- Cause: `composer.mjs:258-263` applies the choice while the send holds the lock (version 1, text of B). `:196-199` then finds receipt version 1 = known version 1, empties the box and saves `""` at version 1.
- Requirement: AC14 (`conflictLoadSaved` replaces the local text with the server text), E93 (load saved: "the box holds the CR2 text, no CC5"), AC4 (this send leaves the draft unchanged). The AC14 rule for the CC5 `""` is for an exact resend that left the SENT text stored. Here it is a first send, and the stored text is of tab B.
- Not a product decision: with the same actions and the CC2 receipt first, the text of B stays in the box and on the server. Only the response order decides if it is lost.
- Reachable: the two actions show while a send is in flight (`conversations.mjs:460`), and Enter works while a choice is open (`trySend` does not test `resolving`). The decided list does not settle it.
- `conflictKeepMine`: not a defect by itself. The person chose to replace the text of B, and the draft ends `""` in both response orders.
- Severity: silent, permanent loss of the text that the person selected, on real input that AC14/E93 cover. The window is narrow: the click and Enter must both occur before the CC2 receipt, and CR2 must arrive first. I did not measure it against a real server. This rarity is an argument for MINOR; I keep MAJOR because stored user text is lost. BLOCKER is too high for this window.

## C1 claude-2

# C1 vote by claude-2: REAL, MINOR

- Requirement: E93 second case "load saved: the box holds the CR2 text, no CC5"; AC14 "conflictLoadSaved reads CR2 and replaces the local text with the server text". The AC14 rule of S15 r1 C2 (one CC5 "" after the receipt) is written for an exact resend (E89). Here the send is a first send, so that rule does not permit this CC5.
- Cause: composer.mjs:258-263 applies the choice while the send holds the lock, so the observed pair becomes (B text, version 1). composer.mjs:193-199 then reads an equal receipt version as "exact resend with an older version" and saves "". The server rule agrees with my stub: store.py:353-359 (a CC2 with an old draft version leaves the draft and returns its version) and 458-466 (CC5 at the current version is accepted).
- Own reproduction through the mounted screen with my own server stub: `node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/voter-probes/C1-claude-2/probe.mjs` (sends = [input, draft_version]; saves = [expected_head, text, result]; stored = [version, text])
```
{"name":"load: click,enter; CR2 first","shown":true,"boxAfterFirst":"long note of tab B","box":"","conflict":false,"sends":[["Mine",0]],"saves":[[0,"Mine",409],[1,"","ok"]],"stored":[2,""]}
{"name":"load: enter,click; CR2 first","shown":true,"boxAfterFirst":"long note of tab B","box":"","conflict":false,"sends":[["Mine",0]],"saves":[[0,"Mine",409],[1,"","ok"]],"stored":[2,""]}
{"name":"load: click,enter; receipt first","shown":true,"boxAfterFirst":"","box":"long note of tab B","conflict":false,"sends":[["Mine",0]],"saves":[[0,"Mine",409]],"stored":[1,"long note of tab B"]}
{"name":"control: load, no send","shown":true,"boxAfterFirst":"long note of tab B","box":"long note of tab B","conflict":false,"sends":[],"saves":[[0,"Mine",409]],"stored":[1,"long note of tab B"]}
{"name":"control: send, no choice","shown":true,"boxAfterFirst":"","box":"","conflict":true,"sends":[["Mine",0]],"saves":[[0,"Mine",409]],"stored":[1,"long note of tab B"]}
{"name":"keep: enter,click; CR2 first","shown":true,"boxAfterFirst":"Mine","box":"","conflict":false,"sends":[["Mine",0]],"saves":[[0,"Mine",409],[1,"","ok"]],"stored":[2,""]}
```
- With the same actions, the response order alone decides the result: receipt first keeps the text of B, CR2 first deletes it. Thus the loss is not an intended result. The two buttons stay available while the send holds the lock (conversations.mjs:460-465).
- Keep mine: the person chose to replace the text of B, so the empty stored draft after the send is acceptable. I count only the load action (both orders).
- Not decided before: round 2 C1 and E112 to E118 cover a send with no choice, or a choice with no send. composer.mjs is not in the baseline 0c17ac1c.
- Severity: the input is real, but rare. The person must do two contradictory actions (send, and load the stored draft) inside the time of one request, and the CR2 result must arrive before the CC2 receipt. I did not measure real latencies. If tab B is still open, its box still holds the text; the candidate sentence "no tab shows it" is true only when B is closed or was reloaded. The "PARTIAL of an accepted MAJOR" rule does not apply: the round 2 C1 sentences protect a draft that this tab did not read, until the person selects an action; here the tab read it and the person selected one.

## C2 claude-1

# Vote C2 (claude-1): REAL, MINOR

Requirement: contract AC14 "the newest text wins" and "No save occurs when the local text equals the last saved or loaded text"; E71 one more save after an input during the save. The receipt makes the in-flight text the last saved text. The box then differs from it, so a save is due. The decided list does not settle this case (its known limit is only a destroyed page).
Cause: `composer.mjs:181` compares with `state.saved`, not with `state.saving.text`: it cancels the timer and clears `due`. `composer.mjs:215-220` saves after the receipt only with `due` or `leaving`. A later CR2 read does not repair it (`:248`).
Baseline: `composer.mjs` is not in 0c17ac1c, so it is new in S15.
Own reproduction: the real screen, reducer, API client and fake clock. The stub CC5 uses the server rule (expected version = stored version gives version + 1, else 409; checked against `store.py` `save_draft`). Each of the first three cases waits 60 s after the receipt.
Command: `node OUT/voter-probes/C2-claude-1/screen.mjs`
```
{"name":"empty -> typed -> deleted during CC5","box":"","serverDraft":"temporary","cc5":[["temporary",null]]}
{"name":"stored -> edited -> undone during CC5","box":"saved note","serverDraft":"saved note plus","cc5":[["saved note plus",null]]}
{"name":"control: other text during CC5","box":"saved not","serverDraft":"saved not","cc5":[["saved note plus",null],["saved not",null]]}
{"name":"control: undone after the CC5 receipt","box":"saved note","serverDraft":"saved note","cc5":[["saved note plus",null],["saved note",null]]}
{"name":"repair: pagehide after it","box":"","serverDraft":"","cc5":[["temporary",null],["",true]]}
{"name":"repair: pagehide before the receipt","box":"","serverDraft":"","cc5":[["temporary",null],["",true]]}
```
Severity MINOR ("wrong result on a rare reachable input"): the user must restore exactly the saved text while one CC5 is in flight. That CC5 is a short transaction and no model call holds its lock (read in the code; latency not measured). Any later different input, or a pagehide, saves the box text, so the old draft stays only while the page is open and idle, or after a crash. The partial-correction rule does not apply: the round 1 C1 class (leave during a save) works for this input, as the last line shows.

## C2 claude-2

# Vote C2 / claude-2: REAL, MINOR

- Requirement: AC14 "one save 1,000 ms after the last input, at most one save in flight, the newest text wins"; E71: input during the save gives one more save after `draftSaved`. The clause "no save when the local text equals the last saved or loaded text" does not excuse it: after the receipt the last saved text is the in-flight text, which is not the text in the box.
- Cause: `composer.mjs:181` compares with `state.saved` (the text before the CC5 in flight), cancels the timer and clears `due`. `draftSaved` (215-220) then sets `saved` to the in-flight text and saves only with `due` or `leaving`. Nothing schedules a save, although box != saved.
- Not settled by the decided list. The known limit there concerns page destruction, not this case.
- Own probe (real `mountConversations`, `api.mjs` and reducer; the stub uses the version check of `store.save_draft`): `node OUT/voter-probes/C2-claude-2/probe.mjs`
```
{"name":"delete during CC5","box":"","stored":"x","version":4,"saves":[[1000,"x",false]]}
{"name":"undo during CC5","box":"old note","stored":"old note plus","version":4,"saves":[[1000,"old note plus",false]]}
{"name":"control other text during CC5","box":"old","stored":"old","version":5,"saves":[[1000,"old note plus",false],[2000,"old",false]]}
{"name":"control undo after receipt","box":"old note","stored":"old note","version":5,"saves":[[1000,"old note plus",false],[2000,"old note",false]]}
{"name":"undo during CC5, pagehide 60 s later","box":"old note","stored":"old note","version":5,"saves":[[1000,"old note plus",false],[61000,"old note",true]]}
{"name":"undo, pagehide while CC5 in flight","box":"old note","stored":"old note","version":5,"saves":[[1000,"old note plus",false],[1000,"old note",true]]}
```
- Severity: the input is real but rare. The text must return to exactly the earlier saved text inside one CC5 round trip to a loopback server. A later `pagehide` repaired the stored draft in the probe, also when it came during the CC5. By the code, a later input or a thread switch repairs it too. The wrong stored text matters only if the page ends without a leave event (crash) or another window reads the draft before that. REVIEW.md: "wrong result on a rare reachable input" = MINOR.
- Not tested: the round-trip time of a real server, and a real browser.

## C3 claude-1

# C3, voter claude-1: REAL, MINOR

Own reproduction: `node OUT/voter-probes/C3-claude-1/probe.mjs` (real mountConversations, api and freshness; stub CC5 is compare-and-set with 409 `conversation_draft_conflict`). `cc5` = [expected_head, text, keepalive].
```
{"leave":"none","when":"during-read","destroy":false,"shown":true,"cc5":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"leave":"pagehide","when":"during-read","destroy":false,"shown":true,"cc5":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"leave":"hidden","when":"during-read","destroy":false,"shown":true,"cc5":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"leave":"link","when":"during-read","destroy":false,"shown":true,"cc5":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"leave":"close","when":"during-read","destroy":false,"shown":true,"cc5":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"leave":"link","when":"during-read","destroy":true,"shown":true,"cc5":[[0,"Mine",false],[1,"Mine",false]],"server":"Theirs"}
{"leave":"link","when":"during-cc5","destroy":false,"shown":true,"cc5":[[0,"Mine",false],[1,"Mine",false],[2,"Mine 2",true]],"server":"Mine 2"}
```
- Code: composer.mjs:269-272 (`unsaved` and `holds` both need `resolving === null`, so the leave only cancels the timer) and :265 (`flush(kept, [], 'timer')` gives keepalive false). The last line is the control: a leave during the next CC5 keeps the intent.
- Requirement: AC13 asks for a CC5 with `keepalive: true` on a leave with changed text. AC14 "a draft conflict drops the intent" covers an intent that is older than the conflict; here the person has already selected "Keep my text", and the save goes after the leave. The CR2 read after a receipt keeps the page intent, so this read is the exception.
- Not settled by the decided list: the known limit is for a page destroyed while the CR2 read is in flight. Here the read returns and the script runs.
- `destroy: true` is a MODEL, not a browser run: it assumes that a CC5 without keepalive, not yet handled by the server, is cancelled at page destruction. Then "Mine" is lost.
- Severity MINOR: it needs a conflict, the choice, a leave during one short read, and then a page end during the short CC5. While the page lives, the text is saved correctly (lines 2 to 5).
- Not a partial correction of R2 C3: that finding was that a leave did not reach threads that are not open, and its instruction names a save or a send in flight. This cause is in the reducer, also for the open thread, and was there before round 2 (86a5c8de composer.mjs:227).

## C3 claude-2

# C3 - voter claude-2: REAL, MINOR

Command: `node OUT/voter-probes/C3-claude-2/probe.mjs` (own scenario on the repository's DOM and `twoTabs` stub; the stub refuses a CC5 whose expected_head is not the stored version, as the contract says). Simulated transport, no browser. Saves are [expected_head, text, keepalive]. Output (extract):
```
reducer {"leaving":null,"effects":[{"kind":"saveDraft","text":"Mine","expectedVersion":1,"keepalive":false}]}
none during read at leave 1 [[0,"Mine",false],[1,"Mine",false]] Mine
pagehide during read at leave 1 [[0,"Mine",false],[1,"Mine",false]] Mine
hidden during read at leave 1 [[0,"Mine",false],[1,"Mine",false]] Mine
link during read at leave 1 [[0,"Mine",false],[1,"Mine",false]] Mine
close during read at leave 1 [[0,"Mine",false],[1,"Mine",false]] Mine
pagehide before choice [[0,"Mine",false]]
pagehide after read at leave 2 [[0,"Mine",false],[1,"Mine",false],[2,"Mine2",true]] Mine2
```
- Cause: `composer.mjs` `pageLeave`: `holds` needs `resolving === null`, so `leaving` stays null; `logLoaded` for keepMine then calls `flush(kept, [], 'timer')`, so keepalive is false. A leave has the same result as no leave.
- Requirement: AC13 asks for a leave CC5 with `keepalive: true` when the local text differs from the saved text, for each thread in memory. S15-G18 stops automatic saves only "until the user chooses"; the person has chosen here, so the "conflict drops the intent" sentence does not excuse it. The sibling wait (CR2 read after a receipt) does keep the page intent and sends with keepalive.
- Decided list: the known limit covers a page destroyed while the read is in flight. It does not cover a page that lives until the read returns and then sends a CC5 that unloading can cancel.
- Reachable: two tabs, a conflict, "Keep my text", then a link click or tab switch before the CR2 response. Real input.
- Severity MINOR: rare sequence and a window of one local CR2 read. The CC5 still goes with the right text and version; text is lost only when the unload also cancels that request (not shown in a browser). AC14 names only "a save in flight or a send" for a kept intent, and the accepted R2 C3 sentence names the same two, so this is not a rest of that MAJOR.

## C4 claude-1

# C4, voter claude-1
Vote: REAL. Severity: MINOR. Input: real. Own reproduction: yes (simulated transport, real client modules).

- Code: `conversations.mjs:223-228` `readStoredDraft` maps each CR2 result without a draft object to `logFailed` and never looks at `CLEARING`. The view read (`show`, view `read`) and each command path do.
- Server check (by reading): `store.py:590-593` returns HTTP 200 with `state` `deleted` or `expired`, `draft` null, `turns` []. So this is a successful CR2 read that carries the state, not a failed read.
- Requirement: AC13 "When a CR2 read or a command of an open screen returns ... or a CR2 `state` `deleted` or `expired`, the screen clears the thread"; S15-G32 "clears a deleted thread at its next read or command"; `docs/local-review.md` "When a read or a command finds the conversation deleted, expired or not found, the screen clears the thread".
- AC14 / E117 second case (a failed read gives the actions back) does not permit this: `deleted` and `expired` are successful reads, and AC13 names `conversation_not_found` specially. The AC13 sentence "Only the reads of this AC ... find it" forbids extra polling; the first sentence still covers any CR2 read of an open screen. The decided list does not settle it.
- Command: `node OUT/voter-probes/C4-claude-1/probe.mjs` (tab B saves a draft, A gets the CC5 conflict, the thread ends, A selects an action). Literal output, `calls` cut:
```
{"end":"deleted","action":"keep","before":{"cleared":null,"box":"mine","keep":true,"log":true},"after":{"cleared":null,"box":"mine","keep":true,"log":true},"clears_after_ms":14000,"final":"This conversation is gone. Its owner chose to delete it."
{"end":"expired","action":"load", ... "after":{"cleared":null,"box":"mine","keep":true,"log":true},"clears_after_ms":14000,"final":"This conversation is gone. Its retention time ended."
{"end":"notfound","action":"load", ... "after":{"cleared":null,"box":"mine","keep":true,"log":true},"clears_after_ms":14000,"final":"This conversation does not exist, or it belongs to another person."
{"end":"active","action":"load", ... "after":{"cleared":null,"box":"B text","keep":false,"log":true},"clears_after_ms":null   (control)
```
- All 6 combinations (3 ends, 2 actions) give the same result. The calls show the action's own CR2 read at 1,000 ms and the clearing CR2 read at 15,000 ms.
- Severity: it needs a draft conflict, the end of the thread, and a click before the next 15 s revalidation. The screen then corrects itself in at most one revalidation, and no stored data is wrong or lost. This is a rare reachable input, so MINOR.

## C4 claude-2

Vote: REAL. Severity: MINOR.

- Requirement: AC13 "When a CR2 read or a command of an open screen returns `conversation_deleted` ... or a CR2 `state` `deleted` or `expired`, the screen clears the thread ... and shows the catalog text of that state". Binding S15-G32: "An old tab clears a deleted thread at its next read or command". docs/local-review.md says the same.
- Code: `conversations.mjs` `readStoredDraft` maps a body with `draft` null, and each error, to `logFailed`. It never checks `data.state` or `CLEARING`. The sibling paths do (view read, `show`, `sendTurn`, `saveDraft`, `turnCommand`).
- Server: `Conversations.read` (store.py 578-592) returns `state` deleted or expired with `draft` null, so the stub body is the real shape.
- AC14/E117 ("when this read fails, the actions show again") does not settle it: a CR2 200 with `state` `deleted` is not a failed read. AC13 also names `conversation_not_found`. AC13 "Only the reads of this AC ... find it" limits extra polling; G32 says next read. Not in the decided list.
- Own probe (own harness, real client modules, stub transport): `node voter-probes/C4-claude-2/probe.mjs <SRC>`; all 6 cases (deleted, expired, conversation_not_found x keep, load) are the same:
  {"end":"deleted","action":"keep","before":{"cr2":1,"cc5":1,"cleared":null,"log":true,"box":"Mine","actions":true},"after":{"cr2":2,"cc5":1,"cleared":null,"log":true,"box":"Mine","actions":true},"clearedAfterMs":14000}
- Control, client at 86a5c8de (`git archive` copy in the probe directory), same probe:
  {"end":"deleted","action":"keep",...,"after":{"cr2":2,"cc5":1,"cleared":"This conversation is gone. Its owner chose to delete it.","log":false,"box":null,"actions":false},"clearedAfterMs":0}
  So it is a regression of the round 2 correction.
- Severity reason: the input is real but rare (a draft conflict is open, the conversation ends elsewhere, and the person clicks before the next 15 s revalidation). The wrong display corrects itself at that revalidation (14 s in the probe). No write, no data loss.
- Not checked: the own CR2 read after a send receipt (same function, by reading only).

## C5 claude-1

Vote: REAL. Severity: MINOR.

Requirement: contract line 48 puts `head` in the K1 receipt. Contract AC4 and E92 use `conversation_head_conflict` for a head that another send moved, and the spec says "Expected thread head rejects concurrent sends". S15-G16 and E91 open the box after the receipt. Here one tab sends its two questions in sequence, nothing is concurrent, and the screen says that another window added a turn. That statement is false.
Code: `conversations.mjs:205` gives the reducer only `draft_version`; `composer.mjs:193-203` (`sendAccepted`) leaves `state.head` old; `conversations.mjs:209` calls `view.refresh`, and `freshness.mjs` `refresh` returns a read that is already in flight. The server is correct (`store.py:329` compares the heads; the receipt has `head + 1`).
Limit of the claim: AC14 does not say that `sendAccepted` takes the receipt head, so this is a gap in the client, not a breach of an AC14 sentence.
Decided list: the known "false conflict message" is for a LOST CC5 or CC2 response (draft conflict). Here no response is lost and the conflict is the head conflict, so it is not settled.

Own reproduction (own stub, modelled on `store.send`; simulated transport, CC3 held as a running model call): `node OUT/voter-probes/C5-claude-1/probe.mjs` (literal output, long message cut at "...", full text in out.txt)
{"name":"A control: fast CR2, 2nd question 1 s later","sent":[["q1",0,"accepted head=1"],["q2",1,"accepted head=2"]],"box":"","shown":null,"turnsShown":2}
{"name":"B CR2 takes 800 ms, 2nd question 500 ms after receipt","sent":[["q1",0,"accepted head=1"],["q2",0,"409 current_head=1"]],"box":"q2","shown":"Another window added a turn first. ...","turnsShown":0}
{"name":"C window focus read (300 ms) in flight at Enter, 2nd question 10 s later, answer still preparing","sent":[["q1",0,"accepted head=1"],["q2",0,"409 current_head=1"]],"box":"q2","shown":"Another window added a turn first. ...","turnsShown":0}
{"name":"D as C, then Enter again after the re-read","sent":[["q1",0,"accepted head=1"],["q2",0,"409 current_head=1"],["q2",1,"accepted head=2"]],"box":"","shown":null,"turnsShown":1}

Severity reason: the input is a real user path, but it needs a CR2 read that is slow or that started before the send, and a second question before the next CR2 read. The question text stays and the next Enter is accepted (case D); no data is lost and no second turn is made. In case C the window lasts until the next CR2 read (15 s poll or the end of CC3), and the accepted turn is not in the log in that time.

## C5 claude-2

# C5, voter claude-2: REAL, MINOR

Own reproduction: `node OUT/voter-probes/C5-claude-2/probe.mjs` (the real client modules; my own model server, which follows `store.py` `send()`: the head check at 329-330, receipt head `head + 1` at 359). Simulated transport, real user path: one tab, no second window. Literal output, shortened to the lines that matter (`[...]` = same error text):
```
{"probe":"reducer","headAfterReceipt":0,"expectedHeads":[0,0]}
{"probe":"CR2 takes 50 ms, second question 1500 ms after the first","trace":[{"at":550,"expected_head":1,"input":"q one","result":"accepted"},{"at":2050,"expected_head":2,"input":"q two","result":"accepted"}],"serverHead":3,"otherWindows":0,"turnsShown":3,"box":"","error":null}
{"probe":"CR2 takes 2000 ms, second question 1500 ms after the first","trace":[{"at":2500,"expected_head":1,"input":"q one","result":"accepted"},{"at":4000,"expected_head":1,"input":"q two","result":"conversation_head_conflict"}],"serverHead":2,"otherWindows":0,"turnsShown":1,"box":"q two","error":"Another window added a turn first. The log was read again. Send again to add your question after it."}
{"probe":"15 s revalidation started 20 ms before Enter, CR2 120 ms, second question 7000 ms later","trace":[{"at":15020,"expected_head":1,"input":"q one","result":"accepted"},{"at":22020,"expected_head":1,"input":"q two","result":"conversation_head_conflict"}],"serverHead":2,"otherWindows":0,"turnsShown":1,"box":"q two","error":"Another window added [...]"}
{"probe":"15 s revalidation started 20 ms before Enter, CR2 120 ms, second question 9000 ms later", [...] "result":"accepted" [...]}
```
- Cause: `composer.mjs:193-203` keeps the old `state.head`; `conversations.mjs:205` does not pass `receipt.head`. `view.refresh` at `:209` joins a read in flight (`freshness.mjs`, `if (active) return active.promise`). That read holds the old head, and no 3 s poll starts because its turns are final. The old head then stays until CC3 ends (8 s in the probe) or the 15 s timer. The accepted turn is also not shown in that time.
- Requirement: the K1 receipt gives `head`; E91/S15-G16 let the person type and send after the receipt; E92 defines this conflict for a head that tab A moved. The shown text "Another window added a turn first" is false here.
- Limit of the claim: no contract line says that `sendAccepted` takes the receipt head, and the server refusal itself is correct.
- Decided list: not covered. R2 C6 and the known false conflict concern the DRAFT conflict after a lost response; here no response is lost.
- Severity MINOR: it needs a slow CR2 or a read that overlaps the send. The text stays, no turn is lost or duplicated, and Enter after the new CR2 read is accepted.

## C6 claude-1

# C6, voter claude-1: REAL, MINOR

- Code: `conversations.mjs:284` `deliberate(...)`: `if (Object.hasOwn(CLEARING, reasonOf(result) ?? '') && thread) { clearThread(thread.id, ...) }`. `thread` is the thread open when the response arrives, not the thread of the command. The success path (line 626) uses the command's `id`; `sendTurn`, `saveDraft` and `turnCommand` also use their own ID.
- Requirement: AC13 "When ... a command of an open screen returns `conversation_deleted`, `conversation_expired` ... the screen clears the thread" (the thread with that state) and "Composer text ... stay per thread in memory between threads". B is active, so its clear and the text "This conversation is gone" are wrong.
- Server rule checked: `Conversations.delete` calls `_current(row)`, which gives `conversation_deleted` or `conversation_expired` for a removed or expired row (contract E105). The refusal is a real output.
- Reachability: A was deleted in another tab, or expired while open; the person clicks Delete in A and opens B before the response. The screen does not lock the rail during CC6. Real path, small time window. Simulated transport; no database run.
- Loss limit: only B text that no CC5 stored (about 1,000 ms after the last input) is lost. Saved text returns when B opens again (case 3). Server data of B does not change. So a rare reachable input: MINOR.
- Decided list: no line settles this.

Own reproduction (own stateful K1 stub, real client modules): `node OUT/voter-probes/C6-claude-1/probe.mjs`
```
1 A deleted elsewhere, switch to B           {"open":null,"box":null,"cleared":"This conversation is gone. Its owner chose to delete it.","url":"B","stateOfBOnServer":"active","saves":[],"reopenedB":""}
2 A expired, switch to B                     {"open":null,"box":null,"cleared":"This conversation is gone. Its retention time ended.","url":"B","stateOfBOnServer":"active","saves":[],"reopenedB":""}
3 as 1, typed text saved (1,100 ms) first    {"open":null,"box":null,"cleared":"This conversation is gone. Its owner chose to delete it.","url":"B","stateOfBOnServer":"active","saves":[["B","note for B"]],"reopenedB":"note for B"}
4 control: delete accepted, switch to B      {"open":"B","box":"note for B","cleared":null,"url":"B","stateOfBOnServer":"active","saves":[["B","note for B"]],"reopenedB":null}
6 control: non-clearing refusal              {"open":"B","box":"note for B","cleared":null,"url":"B","stateOfBOnServer":"active","saves":[["B","note for B"]],"reopenedB":null}
7 control: late CC5 refusal of A, switch to B {"open":"B","box":"note for B","cleared":null,"url":"B","stateOfBOnServer":"active","saves":[["B","note for B"]],"reopenedB":null}
```

## C6 claude-2

# Vote C6 - claude-2

Vote: REAL. Severity: MINOR.

- Code: `conversations.mjs:284` in `deliberate`: `if (CLEARING has reason && thread) clearThread(thread.id, ...)`. `thread` is read after the `await`, so it is the thread open at response time, not the one CC6 was for. `clearThread` also deletes the memory entry and the save timer. `sendTurn`, `saveDraft`, `turnCommand` and the CC6 success callback all use the ID of the command.
- Requirement: AC13 "a command of an open screen returns `conversation_deleted` ... the screen clears the thread" (the thread that is gone) and "Composer text ... stay per thread in memory between threads". Thread B is not gone, and its text is lost.
- Server rule checked: `store.py:468-488`, `delete` with a new request ID on a removed conversation gives `conversation_deleted` (E105). The stub does the same. Not in the decided list or in the known issues.
- Reachable, and no second tab is necessary: the delete button stays enabled while CC6 is in flight, so a double click sends two CC6; the second gets the 409 (case 2).
- Severity: the path needs a refused delete, a thread switch before the response, and typing. The loss is the text since the last save of B; B stays intact on the server. That is "wrong result on a rare reachable input", so MINOR.

Own probe (simulated transport, real client modules): `node OUT/voter-probes/C6-claude-2/probe.mjs`
```
{"name":"1 A deleted in another tab","bGoneOnServer":false,"before":{"open":"B","box":"note typed in B","cleared":null},"afterEachCC6":[{"open":null,"box":null,"cleared":"This conversation is gone. Its owner chose to delete it."}],"reopenedB":"","saves":[]}
{"name":"2 one tab, delete clicked twice","bGoneOnServer":false,"before":{"open":"B","box":"note typed in B","cleared":null},"afterEachCC6":[{"open":"B","box":"note typed in B","cleared":null},{"open":null,"box":null,"cleared":"This conversation is gone. Its owner chose to delete it."}],"reopenedB":"","saves":[]}
{"name":"3 control: other refusal","bGoneOnServer":false,"before":{"open":"B","box":"note typed in B","cleared":null},"afterEachCC6":[{"open":"B","box":"note typed in B","cleared":null}],"reopenedB":"note typed in B","saves":[["B","note typed in B"]]}
{"name":"4 control: delete succeeds late","bGoneOnServer":false,"before":{"open":"B","box":"note typed in B","cleared":null},"afterEachCC6":[{"open":"B","box":"note typed in B","cleared":null}],"reopenedB":"note typed in B","saves":[["B","note typed in B"]]}
{"name":"5 control: no thread switch","bGoneOnServer":false,"before":{"open":"A","box":"","cleared":null},"afterEachCC6":[{"open":null,"box":null,"cleared":"This conversation is gone. Its owner chose to delete it."}],"reopenedB":null,"saves":[]}
```

## C7 claude-1

# Vote on C7 (claude-1): REAL, MINOR

Requirement: E38 wants "real owner output of every ... answer reason" to give "catalog text at each leaf". The contract Risk line 328 lists the answer reasons as "the reason codes of ... `smi_campaigns.responses.execute_request` and the cost refusal and meter codes". `execute_request` calls `accounting.begin_operation` (`responses/__init__.py:140`), which raises `cost_scope_not_found`. `KnowledgeAssistant.ask` stores the code as the reason (`smi_assistant/store.py:156-158`). The map at `catalogs.mjs:3955` has no entry for it.
Counter-reading: E35 and E107 permit the fallback text. E35 is for an unknown code, and E107 names three codes that have texts. The code here is a registered owner code that the owner really emits, so E38 applies. The decided list has no entry for this.
Reachable: `compose` builds the route without a cost-scope check, so the server starts. The user guide section 22 gives `configure-cost-scope` as a separate operator step. Input is real (a skipped setup step).

Own reproduction: `voter-probes/C7-claude-1/test_c7_vote.py` (managed wrapper, real K1 routes on PostgreSQL, no scope ever configured; the real CR3 and CR4 bodies go through the repository display script). Control: scope present, no ceiling.
`python -B -m pytest -c SRC/pyproject.toml --rootdir SRC -p no:cacheprovider -q -s test_c7_vote.py` -> 2 passed
```
VOTE {"scope": "absent", "state": "unavailable", "reason": "cost_scope_not_found", "locale": "en", "unknown_text": "Unknown value", "unknown_count": {"sources": 2, "answer": 2}, "fee_in_codes": true}
VOTE {"scope": "no_ceiling", "state": "unavailable", "reason": "cost_control_missing", "locale": "en", "unknown_text": "Unknown value", "unknown_count": {"sources": 1, "answer": 1}, "fee_in_codes": true}
```
KO gives the same counts. One unknown text is the fixture-only field `fee`; the second is the reason. The E38 test (`tests/test_conversation_display.py`) asserts a count of exactly 1, so this real body would fail it.
`node voter-probes/C7-claude-1/reason.mjs`: `en cost_scope_not_found false Unknown value`, `en cost_control_missing true No cost control is configured for the model route.`

Severity: MINOR. It needs an incomplete setup, the turn state and the blocked status are correct, no code shows in the text, and `/readiness` reports `cost_scope_missing`. Only the cause is lost.
Instance `cost_measurement_conflict` (`admission.py:172`): no map entry (probe shows the fallback); I checked the emitter by reading only.

## C7 claude-2

# Vote C7 / claude-2: REAL, MINOR

Own probes: voter-probes/C7-claude-2/test_c7.py (real routes CC1, CC2, CC3, CR3 on PostgreSQL, then the bundled `conversationDisplay`) and leaf.mjs.

1. `dbtest_lock.sh --managed review -- env PYTHONPATH=<SRC>/tests python -B -m pytest -p no:cacheprovider -q -s -p conftest --rootdir <probe dir> test_c7.py` (2 passed):
   PROBE {"scope_configured": false, "cc3": 200, "turn_state": "unavailable", "status": "blocked", "reason": "cost_scope_not_found", "model_calls": 0, "en_unknown_count": 2, "en_unknown_text": "Unknown value", "ko_unknown_count": 2, "ko_unknown_text": "알 수 없는 값"}
   PROBE {"scope_configured": true, "cc3": 200, "turn_state": "unavailable", "status": "blocked", "reason": "cost_control_missing", "model_calls": 0, "en_unknown_count": 1, "en_unknown_text": "Unknown value", "ko_unknown_count": 1, "ko_unknown_text": "알 수 없는 값"}
   The one unknown text in both runs is the fixture-only field `fee`; the second one is the reason.
2. `node leaf.mjs`:
   en cost_scope_not_found false "Unknown value"
   en cost_measurement_conflict false "Unknown value"
   en cost_control_missing true "No cost control is configured for the model route."

Requirement: the contract Risk line 328 lists as answer reasons "the reason codes of ... `smi_campaigns.responses.execute_request` and the cost refusal and meter codes of `smi_costs.codes`". `execute_request` calls `begin_operation`, which raises `cost_scope_not_found` (store.py:188), and `ask` stores it. E38 needs catalog text for real owner output of every answer reason. E35 keeps the fallback for codes that no owner emits. The E38 test of the tree uses the same reading (the unknown text is allowed only for the fixture field). REVIEW.md lists "a code list that one module emits and another does not know".
Against: E107 permits "or the fallback text", and the code is not in `REFUSAL_REASONS`. E107 covers three other named reasons, and the catalog comment itself claims the codes of `execute_request`, so this does not refute the claim.
Reachable: the model route is enabled and `configure-cost-scope` was not run. docs/user-guide.md:1126 documents that state (`cost_scope_missing` in readiness), and the composition still wires the route (composition.py:112).
Not in the decided list.
Severity MINOR: a rare setup state; the turn state, the blocked status and the absence of a call or charge are correct, no raw code shows, and only the cause text is lost.
`cost_measurement_conflict` (admission.py:172): the missing text is reproduced at the leaf; the owner path (a final report during the call) is by reading only.

## C8 claude-1

# Vote C8 / claude-1: REAL, MINOR

Requirement. The contract "Turn states" defines `accepted` as "no answer row, `cancelled_at` null and `preparation_started_at` null" and `cancelled` as "`cancelled_at` is set". "K1 receipt" says "`state` is a turn state or null". AC7 says that `turn_state` alone maps a turn to `TURN_STATES`. `docs/local-review.md:700` also says "`state` (a turn state or null)".
Actual. `src/smi_assistant/conversations/store.py:324-325` returns the literal `state='accepted'` for each CC2 replay and reads neither time nor answer. CC3 (line 378) and CC4 (line 434) duplicates return the current state.

Own reproduction (voter-probes/C8-claude-1/test_c8_probe.py, PostgreSQL through `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q`, 1 passed):
```
C8 untouched | first accepted 1 | replay 200 duplicate accepted answer_id None | same turn True | CR2 accepted | own duplicate None
C8 cancel | first accepted 1 | replay 200 duplicate accepted answer_id None | same turn True | CR2 cancelled | own duplicate ('duplicate', 'cancelled')
C8 cancel | CC3 after replay 409 conversation_turn_cancelled None | turns 1 | answers [{'n': 0}]
C8 prepare | first accepted 1 | replay 200 duplicate accepted answer_id None | same turn True | CR2 complete | own duplicate ('duplicate', 'complete')
C8 prepare | CC3 after replay 200 None duplicate | turns 1 | answers [{'n': 1}]
```
Client consumer, read by me. `conversations.mjs:207-208` intends "a duplicate receipt of a turn that did not start is prepared too", so it uses `receipt.state` as the current state; with the literal, the condition is true for each duplicate. `showReceipt` (line 494) also shows this state. The hunter's `l3-probes/controls.mjs` is only a second check of the client result.

Other reading examined: "the replay returns the original receipt". That sentence (`docs/local-review.md:100`) is in the S12 command section, not in the K1 section. K1 AC4 says only "`duplicate` with the original turn", and the same receipt gives the current `draft_version`, so it is not a copy of the original receipt. The decided list has no entry on this point.
Reachability: rare but real. The CC2 response is lost, a CR2 read shows the turn, the person selects Cancel or Prepare, then presses Enter on the same text (E89 keeps the request ID).
Severity: MINOR. There is one turn, no second model call and no data change. The effect is a wrong state value in the receipt and one needless CC3; CR2 then shows the correct state.

## C8 claude-2

# C8, voter claude-2: REAL, MINOR
- Code: `store.py` `send`, replay branch: `state='accepted'` is a constant. `draft_version` of the same receipt is the current value, so the replay is not a copy of the original receipt.
- Requirement: contract "K1 receipt": "`state` is a turn state or null". "Turn states" defines `accepted` as "no answer row, `cancelled_at` null and `preparation_started_at` null"; AC7: "`turn_state` alone maps a turn and its answer read to `TURN_STATES`". `docs/local-review.md` K1 section: "`state` (a turn state or null)". A cancelled or answered turn is not `accepted`.
- Other reading: AC4 "`duplicate` with the original turn" concerns the turn, not its state. `docs/local-review.md:100` ("returns the original receipt") is for the decision commands with the keys `target`/`expected_head`/`payload`, not for K1. The decided list does not settle this point.
- Own server probe (PostgreSQL, managed run review-20261216131919-54783), `pytest -s voter-probes/C8-claude-2/test_c8_probe.py`, 1 passed:
```
C8 not started | CC2 replay duplicate accepted | CR2 accepted | CR3 accepted | CC4/CC3 replay None None | new model calls 0
C8 cancelled | CC2 replay duplicate accepted | CR2 cancelled | CR3 cancelled | CC4/CC3 replay cancelled None | new model calls 0
C8 answered | CC2 replay duplicate accepted | CR2 complete | CR3 complete | CC4/CC3 replay complete None | new model calls 0
C8 interrupted | CC2 replay duplicate accepted | CR2 interrupted | CR3 interrupted | CC4/CC3 replay None conversation_turn_preparing | new model calls 0
```
- Own client probe, `node voter-probes/C8-claude-2/ui.mjs` (stateful stub; lost CC2 response, the normal screen reads show Cancel after 15 s, click Cancel, Enter). Control = the same stub with the current state in the receipt:
```
{"receiptState":"constant (head)","action":"cancel",...,"cc2":2,"cc3":1,"status":[["refused","The saved version changed. Review the current version before starting a new request.A person stopped this turn. It gets no answer."]]}
{"receiptState":"current (control)","action":"cancel",...,"cc2":2,"cc3":0,"status":[["done","Already recorded. This is the original resultState: Stopped by a person"]]}
```
- Reachable through the UI (path of E89 plus Cancel). The client test `receipt.state === 'accepted'` ("a turn that did not start is prepared too") is thus always true for a duplicate.
- Severity MINOR: rare input (lost response, then a cancel or an answer, then the same text). The effect is a wrong receipt field, one needless CC3 and a refusal message. No data loss, no second turn, no model call; CR2 and CR3 show the correct state.

## C9 claude-1

# Vote C9, claude-1: NOT REAL (MINOR if the tally accepts it)

The observed behaviour is true, but no cited requirement forbids it, and the contract specifies this outcome.

Own probe: `dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider -c /dev/null OUT/voter-probes/C9-claude-1/test_c9.py` (run review-20261216132014-56293, 6 passed). Literal output, cut after the retry (full lines in run.log):
```
C9 question_4000 CC3 (200, None, None, 'partial') claim {'s': True, 'd': True} answer rows + 1 retry (200, None, None, 'partial')
C9 question_4001 CC3 (400, 'invalid_request', None, None) claim {'s': True, 'd': True} answer rows + 0 retry (409, 'conflict', 'conversation_turn_preparing', None)
C9 equal_ordinal CC3 (400, 'invalid_request', None, None) claim {'s': True, 'd': True} answer rows + 0 retry (409, 'conflict', 'conversation_turn_preparing', None)
C9 members_11 CC3 (400, 'invalid_request', None, None) claim {'s': True, 'd': True} answer rows + 0 retry (409, 'conflict', 'conversation_turn_preparing', None)
C9 over_total CC3 (409, 'conflict', 'conversation_state_unreadable', None) claim {'s': False, 'd': False} answer rows + 0 retry (409, 'conflict', 'conversation_state_unreadable', None)
```
Requirements against the claim:
- Contract "Question context port" and docs/knowledge.md:358 are about `KnowledgeAssistant.ask`: "before any row". The port writes no answer row (`answer rows + 0`). The turn claim is a row of another owner, written before the port is used.
- AC6 orders it this way: prepare "fixes the context (AC5), sets `preparation_started_at` ... and commits. Then it calls `ask`". "When `ask` raises, CC3 answers by the K1 reason rule (an owner code) ... The turn keeps `preparation_started_at`, so its state is `preparing` and then `interrupted`". E43: a second CC3 is 409 `conversation_turn_preparing`.
- K1 reasons: "another code that starts with `invalid_` is 400 with reason null". This is the observed 400.
- The refusal before any write is promised for named damage only: more than 16,384 item bytes (AC5, AGENTS.md, knowledge.md:417; the `_fix_context` docstring says "above the port bound"), acceptance bounds, member ordinal range, member `cancelled_at` (knowledge.md:406). `over_total` shows that the byte promise holds. No text names question length, equal ordinals or member count.
- Reachability: SQL tampering only. CC2 refuses input above 4,000 bytes, `UNIQUE (conversation_id, ordinal)` prevents equal ordinals, and the window is at most 10 turns.
Counter-reading: the last docstring clause ("never starts a preparation that `ask` would refuse"), read alone, is wider than the check. In its sentence it is the result of the byte-bound check. There is no model call, no cost and no false answer.

## C9 claude-2

# C9 — vote of claude-2: REAL, MINOR (synthetic input only)

Own probe (managed wrapper): `python -B -m pytest -q -s -p no:cacheprovider OUT/voter-probes/C9-claude-2/test_c9.py` (6 passed; run review-20261216131945-55472)
```
control_4000      CC3 200 partial                                        started False -> True  answer rows 1
question_4001     CC3 400 invalid_request, reason None, new-human-request started False -> True  answer rows 0  retry 409 conversation_turn_preparing
total_over_16384  CC3 409 conversation_state_unreadable                  started False -> False answer rows 0  retry same
ordinal_0         CC3 409 conversation_state_unreadable                  started False -> False answer rows 0  retry same
ordinal_duplicate CC3 400 invalid_request, reason None, new-human-request started False -> True  answer rows 0  retry 409 conversation_turn_preparing
eleven_members    CC3 400 invalid_request, reason None, new-human-request started False -> True  answer rows 0  retry 409 conversation_turn_preparing
```
(lines shortened; model calls 0 in each case)

Why REAL:
- Rule S15-R1-C3 (decided list): "a request over the port limit fails before any model call with a clear reason". The port is 0-10 items, ascending. Eleven items fail with reason null.
- `_fix_context` docstring (store.py:399-405): damaged state is refused before any write, "so the turn never starts a preparation that `ask` would refuse". Three shapes that the port refuses do start it, because `QuestionContext(...)` (store.py:387) is built after the commit. The turn can then never be answered.
- The sibling damage (byte total, ordinal 0) is refused correctly, so the correction covers only a part of the port shape.

Limits of the claim:
- The contract sentence "A wrong shape raises `invalid_question_context` before any row" does NOT support the candidate: it is about `ask`, and no answer row is written.
- AC5 and docs/knowledge.md:406,417 name only the byte total, the bounds, the ordinal range and `cancelled_at`. No binding text names the 4,001-byte question or the duplicate ordinal; for those two only the docstring is not met.
- Unreachable without SQL: `valid_input` has the same 4,000-byte limit, the window is at most 10 turns, and `UNIQUE (conversation_id, ordinal)` holds. No model call, no cost, no data loss. So MINOR at most, and at the low end.
- Not settled by the decided list (R2-C4, R2-C5 and R2-C7 are other rows).

## C10 claude-1

Vote: REAL. Severity: MINOR (synthetic input only; the root lines are PRE-EXISTING at 0c17ac1c, CR2 to CR4 are new callers). Own reproduction: yes.

Command: `PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- python -B -m pytest -p no:cacheprovider -q -s OUT/voter-probes/C10-claude-1/test_c10.py` (run review-20261216132029-57003, 1 passed; it prints and does not assert). One thread, two complete turns, turn 2 tampered. Columns: HTTP, error code, state, CR2 turn states, finding count.
```
intact CR2 (200, None, 'active', ['complete', 'complete'], 0)
unknown_INPUT CR2 (200, None, 'active', ['complete', 'unavailable'], 0)
unknown_INPUT CR3 (200, None, 'unavailable', [], 0)
unknown_INPUT CR4 (200, None, None, [], 0)
unknown_SELECTED CR2 (503, 'unavailable', None, [], 0)
unknown_SELECTED CR3 (503, 'unavailable', None, [], 0)
unknown_SELECTED CR4 (503, 'unavailable', None, [], 0)
read raises KeyError '00000000-0000-0000-0000-000000000000' (.../src/smi_assistant/store.py, 260)
restored CR2 (200, None, 'active', ['complete', 'complete'], 0)
```
- Cause: `usable` (store.py:238) checks only `input_support_ids`; line 260 indexes `by_id` with the selected IDs. `Conversations._answer` (conversations/store.py:505-509) catches only EvidenceError, so the KeyError reaches the router. One damaged answer removes the full CR2 log, also the intact turn 1.
- Requirement: contract line 33 (`unavailable`: "an answer that the reader cannot read") and AC8 ("CR3 answers 200 for each turn state"). The same unknown ID in `input_support_ids` gives 200 `unavailable`, so the reader already has this behaviour for the sibling column.
- Weak point of the claim: the "K1 unreadable value" definition (contract line 57) lists wrong type, number range, time and nesting, not an unknown ID. No E row has this input. I rely on the general text of line 33 and AC8.
- Reachability: SQL tampering only. `validate` (answers.py:79) accepts only selected IDs that are in the input set, and a withdrawn input makes `usable` false before line 260.
- Decided list: R2-C4 names query, publication and evidence rows, not `knowledge_answers`. It is thus not literally settled, but it has the same symptom and the same class (damaged stored row, 503 on CR2 to CR4). It fits as one more instance of that known issue.

## C10 claude-2

# C10, voter claude-2: REAL, MINOR

Own probe: OUT/voter-probes/C10-claude-2/test_c10.py, run `dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider <probe>` (run review-20261216132058-57790, exit 0). Literal output (long lines cut to the relevant part):
```
row succeeded selected 1 input 1 subset True
control [('CR2', 200, None, ['complete', 'complete']), ('CR3.0', 200, None, 'complete'), ('CR3.1', 200, None, 'complete'), ('CR4.0', 200, ...
selected unknown, answer 0 only [('CR2', 503, 'unavailable', None), ('CR3.0', 503, 'unavailable', None), ('CR3.1', 200, None, 'complete'), ('CR4.0', 503, 'unavailable', None), ('CR4.1', 200, None, None)]
read raises KeyError 260
input unknown (same damage, other column) [('CR2', 200, None, ['unavailable', 'complete']), ('CR3.0', 200, None, 'unavailable'), ('CR3.1', 200, None, 'complete'), ('CR4.0', 200, None, None), ('CR4.1', 200, None, None)]
```
- Cause: `src/smi_assistant/store.py:238` tests only `input_support_ids` for `usable`; line 260 then indexes `by_id` with the selected IDs. The `KeyError` is not an `EvidenceError`, so `Conversations._answer` does not give `UNREADABLE_ANSWER`.
- Requirement: AC8 "CR3 answers 200 for each turn state"; turn state `unavailable` includes "an answer that the reader cannot read". The same damage in `input_support_ids` gives 200 and `unavailable`. One damaged answer also makes the whole CR2 log 503, with the healthy second turn.
- Weak point of the claim: the definition of "K1 unreadable value" does not name an unknown UUID, and E26 and E108 do not list this column. Thus the general AC8 sentence supports the claim, not a row.
- Decided list: R2-C4 names query, publication and evidence rows. It does not name an answer row, so it does not settle C10 by its text. It is the same class (damaged stored row, 503 on the same three reads).
- Reachability: SYNTHETIC. `validate` (`answers.py:79`) accepts only IDs of the sent facts, and these facts are the stored inputs. Only SQL tampering gives this state, so MINOR is the maximum.
- Pre-existing: the same indexing is in `KnowledgeAssistant.read` at 0c17ac1c; the CR2, CR3 and CR4 routes are new in S15.

## Vote lines

```jsonl
{"candidate": "C1", "voter": "claude-1", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C1", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C2", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C2", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C3", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C3", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C4", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C4", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C8", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C8", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C9", "voter": "claude-1", "vote": "NOT REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C9", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C10", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C10", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
```
