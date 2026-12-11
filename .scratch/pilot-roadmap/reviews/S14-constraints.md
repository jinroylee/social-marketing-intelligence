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
- S14-G4: Store the "include synthetic" choice on the journey at the first save; reopen, approve and submit read it from the saved journey, take no new flag, and agent tools refuse a journey saved with "yes".
- S14-G6: Refuse any tool name longer than 128 characters with the error `tool_not_found`, do not call an owner, and put no tool name in that error result.
- S14-G7: `knowledge.search` returns the status `read` with the saved result identity for every call, and a repeat of the same request ID returns the same saved result.
- S14-G8: An exact retry of the same `campaign.recommend` request returns the saved shortlist without a second revision and tries the missing coverage admission once; if that try fails, the receipt shows the disposition `not_recorded`.
- S14-G1: AR2 shows the exact scope that the retired detail page shows: the supplied references, the profile supplement (target and policy) and the pinned selection and supplementation policy, with the original limits. Fix E17 and the AR2 field list.
- S14-G2: The oracle of E10 compares AR3 with all pages of AR1, or both reads use the same explicit limit.
- S14-G3: An omitted `include_synthetic` in AC1 means false; the exact-key declaration lists it as optional.
- S14-G5: Request identity of a tool command binds the exact command inputs, including the target campaign; the same request ID with a changed target is a conflict and creates nothing.
