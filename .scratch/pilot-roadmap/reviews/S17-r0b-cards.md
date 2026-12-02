# S17 round-0 card b (follow-up to S17-G08). Decide. Short rule in ASD-STE100.

## S17-G08b — How does the client see unreadable stored search data?
Situation: you decided that unreadable stored search data fails the whole page request closed, with the fixed sanitized status "stored_state_unreadable" and no stored value. The contract must now set the surface form. Earlier decisions use plain result values for expected states (S17-Q1 "restart_required"; S17-G04 "empty state"), with HTTP 200 and no new API error code.
Options:
  (a) A normal result value: the page answers {search_id, workspace_id, status: "stored_state_unreadable", checked_at} and nothing else. HTTP 200 with source-free data. No API code change. Same form as restart_required and the empty state.
  (b) An owner error: the page raises an error with that text. HTTP shows the installed fallback 503 "unavailable" (retry kind: operator reconciliation). The client never sees the status text.
  (c) A result value as in (a), but HTTP returns a "withheld" envelope with the status in its metadata. This adds a new withheld metadata shape.
Proposal: the Implementor recommends (a).
