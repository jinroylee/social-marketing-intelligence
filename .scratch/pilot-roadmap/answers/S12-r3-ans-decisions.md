# S12 review round 3 Answerer decisions

## S12-R3-C2
DECISION: (a). Same rule as S12-Q3; no field bound changes.
RULE: The create and revise commands refuse a brief whose exact read would pass 1 MiB (with room for the interpretation outcomes that the read lists) with HTTP 400 `invalid_request` and the reason `invalid_brief`, save nothing, and AC8 states that the exact read of every saved brief stays at or below 1 MiB.
WHY: Every saved brief must open again; the refused input is not a real use, and the read shape stays the same.

## S12-R3-C10
DECISION: (a).
RULE: Keep the owner value `regeneration_href`, and correct `docs/tasks.md` to say that the value is non-null while an offer is open, that it is not a link to open, and that the offer screen is `/?view=offer&offer=EVENT_ID`.
WHY: Smallest change that removes the wrong promise; a new output field is easy to add later if operators need it.
