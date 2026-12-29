# L1 and D1 lane decisions

## L1-LANE
DECISION: (a)
RULE: L1 uses the FULL lane.
WHY: It changes an `AGENTS.md` file, which is agent configuration (condition 4), and the path causes charges.

## D1-LANE
DECISION: (b)
RULE: D1 uses the STANDARD lane, and it moves to the FULL lane if the change adds or edits SQL or DDL, or changes an `AGENTS.md` file or another protected file.
WHY: The migration is already installed and its SQL does not change, so no condition of the FULL lane applies.
