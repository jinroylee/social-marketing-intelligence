# S15 review round 2, hunter L3 (composition and regression)

Head 86a5c8de. Paths are relative to the tree. Probes and logs: /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3

Commands (cwd = the tree):
- client: `node --test --test-reporter=spec /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3-client.mjs` (log l3-client.log; the repository stub DOM and fake clock)
- reducer: `node /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-cont/probes/L3/l3-reducer.mjs` (log l3-reducer.log)
- real HTTP: the real client modules against `make_server` and PostgreSQL, with the simulated model. `dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -q -s <file>` with l3_gap_probe.py (log l3-gap.log) and l3_http_probe.py (log l3-http.log)

The probes print observed values; "passed" in a log does not mean that the product is correct.

## S15-R2-L3-1 — MAJOR — behaviour-change, composition-order
**The screen reads the knowledge gap one time, usually while the answer is still in progress. The gap and the enrichment link then do not show when the answer ends.**

- Where: `src/smi_review/static/client/conversations.mjs:462` (`researched`), `:552-557` (`turnView.update`), `:713/:727` (`researchedOnce` in `openAnswer`), `:283-307` (`research`).
- Expected: AC13 "For a turn with an answer, the screen reads AR3 ... and shows the gap"; row E75; `docs/local-review.md:440` (the asker follows "Propose bounded enrichment" when the answer is empty, missing, ambiguous, stale or currently unsupported) and `:724`.
- Actual: CR2 gives `answer_id` as soon as the `in_progress` answer row exists. AR3 correctly gives gap null at that time. The screen marks the answer as read and never reads AR3 again. It keeps "Knowledge gap: None", without the link, until a page load.
- Reproduction, REAL (path: send a question; the model takes 5.5 s; the installed route bound is 30 s and E88 uses 12 s). l3-gap.log:
```
gap open tab at about 4 s {"state":"preparing","gap":"Knowledge gap: None","link":false,"ar3":1}
gap open tab at about 8 s {"state":"partial","gap":"Knowledge gap: None","link":false,"ar3":1}
gap open tab at about 25 s {"state":"partial","gap":"Knowledge gap: None","link":false,"ar3":1}
gap after a page load {"state":"partial","gap":"Knowledge gap: Published information is old","link":true,"ar3":1}
during the model call (answer status, CR2 state, CR2 answer_id set, AR3 gap): [('in_progress', 'preparing', True, None)]
```
- Instances (l3-client.log): P1, a log turn (also wrong after 120 s more, so freshness revalidation does not correct it); P1c, the standalone answer page opened during the preparation; P1b, a complete turn whose source is withdrawn later (gap `published_support_unavailable` does not show). P1b and P1c ran with stub responses only.
- Refutation tried: the comment at `:282` says "One read for each answer". The contract has no such limit, and the first read is not of a finished answer. A page load is the only recovery. When CR2 first shows the turn after the answer ended, the result is correct.
- Baseline 0c17ac1c: not there. The old POST was synchronous and the old answer page rendered `enrichment.context` on each GET (`app.py:303-310`, `enrichment_views.answer_actions`). Not from the round 1 corrections.

## S15-R2-L3-2 — MAJOR (draft text loss) — composition-order, sibling of C2
**After an accepted first send, the composer assumes that the server emptied the draft. When another tab saved a draft, the server kept it, and the next automatic save overwrites it without a conflict.**

- Where: `src/smi_review/static/client/composer.mjs:160` (`sendAccepted`: sets `version` from the receipt and `saved: ''`); `logLoaded` then ignores the CR2 draft when no conflict is open.
- Expected: AC4, when `draft_version` is not the current version "the draft does not change"; AC14, a different stored draft gives `conversation.draft.conflict` with the two actions (S15-G18, E93). Accepted C2 point 3 states the rule: a draft version that another tab changed "gives the normal conflict flow and overwrites nothing".
- Actual: the client compares the sent version with its own known version, not with the server. Tab A sends with version 0; the server draft of tab B is at version 1; the receipt returns 1. A takes 1 as the version of an empty draft. Its next CC5 carries 1 and is accepted.
- The receipt alone cannot show the difference: an emptied draft (0 to 1) and one save in another tab (0 to 1) both return 1. The next CR2 read does show it, and the reducer does not use it.
- Reproduction, REAL (path: one conversation open in two tabs; type a note in B, wait 1 s, close B; send in A; type one key in A). l3-http.log:
```
tabs server draft after the save of B {"state":"saved","version":1,"text":"long unsent note of tab B",...}
tabs server draft after the send of A (AC4: does not change) {"state":"saved","version":1,"text":"long unsent note of tab B",...}
tabs composer of A {"text":"","conflicted":false,"version":1,"saved":""}
tabs server draft after one key in A {"state":"saved","version":2,"text":"n",...}
tabs requests of A {"sends":[["6fd6d441",0,{"input":"question of tab A","draft_version":0},200,"accepted"]],"drafts":[[1,"n",200,null]],"message":null}
```
  l3-reducer.log shows the same with the reducer alone, also after `logLoaded` with the text of tab B.
