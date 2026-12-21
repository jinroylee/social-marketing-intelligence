# S18-r1 decisions (Answerer)

## S18-R1-C7
DECISION: a
RULE: A `not_found` answer with the retry kind `same-read` shows the `retry` control, like every other `same-read` code, with no exception for `not_found`.
WHY: Both controls do the same header read, so one rule with no exception is simpler for users and maintainers and stays true to S18-G16.
