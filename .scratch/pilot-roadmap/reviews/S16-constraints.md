# S16 constraints (neutral; binding decisions of the plan gate)

- S16-Q1: The save command stores settings only, never changes the mode, and is refused while the schedule is live; a separate command with an explicit confirmation changes the mode between live and offline.
- S16-Q2: Keep the human operator command "Acknowledge due tasks" on the screen.
- S16-Q3: Store the request ID and its digest in two nullable columns with a partial unique index on the existing schedule configuration table, so an exact replay returns the first result.
- S16-Q4: The save command refuses a document above 262,144 encoded bytes, and a larger stored document reads as "unreadable".
- S16-Q5: Treat the task lineage inspector opened from an occurrence as the source-dependent view of S16-A06, and run the unsafe-text check on it.
- S16-Q6: The browser asks for confirmation when the user leaves a form that has unsaved edits.
- S16-Q7: The three owner reads give a field-level "unreadable" value for each damaged field and show all other fields normally.
- S16-Q8: Edit keywords as rows (key, query, subject IDs one per line), and show no add control when there are 10 rows.
- S16-Q9: The owner read adds an occurrence count and a configuration count, and the new read reports a truncated flag when a list is cut.
- S16-Q10: For the listed test lines, change only route calls, the text source and stated counts, keep owner assertions, weaken no assertion, and add one parity test for each retired page that compares every label, heading, field, control and empty state.
- S16-Q11: For a body string with NUL or a lone surrogate, the error reason stays empty as on the S12 and S14 routes, and the screen shows its generic localized error and keeps the input.
- S16-Q12: For a stopped or stale runtime, show the stale state, each component value as "last recorded" with its recorded time, and no next due time.
- S16-Q13: After parity tests pass, `GET /schedules` serves the new screen and the legacy POST routes return 404.
- S16-L: Lane is full.
- S16-Q10b (coordinator, under the owner's delegation of 2026-12-13): the existing-test lines in the contract Risk flags may change only under rule S16-Q10; any other existing-test line needs a QUESTION first with the file and lines.
