# Vote C2 (claude-2)

Vote: NOT REAL. Severity: MINOR (it would be MINOR at most if counted; synthetic input).

Evidence:
- My probe (vote-C2-claude-2-work/test_probe.py): one real worker run, a replay of its real `evidence_committed:<a>:<o>` effect, 1,000 owner-written events, then the same replay again. Run review-20261210043119-63302:
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$TREE/src:$TREE/tests UV_CACHE_DIR=$W/uv-cache uv run --locked --no-sync python -m pytest -p no:cacheprovider --basetemp $W/tmp -s -q $W/test_probe.py`
  WORKER_EFFECTS ["accepted", "collecting:<id>", "evidence_committed:<id>:<id>", "canonical_committed:<id>:<id>", "publication_prepared:<id>:<id>", "interpretation_prepared:<id>:<id>", "publication_committed:<id>", "completed"]
  REPLAY {"control_head": 8, "before_head": 1008, "oldest": 9, "original_rows_before": 0, "after_head": 1009, "original_rows_after": 1}
  1 passed, 1 warning in 1.94s
  So the mechanics are as the hunter says: a replay is deduplicated while its row is retained (head stays 8), and is written again after retention removed the row.
- The deviation is not from the binding contract. The contract ties deduplication to a row that exists:
  S13-contract "Effect identity": "An insert whose effect identity exists for the task writes no row and does not raise (ON CONFLICT DO NOTHING)".
  AC1: "A replay of a commit with an existing effect identity writes no event (S13-G5)".
  "Retained events": "The transaction that writes an event removes the older events of that task."
  After retention, the effect identity no longer exists. progress.py:139-145 does what these lines say; docs/tasks.md:773 states the same mechanism.
- No reachable path: the hunter claims none, and I found none. Each worker effect key is single-shot or carries the claim's incremented recovery_count (docs/tasks.md table; worker.py:183,299,309,473):
  - collecting: only on the queued insert.
  - resumed: recovery_count+1, in the claim transaction.
  - waiting/prepared: <rc> of the current execution, one write each.
  - completed/accepted: once.
  - evidence/canonical: runner.resume fires on_commit once per new commit (runner.py:195,263-266).
  Even E70's "replay" in the contract is a direct progress.record call (tests/test_task_events.py:218-221).
  A replay of a commit whose event has fallen 1,000 events behind cannot happen through any caller in the tree. The only way to get one is to call the internal writer directly.
- If the owner wants deduplication to outlive retention (G5 read as "never again, ever"), that is a new requirement. It is not a divergence from S13-contract.
{"candidate":"C2","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
