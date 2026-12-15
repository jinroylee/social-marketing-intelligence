# S15 plan notes (Implementor)

Goal: write the S15 contract for saved conversations with question-scoped extractive turns. The base is `1aaa377` (S14, S10, S07 and S02 are installed). The contract is `contracts/S15-contract.md`. These notes give my reasoning, the design options and the owner questions. They are not for the review side.

The spec execution mode is "wayfinder". The four named decisions are charted as questions:

| Spec decision | Questions |
| --- | --- |
| Context selection and omission | S15-Q1, S15-Q2 |
| Retention, deletion and expiry | S15-Q3, S15-Q4, S15-Q5, S15-Q6 |
| Thread-head concurrency and exact retry | S15-Q7 (plus AC4, AC6 and rows E46–E52) |
| Composer and draft reducer | AC14 (no owner question; see design point 8) |

## Lessons applied

- **IMPLEM-014 and catalog C4.7.** Before the plan gate I ran `git grep` on `tests/` for each item that S15 changes:
  - the table count;
  - the API route set;
  - the `compose_governed` caller count;
  - the retired routes `/knowledge/questions` and `/knowledge/answers`;
  - the docs row `| S15 conversations |`;
  - the `KnowledgeAssistant` signature and request document;
  - the configuration digest;
  - the import-linter contract count;
  - the runtime maintenance call sites.

  Each hit is one Risk flags line. S15-Q10 asks for all of them in one question. I read each cited range in the file and corrected the line numbers (for example the route set is at lines 410–411, not 406–407 as in the S14 contract).
- **IMPLEM-011 and catalog C5.6.** The screen has one display schema, `CONVERSATION_DISPLAY`, and one total display function from the start (AC13, E38).
- **IMPLEM-020 and catalog C2.10.** Every K1 read registers through the S12 reply budget. E20 sizes the worst page in U+0001 text. I set the CR2 page limit to 20 so that 20 inputs of 4,000 × U+0001 (24,000 bytes each) fit with the draft and title.
- **IMPLEM-015 and catalog C3.7 and C3.11.**
  - E26 tampers the stored answer configuration and usage that CR3 and CR4 decode.
  - E23 puts each client-chosen number (head, draft version, cursor) one above its bound, at 4,300 digits and negative.
- **IMPLEM-019 and catalog C6.9.** The send and draft commands check in the order authority, existence, saved request, then current state. E46 and E47 change each body field, also while a later refusal is true.
- **IMPLEM-010 and catalog C6.10.** Each check that a write depends on is in the owner lock:
  - the head for send;
  - the draft version for save;
  - `preparation_started_at` for cancel.

  Rows E48–E52 use barriers.
- **IMPLEM-001.** `KnowledgeAssistant.ask` is a shared owner. E40 lists each existing caller and keeps its request document and digest byte-identical when no context is given.
- **IMPLEM-016.** An answer with context is a second version of the request document. The rule "no context means the old document and digest" is per version (AC5, E40).
- **IMPLEM-021.** I reuse the existing rules and add no copy:
  - the S07 scope derivation (`ask` derives it; the turn passes no scope);
  - `usable` from `KnowledgeAssistant.read`;
  - the reason fallback rule of A1;
  - the S14 display maps for answer status, limits and journeys.
- **IMPLEM-022 and catalog C8.** E59–E61 require the real producers for fixtures and real owner output for client stubs. The expected scope comes from an independent producer, a standalone `ask` without context.
- **IMPLEM-023.** One function, `turn_state`, serves CR2 and CR3 (E37).
- **IMPLEM-017.** The freshness behaviour has one row for each view: the inline log (E66) and the inspector (E66, E77).
- **IMPLEM-007.** The new CLI command runs once for real (E32, E58).

## Design reasoning

