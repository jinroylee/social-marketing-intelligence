# S13 correction round 1 summary (neutral)

Ticket: S13 correction round 1. Base `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Report: `.scratch/pilot-roadmap/implementor/S13-r1fix-report.md`.

## What changed

- C1: TR2 `progress` is the unreadable value when the stored `progress` is not a JSON object. JSON null and `{}` keep the status fallback.
- C2: contract AC1, `docs/tasks.md` and `src/smi_tasks/AGENTS.md` say that an event identity is kept only while its event is retained. There is no code change.
- C3 and C4: `progress.known_actor`, `status._interpretation` and the committed-publication check of the shared reader require a string before a closed-set test.
- C5: `AcquisitionTasks.read` reads these values as empty:
  - a non-object scope as `{}`;
  - a non-string progress phase as no prepared phase;
  - a wrong-type schedule or accounting day as no daily allowance;
  - a non-object supplementation as null;
  - a wrong-shape support entry as skipped.
  `TaskLineage.read` copies the authority only from a scope object and a schedule object.
- C6: `status.closed_scope` is the one projection of TR2 `scope` and of the scope keys of TR4 `authority`. Each key keeps only a value of its closed shape, else null. TR4 `authority.initiator` is a known actor or null.
- C7: TR4 splits the checked support pairs into validity calls in which each observation occurs at most once. It combines the calls into one ingestion owner entry.
- New tests are in `tests/test_task_status.py`, `tests/test_task_reads_http.py` and `tests/test_task_lineage_support.py`. No existing test was edited.
- `docs/tasks.md`, `src/smi_tasks/AGENTS.md` and `src/smi_tasks/lineage/AGENTS.md` are updated.

## Results

- Code head `4f79402`. Record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4f7940209f9f-1796847058282371000-afbf01f768d14d9d92f7146d78c8edc3.json`, exit 1, with the expected diagnostics only (5 `PROTECTED_CHANGE`, 29 `TEST_CHANGE`, 16 `ASSERTION_CHANGE`).
- Full serial managed pytest: 6301 passed, exit 0 (run `implementor-20261210051114-80961`).
- Node: 132 passed, 0 failed. Client catalogs passed.
