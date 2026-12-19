# Vote C7 (claude-1)

Vote: REAL
Severity: MINOR

Evidence (own reproduction at pinned HEAD b3e11fbc, managed run review-20261219215521-66728, source_sha b3e11fbcb33f...):
- Doc: `src/smi_runtime/AGENTS.md:15` (and its `CLAUDE.md` symlink): "`RuntimeStore.health` ... adds `instance_count` (every instance of the workspace) beside the newest 20 instances."
- Contract AC2 (S16-contract.md:65): "`instance_count` (new owner read `RuntimeStore.instance_count()` ...) ... The keys of `RuntimeStore.health` do not change."
- Contract Risk flags (S16-contract.md:359): "exact `health` keys and empty value: the keys stay; the counts are a separate read".
- Code: `src/smi_runtime/store.py:134-158` returns only `instances`, `maintenance`, `next_due`; `instance_count()` is a separate method at 160-165; `src/smi_review/schedule_reads.py:283-287` (DR3) joins the two reads.
- Probe `V2-C7-claude-1-probe.py` (stub connection on the E44 no-runtime-tables path; no DB writes), run via
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B V2-C7-claude-1-probe.py`:
```
health keys: ['instances', 'maintenance', 'next_due']
instance_count(): 0
KeyError: 'instance_count'
```
Assessment: the owner-interface instruction misattributes the count to `health`, contradicting the contract's explicit "keys do not change" rule; an agent following it would read a key that does not exist. The AC16 phrase-table check (substring `instance_count`) still passes, so this is wording drift with no runtime impact: MINOR.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
