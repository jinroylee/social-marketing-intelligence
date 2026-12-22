# Vote C5 — claude-2
**Vote: NOT REAL** (as an S18 finding). Severity if real: MINOR. Input: synthetic (SQL-written `queried_at`; the owner writes `datetime.now(timezone.utc)`, queries/store.py `search`).
**The behaviour claim is correct; the requirement claim is not.** I reproduced the 503 with my own probe.
Requirement text:
- S18-contract.md:200 (AC17): "`KnowledgeGraph.read`, `KnowledgeGraph.page` and the PR route give the same results as at the base. ... `KnowledgeQueries` does not change."
- S18-contract.md:442 (Out of scope): "A change of `KnowledgeGraph.read`, `KnowledgeGraph.page`, `KnowledgeQueries` or the PR route".
- S18-contract.md AC13: the 200-never-503 rule is for GR1; the PR bullet covers only how the screen renders a page. S18-r1-accepted.md C5 scope: "Do not change `search`, `read`, `page`, the PR route".
- docs/knowledge.md:533 lists what gives `stored_state_unreadable` on a page: stored JSON (`scope`; `query_scope`, `coverage`, `unknowns`; `versions`; cursor `state`) or a wrong shape. No timestamp column. graph/AGENTS.md (last paragraph), which the candidate cites, also says "a stored JSON value". `queried_at` is TIMESTAMPTZ.
- `git diff 6ae04fc7 ee302765 -- src/smi_knowledge/graph/pages.py src/smi_knowledge/queries` is empty: the result equals the base, as AC17 requires.
Text for the other reading: the `_owner` docstring (pages.py:247, "a stored value that the driver cannot decode fails the page closed"), docs/local-review.md:651 ("When stored search data cannot be read") and catalog C3.7 are broader. They are an S17 or later-ticket matter; they do not override AC17.
Probe: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$SRC/tests dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -p conftest -c $SRC/pyproject.toml --rootdir=$SRC --basetemp=$OUT/voters/C5-2/tmp $OUT/voters/C5-2/test_c5_probe.py -q -s --tb=short` (run review-20261222104630-7588; `retry_kind` and later error keys cut here)
```text
C5 control: GR1 200 ok | PR 200 ok | owner ok
C5 max_ok: GR1 200 ok | PR 200 ok | owner ok
C5 inf: GR1 200 ok | PR 503 {'code': 'unavailable', ... | owner psycopg.DataError mro_valueerror=False dataerror=True
C5 neg_inf: GR1 200 ok | PR 503 {'code': 'unavailable', ... | owner psycopg.DataError mro_valueerror=False dataerror=True
C5 y10000: GR1 200 ok | PR 503 {'code': 'unavailable', ... | owner psycopg.DataError mro_valueerror=False dataerror=True
C5 json_coverage: GR1 200 ok | PR 200 stored_state_unreadable | owner stored_state_unreadable
6 passed, 1 warning in 6.70s
```
Reasoning: the contract fixes the page result at the base result, and the detailed page contract limits the unreadable status to stored JSON, so the inherited 503 breaks no S18 requirement. It is worth a known-issue line for the S17 page owner, next to the decided `KnowledgeGraph.read` instance (S18-decided.md names `read`, not this one).
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
