## H4-Q4 — Product defects that the new generated tests find
Situation: The plan already found 2 small product defects with the new inputs: a question text "not Aster" still becomes a positive interest in Aster, and one JSON reader counts the minus sign in its 4,300-digit limit. More can appear.
Requirement: "Out of scope: ... new product behaviour" (H4 spec)
Options:
  (a) Record each as a known limit and a backlog line; the tests cover only the documented behaviour; no fix and no expected-failure marker in H4.
  (b) Fix small defects in H4.
  (c) Add expected-failure (xfail strict) tests.
Proposal: Implementor (a).
Earlier decision: none

## H4-Q5 — Database part of the stored-JSON tamper helper
Situation: The catalog row for tampered stored JSON asks for SQL on the real database. The helper can be shown with pure code only, or also with one small database test.
Requirement: "For each read that decodes stored JSON, tamper every field the same loader reads, with SQL on real PostgreSQL." (catalog C3 row 7)
Options:
  (a) One parametrized database test that stores each tamper value and shows the database read result (about 12 fast queries).
  (b) Pure code only; the database part is a known limit.
Proposal: Implementor (a).
Earlier decision: none

## H4-Q6 — Version of the new test tool
Situation: Hypothesis becomes a new locked development dependency.
Requirement: "Hypothesis is a locked development dependency (uv.lock)" (H4 spec, requirement 1)
Options:
  (a) Pin one exact version: the newest release at least two weeks old that passes the dependency audit.
  (b) A version range (the lock file still pins one exact version).
Proposal: Implementor (a), the same style as the other exact development pins.
Earlier decision: none
Checked facts:
  - hypothesis is not in uv.lock or pyproject.toml now (git grep).
