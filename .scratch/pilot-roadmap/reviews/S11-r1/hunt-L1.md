# S11 review round 1 — hunter L1 (spec intent)

Range: `8ca1200f9ac2..5781c1e95c98` (product code), tree HEAD `f8bd8340`. Probes are in
`OUT/scratch-L1/` and ran through the managed wrapper (`--managed review`). The probe test file is
`OUT/scratch-L1/test_probe_l1.py`. It imports the tree's `tests/conftest.py` fixtures. Run it from the tree with:

```
PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s \
  -c pyproject.toml --rootdir . -p no:cacheprovider OUT/scratch-L1/test_probe_l1.py [-k pN]
```

Summary: 2 MAJOR, 5 MINOR.

---

## S11-RK-L1-1 — MAJOR — spec-intent / behaviour-change (live schedule authority)

**Input: REAL.** The operator activates a live schedule with no `[offline.selection]`, then adds the documented
`[offline.selection]` table (docs/development.md) and restarts. The next live tick takes the new policy.

- `src/smi_tasks/store.py:233`: the tick builds the current authority with
  `if key in recorded or key not in ('capability', 'selection_policy')`. The current `selection_policy` is dropped
  from the comparison when the recorded post-S11 authority has none. Then `store.py:247` (`scope.update(configuration)`)
  still writes the policy into the task scope.
- `src/smi_tasks/worker.py:323`: the worker adds `selection_policy` to the rebuilt authority only `if key in scope and key in recorded`.
  The check passes, and the task runs ordered by a policy that the activation never recorded.

**Expected.**
- AC9 (Live schedules): "A live schedule activated after S11 records the capability pin, and the selection policy when one is configured, in its route authority."
- AC10: "A scheduled live tick whose recorded authority differs from the current authority (AC9 legacy rule included) is refused with the installed `live_schedule_route_configuration_changed`."
- S11 §Data migration: "new versions require new approval/activation as material".
- S11-G10: only pre-S11 authority has the "no policy until the operator activates it again" exemption. A new activation pins the current policy.
- The opposite change (policy removed after activation) is refused. Test: `tests/test_source_selection_live.py:244`.

**Actual.** The tick is admitted, the task scope has a `selection_policy` that the recorded authority does not have,
and the run is ordered with `priority: selection_policy`. No new activation took place.

**Reproduction.** `test_p4_policy_added_after_post_s11_live_activation_without_policy` (managed run `review-20261130134642-53237`):

```
P4 recorded authority keys = ['capability', 'discovery_context', 'limits', 'manifest_hash', 'manifest_path', 'route', 'route_version']
P4 tick occurrence = {"task_id": "f7df8534-3405-4424-b218-48dfe0895fd9", "reason": null, "status": "submitted"}
P4 task scope has selection_policy = True ; recorded authority has selection_policy = False
P4 outcome = usable_update priority = selection_policy selection status = recorded
```

**All instances.**
- `store.py:229-235`: the tick comparison.
- `worker.py:320-326`: the worker rebuild. It uses the same "only when recorded" rule, so it cannot catch the tick's omission.
- The docs state the opposite: `docs/tasks.md:250` ("A live schedule activation records the pin and the policy in its route authority") and `src/smi_tasks/schedules/AGENTS.md:13`.
- Test gap: only the removal direction (R79b) is tested. The live order ranks one record, so the practical ordering effect is small. The authority and scope rule is still broken.

---

## S11-RK-L1-2 — MAJOR — spec-intent / test-gap (omissions and status when the top-ranked candidate fails the run)

**Input: REAL.** The operator sets `[offline.limits].max_bytes` (a documented bound). The corpus record that ranks first under the policy is larger than the
remaining byte bound. This is R86 with the oversized record at rank 1 instead of rank 2.

**Where.**
- `src/smi_ingestion/adapters/keyword_fixture.py:125-139`: the ranking and `saved` checkpoint selection exist only in the
  `CollectedBatch` that a collect returns. On the first collect, `byte_limit_reached` is raised at `:138` before any checkpoint holds `saved`.
