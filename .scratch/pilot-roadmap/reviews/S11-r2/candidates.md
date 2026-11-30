# S11 round 2 merged candidates

Five candidates. No votes are included. The lead coordinated and merged fresh-agent evidence; it did not hunt or vote. Verification: 14 FIXED / 0 NOT FIXED / 2 PARTIAL. FIXED round-1 items, decided KL1–KL3, C13’s rejected labels and the nine expected guard diagnostics are excluded. C1 merges verification C2 and L2’s additional first-emission instances under the accepted class-F correction; C4 merges L3/L4 duplicates. Every remaining candidate brings new evidence or retains an explicitly PARTIAL correction.

Proposed severity: MAJOR 1; MINOR 4; BLOCKER 0. Primary tags: behaviour-change 1; test-gap 1; spec-intent 1; doc-drift 2. PRE-EXISTING: 1 partially pre-existing candidate (C1’s metadata parser exception), 0 wholly pre-existing candidates.

Baseline `git show` checks: runner.py and contracts.py establish no baseline S11 selection frontier; keyword_fixture.py/local.py establish C1’s pre-existing metadata exception; tiktok_keyword/__init__.py establishes no baseline S11 selection validation; new receipt/namespace files are absent; docs/tasks.md has no bounded-selection section; traceability.md/json retain formerly accurate source-order foundation text. See baseline-checks.md.

# C1 — Class-F ranked frontier is still lost at first emission/save

- Lenses: correction verification; L2.
- Tag: `behaviour-change`; class F, additional `hostile-input` instances.
- Proposed severity: **MAJOR** (original accepted S11-R1-C2 severity).
- Location: `src/smi_ingestion/runner.py:257`; `src/smi_ingestion/adapters/keyword_fixture.py:147`; `src/smi_ingestion/adapters/keyword_fixture.py:158`; `src/smi_tasks/worker.py:481`; filesystem boundary `src/smi_ingestion/evidence.py:208` and parser `src/smi_ingestion/adapters/local.py:16`.
- Expected: AC8/R96 and accepted C2’s class-F correction preserve the already computed ranked frontier on first emission or first save failure, record remaining omissions as `not_collected_run_failed`, and add no request/record.
- Actual: save `OSError` bypasses frontier persistence on both discovery routes; malformed offline timestamp metadata raises `AttributeError` outside the new emission wrapper and worker failure closure.
- Reproduction input: **real**, documented local corpus/payload storage paths; real worker/collectors and simulated live HTTP. All concrete variants and literal outputs follow.
- PRE-EXISTING: **yes, partially**. `git show 8ca1200:src/smi_ingestion/adapters/keyword_fixture.py` and `.../local.py` retain the same malformed-metadata parser exception (independently executed in the evidence below). The S11 ranked-selection frontier requirement is new; the base CollectedBatch has no frontier and no S11 ranking policy. The first-save S11 selection loss is not asserted to be an older selection defect. This tag preserves the distinction instead of attributing the old parser exception to S11.
- Decided-list treatment: retained because verify-r1 marks C2 PARTIAL. This adds concrete filesystem-save and metadata-emission instances; no FIXED correction is reopened.
- All instances: first or later payload filesystem save on offline/live, including a supplemented live primary; offline `captured_at` and `source_as_of`, each list/object/int/bool. The first-save cases and eight first-emission cases were independently run; later-save implications are code-traced, not claimed as independently run.

Review head: `d35567f99e07a1f7f70777a8ec5543f133148f74` (product-identical to `9aef9686682afda38700a441732192923b3f4005`). Ticket baseline: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. OUT is this file’s directory.

## Verbatim verification evidence

### C2 — PARTIAL (original MAJOR; retain as candidate)

The rank-one oversized-record and `payload_storage_unconfigured` cases are fixed: the focused rank-one, rank-two, first offline save and first live save regressions passed. `KeywordFixtureCollector.collect` retains its computed ranked selection in `CollectionFailure`/`CollectedBatch.frontier`; the live collector also supplies a terminal frontier.

**Uncorrected instance: a real filesystem error on the first payload save drops the frontier, on both routes.** The binding class-F correction and AC8/R96 require the ranked selection to survive every terminal failure at the first save, with no extra record/request. At `src/smi_ingestion/runner.py:257-262`, the failed-save handler handles only `EvidenceError`. `EvidenceStore.save` performs real filesystem operations at `src/smi_ingestion/evidence.py:208-212`; their `OSError` escapes to `src/smi_tasks/worker.py:481-487`. The worker invokes `close_selection`, but the run still has the initial checkpoint, so there is no selection to close.

