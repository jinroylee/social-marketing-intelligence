# S12 Answerer decisions before the step-back correction round

## S12-R3-B1
DECISION: (a).
RULE: When a stored item or object cannot fit in the reply byte budget, the read answers HTTP 200 and shows that item or object as unreadable in the same shape as other unreadable stored values, and no S12 read answers HTTP 500 for size.
WHY: A person can still open the rest of the record, and old or hand-edited data must not break a page.

## S12-R3-B2
DECISION: (a).
RULE: The comparison and shortlist reads accept a cursor from 0 to 2,147,483,647, the same domain as the other paged reads, and only a current comparison stays limited to 100 candidates.
WHY: A read must always accept its own `next_cursor`, and the old frozen-comparison behaviour stays.

## S12-R3-B3
DECISION: (a).
RULE: The regeneration offer read lists the 20 newest succeeded interpretations and the 20 newest actions, newest first, each list with a count of all entries and a "truncated" flag when it lists fewer.
WHY: Same pattern as the exact brief read; paging is easy to add later if people need it.