- `src/smi_ingestion/evidence.py:311-318`: `close_selection` then finds no selection and returns.
- `src/smi_tasks/store.py:468-469`: the task read reports `not_started`.

**Expected.**
- AC7 (Omissions): "Non-matching records are omitted with `outside_query_scope` ... When the run ends with a failure, each ranked candidate not collected is omitted with `not_collected_run_failed`."
- AC8 / S11-HG1: "The run checkpoint stores every omission with its reason ... and a failing run writes its checkpoint at the end."
- S11-G6: `not_started` is for "a task that has a selection policy but no recorded selection yet" (queued, waiting before its first collect, or skipped).
  Here the task is terminal `failed` after a collect that ranked the sample.

**Actual.** The failed task reads `status: not_started`, `ranked_count: 0`, `omissions: []`. The two `outside_query_scope`
omissions (positions 5 and 6) and the six `not_collected_run_failed` omissions are not in the checkpoint and not in the read.
With the same record at rank 2 (control), the read is `recorded` with all 7 omissions.

**Reproduction.** `test_p2_first_ranked_record_over_byte_limit` and its control (managed run `review-20261130134504-50538`):

```
P2 outcome = failure failure = {"phase": "collection", "code": "byte_limit_reached"} status = failed
P2 run checkpoint = {"index": 0} run status = partial
P2 task selection = {"status": "not_started", "policy": {...pilot-selection-1...}, "capability": {...}, "ranked_count": 0, "omissions": []}
P2c failure = {"phase": "collection", "code": "byte_limit_reached"} selection status = recorded ranked_count = 6 omissions = [{"source_position": 5, "reason": "outside_query_scope"}, {"source_position": 6, "reason": "outside_query_scope"}, {"source_position": 1, "reason": "not_collected_run_failed"}, {"source_position": 8, "reason": "not_collected_run_failed"}, {"source_position": 3, "reason": "not_collected_run_failed"}, {"source_position": 4, "reason": "not_collected_run_failed"}, {"source_position": 7, "reason": "not_collected_run_failed"}]
```

**All instances.**
- The only post-ranking raise in the first collect is `byte_limit_reached` (`keyword_fixture.py:138`).
- The tests put the oversized record at rank 2 only: `tests/test_source_selection_tasks.py:246` and `tests/test_source_selection_gatefix.py:42`.
  So the first-collect failure path is never exercised.

---

## S11-RK-L1-3 — MINOR — spec-intent / doc drift (`legacy_unrecorded` for tasks admitted after S11)

**Input: REAL.** A supplied-reference `fixture-json` task is admitted after S11 (campaign `submit_campaign`, or a windowless proposal).
AC9 keeps its scope byte-identical, so it has no `capability`.

**Where.** `src/smi_tasks/store.py:452-453`: any scope without `capability` reads `{"status": "legacy_unrecorded"}`.

**Expected.**
- S11-G6: "'legacy unrecorded' is only for tasks admitted before S11".
- AC8: `legacy_unrecorded` is "for a task without a capability pin (admitted before S11)".
- `docs/tasks.md:239`: "`legacy_unrecorded`: a task admitted before the capability pin existed".

**Actual.** A new fixture-json task reads `legacy_unrecorded` both while queued and after it finishes. The read cannot separate it from a pre-S11 row.
`docs/data-model.md:1507` ("A row without `capability` is read as `legacy_unrecorded`") matches the code, so the two docs disagree.

**Reproduction.** `test_p1_fixture_json_task_admitted_now_reads_legacy` (run `review-20261130134504-50538`):

```
P1 queued fixture-json selection = {"status": "legacy_unrecorded"} scope keys = ['brief_id', 'brief_version', 'campaign_id', 'manifest_hash', 'purpose', 'references', 'route', 'route_version']
P1 done fixture-json outcome = usable_update selection = {"status": "legacy_unrecorded"}
```

