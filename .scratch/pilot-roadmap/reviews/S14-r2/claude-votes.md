# S14 review round 2 — blind votes (Claude voters)

Pinned review HEAD: 2b5c6a1b198c074fa4d2113ffdb5cf176073010b. Candidates: OUT/inputs/candidates.md (C1–C5, unchanged).
Each candidate had two independent, fresh general-purpose subagents (claude-1, claude-2) with no inherited context. Each received only the brief OUT/voters/BRIEF.md, its own candidate file OUT/voters/<C>/candidate.md, the staged inputs, REVIEW.md, edge-case-catalog.md and templates/voter.md. Voters could not see each other's votes or the hunters' severity debates.
Database probes ran one at a time through OUT/db_run.sh, which takes an exclusive slot and then calls dbtest_lock.sh --managed review. The voter probes, logs and per-vote files are under OUT/voters/<C>-<voter>/.

---

## C1 — claude-1

# Vote: C1 (voter claude-1)

**Vote: REAL. Severity: MINOR. own_repro: true.**

Evidence:
- Code at 2b5c6a1: `_submit` (`src/smi_review/tools/__init__.py:294-297`) calls `_synthetic` (235-239), which raises `synthetic_evidence_excluded`, before `submit_approved`. The saved-task comparison of the request ID (`src/smi_tasks/store.py:483-487`) therefore never runs for a synthetic target.
- Requirement: AC11 says "A changed argument or target with the same `request_id` gives `conflict` and creates nothing (S14-G5)". The binding C4 correction says "when the saved row of the same request ID exists, compare it first", and its tool test sends `enrichment.submit` with a changed argument. E65 resolves the same G4-versus-saved-request question for AC1: "the visibility check applies to a new request ID only". The G4 refusal stays correct for a new request ID, as my `fresh_request_synthetic` row shows.
- My own probe (`OUT/voters/C1-claude-1/probe_c1.py`). Only real paths, no SQL. A non-synthetic tool proposal is approved by AC2 and submitted by the tool with request R. A second journey is saved by AC1 with `include_synthetic` true and approved by AC2. Then R is sent again in three ways: with only `approval_id` changed (control), with the synthetic proposal, digest and approval, and as an exact retry.
  Command: `OUT/db_run.sh uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=OUT/voters/C1-claude-1/tmp OUT/voters/C1-claude-1/probe_c1.py -q -s` (run review-20261214174739-69688)
  Literal output:
  ```
  C1_VOTER {"first": "accepted", "ac1_synthetic": 200, "control_changed_approval": ["conflict", "task_request_conflict"], "changed_to_synthetic_target": ["refused", "synthetic_evidence_excluded"], "fresh_request_synthetic": ["refused", "synthetic_evidence_excluded"], "exact_retry": "duplicate", "unchanged": true, "tasks": [1, 1]}
  1 passed, 1 warning in 2.24s
  ```
- The same saved request R gives `conflict` for one changed target and `refused` for another, depending only on the target's synthetic flag. This means the order of the error and recovery contract is not consistent.
- Why MINOR: no row is written and the snapshot does not change. G4 still refuses the synthetic journey. Only the error class and reason differ (`refused`/`synthetic_evidence_excluded` instead of `conflict`/`task_request_conflict`). A caller is misled about its recovery path. For example, it does not learn that R is already bound and must not be reused. To reach this case, an agent must reuse a request ID for a different proposal, so the impact is low.
- Competing reading (considered, rejected): G4 says tools refuse a synthetic journey with no condition, so `refused` could win. But G4 is about the journey of a new submission. E65 and the C4 "compare it first" rule show that the project's intended order puts the saved-request comparison before the visibility refusal.
- PRE-EXISTING: no. The tool package is new in S14.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C1 — claude-2

# Vote: C1 (voter claude-2)

**Vote: REAL. Severity: MINOR. own_repro: true.**

The tool `enrichment.submit` has a saved request R. When R is sent again with the proposal of a journey saved with `include_synthetic` true, the result is `refused`/`synthetic_evidence_excluded`. The binding rule for a saved identity gives `conflict`/`task_request_conflict`.

