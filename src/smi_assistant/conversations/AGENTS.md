# Saved conversations

Own the S15 conversations of the knowledge assistant: threads, turns, bounded context selection, drafts, turn states, deletion and expiry. Read the [owner contract](../../../docs/knowledge.md#saved-conversations), the [K1 routes](../../../docs/local-review.md#conversations-and-the-k1-screen) and the [physical ERD](../../../docs/data-model.md#saved-conversations) before you change behavior. The binding build contract is `.scratch/pilot-roadmap/contracts/S15-contract.md`.

## Interface

- `Conversations(db, workspace_id, assistant, settings)` in `store.py`: `migrate`, `begin` (the first step of each command), `create`, `send`, `prepare`, `cancel`, `save_draft`, `delete`, `expire`, `list`, `read`, `turn` and `answer`. `assistant` is the `KnowledgeAssistant` of the same workspace (else `ValueError`). `settings` is a `ConversationSettings` or None.
- `model.py` holds the pure rules, with no I/O: `ConversationSettings` and its bounds, `BLANK_CODE_POINTS`, the text checks, `TURN_STATES` and `turn_state`, and `select_context`. The store and `smi_review.conversation_reads` use these functions, so each rule exists one time.
- `codes.py` spells each owner code one time. `smi_review.conversation_reads.K1_REASONS` lists the 22 public ones in contract order. `invalid_expiry_limit` and `k1_value_unreadable` are not public reasons.
- `schema.sql` installs `assistant_conversations`, `conversation_turns`, `turn_context_members` and `conversation_drafts`. `migrate` runs `KnowledgeAssistant.migrate` first.

## Dependencies

This package depends on `smi_assistant` (`KnowledgeAssistant.ask`, `read`, `remove_question`, `find_answers`, and `smi_assistant.context`) and on `smi_ingestion` (database, actor context, `EvidenceError`). It imports no `smi_tasks`, `smi_review` or `smi_campaigns` module. The review application composes it; the operator command `expire-conversations` calls `expire`.

## Invariants

- No conversation table holds a source value, a finding, a model output or a copy of an answer field. The answer of a turn is the `knowledge_answers` row with `request_id = 'k1:turn:<turn_id>'`; find it with `find_answers`, never store it.
- Storage off (`settings` None or `enabled` false): every operation except `answer` and `expire` raises `conversation_persistence_disabled`. Then authority: the actor workspace and a human actor (`human_action_required`). Another actor's row is `conversation_not_found` or `conversation_turn_not_found`.
- Each command starts with `begin(actor)`: storage, authority, then `expire()` in its own transactions. The K1 routes call `begin` before they parse the body (`reply.command(..., first=...)`). A later refusal, also a parse refusal, does not undo that expiry. A refused command writes no conversation, turn, member or draft row.
- Lock order: the request lock `k1-request:<workspace>:<command>:<request_id>`, then the conversation lock `k1-conversation:<workspace>:<conversation_id>`. Check the saved request before the current state, so an exact replay is `duplicate` and a changed body is `conversation_request_conflict`.
- `send` commits the turn before any answer preparation and calls no model. `prepare` commits `preparation_started_at` and the fixed context, then calls `ask` one time with no open transaction. A turn gets at most one model call; no command reissues it.
- Context selection examines the newest `max_context_turns` prior turns, newest first. The send-time byte bound counts each turn at its item bytes plus `ANSWER_ID_RESERVE` (34) when it has no answer yet (`Candidate.counted_bytes`, rule S15-R1-C3). `omitted` (`context_byte_limit`) and `cancelled` members are never replaced by an older turn. Each turn stores the bounds of its acceptance; later settings do not change it.
- At preparation `_fix_context` applies no byte bound: an included member changes only to `cancelled`, and its answer ID and item bytes are fixed. A stored context above the 16,384-byte port is damaged state (`conversation_state_unreadable`, no write, no model call).
- `turn_state` is the one state rule. Compare times with database `now()`. The interruption bound is 120 seconds.
- Effective expiry is the earlier of the stored date and the last activity (or draft save) plus the current retention. Reads withhold expired human text but never remove rows; only commands and `expire` remove them.
- Deletion and expiry remove the title, the inputs, the members, the draft, the answer question and its query words in one transaction for each conversation. Answers, costs, journeys and tasks stay.
- Readers check integer ranges and stored times: a damaged value reads as unreadable, and a damaged `head` or draft `version` makes each command `conversation_state_unreadable` with no row change. An effective expiry is unreadable when one of its stored terms is damaged (`_guarded` with its terms), also when the result is readable. `prepare` refuses a damaged acceptance bound, member ordinal or member `cancelled_at` with `conversation_state_unreadable` before any write, and `send` refuses a damaged `cancelled_at` or ordinal of a prior turn in the context window in the same way. A damaged answer time (`DAMAGED` from `KnowledgeAssistant.read`) reads as unreadable in CR3 and CR4.

## Local rules

- Keep the Python `BLANK_CODE_POINTS` equal to the list in `src/smi_review/static/client/composer.mjs`. A test compares them.
- A new owner code goes in `codes.py`, in `K1_REASONS` and in `CONVERSATION_REASON_TEXT` of `catalogs.mjs` together.
- A schema change updates `docs/data-model.md` (ERD and the "Conversations — 4 tables" dictionary section) in the same change.
- Verify through the public operations and loopback HTTP with real PostgreSQL and the fixture model. Use SQL only to tamper stored values or move stored dates.

## Antipatterns

- A copy of a finding, a model output, the answer status or the context text in a conversation row.
- A model call inside a transaction, or a second `ask` for a turn whose preparation started.
- Context text that changes the scope, the support, the allowed output IDs or an authority.
- A read that removes rows, or a process clock in a state or expiry comparison.
- A second copy of the turn state rule or the blank list in another Python module.
- A command that creates or changes a proposal, an approval, a task or an acquisition.
