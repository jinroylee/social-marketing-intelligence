Vote: REAL
Severity: MINOR
own_repro: true

Evidence (own probe at a98f08d3; calls the real `RuntimeStore.health`, with only the row I/O stubbed, no database):
$ cd OUT/voter-probes/C7-claude-2 && PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.12 --with 'psycopg[binary]' python -B probe_selection.py
A 1 old running + 20 newer stopped: total=21 shown=20 running_shown=1 first=old-running equals_newest20=False old_running_in_newest20=False
B 21 running: total=21 shown=21 running_shown=21 first=run-20 equals_newest20=False old_running_in_newest20=False
C E14 2 running + 23 stopped: total=25 shown=20 running_shown=2 first=run-1 equals_newest20=False old_running_in_newest20=False
(The stub keeps `_INSTANCES_SQL` ORDER BY started_at DESC. `_HELD` returns held=true. Running rows have a fresh heartbeat and stopped_at NULL.)

Source:
- src/smi_runtime/store.py:149 `selected = (running + others)[:max(INSTANCE_LIMIT, len(running))]` selects running instances first and has no hard cap when more than 20 instances run.
- docs/local-review.md DR3 row: "The newest 20 instances of `smi-runtime run`". src/smi_runtime/AGENTS.md:15: "beside the newest 20 instances". Both are new in this range.
- Contract E14: "20 instances, the 2 running first (owner rule)". docs/user-guide.md correctly says "each running instance ... then the newest stopped and stale instances, up to 20".
- Case C (the contract's own E14 shape) already shows a set that is not the newest 20. Case A needs only one long-lived running instance and later short-lived runs, which is a real operational state.
Why MINOR: documentation drift only. The API behaviour and `instances_truncated` are correct, and no data is lost or misreported.
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own no-database probe of the real RuntimeStore.health shows running-first selection (old running instance listed ahead of newer stopped ones, 21 running all shown), contradicting the new 'newest 20 instances' prose in docs/local-review.md DR3 and src/smi_runtime/AGENTS.md:15."}
