# S17 constraints (neutral; binding decisions of the plan gate)

- S17-Q1: When the policy changed after the cursor was issued, return a normal answer with status "restart_required", the list of unavailable IDs and no cursor; do not add an API error code.
- S17-Q2: A page cursor stays valid for 900 seconds.
- S17-Q3: Add one read-only GET route for branch pages, and keep graph search creation as the installed form POST.
- S17-Q4: The server derives the branch ID from the search and the seed, and only checks a value that the client sends.
- S17-Q5: A branch page projects 1 to 1,000 members, with a default of 500.
- S17-Q6: Keep the installed whole-graph read on the first seed page only; only the new page read uses continued seed pages.
- S17-Q7: Keep expired page records, with no pruning in S17.
- S17-G01: A page request always uses the scan limit of the saved search, and a request that sets a different scan limit is refused.
- S17-G02: When caps cut matching entities from a seed page, the page reports the omission with a count and a "truncated" flag; later pages do not return those entities.
- S17-G04: An empty search, or one where all members are withdrawn, returns a normal answer with an empty-state status and a fixed policy marker for "nothing", not an error.
- S17-G05: The page checks interpretation claims in batches of at most 10,000 IDs and combines the results into one deterministic policy marker.
- S17-G07: The page leaves out an item that cannot fit the API response cap, lists its ID in "omitted_oversize", and returns the other items.
- S17-G08: When stored search data cannot be read, the whole page request fails closed with the fixed sanitized status "stored_state_unreadable" and shows no stored value.
- S17-G08b: When stored search data cannot be read, the page answers HTTP 200 with only {search_id, workspace_id, status: "stored_state_unreadable", checked_at}, and the API error codes do not change.
- S17-E12: Keep the rule that the root is not an item, and change the test row so that the 5,000-character caption belongs to a node returned at hop 1, whose page is larger than the limit and shows "bytes reached".
- S17-E16: Move the 401-digit stored number from row E16 to row E17, with the result "invalid_graph_cursor", no error and no row shown.
- S17-L: Run S17 in the full lane.
