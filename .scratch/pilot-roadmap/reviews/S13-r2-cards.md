# S13 review round 2 cards. Decide each. Short rules in ASD-STE100.

## S13-R2-C5 — May TR2 and TR4 show the approval request ID as free text?
Facts: a human types the request ID when they approve an assistant proposal (web form field or CLI option). The owner accepts any non-blank text of at most 200 characters. TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` copy it. AC4 lists `request_id` in `proposal_approval`, and E82 says TR2 equals the owner read. AC7 says the only free text in an S13 read is `purpose`, `search_queries` and `discovery.query`, and no path or non-app URL. Today: a request ID with a URL and a path shows both in TR2 and TR4. The input is real (a human types it). Severity is MINOR in both readings.
(a) Not a defect. The request ID is an identifier that the client chose. AC4 and E82 copy it as stored. State in AC7 that `proposal_approval.request_id` is also human-entered text.
(b) Defect. TR2 and TR4 show the value only in the closed identifier form, else null. Record it as a known issue in this round (rounds 2 and 3 correct only MAJOR findings).
Proposal: (b). AC7 is the stronger promise: no path or URL in a public read. It stays a known issue for a later ticket.
