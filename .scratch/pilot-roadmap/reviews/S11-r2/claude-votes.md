# S11 round 2 blind votes

Ten fresh independent voters, two per candidate. Each saw its isolated candidate and authorized inputs; no voter received another ballot. The lead records and aggregates the votes and did not vote. Where two REAL votes disagree on severity, REVIEW.md uses the lower severity. The original proposed severities remain unchanged in candidates.md.

| Candidate | claude-1 | claude-2 | Lower REAL severity (when both REAL) |
| --- | --- | --- | --- |
| C1 | REAL / MINOR | REAL / MAJOR | MINOR |
| C2 | REAL / MINOR | REAL / MINOR | MINOR |
| C3 | REAL / MINOR | REAL / MINOR | MINOR |
| C4 | REAL / MINOR | REAL / MINOR | MINOR |
| C5 | REAL / MINOR | REAL / MINOR | MINOR |

## C1 / claude-1

Source: `vote-C1-claude-1.md`.

Vote: REAL
Severity: MINOR
Own reproduction: true

Evidence:
1. AC7 requires every ranked candidate left after failure to be omitted not_collected_run_failed; AC8/HG1 require durable checkpoint omissions. Accepted C2/C3's binding class-F instruction explicitly extends this to first post-ranking emission/save failures.
2. My independently constructed two-record corpus ranks source positions [2,1]. It uses normal approved task admission and real worker/collector/evidence persistence; no product method or stored row is patched.
3. runner.py:257 catches only EvidenceError around save; filesystem OSError reaches the worker without persisting batch.frontier. close_selection cannot recover a selection absent from the initial checkpoint.
4. keyword_fixture.py:147,158 leaves malformed capture/source timestamps' AttributeError outside the emission wrapper; the runner and worker also exclude it. The parser exception predates S11; the unsatisfied new obligation is preserving/closing the computed S11 ranked frontier.
5. Managed run review-20261130163733-74794, pinned head d35567f99e07a1f7f70777a8ec5543f133148f74; database lease explicitly granted before invocation and released after completion.
6. Probe: test_C1-v1_frontier.py; full literal log: C1-v1-pytest.log; wrapper transcript: C1-v1-repro.log, all alongside this vote. Command: required managed wrapper followed by uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=<OUT>/C1-v1-tmp <OUT>/test_C1-v1_frontier.py, with PYTHONDONTWRITEBYTECODE=1 and PYTHONPATH=src:tests.
7. Literal reproduction output (pytest's leading progress F retained):
~~~text
C1-v1 save_io {"escaped": null, "failure": {"code": "offline_input_unavailable", "phase": "collection"}, "ranked_count": 0, "run": {"checkpoint": {"index": 0}, "records_used": 0, "requests_used": 0, "status": "running"}, "selection": "not_started", "task": "failed"}
FC1-v1 captured_at {"escaped": "AttributeError: 'dict' object has no attribute 'replace'", "failure": null, "ranked_count": 0, "run": {"checkpoint": {"index": 0}, "records_used": 0, "requests_used": 0, "status": "running"}, "selection": "not_started", "task": "collecting"}
FC1-v1 source_as_of {"escaped": "AttributeError: 'dict' object has no attribute 'replace'", "failure": null, "ranked_count": 0, "run": {"checkpoint": {"index": 0}, "records_used": 0, "requests_used": 0, "status": "running"}, "selection": "not_started", "task": "collecting"}
3 failed, 1 warning in 2.84s
~~~
8. Exit 1; all three cases ran, none skipped. The warning is the expected unknown cache_dir option with the cache provider disabled. No full suite or live provider calls were run.
9. These are real inputs through the documented local corpus/payload-root path. I choose MINOR under REVIEW.md's rare-reachable-input rule: these additional instances require a runtime filesystem fault or malformed operator timestamp metadata. The original cap-triggered C2 severity does not automatically transfer to these narrower cases.
10. Own reproduction covers offline first-save and both timestamp fields with object values. Live/supplemented save failures and other scalar/container types were code-traced only, not independently executed here. The save catch is shared by both routes.

---

## C1 / claude-2

Source: `vote-C1-claude-2.md`.

Vote: REAL
Severity: MAJOR

Evidence (independent reproduction; real documented caller path):
1. Contract AC8 explicitly includes first emission and first save failures; AC7/S11-G17 requires each uncollected ranked candidate to receive `not_collected_run_failed`. Binding class-F correction in S11-r1-accepted.md:62-78 requires a durable frontier without extra requests/records.
2. Independent `C1-v2-probe.py` uses an ordinary approved offline task, two matching records ranked [2,1], and one outside-scope record. No product method is patched; the normal control records [2,1]. Storage is replaced with a file after worker construction; a separate case supplies `captured_at: []` in the pinned corpus before admission.
3. At runner.py:257 only EvidenceError enters the failed-save frontier transaction. The filesystem open in evidence.py:208 raises OSError instead; worker.py:481 catches it, but close_selection has only the initial checkpoint to close. The shared save boundary also governs live batches; live was code-traced, not independently run here.
4. At keyword_fixture.py:147 parse_time calls `.replace` on the list; its AttributeError bypasses the collector wrapper at :158 and worker boundary at :481. This old parser failure is not attributed to S11; the missing newly required durable selection is the C1 defect.
5. Both are reachable through documented corpus/payload paths, rather than invented stored rows or a custom collector. The supplied synthetic source policy does not make the input synthetic under REVIEW.md: a documented operator path can produce it. MAJOR: a covered first failure loses the saved selection and omissions; malformed source metadata additionally prevents terminal task closure.
6. Own command (explicit lead database lease granted, then released after completion):
`PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=OUT/C1-v2-tmp OUT/C1-v2-probe.py`
`OUT=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review`; exact expanded command retained in the invocation, probe and log paths above. Managed run review-20261130163808-75652 pinned d35567f99e07a1f7f70777a8ec5543f133148f74.
7. Literal reproduction output (pytest progress prefixes removed):
```text
C1_V2 {"case": "normal", "escaped": null, "failure": null, "run": {"checkpoint": {"position": 2, "selection": {"omitted": [[3, "outside_query_scope"]], "policy_digest": "886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a", "ranked": [2, 1]}}, "records_used": 2, "requests_used": 2, "status": "completed"}, "selection": {"capability": {"entry_digest": "c7703b10edb2dde2385630f5924711dfc1190e8e589b8db43af89fe2df7ec795", "registry_version": "source-capabilities-v1", "route": "offline-keyword-json"}, "omissions": [{"reason": "outside_query_scope", "source_position": 3}], "policy": {"engagement_rule": "route_primary_metric_desc", "method": "bounded-recency-engagement-v1", "recency_bucket_days": 1, "recency_rule": "published_at_desc", "trend_baseline": "none", "unknown_disposition": "after_known", "version": "pilot-selection-1"}, "ranked_count": 2, "status": "recorded"}, "task_status": "completed"}
C1_V2 {"case": "first_save_io", "escaped": null, "failure": {"code": "offline_input_unavailable", "phase": "collection"}, "run": {"checkpoint": {"index": 0}, "records_used": 0, "requests_used": 0, "status": "running"}, "selection": {"capability": {"entry_digest": "c7703b10edb2dde2385630f5924711dfc1190e8e589b8db43af89fe2df7ec795", "registry_version": "source-capabilities-v1", "route": "offline-keyword-json"}, "omissions": [], "policy": {"engagement_rule": "route_primary_metric_desc", "method": "bounded-recency-engagement-v1", "recency_bucket_days": 1, "recency_rule": "published_at_desc", "trend_baseline": "none", "unknown_disposition": "after_known", "version": "pilot-selection-1"}, "ranked_count": 0, "status": "not_started"}, "task_status": "failed"}
C1_V2 {"case": "first_emission_metadata", "escaped": "AttributeError: 'list' object has no attribute 'replace'", "failure": null, "run": {"checkpoint": {"index": 0}, "records_used": 0, "requests_used": 0, "status": "running"}, "selection": {"capability": {"entry_digest": "c7703b10edb2dde2385630f5924711dfc1190e8e589b8db43af89fe2df7ec795", "registry_version": "source-capabilities-v1", "route": "offline-keyword-json"}, "omissions": [], "policy": {"engagement_rule": "route_primary_metric_desc", "method": "bounded-recency-engagement-v1", "recency_bucket_days": 1, "recency_rule": "published_at_desc", "trend_baseline": "none", "unknown_disposition": "after_known", "version": "pilot-selection-1"}, "ranked_count": 0, "status": "not_started"}, "task_status": "collecting"}
2 failed, 1 passed, 1 warning in 3.30s
```
8. Exit 1 is the two contract assertion failures; no skipped tests. The warning is `PytestConfigWarning: Unknown config option: cache_dir` from disabling the cache provider while the wrapper supplies cache_dir. Full stdout: C1-v2-stdout.log; wrapper log: C1-v2-pytest.log. No full suite or shared check rerun.

---

## C2 / claude-1

Source: `vote-C2-claude-1.md`.

Vote: **REAL**
Severity: **MINOR**

Evidence (independent reproduction at `d35567f99e07a1f7f70777a8ec5543f133148f74`):
- AC2's table and final bullet require every compared key and limit + 1 input; accepted C15 additionally requires independent literal expectations and near-miss controls. The correction only adds the X/monitoring/snapshot boundaries; the listed profile/reference comparisons remain absent.
- `tests/test_source_capability_receipts.py:365-390` preserves 0444 fixture modes with `copytree`, then overwrites a copied file. Both installed boundary functions fail before calling the loader. Independently setting each of six unverified registry limits to zero still lets its unchanged receipt pass.
- AC11 requires separate namespaces in all three reads; S11-HG9 excludes nonretaining routes only. `tests/test_source_namespaces.py:97-101` excludes retaining `tiktok:public`. Both the original graph input and an independently removed-profile input pass the same graph assertion.
- Pure command: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/C2-v1-probe.py` (exit 0; catches the two reproduced PermissionErrors).
- Graph command used the authorized `dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=OUT/C2-v1-graph-tmp OUT/C2-v1-graph.py` after an explicit lease grant. Exit 0; no skipped tests; expected cache_dir warning. Managed output retained in `C2-v1-graph.log`; pure output in `C2-v1-probe.log` (OUT is this directory).

Literal reproduction output:
```text
snapshot size=16777216: PermissionError; installed snapshot_digest_mismatch assertion was not reached
snapshot size=16777217: PermissionError; installed snapshot_too_large assertion was not reached
brightdata-tiktok registry max_profiles=0: installed receipt PASSED
brightdata-tiktok registry max_http_requests=0: installed receipt PASSED
tiktok-oembed registry max_references=0: installed receipt PASSED
tiktok-oembed registry max_http_attempts=0: installed receipt PASSED
tiktok-web registry max_references=0: installed receipt PASSED
brightdata-tiktok-keyword registry max_response_bytes=0: installed receipt PASSED
graph control: unchanged input and installed assertion PASSED
.graph near-miss: tiktok:public batch removed; installed assertion PASSED
2 passed, 1 warning in 2.54s
```
The fixture permission failures use the real managed source; the limit and graph mutations are synthetic evidence controls. No incorrect production registry or graph result is asserted; retain the accepted evidence-gap severity MINOR. No full suite or shared check was rerun.

---

## C2 / claude-2

Source: `vote-C2-claude-2.md`.

# C2 — REAL, MINOR

Evidence (independent reproduction; no production registry or graph error claimed):
1. AC2 expressly lists the compared keys and requires limit-plus-one inputs; accepted C15 further requires literal expectations and near-miss controls. Those evidence obligations remain incomplete at d35567f.
2. `tests/test_source_capability_receipts.py:365-390` preserves the read-only curated fixture's permissions, then writes its copied observations file before entering the product-error assertion. Both actual installed parameterizations fail there.
3. `tests/test_source_capability_receipts.py:192-206,147-170,226-259` omits the comparisons demonstrated below. Each control independently changes one registry limit to zero; the unchanged real receipt still passes. The checked paid-request limit correctly fails, confirming the probe can detect an asserted limit.
4. `tests/test_source_namespaces.py:97-101` restricts its graph assertion to the two keyword namespaces despite the retaining profile member at :46-49. AC11/HG9's retaining-route rule and C15's added `tiktok:public` obligation support this sub-instance; inspected only, no own database reproduction.
5. Pure probes: `C2-v2-pure.py` and `C2-v2-limits.py`, run with `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python <probe>`; both exit 0 and capture the product-test failures explicitly. Literal output from their sibling `.log` files:
```text
PROFILE baseline receipt: PASS
PROFILE registry max_profiles=0: unchanged receipt PASS
PROFILE registry max_http_requests=0: unchanged receipt PASS
SNAPSHOT size=16777216: PermissionError errno=13 at observations.json, before load_snapshot
SNAPSHOT size=16777217: PermissionError errno=13 at observations.json, before load_snapshot
LIMIT brightdata-tiktok max_paid_requests=0: receipt FAIL (detected)
LIMIT tiktok-oembed max_references=0: receipt PASS (undetected)
LIMIT tiktok-oembed max_http_attempts=0: receipt PASS (undetected)
LIMIT tiktok-web max_references=0: receipt PASS (undetected)
LIMIT brightdata-tiktok-keyword max_response_bytes=0: receipt PASS (undetected)
```
6. Read-only fixture input is real; changed-limit controls are synthetic. MINOR matches accepted C15's evidence-gap severity. No source writes, database commands, full-suite rerun or provider calls. Optional graph reproduction was not run: its requested database lease was withdrawn before any grant or wrapper invocation. `C2-v2-graph.py` remains an unexecuted prepared probe. The staged check exits 1 before Python/node; the supplied suite log reports 5502 passed.

---

## C3 / claude-1

Source: `vote-C3-claude-1.md`.

Vote: **REAL**
Severity: **MINOR**

Evidence:
- R33 requires tampered `ingestion_runs.checkpoint.selection` to read `unreadable` and resume with `invalid_discovery_checkpoint`; it contains no offline-only restriction. AC7/AC9 explicitly include the live route.
- At review HEAD `d35567f99e07a1f7f70777a8ec5543f133148f74`, `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:98-106` validates the checkpoint object, phase and step but never its selection. Lines 211/236 replace it on terminal completion. The offline collector instead compares the saved selection before proceeding.
- Independent real-PostgreSQL/public-worker probe `test_C3-v1_resume.py` starts a live task with a pinned policy, obtains a real pending run through simulated HTTP, SQL-tampers selection, then resumes with a simulated canceled response. Both a boolean (explicit R33 catalog value) and a wrong policy digest reproduce the omission. SQL tampering is synthetic, so severity is capped at MINOR.
- This is new live-path R33 evidence; the binding round-1 corrections address persistence on failure and supplementation, not validation of selection before live resume.
- Command (after explicit database lease grant): `PYTHONDONTWRITEBYTECODE=1 PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/C3-v1-tmp /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/test_C3-v1_resume.py`
- Exit 1: both contract assertions fail; no setup failures or skipped checks. The sole warning is the expected unknown `cache_dir` option with the cache provider disabled. Lease released; source status remains clean. Full own output: `C3-v1-stdout.log`; wrapper receipt: `C3-v1-repro.log`.

Literal reproduction output:
```text
C3-v1 {"after_selection_status": "recorded", "before": {"status": "unreadable"}, "checkpoint": {"phase": "completed", "selection": {"omitted": [], "policy_digest": "886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a", "ranked": []}}, "failure": {"code": "provider_snapshot_canceled", "phase": "collection"}, "http_methods": ["POST", "GET"], "tamper": true}
FC3-v1 {"after_selection_status": "recorded", "before": {"status": "unreadable"}, "checkpoint": {"phase": "completed", "selection": {"omitted": [], "policy_digest": "886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a", "ranked": []}}, "failure": {"code": "provider_snapshot_canceled", "phase": "collection"}, "http_methods": ["POST", "GET"], "tamper": {"omitted": [], "policy_digest": "bad", "ranked": []}}
E       AssertionError: assert 'provider_snapshot_canceled' == 'invalid_discovery_checkpoint'
2 failed, 1 warning in 2.99s
```

---

## C3 / claude-2

Source: `vote-C3-claude-2.md`.

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract R33 expressly requires unreadable checkpoint selection to read as `unreadable` and resume to end with `invalid_discovery_checkpoint`; it does not exempt the live route. AC7 and constraint S11-Q8 apply the policy to that route.
- At pinned review HEAD `d35567f99e07a1f7f70777a8ec5543f133148f74`, `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:98-106` validates the checkpoint container, phase and step, but never its saved selection. Its shared terminal path (`:211`, `:236`) replaces that selection.
- Independently constructed `test_C3-v2_live_resume.py` admits and dispatches a genuine live task with simulated HTTP, tampers only its persisted selection using PostgreSQL, advances the injected clock, then resumes through `OfflineTaskWorker.run_one`. Both `true` and a wrong digest reproduce the reported behavior.
- The legitimate first POST yields a waiting progress checkpoint; the public task read after SQL tamper is `unreadable`. Resume performs a GET and reports `provider_snapshot_failed`, then the read becomes `recorded` because the corrupt value was overwritten.
- This is new live-path evidence for R33, separate from the fixed round-1 failure-frontier issues. The selection feature and its resume obligation are introduced by S11; baseline has no saved selection contract.
- Synthetic SQL tamper caps severity at MINOR under REVIEW.md. No ordinary producer of these corrupt values is demonstrated. Shared start/progress/download validation omission is code-traced; my runtime reproduction covers progress only.
- After the lead's explicit lease grant, ran the required managed wrapper; exit 1, two contract assertions failed, no setup errors. Expected `cache_dir` warning arose with cacheprovider disabled. No full-suite rerun; source status remains clean; lease released.

Command:
`PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/C3-v2-tmp /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/test_C3-v2_live_resume.py`
Literal output (full retained output: `C3-v2-full.log`; wrapper output: `C3-v2-run.log`):
```text
C3-v2 {"after_status": "recorded", "before": {"status": "unreadable"}, "failure": {"code": "provider_snapshot_failed", "phase": "collection"}, "methods": ["POST", "GET"], "saved": {"phase": "completed", "selection": {"omitted": [], "policy_digest": "886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a", "ranked": []}}, "tamper": true}
FC3-v2 {"after_status": "recorded", "before": {"status": "unreadable"}, "failure": {"code": "provider_snapshot_failed", "phase": "collection"}, "methods": ["POST", "GET"], "saved": {"phase": "completed", "selection": {"omitted": [], "policy_digest": "886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a", "ranked": []}}, "tamper": {"omitted": [], "policy_digest": "bad", "ranked": []}}
E       AssertionError: assert 'provider_snapshot_failed' == 'invalid_discovery_checkpoint'
2 failed, 1 warning in 2.73s
```

---

## C4 / claude-1

Source: `vote-C4-claude-1.md`.

# C4 — REAL, MINOR

Voter: claude-1. own_repro: true.

Evidence:
- Review head verified as `d35567f99e07a1f7f70777a8ec5543f133148f74`; source remained read-only.
- AC13 requires `docs/tasks.md` to describe installed selection behavior; R99 explicitly makes engagement above `10**18` unknown.
- `docs/tasks.md:225` instead defines known engagement as any non-negative integer; `:230` promises present inputs are recorded. Neither qualifies the accepted range.
- `src/smi_ingestion/adapters/selection.py:60-65` caps engagement at `10**18`; `:92` ranks larger inputs as unknown, and `:108-113` records null engagement and an explicit unknown.
- The independent probe uses `KeywordFixtureCollector.collect` with two matched records sharing a valid timestamp; position 1 has the tested engagement and position 2 has engagement 1.
- Both inputs satisfy the documented known-candidate rule; the documented metric tie-break predicts `[1, 2]`. The above-bound case actually produces `[2, 1]` and drops present engagement.
- Real tracked documentation is affected; numerical records are synthetic. MINOR is appropriate for documentation drift and the synthetic cap.
- New evidence after C17: the accepted writer bound works; the task guide retained its former unbounded promises. This does not reopen the corrected writer/reader round trip.
- Correction diff confirms the bound was introduced while the two affected sentences were retained; the bounded-selection section is new since the ticket baseline.
- Reproduction command: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/C4-v1-probe.py`.
- Literal corrected-run output (exit 0; `C4-v1-probe.log`):
```text
{"recorded_engagement": {"metric": "synthetic.views.v1", "value": 1000000000000000000}, "source_order": [1, 2], "unknowns": [], "views": 1000000000000000000}
{"recorded_engagement": null, "source_order": [2, 1], "unknowns": ["engagement"], "views": 1000000000000000001}
public collector probe passed; synthetic numerical inputs; no database or provider I/O
```
- First attempt failed with `AttributeError: 'CollectedBatch' object has no attribute 'observations'`; retained in `C4-v1-probe-attempt1.log`. Corrected to the declared `items` / `next_checkpoint` fields.
- No database, managed wrapper, full-suite rerun or live provider call. Supplied full-suite log reports 5502 passed; supplied shared-check record exits 1 at the expected protected-change guard.

---

## C4 / claude-2

Source: `vote-C4-claude-2.md`.

Vote: REAL
Severity: MINOR

Evidence:
- At pinned head `d35567f99e07a1f7f70777a8ec5543f133148f74`, `docs/tasks.md:225` defines known engagement as a non-negative integer without an upper bound; `:230` promises that a present input is recorded.
- Contract AC13 requires this guide to state installed selection behavior. R99 explicitly makes engagement above `10**18` unknown. The accepted C17 correction permits this bound; its round-trip repair is not challenged.
- `src/smi_ingestion/adapters/selection.py:60-65,92,108-113` implements the bound. My independent probe gives a newer matched candidate a valid time and varies its present engagement; the older candidate remains known. The newer candidate moves behind it and loses recorded engagement only above the bound.
- Real product prose is stale; numerical inputs are synthetic, so MINOR. Both affected guide statements are identified. The correction diff adds the bound without amending either statement; baseline grep finds neither statement (expected no-match exit 1), so this is not pre-existing.
- Own probe: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/C4-v2-probe.py` (exit 0). Literal output:
```text
module: /Users/makinarocks/smi-h2/sources/review/c413dd54f87a44a9878b181ae1e17dbd/tree/src/smi_ingestion/adapters/selection.py
{"order": [0, 1], "present_value": 0, "recorded_engagement": {"metric": "synthetic.views.v1", "value": 0}, "unknowns": []}
{"order": [0, 1], "present_value": 1000000000000000000, "recorded_engagement": {"metric": "synthetic.views.v1", "value": 1000000000000000000}, "unknowns": []}
{"order": [1, 0], "present_value": 1000000000000000001, "recorded_engagement": null, "unknowns": ["engagement"]}
docs/tasks.md:225: 1. Known candidates: a `matched` record with a valid publication time and a non-negative integer value of the route's main engagement metric (`synthetic.views.v1` for `offline-keyword-json`, `brightdata.tiktok.play_count.v1` for `brightdata-tiktok-keyword`). They are sorted by the recency bucket `floor(published_at epoch seconds / (recency_bucket_days × 86400))`, newest first, then by the metric value, highest first, then by source position.
docs/tasks.md:230: Each emitted ranked observation has `selection_policy` (`version`, `method`, `policy_digest`), `selection_rank` and `rank_inputs` in its discovery coverage. `rank_inputs` holds `published_at`, `recency_bucket`, `engagement` (`metric`, `value`), `trend` and `unknowns`; an input that is present is recorded, also for an unassessable record. The policy digest is the SHA-256 of the canonical JSON of the seven-key policy. The run checkpoint keeps only source positions and omission codes: `ranked` and `omitted`.
```
- No database, managed-wrapper, live-provider or full-suite command was run. No runtime probe failed. Existing full-suite log reports 5502 passed; supplied fix check record stops at the expected guard (Python/Node not run).

---

## C5 / claude-1

Source: `vote-C5-claude-1.md`.

Vote: REAL
Severity: MINOR

Evidence:
- `implementation-roadmap/traceability.md:40` and `implementation-roadmap/traceability.json:601,605` misdescribe the installed foundation and contract as source-order only, with versioned prioritization future.
- S11 scope and contract AC7 install bounded versioned recency/engagement ordering; constraints S11-Q2 retain source order only without a policy. Catalog C4.4 requires updating active absence/future claims.
- The trace's planning-reference disclaimer does not make its explicitly labeled “Installed foundation” historical. S11's Current evidence section directs readers to these installed foundations. Broader S27/trend remains future, but bounded prioritization is installed.
- Own probe uses the actual `KeywordFixtureCollector.collect` with an independently constructed three-record finite sample: a newer-day record and same-day engagement comparison. No database or live provider is used.
- Command: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/C5-v1-probe.py`
- Literal successful output (`C5-v1-probe.log`):
```text
foundation: Future beyond installed fixture/source-order selection
contract: D1/T1: future versioned prioritization with exact inputs and gaps; installed source-order narrower
no-policy positions: [1, 2, 3] priorities: ['source_response_order', 'source_response_order', 'source_response_order']
with-policy positions: [3, 2, 1] priorities: ['selection_policy', 'selection_policy', 'selection_policy']
checkpoint ranks: [3, 2, 1]
```
- The input under review is real tracked prose. The illustrative collector response is simulated source I/O, rather than stored-data tampering. Severity is doc drift, MINOR.
- `git diff 8ca1200f9ac2098316669ce05de2df552e58cfb8 -- implementation-roadmap/traceability.md implementation-roadmap/traceability.json` has no output: the strings predate S11, but S11 newly makes their installed-behavior claim stale. These are separate instances from prior C8/C9 corrections.
- Initial probe failed with `AttributeError: 'CollectedBatch' object has no attribute 'checkpoint'`; retained in `C5-v1-probe-initial-failure.log`. Correcting the probe to the documented `next_checkpoint` and `items` fields yielded the successful output above.
- No full-suite rerun: supplied record has guard exit 1 with Python/node stages not run; supplied full-suite log reports `5502 passed in 3200.88s (0:53:20)`. No database checks were necessary.

---

## C5 / claude-2

Source: `vote-C5-claude-2.md`.

Vote: REAL
Severity: MINOR

Evidence (own_repro=true):
- `implementation-roadmap/traceability.md:40` (foundation and contract cells) and `implementation-roadmap/traceability.json:601,605` explicitly describe the installed foundation as source-order and versioned prioritization as future.
- S11 contract AC7 installs bounded, versioned recency/engagement ordering. Root AGENTS.md requires installed behavior and future design to remain distinct; catalog C4.4 requires checking active absence/future claims when behavior is installed.
- The trace's planning-reference disclaimer does not qualify these explicit installed-foundation claims as historical. Broader selection and supported trend can remain future while bounded recency/engagement is described as installed.
- New instances beyond the four R1-C8 sentences and R1-C9 roadmap sentence. Baseline descriptions match, but the baseline collector lacked policy ordering; S11 makes this text stale. Exact-string tracked search found only the three cited lines (four description cells), with no copy under `implementation-roadmap/source`.
- Independent probe directly runs `KeywordFixtureCollector.collect` on a valid three-record operator corpus, with and without a configured policy. The documentation input is real tracked text; the corpus uses a documented fixture route. No database or live provider is involved.
- Command: `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/C5-v2-probe.py`
- Literal output (exit 0; also retained in `C5-v2-probe.log`):
```text
head=d35567f99e07a1f7f70777a8ec5543f133148f74
foundation=Future beyond installed fixture/source-order selection
contract=D1/T1: future versioned prioritization with exact inputs and gaps; installed source-order narrower
without_policy: positions=[1, 2, 3]; priority=source_response_order
with_policy: positions=[3, 2, 1]; priority=selection_policy
trend=unknown_no_supported_baseline
baseline_same_descriptions=True
```
- No failed probes. Full-suite rerun and database checks were intentionally omitted under the voter instructions; supplied check-record exit 1 is the decided expected protected-change guard stop. Source status remains clean.

## Final vote records

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
