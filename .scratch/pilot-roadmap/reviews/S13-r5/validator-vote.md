# S13 review round 5: Validator vote (blind third vote)

- Voter: validator (claude-opus-5-5), generation 90fec8924c824c6599e7f7f32ea91381, dispatch S13-r5-validate.
- Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/90fec8924c824c6599e7f7f32ea91381/tree; `git rev-parse HEAD` = 248050a20e4f0323d4cd072d00acef22ad73ce79 (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD). Product files equal 7cc96c9.
- Method: own probes only. Node mutations ran on a `git archive` copy in the scratchpad (/private/tmp/claude-501/s/849834078334/scratchpad/c1). The database probes ran from scratchpad files through `dbtest_lock.sh --managed validator` (run IDs validator-20261210195711-55920, -195742-56968, -195800-57478, -195854-58298, plus one trace run). Nothing was written in the tree. No full suite was run (the record at 7cc96c9 shows 6315 passed).
- Root causes: the four candidates do not share a root cause. C1, C2 and C3 are three separate gaps in the round 4 narrow test corrections (R4-C9, R4-C8, R4-C10). C4 is a pre-existing gap in a product read (the class of R2-C1, R2-C11 and R4-C4).
- Round 5 routing (S13-Q5): I vote all four MINOR, so none of them goes back to the implementer under the round 5 rule. The correction instructions below are for the case where a candidate is accepted later.

## C1: the R4-C9 strict walk does not see raw `events[].outcome` or codes in the 16 global `CODE_WORDS` exemptions

**Vote: REAL. Severity: MINOR.**

Severity reason: the binding sentence of CORRECTION INSTRUCTION C9+C10 layer 1 ("no element `ownText` token equals any code of the union … plus the coded wire values of the `NOT_SHOWN` keys (`events[].status`, `events[].outcome`)") is not checked for `events[].outcome` or for the codes that are only exempt words. But no product instance exists at HEAD, and the failing inputs are mutated copies, so the input is synthetic and the severity is MINOR at most. No acceptance criterion fails.

Evidence (own reproduction, own mutations on a scratchpad copy; `node --test --test-name-pattern='R4-C9|TASK_DISPLAY walk' tests/client/tasks.test.mjs`):
```
HEAD control (full file)                              -> ℹ tests 23 ℹ pass 23 ℹ fail 0
m5: eventRow + raw String(event.outcome)              -> ✔ TASK_DISPLAY walk  ✔ R4-C9   (pass 2, fail 0)
m3: eventRow + raw String(event.status)  (control)    -> ✖ R4-C9: AssertionError: task baseline (en)   (pass 1, fail 1)
m8: head + `Phase ${task.failure.phase}`              -> ✖ TASK_DISPLAY walk: task.failure.phase=interpretation (en): raw code shown
                                                         ✔ R4-C9   (pass 1, fail 1)
```
- Cause 1, the fixture: `event()` at `tests/client/tasks.test.mjs:61` sets `status: 'collecting', outcome: null`. `CODE_UNION` (:630-631) contains every key of `TASK_OUTCOME_TEXT`, but no rendered event carries one, so a raw render of `outcome` is never tested.
- Cause 2, the exemptions: `codeTokens` (:652-653) drops every `CODE_WORDS` token in every element and in both locales. This includes KO, where no reason applies (each reason cites an EN text). So a raw `failure.phase` code passes R4-C9. m8 is caught only by the older R3 walk, and only because that walk compares against its own baseline.

CORRECTION INSTRUCTION C1 (test only; covers C1)
- Behaviour to reach (binding: R4 instruction C9+C10 layer 1 and step-back test plan 2):
  - (a) The R4-C9 walk renders the event root with events that carry every code of `TASK_STATUS_TEXT` as `status` and every code of `TASK_OUTCOME_TEXT` as `outcome`, plus `zz_unknown_code`. A single event page with one event per value is enough.
  - (b) A `CODE_WORDS` exemption applies only in an element whose `ownText` contains a catalog text of the active locale that holds the word as a token. Outside such an element, and in a locale where no catalog text holds the word, the code counts.
  - Non-binding: keep the `CODE_WORDS` reasons, and derive the allowed texts per locale from `catalogs[locale]`.
  - Every symbol named here exists at HEAD in `tests/client/tasks.test.mjs`: `event`, `CODE_UNION`, `CODE_WORDS`, `codeTokens`, `TASK_STATUS_TEXT`, `TASK_OUTCOME_TEXT`, `catalogs`, `walkScreen`.
