# S14 round 2 — independent round-1 verification

Source: pinned `2b5c6a1b198c074fa4d2113ffdb5cf176073010b`. Source remained clean/read-only. I read the authorized staged spec, contract (AC1–AC15/E01–E73), constraints, decided points, summaries and check records; the two requested diff ranges; applicable owner/client/API instructions; and the harness review/edge-case rules. I did not read another reviewer's report or vote. No live provider, full-suite rerun or `tools/check.py` run.

The original reproductions are corrected. Class-wide verification leaves three candidates: saved tool identity can be hidden by the synthetic-choice preflight; damaged times still fail journey reads; and the new `intact` predicate does not generally agree with admission validation. The second and third candidates require SQL tampering and are MINOR at most. Original accepted severities are retained separately below; I have not relabeled an accepted finding retroactively.

## Finding-by-finding disposition

| Finding | Original accepted severity | Class-wide disposition | Evidence at current HEAD |
|---|---|---|---|
| C1 | MAJOR | FIXED | `src/smi_campaigns/store.py:446–459` takes the workspace/request advisory lock before checking another campaign's held request, then compares the saved body/actor on the same campaign. `tools/__init__.py:254–279` passes `unique_in_workspace=True` and maps the concurrent refusal. The real-owner barrier test passed. Sequential E68/E69 and replay/admission tests also passed. `docs/campaigns.md:198` documents the lock and preserves other callers' campaign-scoped identities. |
| C2 | MAJOR | FIXED | `catalogs.mjs:3183–3229` has the real string scope version as DATA and labelled account/caption value schemas. `createDisplay` at 2784–2814 handles scalar, object and wrong-type values. All account fields and every extraction value/code family (`extraction.py:41–89`) are represented. Both real-owner display tests and the EN/KO client cases passed; catalog checker passed. `docs/local-review.md:646` states the resulting behavior. |
| C3 | MAJOR | FIXED | `research.mjs:202–261` opens each list cursor with `freshness.open`, closes the prior page and disposes on close. All other A1 views use `openRead` (339, 410, 441); the inspector uses freshness at `workspace.mjs:510–544`. Shared generation fencing is at `freshness.mjs:66–74,128–135`. The focus/timer test checks first page, next page, disposal, and no subsequent requests. Client tests passed. |
| C4 | MINOR | PARTIAL | Both owner methods now compare the saved request first (`store.py:431–435,483–487`), before digest/approval checks. Existing owner/HTTP/tool digest-and-approval-ID cases pass. The tool's synthetic-target preflight remains ahead of that owner comparison: candidate V-C4 below. |
| C5 | BLOCKER (validator MAJOR) | FIXED | The decided rule is implemented by PURPOSE (`catalogs.mjs:3191–3194`) and the `template` branch (2792–2798). The list, proposal and pending journey scope all use PURPOSE. EN/KO tests cover all four exact owner templates and near misses (case, spaces, suffix, unknown gap, human text); real owner output also passed. Stored purpose/digest and owner template are unchanged. |
| C6 | MINOR | FIXED | `docs/user-guide.md:679–687` directs exact review to the proposal, gives approval-only step 5, submission/task step 6 and separate API `approve`, `submit`, `find_journey`. New doc test passed, together with the code-list/reason doc tests. No stale "queues immediately" / "approval and submission owners" instruction remains. |
| C7 | MINOR | PARTIAL | Oversized JSON in AR3 is fixed: `AssistantEnrichment.context:85–89` uses the same `stored_loads` as `_row:164–167`. Positive/negative oversized-body tests passed. The wider class-D no-error obligation still fails on stored proposal/journey times, candidate V-D. |
| C8 | MINOR | PARTIAL (original AR1 case FIXED) | AR1 cursor now compares stored time in SQL (`proposals.py:286–302`); year 10000 and both infinities pass. AR1/AR2 output timestamps use `readable_time`. The shared class-D correction still has the AR3/AR4/AR5 raw-time siblings in V-D. This distinction is material: no remaining failure was found in the AR1 cursor itself. |
| C9 | MINOR | FIXED | `_route_version` at `proposals.py:149–151` exactly matches `OfflineRoute.validate` at `contracts.py:68–70`: nonblank string, <=100 chars. Space, Hangul, leading space and 100-char real operator versions remain approvable/submittable; tests passed. It no longer uses the S13 identifier grammar for this field. |
| C10 | MINOR | PARTIAL (original pending-number case FIXED) | Journey bodies use DAMAGED decoding; `_pending` at `research_reads.py:182–206` rejects damaged scalar/list members. The test checks both signs at purpose/intent/window/subject/query fields, no digit-string exposure, plus intact control. It passed. Class-D read-time siblings remain in V-D. |
| C11 | MAJOR | PARTIAL | The explicitly named discovery and hard-limit repairs work: `_discovery` invokes the owner's validator (`proposals.py:154–168`), `_limit` matches all four OfflineRoute bounds (144–146), and the focused invalid/missing/deep discovery, limits and version rows pass. The broader admission-equivalence claim remains incomplete for other executable fields and extra limit keys: V-P. Residual evidence is synthetic SQL tampering, so its candidate severity is MINOR rather than the original MAJOR. |

