## H5-B4 — How each worker gets its own database
Situation: AC2 gives each pytest worker its own database. The contract names tests/conftest.py. The tests/conftest.py file exists at the base and is protected; the Implementor request forbade it. Direct callers (`uv run --locked pytest -n N`) must also get per-worker databases (row R25).
Requirement: "Run pytest in parallel with one test database for each worker."
Options:
  (a) edit tests/conftest.py: derive `<database>_<worker id>` before the DSN read and add a session fixture that creates and drops the database;
  (b) add a new plugin file tests/worker_databases.py. tools/check.py loads it with `-p`; for direct `pytest -n` callers the pyproject `[tool.pytest.ini_options]` gets `pythonpath = ["tests"]` and `addopts = ["-p", "worker_databases"]`. No existing test file changes;
  (c) the same plugin, loaded by tools/check.py only; a direct `pytest -n N` shares one database (R25 not met).
Proposal: orchestrator: (b). It edits no existing test file and meets R25. The pyproject edit joins the protected sign-off list.
Checked facts: pyproject.toml tool.pytest is a protected subtree; tests/conftest.py reads the DSN at line 19.

## H5-B6 — Test helpers that emit the old 7-stage list
Situation: AC11 changes the recorded stage list from 7 to 10 stages. Two existing test helpers print the old list for fake check runs: tests/h1_support.py line 94 (`child_script`, used about 21 times) and tests/test_h1_round6.py line 247. The recorder (tools/h1/evidence.py) then rejects those frames and about 21 recorder tests fail (AC13).
Requirement: "change only the stage list in the recorder and in the base test that pins it" (H5-G-Q1 allowed the two named test files; these two are not named).
Options:
  (a) the Implementor may edit exactly those two lines: the stage tuple becomes the AC11 10-stage tuple, the new stages print nothing extra; each edit is listed (file, line, reason) for the owner's sign-off at close;
  (b) the recorder accepts both the old 7-stage and the new 10-stage list (a protected-tool change that weakens the frame check);
  (c) other: give the rule.
Proposal: orchestrator: (a), the smallest edit and it keeps the recorder strict.
Checked facts: evidence.py line 39 and line 66 require the exact STAGES order.