- Failing regression test (commit first): strengthen `tests/client/tasks.test.mjs` test `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code`, or add `R5-C1: a raw events[].outcome or an exempt-word code outside its catalog text fails the strict walk`.
  - Input: the walk stubs, with the events of (a).
  - Expected: it passes at HEAD and fails on each of these copies:
    - m5: `eventRow` appends `rows.text('span', () => String(event.outcome), {})`;
    - m8: the summary appends `Phase ${task.failure.phase}`;
    - a raw `historical_coverage.market_coverage` = `unknown`;
    - M3 and M4 (from round 4) still fail.
  - Show the mutation runs in the report. Do not commit the mutations.
- Scope limits: `tests/client/tasks.test.mjs` only. No product change. If the stronger walk finds a product instance at HEAD, report it to the coordinator as a finding and do not fix it in this change.

## C2: the R4-C8 test does not replay the observation commit that its name and docstring describe

**Vote: REAL. Severity: MINOR.**

Severity reason: E70 requires that "the replayed commit adds no `evidence_committed` event and raises no error". The successor in this test never replays the commit, so the test name and docstring state coverage that does not exist (a test that asserts its own reading). The task path is real, but the defect is in a test, not in a product result. This is MINOR, and no acceptance criterion fails.

Evidence (own probes; scratchpad `c2/test_v_c8_probe.py` wraps `EvidenceStore.save` around the unchanged test; `c2/test_v_c8_faults.py` tries each public fault point):
```
PROBE saves (item_index, row_existed_before): [(0, False)]
PROBE existing-branch hits: 0                                   (R4-C8 test itself, 1 passed)
PROBE at=evidence   first_saves=[(0, False)] successor_saves=[(0, False)] events_after_fault=['accepted','collecting'] evidence_committed=1
PROBE at=checkpoint first_saves=[(0, False)] successor_saves=[]           events_after_fault=['accepted','collecting'] evidence_committed=0
PROBE at=canonical  first_saves=[(0, False)] successor_saves=[]           events_after_fault=['accepted','collecting','evidence_committed'] evidence_committed=1
3 passed
```
- No fault point makes the successor take the `existing` branch of `EvidenceStore.save` (`src/smi_ingestion/evidence.py:193-199`).
  - `save` advances `records_used` in the `evidence` transaction (`runner.py:249-252`).
  - A successor therefore reprocesses the pending row (`runner.py:194-196`) or saves a fresh row after a rollback.
- So the instruction's fallback clause applies ("If no public fault point gives this replay, say so in the report"). The neutral r4fix summary does not say so, and the test docstring says "the successor replays that observation".
- An observation outside the candidates (not a vote): with the fault at `checkpoint`, an observation commits, and neither the stored phase nor the event is written. The final `evidence_committed` count is 0.
  - The worker writes both in one `checkpoint` transaction (`src/smi_tasks/worker.py:169`, S13-G6), so the events follow the stored list (S13-Q6). This gap is in the stored list, which existed before S13.
  - I did not query the stored `phases` column directly.

CORRECTION INSTRUCTION C2 (test and report only; covers C2)
- Behaviour to reach (binding: E70, S13-G5 and the fallback clause of R4 instruction C8):
  - Rename the test and correct its docstring, so that they state what it checks: after a fault at the first `canonical` commit, the successor reprocesses the pending observation and adds no second `evidence_committed` event.
  - State in the correction report that no public fault point gives an observation replay, and cite the three fault points above.
  - Keep the direct `progress.record` check in `test_e70_repeated_waits_are_separate_events_and_a_replayed_commit_writes_nothing` as the unit check of the replay clause.
  - Non-binding: add a unit check beside it. Call `EvidenceStore.save` again with the same `(run_id, item_index)`, assert that it returns the stored observation ID, and assert that `progress.record` of the stored `evidence_committed` effect identity adds no row.
