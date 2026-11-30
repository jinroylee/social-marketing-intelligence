# S11 round 2 — Validator vote (blind third voter)

role: validator · generation: ee67531d58c04de4822b4e9178621bbc · dispatch_id: S11-r2-validate · model: claude-opus-5-5

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/ee67531d58c04de4822b4e9178621bbc/tree; `git rev-parse HEAD` = d35567f99e07a1f7f70777a8ec5543f133148f74 (= pinned SHA); `git branch --show-current` = empty (detached HEAD). Product files equal 9aef968.

Own probes: `OUT/probes/test_v_s11_r2.py` (written only under OUT). Managed runs: `validator-20261130235044-60205` (`6 failed, 8 passed, 1 warning in 6.59s`; the 6 failures are the contract assertions of C1 and C3; the warning is the redirected `cache_dir` option with `-p no:cacheprovider`) and `validator-20261130235206-60962` (pure C4 probe). I did not rerun the full suite: the check record (exit 1 at the guard stage only, as S11-decided.md expects) and the 5502-passed log exist.

Summary: C1 REAL MINOR · C2 REAL MINOR · C3 REAL MINOR · C4 REAL MINOR · C5 NOT REAL.

---

## C1 — Class-F ranked frontier lost at first save (OSError) / malformed timestamps

**Vote: REAL — MINOR** (the candidate proposes MAJOR; I give a lower value, see the severity line). own_repro = true.

Evidence (my probe, real worker/collectors/PostgreSQL; I replace the configured payload root with a file after I construct the worker; for live, simulated HTTP):
```
V_C1_OFFLINE {"checkpoint": {"index": 0}, "failure": {"code": "offline_input_unavailable", "phase": "collection"}, "run_status": "running", "selection": "not_started", "status": "failed"}
V_C1_LIVE {"checkpoint": {"index": 0}, "failure": {"code": "offline_input_unavailable", "phase": "collection"}, "http_requests": 1, "run_status": "running", "selection": "not_started", "status": "failed"}
V_C1_TS captured_at {"checkpoint": {"index": 0}, "escaped": "AttributeError: 'list' object has no attribute 'replace'", "run_status": "running", "selection": "not_started", "status": "collecting"}
V_C1_TS source_as_of {... same, "status": "collecting"}
```
- Cause (first-save instance): `src/smi_ingestion/runner.py:255` catches only `EvidenceError` around `EvidenceStore.save`. The `OSError` from `evidence.py:208-212` (`temporary.open("xb")`, `os.replace`) escapes without the `batch.frontier` advance at `:257-259`. The worker's `except (... OSError ...)` at `worker.py:481-485` calls `close_selection`, but the checkpoint holds no selection. Thus the task is terminal `failed` with selection `not_started`.
- Timestamp instance: `keyword_fixture.py:147` calls `parse_time(captured_at/source_as_of)` (`local.py:17`, `.replace`). This raises `AttributeError`, which is outside the emission wrapper (`:159`), the runner collect boundary (`runner.py:226`) and the worker boundary (`worker.py:481`). At baseline 8ca1200 the same three exception tuples and the same parse call exist (`git show 8ca1200:...` checked). So this crash is **pre-existing**. Also, it is not a *terminal* failure (the task stays `collecting`), so AC8's "every terminal failure" clause does not reach it. I do not count it in this finding. It is a pre-existing defect for a later ticket (non-binding).
- Later saves: the checkpoint then holds the last saved `{position, selection}`, and the worker's `close_selection` omits `ranked[position:]`. This is correct, so that instance is not a defect.

Severity: AC8 says "This holds for every terminal failure after the first collect started: a failure at the first emission or at its first save". That fails for a filesystem error at the first save. The input is **real** (an unwritable, missing or full payload root, or ENOTDIR, under the documented configured payload storage) but **rare**: an operational storage fault. The contract's own row R96 (`payload_storage_unconfigured` on both routes) passes. Thus this is "a wrong result on a rare reachable input", which is MINOR, the same as round-1 C3 (real but rare), not round-1 C2.

