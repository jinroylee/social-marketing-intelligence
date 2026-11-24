# L3 composition and regression

Activation (source read-only):

```text
/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree
4fed423eb3c56aa5b2678753cc3c58abb926f0d7
```

`git branch --show-current` returned an empty line. Product correction range inspected: `9ac635ee9d2c1e51e9c17da7227a153b3cf025ee..1612303086be3178ad3cd57b97ca2d878bde8446`. Required neutral inputs, harness, catalog, local AGENTS instructions and relevant callers/tests were read. The staged full run says `4351 passed in 2599.28s (0:43:19)`, `wrapper exit=0`; it was not rerun. The database slot was explicitly released after the second managed command. No source changes.

## S09-R2-L3-1 — A raised polling component failure still counts as a successful tick

- Class: behaviour-change; accepted exception-accounting class (scope 2f).
- Severity: MAJOR.
- Location: `src/smi_runtime/runtime.py:232` (also the common EvidenceError handler at 229); the affected polling call is at 362, and successful-tick calculation is at 209.
- Expected: AC5 polling counts explicitly say a raised exception counts as failed. AC7/R53 require failing plus retry backoff for an OperationalError, and AC10 permits updating last_successful_tick_at only when failed is zero. A failed run_due therefore needs polling.failed=1 and an unsuccessful tick.
- Actual: `_turn` records the failing state and backoff but does not increment the turn failure count. A real backend loss during the first polling query returns polling.failed=0 and top-level failed=0, then advances last_successful_tick_at.
- Input: REAL operational failure. The probe uses the installed RecentPolling and real PostgreSQL, terminates only its own fresh polling connection using pg_terminate_backend from another connection to the managed review database, and invokes the ordinary public runtime tick. No stored data tampering is needed. A small connection factory supplies that killed connection to the polling owner; the exception comes from psycopg when the installed run_due executes its initial query, rather than from a stub returning an exception.
- Baselines: the same `_turn` branch exists at 9ac635e. The runtime file does not exist at ticket base 1c48ead. Thus this is in the expressly expanded accepted class, not introduced by the correction. It is new evidence beyond decided C4: C4 fixed a maintenance-stage EvidenceError; this is an actual polling OperationalError before any polling item/result exists.
- All instances located by source inspection: the common `_turn` handlers return without counting exceptions for schedule.tick, tasks.runnable, polling.run_due/next_due, volume candidate/topic/request reads, and maintenance lock/cadence reads. `_maintain` itself now explicitly counts EvidenceError and local stage failures, so it must not receive a duplicate increment. Only the run_due initial-query loss was executed; the other call sites are shared-handler instances, not independently executed claims.

