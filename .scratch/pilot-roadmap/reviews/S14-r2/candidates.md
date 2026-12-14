# S14 round 2 candidates

Pinned review HEAD: `2b5c6a1b198c074fa4d2113ffdb5cf176073010b`. Baseline: `7cc96c9efbeb1ce9b158e8fead289be231c24490`.

Five candidates after merging verification and lens output. L1/L2/L3 reported NO CANDIDATES; L4 reported two distinct documentation findings. No duplicates were merged and no decided point was re-reported without the new evidence/scope caveats stated below. Candidate severity is proposed, not a verdict. No votes are included.

## C1 — synthetic-choice preflight hides a saved tool request conflict

Lens(es): verification only (accepted C4); no duplicate hunter finding.
Tag: composition-order. Proposed severity: MINOR; original accepted C4: MINOR.
PRE-EXISTING: NO. `git show 7cc96c9efbeb1ce9b158e8fead289be231c24490:src/smi_review/tools/__init__.py` returns exit 128: the adapter did not exist at baseline.
Decided-list check: new evidence is a supported saved synthetic-choice target under an already-used submission request; this differs from the corrected changed-digest/approval-ID reproduction. The G4 refusal rule remains binding and must be read alongside G5.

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

### Original literal reproduction command(s)

Each DB command requires the managed wrapper and exclusive lead-granted slot. Original probe/log paths are evidence pointers; blind voters should author independent probes.

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-tool-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -k saved_tool_request -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-tool.log 2>&1
```

## C2 — raw stored times still make S14 journey reads unavailable

Lens(es): verification only (accepted C7/C8/C10 class D); no duplicate hunter finding.
Tag: hostile-input. Proposed severity: MINOR; original accepted class-D items: MINOR.
PRE-EXISTING: YES. Baseline `git show` confirms both owner reads used unprotected SELECT * and created_at.isoformat; new S14 routes compose those existing reads. See baseline-notes.md for exact excerpts.
Decided-list/scope check: raw-time siblings were recorded as pre-existing and explicitly outside correction unless the same tests reach them. New evidence is that S14 AR3/AR4/AR5 still reach them under this round's class-wide stored-read probes. This scope caveat is retained for independent judgment; original AR1-cursor and oversized-number cases are fixed.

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

### Original literal reproduction command(s)

Each DB command requires the managed wrapper and exclusive lead-granted slot. Original probe/log paths are evidence pointers; blind voters should author independent probes.

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-probe-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-probe-retry.log 2>&1
```

## C3 — intact is still broader than executable admission

Lens(es): verification only (accepted C11 class P; C9 fixed); no duplicate hunter finding.
Tag: hostile-input. Proposed severity: MINOR due to synthetic-only input; original accepted C11 severity: MAJOR.
PRE-EXISTING: NO for the claimed inaccurate `intact`/AR2 allowed-actions predicate: `proposals.py` is absent at baseline (git show exit 128). The underlying ability to approve SQL-tampered owner values and the extra-key RunLimits constructor failure already existed; those inherited mechanisms are not claimed as a newly introduced tampering capability.
Decided-list/scope check: the explicitly enumerated route-version, hard-limit and keyword-discovery repairs pass. New evidence concerns other executable semantic fields and unknown limit keys versus the broader admission-equivalence sentence and this ticket's class-wide check. The original correction's narrower enumerated scope remains visible for independent judgment.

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

### Original literal reproduction command(s)

