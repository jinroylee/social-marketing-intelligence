# S15 round 2: Validator vote

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/3a21c5753a844f93a4b191146308bb3f/tree`; `git rev-parse HEAD` = `86a5c8de3c1a6cfcdf0aa7c3b894f0eeffc7dc1b` (the pinned SHA); `git branch --show-current` = empty (detached HEAD).

| ID | Vote | Severity | Input | Own reproduction |
|---|---|---|---|---|
| C1 | REAL | BLOCKER | real | yes |
| C2 | REAL | MAJOR | real | yes |
| C3 | REAL | MAJOR (partial correction of round 1 C1) | real | yes |
| C4 | REAL | MINOR | synthetic | yes |
| C5 | REAL | MINOR | synthetic | yes |
| C6 | REAL | MINOR | real, rare | yes |
| C7 | REAL | MINOR | real, rare | yes |

## How I reproduced

- I wrote my own probes and did not open the probe files of the hunters.
- Client: `node OUT/probes/client.mjs` and `node OUT/probes/c7b.mjs`, output in `OUT/probes/client.log`. They mount the real client modules with the in-tree `setup()` stub of `tests/client/conversations.test.mjs`. For C1, C3 and C6 the stub keeps the draft text, version and head by the AC4 and AC9 rules.
- Server: `OUT/probes/test_probe.py` and `OUT/probes/test_c4_errors.py` through `dbtest_lock.sh --managed validator`, with the real K1 routes, PostgreSQL and the simulated model. Output: `server.log`, `server-c2.log` and `server-c4.log` hold the wrapper tail; the full logs are in the `runs/` directory of this generation.
- The first run of `test_probe.py` gave 14 passed and 1 failed. The failure was my C2 probe: its fixture did not install the campaign tables. With the `discovery_setup` fixture it passes (`server-c2.log`).
- I did not run a real browser or a real client against a real server in one process. For C1, C2, C6 and C7 I joined the two halves: the server responses in the second list are the ones that the stub gives in the first.
- Feasibility trial: I patched a scratch copy of the tree (`OUT/probes/trial_patch.py`) for C1, C2, C3, C6 and C7. The 59 existing tests of `composer.test.mjs` and `conversations.test.mjs` pass on it, and the probes give the expected results (`OUT/probes/client-trial.log`). The patch shows that the corrections can work. It is not a reviewed correction.

Root causes: C1 and C6 share one cause, and the class instruction under C1 covers both. The other candidates have separate causes.

## C1: REAL, BLOCKER

Evidence (client, then server):
```
C1 saves_by_B=1 after_send {"text":"long unsent note of tab B","version":1}  final {"text":"n","version":2}  saves [[1,"n",false]]  message null
C1 saves_by_B=2 final {"text":"n","version":3}  saves [[2,"n",false]]  message null
C1 exact resend (first send lost before the server, B saves, Enter again) final {"text":"n","version":2}  message null
C1 control, no send: final text of tab B kept, message "conflict"
server: A sends draft_version 0 -> [200,"accepted",draft_version 1], draft "long unsent note of tab B 0"; A saves "n" at 1 -> [200,"saved",2], draft "n"
```
- Severity: S15-G18 and E93 require the conflict flow for a different stored draft, and here a saved text of the user is replaced with no message, which is the "data loss" of the REVIEW.md scale. The input is reachable: one conversation in two tabs, as in rows E92 and E106.
- The loss is permanent when tab B is closed. When tab B is open, its box still holds the text.
- The exact resend instance, which the candidate had only by reading, also reproduces.
- AC4 itself holds: the send does not change the draft. The next automatic save does.
- The receipt alone cannot show the difference. When B saved one time, the receipt holds sent version + 1, which is also the value of a normal send. `tests/test_conversations.py:249-250` fixes that receipt value.

**CORRECTION INSTRUCTION (class C1 + C6: the composer takes the server draft state from a send receipt).**
- Behaviour, binding (AC4, AC14, S15-G18, E93):
  1. After an accepted or duplicate send, no automatic or leave save may replace a stored draft that this tab did not write or read.
  2. When the stored draft is another non-empty text, the normal conflict flow shows with its two actions, and the server text stays until the person selects one.
  3. When the send emptied the draft, the next text saves as now, with no conflict (E90).
  4. The round 1 C2 result stays: after a resend with an older version, the sent text of this tab does not stay as the draft.
- Layers: `sendAccepted`, `logLoaded`, `draftDue`, `threadLeave`/`pageLeave` and `canSave` in `composer.mjs`; `sendTurn` and the CR2 `show` in `conversations.mjs`. `show` already dispatches `logLoaded` with the CR2 draft, and `sendTurn` already refreshes CR2 after the receipt.
- Non-binding way (trialled): after `sendAccepted` on the branch `body.draftVersion === state.version`, hold saves until a `logLoaded` confirms the draft. Empty draft text: take its version and save a newer text. Non-empty draft text: go to the conflict state.
  - Hazard 1: `freshness.refresh` returns a read that is already in flight, so the CR2 result can be older than the receipt. Ignore a draft version below the receipt version and read again.
  - Hazard 2: typing is possible between the receipt and the CR2 result. Keep the `due` or `leaving` intent for that time.
  - Hazard 3: after `close()` no CR2 read runs, so a text typed in that short time is not saved. If this way is selected, record that as a known limit. Do not save blindly there.
- A change of the receipt (for example `draft_version` null when the draft did not change) is another way, but it changes a pinned server result. It needs a coordinator decision.
- Failing tests to commit first:
  - `tests/client/conversations.test.mjs`, `E93: a send does not let the next save replace a draft that another tab stored`. Input: the thread loads with an empty draft at version 0; the stub server then holds `long unsent note of tab B` at version 1 (second case: version 2; third case: the first CC2 is lost before the server, B saves, Enter again); send `question of A`; type `n`; tick 1,000 ms. Expected: the server text is still the text of tab B, the conflict message and both actions show, and the box holds `n`. Control with no save in B: one CC5 `n` at version 1 and no message.
  - `tests/client/composer.test.mjs`, `AC14: after sendAccepted a different stored draft gives the conflict state`. Input: `input 'q'`, `send r1`, `sendAccepted {draftVersion: 1}`, `input 'n'`, `logLoaded {head: 1, draft: {state: 'saved', version: 1, text: 'B'}}`, `draftDue`. Expected: no `saveDraft` effect, `conflicted` true. Control with an `empty` draft: one `saveDraft` of `n` with `expectedVersion` 1.
  - The C6 test below.
- Scope limits: client only, plus the `composer.mjs` paragraph of `src/smi_review/static/client/AGENTS.md` and the draft bullet of `docs/local-review.md`. No change of `Conversations.send`, of the receipt or of the request digest. No new poll and no browser storage. Keep the round 1 C1 and C2 tests green.

## C2: REAL, MAJOR

Evidence:
```
server, during the model call [CR2 state, answer_id set, AR3 status, gap]: ["preparing", true, 200, null]
server, after: "partial", gap "stale_published_information"
client, first seen preparing: {"state":"partial","gap":"Knowledge gap: None","link":false,"ar3":1}   (the same 60 s later)
client, first seen final:     {"state":"partial","gap":"Knowledge gap: Published information is missing","link":true,"ar3":1}
client, standalone answer opened in progress: status "empty", "Knowledge gap: None", link false, ar3 1, cr4 3
```
- Severity: AC13 says "the screen reads AR3 ... and shows the gap with the S14 display codes", and the open screen shows "None" for an answer that has a gap. This is a wrong result on the main path: send a question, then wait for an answer that takes some seconds. A page load gives the correct result, so nothing is lost and I do not vote BLOCKER.
- Cause: `turnView.update` adds the answer to `researched` at the first `answer_id`, which exists while the answer is `in_progress`. `AssistantEnrichment._gap` gives null for that status. `openAnswer` has the same one-time guard (`researchedOnce`).

**CORRECTION INSTRUCTION (C2).**
- Behaviour, binding (AC13, E75, AC15 for the link of the old page): when a shown answer reaches its final state, the gap, the enrichment link and the journeys on the screen agree with AR3 for that final answer, without a page load. This applies to the log turn and to the standalone answer page. The rule "there is no other polling" stays: use only the CR2 and CR4 reads that the screen already makes as the trigger.
- Behaviour for a later withdrawal, when the turn state becomes `unavailable`: AR3 then gives `published_support_unavailable`, so a new AR3 read at that state change is consistent with AC12 and AC13. No row states it. I mark it as non-binding, but the same trigger covers it.
- Non-binding way (trialled): read AR3 when the pair (answer ID, turn state) changes and the state is final; on the standalone page, when `status` or `usable` of CR4 changes. Make sure that an older AR3 response cannot replace a newer one. My trial does not handle that order.
- Failing tests to commit first, in `tests/client/conversations.test.mjs`:
  - `AC13: the gap shows when an answer that was in progress ends`. Input: CR2 gives turn T1 `preparing` with `answer_id` A, then `partial`; AR3 gives gap null while the turn is `preparing`, then `missing_published_information`; tick 3,000 ms. Expected: the gap text of that code and one `[data-link="enrichment"]`. After 60,000 ms more, no further AR3 read.
  - `AC13: the standalone answer shows the gap when the answer ends`. Input: CR4 `in_progress`, then `empty`, with the same AR3 change; two revalidations. Expected: the same gap text and link.
  - Control: a turn that is final at the first read makes exactly one AR3 read.
- Scope limits: `conversations.mjs` (`turnView`, `research`, `openAnswer`) and its docstring "One read for each answer". No change of AR3, of `_gap` or of CR2. S15-H1 stays: no task status text and no generated prose.

## C3: REAL, MAJOR

Evidence (`[expected_head, text, keepalive]`):
```
C3 save pagehide / hidden / link / close: [[0,"older",false],[1,"newest",false]]
C3 save control (thread still active):    [[0,"older",false],[1,"newest",true]]
C3 send pagehide / hidden / link / close: [[0,"older",false]]
C3 send control (thread still active):    [[0,"older",true]]
```
- Severity: AC14 says "one save of the newest text goes at once (`keepalive` after a page leave)", and the save goes without `keepalive` on user events that the contract covers.
- The time window is short: the thread switch and the page leave must both occur during one request. Alone, that points to MINOR. The partial-correction rule of REVIEW.md decides it: the accepted round 1 C1 covers this binding sentence, and the rest of the class still fails it on real input, so the finding keeps MAJOR.
- Limit of the evidence: the probe shows the request flag. It does not show a browser that drops the request.

**CORRECTION INSTRUCTION (C3).**
- Behaviour, binding (AC13, AC14, S15-G20): a page leave (`pagehide`, hidden, a link that leaves the screen, `close()`) applies to every thread that the page holds in memory. A thread with a save or a send in flight then makes its follow-up save with `keepalive: true`. At most one save is in flight for each thread. A thread with no changed text sends nothing (E94).
- Layer: `pageLeave` in `conversations.mjs`. The reducer already changes `leaving` from `thread` to `page`, so `composer.mjs` needs no change.
- Non-binding way (trialled): dispatch `pageLeave` to each entry of `memory`.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `AC14: a page leave reaches a thread that is not active`. Input: for each of the four leave kinds, with a held CC5 (`older`, then `newest` typed) and with a held CC2 that ends `uncertain`; select thread C2 before the leave; then release the request. Expected: the last CC5 of thread C holds the newest text with `keepalive` true, and never two in flight. Controls: a thread switch alone keeps `keepalive` false; an untouched second thread sends no CC5.
- Scope limits: client only. The known limit of a page that the browser destroys stays as it is.

## C4: REAL, MINOR

Evidence, `[CR2, CR3, CR4]`: 503 `unavailable`, reason null, for each of `knowledge_query_results` (`queried_at`, `coverage`, `unknowns`), `knowledge_query_members.versions`, `knowledge_publications.published_at`, `source_observations` (`captured_at`, `policy`) and `derivations.created_at`. Control `knowledge_answers.recorded_at` = `infinity`: 200, 200, 200.
- Exceptions of `KnowledgeAssistant.read`: `psycopg.DataError` for the times, `ValueError` for a 5,000-digit integer, and `TypeError` for a nested list in `unknowns` or `policy`.
- Severity: the contract definition "Turn states" gives `unavailable` for "an answer that the reader cannot read (..., a K1 unreadable value)", and CR2 answers 503 in its place. Only SQL damage gives this input, so it is synthetic and MINOR at most.
- E26 names only the answer row and E108 only the new tables, so no row lists these tables. The definitions "K1 unreadable value" and "Turn states" are the binding text. The loaders are older than S15; the K1 reads that use them are new.

**CORRECTION INSTRUCTION (C4).**
- Behaviour, binding (the two definitions, AC7, AC8): damage in a query, publication or evidence row of one answer does not stop the log. CR2 and CR3 answer 200, the state of that turn is `unavailable` in both (E37), the other turns read as before, and no finding shows.
- CR3 shows `answer` as the K1 unreadable value. `UNREADABLE_ANSWER` already gives that result.
- CR4: 200 with no finding and no exception text. The contract does not give the exact body when the complete read fails. Ask the coordinator for that body, or keep the fields of the answer row and show the fields that depend on the query as unreadable (non-binding).
- Non-binding way (trialled for CR2 and CR3): `Conversations._answer` changes a stored-value failure to `UNREADABLE_ANSWER`. With `DataError`, `ValueError` and `RecursionError`, six of the eight cases give 200 and `unavailable`. The two `TypeError` cases still give 503. Do not catch `Exception` or a database operation error: a lost connection must stay 503. Marked loaders in the owners, with type checks, are cleaner but larger.
- Failing test to commit first: `tests/test_conversation_unreadable.py::test_e108_a_damaged_query_or_evidence_value_makes_only_that_turn_unavailable`. Input: two answered turns with different supports; one damaged column of each table above, on the rows of turn 1 only. Expected: CR2 200 with turn 1 `unavailable` and turn 2 unchanged; CR3 200 with the same state; CR4 200 and no finding; the database snapshot equal before and after.
- Scope limits: no schema change and no repair of rows. For readable values, `KnowledgeAssistant.read` and `KnowledgeQueries.read` stay byte-identical, because other owners call them. `smi_knowledge` and `smi_ingestion` must not import from `smi_assistant`.

## C5: REAL, MINOR

Evidence:
```
C5 delete:  200 "deleted"; question "Jiyeon rash after cushion"; logical_terms ["after","cushion","jiyeon","rash"]; next expire() {0,0,0}; CR4 question_state "removed"
C5 expire:  {"conversations":1,"drafts":0,"answers":0}; the same question and terms stay; next expire() {0,0,0}
C5 control (undamaged): question "", logical_terms []
```
- Severity: AC10 says that an accepted delete "removes each turn answer question", and the question stays while CC6 answers `deleted`. Only SQL writes a non-null `question_removed_at` beside a kept question, so the input is synthetic and MINOR at most.
- CR4 hides the question, but the stored question and the saved-search terms stay, against S15-Q4 and S15-G2.

**CORRECTION INSTRUCTION (C5).**
- Behaviour, binding (AC10, S15-Q4, S15-G2, E79): after deletion or expiry, `question` is `""`, `query_scope.text` is `""` and `query_scope.logical_terms` is `[]`, whatever value `question_removed_at` held. A second call on a question that is really removed changes nothing and returns False. A damaged non-null time still reads as a removed question (round 1 C4).
- Layers: (1) `KnowledgeAssistant.remove_question`: the stored question decides whether the removal is done, not only the time. (2) The orphan selection in `Conversations.expire`: select also a turn answer without a turn whose question is not empty. (3) The cleanup in `prepare` when the turn is gone uses layer 1.
- Non-binding way (not trialled): treat the question as removed only when `question = ''` and `question_removed_at IS NOT NULL`. A valid turn input is never blank, so the empty text is a safe mark. Do not decode the stored time.
- Failing test to commit first: `tests/test_conversation_retention.py::test_ac10_a_damaged_removal_time_does_not_keep_the_question`. Input: question `Jiyeon rash after cushion`, prepared; SQL sets `question_removed_at = 'infinity'`; then CC6, and as a second case `expire()` after a past `expires_at`; third case: an answer without a turn that is already in this state, then `expire()`. Expected: the three values above; `GET /knowledge/results/{query_result_id}` holds none of the words `jiyeon`, `rash`, `cushion`; a second call changes no row.
- Scope limits: no schema change. Do not change `remove_question_words` or the counts of undamaged data.

## C6: REAL, MINOR

Evidence:
```
server: send accepted (draft_version 1), response lost; save at version 0 -> 409 conversation_draft_conflict, stored draft {"state":"empty","version":1,"text":""}; resend -> "duplicate"
client, second Enter after 1,000 ms: message "A different draft was stored in another window. ..." before and after the duplicate; next text "next note": no CC5, also not at pagehide
client, second Enter before 1,000 ms: no message; "next note" saved
```
- Severity: the input is row E89 with more than one second before the second Enter. It is reachable, but it needs a lost response, so it is rare. The state is visible and has two actions.
- What is wrong under each reading: the screen says that another window stored a different draft. No other window exists, and the stored draft is empty.
- What is not settled: S15-G18 says "On a draft conflict, automatic saves stop until the user chooses", with no exception. The stop of the saves between the 409 and the resend follows that text, so I do not count it as a defect. E89 itself passes: one turn, `duplicate`, an empty box.
- The "no conflict" of E90 is for a save in flight at the send. It does not cover this input.

**CORRECTION INSTRUCTION (C6).** Use the class instruction of C1, with these additions:
- Behaviour: when the resend is accepted or `duplicate` and CR2 shows an empty stored draft, no different draft exists. The conflict message and state end, and automatic saves start again. When CR2 shows a non-empty different draft, the conflict stays (S15-G18).
- Non-binding: also avoid the false message before the resend, for example by a CR2 read before the conflict text shows while a send outcome is unknown. My trial does not do this.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `E89: a conflict that the same lost send caused ends with its duplicate receipt`. Input: the server accepts CC2 and the response is lost; tick 1,000 ms (the CC5 gets 409); Enter again (`duplicate`); CR2 gives an empty draft at version 1; type `next note`; tick 1,000 ms. Expected: one turn, no conflict message after the receipt, and one CC5 `next note` at version 1. Control: another tab stored `B` after the send, so the conflict stays and the server text stays `B`.
- Scope limits: as for C1. Do not remove the save after a failed send, because AC13 needs it.

## C7: REAL, MINOR

Evidence:
```
server: 22 conversations, page 2 ["thread 1","thread 0"]; after the cursor conversation is deleted: 400 invalid_request / invalid_conversation_cursor
client: page 2 rows unchanged after the deletion and 60 s later, error null, 0 buttons, 4 reads with the old cursor
client, second deletion (a page 2 row): main text "This conversation is gone. ...", and the rail still shows "Private question about Jiyeon"
```
- Severity: AC13 says that the screen "shows the rail (CR1)", and the rail shows old rows with no error. The input is real but rare: more than 20 conversations, page 2 open, and the last conversation of page 1 removed.
- My second probe shows a further effect: the first question of a conversation deleted later stays on the screen until a page load.
- Cause: after a source-free read, `freshness.mjs` keeps the last view on an error. That is correct for a temporary failure. This 400 is permanent for that cursor.

**CORRECTION INSTRUCTION (C7).**
- Behaviour, binding (AC13, AC3, E21, E82): when CR1 refuses the cursor of the shown page with `invalid_conversation_cursor`, the rail does not keep the old rows as if they were current.
- Non-binding way (trialled): the rail opens the first page again. An error text with a control to open the first page is also correct.
- Failing test to commit first: `tests/client/conversations.test.mjs`, `AC13: the rail leaves a page whose cursor conversation is gone`. Input: page 1 with `next_cursor` C; select "More conversations"; delete C; CR1 then answers 400 `invalid_conversation_cursor` for `?cursor=C`. Expected: the rows of the first page, and no further read with `?cursor=C`. Control: a 503 on page 2 keeps the rows and the page.
- Scope limits: `openRail` in `conversations.mjs` only. Do not change `freshness.mjs`, because other screens use its error rule, and do not change CR1. Allow one return to the first page for each refused cursor, so that no read loop can start.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
