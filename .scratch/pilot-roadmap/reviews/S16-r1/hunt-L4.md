# S16 round 1 — L4 contracts and drift

## S16-R1-L4-1 — D1 documentation promises request replay semantics that DC3 does not implement

- Class: `doc-drift` (C4.1, C4.8).
- Severity: MINOR.
- Location: `docs/local-review.md:420`; second instance `docs/local-review.md:422`.
- Expected: the DC3 row documents `acknowledged or duplicate`, and the following paragraph says an exact replay of a request ID returns `duplicate` with its saved version. AC16/C4 requires the installed interface documentation to agree with the implementation. The approved contract instead explicitly distinguishes DC3: Definitions → Request identity says its ID is required but not stored, and AC4 says DC3 returns `acknowledged`. The documentation needs that exception.
- Actual: `src/smi_review/schedule_reads.py:301–306` ignores the parsed command/request ID when calling the owner and always emits `acknowledged`. Repeating the identical successful DC3 body on the same day returns a new receipt with zero created IDs and `already_created_today`, rather than the original receipt or `duplicate`. A consumer following the newly documented replay contract cannot identify this as the documented duplicate result.
- Input classification: real. This uses the documented `/api/v1/schedules/configuration` and `/api/v1/schedules/tick` APIs, an ordinary configured keyword, the same canonical UUID, and real PostgreSQL; there is no damaged or manually installed row.
- Reproduction: `L4-docs-probe.py::test_l4_dc3_replay_documentation`, using `ReviewApp`'s real API router and the existing `scheduled` fixture. Run command (after obtaining the exclusive DB slot):

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L4-pytest -q -s /Users/makinarocks/smi-h2/outputs/review/6f2fb8c7d60648e3adf4b76a3f678fac/dispatches/S16-r1-review/L4-docs-probe.py
```

Literal output, managed run `review-20261219214028-44338`:

```text
DC3 first: 200 acknowledged 1
DC3 exact replay: 200 acknowledged already_created_today
E       assert 'acknowledged' == 'duplicate'
```

- All instances found: the DC3 receipt-status cell at line 420 and the unqualified replay sentence at line 422. The DC1/DC2 replay statements in `docs/data-model.md:1562` and `src/smi_tasks/schedules/AGENTS.md:15` are correctly scoped to configuration writes and are not instances.
- Decided-list relationship: this is new documentation evidence, not a request to change the approved DC3 idempotency behavior.

## S16-R1-L4-2 — Runtime owner instructions assign the new count to the wrong public read

- Class: `doc-drift` (C4.1).
- Severity: MINOR.
- Location: `src/smi_runtime/AGENTS.md:15` (also reached through the relative `CLAUDE.md -> AGENTS.md` symlink).
- Expected: the new instructions say `RuntimeStore.health` "adds `instance_count` ... beside ... instances". AC16/C4 requires owner-interface instructions to describe the actual interface. Approved AC2 explicitly preserves the three `health()` keys and assigns the count to the separate new `RuntimeStore.instance_count()` read.
- Actual: `src/smi_runtime/store.py:134–137,158` returns only `instances`, `maintenance`, and `next_due`, including for a workspace without runtime tables. `instance_count()` is a separate method at lines 160–165. The D1 adapter joins these two reads at `src/smi_review/schedule_reads.py:283–287`; the count is not part of the health owner's projection. Following the owner instruction and accessing `RuntimeStore.health(now)['instance_count']` raises `KeyError`.
- Input classification: real. An ordinary migrated empty workspace is explicitly supported by AC2/E44; no tampering is involved.
- Reproduction: `L4-docs-probe.py::test_l4_runtime_health_count_documentation`, in the same managed command/run above. Literal output:

```text
RuntimeStore.health keys: ['instances', 'maintenance', 'next_due']
RuntimeStore.instance_count(): 0
E       assert 'instance_count' in {'instances': [], 'maintenance': None, 'next_due': None}
2 failed, 1 warning in 1.21s
```

- All instances found: this incorrect owner-interface claim occurs in `src/smi_runtime/AGENTS.md:15` and its same-source `CLAUDE.md` symlink. The D1 API table at `docs/local-review.md:402` correctly places the count on DR3, so it is not another instance.
- Decided-list relationship: no decided finding claims this documentation mismatch. The expected guard result is not reported.

## Other probes and limits

- Read the selected spec, approved contract (AC1–AC16, E01–E114, P01–P31), binding constraints, neutral summary, decided list, check record, staged full-suite log, contract gaps, `harness/REVIEW.md`, and edge-case catalog. Inspected the full-range product/docs/test/tool diff and kept owner callers through the L4 lens.
- `git grep` traced all 22 `D1_REASONS` literals across tracked `src`, `tests`, `docs`, and `implementation-roadmap`; each has the adapter, client catalog and D1 documentation instances. Reviewed the occurrence, runtime stored-reason, receipt, no-occurrence, capability-facet and display-schema mappings and their total-fallback tests.
- A tracked-path AST/Node probe reported `{"count":597,"unique":597,"bad":[]}` for `ACCOUNTING_TIMEZONES` and `AGENTS/CLAUDE pairs: 47 bad: []`.
- The focused Node command was `node --test tests/client/discovery-display.test.mjs tests/client/discovery.test.mjs tests/client/schedule-form.test.mjs`. Its individual display and discovery checks reported passes. The E90 checker printed `schedule-form-check E90: 81880 states`. I stopped the still-running default reducer checker after about five minutes of CPU work because the staged Node result already covers it and no L4 concern depended on that rerun; there is no aggregate pass claim for the interrupted command. Its final literal summary was `tests 35`, `pass 34`, `fail 0`, `cancelled 1`, `duration_ms 298362.371209` (the cancellation is the deliberately stopped schedule-form test file).
- No full-suite/shared-check rerun, live provider call, human browser execution, control `.venv` invocation, source edit or unwrapped DB command was performed. DB slot released after the focused run. `git status --short` remained empty.
