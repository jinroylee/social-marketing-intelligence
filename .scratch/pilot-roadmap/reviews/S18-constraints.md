# S18 constraints (neutral; binding decisions of the plan gate)

- S18-Q1: Build the layout and camera by hand as SVG in repository modules, with one DOM element and an accessible name for each node. Fetch no library, load nothing from the network, and record the spike result and this engineering decision.
- S18-Q2: Add GC1 `POST /api/v1/graph/searches` as a command with a request ID and a source-free result `{status, search_id}`. This changes the S17 decision "no graph command route" and the S17 test E39.
- S18-Q3: Add GR1 `GET /api/v1/graph/searches/{search_id}` with the source-free header (created time, producer, method versions, query result ID, synthetic flag, saved filters).
- S18-Q4: On each freshness trigger, read the seed and each open branch again from the first page up to the applied page count under a new generation, and replace the old membership at once.
- S18-Q5: Use 24 open branches, 8 pages for each branch and for the seed, 2,000 held entity IDs, 2,000 held relationship IDs, list page 50 and camera scale 0.1 to 4. Keep geometry only in screen memory.
- S18-Q6: Register the two graph kinds into the shared `workspace.mjs` inspector through `registerInspectorKind`, and keep `workspace.mjs` free of graph imports.
- S18-Q7: After parity, `POST /knowledge/graph` returns 404, `GET /knowledge/graph` serves the new screen, and `GET /knowledge/graph/{id}` redirects (303) to `/knowledge/graph?search={id}` and serves no legacy view.
- S18-Q8: GC1 refuses `captured_from` and `captured_to` longer than 40 characters before the owner call.
- S18-Q9: For the listed test lines (`tests/test_decisions_commands.py:416-417`, `tests/test_graph_pages.py:1202-1218` and `:1416`, `tests/test_graph.py:230-288`, `:483-545`, `:599-650`), change only route calls, the text source and stated counts, keep owner assertions, weaken no assertion, and add one parity test for each retired page that compares every label, heading, field, control and empty state. Any other existing test line needs a new decision.