Requirement:
- Contract AC11 (line 120, S14-G5): "A changed argument or target with the same `request_id` gives `conflict` and creates nothing." E69: "`enrichment.submit` R for proposal P then proposal Q → `conflict` (`task_request_conflict`), no task for Q". Neither rule excepts a Q that has a saved synthetic choice.
- Line 121, E64 and G4 also refuse synthetic journeys. But E64 and its test (`tests/test_agent_tools.py:297`, `rid()`) use a new request ID. E65 sets the order for the human route: "the visibility check applies to a new request ID only". The accepted C4 correction says "when the saved row of the same request ID exists, compare it first".
- Cause: `src/smi_review/tools/__init__.py:294-295`. `_submit` calls `_synthetic` (lines 235-239) before `submit_approved`. Because of this, the saved-request comparison at `src/smi_tasks/store.py:483-487` is never reached.

Own probe (I wrote it; it uses only public owners, AC1/AC2 and the tool; no SQL tampering). P is a plain journey proposed by the tool, approved through AC2 and tool-submitted with R. Q is a synthetic journey saved through AC1 and approved through AC2. Then the probe sends R with Q, and a new request ID with Q as a control:
```
OUT/db_run.sh uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=OUT/voters/C1-claude-2/tmp OUT/voters/C1-claude-2/c1_claude2_probe.py -q -s
C1_CLAUDE2 {"first": "accepted", "new_request_on_Q": ["refused", "synthetic_evidence_excluded"], "saved_R_changed_to_synthetic_Q": ["refused", "synthetic_evidence_excluded"], "tasks": [1, 1], "unchanged": true}
1 passed, 1 warning in 2.12s
```
(run review-20261214174719-68024, source 2b5c6a1)

Why the severity is MINOR:
- No row is written and no task is admitted. G4 still holds.
- Only the error code and reason are wrong: `refused` instead of `conflict`, so the request-reuse fault is not shown.
- The input is rare: a caller must reuse a saved request ID with a different target, and that target must be a journey that a human saved as synthetic.
- The original accepted C4 was MINOR.
- The finding is new in S14: the tools package does not exist at 7cc96c9.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 — claude-1

# Vote: C2 (voter claude-1)

**Vote: REAL**
**Severity: MINOR** (synthetic damaged-storage input only; neither producer writes a year-10000 or infinite `created_at`; the owner reads are PRE-EXISTING at 7cc96c9)

