# S14 round 2: Validator vote (blind third voter)

Role: validator. Generation: 7903cb8a8b654ce788921222d0b21ca6. Dispatch: S14-r2-validate.

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/7903cb8a8b654ce788921222d0b21ca6/tree; `git rev-parse HEAD` = 2b5c6a1b198c074fa4d2113ffdb5cf176073010b (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD). Product files equal cf7247f.

Own probe: `OUT/probes/test_validator_r2_probe.py`. I wrote it myself and did not open the hunter's probes. Run once through the managed wrapper: `dbtest_lock.sh --managed validator -- uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=OUT/probes/tmp OUT/probes/test_validator_r2_probe.py -q -s`. Exit 0 ("10 passed": these are diagnostic prints, not correctness assertions). Log: `OUT/probes/probe.log`. C4 and C5 were checked statically against the code at HEAD. I did not rerun the full suite.

Summary: REAL MINOR ×5. No MAJOR, no BLOCKER, so round 2 sends nothing back to the Implementor.

---

## C1: a synthetic preflight hides a saved tool request conflict

**Vote: REAL. Severity: MINOR.**

The input is real: a journey saved through AC1 with `include_synthetic` true is a documented path. An agent that reuses a request ID with another proposal is a reachable caller error. The wrong result is only the error code (`refused`, where the contract expects `conflict`). No row is written. Rare reachable input → MINOR on the REVIEW.md scale.

Requirement: AC11 says "A changed argument or target with the same `request_id` gives `conflict` and creates nothing (S14-G5)". AC11 also says "Tools refuse a journey saved with `include_synthetic` true (S14-G4)". The contract gives no order for tools when both rules apply. For AC1, E65 settles the same overlap: "the visibility check applies to a new request ID only". The accepted round-1 C4 correction also requires the saved row of the request ID to be compared first, and it explicitly covers tool `enrichment.submit`. I therefore read G4 as applying to a new request ID, and G5 as winning for a saved one. The other reading would be "G4 always first". I consider it weaker, because it makes the recovery advice depend on the order of the checks.

Code: `src/smi_review/tools/__init__.py:294-297`. `_submit` calls `_synthetic` (235-239) before `AcquisitionTasks.submit_approved`, so the saved-request comparison at `src/smi_tasks/store.py:483-487` is never reached.

Own reproduction (`test_c1_saved_tool_submit_request_then_synthetic_target`):
1. Tool-propose a plain answer, approve it through AC2, and tool-submit with request R.
2. Save a synthetic journey through AC1 and approve it through AC2.
3. Tool-submit R with the synthetic proposal.
4. Control: tool-submit R with a second non-synthetic proposal.

```text
C1 {"changed_plain": ["conflict", "task_request_conflict"], "changed_synthetic": ["refused", "synthetic_evidence_excluded"], "first": {"status": "accepted", ...}, "tasks": 1, "unchanged": true}
```

All instances: only `_submit` carries a request ID. `_proposal` (a read) has the same preflight, but it has no request identity, so it is correct as it is.

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding: AC11/S14-G5, with the E65 order applied by analogy; G4/E64 unchanged for a new request ID):
  - Tool `enrichment.submit` with a request ID whose owner identity `tool:enrichment.submit:<R>` already holds a task: compare that saved task first. Changed inputs → `conflict`/`task_request_conflict`, no row.
  - A new request ID on a synthetic journey's proposal: still `refused`/`synthetic_evidence_excluded`, no row (E64).
- Mechanism (non-binding): the adapter holds no SQL (AC10), so it needs an owner read.
  - Add a small `AcquisitionTasks` read that says whether a task holds a given request ID (new method; the name is free).
  - Do not add a parameter to `submit_approved`: AC1 keeps its signature.
  - In `_submit`, call `_synthetic` only when no task holds the identity. When one exists, `submit_approved` returns `duplicate`/`task_request_conflict` at `store.py:483-487`, before it can create anything, so the order is race-safe.