## Candidate V-C4 — synthetic-choice preflight hides a saved tool request conflict

**Severity: MINOR. Original accepted C4 severity: MINOR. Status: PARTIAL.**

Binding: AC5/AC11/S14-G5 require changed inputs under a saved request to conflict; the C4 correction explicitly includes tool `enrichment.submit`. G4/E64 still require a new tool request for a synthetic journey to be refused. This candidate concerns an already saved request identity, not a new request.

At `src/smi_review/tools/__init__.py:294–297`, `_synthetic` runs before `submit_approved`. `_synthetic` at 235–239 raises `synthetic_evidence_excluded`, so the corrected saved-task comparison at `src/smi_tasks/store.py:483–487` is never reached.

Reproduction: `verify_r1_probe.py::test_saved_tool_request_changed_to_real_synthetic_journey`. Save a non-synthetic gap proposal through the actual tool, approve through AC2, and successfully tool-submit request R. Save a second actual journey with `include_synthetic=true` through AC1 and approve it through AC2. Send R again with the second proposal/digest/approval. No SQL tampering or invented owner row is used; the simulated evidence is synthetic, and the saved synthetic choice is a supported production input.

Literal output (`verify-r1-tool.log`, full `verify-r1-tool-stdout.log`):

```text
VERIFY_CHANGED_SYNTHETIC {"changed_error": {"code": "refused", "reason": "synthetic_evidence_excluded"}, "first": "accepted", "unchanged": true}
E       AssertionError: assert ('refused', '...nce_excluded') == ('conflict', ...est_conflict')
1 failed, 25 deselected, 1 warning in 1.75s
```

Expected: `conflict` / `task_request_conflict`, unchanged snapshot. Actual also creates no row, so the residual is error/recovery-contract order, not duplicate admission.

All instances: this early `_synthetic` gate occurs in `_submit` and `_proposal`; only `_submit` is a request-bearing command and affected by saved-request ordering. `_proposal` is a read and has no request identity. The other request-bearing tools delegate to durable owner identities: `_search`, `_recommend`, `_propose`. Owner/HTTP approval/submission saved comparisons and their changed digest/approval-ID instances are fixed and tested. The tool package is new in S14; this adapter behavior is not present at base `7cc96c9`.

## Candidate V-D — raw stored times still make S14 journey reads unavailable

**Severity: MINOR. Original accepted C7/C8/C10 severities: all MINOR. Status: class-D PARTIAL; all originally named number/cursor reproductions FIXED.**

