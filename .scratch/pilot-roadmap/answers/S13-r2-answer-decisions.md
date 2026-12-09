# S13 review round 2 Answerer decision

## S13-R2-C5
DECISION: (b). Same direction as S13-G22 and S13-R1-C56; AC7 does not change.
RULE: Record a known issue (MINOR, no fix in this round): TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` must show the value only in the closed identifier form and null for any other text, and E82 then holds for values in that form.
WHY: AC7 is the stronger promise to the public, and a narrow output is easier to widen later than to narrow.
