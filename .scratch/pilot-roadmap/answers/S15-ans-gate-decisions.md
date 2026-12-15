# S15 plan-gate decisions (Answerer)
## S15-Q1
DECISION: a
RULE: The model input of a turn holds only the selected prior human questions, labelled as human statements, and their answer IDs, with no prior finding value, and the allowed output stays the turn's own support.
WHY: Follow-ups keep their meaning, prior prose stays a human claim, and one withdrawal does not hide later turns.

## S15-Q2
DECISION: a
RULE: Select context by the recorded automatic rule (newest max_context_turns prior turns, cancelled turns omitted, byte bound applied newest first, older turns counted), record each examined turn with its disposition and reason, and let the user inspect this per turn.
WHY: Selection and omission are explicit and visible; a human override can come later if users ask.

## S15-Q3
DECISION: a
RULE: A conversation expires retention_days after its last activity (create, send, prepare or draft save), and a draft expires draft_retention_days after its last save; a read is not activity.
WHY: Active threads do not vanish mid-use, and idle prose still ends at a configured time.

## S15-Q4
DECISION: a
RULE: Deletion or expiry removes all conversation prose and the question text of each turn answer, keeps a prose-free row so an exact retry stays exact, and keeps answer status, support IDs, cost and journeys.
WHY: No deleted prose survives in readable form, and journeys and cost records stay intact; the digest is an accepted known limit.

## S15-Q5
DECISION: a
RULE: Reads withhold expired rows by database time and never write, and each conversation command and the CLI command `expire-conversations` remove all expired rows, not only those of the current conversation.
WHY: Smallest complete behaviour for the pilot; a maintenance-loop stage can come later.

## S15-Q6
DECISION: a
RULE: Use a `[conversations]` section with the five listed keys and ranges, all required and without defaults, disable persistence when the section is absent, and enforce 500 turns per conversation, 120 characters per title and 4,000 bytes per input and draft.
WHY: The requirement forbids an invented retention duration, and an absent section keeps persistence off.

## S15-Q7
DECISION: a
RULE: "Send" accepts the turn and returns its receipt, "prepare" makes the answer at most once, "cancel" stops a turn only before preparation starts, and after a reload a turn whose preparation started shows the unknown state and offers no second prepare.
WHY: It matches the send-before-prepare requirement and never makes a second model call.

## S15-Q8
DECISION: a
RULE: After parity tests pass, the old question form POST returns 404, the old question and answer page addresses serve the new screen (thread list and standalone answer), and the old English views are removed.
WHY: Existing links stay valid, and there is one maintained path.

## S15-Q9
DECISION: a
RULE: The user chooses "include synthetic" once when a conversation is created (default no), the choice cannot change later, and every turn of that conversation uses it.
WHY: It keeps the old form's control and matches the per-journey synthetic choice of S14.

## S15-Q11
DECISION: a
RULE: A conversation takes an optional title at creation, the thread list shows the first question when there is no title, and there is no rename command.
WHY: Smallest useful behaviour; rename is easy to add later.
