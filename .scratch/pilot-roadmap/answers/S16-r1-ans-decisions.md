# S16 round 1 decisions (Answerer)
## S16-R1-C2
DECISION: a
RULE: Save, live activation and tick treat a current document above 262,144 encoded bytes as unreadable state, refuse with `schedule_state_unreadable` and write nothing.
WHY: Commands must never act on a state that the read calls unreadable; recovery stays with the owner command line.

## S16-R1-C3
DECISION: a
RULE: A stored authority that is an empty object, has no route key or has an empty route shows as the "unreadable" value in the authority field of every schedule read.
WHY: A damaged value must show as unreadable, never as raw data.

## S16-R1-C4
DECISION: a
RULE: When the schedule head points to a version that has no row, the tick from the screen and from the runtime refuses with `schedule_state_unreadable` and writes nothing.
WHY: A named refusal instead of a generic server error.

## S16-R1-C6
DECISION: a
RULE: A stored daily allowance outside 1 to 100,000 reads as unreadable, and save, activation and tick treat it as unreadable state.
WHY: A damaged cap must never show or act as a real limit.
