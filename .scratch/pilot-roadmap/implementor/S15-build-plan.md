# S15 build plan and wire notes (Implementor working file)

Contract: `.scratch/pilot-roadmap/contracts/S15-contract.md` (binding). This file adds only the details the contract leaves to the build.

## Work split

- Implementor (main): server. `smi_assistant` context port, `remove_question`, `question_state`; `smi_assistant/conversations/`;
  `KnowledgeQueries.remove_question_words`; `smi_review/conversation_reads.py`; `ReviewApp` wiring; `[conversations]` settings;
  `expire-conversations`; migrate order; retirement of the old form and answer page; `views.conversation_shell`; `http.py` assets;
  `navigation.json`; Python tests; docs; existing-test edits of the Risk flags.
- Client agent (background, no DB, no commits): `composer.mjs`, `conversations.mjs`, `catalogs.mjs` (`conversation.*`,
  `CONVERSATION_DISPLAY`, `CONVERSATION_REASON_TEXT`, answer reason, missing information), `workspace.mjs` kind
  `conversation_turn`, `entry.mjs` mount, `api.mjs` `keepalive`, `tests/client/conversations.test.mjs`,
  `tests/client/composer.test.mjs`, `tests/client/dom.mjs` additions (new features only).

## Shell mount contract (server `views.conversation_shell`)

```
<section data-conversations data-conversations-view="VIEW" [data-conversation-id="ID"] [data-answer-id="ID"]
         [data-include-synthetic="true"] aria-live="polite"></section>
<section data-workspace-detail aria-live="polite"></section>
```

- VIEW `questions`: `GET /knowledge/questions` (rail + new conversation).
- VIEW `conversation`: `GET /knowledge/conversations/{id}`: `data-conversation-id` (raw path segment).
- VIEW `answer`: `GET /knowledge/answers/{id}`: `data-answer-id`; `data-include-synthetic="true"` when the page query has
  `include_synthetic=yes` (then CR4 `?synthetic=true`).
- A malformed ID or unknown view: not-found text, no request.
- Storage off is not an attribute: CR1/CR2 errors with reason `conversation_persistence_disabled` show the catalog text
  `conversation.storageOff` (asking needs conversation storage). CR4 works.

## Wire (all under /api/v1; `data` keys exactly as the contract definitions)

- CR1 `GET /conversations?limit&cursor` → `{conversations:[{conversation_id,title,first_input,include_synthetic,head,created_at,
  last_activity_at,expires_at,draft_state}], next_cursor}`.
- CR2 `GET /conversations/{id}?limit&before` → `{conversation_id,state,title,include_synthetic,head,created_at,last_activity_at,
  expires_at,draft:{state,version,text,saved_at,expires_at}|null,turns:[{turn_id,ordinal,input,parent_turn_id,accepted_at,
  preparation_started_at,state,answer_id,context_included,context_omitted,context_cancelled,older_omitted_count}],turn_count,
  next_cursor}`. `next_cursor` is a decimal string (an ordinal) or null; the next page is `?before=<next_cursor>`.
- CR3 `GET /conversation-turns/{turn_id}` → `{turn_id,conversation_id,ordinal,input,state,accepted_at,preparation_started_at,
  cancelled_at,context:{members:[{position,turn_id,ordinal,disposition,reason,item_bytes,answer_id,input}],older_omitted_count,
  digest,max_turns,max_bytes},answer:ANSWER|null}`.
- CR4 `GET /answers/{answer_id}?synthetic` → `ANSWER + {question,question_state,include_synthetic,turn:{conversation_id,turn_id}|null}`.
- ANSWER = `{answer_id,status,reason,usable,limitation,limits,findings,finding_count,findings_truncated,withheld_reason,
  missing_information,query_result_id,scope_digest,scope_compiler,input_support_ids,input_support_count,input_support_truncated,
  selected_support_ids,method_version,schema_version,model,model_version,context_digest,operation_id,recorded_at,finished_at,
  answer_basis,requested_by}`; `requested_by` is `{actor_id, kind}`; a finding is
  `{support_id,kind,value,observation_id,publication_id,captured_at,source_as_of,freshness}` (as AR5 `FINDING_KEYS`).
- Content state: CR3/CR4 are `governed` only when `findings` is not empty; else `source_free`.
- Commands: body `{request_id, payload[, expected_head]}`; receipt `{status,conversation_id,turn_id,answer_id,head,draft_version,state}`.
  CC1 `POST /conversations` payload `{title?, include_synthetic?}`; CC2 `POST /conversations/{id}/turns` `expected_head` +
  `{input, draft_version}`; CC3 `POST /conversation-turns/{turn_id}/answer` `{}`; CC4 `.../cancellation` `{}`;
  CC5 `POST /conversations/{id}/draft` `expected_head` (draft version) + `{text}`; CC6 `POST /conversations/{id}/deletion`
  `{confirmed: true}`.
- The client transport `command()` sends `target`; K1 bodies have no `target` key (the router accepts it, the K1 parsers refuse
  any key other than `request_id`, `payload`, `expected_head`): the client passes `target: undefined` so JSON drops it.

## Server decisions

- Stored JSON of answers is decoded with `smi_ingestion.stored_json.marked_loads` (moved from `smi_tasks.proposals.loads`):
  a refused number or nesting is `DAMAGED`; K1 projects it as the unreadable value.
- Stored times read through a range guard (0002-01-01 to 9999-12-30, as `smi_tasks.proposals.readable_time`); outside → unreadable.
- Command state guard: `head` in 0..500 and draft `version` in 0..2,147,483,646 (a save must increment), else
  `conversation_state_unreadable`.
- Expire uses a retention actor `ActorContext(ws, 'conversation-retention', 'automation')` for `remove_question`.
- `expire-conversations` subparser has `allow_abbrev=False` (E28 `--lim`).
