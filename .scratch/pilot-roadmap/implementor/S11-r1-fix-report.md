# S11 correction round 1 report

Ticket base: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. Starting head: `dc146f9` (code head `5781c1e`). Final code head: `9aef968`. Accepted findings: `.scratch/pilot-roadmap/reviews/S11-r1/accepted.md`, copied from the control checkout. `reviews/S11-constraints.md` was copied over the tree copy, which added 3 lines: S11-R1-C6, C14 and C12.

C13 was rejected, and nothing was changed for it.

## Per finding

Each section gives the test commit, the fix commit, the failing-then-passing output and the response. All failing runs went through the managed wrapper. The one exception is the pure C16 run, which uses no database.

### C1 (MAJOR): a policy added after a post-S11 live activation

- **Test:** `f4add83`. `tests/test_source_selection_live.py::test_r79_a_policy_added_after_post_s11_activation_is_a_changed_route_configuration`.
- **Fix:** `f04c41b`. `AcquisitionTasks.submit_scheduled` (`src/smi_tasks/store.py`).
  - When the recorded authority is post-S11 (it has `capability`), the current authority holds `capability` and `selection_policy` exactly as `discovery_configuration` returns them, so an added, removed or changed policy is refused.
  - The legacy branch (no `capability`) still compares without both keys and keeps the baseline-digest check.
- **Output:** run `implementor-20261130141645-140` gave 4 failed, 2 passed (C1 and the three C18 scalars). After the fix, run `implementor-20261130141713-500` gave 46 passed. These are the live selection and schedule tests, including R78, R79 and R80.
- **Response:** fixed. Only the tick comparison changed. The worker rebuild was not changed (non-binding line).

### C18 (MINOR): a non-object recorded `route_authority` raised in the tick

- **Test:** `5d81e79`. `test_scalar_recorded_route_authority_is_a_refused_occurrence` for `5`, `true`, `1.5`, with the controls `"text"` and `[1]`.
- **Fix:** `f04c41b`, the same edit as C1. A non-dict recorded authority raises `live_schedule_route_configuration_changed` before the legacy branch.
- **Output:** the three scalars failed with `TypeError: argument of type 'float' is not iterable` at `store.py:233`. All five pass after the fix.
- **Response:** fixed.
- **Class search:** `worker.py` `key in recorded` on `scope.schedule.route_authority` comes after the execution-digest check. A tamper of the configuration row does not reach it, as the instruction says, so it is left as is.

### C5 (MINOR), C16 (MINOR), C17 (MINOR): one rank-input boundary in `src/smi_ingestion/adapters/selection.py`

- **Tests:**
  - C5, `fe3920c`:
    - `test_selection_policy.py::test_r29_publication_time_outside_the_utc_range_is_an_unknown_input`, two times;
    - `test_source_selection_tasks.py::test_r29_extreme_offset_publication_time_ends_terminally`;
    - `test_source_selection_live.py::test_r29_extreme_offset_live_publication_time_ends_terminally`.
  - C16, `787bfb1`: `test_r14_bucket_is_the_exact_floor_at_the_edges` (4 times) and `test_r14_exact_floor_orders_two_candidates_across_the_epoch`.
  - C17, `ca58252`: `test_source_selection_gatefix.py::test_rank_inputs_read_round_trips_every_written_value` (3 cases).
- **Fix:** `5eea0f5`.
  - `selection.utc()` gives None for a time with no UTC value. `rank` (known or unknown) and `rank_inputs` both use it, so the ranking and the rank inputs agree.
  - `bucket` is `(published_at - epoch) // timedelta(days=days)`, in integer arithmetic.
  - `count` bounds the engagement value to 0..`MAX_RANK_VALUE` (10**18). `rank` and `rank_inputs` apply it, so a larger value is an unknown input that `unknowns` lists.
  - The reader `_rank_projection` (`support/reader.py`) uses the same bound. A bucket is accepted when `abs(bucket) <= MAX_RANK_VALUE`, which covers every written bucket, negative ones included. The R34 tamper values (`int4300`, `e400`, `1e400` and others) stay null.