- Failing regression test: none is possible for the product. The product is correct, and the change is a name, a docstring and a report statement. If the non-binding unit check is added, it must pass at HEAD. Show that it fails on a copy where `progress.record` lacks `ON CONFLICT DO NOTHING`.
- Scope limits: `tests/test_task_events.py` (S13-new) and the report only. No product change. No edit of existing (pre-S13) tests.

## C3: `test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast` fails with `PermissionError` in a read-only checkout

**Vote: REAL. Severity: MINOR.**

Severity reason: no acceptance criterion or contract row fails. The R4 instruction expects that "the mutation check may use a temporary copy in the test", and that copy must be writable.
- The input is real: this managed read-only worktree, run with the documented managed wrapper.
- The test gives a wrong result (it fails) in that checkout. The recorded check at 7cc96c9 passes in a writable tree (6315 passed).
- So this is not "the check fails" (BLOCKER). It is a wrong result on a rare reachable input, which is MINOR.

Evidence (own run, `dbtest_lock.sh --managed validator -- uv run --locked pytest -q -p no:cacheprovider tests/test_task_parity.py -k "r4_c10"`; `ls -l src/smi_tasks/worker.py` → `-r--r--r--`):
```
tests/test_task_parity.py:561:
E       PermissionError: [Errno 13] Permission denied: '/private/var/folders/.../test_r4_c10_the_code_maps_equa0/copy/src/smi_tasks/worker.py'
1 failed, 19 deselected, 1 warning in 1.73s
```
- `:548` uses `shutil.copytree` with the default `copy2`, which keeps the read-only modes.
- The repository already solves this in `tests/test_h5_static_tools.py:440-450` (`copy_sources`): it copies with `copy_function=shutil.copyfile` and adds `stat.S_IWUSR` to every copied path. Its docstring states the read-only review-reader reason.
- `git grep copytree -- tests` shows that `:548` is the only S13 test that writes into a copy.

CORRECTION INSTRUCTION C3 (test only; covers C3)
- Behaviour to reach (binding: R4 instruction C9+C10, "The mutation check may use a temporary copy in the test"; the copy must be writable whatever the source modes are):
  - In `tests/test_task_parity.py`, copy `src` with `copy_function=shutil.copyfile`, keep the existing `ignore_patterns('__pycache__', '*.pyc', 'static')`, and add the owner write bit to every copied path, as `copy_sources` does.
  - Non-binding: factor the mutation half into a helper that takes the source root, for example `_mutated_writer_sets(source_root, tmp_path)` around the existing `_writer_sets`.
  - Do not import from `test_h5_static_tools`; a cross-test import couples the two modules.
- Failing regression test (commit first): `tests/test_task_parity.py::test_r5_c3_the_writer_mutation_check_runs_from_a_read_only_source`.
  - Input: a copy of `ROOT / 'src'` in `tmp_path`, set to modes 0o444 (files) and 0o555 (directories), given as the source of the mutation step.
  - Expected: each of the three mutations (`run_status`, `enforcement`, `observation_status`) gives a set different from the leaves.
  - It fails at HEAD with `PermissionError`.
  - Restore the write modes in a `finally` block, so that `tmp_path` cleanup works.
- Scope limits: `tests/test_task_parity.py` (S13-new) only. No product change. No change to the other `copytree` users.

## C4: a wrong-type or unparseable stored `source_observations.policy` makes TR4 (and TR2) answer 503

**Vote: REAL. Severity: MINOR. PRE-EXISTING (in the owner reads; S13 newly exposes it through TR2 and TR4).**

Severity reason: S13-G20 requires that "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty", and TR2 and TR4 answer 503 instead. But the input is a SQL tamper that no file in the tree and no documented producer writes, so the input is synthetic and the severity is MINOR at most. This is the class of the known issues R2-C1, R2-C11 and R4-C4.

