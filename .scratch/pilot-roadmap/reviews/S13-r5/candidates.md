# S13 review round 5: candidates (merged; no votes in this file)

Source tree HEAD 248050a20e4f0323d4cd072d00acef22ad73ce79; code head 7cc96c9efbeb1ce9b158e8fead289be231c24490; ticket base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2; correction range 2ba4b00..7cc96c9.
Sources:
- verify file `verify-r4.md`: C1, C3, C7, C9 and C10 FIXED; C8 PARTIAL;
- hunt files `hunt-L1.md`, `hunt-L2.md`, `hunt-L3.md`, `hunt-L4.md`, with probes under `work/`.

Every candidate is MINOR (proposed). No hunter or the verifier reported a MAJOR or BLOCKER. No product-behaviour defect was found in the correction range. The R4-C1 correction was verified on all 4 `compose_governed` callers and on all clock comparisons, and no remaining instance was found.

Not candidates:
- Guard diagnostics at 7cc96c9 are the same as at 2ba4b00 (5 PROTECTED_CHANGE, 29 TEST_CHANGE, 22 ASSERTION_CHANGE, hunt-L4). The "ASSERTION_CHANGE (16)" in S13-decided.md is a bookkeeping difference that predates round 4 (later approvals S13-Q3c/Q3d/Q3e). It is not a new guard diagnostic.
- R4-C1 minor remarks (the owner-withheld TR4 carries no owner time; the class test checks that the keyword is present, not its value): the instruction made these non-binding, and they have no behaviour effect (verify-r4.md).

| ID | Lens(es) | Tag | Proposed severity | Real/synthetic | PRE-EXISTING |
|---|---|---|---|---|---|
| C1 | L1, L2, L3, verify (C9 remark) | test-gap (class R4-C9) | MINOR | synthetic (mutated copy) | no (S13-new test) |
| C2 | L1, verify (C8 PARTIAL) | test-gap / spec-intent E70 (class R4-C8) | MINOR | real input path; test-only gap | no (S13-new test) |
| C3 | L4, verify (C10 remark) | test-contract (class R4-C10) | MINOR | real (read-only managed review tree) | no (S13-new test) |
| C4 | L2 | hostile-input (stored value) | MINOR | synthetic (SQL tamper) | yes |

## C1: the R4-C9 strict walk is blind to raw `events[].outcome` and to codes in the 16 global `CODE_WORDS` exemptions

- Lenses: L1 (S13-R5-L1-1), L2 (S13-R5-L2-1), L3 (S13-R5-L3-1), and the verify C9 remark.
- Tag: test-gap, class of R4-C9.
- Proposed severity: MINOR.
- File:line: `tests/client/tasks.test.mjs:629-695` (`CODE_UNION`, `CODE_WORDS` at :633-650, `codeTokens`, and the test `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code` at :654/656). The fixture `event` is at :61.
- Expected (CORRECTION INSTRUCTION C9+C10 layer 1, S13-r4-accepted.md):
  - In each baseline and leaf render, in EN and KO, no element `ownText` token equals any code of the union of the `TASK_DISPLAY` code maps, "plus the coded wire values of the `NOT_SHOWN` keys (`events[].status`, `events[].outcome`)".
  - The test must fail on M3, "a timeline row that also shows `events[].status` raw".
  - Exemptions are non-binding, "with a reason if a catalog word equals a code by case-sensitive match".
  - Step-back test plan 2: "no element text in the whole document contains a token of the union of the code sets".
- Actual:
  - (a) Every rendered event comes from the fixture `event(sequence, phase)` with `status: 'collecting'` and `outcome: null`. A raw render of `events[].outcome` is therefore never fed a code, and `events[].status` is checked only for the value `collecting`.
  - (b) `CODE_WORDS` exempts 16 words in every element and in both locales, although each reason cites an EN catalog text. Two leaves consist only of exempt codes, so a raw render of them passes the new test:
    - `task.failure.phase`: `collection`, `ingestion`, `interpretation`, `publication`;
    - `task.historical_coverage.market_coverage`: `unknown`.
  - The exempt words also include wire codes such as `failed` and `failure`.
