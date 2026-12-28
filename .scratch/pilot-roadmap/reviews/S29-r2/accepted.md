# S29 round 2 accepted findings (reviews/S29-r2/)

Source: the focused Validator check of the round 1 corrections (reviews/S29-r1check/validator-vote.md; code head b6640b6e). Decision S29-D10 (reviews/S29-constraints.md) applies the partial-correction rule of REVIEW.md. The correction instructions are in reviews/S29-r2/validator-vote.md (same file; read findings S29-R1K-1 and S29-R1K-2).

| ID | Severity | Result |
|---|---|---|
| S29-R1K-1 | PARTIAL of accepted C1 (BLOCKER by the tally; the Validator says MINOR for the remaining instance) | fix: in `reread`, do not give the envelope of an answer to `shorten` when `take` did not apply that answer (an ignored older answer, 200 or `withheld`, must not clear the newer values); the event page has the same path |
| S29-R1K-2 | MINOR (freshness, same function) | fix: in `reread`, after the read, apply a governed body only while the view has a lease and the deadline of the body has not passed; else start the read of the view again, as line 515 does; also the order (newer answer `withheld`, then the older body arrives) |

Class rule: fix every instance of the class in `reread` and the same shape on the event page and the list; list each in the report. Validator correction instructions are consistent with the Answerer decisions and S29-D1 to S29-D10. No other change.
