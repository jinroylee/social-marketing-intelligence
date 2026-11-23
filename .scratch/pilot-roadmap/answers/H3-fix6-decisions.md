# H3 fix6 — coordinator decisions on the Implementor's questions (method already decided by the owner: Acorn)

- Q1: option A. Add the small updateContext plugin to the Node script (constraint 49). Rows `?.return`, `?.typeof`, `?.in`; a test that plain Acorn still rejects the text. Do not use B or C.
- Q2: option A. Move `this.#in` into its own test with a class fixture and the same expected finding.
- Q3: adapt the eight `js_tokens` rows to assert on `scan.js_facts` as you proposed (string facts only, same sources, same depths and the ratio <= 3, perf_counter timing).
- Q4: option A (R159, constraint 49). Every string literal and every property counts wherever it stands. The two adapted rows list the inner strings too.
- Your information items (`x + +'gone_'`, assignment, quoted key `'code'` as a slot, block label) follow JavaScript and the Python `leaves` grammar: accepted, no row needed. Report them in the summary as behaviour changes.
