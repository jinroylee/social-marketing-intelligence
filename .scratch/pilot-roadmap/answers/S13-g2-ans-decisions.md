# S13 contract-gap Answerer decisions, set 2
## S13-G16
DECISION: (a).
RULE: For a task with more than 10,000 support items, the lineage read checks and shows only the displayed items (at most 100), gives the total count, marks the list truncated, and its restricted count covers only the checked items.
WHY: The person still sees the lineage, and the read stays bounded.
## S13-G17
DECISION: (a). Same rule as S12-R1-C3.
RULE: A read may delete expired source data as the existing reads do, and a read never changes task or event data.
WHY: Retention must act, and the progress record must stay exact.
## S13-G18
DECISION: (a).
RULE: Remove restricted items before the 100-item display cap, count all restricted items that the read checked, and set "truncated" only when more visible items exist.
WHY: The person gets a full page of visible items, and "truncated" has one clear meaning.
## S13-G19
DECISION: (a).
RULE: A support item that is in the prepared list and in the publication is counted and shown one time.
WHY: Counts must match the real number of items.
## S13-G20
DECISION: (a). Same rule as S12-R3-B1.
RULE: The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty, and the shared task reader may change only for this case, with no change for valid data.
WHY: Damaged data must not break a page.
## S13-G22
DECISION: (a).
RULE: The failure phase and actor fields show only known values and show null for any other stored text.
WHY: Hand-edited text must not reach the person as if it were a real value.
## S13-G24
DECISION: (a).
RULE: One screen refresh reads event pages until it reaches the newest event.
WHY: The person sees the current state at once; the 1,000-event cap bounds the work.
## S13-G25
DECISION: (a).
RULE: When the "accepted" event does not exist, the screen shows the submit time as the acceptance and says that older events were removed or are not recorded.
WHY: Every task timeline starts at the same point, and the person knows why the event is missing.
## S13-G26
DECISION: (a).
RULE: The stored phases and the new events both count as proof that evidence was saved.
WHY: Old tasks must not look as if they saved no evidence.
## S13-G27
DECISION: (a).
RULE: Add the listed facts (initiator, immutable scope, limits, attempt limit, proposal approval, original authority and producer, resumed by, recorded phases, resource limits) to the new reads and the screen before the old task pages go.
WHY: Retiring the old pages must not remove facts that operators use.