**All instances.**
- Every post-S11 `fixture-json` task on both admission paths (`submit_campaign`, `submit_approved` of a windowless proposal).
- The contract's closed status set has no status for "selection not applicable". The fix needs a decision: either a status, or a docs and G6 wording change.

---

## S11-RK-L1-4 — MINOR — behaviour-change / doc drift (source-order claims that are now false when a policy is configured)

**Input: REAL.** The operator configures `[offline.selection]` with an `offline-keyword-json` manifest. The human then opens the proposal form
and the proposal review/approval page.

**Where.**
- `src/smi_review/proposal_views.py:30` (supplied form): "Synthetic source response order".
- `src/smi_review/proposal_views.py:65` (proposal detail, the human approval screen): "...select the pinned synthetic response in source response order".
  The same scope dump on that page shows `selection_policy`.
- `docs/tasks.md:180`: "Results follow the response order of the source, with one selected record for each simulated page and request." The statement has no condition.

**Expected.**
- AC7: with a pinned policy, the collector orders the candidates before it emits the first record. With the cap applied after the order,
  the admitted records change (R2: 2, 1, 8 instead of 1, 2, 3).
- AC13 / R42: say that source order is the order without a selection policy. `docs/tasks.md:193` was updated this way; lines 180 and the views were not.
- S11 §User outcome: operators and planners can distinguish what the route does before work is admitted.

**Actual.** The approval screen and the form tell the approver that the order is the source response order, while the run is ordered by the policy.

**Reproduction.** `test_p3_proposal_detail_text_with_policy` (run `review-20261130134504-50538`):

```
P3 scope has selection_policy = True
P3 detail says source response order = True
P3 form says Synthetic source response order = True
```

**All instances.** `proposal_views.py:30`, `proposal_views.py:65` and `docs/tasks.md:180`. The view text is pre-existing at 8ca1200, but S11 made it false and AC12 left it unchanged.
`git grep -n -i "response order" -- src docs` finds no other hit.

---

## S11-RK-L1-5 — MINOR — doc drift (changed AGENTS.md states omission derivation that the code does not do)

**Where.**
- `src/smi_tasks/AGENTS.md:36` (protected-change file) says the task read "derives limit or failure omissions only for finished tasks".
- The `_selection` docstring at `src/smi_tasks/store.py:450` says "omissions behind a finished run are derived from its ending".

**Expected.**
- AC8 / S11-HG1 (gate fix 1): the worker writes these omissions into the run checkpoint at the end of the run, and "The task read takes every omission reason from the checkpoint".
- `store.py:472-475` does this: it copies `saved['omitted']` and derives nothing.

**Actual.** The instruction file tells later agents that the read derives omissions. Finished tasks with no checkpoint selection get none.

**Reproduction.** In S11-RK-L1-2, P2 is a finished failed task, and its read shows `omissions: []`. The read derived no omission. Input: REAL (as in L1-2).

**All instances.** `src/smi_tasks/AGENTS.md:36` and `src/smi_tasks/store.py:450`.

---

## S11-RK-L1-6 — MINOR — test-gap / spec-intent (R24 through an operator TOML file)

**Input: REAL but rare.** An operator writes `recency_bucket_days` with 4,301 digits in `pilot.toml`.

**Where.** `tests/test_selection_policy.py:63-70` (`test_r24_4301_digit_bucket_in_a_toml_file_keeps_the_installed_reader_error`)
asserts `configuration_unreadable`.

**Expected.** Contract R24: "`recency_bucket_days` of 4,301 digits; `true`; `1.0`; `-1`; `0`; `"1"` → `invalid_selection_policy` for each".
The contract defers only C3.1, C3.2 and C3.8 to the TOML loader, not C3.3 (huge numbers).

**Actual.** Through `PilotConfig.load`, tomllib fails first and the code is `configuration_unreadable`. Only `from_document` gives
`invalid_selection_policy`. The test asserts the implementation's reading.

