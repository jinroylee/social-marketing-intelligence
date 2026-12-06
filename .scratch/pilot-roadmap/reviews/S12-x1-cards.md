# S12 round-0 card (conflict between three decided points). Decide. Short rules in ASD-STE100.

## S12-X1 — The exact brief read cuts a long original input
Facts:
- Decision S12-Q3: the brief field `original_input` may have up to 20,000 code points. Every other brief text field has a bound of 2,000 code points or less. An exact brief read must stay at or below 1 MiB.
- Decision S12-Q9: every source-free read cuts text to 2,000 code points and marks the cut value as truncated.
- The exact brief read (`GET /api/v1/briefs/{id}`) is a source-free read.
- Spec acceptance S12-A01: "reopen the exact saved inputs after restart".
- So an `original_input` of 2,001 to 20,000 code points comes back cut in the exact brief read, and A01 fails for that one field. The 20,000 bound times the other bounds still keeps the whole read below about 800 KB.
Options:
  (a) The exact brief read returns the full `original_input` (up to 20,000 code points) with no cut. The cut rule of S12-Q9 applies to every other text. The read stays below 1 MiB.
  (b) Keep the cut and the truncated mark for `original_input`. A person can see the full text only on the screen that edits it.
  (c) Lower the bound of `original_input` to 2,000 code points, so that nothing is cut.
Proposal: (a). It keeps A01 for the one field that the person typed in full, and the size stays bounded.