1. **Owner placement.** The spec names `smi_assistant.conversations`. The answer owner imports no task code (import-linter I3). A subpackage of `smi_assistant` keeps that contract without a new rule. The research status disclosure needs A1/T1 data, which the task side owns. So the client reads AR3 (`GET /answers/{answer_id}/enrichments`) per turn, and the conversation owner never imports `smi_tasks`. This also makes the "conditional check once S14 exists" unconditional, because S14 is installed.
2. **Turn and answer link without a write after I/O.** The turn row stores the answer request identity `k1:turn:<turn_id>`, not the answer ID. The answer is found by `(workspace_id, request_id)`. Thus no turn update follows the model call, and a deletion during preparation cannot race a late turn write.
3. **Send and prepare are two commands (S15-Q7).** The spec says: "send commits accepted user turn before answer preparation and returns its receipt" and "Cancel stops local answer preparation where safe". One synchronous command cannot return a receipt before the preparation, and cannot cancel. With two commands:
   - CC2 accepts the turn and returns at once.
   - CC3 prepares through `ask`, with its claim-before-I/O rule.
   - CC4 cancels only before the preparation starts. That is the "safe" point: no model call and no cost reservation exist yet.
   - The client sends CC3 immediately after an accepted CC2. After a reload, an `accepted` turn offers "Prepare answer" (exact local resume) and "Cancel".
4. **Exact retry.** CC2 replays by its saved request. CC3 is idempotent by turn, because the answer request identity is fixed by the turn and `ask` reopens a claim without a second call (`execute_request` also pauses a second admission of the same operation). So "retry the winner without a second model call" (S15-A02) needs no new cost rule.
5. **Interrupted state.** `knowledge_answers` has no lease. I use a fixed bound of 120 s of database time after `recorded_at`. The largest admitted model `timeout_seconds` is 30 (`ResponsesRoute.document`), so 120 s is four times the largest wait. The rule reads no stored JSON, so a damaged configuration cannot change the state. A process clock difference cannot change it either, because the comparison uses `now()` (C6.8, E45).
6. **Context content (S15-Q1).** The spec says that context "carries bounded prior human questions and answer IDs". It also says that context "cannot silently broaden retrieval scope or convert prior statements into source evidence". So the model input gets the prior questions as labelled human statements and the prior answer IDs, but no prior finding value.
   - The allowed output IDs stay the support of the turn's own query.
   - A prior input withdrawal then has no effect on a later turn, because no value of it entered the later model call.
   - The ADR 0017 dependency rule stays exact: the turn depends only on its own full inputs.
7. **Context selection (S15-Q2).** I propose an automatic, recorded rule:
   - the newest `max_context_turns` prior turns are examined;
   - a cancelled turn is omitted;
   - a turn that would exceed the byte bound is omitted, and the examination continues with the next older turn;
   - older turns are counted, not listed, so `turn_context_members` stays bounded (at most 10 rows per turn, no O(n²) growth).

   The human can inspect included and omitted members in CR3 (S15-A03). A human-chosen context needs a composer control and another payload field. I recommend it as a later option.
8. **Composer reducer.** The spec makes this spec the owner. I keep it a pure module (`composer.mjs`) with effects, so Node tests drive it without a DOM:
   - IME rules: Enter does not send while `isComposing` is true, while `keyCode` is 229 (Safari fires one keydown after `compositionend`), or while the reducer's own composition flag is open.
   - Draft save: 1,000 ms after the last input, plus one save on leave. This is a reducer constant, not an owner question.
   - The client AGENTS.md forbids browser storage, so drafts are server-side only (CC5), with their own version (spec: "Draft uses separate version, not thread-head mutation").
   - The stub DOM has no `value` and no keyboard or composition events. The binding test needs that in `tests/client/dom.mjs` (an existing helper, S15-Q10).
9. **Send clears the draft only on a version match.** Two tabs share one server draft. When a send carries the draft version that it read, the send clears the draft in the same transaction. A draft that another tab saved after it is kept. The loser of a head race changes nothing, keeps its composer text and saves it as a draft (S15-A02: "the other preserves its draft").
10. **Retention and the answer question (S15-Q4).** `knowledge_answers.question` holds the human question of each turn answer. If deletion leaves it there, "Delete conversation" does not delete the user prose, and PROP-27 asks deletion to propagate. The smallest owner change is `KnowledgeAssistant.remove_question`:
    - It accepts only `k1:turn:` answers and adds one nullable column.
    - The answer status, support IDs, usage, cost operation and S14 journeys stay, so the FKs from `assistant_enrichment_requests` and cost operations stay valid.
    - The answer `request_digest` stays. It is a sha256 that includes the question; a short question can be guessed from it. I record this as a known limit, not a fix: removing the digest breaks exact replay.