**CORRECTION INSTRUCTION (class F, first-save layer; one root cause for offline and live)**
- Behaviour (binding: AC8 run checkpoint "every terminal failure ... at its first save", AC7 omissions, S11-HG1, S11-G17, R96 class): an `OSError` from `EvidenceStore.save` for a batch with `frontier` must leave `checkpoint.selection = {policy_digest, ranked, omitted}`. `omitted` holds the `outside_query_scope` entries plus `[p, 'not_collected_run_failed']` for every ranked `p` not collected. The task read is then `recorded`. There must be no extra request and no `source_observations` row. The task's installed failure code and phase stay unchanged (`offline_input_unavailable`, `collection`). Do not add a new failure code, because `lineage.TASK_FAILURE_CODES` and AC10's code list stay unchanged.
  - Layer: `IngestionRunner.resume` (`src/smi_ingestion/runner.py`), the failed-save handler at `:255-262`. It applies to both `KeywordFixtureCollector` and `TikTokKeywordCollector` batches, including a supplemented live primary.
  - Non-binding mechanism: on `OSError`, advance the run to `batch.frontier` in a `collection_failed` transaction on the same supplied `transaction`, and then re-raise the original error, so that the worker keeps its installed code and its `close_selection` adds the omissions. Keep the `discard_uncommitted` cleanup.
- Regression tests first:
  1. `tests/test_source_selection_gatefix.py::test_first_payload_save_os_error_keeps_the_ranked_selection`. Input: `setup(stack, tmp_path, standard(), max_records=100)`, `admit(tasks)`, `worker = OfflineTaskWorker(tasks.db, evidence.root)`, then `shutil.rmtree(evidence.root); evidence.root.write_text('x')`, then `worker.run_one(task_id, WORKER)`. Expected: `failure == {'phase': 'collection', 'code': 'offline_input_unavailable'}`; `checkpoint_selection(...)['ranked'] == [2, 1, 8, 3, 4, 7]`; `omitted == OUTSIDE + [[p, 'not_collected_run_failed'] for p in RANKED]`; `selection.status == 'recorded'`, `ranked_count == 6`; no observation row for the run.
  2. `tests/test_source_selection_live.py::test_first_live_payload_save_os_error_keeps_the_ranked_selection`. Input: `live(stack, tmp_path)`, `live_costs(tasks)`, `requests = http_boundary(monkeypatch, [(200, [post()])])`, the same root replacement, then `run_one`. Expected: the same failure; `selection == recorded`, `ranked_count == 1`, omissions `[{'source_position': 1, 'reason': 'not_collected_run_failed'}]`; `len(requests) == 1`.
  - Near-miss controls: the existing `test_first_evidence_save_failure_keeps_the_ranked_selection`, `test_first_live_evidence_save_failure_keeps_the_ranked_selection`, R85, R86 and R90 still pass.
- Scope limits: change only the save-failure handling in the runner. Do not change `parse_time`, the collector exception tuples, the failure-code registry, the omission set or the read projection. The pre-existing malformed-timestamp crash is out of scope (non-binding: record it as a known issue).

---

## C2 — Per-route receipt and namespace evidence incomplete (C15 PARTIAL)

**Vote: REAL — MINOR.** own_repro = true.

Evidence (my probe; for each case I change one registry limit to 0 and run the unchanged installed receipt test):
```
V_C2_NEARMISS brightdata-tiktok max_profiles =0 -> PASSED (gap)
V_C2_NEARMISS brightdata-tiktok max_http_requests =0 -> PASSED (gap)
V_C2_NEARMISS brightdata-tiktok-keyword max_response_bytes =0 -> PASSED (gap)
V_C2_NEARMISS tiktok-oembed max_references =0 -> PASSED (gap)
V_C2_NEARMISS tiktok-oembed max_http_attempts =0 -> PASSED (gap)
V_C2_NEARMISS tiktok-web max_references =0 -> PASSED (gap)
V_C2_GRAPH tiktok:public removed: graph check still passes
V_C2_SNAPSHOT copied file modes ['-r--r--r--']
V_C2_SNAPSHOT writable-copy control: both limit cases pass
```
- Instances 2 and 3 are confirmed. AC2's table requires these compared keys (for example `brightdata-tiktok`: `max_profiles`, `max_paid_requests`, `max_http_requests`, `max_response_bytes`) and "an input with one item more than the limit gives the installed refusal or truncation". The accepted C15 instruction required "one limit + 1 input per compared limit key" with literal values and near-miss controls. Limit + 1 inputs exist only for offline-keyword (`max_corpus_records`), x-recent-search, monitoring-x and snapshot-json. The graph test (`tests/test_source_namespaces.py:97-101`) filters out `tiktok:public`, although that profile observation retains data (`SourcePolicy('c', True, True, True)`). S11-HG9 limits the graph check to "the routes whose policy retains data", and that rule includes this route.
- Instance 1 (snapshot limit test) is **not a contract gap**. It fails only because the managed read-only tree gives 0444 file modes and `copytree` copies them. With a writable copy, both parametrizations pass, and the 5502-passed full run (writable checkout) passed them. This is a robustness defect of the test in read-only trees (non-binding fix below).