## Evidence
- Code at 2b5c6a1: `AssistantEnrichment.context` (`src/smi_tasks/assistant/__init__.py:87`) and `_row` (:166) use `SELECT *` on `assistant_enrichment_requests`; `_journey` formats `row['created_at'].isoformat()` (:212). `_journey` calls `tasks.read_proposal` (:207), which still reads `enrichment_proposals` with `SELECT *` (`src/smi_tasks/store.py:365`) and formats `created_at` (:375). Only `approved_at` uses `readable_time` (:368-371).
- Contradicted text introduced IN THE RANGE: the new `read_proposal` docstring (`store.py:358-359`, added between 7cc96c9 and cf7247f) says "a damaged row cannot fail the read at the driver (the task read and the journey read use this read)". The row's `created_at` fails at the driver. The class-D instruction binding sentence also says "no S14 read (AR1 with a cursor, AR3, AR4) raises for a stored value".
- Scope caveat: the class-D instruction kept the `read_proposal`/`_row` raw-time siblings out of correction "unless the same tests reach them"; `test_e33` tampers only supplied proposals through AR1, so the correction tests do not reach them. The behaviour is therefore PRE-EXISTING and was recorded, but the new docstring now states the opposite, and AR3/AR4/AR5 are new S14 routes that expose it.
- Own probe (journey + linked proposal from AC1, SQL tamper of one table's `created_at`, then AR2-AR5):
  `OUT/db_run.sh uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=OUT/voters/C2-claude-1/tmp OUT/voters/C2-claude-1/c2_probe.py -q -s`
```text
C2_CONTROL journey {"AR2": [200, null], "AR3": [200, null], "AR4": [200, null], "AR5": [200, null]}
C2_TIME journey 10000-01-01 00:00:00+00 {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"], "AR5": [503, "unavailable"]} snapshot_equal= True
C2_TIME journey infinity {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"], "AR5": [503, "unavailable"]} snapshot_equal= True
C2_TIME journey -infinity {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"], "AR5": [503, "unavailable"]} snapshot_equal= True
C2_CONTROL proposal {"AR2": [200, null], "AR3": [200, null], "AR4": [200, null], "AR5": [200, null]}
C2_TIME proposal 10000-01-01 00:00:00+00 {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"], "AR5": [503, "unavailable"]} snapshot_equal= True
C2_TIME proposal infinity {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"], "AR5": [503, "unavailable"]} snapshot_equal= True
C2_TIME proposal -infinity {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"], "AR5": [503, "unavailable"]} snapshot_equal= True
2 passed, 1 warning in 3.44s
```
- Hunter's claim confirmed for all 2 tables x 3 values: AR3/AR4/AR5 give 503 `unavailable`; AR2 (`proposal_view`, protected time) gives 200; no row is written.
- Why not MAJOR: the contract "A1 unreadable value" names wrong type, number out of range and nesting, not times; `docs/local-review.md:611` claims time tolerance only for the AR1 cursor. The input is synthetic. Smallest fix: read `created_at` through `readable_time` in `_row`/`context` and `read_proposal`, or correct the docstring.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 — claude-2

# Vote: C2 (voter claude-2)

**Vote: REAL**, a narrow, pre-existing case. **Severity: MINOR**: it reproduces only on synthetic damaged storage, and both producers write `created_at` themselves.

## Evidence (own reproduction at 2b5c6a1)
Probe: `OUT/voters/C2-claude-2/probe_c2.py`, my own. It makes a linked journey through AC1 (`enrich`). Then it uses SQL to change only `created_at` of the journey row or of its proposal row, and reads AR2, AR3 and AR4 again.
Command: `OUT/db_run.sh uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=OUT/voters/C2-claude-2/tmp OUT/voters/C2-claude-2/probe_c2.py -q -s`
```text
C2PROBE {"table": "assistant_enrichment_requests", "stored": "10000-01-01 00:00:00+00", "before": {"AR2": [200, null], "AR3": [200, null], "AR4": [200, null]}, "after": {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"]}}
C2PROBE {"table": "enrichment_proposals", "stored": "10000-01-01 00:00:00+00", "before": {...all 200...}, "after": {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"]}}
C2PROBE {"table": "assistant_enrichment_requests", "stored": "infinity", ... "after": {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"]}}
C2PROBE {"table": "enrichment_proposals", "stored": "infinity", ... "after": {"AR2": [200, null], "AR3": [503, "unavailable"], "AR4": [503, "unavailable"]}}
4 passed, 1 warning in 4.36s
```
Cause: `AssistantEnrichment.context` and `_row` read with `SELECT *` (`src/smi_tasks/assistant/__init__.py:87,166`), and `_journey` calls `row['created_at'].isoformat()` (212). `read_proposal` also reads `SELECT *` (`src/smi_tasks/store.py:365`) and formats `created_at` (375). Only `approved_at` goes through `readable_time`. Baseline 7cc96c9 has the same unprotected reads, so the behavior is PRE-EXISTING.

## Why REAL (and the limits of that)
- Most of the cited requirement text does not cover this case. The contract's "A1 unreadable value" covers wrong type, number out of range and refused nesting. `docs/local-review.md:611` mentions unreadable times only for the AR1 cursor. The class-D instruction keeps the `read_proposal`/`_row` raw-time siblings out of scope "unless the same tests reach them", and E33 changes only a supplied proposal and reads only AR1. If the case depended on those texts alone, I would vote NOT REAL.
- But this S14 diff adds a new docstring to `read_proposal` (store.py:357-359): "an approval time outside the readable range reads as null, so a damaged row cannot fail the read at the driver (the task read and the journey read use this read)." My `enrichment_proposals` cases show that this claim is false: a damaged `created_at` fails the driver and makes the journey reads (AR3, AR4) return 503. The class-D behavior line ("no S14 read (AR1 with a cursor, AR3, AR4) raises for a stored value") is also broader than the code.
- The fix can stay small: protect `created_at` with `readable_time` in these reads, or narrow the docstring so it promises only the approval time. The impact is the same as the accepted class-D items (MINOR).

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — claude-1

# Vote: C3 (voter claude-1)

**Vote: REAL**
**Severity: MINOR** (synthetic-only: each instance needs a SQL tamper of a stored proposal; no tree file or documented caller can make these values)

Requirement: the accepted class-P correction says "a stored executable value is readable exactly when the owner's admission validation would accept it", and otherwise `intact` is false and the result is `proposal_input_changed`. `src/smi_tasks/AGENTS.md:28` and the `_intact` docstring (`proposals.py`, "A value is readable exactly when the admission validation of the owner accepts it") state the same general invariant. `SCOPE_FIELDS` names purpose, subject_ids, search_queries and the policies as executable. The code applies admission predicates only to route_version, the four limit bounds and keyword `discovery`. purpose is checked only for `str`, lists only for string members, and policies only for known-key types with a generic `0..MAX_COUNT` range. `view()` projects only `LIMIT_KEYS`, so an extra limit key is not seen. Then `submit_approved` calls `RunLimits(**proposal['limits'])` (`store.py:505`), which raises TypeError.
Note: `docs/tasks.md:67` is narrower (type, range, nesting, plus the named `OfflineRoute.validate` and `validate_keyword_scope` rules), so it matches the code. The mismatch is with the binding general sentence, the AGENTS.md sentence and the code docstring. The named r1 subset is fixed.

Evidence (my own probe: public-owner keyword proposal through `enrich`, one SQL tamper, then AR2, AC2 and AC3; plus a direct admission-validator check):
```
OUT/db_run.sh uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=OUT/voters/C3-claude-1/tmp OUT/voters/C3-claude-1/c3_probe.py -q -s
C3VOTE {"actions": ["approve"], "approve": 200, ..., "case": "purpose_blank", "read": 200, "stored": "   ", "submit": 200, "submit_status": "accepted", "tasks": 1}
C3VOTE {"actions": ["approve"], "approve": 200, ..., "case": "search_queries_dup", "stored": ["q", "q"], "submit": 200, "submit_status": "accepted", "tasks": 1}
C3VOTE {"actions": ["approve"], "approve": 200, ..., "case": "subject_ids_blank", "stored": [" "], "submit": 200, "submit_status": "accepted", "tasks": 1}
C3VOTE {"actions": ["approve"], "approve": 200, ..., "case": "discovery_policy_age0", "stored": {"max_capture_age_seconds": 0}, "submit": 200, "submit_status": "accepted", "tasks": 1}
C3VOTE {"actions": ["approve"], "approve": 200, ..., "case": "limits_extra_key", "limits": {"extra": 1, ...}, "read": 200, "submit": 503, "submit_error": {"code": "unavailable", "next_action": "inspect", "phase": "command", "reason": null, "retry_kind": "unknown-external-response"}, "tasks": 0}
C3ADMIT REFUSE {'purpose': '   ', 'intent': 'fill', 'search_queries': ['q']} EvidenceError invalid_enrichment_proposal
C3ADMIT REFUSE {'purpose': 'p', 'intent': 'fill', 'search_queries': ['q', 'q']} EvidenceError invalid_enrichment_proposal
C3ADMIT REFUSE {'purpose': 'p', 'intent': 'fill', 'search_queries': ['q'], 'subject_ids': [' ']} EvidenceError invalid_enrichment_proposal
C3ADMIT REFUSE age0 EvidenceError invalid_discovery_policy
C3ADMIT REFUSE extra TypeError RunLimits.__init__() got an unexpected keyword argument 'extra'
6 passed, 1 warning in 5.77s
```
(Full log: OUT/voters/C3-claude-1/probe.log. "..." elides the null error fields and the unchanged limits.) Owner admission refuses each tampered value, but AR2 shows `intact` (allowed_actions `["approve"]`) and AC2 approves. For four of the cases, AC3 then admits a task with the refused scope. In the extra-limit-key case, AC3 gives a generic 503 `unavailable` with reason null and does not give 409 `proposal_input_changed`. This conflicts with contract line 88.

Why the severity is not higher: the input is SQL-tamper-only, so it is synthetic. The REVIEW.md partial-correction rule needs the rest of the class to fail on real input, and that is not shown, so the original MAJOR does not carry over. Only one reading could make this NOT REAL: that the class-P bullets list the full scope. I reject that reading, because the binding sentence, AGENTS.md and the `_intact` docstring all state the general rule.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — claude-2

# C3 vote (claude-2)

**Vote: REAL. Severity: MINOR.** The values come only from SQL tampering, so the synthetic-only cap applies. The value of the accepted C11 finding is kept.

The binding rule: the class-P correction (S14-r1-accepted.md) says "a stored executable value is readable exactly when the owner's admission validation would accept it... unreadable (so `intact` false and `proposal_input_changed`, no row) exactly when that validation would refuse it". The repository makes the same general claim in `src/smi_tasks/AGENTS.md:28` and in the `_intact` docstring at `proposals.py:220`. The code applies the admission rules only to `route_version`, `limits` bounds and keyword `discovery`. It checks `purpose` only for `str` (`proposals.py:192`) and the lists only for string members (`127-130`). Admission (`EnrichmentProposal.validate`, `contracts.py:193-208`) refuses all of the values below. `submit_approved` builds `RunLimits(**proposal['limits'])` from the raw object (`store.py:505`), and `_limit` drops extra keys from the projection (`proposals.py:264`). The three enumerated repairs work as the candidate says. The finding is the residual gap between the class-wide sentence and the enumerated subset.

Own probe: `OUT/voters/C3-claude-2/probe_c3.py`. The fixtures are `saved_journey` and AC1 `enrich`, then one `tamper` UPDATE, then AR2, `proposals.view(...)['intact']`, AC2 and AC3 over HTTP.
```
OUT/db_run.sh uv run --locked pytest -c pyproject.toml -p no:cacheprovider --basetemp=OUT/voters/C3-claude-2/tmp OUT/voters/C3-claude-2/probe_c3.py -q -s
C3PROBE {"case": "purpose-empty", "ar2": 200, "actions": ["approve"], "intact": true, "approve": [200, [null, null]], "submit": [200, [null, null]], "tasks": 1}
C3PROBE {"case": "purpose-1001", "ar2": 200, "actions": ["approve"], "intact": true, "approve": [200, [null, null]], "submit": [200, [null, null]], "tasks": 1}
C3PROBE {"case": "subject-dup", "ar2": 200, "actions": ["approve"], "intact": true, "approve": [200, [null, null]], "submit": [200, [null, null]], "tasks": 1}
C3PROBE {"case": "queries-empty", "ar2": 200, "actions": ["approve"], "intact": true, "approve": [200, [null, null]], "submit": [200, [null, null]], "tasks": 1}
C3PROBE {"case": "limits-extra", "ar2": 200, "actions": ["approve"], "intact": true, "approve": [200, [null, null]], "submit": [503, ["unavailable", null]], "tasks": 0}
5 passed, 1 warning in 5.23s
```
(Full log: OUT/voters/C3-claude-2/probe.log.) For each scope value that admission refuses, `intact` stays true. AR2 offers `approve`, AC2 approves, and AC3 also admits a task: the probe shows 1 task where it should show `proposal_input_changed`, no row. The candidate says only that approval succeeds, so this is a stronger result. An unknown limit key gives a generic 503 `unavailable` at AC3 instead of 409 `proposal_input_changed`.

Why MINOR and not NOT REAL: the contract's own definition of "unreadable" (AC5; wrong type, number out of range, refused nesting) does not cover an empty purpose. But the accepted correction's binding behaviour sentence and the repository's AGENTS.md/docstring do cover it, and the code does not meet that claim. Only SQL tampering can reach it, because owner admission refuses these values on the normal path. So the severity is MINOR.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-1

# C4 vote — claude-1

**Vote: REAL. Severity: MINOR.**

The stale sentence is at `docs/tasks.md:492`: "The protected approval POST saves the human approval and then acknowledges its one task. If an interruption occurs between those commits, the original request identity permits a safe completion." At baseline (`docs/tasks.md:490`) this was accurate, because the browser form POST `/proposals/{id}/approve` (baseline `src/smi_review/app.py:455-463`) called `approve_proposal` and then `submit_approved`. S14 retired that route (see `src/smi_review/AGENTS.md:53`) and replaced it with AC2 `POST /api/v1/proposals/{id}/approval`, which only approves and returns a receipt with `task_id` null (contract AC2). Submission is now the separate AC3. So S14 caused this drift. AC15 names `docs/tasks.md` with "separate approve and submit", and E35 requires the AC15 file to state this. The new journey paragraph at about line 685 states it, but this browser paragraph in the same file still contradicts it. E37's regex does not catch the line ("approval POST", not "approve…submit"), which explains why it survived. Only documentation is affected. No behaviour is wrong, so the severity is MINOR.

Evidence: my own static probe compares the baseline and head code and docs through `git show`. It needs no database.
```
$ python3 -I OUT/voters/C4-claude-1/probe.py SRC
BASE /proposals/{id}/approve calls: ['approve_proposal', 'submit_approved']
HEAD app.py mentions /proposals/.../approve: False
HEAD research_reads.approve owner calls: ['self.enrichment.approve', 'self.tasks.approve_proposal']; receipt task_id kw: absent (default)
HEAD research_reads.submit owner calls: ['self.enrichment.submit', 'self.tasks.submit_approved']; receipt task_id kw: ["result['task_id']"]
7cc96c9 docs/tasks.md:490: The protected approval POST saves the human approval and then acknowledges its one task. If an interruption occurs 
2b5c6a1 docs/tasks.md:492: The protected approval POST saves the human approval and then acknowledges its one task. If an interruption occurs 
```
The diff `7cc96c9..cf7247f -- docs/tasks.md` does not touch line 490/492. The S14 hunks change only the read ports (line 67) and the journey section (lines 685-691).

Suggested fix: change the paragraph so that it describes AC2 (approval only: an approval ID and no task) and then AC3 (submission of the saved approval: a task ID), each with its own request identity. An approval without a task stays visible with `allowed_actions` `["submit"]` after a restart.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-2

# Vote: C4 (voter claude-2)

**Vote:** REAL
**Severity:** MINOR (doc drift that misstates behaviour; REVIEW.md "MINOR: ... doc drift that misstates behaviour")

## Evidence
- `docs/tasks.md:490-492` (HEAD 2b5c6a1) describes the browser path: "`/proposals/ID` shows the immutable revision before a checked explicit approval action. The protected approval POST saves the human approval and then acknowledges its one task. If an interruption occurs between those commits, the original request identity permits a safe completion."
- At baseline 7cc96c9 this was true: `app.py` `POST /proposals/{id}/approve` called `approve_proposal` then `submit_approved` with the same `request_id` and redirected to `/tasks/{task_id}`.
- At HEAD that route is retired (contract AC14, S14-Q3). The A1 approval command AC2 (`ResearchReads.approve`, `research_reads.py:378-389`) calls only `enrichment.approve` / `tasks.approve_proposal` and returns a receipt with `task_id` None. Submission is a separate AC3 with its own `a1:submission:` request identity. So "acknowledges its one task" and "between those commits ... original request identity" both misstate HEAD behaviour.
- AC15 names `docs/tasks.md` explicitly for "separate approve and submit"; E35 requires the AC15 file to state that approve and submit are separate. The paragraph was not updated (the S14 diff to docs/tasks.md touches lines 67, 685-691 and 759 only). Round-1 C6 fixed `docs/user-guide.md` only, so this is a different, surviving instance, not a re-report.
- Input is real: tracked product documentation for the documented browser path. Impact is limited to documentation (the code is correct); hence MINOR.

Own probe (static, no DB), run from my directory:
```
PYTHONDONTWRITEBYTECODE=1 python3 -I OUT/voters/C4-claude-2/probe.py /Users/makinarocks/smi-h2/sources/review/8e5bb667354645a39f9d1a8917a77abd/tree
```
Literal output:
```
HEAD docs/tasks.md:492: The protected approval POST saves the human approval and then acknowledges its one task. If an interruption occurs between those commits, the original request i
HEAD ResearchReads.approve owner calls: ['self._reviewed', 'self.enrichment.approve', 'self.reviewer', 'self.tasks.approve_proposal']
HEAD app.py has /proposals/{id}/approve handler: False
BASE /proposals/{id}/approve calls approve_proposal: True | submit_approved: True | redirect /tasks: True
```

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-1

# C5 vote — claude-1

**Vote: REAL. Severity: MINOR** (REVIEW.md: "doc drift that misstates behaviour"). Input class: real (normal AC1 save then AR4; normal AR2 with `allowed_actions: ["approve"]`).

Requirement: AC14 asks for an A1 human checklist in `docs/client-review-checklist.md`; E38 says each documented step of the new A1 docs runs as written. S14-decided "checklist is not executed" defers execution, not the accuracy of its text.

Code facts:
- A normal AC1 save creates the proposal, so AR4 sets `pending_scope` null (`research_reads.py:305`, `smi_tasks/assistant/__init__.py:213`; docs/local-review.md: AR4 pending scope is "of an interrupted save"). The AR4 display schema (`catalogs.mjs:3222`) has no route, limits, spending basis or uncertainty at all, even for a pending scope. `openJourney` renders only those fields plus links. Checklist step 1 (`:46`) "Confirm that the journey view shows the exact query, subjects and window, the route description, the limits, the spending basis and the uncertainty codes" cannot pass; these are on `/proposals/{id}` (AR2).
- `research.mjs:319-326`: Approve starts `disabled`, and the click handler returns while the box is unchecked. No AC2 POST, so `research.reason.approval_confirmation_required` is never shown. Step 2 (`:47`) "try to approve without the confirmation and confirm the refusal text" cannot pass as written; the observable result is a disabled button.

Own probe (my own file, tracked Node DOM harness, no DB):
`cd OUT/voters/C5-claude-1 && node probe.mjs`
```
journey text has query/subject/from: false false false
journey has [data-route-description]: false
journey shows label research.field.limits: false
journey shows label research.field.spending_basis: false
journey shows label research.field.uncertainty: false
journey shows label research.field.search_query: false
journey proposal link: /proposals/11111111-1111-4111-8111-111111111111
scope review shows query: true route description: true
box checked: false button disabled: true
POSTs after unchecked click: 0
refusal text shown: false | status: ""
```
The positive control (the scope review shows the Korean query and the route description) shows that the probe renders. The journey view does not show these values.

Why MINOR and not higher: the product behaviour agrees with the contract (scope on AR2, confirmation required). Only the deferred human checklist text is wrong. A human reviewer gets wrong instructions in 2 of 5 A1 steps.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-2

# Vote: C5 (voter claude-2)

**Vote:** REAL
**Severity:** MINOR (documentation drift in a human checklist that the spec defers to S25/S35. It is not a build gate. No product behaviour is wrong.)

## Evidence
- Requirements: the contract (AC14) says "A short human browser checklist for A1 is added to `docs/client-review-checklist.md`". E38 says "Each documented command or step of the new A1 ... docs: runs once as written". AC1 "Saves a journey and its proposal". AR4 `pending_scope` is "the saved scope when the proposal is not saved, else null".
- `src/smi_review/research_reads.py:305`: `'pending_scope': _pending(...) if found['proposal'] is None else None`. After a normal save, AR4 therefore has no scope. The journey renderer (`research.mjs:415-441`) shows only the IDs, gap, synthetic choice, task, completion and links. The exact query, subjects, window, route description, limits, spending basis and uncertainty appear only on the scope review (`openProposal`, `research.mjs:264-302`).
- `research.mjs:321-325`: the approve button is created `disabled`. The click handler returns when the box is unchecked. The UI has no unconfirmed POST and no refusal text. Because of this, step 2 ("try to approve without the confirmation and confirm the refusal text") cannot produce its stated outcome. Compare S12 step 5: there the curation save really does refuse.
- Checklist `docs/client-review-checklist.md:46` (journey view shows the exact scope) and `:47` (refusal text) are both new in S14. The checklist was not executed, and the finding does not need it to be. The inaccuracy is in the text of the instructions.

Own probe (Node, real `research.mjs` + tracked test DOM, no DB):
```
cd OUT/voters/C5-claude-2 && node probe.mjs
journey view contains "사과 립스틱": false
journey view contains "brand-aster": false
journey view contains "2026-10-01": false
journey view contains "No external spend": false
journey view proposal link: /proposals/11111111-1111-4111-8111-111111111111
journey view text: "All proposalsEnrichment follow-up3333...Follow-up ID: ...Answer ID: ...Knowledge gap: Published information is missingSynthetic evidence included: NoProposal ID: 1111...Task: NoneCompletion: None..."
approve button disabled: true box checked: false
POSTs after unconfirmed click: 0
command status text: ""
scope review shows query: true
```
Input: the AR4 shape that `research_reads.journey()` emits after a completed AC1 save (`proposal_id` set, `pending_scope` null). This is a normal path, not synthetic input. It still stays MINOR because the issue is documentation only.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## Votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
