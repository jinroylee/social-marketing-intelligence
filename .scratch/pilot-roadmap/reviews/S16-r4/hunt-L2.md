# S16-R4-L2-1 — DR1 loses its entire response on damage in linked task fields that it does not display

- Class: `hostile-input` (C3.7, existing-owner loaders reached by a new read).
- Severity: **MINOR**. These cases require SQL tampering and are synthetic-only; no normal producer of these damaged values is claimed.
- Location: `src/smi_review/schedule_reads.py:215`, through `src/smi_tasks/schedules/__init__.py:440`. The new route requires a full `AcquisitionTasks.read` before projecting only `task_id`, `status`, and `outcome` at `schedule_reads.py:222`.
- Expected: contract AC14 says “DR1, DR2 and DR3 answer 200 when a stored value that they decode is damaged” and the other fields read normally. S16-Q7 requires field-level handling. Catalog C3.7 explicitly includes existing owner loaders on the read path. AC1 needs only the three task summary fields, all of which remain intact in these probes.
- Actual: one damaged, undisplayed field of the linked task, attempt, or history aborts DR1 with HTTP 503 and reason null. Settings, allowance, configuration history, and intact occurrence/task summary values are all lost from the response. The schedule-specific tolerant loader does not cover this dependency. Restoring each field restores HTTP 200.
- New evidence: this is not the previously decided damaged schedule-document, route-authority, or allowance class. The SQL targets are the linked task's existing owner tables reached by the new DR1, rather than the schedule/runtime columns already covered by E24–E28/E98. None of these instances is listed in the supplied decided/known-issues inputs.

## Reproduction

From the review source worktree, run the checked-in probe artifact through the managed wrapper (obtain the lead's DB slot first):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l2-artifacts/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l2-artifacts/probe_task_edges.py
```

The probe makes a disposable schema using the real repository fixture; saves and ticks through `ScheduledDiscovery`; calls the real `/api/v1/schedules` router using `Api(app_for(...))`; then runs one fixture task through `OfflineTaskWorker` to create the attempt and history using simulated external I/O. SQL changes one field at a time and restores it before the next case. No live provider call, schema alteration, or source edit is used.

Literal child output, managed run `review-20261220102646-18796` (exit 0; safe copy in `l2-artifacts/probe_task_edges.stdout.txt`):

```text
DR1 baseline: {"status": 200, "kind": "read", "reason": null}
acquisition_tasks.submitted_at=infinity: {"status": 503, "kind": "error", "reason": null}
acquisition_tasks.finished_at=infinity: {"status": 503, "kind": "error", "reason": null}
acquisition_tasks.scope.schedule.accounting_day=9999-12-31: {"status": 503, "kind": "error", "reason": null}
acquisition_tasks.scope.schedule.accounting_day=0001-01-01: {"status": 503, "kind": "error", "reason": null}
fixture worker outcome: usable_update
DR1 worker baseline: {"status": 200, "kind": "read", "reason": null}
fixture rows: attempts=1, history=1
acquisition_attempts.started_at=infinity: {"status": 503, "kind": "error", "reason": null}
acquisition_attempts.finished_at=infinity: {"status": 503, "kind": "error", "reason": null}
discovery_history.decided_at=infinity: {"status": 503, "kind": "error", "reason": null}
discovery_history.completed_at=infinity: {"status": 503, "kind": "error", "reason": null}
discovery_history.query_scope=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.retrieval_context=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.policy=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.failure=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.support=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
discovery_history.usable_publication_ids=5000-digit integer: {"status": 503, "kind": "error", "reason": null}
DR1 restored: {"status": 200, "kind": "read", "reason": null}
```

## Every confirmed instance of this class

1. `acquisition_tasks.submitted_at` and `finished_at`: the full task `SELECT *` at `src/smi_tasks/store.py:636` still asks the driver to decode timestamptz `infinity`.
2. `acquisition_attempts.started_at` and `finished_at`: the full attempt read at `src/smi_tasks/store.py:649` has the same problem.
3. `discovery_history.decided_at` and `completed_at`: the history `SELECT *` at `src/smi_tasks/discovery/history.py:144` has the same problem (even `completed_at`, which that owner does not project).
4. `discovery_history.query_scope`, `retrieval_context`, `policy`, `failure`, `support`, and `usable_publication_ids`: that same plain history read decodes each jsonb with the driver default. A SQL-stored 5,000-digit integer raises before the D1 projection can run.
5. `acquisition_tasks.scope.schedule.accounting_day`: exact ISO dates `9999-12-31` and `0001-01-01` pass `_accounting_day`, then the linked-task allowance fallback at `src/smi_tasks/schedules/allowance.py:124`–`:125` overflows while computing the UTC day bounds (the schedule's accounting zone in the probe is `Asia/Seoul`).

## Other probes completed

- `l2-artifacts/probe_db.py`, managed run `review-20261220102541-17950`: 16 Unicode/literal query samples saved and echoed exactly through DR2: mixed CJK/Latin, fragments, NFC/NFD, full-width forms, one-character CJK, punctuation, emoji, and exclusion/negation strings. Empty, ASCII-whitespace, and ideographic-whitespace queries were refused.
- The same probe SQL-stored positive and negative 5,000-digit integers and depth-10,000 JSON separately in each of the five schedule document fields; every real DR1 call returned 200.
- A Node call to real `parseInteger` refused final newline/CR/CRLF/U+2028/U+2029, full-width digits, leading/trailing spaces, and a 5,000-digit number; `50` returned `{value:50}`.
- No changed filesystem-save path was found: the new commands persist through database transactions. No unmanaged database command or filesystem damage to the database was attempted.