- **Output:**
  - C5 run `implementor-20261130141920-1619`: 4 failed, all with `OverflowError: date value out of range` at `selection.py:92`.
  - C16 pure run: 3 failed (`-1` vs `0`, `2932896` vs `2932897`, order `[2, 1]`).
  - C17 run `implementor-20261130141954-2009`: 3 failed (`recency_bucket -719162 -> None`, `engagement 10**18+1 -> None`).
  - My first reader change accepted any int, and run `implementor-20261130142034-2488` then showed that the R34 tamper rows read huge ints. So I bounded the writer and gave the reader the same bound, as above.
  - After the fix, run `implementor-20261130142920-7192` gave 419 passed: the selection, tasks, live, gate-fix, keyword and live discovery files.
- **Test expectation corrected in my S11-new file:**
  - The live C5 test first expected `completed`. Without a policy, the live route ends `failed` / `discovery_selection_unassessable`. I probed both with and without a policy and got the same result, so the test expects that pair now ("the same terminal outcome as without a policy").
  - I added `test_r30_engagement_above_the_recorded_range_is_an_unknown_input` with the fix.
- **Response:** fixed. `parse_time`, the scope match and the runner except list did not change.

### C2 (MAJOR) and C3 (MINOR), class F

- **Tests:**
  - C2, `1089ae0`:
    - `test_source_selection_gatefix.py::test_r86_oversized_rank_one_record_omits_every_ranked_candidate_not_collected_run_failed`;
    - `test_first_evidence_save_failure_keeps_the_ranked_selection`, a class instance: the first save fails with `payload_storage_unconfigured`.
  - C3, `5bd98f2`: `test_worker_raised_input_changed_after_a_partial_run_omits_the_remaining_ranks`.
- **Fix:** `f0f59b8`.
  - **(a) Collector and runner layer.**
    - New `CollectionFailure(EvidenceError)` with a `frontier` checkpoint, and `CollectedBatch.frontier`.
    - `KeywordFixtureCollector.collect` wraps the post-ranking emission. A raise (`byte_limit_reached`, a reference, time or policy error) becomes `CollectionFailure(code, {'position': p, 'selection': saved})`. Every emitted batch carries the same frontier.
    - `TikTokKeywordCollector` sets the frontier `{**following, 'selection': ...}` on its terminal record batches.
    - `IngestionRunner.resume` advances the run to the frontier with 0 request attempts and 0 bytes. It does this in the same `collection_failed` transaction as the issue, for a collect raise and for a failed first save. There is no extra request or record. The resume check `invalid_discovery_checkpoint` is unchanged, because the frontier holds the same selection.
  - **(b) Worker layer.** `OfflineTaskWorker._run_one` calls `EvidenceStore.close_selection(run_id, not_collected_run_failed)` on `execution.transaction` before `_finish(..., 'failure')`, for every failure that it raises after the run starts.
- **Output:**
  - Run `implementor-20261130143643-9518`: 3 failed. The two C2 cases had a `None` checkpoint selection. The C3 case lacked the 5 entries `[1, 8, 3, 4, 7]`.
  - The saved position in the C3 test is 1, as the Validator said.
  - After the fix, run `implementor-20261130143904-10829` gave 315 passed: live, gatefix, gatefix2, tasks and supplementation. These include R85, R86 at rank 2 and R90.
- **Class instances fixed:**
  1. a collect raise at the first emission (C2);
  2. a failed first evidence save, offline (`test_first_evidence_save_failure_keeps_the_ranked_selection`);
  3. a failed live evidence save (`test_source_selection_live.py::test_first_live_evidence_save_failure_keeps_the_ranked_selection`, added with the fix);
  4. the worker-raised `input_changed` (C3);
  5. the other worker-raised failures in the same handler: `offline_input_unavailable`, `unsupported_task_route`, `invalid_collection_wait` from the runner, and later-phase `EvidenceError`s.