11. **Expiry mechanism (S15-Q5).** Reads must not write (C6.2), so a read withholds an expired row by database time, and removal happens in commands, in `Conversations.expire` and in a CLI command.
    - A runtime maintenance stage is the complete answer for a user who never returns. But it needs a new `CALL_RULES` site, a new count column in `runtime_maintenance_runs` (DDL), and edits of `tests/test_runtime_tick.py` (`CALL_SITES`, `OWNERS`) and `tests/test_runtime_maintenance.py` (count keys).
    - I recommend that as a later ticket, unless the owner wants it now.
12. **No invented retention duration.** `retention_days` and `draft_retention_days` are required keys with no default. An absent section disables persistence, and every K1 route says so with `conversation_persistence_disabled`. The section enters the configuration digest only when present, so the golden digest test (`tests/test_source_capabilities_api.py:229`) stays.
13. **Legacy answers.** Answers saved before S15 stay standalone. CR4 shows them at the kept address `/knowledge/answers/{id}`, with `turn` null. No conversation is created for them (spec: "without fabricated conversation history"). AR4 `answer_href` and `later_question_href` keep their values, so the S14 link tests do not change.
14. **Retired-page parity.** E53 and E54 list each item of the two retired pages. The literal `text` support filter of the old form is dropped: the spec says that each turn pins the scope derived from its question. The `include_synthetic` checkbox becomes a conversation choice (S15-Q9). The S14 parity item S14-PC-F3 (a dropped synthetic suffix) shows the risk. CR4 takes `synthetic=true` and the shell maps the old `?include_synthetic=yes`.
15. **Size.** The contract has 17 ACs and 77 rows. The spec is L. The lane is full: there is DDL, a public API change and protected `AGENTS.md` edits.

## Options I did not choose

- **One synchronous send command** (CC2 runs `ask` before it returns). It is simpler, but it cannot return the accepted receipt before preparation, and it cannot cancel (S15-Q7 option b).
- **A background preparation worker in the review server.** It adds a thread lifecycle and a restart rule to the review server for one call (S15-Q7 option c).
- **Drafts in browser storage.** The client rules forbid it, and a draft would not survive a restart on another browser profile (S15-A01).
- **Hard delete of the conversation row.** A replay of the create request after deletion would then create a new conversation. A tombstone without prose keeps exact replay (`duplicate`) and the `conversation_deleted` reason.
- **A conversation tool in `AgentTools`.** It is out of the spec scope, and it adds an agent authority surface.

## Questions for the product owner

**S15-Q1 — What prior context enters the model input?**
- (a) Prior human questions, as labelled human statements, and their answer IDs. No prior finding value. The allowed output stays the turn's own support. **Recommended.** It meets "context cannot convert prior statements into source evidence". A prior withdrawal does not touch a later turn.
- (b) (a) plus the values of the prior selected findings. The model sees more, but each later turn then depends on all earlier inputs, and one withdrawal withholds every later turn.
- (c) No context in the model input; only the record of prior turns. This is the simplest, but follow-ups like "what about Japan?" lose their meaning.

**S15-Q2 — Who selects the context?**
- (a) An automatic rule: the newest `max_context_turns` prior turns; cancelled turns omitted; byte bound applied newest first; each examined turn recorded with its disposition and reason; older turns counted. **Recommended.**
- (b) The human selects prior turns in the composer; the server records the selection.
- (c) (a) as the default, with an optional human override.

**S15-Q3 — From when does retention count?**
- (a) A conversation expires `retention_days` after its last activity (create, send, prepare, draft save). A draft expires `draft_retention_days` after its last save. **Recommended.** An active thread stays, an unused one goes.
- (b) From creation. This is stricter, but an active thread can expire during use.
- (c) Each turn expires on its own. Old turns then disappear from inside a thread, and context and parent references break.

**S15-Q4 — What does deletion or expiry remove?**
- (a) Remove all prose of the conversation (title, turn inputs, context rows, draft). Keep a tombstone row without prose for exact replay. Remove the question of each turn answer through a new `KnowledgeAssistant.remove_question` (one new nullable column). Keep the answer status, support IDs, cost and journeys. **Recommended.**
- (b) As (a), but keep the answer question. This changes the answer owner less, but the deleted prose survives in `knowledge_answers.question`.
- (c) Delete the answer rows too. Not recommended: S14 journeys and cost operations reference them.

