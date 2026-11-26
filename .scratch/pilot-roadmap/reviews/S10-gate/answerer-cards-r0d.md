## S10-M1 — Size bound for text values (follow-up to S10-G13)
Situation: your G13 rule cuts text values at a fixed length with a truncated flag, but gives no length, no flag shape and no list of cut values. The detail lists (briefs, comparisons, shortlists) have no count limit. The response bound is 1 MiB (src/smi_review/api/contracts.py:15).
Options: (a) every source and human text value is cut at 2,000 characters; each object with a cut value carries `truncated_fields: [<key>, ...]`; a response still over 1 MiB keeps the 500 `response_too_large`; (b) same with 500 characters, so a full index page (limit 100) stays under 1 MiB in the worst case; (c) cut only source values (observed value and locator); human brief text stays exact.
Proposal: Implementor: (a).
Earlier decision: S10-G12: the human basis shows the exact brief criteria. S10-G13: results are byte-bounded.

## S10-M2 — Campaign total on the index
Situation: the old home page shows "Your campaigns N" (src/smi_review/views.py:132). The paged index has no total. The parity list does not cover it.
Options: (a) drop the count and state it in the docs next to the dropped dataset panel; (b) add a source-free `campaign_count` to the index data.
Proposal: Implementor: (a).
Earlier decision: S10-G22: the dataset panel is dropped on purpose.

## S10-M3 — Members after the first 100
Situation: for a cut-off candidate, members 101 and later are never read. Their content-free retention and synthetic state could still feed the existing body purge and the synthetic check.
Options: (a) yes: the purge and the synthetic check use every support row, with no value read; a retention loss on member 101 purges the body, and a synthetic member 101 withholds the selection; (b) no: only the 100 returned members count.
Proposal: Implementor: (a).
Earlier decision: S10-G2: a truncated list withholds the body. S10-G8: a selection with a synthetic member is withheld as a whole.
