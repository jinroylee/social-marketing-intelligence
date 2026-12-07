# S12 review round 2 card. Decide. Short rules in ASD-STE100.

## S12-R2-C2 — Page size must follow the bytes, not the item count
Facts: the comparison read and the shortlist read page 1 to 23 items (default 20), and the rule from round 1 says each page stays at or below 1 MiB. A page still goes over (HTTP 500) in two admitted cases: criteria text made of control characters (each costs 6 bytes in JSON), and a selected model interpretation that adds up to 20 criteria with IDs up to about 550 characters. Two reviewers reproduced both.
(a) A page holds at most `limit` items and also stops before it would pass the byte cap; the next page continues from there. A page always holds at least one item. The reply keeps `next_cursor` for the rest. No bound on text changes.
(b) Lower the maximum page size to a small fixed number (for example 5).
(c) Refuse control characters in brief text at the write, and cap generated criteria IDs.
Proposal: (a). It covers both cases and every future one.
