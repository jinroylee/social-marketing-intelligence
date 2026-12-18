# S16 plan-gate decisions (Answerer)
## S16-Q1
DECISION: a
RULE: The save command stores settings only, never changes the mode, and is refused while the schedule is live; a separate command with an explicit confirmation changes the mode between live and offline.
WHY: Saving grants no live authority, and activation stays an explicit recorded operator command.
## S16-Q2
DECISION: a
RULE: Keep the human operator command "Acknowledge due tasks" on the screen.
WHY: Parity with the legacy form, and servers without the runtime need it.
## S16-Q3
DECISION: a
RULE: Store the request ID and its digest in two nullable columns with a partial unique index on the existing schedule configuration table, so an exact replay returns the first result.
WHY: Exact retries without a new business table.
## S16-Q4
DECISION: a
RULE: The save command refuses a document above 262,144 encoded bytes, and a larger stored document reads as "unreadable".
WHY: One simple, predictable bound.
## S16-Q5
DECISION: a
RULE: Treat the task lineage inspector opened from an occurrence as the source-dependent view of S16-A06, and run the unsafe-text check on it.
WHY: It is the view that shows source-derived text, and no new capture values are needed.
## S16-Q6
DECISION: a
RULE: The browser asks for confirmation when the user leaves a form that has unsaved edits.
WHY: It prevents lost input at low cost.
## S16-Q7
DECISION: a
RULE: The three owner reads give a field-level "unreadable" value for each damaged field and show all other fields normally.
WHY: One damaged field must not hide the rest of the panel.
## S16-Q8
DECISION: a
RULE: Edit keywords as rows (key, query, subject IDs one per line), and show no add control when there are 10 rows.
WHY: Operators do not edit raw JSON, and the limit of ten is visible.
## S16-Q9
DECISION: a
RULE: The owner read adds an occurrence count and a configuration count, and the new read reports a truncated flag when a list is cut.
WHY: The operator knows when more exists.
## S16-Q10
DECISION: approve the rule
RULE: For the listed test lines, change only route calls, the text source and stated counts, keep owner assertions, weaken no assertion, and add one parity test for each retired page that compares every label, heading, field, control and empty state.
WHY: Same rule as S15-Q10.
## S16-Q11
DECISION: a
RULE: For a body string with NUL or a lone surrogate, the error reason stays empty as on the S12 and S14 routes, and the screen shows its generic localized error and keeps the input.
WHY: Consistent with earlier routes, and the case is rare.
## S16-Q12
DECISION: a
RULE: For a stopped or stale runtime, show the stale state, each component value as "last recorded" with its recorded time, and no next due time.
WHY: Old values must never look current.
## S16-Q13
DECISION: a
RULE: After parity tests pass, `GET /schedules` serves the new screen and the legacy POST routes return 404.
WHY: Existing links stay valid, as in S15-Q8.
