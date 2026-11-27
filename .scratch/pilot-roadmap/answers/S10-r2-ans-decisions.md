## S10-R2-Q1
DECISION: (a)
RULE: A shown post's date is its stored value only when that value is text; any other stored value (number, list, object or missing) is shown as null.
WHY: A non-text value is not a usable date, null is the honest "no date", and it never substitutes another date, so AC4 holds; it is a revision-free refinement of S10-R2-C1.
