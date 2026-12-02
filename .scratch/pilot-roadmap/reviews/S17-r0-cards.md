# S17 round-0 cards (gap examination of the graph-page contract). Decide each card. Short rules in ASD-STE100.

Context: a graph client reads one branch page at a time. A page comes from a saved search. The saved search holds pinned "seed pages" of source members (from the S07 selection). A page must stay inside the evidence policy and inside its size bounds.

## S17-G01 — A page request with a smaller scan limit than the saved search
Situation: the saved search used a scan limit of 5,000. The page request may set a limit from 1 to 10,000. The saved cursor only works when the limit equals the saved one. A different limit makes the cursor unusable.
Options:
  (a) The page request may not set the scan limit. It always uses the saved value. A request that sets another value is refused.
  (b) The scan limit of a page request may differ; the saved cursor ignores it.
  (c) other: give the rule
Checked facts: the saved-search digest includes the scan limit (src/smi_knowledge/queries/scope.py:115); a changed digest is refused (selection.py).

## S17-G02 — Matching entities that do not fit one seed page
Situation: one source member can give several graph entities. Entity or byte caps can cut some matching entities from a seed page. The next cursor then moves to the next member page.
Question of intent: must every matching entity stay reachable by later pages?
Options:
  (a) No. The page reports the omission (a count and a "truncated" flag). The omitted entities are not reachable in this search. A client starts a narrower search.
  (b) Yes. A cursor can continue inside a member page until every matching entity has been returned.
Requirement (spec S17 outcome): "expand bounded branches without fetching an unrestricted graph".

## S17-G04 — Empty result and the policy marker
Situation: a search can be empty, or every member can be withdrawn later. The policy marker of a page cannot be built from an empty set (the evidence port refuses empty input).
Options:
  (a) An empty page is a normal answer with an empty-state status and a fixed policy marker for "nothing"; no error.
  (b) An empty page is an error with a new code.
Checked facts: IngestedEvidence.validity accepts 1 to 10,000 pairs only (src/smi_knowledge/store.py:147).

## S17-G05 — A branch with more than 10,000 interpretation claims
Situation: a legal page can hold 1,000 members. Each member can have many separate supported claims. The interpretation validity port accepts at most 10,000 IDs in one call.
Options:
  (a) The page checks the claims in batches of at most 10,000 IDs and combines the results into one marker.
  (b) The page stops with a fixed status "too_large" and the client uses a smaller member limit.
Checked facts: the port refuses larger input with invalid_interpretation_selection (src/smi_knowledge/queries/store.py:231).

## S17-G07 — One graph item larger than the response cap
Situation: the page byte limit may return one item that is larger than the limit. The API refuses any complete response above 1,048,576 bytes (src/smi_review/api/contracts.py:15).
Options:
  (a) The page leaves out an item that cannot fit the API cap, reports it in an "omitted_oversize" list by ID, and goes on.
  (b) The page returns a fixed status "item_too_large" with the ID and no items.
  (c) other: give the rule

## S17-G08 — Stored JSON that cannot be read
Situation: a page reopens stored search data (scope, coverage, member versions). A tampered row can hold an unreadable value.
Options:
  (a) The whole page request fails closed with one fixed sanitized status "stored_state_unreadable"; no stored value is shown.
  (b) Only the unreadable metadata is left out; the page still returns.
