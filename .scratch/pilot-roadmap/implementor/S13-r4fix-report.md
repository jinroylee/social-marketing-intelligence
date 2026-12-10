# S13 correction round 4 report (S13-r4fix)

Dispatch: S13-r4fix. Generation: 1a05a042635841a6b68b635b5f453d4c. Ticket base: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Start: `git status` clean, then `git merge --ff-only coord/pilot-roadmap` to `224a24e`. Branch `integration/pilot-roadmap`, not pushed. Owner decision: S13-Q5.

Inputs:
- `reviews/S13-r4/accepted.md` (each correction instruction), `reviews/S13-r4/candidates.md`, `reviews/S13-constraints.md`, `contracts/S13-contract.md`.
- The active lessons (`harness/playbook/implementor.jsonl`) and the edge-case catalog of the control checkout, read only.

Scope:
- Fixed: C1 (MAJOR), C3, C7, C8, C9 and C10.
- Known issues, not changed: C2 and C4.
- No existing-test edit was made. The S13-Q3, Q3b, Q3c, Q3d and Q3e edits are as they were. No QUESTION came up.
- All database runs are managed runs (`dbtest_lock.sh --managed implementor`), one at a time. No managed run was stopped.

## Commits

| Commit | Kind | Finding | Content |
| --- | --- | --- | --- |
| `b9130d3` | test | C1 | `test(S13): failing regression for R4-C1` |
| `ac091dd` | fix | C1 | TR4 request time from the owner transaction. The class guard, the `current` docstring and `docs/tasks.md`. State checks in S13 tests before TR4 `data` |
| `9e3c3a6` | test | C3 | `tests/test_task_docs.py::test_r4_c3_the_t1_value_rule_matches_the_display_schema` (failing) |
| `6e2efe2` | docs | C3 | `docs/local-review.md` T1 facts value rule |
| `959bd5c` | test | C7 | E35 live polling (S13-new test edit) |
| `8323910` | test | C8 | E70 replay through the worker |
| `432e29d` | test | C9 | the strict Node walk |
| `72dd486` | test | C10 | the `ast` writer read of the owner sets |
| `7cc96c9` | docs | C9, C10 | `src/smi_review/static/client/AGENTS.md` test sentence |

Final code head: `7cc96c9`.

## C1 (MAJOR): TR4 request time

- **Test commit `b9130d3`.** `tests/test_task_reads_http.py::test_r4_c1_tr4_stays_governed_when_the_database_clock_leads_the_router_clock`.
  - Input: an F13 task published by `run`, served by `served_tasks`.
  - The control read uses the default clock. Then `client.app.api.clock = lambda: datetime.now(UTC) - timedelta(seconds=1)`.
  - It expects TR4 200 `governed`, the stages of the control read (and the literal stages), `frontier` `{'ingestion'}`, `display_valid_until` after `checked_at`, and TR2 `source_free`.
- **Before the fix.** Managed run `implementor-20261210173246-550`: 1 failed. `AssertionError: {'selection': {'kind': 'task_lineage', 'task_id': '60ef32e2-...'}, 'reason': 'unavailable'}`, `assert (200 == 200 and 'withheld' == 'governed')`.
- **Fix commit `ac091dd`.**
  - `TaskReads.lineage_read` (`src/smi_review/task_reads.py`) passes `request_time` to `compose_governed`. The value is the earliest owner `checked_at`, the same instant that `compose_governed` uses as the envelope `checked_at`.
  - It computes that value only when every owner value passes `owner_metadata_valid`. A broken owner value still gives the withheld read, as before.
  - The source-free branch and the owner-withheld branch (`task_reads.py:117`) do not change. In the owner-withheld branch, the validity port raised and returned no owner time.
  - The `TaskLineage.current` docstring now states its real return value (`{outcome, owners, data}` or `{outcome: withheld, reason}`). It did not return `checked_at`.
  - `docs/tasks.md` (TR4) states the rule.
- **After the fix.** Run `implementor-20261210173344-1461` (`test_task_reads_http.py`, `test_task_lineage_support.py`, `test_task_parity.py`, `test_task_lineage.py`) gave 116 passed and 1 failed.
  - The failure was my new state check in the parity test. The `discovery` kind has no support, so TR4 is correctly `source_free` there.
  - The check now accepts `governed` or `source_free`: not withheld, so `stages` exists. Run `implementor-20261210173846-2852`: 4 passed.