- Failing test first: `tests/test_research_r1.py::test_g5_saved_tool_submit_request_with_a_synthetic_target_is_a_request_conflict`.
  - Input: the steps of the reproduction above.
  - Expected: `('conflict','task_request_conflict')`, a byte-identical `snapshot`, 1 task.
  - Second assertion in the same test: a fresh request ID on the synthetic proposal gives `('refused','synthetic_evidence_excluded')` and no row.
- Scope limits:
  - `_submit` in `src/smi_review/tools/__init__.py`, plus at most one new read in `src/smi_tasks/store.py`.
  - Update the order sentence in `src/smi_review/tools/AGENTS.md`.
  - Leave `_proposal`, `_propose` and `_recommend` unchanged. Edit no existing test.

---

## C2: raw stored `created_at` makes AR3/AR4/AR5 unavailable

**Vote: REAL. Severity: MINOR (PRE-EXISTING owner behaviour, synthetic input).**

The input is synthetic: SQL-damaged storage that neither producer can write. That caps it at MINOR. The binding sentence of the accepted class-D instruction says "no S14 read (AR1 with a cursor, AR3, AR4) raises for a stored value", and these reads give 503.

Code:
- `AssistantEnrichment.context` (`assistant/__init__.py:87`) and `_row` (166) use `SELECT *` with a raw TIMESTAMPTZ, and `_journey` (212) formats it.
- `AcquisitionTasks.read_proposal` (`store.py:366`, then 375) reads and formats proposal `created_at` raw.
- AR5 reaches the same code through `enrichment.read`.

Baseline: `git show 7cc96c9:src/smi_tasks/store.py` (line 359 `SELECT *`, 365 `.isoformat()`) and `assistant/__init__.py` (lines 94, 123, 132). The owner reads were the same before S14; S14's new routes expose them.

Own reproduction (`test_c2_stored_created_at`, 2 tables × {`10000-01-01 00:00:00+00`, `infinity`}). All four combinations give the same result:

```text
C2 {"results": {"AR2": [200, null], "AR3": [503, {"code": "unavailable", ...}], "AR4": [503, ...], "AR5": [503, ...]}, "table": "enrichment_proposals", "unchanged": true, "value": "10000-01-01 00:00:00+00"}
C2 {... "table": "assistant_enrichment_requests", "unchanged": true, "value": "infinity"}   (AR3/AR4/AR5 503, AR2 200)
```

No row is written. Round 1 deliberately kept these siblings out of scope ("unless the same tests reach them"), and those tests do not reach them. So this is the remaining part of a MINOR class, not a regression.

**CORRECTION INSTRUCTION (C2)**
- Behaviour (binding: class-D sentence, contract "A1 unreadable value", AC3 "write no row"): AR3, AR4 and AR5 give 200 when a journey or proposal `created_at` is outside 0002-01-01 to 9999-12-30 or is ±infinity. The time then reads as null. No row is written.
- Layers (every one is needed):
  1. `AssistantEnrichment.context`: select the time through `smi_tasks.proposals.readable_time('assistant_enrichment_requests', 'created_at')`, not raw `SELECT *`.
  2. `AssistantEnrichment._row`: the same change.
  3. `_journey`: format `created_at` only when it is not None.
  4. `AcquisitionTasks.read_proposal`: read proposal `created_at` through `readable_time`, and return null when it is unreadable. The result keys stay as they are (AC1).
- Failing test first: `tests/test_research_r1.py::test_e29_journey_reads_with_an_unreadable_created_at`.
  - Parametrize over the table (`enrichment_proposals`, `assistant_enrichment_requests`) × (`10000-01-01 00:00:00+00`, `infinity`, `-infinity`).
  - Expected: AR3 and AR4 return 200. AR5 does not return 503 `unavailable` because of the time. The AR3 journey `created_at` is null when its own column is damaged. `snapshot` is unchanged.
- Scope limits: read paths only, no schema change. Leave `list_proposals` and the S13 task reads unchanged. The AR1 cursor fix stays as it is.

---

## C3: `intact` is broader than executable admission

