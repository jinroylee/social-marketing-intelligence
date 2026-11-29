# C3 vote (claude-2)

Vote: NOT REAL. Severity if real: MINOR (test gap only, no product behaviour hidden).

Evidence:
- The test matches the approved contract row word for word. H4-contract.md E24: "Real PostgreSQL, one parametrized test (H4-Q5):
  `SELECT (%s::jsonb)::text` and `SELECT %s::jsonb` for each tamper value ... PostgreSQL: the `::text` read returns a string
  for each value." tests/test_edge_cases_database.py:57-58 does exactly that. The contract cites H4-Q5 for this design, so
  the plan gate accepted this reading of "stores ... with SQL".
- H4-R0-4 ("every other tamper value keeps one exact expected result") is met by the jsonb decode: lines 60-76 give each
  non-depth-10000 value one exact result (ValueError for +/-5000 digits, DECODED[name] or depth 5000 otherwise). The
  `::text` check is an extra assertion the contract defines as "returns a string".
- The "new evidence" (a mutant returning 'null' passes) follows directly from the contract text "returns a string"; it
  is not new relative to the approved row, so the decided rule applies.
- Own probe: the gap hides no defect. scratch-vote-C3-claude-2/test_probe_c3.py builds the full tampered policy document
  for all 6 fields x 13 values, round-trips it through PostgreSQL `(%s::jsonb)::text` (the product path, reader.py:205),
  gives that text to readable_policy, and compares with the contract expectation (READABLE set):
    dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml --rootdir . -p conftest \
      -p no:cacheprovider -q -s <OUT>/scratch-vote-C3-claude-2/test_probe_c3.py
    bare 1e400 ::text len 401 10000
    cases 78 mismatches []
    1 passed, 1 warning in 0.84s
  The jsonb normalisation (1e400 -> 401-digit integer) is real, but readable_policy gives the contract result on the
  normalised text for every case, the same as on the raw text.
- A stronger test (store a row, read `o.policy::text`, call readable_policy) would be a nice-to-have, but no spec, contract
  or constraint text requires more than the approved E24 row, and no behaviour differs.

{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
