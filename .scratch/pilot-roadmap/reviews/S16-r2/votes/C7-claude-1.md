Vote: REAL
Severity: MINOR
own_repro: true
Evidence (own no-database probe calling the real RuntimeStore.health at a98f08d3; connection I/O stubbed, rows ordered by started_at DESC as _INSTANCES_SQL does):
$ cd tree && PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- uv run --locked python -B voter-probes/C7-claude-1/probe_c7.py
A: shown=20 first=old-running last=new-stopped-18 old-running-shown=True equals-newest-20=False omitted=['new-stopped-19']
B: shown=21 running=21 INSTANCE_LIMIT=20
(case A: 1 running instance started 30 days ago + 20 newer stopped instances; case B: 21 running instances)
Code: src/smi_runtime/store.py:149  selected = (running + others)[:max(INSTANCE_LIMIT, len(running))]
DR3 passes this projection through unchanged: src/smi_review/schedule_reads.py:280-287 (runtime_health).
Doc claims (both new in the range; baseline has no DR3 row and no S16 sentence; `git show b1220cd7:...| grep -c` = 0 for each):
  docs/local-review.md:402  "(DR3) | The newest 20 instances of `smi-runtime run` ..."
  src/smi_runtime/AGENTS.md:15  "DR3 adds that count as `instance_count` beside the newest 20 instances."
Requirement: contract E14 "20 instances, the 2 running first (owner rule)"; AC2 "the `RuntimeStore.health(now)` projection ... keys do not change".
docs/user-guide.md:131 already states the owner rule correctly ("each running instance ... then the newest stopped and stale instances, up to 20").
Result: the set shown is not the newest 20 (case A shows a 30-day-old running instance and drops the 20th newest), and it is not capped at 20 (case B shows 21).
Reachability: real input. Case A needs one long-running service instance plus 20 later ad hoc starts that stopped; case B needs 21 concurrent processes (rare).
Severity: REVIEW.md "MINOR: ... doc drift that misstates behaviour". No behaviour change is requested; only the two sentences are wrong.
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true,"evidence":"Own probe of the real RuntimeStore.health shows DR3 selects running instances first (an old running instance displaces the 20th newest) and returns 21 instances when 21 run, so the new 'newest 20 instances' sentences in docs/local-review.md:402 and src/smi_runtime/AGENTS.md:15 misstate the owner rule that contract E14 preserves."}