- Reproductions (verbatim from the hunt files; all on mutated copies under `work/`, never the tree):
  - L1 (`work/hunt-L1/m5`): `tasks.mjs` `eventRow` gets `if (typeof event.outcome === 'string') row.append(rows.value('span', event.outcome, {'data-raw': ''}));`
    ```
    (cd m5 && node --test tests/client/tasks.test.mjs)   -> ℹ tests 23 ℹ pass 23 ℹ fail 0
    ```
    Control M3 (`m6`, the same line with `event.status`): R4-C9 fails (`pass 22, fail 1`).
  - L2 (`work/hunt-L2/m5`): `eventRow` gets `if (event.outcome !== null && event.outcome !== undefined) row.append(rows.text('span', () => String(event.outcome), {}));`
    ```
    $ cd OUT/work/hunt-L2/m5 && node --test tests/client/tasks.test.mjs
    ℹ tests 23
    ℹ pass 23
    ℹ fail 0
    M5 outcome=usable_update: raw rows=["<SPAN> \"usable_update\""] codeTokens=["usable_update in <SPAN> \"usable_update\""]
    M5 outcome=failure: raw rows=["<SPAN> \"failure\""] codeTokens=[]
    ```
  - L3 (`work/hunt-L3/m/`): `tasks.mjs` gets `if (task.failure && typeof task.failure.phase === 'string') head.add(head.text('p', () => \`Phase ${task.failure.phase}\`, {}));`
    ```
    ✖ every coded leaf of T1 and the inspector renders through the catalog in EN and KO (TASK_DISPLAY walk)
    ✔ R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code
    AssertionError [ERR_ASSERTION]: task.failure.phase=interpretation (en): raw code shown
    ℹ tests 2  ℹ pass 1  ℹ fail 1
    ```
    `node OUT/work/hunt-L3/exempt_leaves.mjs` gives `non-exempt count: 0` for `task.historical_coverage.market_coverage` and `task.failure.phase`.
- Real or synthetic: synthetic. The wire values are real: a TR3 `completed` event carries `outcome`, for example `usable_update`, and a failed task carries `failed`/`failure`. They reach the screen only through a mutation. HEAD has no product instance: the L1 control `m7` passes, and the older R3 walk still catches part of the L3 mutation.
- PRE-EXISTING: no. The test is new in 7cc96c9.
- All instances:
  - `events[].outcome`: never fed a non-null value;
  - `events[].status`: fed only the value `collecting`;
  - the 16 `CODE_WORDS`, exempt globally in EN and KO. They cover all codes of `task.failure.phase` and `task.historical_coverage.market_coverage`, and some codes of `lineage.stages.*`, `attempts.run.status`, `publications.availability` and `interpretation.status`.

## C2: the R4-C8 test does not replay the observation commit that its name and docstring describe

- Lenses: L1 (S13-R5-L1-2) and the verify C8 PARTIAL.
- Tag: test-gap / spec-intent (E70), class of R4-C8.
- Proposed severity: MINOR.
- File:line: `tests/test_task_events.py:224-254` (`test_r4_c8_e70_a_replayed_observation_commit_adds_no_evidence_event`; the docstring says that the successor replays that observation).
- Expected:
  - Contract E70: "a replay of one committed observation (the run commit returns the existing observation) … the replayed commit adds no `evidence_committed` event and raises no error".
  - Correction instruction C8: a test "replays one committed observation through the worker path". "If no public fault point gives this replay, say so in the report and keep the direct `progress.record` assertion only as a unit check beside it."
