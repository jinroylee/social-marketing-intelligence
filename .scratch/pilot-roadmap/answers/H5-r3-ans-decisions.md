## H5-C5
DECISION: (a); this adds one path-scoped entry to the per-file baseline of earlier decision H5-Q3.
RULE: Ignore only the assert rule and the subprocess-call rule of the security set for all test files through one path-scoped entry, keep product and tools code fully checked, fix every other finding in new tests in the code, and record the entry in the developer guide.
WHY: Asserts and child runs are how tests work, so these two findings are not problems in tests; a per-file list would grow with every later ticket.