- **Non-binding test hardening (S13-new files).** The S13 tests that read TR4 `data` now check the content state first:
  - the helper `lineage` of `tests/test_task_lineage_support.py` (`governed`);
  - `tests/test_task_reads_http.py:199` (`governed`);
  - `tests/test_task_parity.py` E53 parity (not withheld).
- **Class check.** `test_r4_c1_every_governed_read_passes_the_owner_request_time` reads `src` with `ast`. It finds 4 `compose_governed` calls, and each now passes `request_time`:
  - `smi_review/decisions/governed.py:111`
  - `smi_review/graph_routes.py:100`
  - `smi_review/task_reads.py:125`
  - `smi_review/workspace.py:236`

  At `b9130d3`, the same read flags `task_reads.py:120` (`request_time` absent). That was the only instance.
- **The other `ApiRead` results without `request_time` are not affected.** They are source-free (`history.py`, `task_reads.py` TR1–TR3, the router bootstrap, the capabilities reads) or command receipts. `envelope` compares `checked_at` with the request time only for a governed result. Run `implementor-20261210173906-3024`: both R4-C1 tests passed.
- **Earlier reproduction (IMPLEM-001).** The round 3 one-time `KeyError: 'stages'` (run `implementor-20261210133531-61377`) has this cause. The new test reproduces it with a fixed 1 s lead, in place of the timing of the host.

## C3: T1 facts value rule (docs)

- **Test commit `9e3c3a6`.** `tests/test_task_docs.py::test_r4_c3_the_t1_value_rule_matches_the_display_schema`. In the `### Task screen T1` section of `docs/local-review.md` it requires:
  - no sentence that says an unknown code shows only `task.value.unknown`;
  - the `[data-task-facts]` line names the `task.lifecycle.*` text of the progress status fallback;
  - the same line names the `unknown` entry of the first map.
- **Before the fix.** Run `implementor-20261210173950-3570`: 1 failed (`'A code that the client does not know shows `task.value.unknown`, never the code.' is contained here`).
- **Fix commit `6e2efe2`.** `docs/local-review.md:650`:
  - Old: "... A code that the client does not know shows `task.value.unknown`, never the code."
  - New: "... `progress` shows the `task.lifecycle.*` text for the status fallback of an empty stored progress. ... A code that the client does not know shows the `unknown` entry of its first map (`task.phase.unknown` for `progress`), else `task.value.unknown`, never the code."
- **After the fix.** Run `implementor-20261210174001-3778`: `tests/test_task_docs.py` without E58, 4 passed. `check_docs` passed.
- **Class check.** `git grep task.value.unknown -- docs '*AGENTS.md'` finds two more sentences: `docs/local-review.md:660` (the kind table) and `src/smi_review/static/client/AGENTS.md:19`. Both already state the schema rule.

## C7: E35 polls while the worker runs (S13-new test)

- **Commit `959bd5c`.** `tests/test_task_recovery.py::test_e35_polling_and_a_new_client_from_the_saved_cursor_read_each_event_once_in_order`.
  - The loop now polls until the worker exits. A 60 s deadline bounds it; the earlier bound of 6 reads is gone.
  - An event counts as live when `process.poll() is None` after its read returns.
  - New assertions: `len(live) > 0`, and the live phases include one of `collecting`, `evidence_committed` or `canonical_committed`. The union assertions stay. The reconnect from the saved cursor stays.
- **Failing-then-passing.** The product passes at HEAD, so a near-miss copy shows the failure. In a temporary copy of the file (deleted), `process.wait(timeout=60)` comes before the poll loop: it polls only after the worker exits.
  - Run `implementor-20261210174032-4141`: the copy failed (`assert 0 > 0` at the `live` check), and the real test passed.
- **Class check.** E36, E37, E38 and E84 use pause points, not polling (candidate C7). No other S13 test polls a live worker.

## C8: E70 replay of one committed observation

- **Commit `8323910`.** `tests/test_task_events.py::test_r4_c8_e70_a_replayed_observation_commit_adds_no_evidence_event`.
  - Input: an F13 task. `run_one` has a `before_commit` fault at the first `canonical` commit. The commit order before it is `evidence`, `checkpoint` (it wrote `evidence_committed` for the first observation), `canonical`; the test asserts this order.
  - Before the replay, the events are `accepted`, `collecting`, `evidence_committed`.
  - A successor `run_one` (actor `successor`) completes with `usable_update`.
  - Then the sequences are 1..n with no gap, and the effects of that observation are exactly `evidence_committed`, `canonical_committed`. The task has one `evidence_committed`.