**S15-Q5 — How does expiry run?**
- (a) Reads withhold expired rows by database time. Each K1 command, `Conversations.expire` and `smi-ingest expire-conversations` remove them. **Recommended for S15.** It needs no runtime DDL. Limit: prose of a user who never returns stays until the next command or CLI run.
- (b) (a) plus a runtime maintenance stage. It is complete without an operator, but it needs a runtime DDL column, a `CALL_RULES` site and edits of two runtime test files.
- (c) Removal on read. It is simple, but reads then write (catalog C6.2).

**S15-Q6 — Configuration shape.**
- (a) `[conversations]` with `enabled`, `retention_days` (1–3,650), `draft_retention_days` (1 to `retention_days`), `max_context_turns` (0–10) and `max_context_bytes` (0–16,384). Every key is required when the section is present. There is no default. An absent section disables persistence. **Recommended.**
- (b) As (a), with retention in hours (finer for a short pilot).
- (c) As (a), with defaults for the two context bounds (only retention required).

Please confirm also the hard caps: 500 turns per conversation, 120 code points per title, 4,000 UTF-8 bytes per input and draft (the existing question bound).

**S15-Q7 — Send, prepare and cancel.**
- (a) Two steps: CC2 accepts the turn and returns its receipt; CC3 prepares the answer (exactly once); CC4 cancels before preparation starts. After preparation starts, cancel only stops the client's wait. **Recommended.** This matches the spec text on the receipt and on safe cancel.
- (b) One synchronous send that prepares before it returns; cancel stops only the client's wait.
- (c) A background worker in the review server that prepares accepted turns.

**S15-Q8 — Which legacy routes retire?**
- (a) `POST /knowledge/questions` gives 404. `GET /knowledge/questions` and `GET /knowledge/answers/{id}` serve the new client shell (rail and standalone answer). `answer_views.py` and `enrichment_views.answer_actions` are removed after the parity tests. **Recommended.** The S14 links stay valid.
- (b) Retire only the question form, and keep the English answer page until a later spec.

**S15-Q9 — Synthetic evidence in conversations.**
- (a) CC1 takes `include_synthetic` once per conversation. Each turn uses it. CR3 reads with it. **Recommended:** parity with the retired form checkbox, and the local review fixtures are synthetic.
- (b) Conversations never include synthetic evidence.

**S15-Q10 — Existing-test edits (all Risk flags lines in one decision).** The proposed rule is the S14-Q5 rule: only the route calls, the text source and the stated counts change, the owner assertions stay, and there is one parity test for each retired page. The lines are:
- the table count (`tests/test_graph_pages.py` 1265 and 1833: 93 → 97);
- the route set (`tests/test_decisions_commands.py` 410–411);
- the governed caller count (`tests/test_task_reads_http.py` 485–487);
- the retired form and page uses in `tests/test_assistant.py`, `tests/test_assistant_enrichment.py`, `tests/test_operator_commands.py`, `tests/test_pilot_configuration.py`, `tests/test_pilot_retrieval.py`, `tests/test_review.py`, `tests/test_decisions_retirement.py` and `tests/client/http-integration.mjs`;
- the docs row (`tests/test_decisions_docs.py:145`);
- the stub DOM helper `tests/client/dom.mjs` (add `value`, keyboard and composition events; no existing behaviour changes).

Options:
- (a) Approve all lines under this rule. **Recommended.**
- (b) Approve the count and route lines now, and decide the retired-page lines at implementation.

**S15-Q11 — Thread titles.**
- (a) An optional human title at creation (1–120 code points, or null). The rail shows the first turn input when the title is null. No rename in S15. **Recommended.**
- (b) Add a rename command with its own request identity.
- (c) No title; the rail shows the first input only.

## Gap merge

