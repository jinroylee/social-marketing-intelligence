# S14 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S14: review of the exact scope of an enrichment, approval of one exact revision, and agent tools that read through the same contracts (in-process adapter; one cap of 1,048,576 encoded bytes per tool result; an agent proposes only a scope that the human requester supplied). Earlier decisions: the screen payloads accept a boolean "include synthetic" (default no); agent tools always send no; every saved revision stays approvable.

## S14-G4 — Synthetic visibility after the first save
Facts: the first save accepts "include synthetic". Later steps (reopen, approve, submit) read the answer again, and the reader refuses a synthetic answer unless the flag is true. After a restart a human has no saved choice to reuse.
(a) The journey stores the choice. Reopen, approve and submit read it from the saved journey and do not take a new flag. A journey saved with "no" can never show synthetic data.
(b) Each later step takes its own explicit flag (default no). The human must send "yes" again to reopen a synthetic journey.
Proposal: (a).

## S14-G6 — An unknown tool name that is very long
Facts: a caller can send a tool name of 1,048,577 characters. The error result also has the cap of 1,048,576 bytes and names the tool.
(a) Refuse any tool name longer than 128 characters with the error `tool_not_found`. The error result carries no name, or only the first 128 characters. No owner call.
(b) Echo the full name and let `tool_result_too_large` win when the result is too big.
Proposal: (a).

## S14-G7 — The first-call status of `knowledge.search`
Facts: the search owner returns the saved result and has no "created" or "replayed" flag. Other tools return a receipt with a status.
(a) The tool returns the status `read` for every call, with the saved result identity. A repeat of the same request ID returns the same saved result, and the tool does not claim to tell a first call from a replay.
(b) Add a replay flag to the search owner so that the tool can say `created` or `replayed`.
Proposal: (a).

## S14-G8 — A shortlist saved but its coverage admission failed
Facts: `campaign.recommend` saves the shortlist and then admits the coverage need. A fault can happen between the two steps.
(a) An exact retry of the same request returns the saved shortlist (no second revision) and tries the missing admission once. If it fails again, the receipt shows the disposition `not_recorded`.
(b) An exact retry returns the saved shortlist with the disposition `not_recorded` and never tries the admission again; a human admits it later.
Proposal: (a).