- **Result.** Run `implementor-20261210174147-4824`: 1 passed at HEAD. The product writes no duplicate, so there is no fix commit.
- **The replay path.** A probe recorded the commits of the successor (temporary file, deleted; run `implementor-20261210174159-5052`): `attempt`, `publication_recovery`, `reconcile`, `canonical`, `checkpoint`, `ingestion_finished`, ...
  - The successor replays the pending observation through `runner.resume` (the `pending` loop). It makes no second `evidence` commit.
  - No public fault point makes the run commit (`evidence.save`) return the existing observation. The evidence commit and the collection frontier commit together.
  - As the instruction says for this case, the direct `progress.record` assertion of `test_e70_repeated_waits_are_separate_events_and_a_replayed_commit_writes_nothing` stays as a unit check beside the new test.
- **Observation (not a finding of this round; no change).** A fault at the `checkpoint` commit right after the evidence commit (probe run `implementor-20261210174218-5246`, temporary file, deleted) gives no duplicate.
  - The successor writes no `evidence_committed` event for that observation: the events are `accepted`, `collecting`, `resumed`, `canonical_committed`, ...
  - The stored attempt `phases` also lacks it, so the events stay equal to the stored list (S13-Q6).

## C9: strict Node walk (S13-new test)

- **Commit `432e29d`.** `tests/client/tasks.test.mjs` test `R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code`.
  - The code union is every code of every map of `TASK_DISPLAY` (`code`, `actor` and `counts` leaves), plus the keys of `TASK_STATUS_TEXT` and `TASK_OUTCOME_TEXT` (the coded wire values of the `NOT_SHOWN` keys `events[].status` and `events[].outcome`).
  - In each baseline and each leaf render (each code and `zz_unknown_code`) in EN and KO, no element `ownText` word equals a code of the union. No expected text is left out, and attributes are not checked.
  - For every code of every map, the EN and KO texts do not equal the code and do not hold it as a word.
- **Exemptions.** The literal `CODE_WORDS` lists 16 codes that are also ordinary words of a catalog text, each with the catalog text that holds it. A test row checks that each entry is a code and a word of some catalog text.
  - The words: `resumed`, `pending`, `prepared`, `partial`, `ingestion`, `publication`, `collection`, `unknown`, `available`, `failed`, `failure`, `interpretation`, `published`, `retrieve`, `returned`, `snapshot`.
  - The other 120 codes are checked. These include every code with `_`, and `collecting`, `completed`, `waiting`, `queued`, `running`, `human`, `automation`, `applied` and `skipped`.
- **Failing on mutations, passing at HEAD.** Each mutation was made in the source file and then restored with `git checkout`:

  | Source | R3 walk | R4-C9 |
  | --- | --- | --- |
  | HEAD | pass | pass |
  | M4: KO `'task.discoveryReason.capture_stale': 'capture_stale'` | pass | fail |
  | M3: the timeline row also shows `String(event.status)` | pass | fail |
  | restored | pass | pass |

## C10: owner sets from the writers (S13-new test)

- **Commit `72dd486`.** `tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast`. `_writer_sets(root)` reads the files below with `ast`, and the schema SQL with a regular expression:

  | Set | Writers read | Values |
  | --- | --- | --- |
  | `run_status` | each `evidence.finish` call (a name argument reads the literals that its function assigns to that name), each `UPDATE ingestion_runs ... SET status='x'`, the column default | `completed`, `partial`, `running`, `waiting` |
  | `observation_status` | each `evidence.mark` call, each `UPDATE source_observations ... SET status='x'`, the column default | `applied`, `pending`, `quarantined`, `skipped` |
  | `enforcement` | the `'enforcement'` dict values of `smi_tasks/schedules/allowance.py` | `atomic_unique_new_posts` |
  | `decision` | the `decision` assignments of `DiscoveryHistory.decide` and the `discovery_history` CHECK | `retrieve`, `skip` |
  | `reason` | the `reason` assignments of `decide` | 11 values |
  | `stage` (non-binding) | `TaskLineage._stages` | 10 values |
  | `execution` (non-binding) | the `execution.state` value of `smi_tasks/store.py` | 5 values |

