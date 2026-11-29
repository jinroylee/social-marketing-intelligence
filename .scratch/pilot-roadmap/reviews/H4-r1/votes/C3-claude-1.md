# C3 vote, claude-1

Vote: NOT REAL. Severity if it were real: MINOR (a test-strength gap only; it hides no product defect, see the probe).

Evidence:
- The facts are correct. `tests/test_edge_cases_database.py:57-58` casts a bound literal with no INSERT, and its only check on the `::text` read is `isinstance(text, str)`. A constant `'null'` would therefore pass. My probe prints `isinstance('null', str)` = True.
- That is the approved contract, word for word. Contract row E24: "Real PostgreSQL, one parametrized test (H4-Q5): `SELECT (%s::jsonb)::text` and `SELECT %s::jsonb` for each tamper value ... PostgreSQL: the `::text` read returns a string for each value." The row cites H4-Q5, so it is the approved way to meet "stores each tamper value with SQL". REVIEW.md defines a finding as a difference from "the spec, the approved contract or a documented interface". The code does not differ from the contract.
- H4-R0-4 ("only the deeply nested tamper value may either fail or return ... every other tamper value keeps one exact expected result") is about fail-or-return determinism. The test meets it: the `::text` read always returns, and the jsonb decode checks an exact value (`DECODED[name]`) or `ValueError` for every value except depth 10,000.
- The mutant is new only in form. It is a mutant of the test, not of the product. It shows the contracted assertion is weak, which the contract text already makes clear. It does not show a divergence from the contract.
- Nothing is masked. My own probe stores all 78 field x value policy documents in a real jsonb column, reads them back with `policy::text` (the product read form, reader.py:205), passes each one to `readable_policy`, and checks the contracted outcome with the repository's `tamper_read`:
  managed run review-20261129154027-39014 (source_sha bff051d), test file OUT/scratch-vote-C3-claude-1/test_c3_stored_read.py
  ```
  cases=78 ok=78 differs=[] errors=[]
  1e400 ::text len=401 head='10000'
  mutant 'null' passes isinstance(str): True
  .
  1 passed, 1 warning in 3.07s
  ```
  So the PostgreSQL-normalized text, including the 401-digit `1e400`, gives the contracted `readable_policy` result for every field and value.
- If the plan gate meant "stores" as "persists in a table column and reads it through the product loader" rather than the contract's bound `::jsonb` cast, that is a contract-scope question to raise at the gate. It is not a code defect at the review head.

{"candidate":"C3","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
