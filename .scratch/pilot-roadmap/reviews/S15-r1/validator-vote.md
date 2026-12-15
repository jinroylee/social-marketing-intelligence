# S15 round 1 — Validator vote (blind third voter)

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/0b5258a5f6e1436d883c0a6c020ffdf1/tree`; `git rev-parse HEAD` = `ad5dd2d9168dff3f1cd5dd7cdae7e17542cbc51b` (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD). `src tests docs tools` equal `0c57794b`.

My probes are in `OUT/probes-v/`. They are my own files; I did not run the hunters' probes.
- `c1_c2.mjs` (log `c1_c2.log`): the real screen, reducer, API client and freshness, with the repository DOM and clock helpers and a small stateful draft/send stub that follows AC4 and AC9.
- `c1_paths.mjs` (log `c1_paths.log`): reducer sequences.
- `test_v_probe.py` (log `db.log`, managed run `validator-20261215172047-95229`, 5 passed) and `test_v_c3.py` (log `c3.log`, managed run, 2 passed): real PostgreSQL through K1. They print observations; a pass does not mean that the behaviour meets the contract.
- `trial/`: a COPY of the client with a trial change, to check that the C1 and C2 instructions are possible together (log `trial.log`). The tree was not changed. The trial is not a patch proposal.

| Candidate | Vote | Severity | Input |
|---|---|---|---|
| C1 | REAL | MAJOR | real, narrow timing |
| C2 | REAL | MAJOR | real, after one lost send |
| C3 | REAL | MINOR | real, rare |
| C4 | REAL | MINOR | synthetic |
| C5 | REAL | MINOR | real (doc drift) |
| C6 | REAL | MINOR | real (doc drift) |

Root causes: C1 and C2 are both in the `composer.mjs` draft-save state machine, but they are two separate defects (a lost leave intent; a resend that does not account for a draft save). Give them separate tests. The other candidates are independent.

---

## C1 — Leaving during an older draft save loses the newer draft: REAL, MAJOR

**Own reproduction** (type `older`, 1,000 ms, CC5 held, type `newest 초안`, leave, release CC5, 5,000 ms):
```text
C1 thread: saves=[{"text":"older","expected":3}] server draft="older"
C1 pagehide: saves=[{"text":"older","expected":3}] server draft="older"
C1 hidden: saves=[{"text":"older","expected":3}] server draft="older"
C1 navigation: saves=[{"text":"older","expected":3}] server draft="older"
C1 close: saves=[{"text":"older","expected":3}] server draft="older"
C1 CONTROL no leave: saves=[{"text":"older","expected":3},{"text":"newest 초안","expected":4}] server draft="newest 초안"
C1 CONTROL leave with no save in flight: server draft="newest"
```
The controls show that the leave causes the loss: without it the newest text is saved. Cause: `composer.mjs` `threadLeave`/`pageLeave` returns only `cancelSchedule` when `canSave` is false because of `state.saving`, and does not set `due`. `draftSaved` then finds `due` false. After `close()`, `conversations.mjs` `saveDraft` also returns at `if (closed) return`.

**Severity.** AC14 fails for this input: "the newest text wins. `threadLeave` and `pageLeave` save at once"; the input is reachable in the shipped screen with ordinary typing and no invalid data. I do not vote BLOCKER, although the scale names data loss, for three reasons:
- The usual leave paths of AC13/AC14 work (E71, E95, E62 and my controls).
- The person must type and leave while one CC5 is in flight. The CC5 handler took 24–37 ms in my run, so the window is small unless the server is slow or waits for a lock.
- After a thread switch the text stays in page memory, and a later leave of that thread saves it (`c1_paths.log`, "leave twice"). The loss becomes permanent only at a page load.

If the coordinator reads "data loss" without regard to size and window, the literal scale gives BLOCKER.

**Correction instruction**
- Behaviour (binding: AC13, AC14, S15-G20): a leave during a draft save must keep the save intent. When the save in flight succeeds and the current text differs from the saved text, the reducer emits exactly one more `saveDraft` with the newest text and the new version. At most one save stays in flight. No extra save occurs when the text equals the text in flight. A conflict still stops automatic saves (S15-G18), and text above 4,000 bytes is still not saved.
- Layers: (1) `reduceComposer` cases `threadLeave` and `pageLeave`; `state.due` already exists for this purpose. (2) `saveDraft` in `conversations.mjs`: after `close()`, a successful result must still reach the reducer, so that the last save can go. It must not touch the DOM or start a timer. (3) The follow-up save after a page leave must use `keepalive: true` (AC13).
- Failing tests to commit first:
  - `tests/client/composer.test.mjs`, `AC14: a leave during a draft save saves the newest text after draftSaved`. Input: `input 'a'`, `draftDue`, `input 'ab'`, `threadLeave` (second case `pageLeave`), `draftSaved {version: 4}`. Expected: no `saveDraft` at the leave; after `draftSaved` one `saveDraft` with text `ab`, `expectedVersion` 4, `keepalive` false for `threadLeave` and true for `pageLeave`. Controls: no second input gives no second save; `draftConflict` instead of `draftSaved` gives no save.
  - `tests/client/conversations.test.mjs`, `AC13: each leave event during a held CC5 sends the newest text when the CC5 returns`. Input: the sequence of my reproduction for thread switch, `pagehide`, `visibilitychange` hidden, link click and `close()`. Expected: two CC5 in total, the second with the newest text and `expected_head` 4; never two in flight.
- Keep the existing test `E95: threadLeave and pageLeave save at once; ... none runs during a save or a conflict`: it asserts the one-in-flight rule and stays true.
- Scope limits: client only (`composer.mjs`, `conversations.mjs`, their tests, and the `composer.mjs` paragraph of `src/smi_review/static/client/AGENTS.md` if its text changes). No browser storage, no new poll, no server change.
- Limit to record: when the browser really destroys the page while a CC5 is in flight, no script runs after the response. The rules "at most one save in flight" and "one CC5 at once" of AC13/AC14 cannot both hold there. A parallel second save would break AC14 and can also end in a draft conflict. Do not add one without a coordinator decision; write the remaining case as a known limit.
- Non-binding: `draftFailed` also drops `due` (`c1_paths.log`, "due, then save failed"), so a newer text waits for the next input or leave. The contract has no row for a retry after a failed save.
- Feasibility: the trial copy gives the newest text in all five cases, and the 54 existing client tests of the two files pass on it.

---

## C2 — Exact send retry bypasses a draft save in flight: REAL, MAJOR

**Own reproduction** (CC2 lost before the server, automatic save after 1,000 ms, Enter again):
```text
C2 retry while save in flight: sends before save response=2, same body=true, draft_versions=3,3, box="", server draft="question to send" v4, saves=[{"text":"question to send","expected":3}]
C2 retry after save finished: sends before save response=2, same body=true, draft_versions=3,3, box="", server draft="question to send" v4, saves=[{"text":"question to send","expected":3}]
C2 CONTROL retry before any save: sends before save response=2, same body=true, draft_versions=3,3, box="", server draft="" v4, saves=[]
```
Server side on PostgreSQL: `C2 resend 200 accepted draft_version 11 after restart: {'state': 'saved', 'version': 11, 'text': 'question to send', ...}`. The server is correct (AC4: "Otherwise the draft does not change"); the defect is in the client.

The case is wider than the candidate title. The sent question also returns when the save has already FINISHED before the resend (second line). A fix that only adds the wait does not correct it.

**Severity.** AC14 fails: "When a draft save is in flight, the send waits for its result", and row E90 fails: "after a restart the sent text is not in the draft". The input is reachable: E89 itself covers the lost send, the automatic save follows after 1,000 ms without a user action, and then each Enter gives the wrong result. No text is lost and no second turn is made, so it is not a BLOCKER.

**Correction instruction**
- Behaviour (binding: AC14, E89, E90, AC4):
  1. An exact resend also waits for a draft save in flight.
  2. The resend keeps the same request ID and body (E89), also its old `draft_version`. Do not change the body: the server answers 409 `conversation_request_conflict` to a changed body (E46).
  3. After the send is accepted, the sent text must not stay as the saved draft, also when the save finished before the resend. The box is empty and unlocked.
- How the client can know: `sendAccepted` sets `saved: ''` for each receipt. That is correct only when the body carried the draft version that the server still had. If the body had an older version, the server draft still holds the text.
- Non-binding way for point 3: keep `saved` as the last saved text in that case, and send one normal CC5 with text `""` at the known version. A draft version that another tab changed then gives the normal conflict flow and overwrites nothing.
- Layers: `trySend`, `release` and the `sendAccepted` case in `composer.mjs`. Enter and the Send button share `trySend`.
- Failing tests to commit first:
  - `tests/client/composer.test.mjs`, `E89 and E90: an exact resend waits for the draft save in flight and keeps its body`. Input: `input 'q'`, `send r1`, `sendFailed uncertain`, `draftDue`, `send r2`. Expected: no `send` effect before `draftSaved`; after it one `send` with `requestId` `r1` and the first body.
  - `tests/client/conversations.test.mjs`, `E90: after a lost send, an automatic save and an exact resend, the sent text is not the server draft`. Input: two cases, the save held and the save finished, with a stub that keeps the draft version. Expected: two CC2 with equal bodies, one turn, box `""`, final server draft text `""`. Control: a resend before any save makes no CC5.
- Scope limits: client only. Do not change `Conversations.send`, the receipt or the request digest. Do not remove the save after a failed send: AC13 still needs the text saved if the person leaves.
- Feasibility: in the trial copy all three cases end with server draft `""`, and the 54 existing client tests pass.

---

## C3 — Preparation reclassifies an included context member: REAL, MINOR

**Own reproduction** (K1, PostgreSQL, fixture model):
```text
C3 prior prepared between accept and prepare bound 49 accepted [(1, 'included', None, 49, False)]
C3   prepared [(1, 'omitted', 'context_byte_limit', 83, True)]
C3 CONTROL prior never prepared: [(1, 'included', None, 49, False)]
C3 two members accepted [(2, 'included', None, 1044, False), (1, 'included', None, 1044, False)]
C3 two members prepared [(2, 'included', None, 1078, True), (1, 'omitted', 'context_byte_limit', 1078, True)]
C3 bound 49   ... model input keys [['question', 'support']] context [None]
C3 bound 4096 ... model input keys [['context', 'question', 'support']] context [[{'answer_id': 'd38ff9b8-...', 'ordinal': 1, 'question': 'Aster'}]]
```
The answer ID replaces `null` and adds 34 bytes to each item. `_fix_context` (`conversations/store.py:390`) then runs `select_context` again with the acceptance bound. AC5 gives one change at preparation: "each `included` member whose turn now has `cancelled_at` becomes `cancelled` ... The `answer_id` of each `included` member is fixed then." `docs/knowledge.md:417` states the same rule, so the code also differs from the installed document.

**Severity.** AC5 fails on reachable input, but the input is rare: the prior turn must be unprepared when the follow-up is accepted, the byte bound must be almost full, and the included total must be within 34 bytes for each member of that bound. The screen prepares a turn immediately after its receipt. The result is also not silent: CR3 shows `omitted` with `context_byte_limit`. That is the MINOR line "wrong result on a rare reachable input".

**Correction instruction**
- Behaviour (binding: AC5, S15-Q2, S15-G24): at preparation an `included` member changes only to `cancelled`, and only when its turn has `cancelled_at`. Growth of the item by its answer ID does not omit it. `omitted` members stay omitted. `context_digest` is the digest of the remaining included items with their fixed answer IDs (E111), and the same items go to `ask`.
- **Hazard, needs a coordinator decision before the fix.** The port `QuestionContext` refuses more than 16,384 bytes (binding definition). With `max_context_bytes` 16,384 and a full window, a plain "keep every member" change fails after `preparation_started_at` is committed. I ran it with a monkeypatch: `hazard prepare with every member kept: 400 ('invalid_request', None) state preparing second 409`. The turn can then never be answered, which is worse than the present defect. The contract does not say what happens there. Non-binding proposal: call `select_context` with `MAX_CONTEXT_BYTES` (the absolute port bound, already imported in `store.py`) in place of the acceptance bound. A member is then omitted at preparation only when the port would refuse the whole context. Add one sentence for this case to the contract and to `docs/knowledge.md`.
- Failing test to commit first: `tests/test_conversations.py::test_ac5_preparation_keeps_an_included_member_when_its_answer_id_appears`. Input: `settings(max_context_bytes=49)`, a publication, turn 1 `Aster` and turn 2 `Aster skincare price` both accepted before any CC3; then CC3 of turn 1 and CC3 of turn 2. Expected: the member is `included`, reason null, `answer_id` is the answer of turn 1; `digest` equals `context_digest` of that one item; the model input has `context` with that item. Second case: two members of 1,044 bytes and bound 2,098, both stay `included`.
- Add a test for the 16,384-byte window that asserts the decided result and that CC3 does not leave the turn without an answer.
- Scope limits: `_fix_context` and its docstring ("apply the byte bound again"), and the document sentence. Do not change the selection at acceptance or the item-bytes definition: E14 fixes both, with "total equal to the bound" included. E98 and E99 stay green.

---

## C4 — Malformed stored times abort K1 reads and context commands: REAL, MINOR (partly pre-existing)

**Own reproduction** (SQL changes one stored time after public creation; the same result for `infinity` and `10000-01-01 00:00+00`):
```text
C4 infinity recorded_at control [200, 200, 200] CR2/CR3/CR4 [(503, 'unavailable'), (503, 'unavailable'), (503, 'unavailable')]
C4 infinity finished_at control [200, 200, 200] CR2/CR3/CR4 [(503, ...), (503, ...), (503, ...)]
C4 infinity question_removed_at control [200, 200, 200] CR2/CR3/CR4 [(503, ...), (503, ...), (503, ...)]
C4 turn cancelled_at CR3 200 {'state': 'unreadable', 'code': 'k1_value_unreadable'} unavailable CR2 200
C4 cancelled_at send 503 unavailable None
C4 cancelled_at prepare 503 unavailable None
C4 cancelled_at prepare itself 409 conflict conversation_state_unreadable
```
**Severity.** The definition "K1 unreadable value" fails: it names "a time that the reader cannot convert (`infinity`, year 10000)", and AC8 says "CR3 answers 200 for each turn state". No writer in the tree stores such a time, so the input is synthetic and MINOR is the maximum. One damaged answer closes the whole log (CR2).

Pre-existing part: the `SELECT *` in `KnowledgeAssistant.read` and the decoding of `recorded_at` and `finished_at` exist at the base. `question_removed_at`, the K1 readers and the two context loaders are new.

**Correction instruction** (one class, two layers)
- Layer 1, `KnowledgeAssistant.read` (`src/smi_assistant/store.py:208`). A damaged `recorded_at`, `finished_at` or `question_removed_at` must not raise at the driver. Binding results: CR2, CR3 and CR4 answer 200; the damaged `recorded_at` or `finished_at` is `{state: "unreadable", code: "k1_value_unreadable"}`; CR2 `state` equals CR3 `state` (E37) and is in `TURN_STATES`. A damaged `finished_at` does not change the state (as E26). A non-null damaged `question_removed_at` is a removed question: `question` null, `question_state` `removed`.
- Layer 2, the `cancelled_at` selections in `Conversations.send` (the context window) and in `_fix_context`. Binding: no row change and no model call. Non-binding, but consistent with `prepare` on the damaged turn itself and with the conversations `AGENTS.md`: 409 `conversation_state_unreadable`. The contract names this code only for `head` and the draft `version`.
- Failing tests to commit first: `tests/test_conversation_unreadable.py::test_e108_a_damaged_answer_time_reads_as_unreadable` (three columns × `DAMAGED_TIMES`, through CR2, CR3 and CR4, expected as above) and `::test_e108_a_damaged_member_cancellation_refuses_send_and_prepare` (the code above, snapshot equal before and after, no new model call).
- Scope limits: `smi_assistant.store` must not import from `smi_assistant.conversations` (direction rule), so it cannot use `_guarded`/`_times` from there. For readable values the `read` result must stay byte-identical: `smi_tasks.assistant` and `smi_review.quality` also call it. No schema change and no repair of stored rows.
- Non-binding: the replay lookup in `ask` also uses `SELECT *`; K1 does not reach it with a saved answer, because `prepare` never calls `ask` again.

---

## C5 — Expiry documentation bounds every count by the limit: REAL, MINOR

**Own reproduction**: one expired conversation with two answered turns: `C5 expire(limit=1) {'conversations': 1, 'drafts': 0, 'answers': 2}`. The code is correct. AC10: "it removes at most N conversations, N drafts and N orphan answers", and `answers` also counts "those of the removed conversations".

**Severity.** AC17 requires `docs/development.md` to state `expire-conversations`, and it states a false bound: "`--limit N` (1–10,000) bounds each of the three counts". The input is real (two turns in one thread). It is doc drift that misstates behaviour, so MINOR.

Instances: `docs/development.md:448` and the `expire` docstring at `src/smi_assistant/conversations/store.py:219` ("bounds each count"). `docs/knowledge.md` ("at most N conversations, N drafts and N such answers") is correct. I found no other instance.

**Correction instruction**
- Behaviour (binding: AC10, AC17): both texts say that N limits the conversations, the drafts and the answers without a turn that one call removes, and that `answers` can be larger than N because it also counts the answers of the removed conversations.
- Failing tests to commit first: `tests/test_conversation_docs.py::test_ac10_the_limit_text_names_the_three_bounded_sets` (`docs/development.md` does not contain `bounds each of the three counts`, and its expiry paragraph says that `answers` can be larger than N). Also `tests/test_conversation_retention.py::test_ac10_answers_can_exceed_the_limit` (one expired conversation with two answered turns, `expire(limit=1)` gives `{'conversations': 1, 'drafts': 0, 'answers': 2}`); this one passes now and protects the code from a wrong "fix".
- Scope limits: text and tests only. Do not change `expire` or the counts.

---

## C6 — The retrieval ADR omits the question-word removal: REAL, MINOR

**Own reproduction** (public `KnowledgeAssistant.read` of one answer before and after expiry):
```text
C6 before {'text': '', 'logical_terms': ['after', 'cushion', 'jiyeon', 'rash']}
C6 after {'text': '', 'logical_terms': []}
```
`docs/adr/0024-governed-literal-retrieval.md:35-37` still says "The immutable query scope pins these items: - logical runs". The sentence was true at the base; S15 made it false and did not change the ADR.

**Severity.** S15-G2 and AC10 change this value, and `CLAUDE.md` requires "the corresponding architecture description, ERD or durable ADR in the same change"; the input is real (a normal deletion or expiry). AC17 does not list the ADR, so no acceptance criterion fails by its words. It is doc drift, so MINOR.

Instances: the candidate names one document. I add `docs/data-model.md:2119` ("The immutable `knowledge_query_results.query_scope` JSON") and `:2117` ("in the same immutable scope"). They contradict lines 1618 and 1689 of the same file, which S15 wrote. `docs/knowledge.md:334` and `src/smi_knowledge/queries/AGENTS.md` already have the exception.

**Correction instruction**
- Behaviour (binding: S15-G2, AC10, the docs rule of `CLAUDE.md`): the ADR and the data model state the one exception. The deletion or expiry of a conversation sets `query_scope.text` to `""` and `query_scope.logical_terms` to `[]` for the saved search of its turn answers. The other pins, the members and `scope_digest` stay. Link to `docs/knowledge.md#question-removal`.
- Failing test to commit first: `tests/test_conversation_docs.py::test_e31_each_immutable_scope_statement_names_the_question_word_removal`. Input: the section "Scope and retry" of ADR 0024, and the `query_scope` paragraphs of `docs/data-model.md`. Expected: each text names `remove_question_words` or links to `knowledge.md#question-removal`.
- Scope limits: text only; keep the ADR decision and status. `tools/check_docs.py` must pass. Do not change the removal.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
