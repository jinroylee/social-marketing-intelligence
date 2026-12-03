# S17 round-1 cards (review findings that need a product decision). Decide each. Short rules in ASD-STE100.

## S17-R1-C1 — Order of the checks on a page request
Situation: the contract gives an order of checks for a page request: the scan-bound rule, then the cursor, then the branch ID, then the stored query data. The code first reads the saved first seed page through the public query read. This read has two effects. It refuses a search that holds synthetic evidence when the caller does not ask for it (`synthetic_evidence_excluded`). It also reads the stored query data, and a damaged value gives `stored_state_unreadable`. So a wrong scan bound, an unknown cursor or a wrong branch ID shows one of these two results and not its own error. The reason: the saved scan bound is stored only in that query result, and the queries owner has no narrow reader for it. The contract says the queries owner does not change in this ticket. Real input for the first effect: a search over synthetic evidence. The second effect needs a damaged database row.
Options:
  (a) Keep the code. Change the contract order text and the docs: the read of the first seed page comes first, and its refusals can come before the scan-bound rule, the cursor and the branch ID. Add a test that fixes this order.
  (b) Add a narrow public reader to the queries owner (the saved scan bound and the synthetic flag only). Move the full read after the branch check. This changes the queries owner and the interface list of the contract.
Proposal: the Validator says (a) is the only option that agrees with the contract rule "queries owner: no change". It rates the defect MINOR.

## S17-R1-C2 — Numbers on a page that asks for a restart
Situation: when support is withdrawn between two pages, the next page has the status `restart_required`. Today it reports every limit as 0 (scan, members, projection members, nodes, relationships, work) and all counts as 0. The contract says: every page reports its limits (the saved scan bound, the member limit, the projection member limit, the traversal limits). The contract does not say what the counts of a restart page are.
Options:
  (a) A restart page reports the same limits as a normal page of the same kind. All counts are 0 and all "reached" flags are false (the page lists no item).
  (b) A restart page reports the same limits and also the counts that the request already computed before the restart check (for example the pinned member count).
Proposal: (a) is the simpler rule.

## S17-R1-C5 — Repeated entity IDs on a large seed page
Situation: a seed page lists the IDs of entities that an earlier seed page already showed (`repeated_entity_ids`). The contract says the list is complete. The byte limit covers only the items, not this list. A real input with 16 observations of 500 subjects each, repeated across two seed pages, gives 16,000 repeated IDs and a response of 1,074,850 bytes. The public route answers HTTP 500 `response_too_large`. The contract says: every page response is at most 1,048,576 bytes and every page status is HTTP 200. The same size problem exists in the list of unavailable entity IDs on a seed page that asks for a restart. The two rules cannot both hold for this input.
Options:
  (a) Cap the list of IDs at a fixed number so the response stays below the limit. Add a count field and a "truncated" flag for each capped list. Document the cap.
  (b) Keep the full list and let the route fail for this input. Record it as a known limit.
Proposal: the Validator recommends (a). It rates the defect MAJOR; one voter rates it MINOR because the input needs more than 15,000 repeated entities.

## S17-R1-C6 — Installed table count in docs/data-model.md
Situation: the document says "all 88 installed tables". The tracked schema files create 92 tables. The same gap of four tables (runtime tables and the query page table) exists before this ticket (86 against 90). A contract row sets the literal "88" and a new test checks it. The dictionary has no row for these four tables.
Options:
  (a) Change the count to the real number (92) and add the four dictionary rows. Amend the contract row and the test.
  (b) Keep "88" as the contract says. Record the four-table gap as a known issue for a later documentation ticket.
Proposal: (a) costs a small docs change and removes a false statement.
