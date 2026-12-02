## S17-G08b
DECISION: a
RULE: When stored search data cannot be read, the page answers HTTP 200 with only {search_id, workspace_id, status: "stored_state_unreadable", checked_at}, and the API error codes do not change.
WHY: The client sees one clear state and can start a new search, in the same form as restart_required and the empty state.
