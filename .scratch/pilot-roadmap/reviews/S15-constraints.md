# S15 constraints (neutral; binding decisions of the plan gate)

- S15-Q1: The model input of a turn holds only the selected prior human questions, labelled as human statements, and their answer IDs, with no prior finding value, and the allowed output stays the turn's own support.
- S15-Q2: Select context by the recorded automatic rule (newest max_context_turns prior turns, cancelled turns omitted, byte bound applied newest first, older turns counted), record each examined turn with its disposition and reason, and let the user inspect this per turn.
- S15-Q3: A conversation expires retention_days after its last activity (create, send, prepare or draft save), and a draft expires draft_retention_days after its last save; a read is not activity.
- S15-Q4: Deletion or expiry removes all conversation prose and the question text of each turn answer, keeps a prose-free row so an exact retry stays exact, and keeps answer status, support IDs, cost and journeys.
- S15-Q5: Reads withhold expired rows by database time and never write, and each conversation command and the CLI command `expire-conversations` remove all expired rows, not only those of the current conversation.
- S15-Q6: Use a `[conversations]` section with the five listed keys and ranges, all required and without defaults, disable persistence when the section is absent, and enforce 500 turns per conversation, 120 characters per title and 4,000 bytes per input and draft.
- S15-Q7: "Send" accepts the turn and returns its receipt, "prepare" makes the answer at most once, "cancel" stops a turn only before preparation starts, and after a reload a turn whose preparation started shows the unknown state and offers no second prepare.
- S15-Q8: After parity tests pass, the old question form POST returns 404, the old question and answer page addresses serve the new screen (thread list and standalone answer), and the old English views are removed.
- S15-Q9: The user chooses "include synthetic" once when a conversation is created (default no), the choice cannot change later, and every turn of that conversation uses it.
- S15-Q11: A conversation takes an optional title at creation, the thread list shows the first question when there is no title, and there is no rename command.
- S15-L: Lane is full.
- S15-Q10: The existing-test lines in the contract Risk flags may change under this rule: only the route calls, the text source and the stated counts change; the owner assertions stay and no assertion becomes weaker; one parity test for each retired page; the stub DOM helper gets new features without a change of existing behaviour.