**Reproduction.** `OUT/scratch-L1/probe_r24.py` (run `review-20261130134728-54329`):

```
4301 digits -> configuration_unreadable configuration
367 -> invalid_selection_policy offline.selection
true -> invalid_selection_policy offline.selection
```

**All instances.** `[offline.selection].recency_bucket_days`. The same loader behaviour applies to `[sources].capability_registry`
with 4,301 digits, but R27 expects only `capability_registry_mismatch` for `1`, so that case is not covered by the contract.

---

## S11-RK-L1-7 — MINOR — test-gap (AC2 receipts and AC11 namespaces tested narrower than the criterion)

**Input: SYNTHETIC test evidence gap.** No wrong value was found: the registry values match the owners' constants (R48).

**AC2 gaps.**
- AC2 requires, for each route, "one real collector and mapper run with simulated HTTP or files", plus the limit keys compared with the receipt and
  "an input with one item more than the limit gives the installed refusal or truncation of that route".
- `x-recent-search` and `monitoring-x` have no collector receipt. `tests/test_source_capability_receipts.py:272-285` calls `RecentXMapper().normalize(None, payload)` only.
  So their limit keys (`max_requests`, `max_records`, `max_request_bytes`, `max_response_bytes`; `max_records_per_run`) and their `captured_at` rules
  (`unknown`; `source_record`) are never compared with a receipt.
- `snapshot-json` in that file is mapper-only (`normalize_record`) and has no `max_snapshot_bytes` check. HG6 is covered in gatefix.
- The "limit + 1" input is exercised only for `offline-keyword-json` (`:139-144`). It is absent for `fixture-json`, `snapshot-json`,
  `brightdata-tiktok`, `brightdata-tiktok-profile`, `tiktok-oembed`, `tiktok-web`, `x-recent-search` and `monitoring-x`.

**AC11 gap.**
- AC11 lists four namespaces: `brightdata:tiktok-posts`, `tiktok:public`, `web:public` and `offline-keyword:public`.
- `tests/test_source_namespaces.py` builds no `tiktok:public` result. It asserts three namespaces.
- No test feeds a "minimal URL-only" oEmbed result or a "profile-only" Bright Data result (AC11 bullet 2). The receipts use a full oEmbed payload and a profile with posts.

**Reproduction.**

```
$ git grep -n -e "polling" -e "RecentPolling" -e "XRecent" -e "OfflineXRoute" -- 'tests/test_source_*.py'
tests/test_source_capabilities.py:234:    from smi_monitoring.polling import route as x_route
tests/test_source_capabilities.py:268:    from smi_monitoring.polling import route as x_route
$ git grep -n -e "+ 1)" -e "limit'\] + 1" -- tests/test_source_capability_receipts.py
tests/test_source_capability_receipts.py:141:    manifest = keyword_manifest(tmp_path, [fixture_record(str(i)) for i in range(entry['limits']['max_corpus_records'] + 1)])
$ git grep -n -i -e minimal -e "url-only" -e "profile-only" -- 'tests/test_source_*.py'
(no output)
```

The two `test_source_capabilities.py` hits are R48 constant-equality checks, not receipts.

---

## Probes with no finding

- The AC1 registry values and digests, read against the AC1 table: no difference.
- AC4/AC5 facet and route parsing code (`sources.py`, `workspace.py`, `router.py`): agrees with AC4/AC5, R16-R22 and S11-G25.
- AC9 discovery history context (`history.py`): pre-S11 defaults and the baseline pin (R75) agree.
- AC10 first-dispatch check placement (`worker.py:282-285`, before `start_run`): agrees with S11-G14 and G15.
- oEmbed mapper: it never writes entities (`tiktok_oembed.py:216-241`), so AC11 bullet 2 holds in code.
- AC2 limit values against the owner code: oEmbed `10/2/10/65536`, promotion run `max_records=1`, polling `captured_at`/`metric_measured_at` `None`. All agree.
