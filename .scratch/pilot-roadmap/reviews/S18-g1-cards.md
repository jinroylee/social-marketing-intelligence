# S18 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Context: the interactive graph screen for a saved knowledge-graph search. A marketer creates a search (command GC1 with a request ID), reads its source-free header (GR1), and explores the seed and expandable branches with pan, zoom, pin, layouts, filters, an inspector and an equivalent list. Branch pages come from the earlier governed graph reads; the screen revalidates by replaying the loaded pages. The layout is hand-built SVG. The old form route is retired (the old detail route redirects with 303 to the new screen). Bounds: 24 open branches, 8 pages each, 2,000 held entity and 2,000 held relationship IDs, list page 50, camera scale 0.1 to 4. A card is a gap the spec does not settle; take the recommendation unless it conflicts with a requirement.

## S18-G1 — gap gaps 1 and 2
How does GC1 learn `saved` or `duplicate`, and how does a replay avoid the raw owner `read`?
- (a) Small owner change: `search` reports `replayed` and, for a replay, does not call `read`.
- (b) Adapter reads the row first, outside the owner lock.
- (c) GC1 always answers `saved`.
Recommend (a). Rule: the owner decides saved or duplicate, and a replay reads no stored scope.

## S18-G3 — gap gap 3
What does GC1 return for `invalid_knowledge_query_scope`?
- (a) 400 `invalid_request`, reason `invalid_graph_scope`.
- (b) 400 with its own reason and a fourth EN and KO text.
- (c) 503 as today.
Recommend (a). Rule: every scope refusal at construction is one reason.

## S18-G4 — gap gap 4
Known `request_id`, changed or invalid body: which answer first?
- (a) Owner lookup first: changed digest gives 409, also when the body is invalid.
- (b) Body checks first: invalid gives 400.
- (c) Both, 409 only when the body is valid.
Recommend (c). Rule: an invalid body never reaches the owner, so 400 comes first; a valid changed body gives 409 for every field.

## S18-G5 — gap gap 5
When does the form get a new `request_id`?
- (a) New ID when the sent payload differs from the last sent payload or after success.
- (b) New ID on every click.
- (c) One ID for the form life.
Recommend (a). Rule: identical retry keeps the ID; a changed body gets a new ID.

## S18-G7 — gap gap 7
Where does GR1 get the row and `include_synthetic`?
- (a) New public owner method for the source-free header; flag = the saved result holds synthetic members.
- (b) Store the flag in a new column (schema change).
- (c) Client retries with `synthetic=true` after a refusal.
Recommend (a). Rule: GR1 calls an owner method and the flag is derived, not stored.

## S18-G8 — gap gap 8
What is the GR1 echo bound for stored text?
- (a) A stored `captured_from` or `captured_to` over 40 characters gives `stored_state_unreadable` (same bound as GC1, Q8).
- (b) Echo cut at 40 with a truncated flag.
- (c) No bound.
Recommend (a). Rule: the server read bound equals the client write bound. Drop E54 (unstorable) and use `producer_id` of 5,000 characters instead if a tamper row is wanted.

## S18-G9 — gap gap 9
How is the generation counted so a cursor stays valid?
- (a) One generation for each read target (seed, each branch key); only `filters`, `open` and a replay change all; a `restart_required` changes its own target.
- (b) Keep one counter and replay every open target after each change.
- (c) Keep one counter and let Load more fail into `reload`.
Recommend (a). Rule: a policy page of one branch never invalidates the cursors of another branch; `filters` re-reads the seed or keeps its generation (the seed has no filter keys).

## S18-G10 — gap gap 10
A branch X is rooted at an entity that only branch A holds. A collapses.
- (a) X collapses with A.
- (b) The root of X stays visible while X is open (X holds a reference to its root).
- (c) X stays open and its edges hide.
Recommend (b). Rule: an open branch always keeps its root visible.

## S18-G11 — gap gap 11
Same ID, different values in two pages.
- (a) The value of the first applied page stays until that page is removed, then the next page.
- (b) The value of the newest applied page.
- (c) Seed value first, then branches in expansion order.
Recommend (c). Rule: one fixed precedence by source, so a collapse never changes order by arrival.

## S18-G12 — gap gap 12
A superseded `restart_required` page arrives late.
- (a) Ignore all of it.
- (b) Apply its removals (IDs only), never its additions.
- (c) Ignore, then start a replay.
Recommend (b). Rule: a withdrawal is safe to apply late; an addition is not.

## S18-G13 — gap gap 13
What does Reload do?
- (a) Reads page 1, then replaces the whole branch membership.
- (b) Reads page 1 up to the held page count (like a replay).
- (c) Reads page 1 and merges.
Recommend (a). Rule: Reload is a first-page read; the user loads more by hand (R7).

## S18-G14 — gap gap 14
Which envelope does a replay give to `createFreshness`?
- (a) One synthetic envelope: earliest `checked_at`, earliest `display_valid_until`, `frontier` map of all page frontiers; any error or withheld page fails it.
- (b) The envelope of the first page only.
- (c) A source-free envelope (GR1 style) and the screen keeps its own lease.
Recommend (a). Rule: the lease is the minimum over all replay pages.

