# S11 gate fix 1 report

Base of the ticket: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. Inputs: the constraints S11-GATE-P1..P4 and S11-HG1..HG9 (copied into `.scratch/pilot-roadmap/reviews/S11-constraints.md`), and the DECISION/RULE lines of `answers/S11-hg-a-ans-decisions.md` and `answers/S11-hg-b-ans-decisions.md`.

## Step 0: contract amendment (`c1978d7`)

- **AC2** (HG6): `snapshot-json`: the import observation's `captured_at` equals the export record's `captured_at`, or is null when the record has none.
- **AC8, run checkpoint** (HG1): `omitted` holds every omission with its reason. A run that stops at a limit or fails writes its checkpoint at the end. The task read takes every reason from the checkpoint.
- **AC8, task read**:
  - `ranked_count` is the number of ranked candidates (HG7).
  - A pin is unreadable for an unknown registry version, a route other than `scope.route`, or a digest that is not 64 lowercase hex digits; dispatch keeps `task_configuration_changed` (HG2).
- **AC8, rank-inputs read**:
  - The signature includes `include_synthetic=False`; synthetic observations need the opt-in, and offline keyword results are synthetic (HG8).
  - An undecodable member is null and the other members stay (GATE-P4).
- **Rows**:
  - R34: member-level tamper.
  - R47: one map in the registry module, the AC1 key set unchanged (HG5).
  - R66: the graph check covers retained routes only (HG9).
  - R70: a direct call of the facet function with live discovery off (HG4).
  - R2, R85, R86: the omissions are asserted in the checkpoint itself.
- **New rows**:
  - R90: a limit run and a failed run give distinct reasons.
  - R91: pin member values.
  - R92: the rank-inputs synthetic opt-in.
- **Risk section**: the known issue S11-HG3.
- **Status line**: names the merged gate decisions.
- The contract now has 92 rows.

## Items

### GF1 (S11-GATE-P1, P2, P3; HG8 docs)

- Test commit `d97e5bc`: `test_r39_source_integrations_table_equals_the_registry` (extended), `test_gate_p2_source_integrations_lists_the_omission_reasons_and_selection_statuses`, `test_hg8_docs_state_the_synthetic_opt_in_of_the_rank_inputs_read` and `test_gate_p3_documented_curls_run_against_a_local_server`.
- Failing first: with the doc change stashed, run `implementor-20261130112219-15529` gave `4 failed, 14 passed`. The four new or extended tests failed.
- Fix commit `67823ad` (docs):
  - In `docs/source-integrations.md`, the oEmbed and tiktok-web table rows read `` `not_task_integrated`: existing for supplied references, not task-integrated ``. The registry section lists the three omission reasons, the five selection statuses and the rank-inputs opt-in.
  - `docs/local-review.md` has a `bash` block: `uv run --locked smi-review --config pilot.toml` followed by two `curl -s http://127.0.0.1:8765/api/v1/source-capabilities…` lines, with the documented output keys.
  - `docs/tasks.md` states the `include_synthetic=False` signature, the opt-in and the member-null rule.
- After the fix: `tests/test_source_capability_docs.py` plus `tests/test_source_namespaces.py` gave `21 passed` (run `implementor-20261130112231-15723`). `tools/check_docs.py` passed (links, ERD coverage, symlinks and freshness).
- **Runnable curl, run by hand.** The documented server command and both `curl` lines were run once against a local `smi-review` server.
  - On this machine, port 8765 is held by an unrelated process of another project (`eplan/explorer/serve.py`, PID 45458, running for 2 days). It was not touched.
  - The same commands therefore ran with `[review].port = 8799`, which the doc names as the setting.
  - The first response had the keys `allowed_actions, api_version, checked_at, content_state, correlation_id, data, display_valid_until, frontier, kind`. Its `data` had `configuration_digest, registry_version, routes` with 11 routes.
  - The second response was `tiktok-oembed`, with `readiness`.
  - `git status` stayed clean.
  - The test serves the documented paths from a real HTTP server on a free port.

### GF2 (S11-GATE-P4)