Binding: accepted class-D instruction says no S14 AR1-with-cursor/AR3/AR4 read raises for a stored value. Contract AC3, unreadable definition and `docs/local-review.md:611` state tolerant reads. The instruction expressly names the pre-existing `read_proposal` / `_row` time siblings as outside the correction *unless the same reads reach them*. These probes reach them through the actual S14 AR3/AR4 routes; I retain baseline attribution for the lead/voters rather than discarding the evidence.

`AssistantEnrichment.context` now uses `SELECT *` (`assistant/__init__.py:87`) and `_row` also uses `SELECT *` (166); neither protects the TIMESTAMPTZ column from psycopg decoding. `_journey` then formats the unprotected time (212). For linked proposals, `_journey` calls `tasks.read_proposal` (207); that method still reads proposal `created_at` through `SELECT *` (`store.py:366`) and formats it (375). Its approval timestamp is protected (370–372), so the remaining proposal timestamp is a separate instance.

Reproduction: `verify_r1_probe.py::test_read_stored_times[proposal]` and `[journey]`. Create answer/journey/proposal through public owners/AC1, SQL-tamper only the selected table's `created_at` to each of `10000-01-01 00:00:00+00`, `infinity`, `-infinity`, then read AR2/AR3/AR4/AR5. Snapshots before/after reads are equal. **These are synthetic damaged-storage inputs; neither producer emits them.**

Literal output excerpt (`verify-r1-probe-stdout.log`; exact IDs retained):

```text
VERIFY_TIME {"error": null, "owner": "proposal", "path": "/proposals/618ba350-b679-4f48-88a4-ab9c990e061c", "status": 200, "time": "10000-01-01 00:00:00+00"}
VERIFY_TIME {"error": {"code": "unavailable", "next_action": "retry-read", "phase": "request", "reason": null, "retry_kind": "same-read"}, "owner": "proposal", "path": "/answers/3b13af14-2519-4cbc-8ca7-fbdf8d3b650d/enrichments?synthetic=true", "status": 503, "time": "10000-01-01 00:00:00+00"}
VERIFY_TIME {"error": {"code": "unavailable", "next_action": "retry-read", "phase": "request", "reason": null, "retry_kind": "same-read"}, "owner": "journey", "path": "/assistant-enrichments/b3ea8ca7-f4cc-4177-9011-d2114b21c747", "status": 503, "time": "infinity"}
2 failed, 10 passed, 6 warnings in 9.97s
```

All observed instances: both tables × all three time values give AR3=503, AR4=503, AR5=503, while AR2=200. AR5 is also affected because `ResearchReads.evidence` reopens `enrichment.read` (`research_reads.py:321`). AR1's own cursor and AR2's `proposal_view` use protected timestamps and pass. For an unlinked pending journey only the journey-column instance applies; for a linked journey both columns apply. Approval timestamps have the repaired safe query.

Baseline: both unsafe raw-time siblings existed at `7cc96c9` (`AssistantEnrichment.read` then used `SELECT *` and formatted `created_at`; `read_proposal` did likewise). New S14 read composition exposes them and the class-wide claim remains stronger than the implementation. This is **PRE-EXISTING owner behavior**, not a new corruption source or a claimed MAJOR regression.

## Candidate V-P — intact is still broader than executable admission

**Severity: MINOR, synthetic-only cap. Original accepted C11 severity: MAJOR (preserved); class-P status PARTIAL. C9's route-version repair is FIXED.**

Binding: accepted class-P correction says a stored executable value is readable exactly when owner admission would accept it; `intact=false` then gives `proposal_input_changed` before approval/submission. `docs/tasks.md:67` and `src/smi_tasks/AGENTS.md` describe the same invariant. The named r1 repair specifically enumerates route_version, four bounds and keyword discovery, which now pass. This candidate is the residual *class-wide* mismatch beyond that named subset, as required by the round-2 instructions.

`proposals.py:192–204` checks purpose only for string type, lists only for string members (`127–130`), and policies only for present known-key types/general MAX_COUNT (`111–124`). `_intact:223–233` treats all of these as executable. It does not call the admission predicates for them. Extra limit keys disappear from the projection at 264, but `submit_approved` constructs `RunLimits(**proposal['limits'])` from the original object (`store.py:505`).

