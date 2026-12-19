# S16 round 1 cards (product decisions). Decide. Short rules in ASD-STE100.
Ticket S16: the operations screen for scheduled discovery. The operator saves a keyword schedule (a stored document of keywords, a daily time, a time zone and a daily allowance), switches it between "offline" and "live", and acknowledges due tasks by hand (the "tick"). Earlier decisions (binding): a stored document above 262,144 encoded bytes reads as "unreadable" (the screen shows that field as unreadable). A save or tick on an unreadable current state is refused with the reason `schedule_state_unreadable` and writes nothing. A damaged stored value must show as "unreadable" and never break the page. An older owner command line (`configure`) still accepts documents up to a larger size than 262,144 bytes, so such oversized documents can exist in a real database.

## S16-R1-C2 — What the commands do when the current stored document is oversized
Problem found: the read says the current document is "unreadable" (above 262,144 bytes), but the save, the activation and the tick commands still accept it as current state and work on it (the tick even creates tasks from it).
(a) Commands treat an oversized current document like any other unreadable state: save, live activation and tick are refused with `schedule_state_unreadable`, and nothing is written. The operator recovers with the owner command line.
(b) As (a), but the save command is allowed: a new valid document replaces the oversized one (the recovery path). Live activation and tick are refused.
(c) Keep today's behaviour: the byte bound only changes what the read shows; commands work on the document.
Proposal: (a).

## S16-R1-C3 — A stored authority object with no usable route
Problem found (also in the code before S16): a stored route authority that is an empty object, has no route key or has an empty route reads as mode "unreadable" but the read still shows the raw object in the authority field. Lists and plain values already show "unreadable".
(a) Fix now: every such malformed object shows as the "unreadable" value in the authority field of the schedule reads.
(b) Leave it and write it as a known issue.
Proposal: (a).

## S16-R1-C4 — The tick when the current version row is missing
Problem found (also in the code before S16): when the schedule head points to a version that has no row, the tick fails with a generic server error (503) instead of the named refusal.
(a) Fix now: the tick (screen command and runtime caller) refuses with `schedule_state_unreadable` and writes nothing.
(b) Leave it and write it as a known issue.
Proposal: (a).

## S16-R1-C6 — A stored daily allowance above 100,000
Problem found (also in the code before S16): when no allowance row exists for today, the stored document allowance is used as the limit even when it is above the allowed cap of 100,000 (for example 100,001 or a huge number). The screen then shows this damaged cap as a real limit. Negative and text values already read as unreadable.
(a) Fix now: a stored cap outside 1 to 100,000 reads as unreadable.
(b) Leave it and write it as a known issue.
Proposal: (a).
