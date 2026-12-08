# S12 parity Answerer decisions, set 2

## S12-P4
DECISION: (a), and the read also returns the suggested topics and markers.
RULE: The S12-P1 read returns, for the chosen catalog (the default when none is chosen), the brands (ID, name), the products (ID, name, brand, specificity) and the suggested topics and markers, each list capped at 50 with a count and a "truncated" flag; the form offers them by name, says when a list is truncated, keeps typed entry, and starts with the old starting document (the first brand, its first product, one required relevance criterion).
WHY: Parity with the old form for all suggested criterion values; a paged read is easy to add later if catalogs grow past 50.
