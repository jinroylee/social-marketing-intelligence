## H5-C5 — Ruff security rules and new test files
Situation: AC5 turns on the ruff rule set S (security) for src, tests and tools. Existing files get a baseline of ignores; the rule is "fail on new problems only". Every new pytest file then fails: each `assert` is S101 and each `subprocess.run([...])` is S603. The two new H5 test files alone have 119 S101 and 12 S603 findings. AC5 ("ruff check src tests tools exits 0") and AC13 ("tests for every row", which need real child runs) cannot both hold for any new test file, now and in later tickets.
Requirement: "fail on new problems only" for the standard static tools.
Options:
  (a) one path-scoped entry `"tests/**/*.py" = ["S101", "S603"]` (pytest asserts, subprocess children in tests) beside the base baseline; product and tools code stay fully checked; recorded in docs/development.md;
  (b) per-file entries for the new H5 test files only; the baseline grows with every new test file;
  (c) write new tests without `assert` and without `subprocess` (not possible for the rows that need real child runs).
Proposal: orchestrator: (a). S101 and S603 in tests are the normal pattern; the rule still protects src and tools.
Checked facts: S105, S607, SIM300, B018 and F401 findings in the new tests are fixed in the code, not ignored.
