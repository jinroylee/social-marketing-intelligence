# S17 round-0 card c (two contract conflicts found when implementation started). Decide each. Short rules in ASD-STE100.

## S17-E12 — A very large caption of the root node
Situation: the contract says a branch page lists the entities and the relationships AROUND the root, not the root itself. It matches the installed whole-graph read (the root is not in its neighbour list). A test row says: a root with a 5,000-character caption must give a first page of one item that is larger than the page byte limit, with "bytes reached". But the root is never an item, and the neighbours carry no caption, so no item can be that large. One row cannot be true.
Options:
  (a) Keep the rule "the root is not an item". Change the test row: use the root's parent (root A1), so the large caption belongs to a node that is returned at hop 1. The page that returns that node is larger than the limit and shows "bytes reached". All other rows stay.
  (b) Return the root node as the first item of the first page of every branch. This changes four other rows and the union rule.
Proposal: the Implementor recommends (a).
Checked facts: the installed whole-graph read does not list the root among its neighbours (contract row E11).

## S17-E16 — A stored number with 401 digits
Situation: a stored cursor state holds the number 1e400. The database returns it as a whole number with 401 digits. The contract says: a stored value that is unreadable (decoder fails, depth over the bound, or a whole number over 4,300 digits) gives status "stored_state_unreadable". A readable value with the wrong shape gives "invalid_graph_cursor". A 401-digit number is readable, so its result is "invalid_graph_cursor". The row E16 says "stored_state_unreadable" for this input. One row cannot be true.
Options:
  (a) Move this input from row E16 to row E17: expected "invalid_graph_cursor", no error, no row shown.
  (b) Remove this input from the contract.
Proposal: the Implementor recommends (a).
