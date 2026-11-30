# L1 spec-intent findings

Pinned HEAD: `d35567f99e07a1f7f70777a8ec5543f133148f74`. Correction range inspected first: `5781c1e..9aef968`; then full product range `8ca1200..9aef968`. Spec objective, all 13 ACs and rows R1–R99, constraints, decided items, neutral summaries, check record, staged full-suite result, REVIEW/catalog and verify-r1 were consulted. No FIXED round-1 item is re-reported. The verifier's PARTIAL C2/C15 are already retained by the lead and are not duplicated here.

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

## Other probes and launch accounting

- Read the correction diff, then the complete changed product file list and relevant full-range changes; traced the new policy/pin/status/readiness paths, all three admission paths, legacy history/schedule handling, selection ranking, rank-input projection and terminal omission closure against the contract. No additional reproduced candidate.
- Inspected stored selection validation, rank-input member decoding and both collectors; the live-only resume variation above supplied the new uncovered input kind.
- One earlier pure-test launch attempted `PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=<OUT>/uv-cache uv run --locked pytest -q -p no:cacheprovider --basetemp=<OUT>/l1-pure-tmp tests/test_selection_policy.py tests/test_source_capabilities.py`. It did **not run tests** (exit 2):

```text
Using CPython 3.13.9 interpreter at: /opt/miniconda3/bin/python3
Creating virtual environment at: .venv
error: failed to create directory `/Users/makinarocks/smi-h2/sources/review/c413dd54f87a44a9878b181ae1e17dbd/tree/.venv`: Permission denied (os error 13)
```

  The read-only source rejected the directory creation; the successful managed command above supplied the managed environment and ran the intended pure tests too.
- No full suite or shared check rerun; staged check record exits at the 9 expected guard diagnostics, and the staged full suite ends `5502 passed in 3200.88s (0:53:20)`. No skipped test in the executed focused command. No source edits or source caches; final `git status --porcelain --untracked-files=no` was empty.