**Vote: REAL. Severity: MINOR (synthetic-only cap).**

The input is synthetic: an SQL tamper of the stored scope or limits that no owner can produce. That caps it at MINOR, even though it is part of the accepted MAJOR C11 class. The REVIEW.md partial-correction rule keeps MAJOR only "on real input".

Requirement: the accepted class-P sentence says "a stored executable value is readable exactly when the owner's admission validation would accept it". The same general claim is in `src/smi_tasks/AGENTS.md` and in the `_intact` docstring (`proposals.py:223-226`). `docs/tasks.md:67` says "the limits are readable exactly when `OfflineRoute.validate` accepts them".

Actual: `_intact` checks only type and range for purpose, subjects, queries, window order and the policies. `limits` ignores extra keys (264), but `submit_approved` builds `RunLimits(**proposal['limits'])` at `store.py:505`.

Own reproduction (`test_c3_intact_versus_admission`): one tamper each after a public-owner AC1 save.

```text
C3 {"case": "purpose_empty",    "intact": true, "actions": ["approve"], "approve": [200, "approved"], "submit": [200, "accepted"], "tasks": 1}
C3 {"case": "subjects_empty",   "intact": true, ... "submit": [200, "accepted"], "tasks": 1}
C3 {"case": "window_reversed",  "intact": true, ... "submit": [200, "accepted"], "tasks": 1}
C3 {"case": "selection_method", "intact": true, ... "submit": [200, "accepted"], "tasks": 1}
C3 {"case": "limit_extra_key",  "intact": true, "approve": [200, "approved"], "submit": [503, {"code": "unavailable", "retry_kind": "unknown-external-response", ...}], "tasks": 0}
```

Note: the contract's own definition of the unreadable value covers only "wrong type, a number out of range or nesting". Under the contract alone, the semantic cases (empty, duplicate, reversed window) are not violations. They become failures only against the broader sentence of the accepted instruction and AGENTS.md. The extra limit key is the clearest case: the approval succeeds, and the submission can never succeed and reports an unknown external response.

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding: accepted class-P sentence, `docs/tasks.md:67`, AC5 "unreadable … stored scope or limits value gives 409 `proposal_input_changed`"):
  1. A stored `limits` object with a key outside `LIMIT_KEYS` makes `intact` false. AR2 then gives `allowed_actions` [], and AC2/AC3 give 409 `proposal_input_changed` with no row.
  2. `intact` is false when the stored executable scope fails the admission validators that admission runs:
     - `EnrichmentProposal.validate` (via `EnrichmentProposal.from_document` on purpose, intent, subject_ids, search_queries, the window and profile_supplement);
     - the `validate()` of `ProfileSupplement`, `SupplementationPolicy`, `DiscoveryPolicy` and `SelectionPolicy` (in `smi_tasks.supplementation.policy`, `smi_tasks.discovery.policy` and `smi_tasks.discovery.selection`) for the stored policy present;
     - `validate_keyword_scope` (already present).
  - A validator exception counts as "not intact", never as a raised exception.
- Alternative (non-binding, needs an Answerer decision if chosen): keep the type-level predicate, and narrow the general sentence in `src/smi_tasks/AGENTS.md` and the `_intact` docstring to the enumerated fields. Item 1 (the extra limit key) stays binding in both options.
- Failing test first: `tests/test_research_r1.py::test_ac5_stored_scope_refused_by_admission_is_not_intact`, parametrized:
  - Inputs: purpose `''`; `subject_ids` `[]` on the keyword proposal; a reversed window; `selection_policy.method` `"arbitrary"`; `limits || {"extra":1}`.
  - Expected: AR2 `allowed_actions == []`; AC2 409 `proposal_input_changed`; a byte-identical snapshot; 0 tasks.
  - If the Answerer chooses the alternative, keep only the `limits` case.
- Scope limits: `src/smi_tasks/proposals.py` (`_intact`, `view`) and the `src/smi_tasks/AGENTS.md`/`docs/tasks.md:67` sentences. Keep E15, E28, E42, E72 and the round-1 Q8 route-version test passing. Make no projection field change.