Independent reproduction `test_first_save_payload_directory_becomes_file[offline|live]` uses ordinary admitted tasks and real collectors/worker, with simulated HTTP for live. After worker construction, the configured payload directory under OUT is replaced with a file before execution; the first real `.tmp` creation encounters ENOTDIR. This is a real filesystem-input failure producible against the documented configured payload root, not a fabricated stored row or custom collector. Permission loss, a read-only mount or storage I/O errors take the same unhandled save path. No product method is monkeypatched in these two probes.

Literal emitted output (the complete lines are in the managed stdout):

```text
FIRST_SAVE_IO offline {"failure": {"code": "offline_input_unavailable", "phase": "collection"}, "run": {"checkpoint": {"index": 0}, "records_used": 0, "requests_used": 0, "status": "running"}, "selection": {"capability": {"entry_digest": "c7703b10edb2dde2385630f5924711dfc1190e8e589b8db43af89fe2df7ec795", "registry_version": "source-capabilities-v1", "route": "offline-keyword-json"}, "omissions": [], "policy": {"engagement_rule": "route_primary_metric_desc", "method": "bounded-recency-engagement-v1", "recency_bucket_days": 1, "recency_rule": "published_at_desc", "trend_baseline": "none", "unknown_disposition": "after_known", "version": "pilot-selection-1"}, "ranked_count": 0, "status": "not_started"}, "task_status": "failed"}
FIRST_SAVE_IO live {"failure": {"code": "offline_input_unavailable", "phase": "collection"}, "run": {"checkpoint": {"index": 0}, "records_used": 0, "requests_used": 0, "status": "running"}, "selection": {"capability": {"entry_digest": "b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982", "registry_version": "source-capabilities-v1", "route": "brightdata-tiktok-keyword"}, "omissions": [], "policy": {"engagement_rule": "route_primary_metric_desc", "method": "bounded-recency-engagement-v1", "recency_bucket_days": 1, "recency_rule": "published_at_desc", "trend_baseline": "none", "unknown_disposition": "after_known", "version": "pilot-selection-1"}, "ranked_count": 0, "status": "not_started"}, "task_status": "failed"}
>       assert done['selection']['status'] == 'recorded'
E       AssertionError: assert 'not_started' == 'recorded'
FAILED ::test_first_save_payload_directory_becomes_file[offline]
FAILED ::test_first_save_payload_directory_becomes_file[live]
2 failed, 2 passed, 1 warning in 2.27s
```

Expected offline ranked list `[2,1,8,3,4,7]`, outside omissions for 5 and 6 plus failed omissions for all six ranks; expected live ranked list `[1]` and failed omission for 1. Both reads should be `recorded`. Actual: no selection or omissions. All instances: the shared failed-save handler affects offline-keyword and live-keyword batches, including a live primary wrapped in supplementation; on a later save it retains only the older checkpoint. This report proves the first-save loss on each collector route. Restart cannot restore the missing selection for a terminal task, because terminal worker retries return the saved result.


## Verbatim additional L2 evidence

## S11-R2-L2-1 — malformed source timestamps escape the first-emission frontier wrapper

- Class: `hostile-input` (C3.5), class F.
- Severity: **MAJOR**, retaining accepted C2's original severity for this additional first-emission instance.
- Current locations: `src/smi_ingestion/adapters/keyword_fixture.py:147` and `:158`; propagation boundaries `src/smi_ingestion/runner.py:232` and `src/smi_tasks/worker.py:481`; underlying parser `src/smi_ingestion/adapters/local.py:16`.
- Expected: contract **AC8, Run checkpoint**, as amended by S11-R1-C2/C3, requires the collector's ranked selection to reach the run on failures at the first emission or first save, with all remaining candidates omitted `not_collected_run_failed`, no extra request or record, and a recorded task selection. AC7's failure omissions and binding S11-HG1/G17 require the same durable closure. R96 is the new class-F row; this is another first-emission input in that class.
- Actual: the rank-1 source record can have `captured_at: []` or `source_as_of: []` (also object, integer or boolean). Ranking succeeds; then `parse_time` calls `.replace` on that value. The new wrapper excludes `AttributeError`, as do the runner's collector exception boundary and the worker's failure boundary. `run_one` raises; the task remains `collecting`, its run remains `running`, no checkpoint selection was saved, and task selection is `not_started`.
- Input classification: **real** by REVIEW.md's definition. `offline-keyword-json` is a documented local file acquisition path. `discovery_setup` writes an ordinary corpus/manifest in the exact shape the installed collector reads; this test changes one JSON field in that source corpus before admission, pins its actual digest, and submits through the ordinary approved-task path. No stored row is hand-installed, no collector or parser is patched, and all workers/collectors/runner/evidence stores are real. The route's evidence is intentionally marked synthetic by product policy; that does not make a malformed operator corpus unproducible by a documented caller.
- Decided-list/new-evidence status: verification C2 is PARTIAL, not FIXED. This report adds a **first-emission `AttributeError`** instance to its already established first-save filesystem error. It does not re-report a FIXED item or assert that the underlying parser exception was introduced by S11.
- PRE-EXISTING attribution: **yes for the parser exception**. Executing the collector loaded from `git show 8ca1200f9ac2098316669ce05de2df552e58cfb8:src/smi_ingestion/adapters/keyword_fixture.py` reproduces the identical exception. The new S11 obligation is the durable ranked-selection frontier for failures at first emission; the correction added the wrapper but leaves this exception outside it. The lead should merge this evidence into C2 rather than count an unrelated new regression.

