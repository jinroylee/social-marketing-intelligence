## H5-A7-Q1
DECISION: (b)
RULE: The ingestion-to-monitoring contract checks direct imports only, covers all ingestion modules with no ignored edge, and all other contracts stay indirect-aware.
WHY: The docs sentence is about what ingestion imports itself, and the exception list of H5-Q10 stays at two.

## H5-A7-Q2
DECISION: (b)
RULE: The ReviewApp module must not import the configuration parser module or the configuration CLI adapters module; other configuration modules are not forbidden by this contract.
WHY: It checks the sentence as written and does not add a wider rule that nobody stated.

## H5-A7-Q3
DECISION: (a)
RULE: Add a contract that the task schedules package must not import the other task modules, with type-checking imports excluded.
WHY: It checks the real property behind the sentence, and it holds today.

## H5-A7-Q4
DECISION: (a); this narrows earlier decision H5-Q10 for this one statement.
RULE: Write no contract for the tasks public seam statement, keep it as a review rule, change no product module, and record in the docs that this statement is not enforced by the import check.
WHY: The check cannot see a single method, and a product module split is outside this ticket.
