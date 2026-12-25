# S23-g1c decisions (Answerer)

## S23-G24b
DECISION: a (revises the state wording of S23-G24)
RULE: One failed engagement item gives component state `healthy` with a `failed` count of 1 and reason `runtime_item_failed` (or the owner code from `STORED_REASONS`), the volume step runs, `failing` stays only for a whole component failure, and E83 and the S23-G24 text say this.
WHY: The intent of S23-G24 stays (the failure is stored with its reason and volume still runs), and S23 must not change the S09 state rule or volume behaviour.