Severity: the AC2 text that fails is "each compared count is at most its limit value, and an input with one item more than the limit gives the installed refusal or truncation". This is missing evidence. No wrong registry value is shown, so the near-miss inputs are synthetic. MINOR (the original C15 severity).

**CORRECTION INSTRUCTION (tests only)**
- Behaviour (binding: AC2 table and bullets, AC11 namespaces, R64, R65, R66 with S11-HG9, the accepted C15 instruction):
  - In `tests/test_source_capability_receipts.py`, compare every AC2 key with a **literal** AC1 value and its own receipt count or cap:
    - `brightdata-tiktok`: `max_profiles` 3 and `max_http_requests` 24, in addition to the existing two keys.
    - `brightdata-tiktok-keyword`: `max_response_bytes` 65536, the byte cap passed to the transport.
    - `tiktok-oembed`: `max_references` 10 and `max_http_attempts` 10.
    - `tiktok-web`: `max_references` 10.
  - Add one limit + 1 input for each AC2 compared key that has none yet. Each input expects that route's installed refusal or truncation: `fixture-json` `max_manifest_items`; the three keyword keys; the four `brightdata-tiktok` keys; the two `brightdata-tiktok-profile` keys; the four oEmbed keys; the three web keys.
  - Each comparison needs a near-miss control in the style of `test_c15_near_miss_a_wrong_x_limit_fails_the_receipt`.
  - In `tests/test_source_namespaces.py::test_r66_graph_keeps_separate_entities_with_no_edge_between_namespaces`, include `tiktok:public` in the retained set, because its policy retains data (S11-HG9).
- Regression first: the near-miss controls above must fail against the current tests (as in my probe), then pass with the new assertions.
- Scope limits: tests only. If a new assertion fails against the product, report it as a product finding and do not relax the test. Do not change registry values.
  - Non-binding: in `curated_snapshot`, make the copied files writable (`chmod` after `copytree`, or `copytree(..., copy_function=shutil.copyfile)`), so that the snapshot limit test also runs in read-only managed trees.

---

## C3 — Live resume ignores a tampered checkpoint selection

**Vote: REAL — MINOR.** own_repro = true.

Evidence (my probe: live POST 202 → pending, then a SQL tamper adds `checkpoint.selection`, then I advance the clock and resume. The values are `true` (an R32/R33 value) and `"text"`):
```
V_C3 true {"after": "recorded", "before": {"status": "unreadable"}, "checkpoint": {"phase": "completed", "selection": {"omitted": [], "policy_digest": "886bad7d...", "ranked": []}}, "failure": {"code": "provider_snapshot_failed", "phase": "collection"}, "http_requests": 2}
V_C3 "text" {... identical ...}
```
- `TikTokKeywordCollector.collect` (`src/smi_ingestion/adapters/tiktok_keyword/__init__.py:98-106`) validates only the checkpoint type, phase and step. It sends another GET and `_completed` replaces the tampered value. In a legitimate run, no `start`/`progress`/`download` live checkpoint holds `selection`: the selection is written only with `phase: 'completed'`, and a `completed` phase is already refused.
- R33 is route-independent: "The same tamper values in `ingestion_runs.checkpoint->'selection'` → Task read returns `unreadable`; resume ends with `invalid_discovery_checkpoint`". The read half passes. The resume half fails on the live route.

Severity: R33 (AC8) fails, but only by a SQL tamper of a stored row, which is **synthetic** input that no file or documented caller produces. MINOR at most.

