# S13 contract-gap cards, set 3. Decide. Short rules in ASD-STE100. At most 4 lines in your answer.

## S13-G12 — "Resumable" for a waiting task that a live worker already holds
Facts: a task waits for a retryable reason (for example the provider is still pending). A worker has already resumed it and is paused before its next step, so the stored status is still "waiting". One rule says "resumable is true for a retryable reason". Another rule says "resumable is false when a worker runs the task".
(a) true: it follows from the retryable reason alone.
(b) false: a task that a live worker holds is not resumable; nobody else may resume it.
Proposal: (b).