- Instances: the one branch at `:160`. By reading, an exact resend whose body carries the known version takes the same branch (not run). The other branch (`:161-163`, the C2 correction) sends CC5 at the known version.
- Refutation tried: the tests model `otherTab` only with a save in flight or an older resend, not before a first send. No decided point or known limit covers it.
- Baseline 0c17ac1c: no drafts there. At 0c57794b `sendAccepted` did the same, so round 1 did not introduce it; the C2 correction kept it in this branch.

## S15-R2-L3-3 — MINOR — composition-order
**After an accepted send whose response is lost, the automatic draft save conflicts with the same send. The screen blames another window, and saves stay stopped after the resend succeeds.**

- Where: `src/smi_review/static/client/composer.mjs:168-170` with `:124-127` (`sendFailed` schedules a save with the old version), `:155-161` (`sendAccepted` keeps `conflicted`).
- Expected: E89 path (accepted, response lost, Enter again). AC14: the conflict state is for a different stored draft. The text says "A different draft was stored in another window".
- Actual: the accepted send already incremented the draft version, so the save 1 s later gets 409. The resend gives `duplicate` and an empty box, but the conflict stays. The next typed text is not saved, also not on leave, until the person selects an action.
- Reproduction, REAL path (one lost CC2 response, as E89; more than 1 s before the second Enter). l3-http.log:
```
lost before the second Enter {"message":"A different draft was stored in another window. ...","box":"question one"}
lost after the duplicate receipt {"message":"A different draft ...","conflicted":true,"box":"","server":{"state":"empty","version":1,"text":"",...}}
lost next note after 2.5 s and a page leave {"server":{"state":"empty","version":1,"text":"",...},"sends":[[...,"accepted"],[...,"duplicate"]],"drafts":[[0,"question one",409,"conversation_draft_conflict"]]}
```
  Control (l3-client.log, P2 0): Enter again before the save gives no conflict, and the next note is saved.
- Counter-evidence: AC14 says that saves stop after a conflict until an action, and the message with its two actions is visible. Thus MINOR. The `PAIRS` model in `tests/client/composer.test.mjs:279` uses only a send that did not reach the server.
- Baseline 0c17ac1c: no drafts there. Not from the round 1 corrections (by reading).

## S15-R2-L3-4 — MINOR — composition-order
**When the conversation that is the cursor of the shown rail page is removed, the rail keeps its old rows and cannot refresh until a page load.**

- Where: `src/smi_review/static/client/conversations.mjs:309-400` (`openRail`; the cursor view), `:692` (`rail?.refresh()` after a clear).
- Expected: AC13, the rail shows CR1. E21 and E82 say that CR1 refuses a deleted or expired cursor with 400 `invalid_conversation_cursor`, so the client must handle it.
- Actual: "More conversations" reads `?cursor=C20`. After C20 is deleted or expires, each refresh gets 400. The rail keeps the old rows, with no error text and no control for the first page.
- Reproduction, REAL path (21 or more conversations; open C20, select "More conversations", delete C20). The probe uses a stub with the E21 response; the client ran, the server did not. l3-client.log:
```
P4 page 2 {"rows":["SecondDraft: Draft storedLast "],"error":null,"next":false}
P4 after the deletion {"rows":["SecondDraft: Draft storedLast "],"error":null,"next":false}
P4 60 s later {..., "error":null,"next":false,"reads":["/conversations?cursor=c0000000-...-000000000001", (4 times)]}
```
- Instances: deletion in this tab, deletion in another tab, expiry of the cursor conversation (only the first one ran).
- Baseline 0c17ac1c: no rail there. Not from the round 1 corrections (by reading).

## Probes and checks that gave no finding
- P3 (l3-client.log): a second question sent before the CR2 read after a receipt uses the old head and gets `conversation_head_conflict`. The text stays and E92 recovers. CR2 took 144-160 ms with 20 turns, so the window is very short. Observation only.
- P2 with Enter again at once: one turn, no conflict, next note saved.
- By reading only: context selection order, cap and the 34-byte reserve (C3); expiry order and limits (C6); `ask` callers without context; `remove_question_words`; the optional `first` step of `reply.command` against the S12 and S14 commands; the stored JSON loader move; inspector precedence; CR2 paging; the tools adapter (`knowledge.read` reads a query result, not an answer, so the new answer keys do not reach it).
- Docs, by reading and grep: no stale table count, control count or retired question form. `docs/knowledge.md:397` calls the bound "item bytes" while `:415` defines counted bytes; the line states the range of the setting, so this is an observation only.
- The downstream damaged loaders of verify-r1 were not examined again.