**CORRECTION INSTRUCTION**
- Behaviour (binding: R33, AC8 `unreadable`, AC7 bounds unchanged): when `TikTokKeywordCollector.collect` receives a checkpoint that holds a `selection` member in phase `start`, `progress` or `download`, it raises `EvidenceError('invalid_discovery_checkpoint')` before any HTTP request. This is the same layer as the existing phase and step checks. The runner and worker then end the task `invalid_discovery_checkpoint`, and `close_selection` leaves the unreadable value as it is (the existing GF6 behaviour). `ProfileSupplementation` delegates its primary phase to this collector, so that path is covered too.
- Regression test first: `tests/test_source_selection_live.py::test_r33_live_checkpoint_selection_tamper_resumes_with_invalid_checkpoint`, parametrized over `5`, `true`, `[1]` and `{"policy_digest": "bad", "ranked": [], "omitted": []}`. Input: `live(stack, tmp_path)`, `live_costs`, `requests = http_boundary(monkeypatch, [(202, {'snapshot_id': 'sd_t'}, {'Retry-After': '30'})])`, a worker with a controlled clock, the first `run_one`, then `UPDATE ingestion_runs SET checkpoint = checkpoint || jsonb_build_object('selection', <value>::jsonb)`, then clock + 30 s and `run_one`. Expected: the task read before the resume is `{'status': 'unreadable'}`; the failure is `{'phase': 'collection', 'code': 'invalid_discovery_checkpoint'}`; `len(requests) == 1`; nothing raises.
  - Near-miss controls: the untampered R88 and R72 flows are unchanged.
- Scope limits: change only the live collector's checkpoint validation. Do not change the offline collector (it already compares), the read projection, `close_selection` or the request body.

---

## C4 — docs/tasks.md omits the installed engagement upper bound

**Vote: REAL — MINOR.** own_repro = true (a doc read and a pure probe).

Evidence (`validator-20261130235206-60962`; the same time and bucket, candidate 2 has engagement 1):
```
V_C4 1000000000000000000 [1, 2] {... 'engagement': {'metric': 'synthetic.views.v1', 'value': 1000000000000000000}, ..., 'unknowns': []}
V_C4 1000000000000000001 [2, 1] {... 'engagement': None, ..., 'unknowns': ['engagement']}
```
- `docs/tasks.md:225` says that a known candidate has "a non-negative integer value". `:230` says "an input that is present is recorded". `selection.count` (`src/smi_ingestion/adapters/selection.py:62-64`, `MAX_RANK_VALUE = 10 ** 18`) makes a larger value unknown and records `null`. No other doc states this bound (git grep of `docs/`).

Severity: AC13 requires `docs/tasks.md` to state "the installed behaviour of AC1–AC12", and R99 says "an engagement value above `10**18` is an unknown input". This is doc drift that misstates the behaviour. The numeric input is synthetic, but the prose is real. MINOR.

**CORRECTION INSTRUCTION (docs only)**
- Behaviour (binding: AC13, R99, the accepted C17 choice of a bounded writer):
  - `docs/tasks.md:225`: a known candidate has an integer engagement value from 0 through `10**18`.
  - `docs/tasks.md:230`: an input that is present and in range is recorded. An engagement value outside 0..`10**18`, or a publication time with no UTC value, is recorded as `null` and is listed in `unknowns`.
  - Use ASD-STE100 style.
- Regression first: add a check to `tests/test_source_capability_docs.py` that asserts `docs/tasks.md` contains `10**18` (or the chosen literal spelling) in the selection section. It must fail before the edit.
- Scope limits: docs and that one docs test only. Do not change the bound or the code.

---

## C5 — traceability FR-P03 "installed foundation" is still source-order

**Vote: NOT REAL.** own_repro = true (repository read).

- The strings are present (`implementation-roadmap/traceability.md:40`, `traceability.json:601,605`) and unchanged since 8ca1200. But no binding S11 requirement covers this file:
  - AC13 lists the documents S11 must update, and `implementation-roadmap/` is not among them.
  - The repository rule "Keep `docs/` aligned" names `docs/`.
- `implementation-roadmap/README.md` says that the traceability files are **rendered** ("Never edit the rendered files. Regeneration overwrites all of them"). They are a planning reference whose "installed foundation" paths "were inspected, not executed for this plan" (`source/build_plan.py:115`).
- `git log -- implementation-roadmap/traceability.md` shows only `f73d93f ready to improve`. No completed story (S01–S10, S19) has updated a foundation cell, so the column is a planning-time snapshot by convention. The cited obligation (catalog C4.4 or the CLAUDE.md docs rule) does not reach this generated planning file.
- If the owner wants a living trace, that is a roadmap-process decision outside S11. Non-binding: regenerate the trace from `source/` in a roadmap maintenance change.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
```
