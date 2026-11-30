# S11 round 1 correction verification

Pinned source HEAD: `d35567f99e07a1f7f70777a8ec5543f133148f74`. The activation cwd and detached branch match `plan-gate.md`. `git diff 9aef9686682afda38700a441732192923b3f4005 HEAD -- src tests tools docs pyproject.toml implementation-roadmap` is empty. No source file was written; final `git status --porcelain --untracked-files=no` was empty.

Outcome: **14 FIXED / 0 NOT FIXED / 2 PARTIAL**. C2 remains MAJOR and C15 remains MINOR, their original severities. C12 is the decided known issue and C13 was rejected; neither is counted. This report does not hunt or vote on new candidates.

## Checks and evidence

OUT is `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review`.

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

## Per-finding verification

### C1 — FIXED (original MAJOR)

`src/smi_tasks/store.py:222-238` rejects a non-object recorded authority first. Its post-S11 comparison uses the full `discovery_configuration` object rather than projecting keys from the recorded authority; therefore policy addition, removal and changes all differ. Only the branch without `capability` removes selection policy and compares against the baseline capability digest. Focused tests passed: `test_r79_a_policy_added_after_post_s11_activation_is_a_changed_route_configuration`, `test_r79_a_removed_policy_after_activation_is_a_changed_route_configuration`, R79 dispatch, R78 legacy source-order dispatch and R80 legacy material-change refusal. No worker authority or activation shape change was required.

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

### C3 — FIXED (original MINOR)

`src/smi_tasks/worker.py:481-487` closes selection on the fenced `execution.transaction` before `_finish` for the worker's common `EvidenceError`/`OSError`/`ValueError`/`KeyError`/`TypeError` failure path. This covers `input_changed`, unavailable/missing manifest, unsupported route and later-phase EvidenceErrors after an already saved partial selection; no omission derivation moved into reads. The input-changed-after-interruption regression passed with saved position 1, remaining `[1,8,3,4,7]`, and checkpoint/read agreement. Code inspection checked the early returns: history skip is successful, provider/cost unavailability is waiting, and reported collection failure is closed in its earlier common branch. The first-save frontier loss above is the remaining C2 collector/runner-layer defect, rather than an absent C3 worker closure.

### C4 — FIXED (original MAJOR)

`src/smi_tasks/supplementation/__init__.py:23-31,154-157,202-204` carries primary `selection`, `phase` and `position` at top level when entering select phase and when returning a dispatched profile batch. All eight stopped returns retain their existing checkpoint, so those keys survive. Unpinned checkpoints carry no added keys. The successful profile and outside-window stopped regressions both passed: recorded/one rank/no omissions and recorded/zero ranks/outside omission respectively. The primary frontier is retained by `dataclasses.replace` for a first-save failure. No selection reader changes or extra request were introduced.

### C5 — FIXED (original MINOR)

`src/smi_ingestion/adapters/selection.py:74-82,92,108` treats UTC conversion overflow as an absent publication input in both ordering and recorded inputs. Both collectors use these shared helpers. Both extreme-offset pure cases, offline terminal-and-repeat execution and live one-request terminal execution passed. The recorded engagement remains present; publication and bucket are null and `unknowns` names publication. `parse_time`, scope matching and runner exception vocabulary remain unchanged.

### C6 — FIXED (original MINOR; binding product decision)

`src/smi_tasks/store.py:453-461` returns `{'status':'not_applicable'}` for fixture-json before testing capability/policy/checkpoint, independent of lifecycle, legacy/new serialization and admission origin. Thus every caller of the common task read receives it, including running tasks. Both new/legacy-schema task tests passed for queued and completed states, asserting unchanged scopes with no pin/policy. The pre-S11 discovery source-order test passed and retains `legacy_unrecorded`. Docs/tasks, source-integrations, data-model and task AGENTS list the amended status set. No second API/client status enum requiring amendment was found in tracked source.

### C7 — FIXED (original MINOR)

`src/smi_tasks/AGENTS.md:36` and the `_selection` docstring at `src/smi_tasks/store.py:450-455` now say the read takes every omission reason from the run checkpoint and names worker closure. The focused no-read-time-derivation-text test and instruction-pair checks passed. Both forbidden old phrases are absent from src. The sibling CLAUDE.md remains a relative symlink.

### C8 — FIXED (original MINOR)

Both proposal sentences (`src/smi_review/proposal_views.py:30,65-67`), `docs/tasks.md:180` and `docs/user-guide.md:599` condition source order on no policy and state bounded recency/engagement ordering for a pinned policy. Rendered proposal tests passed for both policy states. The form names selection_policy priority; the tasks documentation names it explicitly. The proposal module imports no adapter internals.

### C9 — FIXED (original MINOR)

`docs/tasks.md:564` adds the capability pin and configured selection policy for activations after S11; `:568` accurately names added/removed/changed policy refusals and non-object authority. `docs/roadmap.md:58` describes recency and engagement ordering within one sample as installed and broader/trend selection as future. The authority-list and roadmap regression passed; C1 makes the operational refusal claim true.

### C10 — FIXED (original MINOR)

`docs/development.md:341-344` now has the optional sources row with exact registry version and mismatch/unknown-key codes, selection in offline, and offline.selection with all seven required/no-default keys, closed values, days 1–366 and invalid_selection_policy. The focused reference-table test passed, alongside documented configuration loading/readiness tests.

### C11 — FIXED (original MINOR)

`docs/data-model.md:1513` limits tolerant reads to scope, checkpoint and rank-inputs and explicitly states the default-decoder/S11-HG3 limit for discovery_history.retrieval_context and older evidence read (more than 4,300 digits can raise). The docs regression passed. No code fix to the decided older loaders was introduced.

### C14 — FIXED (original MINOR; binding product decision)

Authorized contract R24 distinguishes `PilotConfig.from_document` validator rejection (`invalid_selection_policy`) from unreadable TOML (`configuration_unreadable`). The eight validator-path bucket inputs, including 4,301-digit integer, and the TOML-file regression passed. No parser error vocabulary was changed.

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

### C16 — FIXED (original MINOR)

`src/smi_ingestion/adapters/selection.py:85-87` uses exact datetime/timedelta floor division, without float conversion. All four edge buckets and across-epoch rank reversal passed, plus unchanged R14 day widths 1/30/366. Known-candidate keys and recorded rank inputs use the same bucket rule; C5 rejects nonrepresentable UTC before this path.

### C17 — FIXED (original MINOR)

The allowed correction choice was to bound writer engagement: `selection.count` accepts exactly integers 0..10**18 and `rank_inputs` names a rejected engagement in `unknowns`. The read uses that same function and accepts signed buckets, so every actual collector-written bucket (year 1 through year 9999, any allowed day width) fits the read range. All three persisted round-trip cases passed, including negative bucket and rejected 10**18+1/10**19 engagement. R34 member-tamper regressions also passed, preserving valid siblings and nulling malformed members. No read-side mismatch remains for values this collector can write.

### C18 — FIXED (original MINOR)

The non-object guard at `src/smi_tasks/store.py:222-223` precedes the legacy branch and any key membership operation. All five required scalar/list cases passed as refused occurrences, no task or HTTP request. The guard applies equally to null, empty lists and nested arrays by type; genuine dict authorities use the C1/legacy comparison. The worker rebuild was left unchanged as required.
