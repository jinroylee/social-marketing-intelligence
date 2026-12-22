# Vote C5 — claude-1

Vote: REAL. Severity: MINOR. Input: synthetic (only an SQL tamper gives a non-finite or year-10000 `queried_at`; the writer stores the clock time). PRE-EXISTING: yes.

Requirement relied on
- `.scratch/pilot-roadmap/contracts/S17-contract.md:112` (AC6): "No driver, loader or projection exception leaves `page`. [S17-G08]". Line 136 (AC9): "When stored search data cannot be read, the route answers HTTP 200 with `data` equal to exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`".
- `docs/local-review.md:651` states the same for PR. `pages.py` `_owner` docstring: "a stored value that the driver cannot decode fails the page closed".
- Weaker than the candidate says: the graph `AGENTS.md` paragraph and `docs/knowledge.md:533` promise this only for stored JSON and wrong shapes; `queried_at` is not JSON and is not in that list.

Code path: `pages.py` `_display` -> `_stored` -> `_owner` (catches `ValueError, RecursionError`) -> `KnowledgeQueries.read`, `SELECT * FROM knowledge_query_results`. `psycopg.DataError` is not a `ValueError`, so it leaves `page`.
Baseline: `git diff --stat 6ae04fc7..e389df91 -- src/smi_knowledge/graph/pages.py src/smi_knowledge/queries` shows no change.

Own probe: `OUT/voters/C5-1/test_vote_c5.py`, run review-20261222104355-3715 through the managed wrapper:
`dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider --basetemp=$W/tmp -c pyproject.toml --rootdir=. -o pythonpath="src tests" -p conftest $W/test_vote_c5.py -q -s --tb=short`
```
control-untouched: GR1 200 ok | PR 200 ok | owner ok
control-year-9000: GR1 200 ok | PR 200 ok | owner ok
control-coverage-list: GR1 200 ok | PR 200 stored_state_unreadable | owner stored_state_unreadable
queried_at-infinity: GR1 200 ok | PR 503 code=unavailable | owner psycopg.DataError: timestamp too large (after year 10K): 'infinity' ValueError=False
queried_at-minus-infinity: GR1 200 ok | PR 503 code=unavailable | owner psycopg.DataError: timestamp too small (before year 1): '-infinity' ValueError=False
queried_at-10000: GR1 200 ok | PR 503 code=unavailable | owner psycopg.DataError: timestamp too large (after year 10K) ValueError=False
7 passed, 1 warning in 7.02s
```
(Lines shortened: the `PROBE` prefix and the null error fields are removed. The seventh case, search `created_at` infinity, gave GR1 200 stored_state_unreadable and PR 200 ok.)

Reasoning: the page breaks the S17 AC6 sentence, and the damaged JSON control shows the intended result. It is not an S18 regression: S18 AC17 and "Out of scope" keep `KnowledgeGraph.page`, `KnowledgeQueries` and the PR route as at the base, so a correction needs a scope decision or a known-issue record, not an S18 fix by default. `S18-decided.md` lists only the `KnowledgeGraph.read` `created_at` instance, so this instance is not a duplicate.
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