- **Class instances checked, already safe:**
  - The issue-report path (limits, `unsupported_batch_size`, a later collect failure) already calls `close_selection`.
  - `LiveDiscoveryUnavailable` and `_CostDispatchBlocked` are waits, not terminal states.
  - `_refuse_before_dispatch` runs before any run exists.
- **Response:** fixed. The omission reason set, the read projection and the limit path did not change. No omission is derived at read time.

### C4 (MAJOR): supplemented live task

- **Test:** `d91f31b`. `test_source_selection_live.py::test_ac8_supplemented_live_task_keeps_its_checkpoint_selection` and `test_ac8_supplemented_out_of_window_live_task_keeps_its_omission`.
- **Fix:** `1fc96a9`. `ProfileSupplementation.collect` (`src/smi_tasks/supplementation/__init__.py`) carries the primary `selection`, `phase` and `position` at the top of the select-phase checkpoint. It also carries them into the profile batch checkpoint (`_selection_keys`).
  - Every stop return keeps that checkpoint.
  - The collected count stays right (phase `completed`), so a later limit or failure close does not omit the collected rank 1.
  - An unpinned run carries nothing, so its checkpoint and the profile dispatch identity do not change.
- **Output:**
  - Run `implementor-20261130143724-9935`: 2 failed, `('not_started', 0, [])`.
  - After the fix: `recorded`, ranked 1 and no omission; and `recorded`, ranked 0 and `outside_query_scope`. Both pass in the 315 run above, with all of `test_supplementation.py`.
- **Response:** fixed. Supplementation decisions, budgets, billing, readers and the unsupplemented path did not change.
- **Not changed:** `src/smi_tasks/supplementation/AGENTS.md`. It is not on the protected-change list, and none of its sentences states the checkpoint keys.

### C6 (Answerer: new status `not_applicable`)

- **Test:** `3fbd0fd`. `test_source_selection_tasks.py::test_c6_every_supplied_reference_task_reads_not_applicable`, for a task admitted now and for a legacy-schema task. Each case checks that the scope has no `capability` or `selection_policy`, and reads the status while queued and after the run. The docs status lists in `test_source_capability_docs.py` now include `not_applicable`.
- **Fix:** `55b31d5`. `_selection` returns `{"status": "not_applicable"}` when `scope.route == 'fixture-json'`. This is an equality test, so a list or object route still reads `unreadable`.
  - docs/tasks.md, docs/source-integrations.md (six statuses) and docs/data-model.md are updated.
  - No API or client description lists the status set (`git grep`).
- **Output:** run `implementor-20261130144344-12387` failed with `{'status': 'legacy_unrecorded'} != {'status': 'not_applicable'}`. After the fix, run `implementor-20261130144436-12910` gave 274 passed: tasks, history, docs, `test_tasks.py` and gatefix2.
- **S11-new test expectation changed:** `tests/test_source_selection_history.py::test_r52_...`, renamed `..._reads_not_applicable`. That task is a `fixture-json` campaign task.
- The pre-S11 discovery task still reads `legacy_unrecorded` (`test_source_selection_tasks.py` R53, unchanged).
- **Response:** fixed.

### C7, C8, C9, C10, C11 (MINOR, docs)

- **Tests:**
  - `cfd298b` C7: `test_no_read_time_omission_derivation_text`.
  - `dab7013` C8: `test_source_order_sentences_name_the_selection_policy_condition`.
  - `1f46496` C9: `test_live_schedule_authority_list_names_the_pin_and_the_policy`.
  - `c15170e` C10: `test_development_reference_table_lists_sources_and_offline_selection`.
  - `d6782a9` C11: `test_data_model_names_the_hg3_limit_for_discovery_history`.
  - All five are in `tests/test_source_capability_docs.py`, and all five failed for the named reason.
