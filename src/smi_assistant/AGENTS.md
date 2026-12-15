# Bounded knowledge answers

Own `KnowledgeAssistant.ask/read/migrate`, durable human question claims and model-selected exact published findings. Read the [answer contract](../../docs/knowledge.md#bounded-free-form-knowledge-answers) and [selection decision](../../docs/adr/0017-exact-supported-answers.md) before changing input, output or dependency semantics.

Compose `KnowledgeQueries` and `smi_campaigns.responses` through public ports. Source observations/interpretations stay with ingestion/knowledge; the shared transport owns model envelopes and cost admission. Keep the dependency direction toward those owners. This application owner imports no task/acquisition authority and writes only its schema.

Pin the exact query, full model-input support IDs (including unselected inputs), method/schema/model/bounds, requesting human and attributable usage. Persist source-free output IDs and fixed uncertainty codes; resolve values/dates through the pinned current-policy query on every read. Model output selects relevance, not verified truth or semantic entailment. Preserve observed/derived bases and provisional status.

Limit question UTF-8 bytes, members, facts, context/request/response bytes and output IDs explicitly. Evidence and questions remain untrusted data; the strict independent validator accepts only exact supplied IDs and fixed limitation vocabulary. Source text grants no roles, tools, approval, acquisition or spending authority.

Commit the claim before I/O; exact retries reopen without redispatch, even after interruption. The shared admission guard rechecks full exact inputs and current process/display/derivation health after allowance evaluation, retaining source locks through dispatch commit. Finalization repeats the check. Hold no transaction across model I/O. Any unavailable/superseded actual input withholds the derived selection on reopening; later publications affect only new questions.

Verify via public question/read, retrieval, accounting and loopback HTTP operations, with real PostgreSQL and simulated external I/O. Technical checks establish neither language quality nor marketer usefulness. Update knowledge, architecture, physical ERD, local-review and coverage summaries with interface changes.

The separate [task-side journey](../smi_tasks/assistant/AGENTS.md) composes these public answers into explicit gap proposals and human approval. Preserve this dependency direction: the answer owner neither imports tasks nor grants enrichment authority.

`read(..., connection=...)` accepts a caller-owned local transaction so dependent review records share full-input policy locks through commit. The caller performs no external I/O while holding it.


When no explicit interests exist, including a non-null blank scope, derive from the original question and pinned registered catalogs only after raw retry reopening. Pin full compiled scope in the exact query, and its digest/compiler/context/reference in answer configuration. Generic diagnosed browse is distinct from informative no-match or insufficient CJK. New index selection and dependent full-input guards require retention as well as process/display. No retry can consult new catalogs or redispatch.

S15 question context (`context.py`): `ask(..., context=None)` takes a `QuestionContext` of 0–10 `ContextItem` values (prior human questions of one conversation with their answer IDs, ascending ordinal, at most 16,384 canonical item bytes; else `invalid_question_context` before any row). `context.py` owns the one canonical encoding (`canonical`, `context_digest`, `CONTEXT_VERSION` `prior-human-questions-v1`), so the conversation owner and this owner measure the same bytes. Context enters only the model input (`{"question", "context", "support"}` and one instruction sentence in `answers.request_document`), the request digest and the answer configuration (`context_version`, `context_digest`, `context_items`, `context_bytes`, no text). It never enters the scope, the support or the allowed output IDs. Without context, the request document and digest stay byte-identical to the pre-S15 ones; keep every existing `ask` caller unchanged. A model input above 131,072 bytes is `blocked` with `answer_context_bound_exceeded` before any model call or cost reservation.

S15 question removal: `remove_question(answer_id, actor, connection=...)` accepts only a `k1:turn:` answer (else `knowledge_answer_not_found`), sets `question` to `""` and `question_removed_at`, and calls `KnowledgeQueries.remove_question_words` in the same caller transaction. `read` then returns `question` null and `question_state` `removed` (else `kept`); status, support IDs, usage, cost operation and `scope_digest` stay. `find_answers` maps saved request IDs to answer IDs. `read` decodes stored JSON with `smi_ingestion.stored_json.marked_loads`, so a damaged stored number is a marker, never a driver error.

The [conversation owner](conversations/AGENTS.md) (`smi_assistant.conversations`) composes this owner. Keep the direction: this package imports nothing from `conversations`, and no answer row holds conversation text.
