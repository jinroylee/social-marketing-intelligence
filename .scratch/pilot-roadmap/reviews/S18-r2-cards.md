# S18 round 2 cards (product decisions). Decide. Short rules in ASD-STE100.
Ticket S18: the interactive graph screen. The user opens branches from an entity. Each branch has a root entity. When a governed withdrawal or an expired lease happens, the screen hides every governed value at once, and after a good revalidation it shows them again (a spec rule: "Policy response removes forbidden values immediately", "No offline evidence cache").

## S18-R2-C2 — The root of an open branch after recovery
Problem found: the user opens branch A, then opens branch m from an entity m inside A, then collapses A. Branch m stays open and its root m is kept only as a stored value in the screen. After a withdrawal and a good revalidation, the server's page for branch m returns the neighbours of m, not m itself, and the seed does not hold m. So m's value does not come back: branch m stays open with no root and its relationships cannot be drawn.
(a) Keep the value of each open branch root in screen memory while the screen hides it (hidden, not cleared); after a revalidation with no failed page, show it again when the branch page is `ok` or `empty`; a `root_unavailable` page removes it. "No offline evidence cache" means no stored or persistent cache, not a value held in memory.
(b) Read the root again with an extra read for each such branch (more server reads).
(c) Change the server so that a branch page returns its root (a server change).
(d) Close the branch when its root value is lost, and announce this in the live region.
Proposal: (a).
