# D1 round 1 blind votes

Two fresh independent voters assessed C1 without access to each other's votes or hunter reports. Both independently reproduced the behavior. Both leave the concurrent-success guarantee as a product decision; C1 is not accepted as a confirmed defect by this round. Candidate text remains in candidates.md without votes.

# C1 — claude-1

Vote: **PRODUCT DECISION**. Severity: **MINOR** if concurrent success is required. Own reproduction: **true**.

Evidence (16 lines):
1. Activation: cwd `/Users/makinarocks/smi-h2/sources/review/7d7d28afde3e4be49163fc353177f987/tree`; HEAD `59c0d3a84d93cb570504b75f85a1b6423eea1411`; `git branch --show-current` returned an empty line (detached HEAD).
2. Independently read the candidate, five neutral inputs, review brief, REVIEW.md and edge-case catalog; no hunter report or other vote was read.
3. Part A adds `app.reviews.migrate()` at `src/smi_ingestion/cli.py:224`; its unguarded underlying method existed at `76d25560`.
4. Own probe: `OUT/test_vote_c1_claude1.py::test_concurrent_common_setup`, using two processes, a barrier at the real public review migration, and an installed schema without review tables.
5. Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/7d7d28afde3e4be49163fc353177f987/dispatches/D1-r1-review/vote-c1-claude1-temp -q -s /Users/makinarocks/smi-h2/outputs/review/7d7d28afde3e4be49163fc353177f987/dispatches/D1-r1-review/test_vote_c1_claude1.py`
6. Managed run: `review-20261229220832-43733` (exclusive slot granted and released).
7. Literal output: `independent_new_step={"pair": [{"body": {"status": "migrated"}, "error": null, "exit": 0}, {"body": {"code": "database_error", "status": "failed"}, "error": {"sqlstate": "23505", "type": "UniqueViolation"}, "exit": 1}], "retry": {"body": {"status": "migrated"}, "exit": 0}}`
8. Literal output: `independent_old_effect={"pair": [{"body": {"status": "migrated"}, "error": null, "exit": 0}, {"body": {"status": "migrated"}, "error": null, "exit": 0}], "retry": null}`
9. Literal result: `1 passed, 1 warning in 3.39s` (assertions establish the claimed race, retry and baseline control).
10. This is a real operator path; the barrier controls timing, without changing the SQL or CLI error handling.
11. Contract AC1 says the output stays `{"status": "migrated"}` and “A second run changes nothing.” E9 requires equal schema and rows after “The command two times.”
12. Guide §2.2 says the migration is idempotent. Neither that statement nor E9 explicitly promises successful overlapping invocations; the approved constraints add no such promise.
13. Reading A: AC1's successful output applies to each valid invocation, including the overlap explicitly included in the review scope; the reproduced new failure is a rare reachable regression (MINOR).
14. Reading B: idempotence/E9 describe sequential repetition and final database state; concurrent setup is unsupported and a safe failure followed by successful retry satisfies the specified behavior.
15. The dispatch authorizes testing concurrent migrations but supplies no required concurrent outcome; testing scope alone does not choose between those readings.
16. The behavior is reproduced, but accepting it as a correctness finding requires the product owner to settle concurrent migration support.

# C1 — claude-2

Vote: **PRODUCT DECISION**. Severity: **MINOR** (conditional on requiring concurrent success). own_repro: **true**.

Evidence:
- Activation: cwd `/Users/makinarocks/smi-h2/sources/review/7d7d28afde3e4be49163fc353177f987/tree`; HEAD `59c0d3a84d93cb570504b75f85a1b6423eea1411`; branch output empty (detached).
- `src/smi_ingestion/cli.py:224` newly calls the existing unguarded review migrator; the part-A base has no such call. Part B does not change this path.
- Independent probe: `test_vote_c1_claude2.py::test_common_migration_overlap`, managed run `review-20261229220921-50951`; two forked CLI invocations synchronize immediately before the unchanged review method/SQL. Installed-schema setup omits only the review step. This scheduling is reachable with two real operator commands.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/7d7d28afde3e4be49163fc353177f987/dispatches/D1-r1-review/vote-c1-claude2-temp -q -s /Users/makinarocks/smi-h2/outputs/review/7d7d28afde3e4be49163fc353177f987/dispatches/D1-r1-review/test_vote_c1_claude2.py`
```text
own_baseline=[{"body": {"status": "migrated"}, "errors": [], "exit": 0}, {"body": {"status": "migrated"}, "errors": [], "exit": 0}]
own_overlap=[{"body": {"status": "migrated"}, "errors": [], "exit": 0}, {"body": {"code": "database_error", "status": "failed"}, "errors": [{"sqlstate": "23505", "type": "UniqueViolation"}], "exit": 1}]
own_retry=[0, {"status": "migrated"}]
own_second_run=[0, {"status": "migrated"}]
1 passed, 1 warning in 3.24s
```
- Reading A: guide §2.2 “idempotent” and AC1's successful output apply to overlapping valid invocations; the dispatch expressly asks reviewers to examine a second migration alongside setup. Under that reading, the reproduced exit 1 is a rare reachable defect.
- Reading B: idempotence/AC1/E9 describe sequential repetition and final schema/row equality. E9 says “The command two times” and requires equal state after the second run; neither it nor the constraints promises simultaneous exit 0. A retryable failure during overlapping setup is then permitted. The probe confirms subsequent single runs succeed.
- The sources establish the race but do not select between these concurrency guarantees; no settled requirement makes both exits 0 mandatory. Only the newly composed review step is claimed here.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
