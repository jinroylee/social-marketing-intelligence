## H5-G-Q1 — Other existing test lines that must change
Situation: New check stages (types, imports, coverage) change the order of stages. Two existing tests pin the old stage list or pick the pytest command by its position. They fail unless their expectations change. Only the integration stage-list edit is approved so far.
Requirement: "Add types, imports and coverage as named check stages, change only the stage list in the recorder and in the base test that pins it"
Options:
  (a) the Implementor may also edit the expectation lines of the two named tests (stage arrays, the pytest-command selection); each edit is listed exactly (file, lines, reason) for the owner's sign-off at close; nothing else in them changes;
  (b) no extra edits; the new stages are shaped so the old tests pass (for example coverage runs inside the pytest stage);
  (c) other: give the rule.
Proposal: Reviewer gap examination: ask. Orchestrator: (a), the edits follow from the approved stage change.
Checked facts:
  - tests/test_h1_integration.py selects the last recorded call as the pytest command; tests/test_h3_docs_freshness.py:1160 pins the old stage list.

## H5-G-Q2 — Lock isolation between worker databases
Situation: Each worker gets its own database. Database locks are then separate. But a query on the cluster-wide lock view still shows locks that other workers hold in their databases. An existing test helper shows this on purpose.
Requirement: "Run pytest in parallel with one test database for each worker."
Options:
  (a) require that each worker takes locks only in its own database and that lock observations are filtered to that database; do not promise that the cluster-wide view hides other workers;
  (b) require that no worker can see another worker's locks at all (needs one cluster for each worker);
  (c) other: give the rule.
Proposal: orchestrator: (a), the only rule that separate databases can meet.
Checked facts:
  - tests/foreign_advisory_support.py shows foreign-database lock rows through the cluster-wide view on purpose.

## H5-G-Q3 — New files that are not committed yet
Situation: The types check runs on the changed files only. A developer can add a new Python file under src/ or tools/ and run the check before staging it.
Requirement: "Run mypy … on the changed files only and fail when it reports any error in those files."
Options:
  (a) changed files include new untracked Python files under src/ and tools/; a type error in one fails the check;
  (b) only tracked changes count; the developer must stage new files first (document it).
Proposal: orchestrator: (a), a new file is the most likely place for a new error.
Checked facts:
  - The existing test-integrity guard already lists untracked paths.

## H5-G-Q4 — Files that were deleted
Situation: A change that only deletes a Python file is a changed file in Git, but nothing remains to type-check.
Requirement: "Run mypy … on the changed files only and fail when it reports any error in those files."
Options:
  (a) deleted paths are left out of the list; when no changed Python file remains, the types stage passes with a recorded count of 0 files;
  (b) refuse the run with a message that names the deleted path.
Proposal: orchestrator: (a), a deletion adds no type error.
