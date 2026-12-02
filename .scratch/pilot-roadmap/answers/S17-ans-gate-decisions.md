## S17-Q1
DECISION: a
RULE: When the policy changed after the cursor was issued, return a normal answer with status "restart_required", the list of unavailable IDs and no cursor; do not add an API error code.
WHY: A restart is an expected state for a graph client, not a failure, and the closed error list stays unchanged.

## S17-Q2
DECISION: b
RULE: A page cursor stays valid for 900 seconds.
WHY: A person can read a branch for some minutes, and each page checks the policy, so a longer life cannot restore withdrawn support.

## S17-Q3
DECISION: a
RULE: Add one read-only GET route for branch pages, and keep graph search creation as the installed form POST.
WHY: A04 requires the public API, and S18 reads pages over HTTP.

## S17-Q4
DECISION: a
RULE: The server derives the branch ID from the search and the seed, and only checks a value that the client sends.
WHY: A server-derived ID cannot be forged or collide, and it adds no client input to validate.

## S17-Q5
DECISION: b
RULE: A branch page projects 1 to 1,000 members, with a default of 500.
WHY: The scope asks for continuation past the newest 100 members, and the per-member field bound keeps each build finite.

## S17-Q6
DECISION: a
RULE: Keep the installed whole-graph read on the first seed page only; only the new page read uses continued seed pages.
WHY: Existing HTML graph results do not change, and clients expand further through bounded pages.

## S17-Q7
DECISION: a
RULE: Keep expired page records, with no pruning in S17.
WHY: This matches S07 query pages, and S41 owns cleanup.
