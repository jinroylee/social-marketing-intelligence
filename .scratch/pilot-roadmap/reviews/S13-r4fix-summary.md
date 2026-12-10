# S13 correction round 4 summary (neutral)

Ticket: S13 correction round 4 (owner decision S13-Q5). Base `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Report: `.scratch/pilot-roadmap/implementor/S13-r4fix-report.md`.

## What changed

- **C1.**
  - `TaskReads.lineage_read` passes the earliest owner `checked_at` to `compose_governed` as `request_time`, when every owner value is valid.
  - The `TaskLineage.current` docstring states its return value.
  - `docs/tasks.md` (TR4) states the request time rule.
  - New tests in `tests/test_task_reads_http.py`:
    - `test_r4_c1_tr4_stays_governed_when_the_database_clock_leads_the_router_clock`;
    - `test_r4_c1_every_governed_read_passes_the_owner_request_time`, which reads `src` with `ast` and finds 4 `compose_governed` calls, each with `request_time`.
  - The S13 tests that read TR4 `data` check the content state first.
- **C3.**
  - `docs/local-review.md:650`: `progress` shows `task.lifecycle.*` text for the status fallback. An unknown code shows the `unknown` entry of its first map, else `task.value.unknown`.
  - New test: `tests/test_task_docs.py::test_r4_c3_the_t1_value_rule_matches_the_display_schema`.
- **C7.** `tests/test_task_recovery.py` E35 polls until the worker exits (60 s bound) and asserts the events read while the worker is alive: non-empty, with a worker phase.
- **C8.** New test: `tests/test_task_events.py::test_r4_c8_e70_a_replayed_observation_commit_adds_no_evidence_event`. It uses a fault at the first canonical commit, then a successor run. The direct `progress.record` check of the E70 test stays.
- **C9.** New Node test in `tests/client/tasks.test.mjs`: `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code`. 16 listed code words are exempt.
- **C10.**
  - New test: `tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast`, with the `ast` reader `_writer_sets`.
  - The R3 owner test and the C12 test use the read sets. `_assigned_literals` is deleted.
- **Docs.** `src/smi_review/static/client/AGENTS.md:19` describes the strict walk and the writer read.
- **Not changed.** C2 and C4 (known issues). No existing-test edit.

## Results

- Final code head `7cc96c9`.
- **Recorder.** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/7cc96c9efbeb-1796892470461929000-58343637ae4e4cf6ba30dac153460ced.json`: exit 1, `valid` true, `source_unchanged` true. Diagnostics: 5 PROTECTED_CHANGE; 29 TEST_CHANGE and 22 ASSERTION_CHANGE (the approved S13-Q3, Q3b, Q3c, Q3d and Q3e lines). The list is the same as at S13-r3fix.
- **Full suite.** One serial managed run at `7cc96c9`, run ID `implementor-20261210174804-9345`: 6315 passed, 0 failed, in 5961.93 s (1:39:21). Exit 0.
- **Node.** 138 pass, 0 fail. Client catalogs: 827 keys, 453 references.
- **Static stages by hand.** Ruff, mypy, import contracts and docs freshness passed. The static guard lists only PROTECTED_CHANGE `src/smi_review/static/client/AGENTS.md` against the parent commit.
