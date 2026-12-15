# S15 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S15: "Save conventional chat threads with question-scoped extractive turns". A marketer returns to saved conversations, sends follow-up questions and keeps each thread's draft and exact evidence. Answers are labelled extractive selections from governed evidence. Each turn pins the retrieval scope that comes from its own question.

Requirement text:
- A turn carries bounded prior human questions and answer IDs as context references, with explicit context selection and omission. Prior human prose stays a human claim.
- Context cannot silently broaden retrieval scope or convert prior statements into source evidence. A lost full input withholds its dependent answer.
- "send commits accepted user turn before answer preparation and returns its receipt". An expected thread head rejects concurrent sends and keeps the draft. A retried exact send reopens the same turn, answer and possible charge.
- An interrupted preparation keeps an explicit unknown state without a second model call. Cancel stops local answer preparation where safe.
- Retention of user prose and drafts is finite and configured. There is an explicit "Delete conversation" and expiry behavior before persistence is enabled. Do not invent a retention duration.
- Legacy answers stay standalone, without invented conversation history. Old English-only form pages that the new screen replaces are retired after parity tests pass.

## S15-Q1 — What prior context goes into the model input
(a) Prior human questions, labelled as human statements, and their answer IDs. No prior finding value. The allowed output stays the turn's own support.
(b) (a) plus the values of prior selected findings. Each later turn then depends on all earlier inputs, and one withdrawal hides every later turn.
(c) No context in the model input, only a record of prior turns. A follow-up such as "what about Japan?" loses its meaning.
Proposal: (a).

## S15-Q2 — Who selects the context
(a) An automatic recorded rule: the newest max_context_turns prior turns; cancelled turns omitted; byte bound applied newest first; each examined turn recorded with disposition and reason; older turns counted. The user can inspect it per turn.
(b) The human selects prior turns in the composer.
(c) (a) as default, with an optional human override.
Proposal: (a).

## S15-Q3 — From when retention counts
(a) A conversation expires retention_days after its last activity (create, send, prepare, draft save). A draft expires draft_retention_days after its last save.
(b) From creation.
(c) Each turn expires alone, which breaks context references inside a thread.
Proposal: (a).

## S15-Q4 — What deletion or expiry removes
Facts: each turn answer is a saved answer record that also holds the human question. Task journeys and cost records refer to the answer record. The record also keeps a sha256 digest of the request, which includes the question.
(a) Remove all conversation prose (title, turn inputs, context rows, draft). Keep a row without prose so a retried request stays exact. Also remove the question text from each turn answer (one new nullable column). Keep the answer status, support IDs, cost and journeys. The digest stays as a known limit.
(b) As (a), but keep the answer question: the deleted prose then survives in the answer record.
(c) Delete the answer records too: this breaks journeys and cost records.
Proposal: (a).

## S15-Q5 — How expiry runs
(a) Reads withhold expired rows by database time and never write. Each conversation command and a new command-line command `expire-conversations` remove them. Limit: prose of a user who never returns stays until the next command or CLI run.
(b) (a) plus a stage in the runtime maintenance loop. It is complete without an operator, but needs one more runtime schema change and edits of two runtime test files.
(c) Remove on read. Reads then write.
Proposal: (a).

## S15-Q6 — Configuration and caps
(a) A `[conversations]` section: enabled, retention_days (1–3,650), draft_retention_days (1 to retention_days), max_context_turns (0–10), max_context_bytes (0–16,384). All keys required when the section is present. No default. An absent section disables persistence. Hard caps: 500 turns per conversation, 120 characters per title, 4,000 bytes per input and draft.
(b) As (a), with retention in hours.
(c) As (a), with defaults for the two context limits.
Proposal: (a), with these caps.

## S15-Q7 — Send, prepare and cancel
(a) Two steps: "send" accepts the turn and returns its receipt; "prepare" makes the answer exactly once; "cancel" works before preparation starts. After it starts, cancel only stops the client's wait. The client starts "prepare" at once; after a reload an accepted turn offers "Prepare answer" and "Cancel".
(b) One synchronous send that prepares before it returns.
(c) A background worker in the review server.
Proposal: (a).

## S15-Q8 — Which old routes retire
(a) The old question form POST gives 404. The old question page and the old answer page addresses serve the new screen (thread list and standalone answer), so existing links stay valid. The old English views are removed after parity tests.
(b) Retire only the question form; keep the old English answer page.
Proposal: (a).

## S15-Q9 — Synthetic evidence in conversations
(a) The user chooses "include synthetic" once per conversation (default no, as the old form's checkbox). Each turn uses that choice.
(b) Conversations never include synthetic evidence.
Proposal: (a).

## S15-Q11 — Thread titles
(a) An optional title at creation; the thread list shows the first question when there is none. No rename in this ticket.
(b) Add a rename command.
(c) No title.
Proposal: (a).