- Actual:
  - After the fault at the first `canonical` commit, the successor `run_one` never runs an `evidence` commit for that observation and never takes the `existing` branch of `EvidenceStore.save` (`src/smi_ingestion/evidence.py:193-199`). It reprocesses the pending observation (`src/smi_ingestion/runner.py:194-196`), and that path records only `canonical_committed`.
  - The test's `count('evidence_committed') == 1` therefore holds by construction, and the E70 replay clause is still covered only by the direct `progress.record` check.
  - The neutral r4fix summary does not state that no replay happens. The verifier explains why: `save` inserts the observation and advances `records_used` in one transaction, so no public fault point can make a successor save the same item again.
- Reproductions (verbatim):
  - L1, `work/hunt-L1/probe/test_l1_c8_replay.py` and `test_l1_c8_checkpoint.py`, run with `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p conftest -s -q --rootdir=. -c pyproject.toml <probe>`:
    ```
    PROBE successor commits: ['attempt', 'publication_recovery', 'reconcile', 'canonical', 'checkpoint', 'ingestion_finished', 'selection', 'interpretation', 'publication', 'completion']
    PROBE successor record calls: [('resumed', …), ('canonical_committed', …), ('publication_prepared', …), ('interpretation_prepared', …), ('publication_committed', …), ('completed', 'completed')]
    PROBE replayed same evidence effect: False
    PROBE at=checkpoint successor_commits=['attempt', 'publication_recovery', 'reconcile', 'canonical', 'checkpoint', …]   (no 'evidence' commit either)
    1 passed / 2 passed
    ```
  - Verify, instrumented copy `work/verify/c8/src_probe`:
    ```
    1 passed, 1 warning in 1.14s
    hits:
       1 pending_reprocessed
    ```
    `save_returned_existing` has 0 hits.
- Real or synthetic: the input path is real (an F13 task through `OfflineTaskWorker.run_one` with a public fault point). The defect is only in the test: there is no duplicate event and no product defect.
- PRE-EXISTING: no. The test is new in the correction range.
- All instances: this one test. The E70 test at :190-221 keeps the direct `progress.record` check, as the instruction allows.

## C3: `test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast` fails with `PermissionError` in a read-only checkout

- Lenses: L4 (S13-R5-L4-1) and the verify C10 remark.
- Tag: test-contract (local convention), class of R4-C10.
- Proposed severity: MINOR.
- File:line: `tests/test_task_parity.py:548` (`shutil.copytree(ROOT / 'src', copy / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'static'))`). The write is at :561 (`target.write_text(original.replace(old, new))`).
- Expected:
  - The test passes, or at least runs its mutation half, wherever the source checkout is read-only. The instruction says "the mutation check may use a temporary copy in the test", and that copy must be writable.
  - The repository convention, `tests/test_h5_static_tools.py:446-447`, uses `copy_function=shutil.copyfile`, which gives writable copies.
- Actual: `copytree` uses `copy2` and keeps the `-r--r--r--` modes, so the first mutation write raises. The `writers == leaves` assertion before the write passes. The test passed in the implementer's writable tree (full suite 6315 passed).
- Reproductions (verbatim):
  ```
  dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider tests/test_task_parity.py -k "r4_c10"
  >           target.write_text(original.replace(old, new))
  tests/test_task_parity.py:561:
  E       PermissionError: [Errno 13] Permission denied: '.../test_r4_c10_the_code_maps_equa0/copy/src/smi_tasks/worker.py'
  FAILED tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast
  1 failed, 19 deselected
  ```
  `work/hunt-L4/probe_copy_mode.py`, run with `python3 -I`:
  ```
  default copy2 (test_task_parity.py:548): mode -r--r--r-- -> PermissionError: Permission denied
  copy_function=shutil.copyfile (tests/test_h5_static_tools.py:447): mode -rw-r--r-- -> write ok
  ```
  The verifier's own run gave the same result: `1 failed, 24 passed`, the same `PermissionError`.
