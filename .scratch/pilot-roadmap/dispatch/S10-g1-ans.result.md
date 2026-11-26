DONE
role: answerer
generation: (not given in the ticket)
dispatch_id: (not given in the ticket)
Cards decided: 4 (S10-GATE-P1 a, S10-GATE-C1 a, S10-GATE-C2 a, S10-GATE-C3 a)
Answer file: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/answers/S10-g1-ans-decisions.md
Differs from the Implementor's current code: S10-GATE-P1 is (a), not (b). The page must use and check each owner's time and expiry list.
Note on S10-GATE-P1: the card says "Earlier decision: none", but S10-Q5 (the checked time is the owner's database time) and S10-G26 (the router takes "now" from the same database transaction) apply. Option (a) agrees with both. I gave no rule for how several owners' times are composed into one; if the requirement text does not fix that, it needs a card.
Requirement wording that changes: S10-GATE-C1 replaces the five state names with the four stored names. S10-GATE-C2 narrows "null values when no valid row" to "no row" for the version.
Note: the ticket S10-g1-ans.txt has no `generation:` or `dispatch_id:` line, so I did not invent values.
