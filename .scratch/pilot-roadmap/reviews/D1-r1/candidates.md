# D1 round 1 candidates

One merged candidate. No votes appear in this file.

# C1 — Concurrent common setup can fail at the new review-table step

Candidate ID: C1
Hunter ID: D1-R1-L1-1
Lens(es): L1
Tag: behaviour-change (C2 composition-order)
Proposed severity: MINOR
File: src/smi_ingestion/cli.py:224
Input: real operator command and installed pre-D1 schema; barrier controls scheduling only.
PRE-EXISTING: no for this common setup-command path. The unguarded review migrator itself existed before D1.

Lead baseline check: `git show 76d25560:src/smi_ingestion/cli.py` has no `app.reviews.migrate()` call in `migrate`; the part-A diff adds that call between preferences and runtime migrations. `git show 76d25560:src/smi_review/quality/store.py` and `git show 76d25560:src/smi_review/quality/schema.sql` confirm the unguarded underlying method/DDL predate D1. The new evidence is the newly added common-setup call on an otherwise installed pre-D1 schema, with the hunter's same-command-effect baseline control succeeding for both invocations. No other D1 migration instance exists. This candidate is not on the decided list, and its reported location is changed by D1. There are no duplicate hunter findings to merge.


- Class: `behaviour-change`, `C2 composition-order`.
- Proposed severity: **MINOR** (rare real operator overlap; a single retry succeeds).
- Location: `src/smi_ingestion/cli.py:224`.
- Expected: the guide section 2.2 (`docs/user-guide.md:69`) calls the migration idempotent, and AC1/E9 says a second run changes nothing. The dispatch explicitly includes running the setup beside a second migration. On the reading that both otherwise valid invocations retain the documented successful result, both return exit 0 and `{"status": "migrated"}`. **Intent caveat:** AC1/E9 states the second-run rule without expressly specifying simultaneous exit codes; it does not explicitly promise concurrent migration support. This candidate needs the review's interpretation of that boundary.
- Actual: on a fully installed pre-D1 schema whose two review tables do not yet exist, two `smi-ingest migrate` calls that reach the new review step together return one exit 0 and one exit 1 `database_error`. The real review migrator raises PostgreSQL `UniqueViolation`, SQLSTATE `23505`, while creating the absent review storage. A subsequent single invocation succeeds.
- Reachability: **real** documented operator command and installed pre-D1 schema. The probe adds a barrier immediately before the real `OperationalReviews.migrate` method to make an allowed interleaving deterministic; it does not replace its SQL or error handling. Two operators or terminals can produce this overlap without the barrier. No provider or external host is involved.
- All instances found: the one added CLI migration call at line 224, which invokes the two `CREATE TABLE IF NOT EXISTS` statements of `quality/schema.sql`. The reproduced state has both review tables absent. No other D1 production migration call is added.
- Baseline: `git show 76d25560:src/smi_ingestion/cli.py` confirms that the only absent step in this command is `app.reviews.migrate()`. The reproduction runs a control with exactly that call a no-op on an otherwise identical installed schema; both commands succeed. The underlying public review migrator already existed, but this failed overlap is newly reachable through the documented common setup command.
- Decided list: not listed.

Reproduction artifact: `OUT/test_l1_extra.py::test_two_documented_migrations_at_the_new_step`. It first runs the installed command without the review step, then runs two real CLI calls with the public review method synchronized, captures only fixed exception class/SQLSTATE, verifies a single retry, and runs the old-command-effect control in another fresh schema.

Command (with OUT expanded):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/7d7d28afde3e4be49163fc353177f987/dispatches/D1-r1-review/l1-concurrency-pytest-temp -q -s /Users/makinarocks/smi-h2/outputs/review/7d7d28afde3e4be49163fc353177f987/dispatches/D1-r1-review/test_l1_extra.py::test_two_documented_migrations_at_the_new_step
```

Literal relevant output, managed run `review-20261229220435-10318`:

```text
new_review_step_exit_codes=[0, 1]
new_review_step_outputs=[{"code": "database_error", "status": "failed"}, {"status": "migrated"}]
new_review_step_errors=[{"sqlstate": "23505", "type": "UniqueViolation"}]
new_review_step_single_retry={"status": "migrated"}
base_without_review_step_exit_codes=[0, 0]
base_without_review_step_outputs=[{"status": "migrated"}, {"status": "migrated"}]
base_without_review_step_errors=[]
base_without_review_step_single_retry=null
FAILED ::test_two_documented_migrations_at_the_new_step - assert [1, 0] == [0...
1 failed, 1 warning in 3.38s
```