## S18-G15 — gap gap 15
A policy page arrives inside a replay.
- (a) The replay continues; the branch gets F3; the replay ends when all targets finish.
- (b) The replay stops and a new replay starts at once.
- (c) The replay stops; F9 holds until the next trigger.
Recommend (a). Rule: a policy page ends only its own target, never the replay.

## S18-G16 — gap gap 16
When is `retry` offered?
- (a) Only when the error retry kind is `same-read`; otherwise `reload`.
- (b) Always.
- (c) Never for 400 and 404.
Recommend (a). Rule: the envelope retry kind decides the control.

## S18-G21 — gap gap 21
What shows while F9 holds?
- (a) No node, edge or name; one status text; camera controls only.
- (b) Anonymous shapes without names.
- (c) Last shown picture with a banner.
Recommend (a). Rule: shape and name are governed values and go with the labels.

## S18-G23 — gap gaps 23 and 24
Which URL keys are allowed, and how does Back act?
- (a) Ignore each unknown key alone, keep `locale`, `search` and `select` rules; `select` without `search` is dropped; a popstate applies the URL selection with no push, also while withheld (shows placeholder).
- (b) Any unknown key drops the whole URL state.
- (c) Same as (a) but Back during F9 does nothing.
Recommend (a). Rule: only an invalid or repeated `search` or `select` is dropped, and Back never pushes.

## S18-G25 — gap gap 25
What does the 303 route do with the old query and with a bad ID?
- (a) Drop every old key; 303 only for a canonical or normalized UUID (lower-case canonical form in `Location`); a malformed ID gives 404; an unknown UUID gives 303 (the screen shows not found).
- (b) Same, but `entity` becomes `select=e:<64 hex>` when valid.
- (c) 303 for every ID.
Recommend (a). Rule: Q7 gives the target; the `Location` never holds text from the request path except a normalized UUID; no lookup, so no existence leak.

## S18-G26 — gap gap 26
What happens to base items with no P-row?
- (a) Add rows: keep the second intro sentence and the P14 sentences; drop "Original coverage" and the five `current_coverage` keys with a decision row; show the "Original human filters" always (Q3).
- (b) Keep all in the screen from PR leaves.
- (c) Drop all with one decision row.
Recommend (a). Rule: each dropped item has its own row and reason.

## S18-G30 — gap gap 30
Camera for Fit with 0 or 1 entity.
- (a) 0: default camera (0, 0, scale 1); 1: centre on it at scale 1.
- (b) Both: scale 1 at origin.
- (c) 1: scale 4.
Recommend (a). Rule: a zero-size box never divides.

## S18-G32 — gap gap 32
Layer rule for the relationship layout.
- (a) Layers by BFS distance from the lowest entity ID of the seed set; unreachable entities go to a last layer; no dependence on branch order.
- (b) Distance from the root of the oldest open branch (keep text), seed otherwise.
- (c) Distance from every open root (minimum).
Recommend (c) with a final layer for unreachable entities. Rule: the layout reads the visible ID set and pins only (AC9 invariant).

## S18-G33 — gap gap 33
Drag of a pinned entity.
- (a) The drag moves the pin (the entity stays pinned).
- (b) Drag is refused for a pinned entity.
- (c) Drag unpins.
Recommend (a). Rule: a pinned entity keeps its pin and takes the new coordinates.

## S18-G34 — gap gap 34
Which controls must the list rows and keys give?
- (a) Each row gives every control that `offers` gives for that row target (Collapse, Unpin, Load more, Retry, Reload included); `c` collapses the branch that holds the selection when the root is selected, else it says "not a root" in the live region; the "keyboard menu" is dropped.
- (b) Add a menu key (Shift+F10) menu with the same controls.
- (c) Keep the list as is.
Recommend (a). Rule: list-only users reach every control that pointer users reach.

## S18-G35 — gap gap 35
Arrow and key rules.
- (a) A candidate is in a direction when the angle is within 45 degrees of the arrow; nearest wins, then lower ID; none: stay and say nothing; keys act only when focus is on the canvas or a list row and no Ctrl, Meta or Alt is down; relationships are selected through the inspector or list.
- (b) Half plane.
- (c) Global keys.
Recommend (a). Rule: typing in a field never triggers a shortcut.

## S18-G36 — gap gap 36
List order and page index.
- (a) Entities in keyboard order, then relationships by relationship ID; page index clamps to the last page.
- (b) Mixed by ID.
- (c) Page index resets to 1.
Recommend (a). Rule: one fixed order; an empty page is never shown while earlier pages exist.

## S18-G37 — gap gap 37
Which events announce?
- (a) Add: failure, withheld, retry result, collapse; announce a replay only when it adds or removes items (net counts).
- (b) Keep the AC10 list and add failure only.
- (c) Announce every applied page.
Recommend (a). Rule: no announcement for a result that changes nothing.

## S18-G41 — gap gap 41
Colour of an unreadable relationship.
- (a) `#3E3A39` line with a text label `graph.code.unreadable`, and shape rule unchanged.
- (b) Add a grey to the palette.
- (c) `#F4ABAF`.
Recommend (a). Rule: only the four palette values; the text carries the status.
