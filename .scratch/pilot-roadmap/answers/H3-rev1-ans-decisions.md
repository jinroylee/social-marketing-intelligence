## H3-A
DECISION: b
RULE: Accept a command target only when its target module directly defines the function.
WHY: This satisfies the stated requirement without accepting targets that may not be functions.

## H3-B
DECISION: Recognize choices only within their full command path.
RULE: For each parser without subcommands, accept its first positional choices only after the command path leading to that parser.
WHY: This preserves valid nested usage while keeping incomplete command paths invalid.