Inputs: `reviews/S15-constraints.md` (in the tree through the merge of `coord/pilot-roadmap`; it is byte-identical to the control checkout), `reviews/S15-contract-gaps.md`, and the DECISION and RULE lines of `answers/S15-ans-gate-decisions.md` and `answers/S15-g1-ans-decisions.md`. Base: `21f7093`. Lessons applied: IMPLEM-010 (each body and state refusal happens before any row change: E103, E108), IMPLEM-011 (G33 applies to every code leaf, not only the cited ones), IMPLEM-014 (AC17 and E31 list each docs and AGENTS.md sentence that G2 and G1 contradict), IMPLEM-015 (literal rows for each untrusted boundary: argv E28, configuration E15, stored JSONB E26 and E108, HTTP E103), IMPLEM-019 (sibling clauses: G2 applies to expiry as to deletion; G4 to CR3, CC3 and CC4), IMPLEM-020 (row E80 has more rows than the old default limit 100; E20 grows each field to its bound), IMPLEM-021 (`turn_state` reads `usable` from `KnowledgeAssistant.read`; one `BLANK_CODE_POINTS` list compared across server and client), IMPLEM-022 (E111 states a literal digest), IMPLEM-023 (CR2 and CR3 share `turn_state`: E37).

### Status and decided questions

- The open markers [S15-Q1] to [S15-Q11] are removed. The Status line names the merged decisions and the constraints file. The S15-Q10 rule text stays in Risk flags as "Rule of S15-Q10 (decided)".

### Decided gaps (constraint line applied)

- G1: AC2 and E16: storage off closes every K1 route except CR4. AC13 and E78: the question page shows that asking needs storage. AC17: user guide. Risk flags: the tests at `tests/test_operator_commands.py` 415–420 and `tests/test_pilot_configuration.py` 166–171 add a `[conversations]` section.
- G2: AC10: `remove_question` also calls the new `KnowledgeQueries.remove_question_words`, which blanks `query_scope.text` and `logical_terms` of `answer:` results only and adds no key (graph continuations rebuild `QueryScope` from the saved scope; `tests/test_graph_pages.py` 1580–1592 refuse an unknown key). Row E79. AC17 and E31: `docs/knowledge.md:334` and `src/smi_knowledge/queries/AGENTS.md:3` say "immutable". Interfaces and Risk flags updated (protected AGENTS.md, the query result write).
- G4: definitions and AC4, AC6, AC10: deletion removes turn and member rows; a send replay after deletion is `conversation_deleted` with no turn, model call or charge; an old turn ID is `conversation_turn_not_found`. The prepare refusals `conversation_deleted` and `conversation_expired` are gone (no turn row remains). Row E81; E51 and E73 updated.
- G6: AC8 and E76: CR4 of another actor's `k1:turn:` answer is `knowledge_answer_not_found`; legacy answers stay visible (E55).
- G8: definitions (`withheld_reason`, `answer_source_withdrawn`, governed answer) and AC8, AC12: CR3 is never withheld as a whole. E64 rewritten. This also fixes untestable criterion 2.
- G12: turn state definitions (no answer row with `preparation_started_at`); AC6: a second prepare is `duplicate` or `conversation_turn_preparing`. Rows E87; E37, E43 and E49 updated.
- G13: AC13: automatic prepare after an accepted send, CR2 every 3,000 ms while a turn is non-final, buttons only for `accepted`. Row E88.
- G16: AC14: lock from send to receipt or error. Row E91.
- G18: AC14: `draftConflict` stops saves; events `conflictKeepMine` and `conflictLoadSaved`. Row E93. This also fixes untestable criterion 5.
- G20: AC13 and AC14: immediate save on `pagehide`, `visibilitychange` hidden and a leaving link click, with `keepalive`; caret and scroll only in memory; no browser storage. Rows E95; E62 rewritten. Interfaces: `api.mjs` request option `keepalive`, `entry.mjs`. This also fixes untestable criterion 4.
- G23: draft state definition and AC9. Row E72 rewritten.
- G24: member disposition `cancelled` (3 dispositions); AC5: reclassification at preparation in the conversation lock, no replacement; `context_digest` at preparation over the items sent. Rows E98; E14 updated.
- G26: AC5: `blocked` with `answer_context_bound_exceeded` or `model_request_bound_exceeded` before any model call; AC13 text; AC17 docs. Row E100.
- G28: definitions (effective expiry) and AC10. Row E102; E74 updated.
- G32: AC12 and AC13: CR2 opens through freshness (key `conversation:<id>`); the screen clears a deleted thread at a read, a command or a periodic read, with no other polling. Row E106.

### Other gaps (gap table output made binding)

