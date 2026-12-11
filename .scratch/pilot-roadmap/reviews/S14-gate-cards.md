# S14 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S14: "Review exact enrichment scope and expose governed agent operations". A marketer reviews the exact scope of a refresh, fill or expansion, approves one exact revision and follows one asynchronous task. Agents inspect through the same contracts. An agent can propose only a scope that the human requester supplies (ADR 0018). Requirement text: "internal endpoints or MCP-compatible tools".

## S14-Q1 — How agent tools are offered
(a) An in-process adapter with MCP-shaped tool descriptions and results. No network or stdio transport in this ticket. Tests and the later chat ticket call it directly.
(b) (a) plus a stdio JSON-RPC entry started by a trusted command that names the agent.
(c) (a) plus a public route `POST /api/v1/tools/{name}`. It needs an agent credential that the local pilot does not have.
Proposal: (a).

## S14-Q2 — How the server knows that the human supplied the scope
Facts: the server cannot see who typed a scope that an agent sends.
(a) Trusted code (the host of the tool call) records the scope that the requester entered. The tool accepts a proposed scope only if it is exactly equal to it (no normalization). Any other scope is refused as agent-drafted. No new table.
(b) A new table of human scope drafts, saved through a protected screen action. The tool names a draft ID. This is a schema change.
(c) The tool accepts no scope fields. It only reopens journeys that a human saved on the screen.
Proposal: (a).

## S14-Q3 — Which old pages the new review screen replaces
Facts: the old English form pages `/proposals`, `/proposals/{id}`, `/knowledge/answers/{id}/enrichment/new` and `/assistant-enrichments/{id}` approve and save by HTML form. Supplied operator proposals (`GET /proposals/new`, `POST /proposals`) also add a live route and a profile supplement.
(a) The new screen serves the four addresses above. The three form routes that approve or save are retired. `GET /proposals/new` and `POST /proposals` stay as they are and redirect to the new screen after saving.
(b) As (a), and supplied-proposal creation also moves into the new screen.
(c) Retire only the assistant journey routes; keep the HTML review page `/proposals/{id}`.
Proposal: (a).

## S14-Q4 — What the tool `campaign.recommend` calls
Facts: the spec says it wraps only the installed recommend operation. The requirement says that insufficient coverage queues discovery automatically.
(a) The recommend operation that also admits the coverage need once, as every other generated shortlist does. It never regenerates.
(b) The bare recommend operation. The shortlist shows the disposition "not recorded" until a human acts.
Proposal: (a).

## S14-Q6 — Size of a tool result
Facts: results of `knowledge.read` and `graph.read` carry source values and can be large.
(a) One cap of 1,048,576 encoded bytes for every tool. A larger result is the error `tool_result_too_large` with no partial data. The agent narrows its query.
(b) Each tool uses the capped-list rules of the public reads (lists cut with counts).
Proposal: (a).

## S14-Q7 — Synthetic data in the review screen
Facts: the old form let the operator choose synthetic visibility. The public commands of the last ticket always exclude synthetic data. A known issue says the task screen has no synthetic control.
(a) The new screen payloads accept an explicit boolean "include synthetic" (default no), as the old form did. Agent tools always pass no.
(b) The new screen always excludes synthetic data. Tests use non-synthetic fixtures.
Proposal: (a).

## S14-Q8 — The old revision after a human saves a successor
(a) Both revisions stay approvable. Each approval admits at most one task. The screen shows the newest revision first. No new state.
(b) A successor makes the old revision not approvable (needs a successor link, a schema change).
Proposal: (a).
