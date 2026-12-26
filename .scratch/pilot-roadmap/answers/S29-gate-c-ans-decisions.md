# S29 plan-gate decisions, part C (Answerer)

## S29-Q20
DECISION: a
RULE: One inspector kind `outcome_link` serves tasks and alerts, NR2 fills it, the list opens it, and the address `/inbox/{id}` shows the same content and can be shared.
WHY: One read and one render function, and the inbox needs no monitoring reads.

## S29-Q21
DECISION: a
RULE: Email addresses are stored only in the preference version and shown in full only on the channel panel, and no other read, log, receipt or health value holds an address.
WHY: The person must see the complete recipient before activation, and the address stays in one place.