Executed command (first managed probe run; the second selected test is a passing keyset control):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/tests:/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/src uv run --locked python -m pytest -p conftest -p no:cacheprovider --rootdir=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review --basetemp=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/l3-pytest-tmp -q -s /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/test_l3_probes.py
```

Literal output:

```text
POLL_LOSS {'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'next_due': '2026-10-28T12:02:00+00:00', 'components': {'polling': {'state': 'failing', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': 'runtime_component_failed', 'next_due': '2026-10-28T12:02:00+00:00'}}}
LAST_SUCCESS 2026-10-28T12:01:00+00:00
FKEYSET_WINDOWS 4 PREDECESSORS [False, False, True, True]
.
E           assert 0 == 1
1 failed, 1 passed, 4 warnings in 2.76s
```

Complete log: `/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/runs/review-20261124233534-68647/stdout.log`. Failing test: `test_l3_probes.py::test_polling_real_session_loss_counts_failed`.

## S09-R2-L3-2 — Deadline termination drops the waiting count for candidates on later pages

- Class: composition-order; INTRODUCED-BY-CORRECTION.
- Severity: MINOR (synthetic bulk-history/fault-timing probe).
- Location: `src/smi_runtime/runtime.py:420-422`, also the page-local count/return at 410-412; each turn resets `after=None` at 390.
- Expected: AC5 volume counts say each candidate window not reached before max_seconds counts as waiting. AC8/constraint 14 require saved pairs to be found independently of presentation cardinality. A deadline may stop detect calls, but must not turn two unprocessed candidate windows into a zero-work healthy component.
- Actual: the first page contains no pairs, its read consumes the tick budget, and the loop exits without inspecting or counting later pages. Two valid, unassessed pairs remain, but waiting=0 and state=healthy on both ticks. Both turns restart at the same oldest page. This is an accounting defect proven here; the probe does not claim a measured production throughput regression.
- Input qualification: SYNTHETIC reproduction. Four current windows are collected through installed public polling with simulated HTTP. The existing tree's `_clone_older_unpaired_windows` helper inserts 998 older historical windows, so total counts are 1000 for cushion and 2 for serum, respecting the per-topic cardinality cap. Those old SQL-inserted windows do not establish historical public activation chronology; no claim is made that these exact rows were all created through polling. The real owner page read is wrapped to advance the trusted monotonic clock by two seconds with max_seconds=1, modeling a slow page read. No provider requests beyond the fixture HTTP are made.
- Baselines: at 9ac635e this 1002-window input is below the former 5000-window read cap. The old code builds both pairs before its deadline check and counts len(pending), so the later-page loss is absent there. The runtime is absent at ticket base 1c48ead. This is not a re-report of C3's former fixed oldest-5000 cap: the new evidence is a deadline reached at a keyset-page boundary below that former cap.
- All instances of this class found: (1) the return at 421-422 when the completed page consumes the deadline omits all later pages; (2) the return at 410-412 counts only the current page's pending suffix and likewise omits later-page candidates. The executed probe exercises (1). The same omitted pages can contain a just-collected no-baseline window, which is also counted only when its page is visited; that variant was not executed.

Executed command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/tests:/Users/makinarocks/smi-h2/sources/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/tree/src uv run --locked python -m pytest -p conftest -p no:cacheprovider --rootdir=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review --basetemp=/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/l3-volume-tmp -q -s /Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/dispatches/S09-r2-review/test_l3_probes.py::test_volume_deadline_before_later_page_counts_waiting
```

Literal output:

```text
PER_TOPIC_COUNTS [{'topic_key': 'cushion', 'n': 1000}, {'topic_key': 'serum', 'n': 2}]
PENDING_CANDIDATES 2 PAGE_READS [(1000, True), (1000, True)]
VOLUME_FIRST {'state': 'healthy', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': None, 'next_due': '2026-10-28T13:02:12+00:00'}
VOLUME_SECOND {'state': 'healthy', 'attempted': 0, 'busy': 0, 'waiting': 0, 'failed': 0, 'reason': None, 'next_due': '2026-10-28T13:02:12+00:00'}
E       assert 0 == 2
1 failed, 4 warnings in 2.26s
```

Complete log: `/Users/makinarocks/smi-h2/outputs/review/1ab3a5d4bbd64c4cb2802f419c18ed5c/runs/review-20261124233634-69635/stdout.log`. Failing test: `test_l3_probes.py::test_volume_deadline_before_later_page_counts_waiting`.

## Other checks

- The passing control walks actual collected_windows pages with limit=1 over two topics sharing end times, sees all four windows exactly once, and resolves predecessors across page boundaries.
- Read every collected_windows caller found by git grep: the runtime volume component and the updated tick/monitoring test callers. No remaining list-shaped product caller found.
- Read the correction regression tests, common _refill uses, all runtime lock sites, runnable keyset scanner, polling read limits, requested exclusion call, and maintenance cursor/record paths against the neutral contract.
- Inspected all corrected active-doc clauses and used git grep for S09, old 5000/1000 limits, kept-for-S09, absent-runtime, daemon, supervision and scheduler-future statements across tracked docs/README/src. Remaining matches distinguish operator commands, offline adapters, the review server and hosted infrastructure from the optional local runtime; no extra stale-prose candidate established.
- Source `git status --short --untracked-files=no` remained empty. Only this report and own probe/artifact files under OUT were written.
