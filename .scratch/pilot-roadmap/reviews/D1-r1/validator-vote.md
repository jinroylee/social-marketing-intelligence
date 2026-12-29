# D1 round 1 — Validator vote

## Activation
- pwd: `/Users/makinarocks/smi-h2/sources/validator/02f751569d98471fb7adad1d04e8d19b/tree`
- HEAD: `59c0d3a84d93cb570504b75f85a1b6423eea1411` (equal to the pinned SHA); branch: empty (detached)

## C1 — Concurrent common setup can fail at the new review-table step

**Vote: NOT REAL** (own_repro=true). The observed behaviour is true, but no binding text requires another result. Severity if the tally overrules this vote: **MINOR**.

### What I reproduced
Real `smi_ingestion.cli.main([... 'migrate'])` in separate processes. "Base" is a `git archive` of 76d25560 in `OUT/base`. The probe tells the exception; it replaces no product logic.
Managed run `validator-20261229221438-99552`, scripts `OUT/probe/probe.py` and `one.py`:

```text
HELD base cmd, base-installed: review tables before=[] blocked=False result=(0, migrated) retry=(0, migrated)
HELD head cmd, base-installed: review tables before=[] blocked=True result=(1, database_error | UniqueViolation 23505 smi_review/quality/store.py:migrate) retry=(0, migrated), both review tables exist after
base cmd, EMPTY: exit pairs={(0, 1): 6}  errors={UniqueViolation 23505 smi_ingestion/db.py:migrate: 6}  single retry exit={0: 6}
head cmd, EMPTY: exit pairs={(0, 1): 6}  errors={UniqueViolation 23505 smi_ingestion/db.py:migrate: 6}  single retry exit={0: 6}
base cmd, installed by base: exit pairs={(0, 0): 6}
head cmd, installed by base (review tables absent): exit pairs={(0, 1): 2, (0, 0): 4}  errors={UniqueViolation 23505 smi_review/quality/store.py:migrate: 2}  single retry exit={0: 2}
head cmd, installed by head: exit pairs={(0, 0): 6}
```
HELD: a second session holds the uncommitted review DDL while the command runs, then commits. In the other rows the two processes only have a common start time, with no barrier inside the command.

### The facts that the request asks for
1. **Base, EMPTY schema**: the same overlap fails in 6 of 6 trials, with the same SQLSTATE 23505, the same `database_error` and the same recovery by one retry. It fails at the FIRST step (`Database.migrate`). Head does the same.
2. **Base, fully installed schema**: the overlap succeeds, 6 of 6. Head on a schema that head installed: also 6 of 6.
3. **Other steps with the property**: two callers started one step together with the earlier steps complete (6 trials for each step). `ingestion`, `graph`, `campaigns`, `monitoring`, `tasks`, `enrichment`, `conversations`, `preferences`, `reviews`, `runtime` and `notifications` each gave one `UniqueViolation 23505` in 6 of 6 trials. Only `costs` did not fail, because `tasks` already installs its tables. With all tables present, no step failed. No migrator takes a migration lock. Thus the property is that of `CREATE TABLE IF NOT EXISTS` for an absent table, and of each step that adds a table.
4. **Worse or wider?** D1 changes neither the review DDL nor its migrator. It adds one instance to an existing class: the first migration after the upgrade from a pre-D1 schema can now collide, where the base command could not. This window closes when the review tables exist. The failure has the same kind and the same recovery as at base. On first setup D1 changes nothing: the overlap already failed at an earlier step. No data loss or partial table was seen.
5. **Does a D1 criterion or a document name it?** No.
   - AC1: "A second run changes nothing." E9: "The command two times | The schema and all rows are equal **after the second run**". This is sequential, and it passes (E1, E2, E7 to E10: `6 passed`, run `validator-20261229221759-27220`).
   - AC1 on the result: "The output stays `{"status": "migrated"}`"; E1 gives the input: one command on an empty schema.
   - Guide 2.2: "The migration is idempotent." Base has the same sentence at `docs/user-guide.md:69`, where the overlap on an empty schema already failed. Idempotent means that a repeat has no more effect. It does not promise two simultaneous successes.
   - A search of `docs`, `README.md`, `GLOSSARY.md` and the `AGENTS.md` files found no sentence that connects migration with concurrent use. No test runs two migrations together.
   - Constraint D1-G8: "D1 adds only the review tables to what the installed command does." The new call does this, in the same way as its neighbours.

### Reason for the vote and the severity
REVIEW.md defines a finding as a difference from what "the spec, the approved contract or a documented interface requires". Here there is no such requirement; the candidate's own intent caveat says the same. I do not vote PRODUCT DECISION, because the D1 texts do not have two readings on this point: they do not speak of simultaneous runs. Support for simultaneous migrations would be a new requirement for the complete command.
If it is accepted, it is MINOR: no acceptance criterion or row fails, and the input is reachable but rare (real command, two terminals, first migration after the upgrade), not synthetic. One retry recovers.

### CORRECTION INSTRUCTION (use only if C1 is accepted)
No contract row or constraint gives this behaviour, so the acceptance decision itself must supply the requirement. The text below is the smallest scope that agrees with the contract.
- **Behaviour**: when two callers run `OperationalReviews.migrate()` (`src/smi_review/quality/store.py:141`) together on a schema with no review tables, both return with no exception, and both tables exist. The output stays `{"status": "migrated"}`, and E1, E2 and E7 to E11 stay true.
- **Failing test first**: `test_c1_two_callers_install_the_review_tables_together` in `tests/test_d1_setup.py`, with its fixtures `workspace` and `before_d1`.
  - Input: call `before_d1(workspace)`. Make two applications with `workspace.app()`. Two threads wait at one `threading.Barrier(2)`, then each calls `app.reviews.migrate()`. Collect the exceptions.
  - Expected: no exception; `tables(workspace) >= REVIEW_TABLES`; a later `workspace.ok('migrate') == {'status': 'migrated'}`.
  - Before the correction: one `psycopg.errors.UniqueViolation`. My equivalent probe gave this in 12 of 12 trials. Because it is a race, repeat it on some fresh schemas, or prove the red state more than one time.
  - Do not use a session that holds the raw DDL as the test: it does not take the lock, so the test would fail after a correct change also.
- **Non-binding method**: in `OperationalReviews.migrate`, take a `pg_advisory_xact_lock` on the same connection before the unchanged DDL. The key must identify the schema and the review migration, not only the workspace, because the tables are per schema. Probe `OUT/probe/lock.py`: installed method 12 ok and 12 `UniqueViolation`; with the lock 24 ok. Do not catch and hide `UniqueViolation`.
- **Scope limits**: do not change a `schema.sql` file, an `AGENTS.md` file, an existing test, the CLI error codes or the order of the steps. A change of SQL or of `AGENTS.md` makes the lane full.
- **Root cause and layers**: this is one class with 11 of the 12 steps of the command. The instruction corrects the one instance that D1 adds. It does NOT make two simultaneous first setups succeed: they still fail at `Database.migrate`, as at base. One lock around all steps in `src/smi_ingestion/cli.py` would correct the class, but it changes installed behaviour outside D1. That is non-binding and belongs to a separate ticket.
- **Covers**: C1 only.

## Limits
- I judged C1, the only candidate. This is not a full check of the other criteria. I did not run the full suite, as the request says.
- The rate 2 of 6 for the overlap with no barrier is from a common start time on this computer. It is not an estimate for real use.
- No provider call and no connection to an external host.

```jsonl
{"candidate":"C1","voter":"validator","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
