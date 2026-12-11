# S14 plan-gate decisions (Answerer)

## S14-Q1
DECISION: a
RULE: Offer the agent tools only as an in-process adapter with MCP-shaped tool descriptions and results; add no network or stdio transport.
WHY: It meets "MCP-compatible tools", needs no agent credential, and a transport is easy to add later.

## S14-Q2
DECISION: a
RULE: Accept a proposed scope only when it is exactly equal to the scope that trusted host code recorded from the human requester; refuse all other scopes as agent-drafted.
WHY: It enforces ADR 0018 with no schema change, and a strict match fails safe.

## S14-Q3
DECISION: a
RULE: Serve the four listed addresses from the new review screen, retire the three form routes that approve or save, and keep `GET /proposals/new` and `POST /proposals` unchanged except that they redirect to the new screen after a save.
WHY: Humans get one approval path; supplied-proposal creation can move in a later ticket.

## S14-Q4
DECISION: a
RULE: `campaign.recommend` calls the recommend operation that admits the coverage need once, as every other generated shortlist does, and never regenerates.
WHY: The requirement says insufficient coverage queues discovery automatically; (b) misses it.

## S14-Q6
DECISION: a
RULE: Apply one cap of 1,048,576 encoded bytes to every tool result; a larger result returns the error `tool_result_too_large` with no partial data.
WHY: One simple, predictable rule; per-tool list cuts can come later if agents need them.

## S14-Q7
DECISION: a
RULE: The new screen payloads accept a boolean "include synthetic" that defaults to no, and agent tools always send no.
WHY: It keeps the control that the retired form gave, closes the known issue, and keeps agents away from synthetic data.

## S14-Q8
DECISION: a
RULE: Keep every saved revision approvable, admit at most one task for each approval, and show the newest revision first.
WHY: No new state or schema change; a successor link can come later if users approve old revisions by mistake.
