# S17 constraints (neutral; binding decisions of the plan gate)

- S17-Q1: When the policy changed after the cursor was issued, return a normal answer with status "restart_required", the list of unavailable IDs and no cursor; do not add an API error code.
- S17-Q2: A page cursor stays valid for 900 seconds.
- S17-Q3: Add one read-only GET route for branch pages, and keep graph search creation as the installed form POST.
- S17-Q4: The server derives the branch ID from the search and the seed, and only checks a value that the client sends.
- S17-Q5: A branch page projects 1 to 1,000 members, with a default of 500.
- S17-Q6: Keep the installed whole-graph read on the first seed page only; only the new page read uses continued seed pages.
- S17-Q7: Keep expired page records, with no pruning in S17.
- S17-L: Run S17 in the full lane.
