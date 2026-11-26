## S10-GATE-P1
DECISION: (a)
RULE: The page uses the checked time and the expiry list that each owner returns, checks each owner's values before it composes them, and withholds the page with the unavailable reason when any owner's value is broken.
WHY: The requirement says that each owner returns these values; the page must never show data on a time that its owner did not give. It agrees with S10-Q5.

## S10-GATE-C1
DECISION: (a)
RULE: The state of an observed field is shown as the stored value unchanged, and the list of allowed names becomes the four stored names.
WHY: The requirement says "as stored", and the stored names tell the user more than a mapping to names that are never stored.

## S10-GATE-C2
DECISION: (a)
RULE: A stored preference row with a damaged locale returns a null locale with the row's version, and both values are null only when no row exists.
WHY: The user must be able to save a new locale over a damaged row; a null version would make every save a conflict.

## S10-GATE-C3
DECISION: (a)
RULE: An expected head of 0, like any integer below 1, is refused as a bad request.
WHY: No version 0 can exist, so 0 is a wrong input and not a stale head.
