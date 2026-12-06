# S12 round-0 Answerer decision

## S12-X1
DECISION: (a). This revises S12-Q9 for one field only; S12-Q3 does not change.
RULE: The exact brief read (`GET /api/v1/briefs/{id}`) returns `original_input` in full (up to 20,000 code points) with no cut and no truncated mark, and the S12-Q9 cut rule applies to all other text.
WHY: A01 requires the exact saved inputs, and the read stays bounded below 1 MiB.
