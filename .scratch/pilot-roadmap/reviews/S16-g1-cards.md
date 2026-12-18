# S16 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Context: the D1 screen for scheduled discovery (settings form, activation, tick, route and runtime health). Commands carry an expected version and a request ID; an exact replay returns "duplicate". Saving never gives live authority; a live schedule must be deactivated before a save.

## S16-G1 — Replay receipt when the saved row is damaged
An exact replay of save or activate returns "duplicate" with the `mode` of the saved row. If the stored authority is damaged, what does `mode` show?
(a) `mode` is the "unreadable" value and the replay still returns "duplicate". (b) `mode` is empty (null). (c) The replay is refused with a "schedule state unreadable" error.
Recommendation: (a). The same rule applies when the stored authority is an empty object or list: unreadable.

## S16-G2 — Which error wins when a body has several errors
Examples: 11 keywords and a bad daily time; a bad expected version and an extra key; a document above the size bound and another error.
(a) Fixed order: request shape (extra key, bad request ID, bad expected version), then the document size bound, then the keyword limit, then each keyword rule in key order, then time and timezone. The first error in this order is returned.
(b) Return all errors. (c) No fixed order.
Recommendation: (a).

## S16-G3 — Is the form dirty after the user restores the stored value?
(a) Clean: the form is dirty only when it differs from the stored value. (b) Dirty: the first edit sets a flag until save.
Recommendation: (a) (no warning on leave, no "newer version" prompt for an unchanged form).

## S16-G4 — Does a command with an unknown result block the others?
After a lost response (the result is unknown), until the screen reads the saved state:
(a) The operator cannot start another save, activation or tick; the screen offers one action, "check the saved state" (a read), and the same request ID may be sent again.
(b) The operator may abandon it and start a new command; a conflict message can follow.
Recommendation: (a).

## S16-G5 — Which time zone shows times
(a) Show times in the accounting time zone of the schedule, with its name, and accept only the zone names of a closed list that is the same on every platform (exact case). (b) Show times in the browser time zone and accept any zone name that the platform accepts.
Recommendation: (a).

## S16-G6 — Tick with no new occurrence
The operator tick can create nothing: before the daily time, all keywords already have today's occurrence, or no keyword exists. Legacy showed nothing.
(a) The receipt carries a reason (`before_daily_at`, `already_created_today`, `no_keywords`) and the screen shows its text in EN and KO. (b) The screen says only "nothing to create".
Recommendation: (a).

## S16-G7 — A live schedule whose recorded authority no longer matches the route
After the route, policy or limits change, the live schedule's recorded authority is out of date and new occurrences are refused. Re-activation needs deactivate then activate.
(a) The screen shows "authority out of date" with the reason, and offers the explicit action "Re-confirm live activation" that deactivates and activates in one recorded command with a confirmation. (b) The screen shows the state and the operator does the two steps by hand.
Recommendation: (b). No new authority path; the two steps stay explicit.

## S16-G8 — How much configuration history shows
The legacy page lists all configuration versions. The new read must be bounded.
(a) Show the newest 20 versions with a count and a truncated flag; older versions are not reachable on this screen (known drop, written in the contract). (b) Show the newest 20 and a "load older" action with a cursor.
Recommendation: (a).