- **Fix:** `5ab3047`.
  - **C7:** `src/smi_tasks/AGENTS.md`, plus the `_selection` docstring in `55b31d5`. Every omission reason comes from the run checkpoint, which the worker closes. The AGENTS.md sentence also states the C1/C18 tick and the C6 status (IMPLEM-014). That file is already on the protected-change list, and the CLAUDE.md symlink is unchanged.
  - **C8:** `proposal_views.py`.
    - The form copy states both conditions.
    - The detail states source response order only without `selection_policy` in the saved scope. Otherwise it states the bounded recency and engagement order of the pinned selection policy.
    - The docs/tasks.md and docs/user-guide.md sentences are qualified.
    - There is no import of `smi_ingestion.adapters`, and the AC12 test passes.
  - **C9:** the docs/tasks.md authority list adds "the capability pin and, when configured, the selection policy (activations after S11)". The denial sentence names the pin, the added, removed or changed policy and a non-object authority. The roadmap Acquisition row says that recency and engagement ordering inside one bounded sample is installed (S11), and that broader selection and trend stay future work.
  - **C10:** docs/development.md has a new `sources` row, `selection` in the `offline` row, and a new `offline.selection` row with the seven keys, `1–366` and `invalid_selection_policy`.
  - **C11:** docs/data-model.md names the tolerant reads and states the S11-HG3 limit for `discovery_history.retrieval_context` (more than 4,300 digits). The history loader did not change.
- **My S11-new test, corrected in the fix commit:**
  - The C8 test checks "without" case-insensitively.
  - The detail copy is checked only through the rendered page, because the source now builds it from a condition.
- **Output:** after the fix, `test_source_capability_docs.py` and `test_source_capabilities.py` gave 73 passed, and `tools/check_docs.py` passed.
- **Response:** fixed.

### C12 and C14 (Answerer)

- **C14:** no code change. The R24 wording now says that the 4,301-digit case applies to `PilotConfig.from_document`, and that a TOML file keeps `configuration_unreadable`. The existing tests cover both: `test_selection_policy.py:51` (`4301-digits`) and `:63`.
- **C12:** no change. It is a known issue in the risk section. `tests/test_runtime_health.py` was not edited again.

### C15 (MINOR, tests only)

- **Commit:** `9aef968`. These are new tests in `tests/test_source_capability_receipts.py`. The literal values come from the AC1 table.
  - **`x-recent-search`:**
    - A collector receipt through the installed `XRecentRoute.collect`, with a simulated HTTPS reply (`live_x_support.collect_live`). It compares the four keys with the registry and with `route.BOUNDS`.
    - Limit + 1 inputs: 11 records give `live_x_response_record_limit`; a response of 65,537 bytes gives `live_x_response_byte_limit`; a request URL of exactly 2,048 bytes passes and 2,049 gives `live_x_request_byte_limit`; and with a further page, one request is sent and no second request (the installed truncation).
    - A near-miss control: a changed `max_requests` in the registry fails the receipt.
  - **`monitoring-x`:** promotion of 2 captures (limit + 1) gives 2 runs, each with `records_used = 1` and `max_records = 1`, and `max_records_per_run = 1`. This is a database test; the promotion keeps no payload copy, so the existing mapper receipt covers the mapping.
  - **`snapshot-json`:** an import receipt through `load_snapshot` on the curated example and `normalize_record`. `max_snapshot_bytes = 16777216`. A file of 16,777,217 bytes gives `snapshot_too_large`, and the control of 16,777,216 bytes gets past the size check to `snapshot_digest_mismatch`.
  - **Minimal URL-only oEmbed result:** no entity, field or metric.
  - **Profile-only Bright Data result:** zero posts, and account entities only in `tiktok:public`.
- **`tests/test_source_namespaces.py` (S11-new):** the R66 batches add a Bright Data profile result in `tiktok:public`. The external-identity and account-support expectations now list four namespaces. The graph check stays on the retained keyword routes (HG9).
- **Output:** run `implementor-20261130145531-18582` gave 28 passed. No new test exposed a product mismatch.
- **Response:** fixed (tests only).

## Contract edits (`contracts/S11-contract.md`, `0435331` and `55b31d5`)

