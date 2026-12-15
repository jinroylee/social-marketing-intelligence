# S15 round 1 accepted findings (reviews/S15-r1/)

Tally: `python3 tools/tally.py reviews/S15-r1` (2 Claude-voter votes and 1 Validator vote for each candidate; C1 to C3 voters were Codex subagents of the review lead, C4 to C6 voters were Claude subagents of the fallback lead). Answerer decision: answers/S15-r1-ans-decisions.md (card in reviews/S15-r1-cards.md). Round 1 sends every accepted finding to the Implementor. Binding lines: reviews/S15-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | BLOCKER | MAJOR | fix |
| C2 | MAJOR | MAJOR | fix |
| C3 | MAJOR | MINOR | fix; decided (b) |
| C4 | MINOR | MINOR | fix |
| C5 | MINOR | MINOR | fix |
| C6 | MINOR | MINOR | fix |

Answerer RULE lines (binding):
- S15-R1-C3: At send time, apply the byte bound with each listed turn counted at its size plus the largest number of bytes that its answer ID can add; at preparation, do not apply the byte bound again and omit only cancelled turns; if the request still exceeds the port limit, the follow-up fails before any model call with a clear reason.

## Validator correction instructions

Every instruction line of C3 is marked `consistent` with the Answerer rule or `superseded` by it. The other candidates have no Answerer decision. The own reproductions of the Validator are in reviews/S15-r1/validator-vote.md.

### C1 — Leaving during an older draft save loses the newer draft: REAL, MAJOR

**CORRECTION INSTRUCTION (C1).**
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

### C2 — Exact send retry bypasses a draft save in flight: REAL, MAJOR

**CORRECTION INSTRUCTION (C2).**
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

### C3 — Preparation reclassifies an included context member: REAL, MINOR

**CORRECTION INSTRUCTION (C3).**
- Behaviour (binding, Answerer rule S15-R1-C3): at send time the byte bound counts each listed turn at its size plus the largest number of bytes that its answer ID can add; at preparation no byte bound is applied again and only cancelled turns are omitted; a request over the port limit fails before any model call with a clear reason. Update AC5, E14 and the contract definitions, `docs/knowledge.md` and the conversations AGENTS.md to this rule. Rows E14, E98 and E99 must keep their meaning with the reserved bytes (state the new total in each). [consistent]
- Behaviour (binding: AC5, S15-Q2, S15-G24): at preparation an `included` member changes only to `cancelled`, and only when its turn has `cancelled_at`. Growth of the item by its answer ID does not omit it. `omitted` members stay omitted. `context_digest` is the digest of the remaining included items with their fixed answer IDs (E111), and the same items go to `ask`. [consistent]
- **Hazard, needs a coordinator decision before the fix.** The port `QuestionContext` refuses more than 16,384 bytes (binding definition). With `max_context_bytes` 16,384 and a full window, a plain "keep every member" change fails after `preparation_started_at` is committed. I ran it with a monkeypatch: `hazard prepare with every member kept: 400 ('invalid_request', None) state preparing second 409`. The turn can then never be answered, which is worse than the present defect. The contract does not say what happens there. Non-binding proposal: call `select_context` with `MAX_CONTEXT_BYTES` (the absolute port bound, already imported in `store.py`) in place of the acceptance bound. A member is then omitted at preparation only when the port would refuse the whole context. Add one sentence for this case to the contract and to `docs/knowledge.md`. [superseded: the Answerer rule S15-R1-C3 reserves the answer-ID bytes at the send-time bound and applies no byte bound at preparation; adapt this item to it]
- Failing test to commit first: `tests/test_conversations.py::test_ac5_preparation_keeps_an_included_member_when_its_answer_id_appears`. Input: `settings(max_context_bytes=49)`, a publication, turn 1 `Aster` and turn 2 `Aster skincare price` both accepted before any CC3; then CC3 of turn 1 and CC3 of turn 2. Expected: the member is `included`, reason null, `answer_id` is the answer of turn 1; `digest` equals `context_digest` of that one item; the model input has `context` with that item. Second case: two members of 1,044 bytes and bound 2,098, both stay `included`. [superseded: the Answerer rule S15-R1-C3 reserves the answer-ID bytes at the send-time bound and applies no byte bound at preparation; adapt this item to it]
- Add a test for the 16,384-byte window that asserts the decided result and that CC3 does not leave the turn without an answer. [superseded: the Answerer rule S15-R1-C3 reserves the answer-ID bytes at the send-time bound and applies no byte bound at preparation; adapt this item to it]
- Scope limits: `_fix_context` and its docstring ("apply the byte bound again"), and the document sentence. Do not change the selection at acceptance or the item-bytes definition: E14 fixes both, with "total equal to the bound" included. E98 and E99 stay green. [superseded: the Answerer rule S15-R1-C3 reserves the answer-ID bytes at the send-time bound and applies no byte bound at preparation; adapt this item to it]