- Real or synthetic: real. The input is the read-only managed review worktree that this harness uses, with the documented managed pytest wrapper. In a writable worktree the test passes.
- PRE-EXISTING: no. The test is new in 72dd486.
- All instances: this is the only S13 test that copies `src` and writes into the copy (`git grep copytree -- tests`).

## C4: a stored `source_observations.policy` of a wrong type, or with an unparseable `expires_at`, makes TR4 answer 503

- Lens: L2 (S13-R5-L2-2).
- Tag: hostile-input (a stored value is untrusted).
- Proposed severity: MINOR.
- Decided list: this is the class of the known issues R2-C1 (a tampered `coverage` gives 503) and R4-C4 (an out-of-range stored timestamp gives 503). The hunter states this new evidence:
  - a different table and column, `source_observations.policy`;
  - the trigger is a wrong type or an unparseable value, not an out-of-range time;
  - in one TR4 read, the validity port (`readable_policy`, tolerant) treats the row as unreadable, but `run_lineage` (`policy_from_json`, strict) raises on the same row.
- File:line:
  - `src/smi_ingestion/support/reader.py:113` (`policy = policy_from_json(row['policy'])`);
  - reached through `src/smi_tasks/lineage/__init__.py:79` (`TaskLineage.read`) and `src/smi_tasks/lineage/current.py:99`.
- Expected: S13-G20, the task reads return 200 and show a wrong-type stored value as unreadable or empty. The tolerant decode is `readable_policy` (`src/smi_ingestion/evidence.py:65`, "an unreadable policy denies every purpose").
- Actual: TR4 answers 503 `unavailable` with `retry_kind` `same-read`.
- Reproduction (verbatim; `work/hunt-L2/test_probe_tr4_tamper.py` and `work/hunt-L2/test_probe_policy_trace.py`, run with `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q -s <probe>`):
  ```
  expires_garbage   {"http": 503, "state": "source_free", ... "error": {"code": "unavailable", ... "retry_kind": "same-read"}}
  expires_naive ('2099-01-01T00:00:00')          -> http 503
  expires_number (1e308), expires_object         -> http 503
  expires_fullwidth_digits ('２０９９-01-01T...') -> http 503
  policy_string ('"x"'), policy_array ('[]'), policy_null ('null'), policy_deep (depth 5000) -> http 503
  expires_garbage TaskLineage.read: ValueError: Invalid isoformat string: 'not a time' | smi_ingestion/evidence.py:43 _instant <- smi_ingestion/evidence.py:60 policy_from_json <- smi_ingestion/support/reader.py:113 run_lineage <- smi_tasks/lineage/__init__.py:79 read
  policy_string TaskLineage.read: TypeError: string indices must be integers, not 'str' | smi_ingestion/evidence.py:56 policy_from_json <- smi_ingestion/support/reader.py:113 run_lineage <- smi_tasks/lineage/__init__.py:79 read
  can_display_string TaskLineage.read: ok
  ```
- Real or synthetic: synthetic (a SQL tamper; no documented producer writes these policy values).
- PRE-EXISTING: yes. The review lead checked the base:
  - `git show 4499aa6:src/smi_ingestion/support/reader.py` has the same `policy = policy_from_json(row['policy'])` in `run_lineage`;
  - `git diff --stat 4499aa6 7cc96c9 -- src/smi_ingestion` shows no change;
  - at the base, `TaskLineage.read` (`src/smi_tasks/lineage/__init__.py:76`) already called `source.run_lineage`, and the retired `/tasks/TASK_ID/lineage` page used it (`src/smi_review/AGENTS.md:72`, `app.py:85` at the base).
  - What S13 adds is that the failure now surfaces through TR4 as a 503.
- All instances: every non-string or unparseable `expires_at`, a naive `expires_at`, and a policy that is not an object. A flag of the wrong type (`can_display: "yes"`) does not cause this failure.