- **Selection status set:** adds `not_applicable` (C6).
- **AC8 task read:** a new `not_applicable` bullet; `legacy_unrecorded` is for discovery tasks. AC8 run checkpoint has new class-F bullets (C2, C3) and the top-level `selection` bullet (C4).
- **Rows changed:**
  - R14: exact floor, with the edge values (C16).
  - R24: the validator path and the TOML file (C14).
  - R52: `not_applicable` for the supplied-reference task (C6).
  - R86: rank 1 as well (C2).
- **New rows after R92:**
  - R93: C6.
  - R94: C1.
  - R95: C18.
  - R96: C2 and C3.
  - R97: C4.
  - R98: C5.
  - R99: C17.
- **Risk section:**
  - The Migration line names `not_applicable`.
  - HG3 extended to `discovery_history.retrieval_context` (C11).
  - New known issue C12.
- R66 and AC11 already name the four namespaces, so no contract change was needed for C15.

## Other changes

`d48487c`: mypy checks every changed file fully, and it flagged `runner.py`. The pre-existing loop variable `observation` (pending loop) now reads `pending`, and the inner variable is typed `RawObservation | None`. The docs test resolves `git` through `shutil.which` (ruff S607).

## Checks

- **Static stages:**
  - `uv run --locked python tools/check.py --static`: exit 1 with its default base. That base is the previous commit (`d48487c`), so the guard reports my edits of the S11-new `tests/test_source_namespaces.py` (TEST_CHANGE and ASSERTION_CHANGE), and the guard stops the command. With `--base 8ca1200…`, only the expected 9 diagnostics are left.
  - The later stages, run directly at the final code head:
    - ruff: `All checks passed!`
    - mypy: 25 changed files over the ticket range, no issues
    - import-linter: 11 kept, 0 broken
    - `tools/check_docs.py`: passed
    - client catalog: 117 keys
- **Changed test files through the wrapper** (run `implementor-20261130145606-19034`): 573 passed. The files: selection policy, capability docs, receipts, namespaces, gatefix, gatefix2, history, live, tasks, supplementation, schedules, keyword discovery, live discovery and `test_tasks.py`.
- **Record:** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/9aef9686682a-1796018542857169000-1a6d424c854e43cdb418baaa9eb40b62.json`.
  - Run `implementor-20261130150220-24510`, label `S11-r1-fix`, code head `9aef968`.
  - Exit 1, CHECK_FAILED, valid, `source_unchanged: true`. The python and node stages are `not_run`.
  - Diagnostics: the 8 PROTECTED_CHANGE (the contract list) and `"tests/test_runtime_health.py":250: TEST_CHANGE`. There are no others.
- **Full serial managed run:** run `implementor-20261130150242-25083` at code head `9aef968`. 5502 passed, 0 failed, in 3200.88 s.
- **Node:** 68 tests, 68 pass, 0 fail, 0 cancelled.

## Existing-test edits

None at the base `8ca1200`, beyond the approved `tests/test_runtime_health.py` line, which was not edited again. These S11-new test files changed their expectations:
- `test_source_selection_history.py` R52 (C6);
- `test_source_namespaces.py` R66 (C15);
- `test_source_capability_docs.py` status lists (C6).

## Lessons applied

- **IMPLEM-001:** the gate-fix 1 and 2 test files ran again in the 573-test run, and in the full run.
- **IMPLEM-011:** one total boundary for each class:
  - the `utc`, `count` and bucket bound shared by the writer and the reader;
  - the frontier plus the worker close for class F.
- **IMPLEM-014:** `src/smi_tasks/AGENTS.md` and the docs sentences are updated in the same change set.
- **IMPLEM-015:** list, scalar and string authority values; limit + 1 for each key; edge times on both sides.
- **IMPLEM-017:** each finding and each changed row maps to a named test (above).
- **IMPLEM-019:**
  - The AC7/AC8 sibling clauses (live route, save failure, worker-raised failure) are fixed and tested.
  - AC10 offline ticks take the current configuration, so they have no comparison to fix.
