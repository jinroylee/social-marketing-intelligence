# S18-g1 decisions (Answerer)

## S18-G1
DECISION: a
RULE: The owner decides saved or duplicate and reports a replay, and a replay reads no stored scope.

## S18-G3
DECISION: a
RULE: GC1 answers invalid_knowledge_query_scope with 400 invalid_request and reason invalid_graph_scope, the same reason as every other scope refusal at construction.

## S18-G4
DECISION: c
RULE: Body checks run first and an invalid body gives 400 without an owner lookup; a valid body with a known request_id and a changed digest gives 409, whichever field changed.

## S18-G5
DECISION: a
RULE: The form keeps its request_id for an identical resend and takes a new request_id when the sent payload differs from the last sent payload or after a success.

## S18-G7
DECISION: a
RULE: GR1 gets the row through a public owner method for the source-free header, and include_synthetic is true when the saved result holds synthetic members; no new column.

## S18-G8
DECISION: a
RULE: A stored captured_from or captured_to over 40 characters gives stored_state_unreadable and never a cut echo; drop E54, and a tamper case, if wanted, uses a producer_id of 5,000 characters.

## S18-G9
DECISION: a
RULE: Each read target (the seed and each branch key) has its own generation; a policy or restart_required page changes only its own target; filters, open and a replay change every branch generation, and a filters change keeps the seed generation.
WHY: The seed has no filter keys, so a filters change has no reason to re-read it.

## S18-G10
DECISION: b
RULE: An open branch keeps its root entity visible while it is open, also when the branch that brought that root collapses.

## S18-G11
DECISION: c
RULE: For one ID with different values, the seed value wins, then the open branches in expansion order, then the page order inside a branch; arrival order never decides.

## S18-G12
DECISION: b
RULE: A late superseded restart_required page applies only its removals by ID and never its additions.
WHY: Showing too little until the next read is safer than showing a withdrawn item.

## S18-G13
DECISION: a
RULE: Reload reads page 1 of the branch and replaces the whole branch membership with it; the user loads more pages by hand.

## S18-G14
DECISION: a
RULE: A replay gives createFreshness one envelope with the earliest checked_at, the earliest display_valid_until and a frontier map of all page frontiers, and any error or withheld page fails it.

## S18-G15
DECISION: a
RULE: A policy page inside a replay ends only its own target with F3; the replay continues and ends when all targets finish.

## S18-G16
DECISION: a
RULE: Offer Retry only when the error retry kind is same-read; otherwise offer Reload.

## S18-G21
DECISION: a
RULE: While F9 holds, show no node, edge, shape or name; show one status text and the camera controls only.

## S18-G23
DECISION: a
RULE: Ignore each unknown URL key alone; drop only an invalid or repeated search or select, drop select without search, keep the locale rules, and let a popstate apply the URL selection without a push, also while withheld (the placeholder shows).

## S18-G25
DECISION: a
RULE: The old detail route drops every old query key, gives 303 only for a canonical or normalized UUID with the lower-case canonical UUID in Location, gives 404 for a malformed ID, and does no existence lookup.

## S18-G26
DECISION: a
RULE: Each base item with no P-row gets its own row and reason: keep the second intro sentence and the P14 sentences, drop "Original coverage" and each of the five current_coverage keys, and always show "Original human filters".

## S18-G30
DECISION: a
RULE: Fit with 0 entities sets the default camera (0, 0, scale 1), and Fit with 1 entity centres on it at scale 1.

## S18-G32
DECISION: c, with the seed entities also as sources
RULE: The layer of each visible entity is its minimum BFS distance over visible relationships from the seed entities and every open branch root; unreachable entities go to one final layer; nothing depends on branch order.
WHY: Without the seed as a source, a screen with no open branch has no first layer.

## S18-G33
DECISION: a
RULE: A drag of a pinned entity moves its pin to the new coordinates, and the entity stays pinned.

## S18-G34
DECISION: a
RULE: Each list row gives every control that offers gives for its target; c collapses the branch when its root is selected, else the live region says "not a root"; drop the keyboard menu.

## S18-G35
DECISION: a
RULE: An arrow picks the nearest entity within 45 degrees of its direction, then the lower ID, and stays silent when none; keys act only with focus on the canvas or a list row and no Ctrl, Meta or Alt down; relationships are selected in the inspector or the list.

## S18-G36
DECISION: a
RULE: The list shows entities in keyboard order, then relationships by relationship ID, and the page index clamps to the last page.

## S18-G37
DECISION: a
RULE: Announce failure, withheld, retry result and collapse; announce a replay only with its net added and removed counts when it changes items; make no announcement for a result that changes nothing.

## S18-G41
DECISION: a
RULE: An unreadable relationship uses a #3E3A39 line with the text label graph.code.unreadable and the unchanged shape rule, and only the four palette values are used.