- G3: AC10: `expire()` has no default limit; each command expires all rows; CLI `--limit` optional, 1–10,000. Rows E80; E28 updated.
- G5: AC8 and AC10: CR3 and CR4 hide the human text of an expired, not yet removed conversation; CR1 refuses its cursor. Row E82.
- G7: AC8: CR3 answers 200 for each turn state; source-free outside governed answers. Row E83.
- G9: AC12: `display_valid_until` covers all actual inputs. Row E84.
- G10: AC12: CR4 opens through freshness (key `answer:<id>`); the log label changes on revalidation. Row E85.
- G11: AC13: AR3 and CR4 with `synthetic=true` for a synthetic conversation; `?include_synthetic=yes` kept. Row E86.
- G14: AC14: `sendFailed` keeps the same command for the same text. Row E89.
- G15: AC14: the send cancels a scheduled save and waits for an in-flight save. Row E90.
- G17: AC14: head conflict reads CR2 and uses the new head. Row E92.
- G19: AC14: no save of unchanged text. Row E94.
- G21: AC14: `conversation.composer.tooLong`, no send, no save. Row E96.
- G22: definition `BLANK_CODE_POINTS`, shared by server and client. Rows E97; E07 updated.
- G25: AC5 continues past an omitted turn. Rows E99; E14 updated.
- G27: turn columns `context_max_turns` and `context_max_bytes`; CR3 shows them. Row E101.
- G29: definition "K1 body errors" and the new reason `invalid_conversation_request`. Row E103; E22 and E23 updated.
- G30: request locks before the conversation lock; draft and deletion request uniqueness per workspace. Row E104; E47 updated.
- G31: AC10: a new deletion on a removed conversation is `conversation_deleted` or `conversation_expired`. Row E105.
- G33: AC13 and display codes: `answer.reason` and `missing_information` are code leaves. Row E107; E35 and E38 updated.
- G34: definition of the K1 unreadable value for the new tables and the new reason `conversation_state_unreadable` (409, `operator-reconciliation`). Row E108; E59 updated.

### Untestable acceptance criteria

1. Context digest and item bytes: definitions "Canonical encoding", "Item bytes", "`context_digest`". Row E111 (literal digest).
2. Withdrawn turn read: fixed by G8 (E64).
3. Expire counts: AC10 states each count and the limit range. Rows E19 and E80.
4. Navigation draft save: fixed by G20 (E62, E95).
5. Draft conflict: fixed by G18 (E93).
6. Repeat prepare and cancel receipts: AC6 `duplicate`. Row E110.
7. Refusal versus expiry: E42 runs with no expired row; new row E109 proves that the expiry of a refused command stays.
8. Deletion during preparation: fixed by G4 (AC6, E51).
9. Non-owner exception in `ask`: AC6 (503 `unavailable`, retry `unknown-external-response`, reason null; the turn keeps `preparation_started_at`). Row E43.

### Counts

- 17 acceptance criteria (unchanged). Edge-case rows E01–E111 (111 rows; 34 new: E78–E111). C7.2–C7.6 not applicable (unchanged).
- `K1_REASONS` 20 → 22 (`invalid_conversation_request`, `conversation_state_unreadable`). Member dispositions 2 → 3 (`cancelled`); the reason `turn_cancelled` is removed. New code `answer_source_withdrawn` (`withheld_reason`). Operator commands 7 → 8 (`docs/architecture.md:46`, `src/smi_review/configuration/operator.py:76`).

### Code re-check at `21f7093`

- `git grep` confirmed every Risk flags line again. New lines: the G1 configuration change of two tests; `tests/test_graph_pages.py` 899–914, 1538–1551 and 1587 (graph `query_scope` tamper; not reached because `remove_question_words` accepts only `answer:` results); `tests/client/api.test.mjs` (each fetch option is asserted one by one, line 37; `keepalive` off by default does not change them).
- No other test reads the retired answer page: `tests/test_assistant_enrichment.py` lines 76 and 255 use the S14 address `/knowledge/answers/{id}/enrichment/new` and the AR3 route, which stay (AC15 states it). `tests/test_alert_investigations.py` 115–119 reads an alert page, not an answer page.
- The CR4 visibility rule (G6) reaches no existing test: CR4 is a new route, and `KnowledgeAssistant.read` keeps its rule.
- The prepare refusals of the plan contract (`conversation_deleted`, `conversation_expired`) are removed because a removed turn has no row (G4).
