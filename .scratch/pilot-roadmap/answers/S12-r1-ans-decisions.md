# S12 review round 1 Answerer decisions

## S12-R1-C2
DECISION: (a).
RULE: R7 records no request ID, and AC2 states that a reused request ID is refused only against commands that save a request record.
WHY: R7 is keyed by the shortlist and safe to repeat, so the ID protects nothing there; no schema change.

## S12-R1-C3
DECISION: (a).
RULE: AC5 states that "writes nothing" means no new row and no assessment, and the installed removal of expired or withdrawn content on reads stays in the S12 reads.
WHY: Retention must act, and this behaviour is old and documented.

## S12-R1-C8
DECISION: (a). Same rule as S12-G2.
RULE: The shortlist read sends the criteria one time at the top, each judgment refers to a criterion by its ID, and the selected items come in pages (1 to 23, default 20, rank order) so that each page stays at or below 1 MiB.
WHY: A valid shortlist must always open, and no judgment data is lost.

## S12-R1-C67
DECISION: (a).
RULE: Fix both in this ticket: a tampered stored value makes the interpretation read report the value as unreadable (not HTTP 503), and the exact brief read returns a saved publication date unchanged (not cut).
WHY: The new reads promise this behaviour, and both fixes are small.
