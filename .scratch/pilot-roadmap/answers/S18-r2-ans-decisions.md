# S18-r2 decisions (Answerer)

## S18-R2-C2
DECISION: a
RULE: The screen keeps the value of each open branch root in memory only, hidden (not cleared) while governed values are hidden, shows it again after a revalidation with no failed page when that branch page is `ok` or `empty`, removes it when that branch page is `root_unavailable`, and never stores it outside the screen memory.
WHY: An `ok` branch page shows that the server still allows a read rooted at m, so the user keeps the open branch with no extra reads; this agrees with S18-G10.