- Test commit `37ce66a`: `test_gate_p4_r34_one_undecodable_member_keeps_the_others`, with 4 members and 5 value classes. Plus `test_gate_p4_non_object_rank_inputs_stay_legacy_unrecorded`.
- Failing first: run `implementor-20261130111154-12991` failed the 4 `depth10000` cases (the whole value read as `legacy_unrecorded`).
- Fix commit `70329b6` (rerun of the GATE-P4 and HG8 cases after the literal-SQL change: `implementor-20261130112052-14983`, 26 passed): `IngestedEvidence.rank_inputs` selects `jsonb_typeof` of the rank-inputs value and each member as its own text, and decodes each member separately. A non-object value stays `legacy_unrecorded`.
- The S11 test `test_r34_tampered_rank_inputs_read_returns` had expected the old whole-value result for depth 10,000. It now expects the member-null result. That file is new since the ticket base, so this is not an existing-test edit.

**Class check: S11 reads that decode stored JSON tolerantly as whole text.**

1. `IngestedEvidence.rank_inputs` (rank-inputs object): fixed, per member.
2. `IngestedEvidence.run_selection` (whole run checkpoint): fixed.
   - It now reads `jsonb_typeof(checkpoint)`, the presence of `selection`, and `checkpoint->'selection'`, `->'position'` and `->>'phase'` separately.
   - An undecodable unrelated checkpoint key no longer hides the selection. Test: `test_class_check_undecodable_other_checkpoint_key_keeps_the_selection_readable`, which failed first in run `…111154-12991`.
   - A member inside `selection` that cannot be read still makes the whole selection `unreadable`. R33 permits this ("tamper in `checkpoint->'selection'` → `selection.status = "unreadable"`").
3. `AcquisitionTasks.read` (whole `scope` through the tolerant cursor, then a fallback without `capability` and `selection_policy`):
   - An undecodable member of `capability` or `selection_policy` gives `selection: {"status": "unreadable"}`. R32 and R35 permit this.
   - A value that cannot be decoded in another, non-S11 scope key is not covered by any S11 row. Before S11 it raised at the driver. This is listed here and left unchanged.
4. `OfflineTaskWorker` attempt row (tolerant cursor): a scope that cannot be decoded ends the task with `task_configuration_changed`. R32 and R35 permit this.
5. `EvidenceStore.run` (whole run row): a checkpoint that cannot be decoded becomes a marker, and the collectors refuse it with `invalid_discovery_checkpoint`. R33 permits this.
6. `EvidenceStore.close_selection` (new): decodes `selection` and `position` separately.

### GF3 (S11-HG1)

- Test commit `37ce66a`:
  - `test_hg1_r2_limit_omissions_are_in_the_checkpoint_itself`
  - `test_hg1_r85_failed_run_writes_its_omissions_at_the_end`
  - `test_hg1_r86_oversized_record_failure_is_in_the_checkpoint`
  - `test_hg1_r90_run_limit_and_run_failure_give_distinct_reasons`
  - `test_hg1_completed_run_records_no_not_collected_omission_and_recovery_does_not_duplicate`
- Failing first (run `…111154-12991`): the R2, R85, R86 and R90 tests failed, because the checkpoint held only `outside_query_scope` entries.
- Fix commit `70329b6`:
  - New `EvidenceStore.close_selection(run_id, reason, *, connection)`. It appends `[source_position, reason]` for each ranked candidate after the collected position that has no omission yet. It is idempotent.
  - After `runner.resume` returns, without a wait, for a discovery task with a pinned policy whose run has issues or is not completed, `OfflineTaskWorker` calls it in the fenced transaction `selection_omissions`. The reason is `not_collected_run_limit` when an issue is `record_limit_reached` or `request_limit_reached`, and otherwise `not_collected_run_failed`.
  - `AcquisitionTasks.read` now takes every reason from the checkpoint. The read-time derivation is removed.
- The legacy and `not_started` reads are unchanged: `test_r72_*`, `test_r53_*` and `test_r52_*` pass.
- The S11 test `test_ac8_ranked_observation_coverage_and_checkpoint_hold_exact_keys` now expects the limit omissions in the checkpoint (new file since the base).

### GF4 (S11-HG2)

- Test commit `37ce66a`: `test_hg2_r91_pin_member_values_read_unreadable_and_dispatch_keeps_the_digest_code`, with 11 cases:
  - `registry_version`: a date string, `""`, `source-capabilities-v2`;
  - `route`: another route, `""`;
  - `entry_digest`: uppercase hex, 63 and 65 hex digits, `""`, a date string, 64 `g`;
  - plus the near-miss `test_hg2_near_miss_the_installed_pin_reads_as_recorded_or_not_started`.
