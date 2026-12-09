Vote: REAL
Severity: MINOR
own_repro: true

- AC4 explicitly requires a wrong-type stored `progress` object to read as `{"state":"unreadable","code":"task_value_unreadable"}` with HTTP 200; `docs/tasks.md:837` repeats it.
- S13-G20 allows unreadable or empty generally, but does not override AC4's specific projection; no decided-point exception covers this field.
- Independently admitted an F13 campaign task, changed only `progress` to JSON string `"not-an-object"`, and read the real HTTP TR2 route.
- Own probe: `test_vote_c1_claude_1.py::test_wrong_type_progress_marker`, run through `dbtest_lock.sh --managed review -- env ... uv run --locked --no-sync python -m pytest -p no:cacheprovider ... -s -q`.
- Managed run: `review-20261209171536-69962`, source HEAD `81f0be22db7d82adfb86c822c6f21d01d7c5cb58`.
- Literal output: `OWN_C1 {"http": 200, "progress": {"phase": "queued"}}`
- Literal assertion: `E       AssertionError: assert {'phase': 'queued'} == {'state': 'un...e_unreadable'}`
- Literal result: `1 failed, 1 warning in 2.23s`.
- `store.py:549` replaces every non-dict progress with a status-phase fallback; new `status.py:212,228` projects that fallback as recorded progress.
- Scope: the TR2 progress projection; non-object stored values are all routed through the same fallback.
- The valid task is producer-created, but the damaged progress requires synthetic SQL input, so severity is MINOR under REVIEW.md.
- Database lease released after this focused probe; no further database commands.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
