# S17 round-2 Answerer decisions

## S17-R2-C1
DECISION: (a). This extends S17-R1-C5. The cap of 2,000 IDs for each list stays.
RULE: On a seed page, cap `omitted_oversize` like `repeated_entity_ids` and `unavailable_ids`, with a count field and a "truncated" flag. Also give the three lists one shared ID budget for each page, so that the page response is always at most 1,048,576 bytes and the route answers HTTP 200. Fill the budget in a fixed, documented order, and document the cap and the flag.
WHY: Public writers can cause this input on a public route, and the contract promises HTTP 200 and at most 1,048,576 bytes for each page.