Reproduction: `verify_r1_probe.py::test_executable_scope_semantics`, `::test_other_executable_semantics`, `::test_unknown_limit_key`. Each uses a public-owner saved journey/proposal, then one SQL tamper; read AR2, inspect owner `intact`, attempt AC2. No ordinary owner can produce these malformed values. Literal output includes:

```text
VERIFY_OTHER {"actions": ["approve"], "approval_error": null, "approval_status": 200, "field": "profile_supplement", "intact": true, "read_status": 200, "unchanged": false, "value": {"native_id": "abc", "profile_url": "https://example.com/a"}}
VERIFY_OTHER {"actions": ["approve"], "approval_error": null, "approval_status": 200, "field": "discovery_policy", "intact": true, "read_status": 200, "unchanged": false, "value": {"max_capture_age_seconds": 0}}
VERIFY_OTHER {"actions": ["approve"], "approval_error": null, "approval_status": 200, "field": "selection_policy", "intact": true, "read_status": 200, "unchanged": false, "value": {"method": "arbitrary"}}
VERIFY_LIMIT {"actions": ["approve"], "approval_status": 200, "error": {"code": "unavailable", "next_action": "inspect", "phase": "command", "reason": null, "retry_kind": "unknown-external-response"}, "read_status": 200, "submission_status": 503}
13 passed, 12 deselected, 1 warning in 10.20s
```

The 13-pass run is a **diagnostic output probe**, not an assertion that these results are correct. All those cases actually permit approval. Full literal results are in `verify-r1-probe-stdout.log` and `verify-r1-other-stdout.log`.

All tested semantic instances and independent admission rules:

| Stored field | Tested refused-at-admission values that still give intact=true / approval 200 | Admission owner |
|---|---|---|
| purpose | empty, whitespace, 1001 chars | `contracts.py:194–196` |
| subject_ids | empty on the keyword proposal, duplicate entries, 501-char entry, blank entry, 31 distinct entries | `contracts.py:202–218`, `keyword_fixture.py:28–38` |
| search_queries | empty, duplicate entries, 501-char entry, blank entry, 31 distinct entries | Same proposal/query validators |
| profile_supplement | `{}`; non-TikTok URL plus nonnumeric ID | `contracts.py:237–239`, `supplementation/policy.py:17–28` |
| supplementation_policy | field `caption`; max_capture_age_seconds 31536001 | `supplementation/policy.py:46–52` |
| discovery_policy | max_capture_age_seconds 0; blank processing_revision | `discovery/policy.py:19–24` |
| selection_policy | recency_bucket_days 0; method `arbitrary` | `discovery/selection.py:26–32`, `adapters/selection.py:34–44` |
| limits | otherwise valid limits plus unknown `extra:1`: approve 200, submit generic 503 | `RunLimits` constructor at `store.py:505` rejects the extra argument |

A valid changed `discovery` object was also probed: it remains intact, which is consistent with the *explicit validator-only* correction. I do not count it as a failure merely because it differs from top-level metadata. Installed/unknown route display rules (E42), 101-reference truncation control (E72), legacy policy absence and missing-limit-null behavior are separate contract allowances, not additional failures here.

Baseline: `proposals.py`/AR2/`intact` are new in S14; therefore the inaccurate new read predicate/allowed-action claim is not pre-existing. The base owner could also approve tampered values because it had no intact gate, and the RunLimits call at submit already existed. The candidate does **not** allege a newly introduced ability to tamper or elevate synthetic evidence.

## Verification evidence and limitations

Managed DB slot was explicitly granted by the lead; all DB commands ran sequentially through `dbtest_lock.sh --managed review`. Slot released after the final tool probe. Bytecode/cache disabled and basetemps kept under OUT.