---

## C4: `docs/tasks.md` still says the approval POST acknowledges a task

**Vote: REAL. Severity: MINOR (doc drift; real tracked documentation).**

The REVIEW.md scale lists "doc drift that misstates behaviour" as MINOR. The doc conflicts with AC15 ("`docs/tasks.md` (assistant journey: separate approve and submit …)") and E35 ("approve and submit separate").

Evidence (static, at HEAD):
- `docs/tasks.md:492` says: "The protected approval POST saves the human approval and then acknowledges its one task. If an interruption occurs between those commits …"
- The code does otherwise:
  - `ResearchReads.approve` (`src/smi_review/research_reads.py:378-387`) calls only `enrichment.approve`/`tasks.approve_proposal`, and its `receipt(...)` passes no `task_id` (default None, line 262).
  - Submission is a separate AC3 executor (389+) with its own `a1:submission:` identity.
- The same sentence is at baseline `docs/tasks.md:490`, when it was true. S14 made it false.
- E37's grep pattern does not match it, because "approval POST" does not contain "approve".

**CORRECTION INSTRUCTION (C4)**
- Behaviour (binding: AC15, E35, E37 "each hit gets the new text"): rewrite the `docs/tasks.md` browser paragraph in ASD-STE100.
  - The protected approval POST (AC2) records only the human approval and returns its approval ID with no task.
  - A separate submission POST (AC3) with the saved approval admits at most one task.
  - After an interruption between the two, `/proposals/ID` shows the approval with the submit action, and AC2 retried with the original request ID returns the same approval (AC6).
- Failing test first: new function `tests/test_research_docs.py::test_tasks_doc_describes_separate_browser_approval_and_submission`.
  - Expected: `docs/tasks.md` does not contain "approval POST saves the human approval and then acknowledges".
  - Expected: it contains text that names the separate submission.
- Scope limits: that paragraph of `docs/tasks.md` only. No code change and no ADR change.

---

## C5: two A1 checklist steps describe outcomes the screen cannot show

**Vote: REAL. Severity: MINOR (doc drift; real tracked documentation).**

E38 requires each documented step of the new A1 docs to run "once as written". Steps 1 and 2 cannot run as written on the installed screen. The checklist is not executed in S14; that is a known limit. The text itself is still wrong.

Evidence (static, at HEAD):
1. Step 1 (`docs/client-review-checklist.md:46`) says that "the journey view shows the exact query, subjects and window, the route description, the limits, the spending basis and the uncertainty codes".
   - The journey schema `RESEARCH_DISPLAY.journey` (`catalogs.mjs:3222-3226`) holds no route, limits, spending or uncertainty leaf.
   - For a saved proposal, AR4 sets `pending_scope` to null (`research_reads.py:305`), and `openJourney` (`research.mjs:416-438`) shows only a `/proposals/{id}` link.
   - Those facts are in AR2 (AC2).
2. Step 2 (`:47`) says "try to approve without the confirmation and confirm the refusal text".
   - The approve button is created `disabled` (`research.mjs:321`).
   - The click handler returns when the box is unchecked (`:325`).
   - So no POST is sent and no refusal text exists.

**CORRECTION INSTRUCTION (C5)**
- Behaviour (binding: AC14 checklist, E38):
  - Step 1: after the save, open the proposal link (`/proposals/ID`) and confirm the exact scope, route description, limits, spending basis and uncertainty there.
  - Step 2: confirm that the approve action stays disabled until the confirmation box is checked, and that no request is sent.
  - Keep ASD-STE100 and the "not executed in S14" note.
- Failing test first: new function in `tests/test_research_docs.py`, `test_a1_checklist_matches_the_installed_screen`.
  - Expected: the S14 section of `docs/client-review-checklist.md` does not contain "journey view shows the exact query" or "confirm the refusal text".
  - Expected: it contains `/proposals/` in step 1.
- Scope limits: the S14 checklist section only. No client change: the disabled button is the intended AC14 behaviour.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