Evidence (own probe `c4/test_v_c4_probe.py`: an F13 task run to `usable_update`, then `UPDATE source_observations SET policy=…` for the task's run, then TR2 and TR4 over loopback):
```
PROBE control:            rows=0 TR2=200 TR4=200 state=governed error=None
PROBE expires_garbage:    rows=1 TR2=503 TR4=503 state=source_free error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', ...}
PROBE expires_number:     rows=1 TR2=503 TR4=503 (same error)
PROBE policy_string:      rows=1 TR2=503 TR4=503 (same error)
PROBE policy_array:       rows=1 TR2=503 TR4=503 (same error)
PROBE can_display_string: rows=1 TR2=200 TR4=200 state=governed
PROBE tasks.status TypeError string indices must be integers, not 'str' | smi_ingestion/evidence.py:56 policy_from_json
  <- smi_ingestion/support/reader.py:363 read <- smi_knowledge/publications/store.py:233 read <- smi_tasks/notifications/store.py:68 _view
  <- smi_tasks/notifications/store.py:61 read_task <- smi_tasks/status.py:293 status <- smi_tasks/store.py:469 status
```
- The candidate covers only TR4. **TR2 fails too**, through a second strict decode, the `lost` check at `src/smi_ingestion/support/reader.py:363`. TR2 reaches it through `CompletionInbox.read_task` (`status.py:293`), the same path as the known issue R2-C11.
- The TR4 site is `reader.py:113` (`run_lineage`), and `:405` is a third strict decode in the same reader.
- `git diff --stat 4499aa6 7cc96c9 -- src/smi_ingestion src/smi_knowledge src/smi_tasks/notifications` shows no change in these owners, so the decode sites existed before S13.

CORRECTION INSTRUCTION C4 (covers C4: both layers, TR2 and TR4)
- Behaviour to reach (binding: S13-G20 and S13-Q8):
  - With a stored policy that is not an object, has a wrong-type key or has an `expires_at` that cannot be read, TR2 and TR4 answer 200.
  - That observation reads as having an unreadable policy, which denies every purpose (the `readable_policy` rule, `src/smi_ingestion/evidence.py:65`). TR4 leaves it out of `support` and counts it in `support_restricted`. TR2 keeps its other facts.
  - Layers:
    - (1) `support/reader.py:113` (`run_lineage`), and `:405` if it is on the same read path;
    - (2) `support/reader.py:363` (`lost` in the publications support read).
  - At `:363`, an unreadable policy must NOT count as a retention loss. A retention loss leads to `purge`, a permanent tombstone. A tamper must not turn a read into a destructive write (S13-G17: "a read never changes task or event data", and a tombstone goes beyond "delete expired source data as the existing reads do").
  - Note: `readable_policy` takes JSON text, but psycopg returns `JSONB` as a decoded value. A caller must re-encode the value or use a value-taking variant. Non-binding: add a value-taking variant in `smi_ingestion.evidence`.
- Scope limits and decision:
  - Both layers are in `smi_ingestion`, outside the "shared task reader" that S13-G20 allows to change, and `reader.py:363` also serves non-task governed reads.
  - So the change needs an owner approval for the extra scope, or it stays a known issue. I recommend a known issue in the R2-C1/R2-C11/R4-C4 class, because it is MINOR and synthetic and round 5 sends back only MAJOR and BLOCKER findings.
  - No change to `policy_from_json` behaviour for valid data, and no change to the write paths (`canonical.py`, `retrieval/*`, `dependencies.py`).
- Failing regression test (commit first): `tests/test_task_reads_http.py::test_r5_c4_a_wrong_type_stored_source_policy_keeps_tr2_and_tr4_at_200`, parametrized over `expires_at` = `"not a time"`, `expires_at` = `12345`, `policy` = `"x"` and `policy` = `[]`.
  - Input: an F13 task run by `run` (`task_events_support.campaign_task`, `run`), then the SQL tamper of its run's `source_observations.policy`, served by `served_tasks`.
  - Expected: TR2 200. TR4 200 `governed`, the observation absent from `data['support']`, and `support_restricted` 1.
  - The `source_observations` row and its `retrieval_purged` value are unchanged by the reads (no tombstone).
  - At HEAD both reads give 503 `unavailable`.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
