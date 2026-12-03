## S17-E12
DECISION: a
RULE: Keep the rule that the root is not an item, and change the test row so that the 5,000-character caption belongs to a node returned at hop 1, whose page is larger than the limit and shows "bytes reached".
WHY: This matches the installed whole-graph read, still tests the oversize page, and leaves the other rows unchanged.

## S17-E16
DECISION: a
RULE: Move the 401-digit stored number from row E16 to row E17, with the result "invalid_graph_cursor", no error and no row shown.
WHY: The value is readable but has the wrong shape, and keeping the input still tests that case.