- `verify-r1-focused.log`: **30 passed**, 1 warning, 25.78 s. Current-head C1/C4/D/P correction tests and both real-producer display tests.
- `verify-r1-order.log`: **48 passed**, 1 warning, 29.54 s. Gatefix/gatefix2, all agent tool tests and docs tests; this covers owner saved-request precedence, exact replay over damage, not-found-first, requester actions, synthetic choice, restart/changed targets, authority refusals and error/budget handling.
- `verify-r1-node.log`: **22 passed**, 0 failed. Every research client test, including all schema/code/locale, freshness/withhold and disposal cases.
- `verify-r1-catalog.log`: the S04 client catalog checker passed (exit 0).
- External damaged-time/semantic probe first failed collection because external pytest did not put source `tests` on sys.path (`verify-r1-probe.log`: `ModuleNotFoundError: No module named 'conftest'`, exit 2). I added an explicit path in the OUT-only probe and reran. Result: **2 expected assertion failures, 10 diagnostic passes**, 6 warnings. Its external root initially emitted unknown clock_sensitive marker warnings; the later runs use `-c pyproject.toml` and only the existing cache_dir warning remains.
- External policy/limit probes: **13 diagnostic passes**, 12 deselected, 1 warning. External real-owner changed-target tool probe: **1 expected assertion failure**, 25 deselected, 1 warning.
- Staged full-suite evidence was consulted, not re-executed: 6435 passed / 3 failed at e6ec91a; staged summaries attribute their subsequent fixes and 957 focused passes at cf7247f. Recorder valid, source_unchanged=true, exit 1 at expected guard diagnostics, tests not run. Those records are not a full suite at the pinned head.

Re-run any external probe by replacing the pytest target in the normal managed command with the absolute OUT `verify_r1_probe.py`, retaining `-c pyproject.toml -p no:cacheprovider`, `PYTHONDONTWRITEBYTECODE=1` and an OUT-only `--basetemp`; first obtain the lead's serialized DB slot. Logs retain the exact managed run IDs and tool output. Diagnostic passes should not be counted as product validation passes.

### Final V-P window instances and exact reproduction commands

The re-granted DB slot was released after the two-case window probe. No managed command remains running. `verify-r1-window.log` adds these SQL-tamper-only instances: `_scope` checks each time separately (`proposals.py:206–208`) while proposal admission requires ordered times and a <=366-day span (`contracts.py:207–218`, `keyword_fixture.py:37–40`). Both are still approved:

```text
VERIFY_WINDOW {"actions": ["approve"], "approval_status": 200, "end": "2026-10-01T00:00:00Z", "error": null, "intact": true, "read_status": 200, "start": "2026-10-10T00:00:00Z"}
.VERIFY_WINDOW {"actions": ["approve"], "approval_status": 200, "end": "2026-10-10T00:00:00Z", "error": null, "intact": true, "read_status": 200, "start": "2020-01-01T00:00:00Z"}
2 passed, 26 deselected, 1 warning in 3.09s
```

Exact command forms used below, run from the pinned source directory. The OUT probe itself explicitly inserts `/Users/makinarocks/smi-h2/sources/review/8e5bb667354645a39f9d1a8917a77abd/tree/tests` into `sys.path` before importing `conftest`, so Python imports do not depend on the external pytest root. `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, and each absolute OUT basetemp keep generated files outside source. Each command requires the lead's DB slot. Redirection was to the named OUT log with `2>&1`.

V-D and initial V-P scope cases (this was the full probe file at the time; rerunning the now-expanded file will also execute later cases):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-probe-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-probe-retry.log 2>&1
```

V-P remaining policies/limits:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-other-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -k 'other_executable or unknown_limit' -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-other.log 2>&1
```

V-C4:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-tool-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -k saved_tool_request -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-tool.log 2>&1
```

V-P final windows:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-window-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -k top_level_window -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-window.log 2>&1
```

No requested branch remains pending. The catalog check's literal result was `Client catalogs passed: 1087 keys in EN/KO; 501 references checked.`