### C4 — Malformed stored times abort K1 reads and context commands: REAL, MINOR (partly pre-existing)

**CORRECTION INSTRUCTION (C4).**
- Layer 1, `KnowledgeAssistant.read` (`src/smi_assistant/store.py:208`). A damaged `recorded_at`, `finished_at` or `question_removed_at` must not raise at the driver. Binding results: CR2, CR3 and CR4 answer 200; the damaged `recorded_at` or `finished_at` is `{state: "unreadable", code: "k1_value_unreadable"}`; CR2 `state` equals CR3 `state` (E37) and is in `TURN_STATES`. A damaged `finished_at` does not change the state (as E26). A non-null damaged `question_removed_at` is a removed question: `question` null, `question_state` `removed`.
- Layer 2, the `cancelled_at` selections in `Conversations.send` (the context window) and in `_fix_context`. Binding: no row change and no model call. Non-binding, but consistent with `prepare` on the damaged turn itself and with the conversations `AGENTS.md`: 409 `conversation_state_unreadable`. The contract names this code only for `head` and the draft `version`.
- Failing tests to commit first: `tests/test_conversation_unreadable.py::test_e108_a_damaged_answer_time_reads_as_unreadable` (three columns × `DAMAGED_TIMES`, through CR2, CR3 and CR4, expected as above) and `::test_e108_a_damaged_member_cancellation_refuses_send_and_prepare` (the code above, snapshot equal before and after, no new model call).
- Scope limits: `smi_assistant.store` must not import from `smi_assistant.conversations` (direction rule), so it cannot use `_guarded`/`_times` from there. For readable values the `read` result must stay byte-identical: `smi_tasks.assistant` and `smi_review.quality` also call it. No schema change and no repair of stored rows.
- Non-binding: the replay lookup in `ask` also uses `SELECT *`; K1 does not reach it with a saved answer, because `prepare` never calls `ask` again.

### C5 — Expiry documentation bounds every count by the limit: REAL, MINOR

**CORRECTION INSTRUCTION (C5).**
- Behaviour (binding: AC10, AC17): both texts say that N limits the conversations, the drafts and the answers without a turn that one call removes, and that `answers` can be larger than N because it also counts the answers of the removed conversations.
- Failing tests to commit first: `tests/test_conversation_docs.py::test_ac10_the_limit_text_names_the_three_bounded_sets` (`docs/development.md` does not contain `bounds each of the three counts`, and its expiry paragraph says that `answers` can be larger than N). Also `tests/test_conversation_retention.py::test_ac10_answers_can_exceed_the_limit` (one expired conversation with two answered turns, `expire(limit=1)` gives `{'conversations': 1, 'drafts': 0, 'answers': 2}`); this one passes now and protects the code from a wrong "fix".
- Scope limits: text and tests only. Do not change `expire` or the counts.

### C6 — The retrieval ADR omits the question-word removal: REAL, MINOR

**CORRECTION INSTRUCTION (C6).**
- Behaviour (binding: S15-G2, AC10, the docs rule of `CLAUDE.md`): the ADR and the data model state the one exception. The deletion or expiry of a conversation sets `query_scope.text` to `""` and `query_scope.logical_terms` to `[]` for the saved search of its turn answers. The other pins, the members and `scope_digest` stay. Link to `docs/knowledge.md#question-removal`.
- Failing test to commit first: `tests/test_conversation_docs.py::test_e31_each_immutable_scope_statement_names_the_question_word_removal`. Input: the section "Scope and retry" of ADR 0024, and the `query_scope` paragraphs of `docs/data-model.md`. Expected: each text names `remove_question_words` or links to `knowledge.md#question-removal`.
- Scope limits: text only; keep the ADR decision and status. `tools/check_docs.py` must pass. Do not change the removal.

