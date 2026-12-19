# Vote C7 — voter claude-2

Vote: REAL
Severity: MINOR (doc-drift in an owner AGENTS.md; no runtime behaviour wrong; DR3 and docs/local-review.md:402 are correct)

Evidence:
- Claim, `src/smi_runtime/AGENTS.md:15` (and its `CLAUDE.md` symlink) at b3e11fbc: "`RuntimeStore.health` ... and adds `instance_count` (every instance of the workspace) beside the newest 20 instances."
- Contract AC2: "`instance_count` (new owner read `RuntimeStore.instance_count()`, all instances of the workspace) ... The keys of `RuntimeStore.health` do not change." Interfaces: "`RuntimeStore.health` reads damaged stored values ... (keys unchanged)".
- Code: `src/smi_runtime/store.py:158` returns only `instances`, `maintenance`, `next_due`; `instance_count()` is a separate method (160-165); the join is in `src/smi_review/schedule_reads.py:284-286`.
- AC16 only requires the substring `instance_count` in that AGENTS.md, so the phrase test passes while the sentence names the wrong public read.
- Own probe (`V2-C7-claude-2-probe.py`, no-runtime-tables path of AC2/E44, run with the managed wrapper, run review-20261219215619-67621):
  cmd: dbtest_lock.sh --managed review -- uv run --locked python -B OUT/V2-C7-claude-2-probe.py
  health keys: ['instances', 'maintenance', 'next_due']
  instance_count(): 0
  'instance_count' in health: False
  'instance_count' in health source: False
- Baseline b1220cd7 had no such sentence (the S16 paragraph is new), so it is not PRE-EXISTING. The decided list does not cover it.
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
