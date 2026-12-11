# S14 constraints (neutral; binding decisions of the plan gate)

- S14-Q1: Offer the agent tools only as an in-process adapter with MCP-shaped tool descriptions and results; add no network or stdio transport.
- S14-Q2: Accept a proposed scope only when it is exactly equal to the scope that trusted host code recorded from the human requester; refuse all other scopes as agent-drafted.
- S14-Q3: Serve the four addresses `/proposals`, `/proposals/{id}`, `/knowledge/answers/{id}/enrichment/new` and `/assistant-enrichments/{id}` from the new review screen, retire the three form routes that approve or save, and keep `GET /proposals/new` and `POST /proposals` unchanged except that they redirect to the new screen after a save.
- S14-Q4: `campaign.recommend` calls the recommend operation that admits the coverage need once, as every other generated shortlist does, and never regenerates.
- S14-Q6: Apply one cap of 1,048,576 encoded bytes to every tool result; a larger result returns the error `tool_result_too_large` with no partial data.
- S14-Q7: The new screen payloads accept a boolean "include synthetic" that defaults to no, and agent tools always send no.
- S14-Q8: Keep every saved revision approvable, admit at most one task for each approval, and show the newest revision first.
- S14-L: Lane is full.
- S14-Q5 (open until the owner decides at implementation start): edits of existing tests follow the S13-Q3 rule: only the route calls and the text source change; the owner assertions stay; one parity test for each retired page.