- **Assertions.**
  - Each read set equals its map of `TASK_DISPLAY`, `TASK_STAGE_TEXT` or `TASK_EXECUTION_TEXT`.
  - The sets also equal independent literals (IMPLEM-022), so a reader that finds nothing cannot pass.
  - On a copy of `src` in `tmp_path`, three mutations each add a value to the read set:
    - `evidence.finish(run_id, 'failed')` in `smi_tasks/worker.py`;
    - `'enforcement': 'atomic_unique_new_posts' if counts else 'best_effort'` in `allowance.py`;
    - a second `evidence.mark` status in `smi_ingestion/runner.py`.
- **The existing S13 tests now use these sets.** In the R3 owner test (`test_r3_c1_the_display_schema_equals_the_wire_and_the_owner_sets`) and in `test_c12_the_value_maps_equal_the_owner_lists`, these sets replace the typed literals:
  - the run status, the observation status, the enforcement and the decision (and the two substring checks);
  - the discovery reasons (through the deleted helper `_assigned_literals`);
  - the execution and stage sets.
- **Remaining literal.** The publication availability set stays a typed literal. Several knowledge-owner modules write it, and the C10 binding list does not name it.
- **Result.** Runs `implementor-20261210174603-7500` (1 passed) and `implementor-20261210174640-7858` (`r4_c10`, `r3_c1`, `c12`: 5 passed). Run `implementor-20261210174654-8018`: the E46 guard and C10 passed after a size check before `assert all(writers.values())`.

## Docs

- `docs/tasks.md` TR4: the request time rule (C1).
- `docs/local-review.md:650`: the T1 facts value rule (C3).
- `src/smi_review/static/client/AGENTS.md:19`: the walk finds no code word in any element text, and one literal list in the test names the codes that are ordinary catalog words; the owner sets come from an `ast` read of the writers (C9, C10). `check_docs` rejects a test-local name in this file, so the sentence does not name `CODE_WORDS`.

## Lessons and catalog

- IMPLEM-001: the round 3 `KeyError: 'stages'` reproduction is now a fixed-clock regression test.
- IMPLEM-011: one structural guard for the class of C1 (every `compose_governed` call passes `request_time`).
- IMPLEM-014: docs in the same commit set, and `git grep` for each sentence of the corrected rule.
- IMPLEM-017: each correction instruction maps to an assertion (the table above).
- IMPLEM-019: the sibling instances of each finding (C1 class check, C3 grep, C7 and C8 sibling tests, C9 event status and outcome, C10 stage and execution).
- IMPLEM-021: one owner per value set, read from the writers.
- IMPLEM-022: independent literal expectations beside the `ast` read, and a size check before each every-item check.
- Catalog rows C5.1, C6.1 and C8.4.

## Record

- **Recorder.** `tools/check_record.py --base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 --label S13-r4fix` at the final code head `7cc96c9`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/7cc96c9efbeb-1796892470461929000-58343637ae4e4cf6ba30dac153460ced.json`.
  - Exit 1 (CHECK_FAILED), `valid` true, `source_unchanged` true.
  - Diagnostics: 5 PROTECTED_CHANGE (the five AGENTS.md paths), 29 TEST_CHANGE and 22 ASSERTION_CHANGE (the approved S13-Q3, Q3b, Q3c, Q3d and Q3e lines).
  - The diagnostic list is line for line the same as the S13-r3fix record at `2ba4b00`. All edits of this round are in S13-new files, docs or product code.
- **Static check.** `uv run --locked python tools/check.py --static` at `7cc96c9` exits 1. It compares with the parent commit and lists one line: PROTECTED_CHANGE `src/smi_review/static/client/AGENTS.md`. The later stages, run by hand, pass:
  - ruff;
  - mypy (13 changed files against the ticket base);
  - import contracts (11 kept);
  - docs freshness;
  - client catalogs (827 keys in EN and KO, 453 references).
- **Full suite.** One serial managed run at `7cc96c9`, run ID `implementor-20261210174804-9345`: 6315 passed, 0 failed, in 5961.93 s (1:39:21). Exit 0.
- **Node.** At `7cc96c9` (`node --test` over the sorted `tests/client/*.test.mjs`, as `tools/check.py` runs it): 138 tests, 138 pass, 0 fail, 0 cancelled. The R3 walk: 48 code leaves, 1102 renders. `node tools/check_client.mjs` passed.

## Known limits

- C2 and C4 are known issues and are not changed.
- C8: no public fault point gives a replay in which the run commit returns the existing observation (see C8).
- C10: the publication availability set stays a typed literal (see C10).
- C9: the 16 exempt words are not checked as raw codes on the screen. The R3 walk still checks each of them at its own leaf (the `data-value` element shows the catalog text).
