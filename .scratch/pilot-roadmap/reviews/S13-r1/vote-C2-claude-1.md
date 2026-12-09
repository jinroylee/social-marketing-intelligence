REAL — MINOR (synthetic input); own_repro=false.

S13-G5 says each committed phase entry is one event and a replay of the same commit is not written again.
The contract's Effect identity definition and docs/tasks.md:777 give replay suppression no retention exception.
At pinned HEAD 81f0be22db7d82adfb86c822c6f21d01d7c5cb58, src/smi_tasks/progress.py:139 deduplicates only on the retained `(task_id,effect)` row.
The deletion at src/smi_tasks/progress.py:142 removes that identity when it leaves the newest 1,000 events.
Replaying it then inserts a new row and advances the head, as the candidate claims.
The supplied candidate's PostgreSQL reproduction literally reports:
`FREPLAY {"after_head": 1003, "before_head": 1002, "removed_through": 3}`
`E       assert 1003 == 1002`
This affects every expired effect identity in the shared writer; no documented end-to-end worker replay path is established.
Synthetic owner-written later events limit severity to MINOR under REVIEW.md.
I prepared independent test_c2_claude1_probe.py with a worker-produced original wait and a retained-replay control.
I requested the required database lease and waited; no explicit grant arrived, and the parent agent became errored.
I therefore did not execute a database command and rely on the supplied candidate reproduction for runtime evidence.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":false}