### Independent reproduction

OUT = `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review`.

Probe: `OUT/test_l2_hostile.py`. It changes source position 2 (rank 1) in the standard corpus, then uses `setup`, `admit` and the real `work` helper. It catches the escaped exception only to read and print the resulting durable state, then asserts that no exception escaped and selection was recorded.

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l2-db-tmp /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/test_l2_hostile.py
```

Lease was explicitly granted by the lead before this command and explicitly released after it. Managed log: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130162611-66046/stdout.log`.

Literal emitted output (pytest's leading `F` progress markers omitted):

```text
MALFORMED_TIMESTAMP captured_at list escaped= AttributeError: 'list' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of list escaped= AttributeError: 'list' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP captured_at dict escaped= AttributeError: 'dict' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of dict escaped= AttributeError: 'dict' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP captured_at int escaped= AttributeError: 'int' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of int escaped= AttributeError: 'int' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP captured_at bool escaped= AttributeError: 'bool' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of bool escaped= AttributeError: 'bool' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
E       assert "AttributeError: 'bool' object has no attribute 'replace'" is None
8 failed, 1 warning in 4.86s
```

The sole warning was `PytestConfigWarning: Unknown config option: cache_dir`, because the wrapper provides a redirected cache option while this invocation disables the cache provider. Exit 1; all eight parametrizations ran.

Independent baseline control, using the real baseline source without a worktree or source edit:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l2_baseline_probe.py
```

```text
BASELINE captured_at AttributeError 'list' object has no attribute 'replace' frontier= None
HEAD captured_at AttributeError 'list' object has no attribute 'replace' frontier= None
BASELINE source_as_of AttributeError 'list' object has no attribute 'replace' frontier= None
HEAD source_as_of AttributeError 'list' object has no attribute 'replace' frontier= None
```

All demonstrated instances: both source-record timestamp fields (`captured_at`, `source_as_of`), each with list, object, integer and boolean values. Both are parsed at the same statement and bypass the same three exception boundaries. The primary live collector does not parse these source fields, so it is not included in this instance list. A separate restart was not run; no claim of a tested restart is made.


## Exact verification probe commands and outcomes

Focused installed regressions were run once, sequentially through the required managed review wrapper:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/verify-pytest-tmp tests/test_selection_policy.py tests/test_source_selection_gatefix.py tests/test_source_selection_live.py tests/test_source_selection_tasks.py tests/test_source_capability_docs.py tests/test_source_capability_receipts.py tests/test_source_namespaces.py
```

Result: **2 failed, 303 passed, 1 warning in 133.78s**; exit 1. Managed stdout: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130161117-57676/stdout.log`. The two failures are reproduced below under C15. All other tests in these seven modules passed.

Independent probes are retained as `OUT/test_verify_r1_extra.py`:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/verify-extra-tmp /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/test_verify_r1_extra.py
```

Result: **2 failed, 2 passed, 1 warning in 2.27s**; exit 1. Managed stdout: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130161400-59409/stdout.log`. Failures are the two C2 contract assertions; passing probes demonstrate the C15 evidence gaps.

Both runs emitted `PytestConfigWarning: Unknown config option: cache_dir`. This is caused by explicitly disabling pytest's cache provider while the managed wrapper supplies its external `cache_dir` option. Caches were disabled, and this warning is not attributed to product code. No tests were skipped. No full suite or shared check was rerun: the staged check record is valid but exits 1 at the expected guard stage, with Python and node not run; the authorized full-suite log ends `5502 passed in 3200.88s (0:53:20)`. Those records describe 9aef968, whose product paths equal the pinned source. Two exploratory shell searches had unmatched unquoted globs (`docs/api*` and `tests/test_brightdata*.py`); they did not run their intended searches and were replaced by explicit tracked-path/git-grep inspection. They were not checks or product failures.



---

# C2 — Accepted per-route receipt and namespace evidence is incomplete

- Lenses: correction verification.
- Tag: `test-gap`.
- Proposed severity: **MINOR** (original accepted S11-R1-C15 severity).
- Location: `tests/test_source_capability_receipts.py:192`; `tests/test_source_capability_receipts.py:365`; `tests/test_source_capability_receipts.py:390`; `tests/test_source_namespaces.py:97`.
- Expected: accepted C15/AC2/AC11/R66 require real collector/mapper receipts, independent compared-limit controls, limit-plus-one cases, and retaining namespace graph coverage including `tiktok:public`.
- Actual: two snapshot controls fail on copied 0444 fixture modes before the product check; several compared-limit controls remain absent; removing `tiktok:public` still passes the graph check.
- Reproduction input: **real** for managed read-only tree/fixture permission failures; **synthetic near-miss controls** for incorrect registry values and missing namespace input. This is an evidence-gap candidate, not an assertion of a production registry/graph error.
- PRE-EXISTING: **no**. Both evidence files are absent at the ticket baseline (`git show` returned path-not-present errors); they implement new S11 obligations.
- Decided-list treatment: retained because verify-r1 marks C15 PARTIAL. C13’s rejected identical method labels are not re-reported. The R66 web-retention exemption does not exempt retained `tiktok:public`.
- All instances: both snapshot size parameters; profile `max_profiles`/`max_http_requests`; keyword response cap transport assertion; oEmbed `max_references`/`max_http_attempts`; web `max_references`; graph assertion omits retained profile namespace. Tested and inspection-only evidence is distinguished below.

Review head: `d35567f99e07a1f7f70777a8ec5543f133148f74` (product-identical to `9aef9686682afda38700a441732192923b3f4005`). Ticket baseline: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. OUT is this file’s directory.

## Verbatim verification evidence

### C15 — PARTIAL (original MINOR; retain as candidate)

The missing recent-X collector/promotion and snapshot import receipts, X limit-plus-one tests, minimal oEmbed result and profile-only Bright Data result were added. The ordinary cases and X limit boundaries passed. The external-identity and account-support checks now assert four account namespaces. The correction remains incomplete in the following identified instances:

1. **The new snapshot boundary test does not run successfully in the managed read-only source.** `tests/test_source_capability_receipts.py:365-390` copies the curated fixture with `shutil.copytree`, preserving 0444 file modes, then tries to overwrite the copy. Both parametrizations fail before `snapshot.load_snapshot`, so neither the exact-limit control nor limit-plus-one refusal is tested. This is a real tree/environment input; no tamper or mutation probe is needed. Original severity stays MINOR for this accepted evidence-gap item; any separate test-environment/check severity determination belongs to hunting/voting.

Literal installed-test output (full trace is at the managed stdout above):

```text
>       (manifest.parent / document['snapshot']).write_bytes(b' ' * size)
tests/test_source_capability_receipts.py:390:
>       return io.open(self, mode, buffering, encoding, errors, newline)
E       PermissionError: [Errno 13] Permission denied: '/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/verify-pytest-tmp/test_snapshot_json_one_byte_ab0/snapshot/observations.json'
E       PermissionError: [Errno 13] Permission denied: '/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/verify-pytest-tmp/test_snapshot_json_one_byte_ab1/snapshot/observations.json'
FAILED tests/test_source_capability_receipts.py::test_snapshot_json_one_byte_above_the_limit_is_refused[16777216-snapshot_digest_mismatch]
FAILED tests/test_source_capability_receipts.py::test_snapshot_json_one_byte_above_the_limit_is_refused[16777217-snapshot_too_large]
2 failed, 303 passed, 1 warning in 133.78s (0:02:13)
```

2. **The receipt still omits compared limit keys and independent bound controls.** `test_brightdata_profile_lookup_receipt_and_bounds` at `tests/test_source_capability_receipts.py:192-206` compares only paid-call and response-byte upper inequalities; neither `max_profiles` nor `max_http_requests` is checked. The independent probe changes those registry values to zero and invokes the unchanged receipt; it passes:

```text
C15_RECEIPT incorrect max_profiles=0 and max_http_requests=0: existing receipt still passed
```

That near-miss is synthetic and demonstrates the evidence gap, not an asserted production registry mismatch. Other same-class omissions in the per-route receipts are the Bright Data keyword response cap (no cap passed to transport is asserted), oEmbed max_references and total max_http_attempts, and web max_references. The focused new C15 block adds limit-plus-one coverage only for X and snapshot; it does not supply the binding per-compared-key matrix for the other routes. Existing adapter tests do cover some generic bounds, but do not make the registry receipt comparisons or all installed-limit-plus-one cases complete. C15 expressly required independent literal expected values and a near-miss control, so these successful small-input inequalities are insufficient evidence.

3. **The R66 graph check still ignores the newly retaining profile namespace.** `tests/test_source_namespaces.py:97-101` filters to the two keyword namespaces, although the added `tiktok:public` observation at `:46-49` has can_retain=True. S11-HG9 exempts the nonretaining web route; it does not exempt this profile result. The probe removes the tiktok:public batch entirely and the existing graph check still passes:

```text
C15_GRAPH removed retaining tiktok:public input: existing graph check still passed
```

This is a synthetic near-miss proving an omitted assertion, capped at original MINOR. It does not claim the installed graph merges namespaces. The external-identity and account-support tests correctly require the profile namespace, while the graph test does not establish C15/AC11's expanded namespace guarantee.


## Exact verification probe commands and outcomes

Focused installed regressions were run once, sequentially through the required managed review wrapper:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/verify-pytest-tmp tests/test_selection_policy.py tests/test_source_selection_gatefix.py tests/test_source_selection_live.py tests/test_source_selection_tasks.py tests/test_source_capability_docs.py tests/test_source_capability_receipts.py tests/test_source_namespaces.py
```

Result: **2 failed, 303 passed, 1 warning in 133.78s**; exit 1. Managed stdout: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130161117-57676/stdout.log`. The two failures are reproduced below under C15. All other tests in these seven modules passed.

Independent probes are retained as `OUT/test_verify_r1_extra.py`:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/verify-extra-tmp /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/test_verify_r1_extra.py
```

Result: **2 failed, 2 passed, 1 warning in 2.27s**; exit 1. Managed stdout: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130161400-59409/stdout.log`. Failures are the two C2 contract assertions; passing probes demonstrate the C15 evidence gaps.

Both runs emitted `PytestConfigWarning: Unknown config option: cache_dir`. This is caused by explicitly disabling pytest's cache provider while the managed wrapper supplies its external `cache_dir` option. Caches were disabled, and this warning is not attributed to product code. No tests were skipped. No full suite or shared check was rerun: the staged check record is valid but exits 1 at the expected guard stage, with Python and node not run; the authorized full-suite log ends `5502 passed in 3200.88s (0:53:20)`. Those records describe 9aef968, whose product paths equal the pinned source. Two exploratory shell searches had unmatched unquoted globs (`docs/api*` and `tests/test_brightdata*.py`); they did not run their intended searches and were replaced by explicit tracked-path/git-grep inspection. They were not checks or product failures.



---

# C3 — Live resume ignores unreadable stored selection and performs another request

- Lenses: L1.
- Tag: `spec-intent` (R33 test gap).
- Proposed severity: **MINOR**.
- Location: `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:98`, `:211`, `:236`.
- Expected: R33/AC8 reject tampered checkpoint selection on resume with `invalid_discovery_checkpoint`.
- Actual: live resume sends another HTTP request, replaces the unreadable selection, and ends with `provider_snapshot_failed`.
- Reproduction input: **synthetic**, SQL tamper of stored selection; severity capped at MINOR.
- PRE-EXISTING: **no**. Baseline live `collect` validates phase/step but has no S11 stored selection/policy; the route-independent R33 obligation was introduced by S11.
- Decided-list treatment: new live-path R33 evidence; not a re-report of any FIXED correction.
- All instances: scalar `5`, `true`, `[1]`, and wrong-policy-digest selection on real progress resume; shared start/download/supplemented-primary validation omission is code-traced.

Review head: `d35567f99e07a1f7f70777a8ec5543f133148f74` (product-identical to `9aef9686682afda38700a441732192923b3f4005`). Ticket baseline: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. OUT is this file’s directory.

## Verbatim independent reproduction and evidence

## S11-R2-L1-1 — Live resume ignores an unreadable stored selection

- Class: `spec-intent` (`test-gap`: R33/GF7 is exercised only on the offline collector).
- Severity: **MINOR**. Reproduction input is **synthetic**: SQL tampering of a live run checkpoint. The admitted task, worker, database and collectors are real; only external HTTP is simulated. No documented producer writes these malformed values, so severity is capped at MINOR.
- Location: `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:98` (validation at lines 98–106 omits `selection`), with replacement at `:211` and `:236`.
- Expected: contract **R33 / AC8** requires a tampered `ingestion_runs.checkpoint.selection` to read as `selection.status = "unreadable"`, and resume to end with **`invalid_discovery_checkpoint`**, with nothing raising. R33 is route-independent. AC7 applies the pinned policy to both discovery collectors. The GF7 regression in `tests/test_source_selection_gatefix2.py::test_gf7_each_checkpoint_selection_member_tamper_resumes_with_invalid_checkpoint` currently uses only the offline `interrupted()` helper.
- Actual: after a legitimate live POST returns 202/provider_pending, tampering `checkpoint.selection` produces the required unreadable read. On resume, the live collector checks only the checkpoint object, phase and step. It sends another HTTP GET, consumes a simulated failed snapshot receipt, and replaces the corrupt selection with a fresh empty selection. The task ends with `provider_snapshot_failed` and `selection.status = "recorded"`, rather than refusing the checkpoint.
- All instances found: this shared live `collect` path admits the four independently tested values `5`, `true`, `[1]`, and an object with `policy_digest: "bad"`. The missing validation affects its start, progress and download dispatch paths; `ProfileSupplementation.collect` also delegates its primary phase to this same collector. The independent public-worker reproduction covers the normal progress-resume path. The offline path compares the saved selection with its computed selection and does not have this defect.
- Decided-list relation: this is new evidence on the live R33 path, not a repetition of any FIXED round-1 correction. Baseline comparison: the base collector has no S11 selection checkpoint implementation; this is a new S11 contract omission, not a claimed change to an older selection validator.

Independent probe file: `OUT/test_l1_live_checkpoint.py` (four parametrized cases; imports the installed real-stack and clock fixtures). Exact managed command, after the lead's explicit database lease grant:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l1-live-tmp /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/test_l1_live_checkpoint.py tests/test_selection_policy.py tests/test_source_capabilities.py
```

Literal output for the first independent case:

```text
L1_R33 {"after": {"capability": {"entry_digest": "b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982", "registry_version": "source-capabilities-v1", "route": "brightdata-tiktok-keyword"}, "omissions": [], "policy": {"engagement_rule": "route_primary_metric_desc", "method": "bounded-recency-engagement-v1", "recency_bucket_days": 1, "recency_rule": "published_at_desc", "trend_baseline": "none", "unknown_disposition": "after_known", "version": "pilot-selection-1"}, "ranked_count": 0, "status": "recorded"}, "before": {"status": "unreadable"}, "checkpoint": {"phase": "completed", "selection": {"omitted": [], "policy_digest": "886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a", "ranked": []}}, "failure": {"code": "provider_snapshot_failed", "phase": "collection"}, "http_requests": 2, "tamper": "5"}
>       assert done['failure'] == {'phase':'collection','code':'invalid_discovery_checkpoint'}
E       AssertionError: assert {'phase': 'co...pshot_failed'} == {'phase': 'co...y_checkpoint'}
E         {'code': 'provider_snapshot_failed'} != {'code': 'invalid_discovery_checkpoint'}
FAILED ::test_r33_live_checkpoint_tamper_refuses_before_resume_request[5] - A...
FAILED ::test_r33_live_checkpoint_tamper_refuses_before_resume_request[true]
FAILED ::test_r33_live_checkpoint_tamper_refuses_before_resume_request[[1]]
FAILED ::test_r33_live_checkpoint_tamper_refuses_before_resume_request[{"policy_digest":"bad","ranked":[],"omitted":[]}]
4 failed, 127 passed, 1 warning in 6.28s
```

The other three emitted cases have the same before/after, failure, checkpoint and request count; their complete literal lines are in `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130162505-65200/stdout.log`. Managed command exit: **1**. The lease was released after completion. All 127 installed pure policy/registry tests passed. The warning is `PytestConfigWarning: Unknown config option: cache_dir`, from disabling pytest's cache provider while the wrapper supplies that option.



---

# C4 — Task documentation omits the installed engagement upper bound

- Lenses: L3 and L4 (duplicate reports merged).
- Tag: `doc-drift`.
- Proposed severity: **MINOR**.
- Location: `docs/tasks.md:225`, `docs/tasks.md:230`; implementing bound `src/smi_ingestion/adapters/selection.py:60`.
- Expected: AC13/R99 document that known engagement is an integer from 0 through `10**18`; larger present values are unknown and are recorded as null engagement.
- Actual: the guide says any non-negative integer is known and any present input is recorded.
- Reproduction input: **real documentation**; numerical controls are **synthetic**, so runtime evidence is MINOR at most.
- PRE-EXISTING: **no**. The selection section is absent at 8ca1200; the correction adds the upper bound while retaining the earlier prose.
- Decided-list treatment: C17 writer/reader round-trip remains FIXED. This is new stale-documentation evidence after its approved bound choice; no reversal of the bound is requested.
- All instances: the known-candidate definition at line 225 and the present-input recording promise at line 230. L3/L4 independently found the same two statements.

Review head: `d35567f99e07a1f7f70777a8ec5543f133148f74` (product-identical to `9aef9686682afda38700a441732192923b3f4005`). Ticket baseline: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. OUT is this file’s directory.

## Verbatim L4 evidence and reproduction

# S11-R2-L4-1 — The documented known-input rule omits the installed engagement bound

- **Class:** `doc-drift` (catalog C4.1/C4.2).
- **Severity:** **MINOR**. The prose is real tracked product documentation; the numerical demonstration uses synthetic candidate values. Synthetic-only numerical evidence is capped at MINOR.
- **Current locations / all instances:** `docs/tasks.md:225` calls a matched record with a valid publication time and any “non-negative integer value” a known candidate; `docs/tasks.md:230` says “an input that is present is recorded.” Both omit the now-installed rejection of engagement above `10**18`. No other affected product-doc or changed instruction-file statement of this bound was found.
- **Expected:** AC13 requires `docs/tasks.md` to state the installed AC7–AC8 behavior. The amended contract R99 explicitly requires engagement above `10**18` to be unknown, with `unknowns` naming engagement. The accepted C17 correction allows bounding the writer; the code chose that option. The two sentences therefore need to describe the bounded accepted integer range and distinguish present but out-of-range inputs from recorded inputs.
- **Actual:** `src/smi_ingestion/adapters/selection.py:60-65` accepts only integers in `0..10**18`. `:92` sends every other engagement to the unknown-candidate group, and `:108-113` records it as null with `unknowns=['engagement']`. Thus the documented newer known candidate can actually rank behind an older candidate, and its present metric is omitted from rank inputs.
- **New evidence relative to the decided/FIXED list:** C17's writer/reader round-trip correction remains FIXED. This finding concerns the two unchanged documentation promises after that correction introduced the upper bound. It does not request reversing the approved bound or re-report the repaired round-trip defect.
- **PRE-EXISTING:** no. The bounded-selection section is introduced in the full S11 range; the engagement bound was added in the correction range.

Independent reproduction (prepared probe retained at `OUT/probe_l4.py`; `OUT` is this report's directory):

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/probe_l4.py
```

The probe imports the installed selection module. Candidate 1 is matched, published `2026-10-30T00:00:00Z`, engagement `1000000000000000001`; candidate 2 is matched, published `2026-10-29T00:00:00Z`, engagement `1`. Under the documented rule both are known and newest-first gives `[1,2]`. Literal output, exit 0:

```text
L4 engagement 1000000000000000001 rank order: [2, 1]
L4 engagement 1000000000000000001 recorded inputs: {"engagement": null, "published_at": "2026-10-30T00:00:00+00:00", "recency_bucket": 20756, "trend": "unknown_no_supported_baseline", "unknowns": ["engagement"]}
L4 engagement 1000000000000000000 accepted: 1000000000000000000
L4 baseline digests / failure registry / retry exclusion: agree
L4 unknown route: unknown_source_route readiness calls: 0
L4 changed AGENTS/CLAUDE pairs: 8 relative symlinks agree
```

Managed stdout: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130163259-71540/stdout.log`.


## Independent L3 reproduction (verbatim)

Independent reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l3_rank_bound_probe.py
```

Literal output (exit 0; run `review-20261130163228-70789`):

```text
value=1000000000000000000 order=[1, 2] engagement={'metric': 'synthetic.views.v1', 'value': 1000000000000000000} unknowns=[]
value=1000000000000000001 order=[2, 1] engagement=None unknowns=['engagement']
```

The probe gives both candidates the same valid publication time, matched status and bucket; candidate 2 has engagement 1. The old documented non-negative-integer rule predicts candidate 1 first for both inputs. Literal current prose from `nl -ba docs/tasks.md | sed -n '225,230p'` includes:

```text
225  1. Known candidates: a `matched` record with a valid publication time and a non-negative integer value of the route's main engagement metric ...
230  ... an input that is present is recorded, also for an unassessable record. ...
```



---

# C5 — Current FR-P03 foundation still describes installed selection as source-order only

- Lenses: L3.
- Tag: `doc-drift`.
- Proposed severity: **MINOR**.
- Location: `implementation-roadmap/traceability.md:40`; `implementation-roadmap/traceability.json:601`, `:605`.
- Expected: current-foundation/contract descriptions distinguish installed S11 bounded versioned recency/engagement selection from future broader selection/trend.
- Actual: the active traceability row still calls prioritization future and installed selection source-order only.
- Reproduction input: **real**, tracked documentation.
- PRE-EXISTING: **no as a defect**. The baseline contains the same strings, but baseline code had no S11 policy ordering, so those foundation claims were accurate then. S11 makes them stale. The baseline strings were checked with `git show` at both paths.
- Decided-list treatment: new stale-current-foundation instances outside C8’s four sentences and C9’s corrected docs/roadmap.md sentence. Proposed spec headers and unimplemented broader S27 behavior are not reported.
- All instances: both foundation and contract cells in Markdown and their two JSON members; no exact copy under implementation-roadmap/source was found by the hunter.

Review head: `d35567f99e07a1f7f70777a8ec5543f133148f74` (product-identical to `9aef9686682afda38700a441732192923b3f4005`). Ticket baseline: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. OUT is this file’s directory.

## Verbatim independent reproduction and evidence

## S11-R2-L3-2 — Current FR-P03 foundation still calls installed selection source-order only

- Class: `doc-drift`; severity: **MINOR**.
- Locations/all instances: `implementation-roadmap/traceability.md:40` (both the foundation and contract cells); `implementation-roadmap/traceability.json:601` (foundation), `implementation-roadmap/traceability.json:605` (contract). No matching source/template copy of these exact strings was found under `implementation-roadmap/source`.
- Expected: repository guidance requires docs to align with the current implementation and distinguish installed behavior from future design. The L3 stale-prose obligation and catalog C4.4 apply when a feature installs behavior active text calls future/absent. S11 AC7 installs versioned recency/engagement prioritization inside a bounded sample; AC8 persists exact inputs and unknown trend evidence. The current foundation must state that bounded capability, while broader progressive selection, a supported trend baseline, and live/human acceptance may remain future/unverified.
- Actual: FR-P03's current-foundation cell says `Future beyond installed fixture/source-order selection`, and its contract cell says `future versioned prioritization with exact inputs and gaps; installed source-order narrower`. The row links S11. These specific descriptions of the **installed foundation** remain false after S11. This does not treat intentionally proposed spec headers or unimplemented S27 behavior as shipped.
- Input: real tracked documentation, no synthetic tamper.
- PRE-EXISTING: no as a defect. The strings are unchanged from `8ca1200`, where the keyword collector emitted source order and no selection-policy implementation existed. S11 makes those formerly accurate foundation descriptions stale. This is outside the four C8 sentences and the C9 roadmap sentence already marked FIXED.

Independent reproduction (read-only):

```sh
git grep -n -E 'Future beyond installed fixture/source-order selection|future versioned prioritization' -- implementation-roadmap/traceability.md implementation-roadmap/traceability.json
```

Literal output:

```text
implementation-roadmap/traceability.json:601:    "foundation": "Future beyond installed fixture/source-order selection",
implementation-roadmap/traceability.json:605:    "contract": "D1/T1: future versioned prioritization with exact inputs and gaps; installed source-order narrower",
implementation-roadmap/traceability.md:40:| FR-P03 | Prioritize recency, engagement, and trend evidence | Future beyond installed fixture/source-order selection | Operators and planners can distinguish a route's installed capability, actual access/use permission and field/time coverage before work is admitted. | Pipeline progressive plan shows recency then evidence-dependent engagement/trend priority | Actual live/provider or named human acceptance remains independent of build. | [src/smi_ingestion/adapters/](../src/smi_ingestion/adapters/), [src/smi_tasks/discovery/](../src/smi_tasks/discovery/), [src/smi_tasks/supplementation/policy.py](../src/smi_tasks/supplementation/policy.py) | D1/T1: future versioned prioritization with exact inputs and gaps; installed source-order narrower | smi_ingestion.adapters owns route capabilities/provenance; smi_tasks owns approved route scope; smi_review exposes D1 | [S11: Describe usable source routes and bounded selection policy](specs/11-source-capabilities.md), [S27: Plan finite field-capability acquisition steps and stop honestly](specs/27-progressive-acquisition.md) | [S11-A01](specs/11-source-capabilities.md#s11-a01), [S27-A01](specs/27-progressive-acquisition.md#s27-a01). Required observable states: No comparable metrics; unsupported trend evidence; bounded selection |
```

Installed behavior was independently checked by the focused run below, including the actual-worker test that orders before the cap. Its literal expected admitted positions are `[2, 1, 8]`, rather than source order `[1, 2, 3]`.