Each DB command requires the managed wrapper and exclusive lead-granted slot. Original probe/log paths are evidence pointers; blind voters should author independent probes.

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-probe-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-probe-retry.log 2>&1
```

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-other-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -k 'other_executable or unknown_limit' -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-other.log 2>&1
```

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-window-tmp /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify_r1_probe.py -k top_level_window -q -s > /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/verify-r1-window.log 2>&1
```

### Additional window instances (same class)

The final verification probe reported: No managed command remains running. `verify-r1-window.log` adds these SQL-tamper-only instances: `_scope` checks each time separately (`proposals.py:206–208`) while proposal admission requires ordered times and a <=366-day span (`contracts.py:207–218`, `keyword_fixture.py:37–40`). Both are still approved:

```text
VERIFY_WINDOW {"actions": ["approve"], "approval_status": 200, "end": "2026-10-01T00:00:00Z", "error": null, "intact": true, "read_status": 200, "start": "2026-10-10T00:00:00Z"}
.VERIFY_WINDOW {"actions": ["approve"], "approval_status": 200, "end": "2026-10-10T00:00:00Z", "error": null, "intact": true, "read_status": 200, "start": "2020-01-01T00:00:00Z"}
2 passed, 26 deselected, 1 warning in 3.09s
```



## C4 — Approval documentation still promises a task from the approval POST

Lens(es): L4.
Tag: doc-drift. Proposed severity: MINOR.
PRE-EXISTING: NO. The same paragraph exists at baseline docs/tasks.md:490, but baseline AssistantEnrichment.approve calls both approve_proposal and submit_approved; the paragraph described the then-current combined behavior. S14 separated them.
Decided-list check: surviving docs/tasks.md instance is new evidence beyond accepted C6's corrected docs/user-guide.md sequence; E37 says each hit gets the new text.

- Class: **doc-drift**. Severity: **MINOR**.
- Location: `docs/tasks.md:492`; contradictory implementation: `src/smi_review/research_reads.py:378` and `:389` (receipt default at `:262`).
- Expected: AC1, AC5, AC15 and E35/E37 require separate approval and submission. Round-1 C6 required the documented workflow to distinguish the approval ID from the task ID and the later submission.
- Actual: the browser-operation instructions still state, “The protected approval POST saves the human approval and then acknowledges its one task,” and describe an interruption “between those commits” recoverable with the original request identity. AC2 now calls only an approval owner and returns a receipt with `task_id: null`. AC3 is another operation with a separate `a1:submission:` identity. A reader following this paragraph expects a task after approval and the former combined retry behavior.
- Input classification: **real** — this is tracked product documentation for the documented browser approval path. The reproduction is a static probe of the exact executor and receipt code, with no fabricated database state.
- New evidence versus decided C6: the correction changed `docs/user-guide.md`; this is a different surviving instance in `docs/tasks.md`, which AC15 explicitly names. It was accurate for the prior combined browser action, so the drift is caused by S14, not a pre-existing behavior mismatch.
- Reproduction (run from the pinned source):

```sh
python3 /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/hunt-L4-approval-probe.py
```

Literal output:

```text
approve owner calls: self.enrichment.approve, self.tasks.approve_proposal
approve receipt(result['status'], proposal_id=command['proposal_id'], scope_digest=command['scope_digest'], approval_id=result['approval_id'], journey_id=journey['journey_id'] if journey else None)
submit owner calls: self.enrichment.submit, self.tasks.submit_approved
submit receipt(result['status'], proposal_id=command['proposal_id'], scope_digest=command['scope_digest'], approval_id=command['approval_id'], task_id=result['task_id'], journey_id=journey['journey_id'] if journey else None)
receipt task_id default: None
```

- All instances found of the remaining combined approval/task claim: `docs/tasks.md:492`. The corrected user-guide sequence and new assistant-journey section already describe separate operations.

## C5 — The new browser checklist asks for two outcomes the A1 screen cannot show

Lens(es): L4.
Tag: doc-drift. Proposed severity: MINOR.
PRE-EXISTING: NO. Baseline git show of docs/client-review-checklist.md has no A1 checklist section or these steps.
Decided-list check: the finding is inaccurate installed-interface instructions, supported by actual Node rendering; it does not report or require execution of the explicitly deferred human browser checklist.

- Class: **doc-drift**. Severity: **MINOR**.
- Locations: `docs/client-review-checklist.md:46` and `:47`; implementation: `src/smi_review/research_reads.py:305`, `src/smi_review/static/client/research.mjs:415`, and `:316`.
- Expected: AC14 requires an A1 human checklist; E38 requires its documented steps to run as written. The checklist must describe the installed interface. Contract AC2 puts exact saved scope, route, limits, spending and uncertainty in AR2; AC3 puts follow-up links/status in AR4.
- Actual, all instances in this checklist:
  1. Step 1 tells the reviewer to save a scope and confirm that the **journey view** shows the exact query, subjects/window, route description, limits, spending and uncertainty. For a saved proposal AR4 deliberately sets `pending_scope` to null and provides only the proposal link; the journey renderer displays no such scope fields. These checks belong on `/proposals/{proposal_id}`.
  2. Step 2 tells the reviewer to approve without confirmation and confirm the refusal text. The approval button starts disabled; the click handler returns when unchecked. There is no POST and no refusal text. The installed observable outcome is a disabled action until confirmation.
- Input classification: **real** — normal saved-journey and unchecked-approval states are produced through documented AC1/AC2 screen paths. The non-DB reproduction mounts the actual client with the existing tracked Node harness and the normal AR4/AR2 shapes; no hostile or unproducible input is needed. This is technical Node proof, not execution of the deferred human browser checklist.
- New evidence: these two inaccurate steps are newly added S14 documentation and were not the user-guide paragraph corrected for C6.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/hunt-L4-probe.mjs
```

Literal output:

```text
saved journey exact scope fields: search_query=false subject_ids=false published_from=false published_before=false route=false limits=false spending_basis=false uncertainty=false
saved journey proposal href: /proposals/11111111-1111-4111-8111-111111111111
unchecked approval button disabled: true
unchecked approval POSTs: 0
unchecked approval refusal text: null
```