- Failing first (run `…111154-12991`): all 11 cases failed.
- Fix commit `70329b6`:
  - `capabilities.REGISTRY_VERSIONS` is the set of known versions (`{'source-capabilities-v1'}`).
  - The task read requires `registry_version ∈ REGISTRY_VERSIONS`, `route == scope.route` and `entry_digest` matching `[0-9a-f]{64}`.
  - Dispatch still ends with `task_configuration_changed`; this is asserted in each case.

### GF5 (S11-HG4, HG6, HG7)

These held at head. They passed in the first run and are kept as row tests:

- `test_hg4_r70_direct_facet_call_with_live_discovery_off` (the full facet object, and `activated` with the switch on);
- `test_hg6_snapshot_receipt_capture_time_equals_the_record` (every imported record);
- `test_hg6_snapshot_record_without_capture_time_has_no_receipt`. The snapshot validator refuses a record without `captured_at` (`invalid_snapshot_timestamp`) and no observation is written, so the null branch has no receipt. No code change was needed.
- `test_hg7_ranked_count_is_the_number_ranked_not_admitted` (6 ranked, 3 admitted);
- `test_hg8_r92_rank_inputs_of_offline_keyword_results_need_the_synthetic_opt_in`.

HG9 is in test commit `5af9aef`: `test_r66_graph_keeps_separate_entities_with_no_edge_between_namespaces` checks the two retained keyword namespaces only.

## Checks

- After the fixes, the focused managed run of the S11 task and selection files and the related existing suites (`implementor-20261130111610-14077`) gave 383 passed.
- `uv run --locked python tools/check.py --static` used its default base, the previous commit `67823ad`. It stopped at the guard with TEST_CHANGE and ASSERTION_CHANGE for `tests/test_source_namespaces.py`, which is new since the ticket base.
- The later stages, run one by one, all pass:
  - ruff: `All checks passed!`
  - mypy: 21 changed files, no issues
  - import-linter: 11 kept, 0 broken
  - `tools/check_docs.py`: passed
  - client catalog: 117 keys
- **Record**: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/5af9aef3a168-1796005434995927000-5bbbaa8ea3044be8a8abc3a847c189f5.json`.
  - Run `implementor-20261130112352-16524`, label `S11-gf1`, at code head `5af9aef`.
  - Exit 1, CHECK_FAILED, valid, `source_unchanged: true`. The python and node stages are `not_run`.
  - Diagnostics: the 8 PROTECTED_CHANGE lines (the contract's AGENTS.md list) and `"tests/test_runtime_health.py":250: TEST_CHANGE`. There are no others.
- **Node**: 68 tests, 68 pass, 0 fail, 0 cancelled.
- **Full serial managed run** (`implementor-20261130112418-17097`, at code head `5af9aef`, after all new tests): 5,343 passed and 1 failed in 3,018.34 s (0:50:18). The wrapper exited 1.
  - Failed: `tests/test_ranked_recommendations.py::test_positive_fit_can_cite_only_exact_satisfied_candidate_support[True]`, with `assert 'transport_uncertain' == 'invalid'`.
  - The test's simulated ranking transport unpacks exactly two candidates (`first, second = output['candidates']`). An error there becomes `transport_uncertain`.
  - The gate fix changed no campaign or ranking code. The changed modules are `evidence.py` (`close_selection` only), `support/reader.py` (`run_selection`, `rank_inputs` only), `smi_tasks/store.py`, `smi_tasks/worker.py` and `capabilities.py`.
  - The same test passed in the earlier full run `implementor-20261130094810-81340`.
  - Rerun once, as the rule allows, of `tests/test_ranked_recommendations.py` through the wrapper (`implementor-20261130121543-21641`): 43 passed.
  - It is reported as a one-off failure under load, outside S11.
  - No `.hypothesis/` directory appeared, and `git status` stayed clean.

## Existing-test edits

None beyond the approved `tests/test_runtime_health.py` line. The S11 test files changed in this round (`tests/test_source_selection_tasks.py`, `tests/test_source_namespaces.py`, `tests/test_source_capability_docs.py`) are new since the ticket base, so the recorder reports no diagnostic for them.

## Lessons applied

- IMPLEM-001: the earlier rows (R2, R33, R34, R52, R53, R72) were rerun and pass.
- IMPLEM-007: the documented curl commands ran for real.
- IMPLEM-011: the class check went over every whole-text decode.
- IMPLEM-014: the docs changed in the same commit set.
- IMPLEM-015: one literal per value class for the pin and rank-input members.
- IMPLEM-017: each amended row maps to a named test.
