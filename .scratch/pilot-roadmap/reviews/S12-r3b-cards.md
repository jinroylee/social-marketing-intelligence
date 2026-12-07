# S12 cards before one more correction round (the step-back changes the method). Decide each. Short rules in ASD-STE100.
Context: three rounds found new inputs that break the 1 MiB reply cap. The new method: one byte budget for every reply of this ticket's reads, and an admission check in every command, with one property test over all of them.

## S12-R3-B1 — A stored value whose reply cannot fit
Facts: after the admission check, only old or hand-edited stored data can make a reply too large.
(a) The read answers HTTP 200 and shows the too-large item or object as unreadable (the same shape as other unreadable stored values). No read answers HTTP 500 for size.
(b) Keep HTTP 500 for such data.
Proposal: (a).

## S12-R3-B2 — The page cursor of the comparison and shortlist reads
Facts: the reads accept a cursor from 0 to 99. A frozen comparison can hold more than 100 candidates, so the read refuses its own `next_cursor`.
(a) Accept a cursor from 0 to 2,147,483,647, the same domain as the other paged reads. Only a current comparison stays limited to 100 candidates.
(b) Limit a frozen comparison to 100 candidates.
Proposal: (a). (b) changes old behaviour that the module keeps.

## S12-R3-B3 — The regeneration offer read has uncapped lists
Facts: the offer read lists every succeeded interpretation and every action, with no limit.
(a) List the 20 newest of each, with a count and a "truncated" flag (the same pattern as the exact brief read).
(b) Add paging to the offer read.
Proposal: (a).
