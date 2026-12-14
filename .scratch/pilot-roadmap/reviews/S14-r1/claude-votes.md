# S14 review round 1 — Claude blind votes

Head e4df64e208c4157cf53d07d525dbba5fc588088b; base 7cc96c9efbeb1ce9b158e8fead289be231c24490. Candidates: inputs/candidates.md (C1–C11, unchanged).
Each vote is from an independent fresh general-purpose subagent (no fork). Each one had only its candidate text (voters/candidates/Cn.md), the staged inputs, REVIEW.md, edge-case-catalog.md and templates/voter.md (brief: voters/BRIEF.md). No voter saw another vote.
Database runs were serialized through tools/dbq.sh, which calls dbtest_lock.sh --managed review. Probes and logs are in voters/<Cn>-<voter>/. All 22 votes have own_repro=true.

---

## C1 — claude-1

### C1 vote (voter claude-1)

Vote: REAL
Severity: MAJOR

Requirement: S14-G5 and the contract "Tool request identity" say the same tool + `request_id` with another target "is `conflict` and creates nothing". AC11 says a record of another campaign gives `tool_request_conflict` with no shortlist and no admission. Nothing in S14-decided.md or S14-constraints.md addresses concurrency.

Code: `src/smi_review/tools/__init__.py:256-259`. `_recommend` reads `campaign_reads.request_records` (its own connection, no lock) and then calls the owner. The owner deduplicates only per campaign, so the check and the write are not atomic across campaigns.

Own probe (`test_c1_vote.py` in this directory): separate `AgentTools` per thread, real F12 fixture, campaigns from public `start`. (1) A barrier at the owner call, not at `request_records`. (2) No patch at all: two threads released together, 5 attempts.
Command: `dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c $SRC/pyproject.toml -o pythonpath=$SRC/tests -o addopts='' -p no:cacheprovider -s -q --basetemp=$W/tmp $W/test_c1_vote.py` (run review-20261214131454-50400)
```
GATED results: [(False, 'generated', None), (False, 'generated', None)] rows: {'c': 2, 'n': 2}
GATED sequential retry on A after race: (True, None, 'conflict')
NATURAL attempt 0 [(False, 'generated', None), (False, 'generated', None)] campaigns holding R: 2
...attempts 1-4 identical...
NATURAL: both campaigns got a shortlist for one R in 5 of 5
2 passed, 1 warning in 5.10s
```
The unpatched run reproduces the bug every time. Two concurrent calls are enough; no forced scheduling is needed. The input is real: installed producers, no SQL tampering. There is a second effect. After the race, an exact retry of R on campaign A returns `conflict`, not `duplicate`. So the request identity is poisoned, which also breaks S14-G7 exact-retry replay.

Severity reason: the contract covers this input and it can be reached (parallel agent tool calls). It is not a BLOCKER: the sequential E69 path still passes and no data is lost.

---

## C1 — claude-2

### Vote: C1 (voter claude-2)

**Vote:** REAL. **Severity:** MAJOR.

**Requirement:** S14-G5 (binding): "the same request ID with a changed target is a conflict and creates nothing". Contract, Tool request identity: "the same tool and `request_id` with another target ... is `conflict` and creates nothing". AC11 says the same. The contract's mechanism (AC11: a `request_records` read before the owner call) is followed literally, but the G5 outcome fails under concurrency. `src/smi_review/tools/__init__.py:256-259`: the preflight is a separate read outside any lock. The owner deduplicates only per campaign (`schema.sql` `UNIQUE (campaign_id, request_id)` on `shortlist_revisions`), so nothing serialises two campaigns. S14-decided.md has no concurrency limit, and the sequential E69 does not cover this case.

**Evidence:** my own probe, `test_c1_probe.py` in this directory. It uses only public producers (`start`, `AgentTools.call`); SQL is used only for counts. It has three parts: a sequential control; a barrier at the owner entry, placed after both real preflights (the preflight itself is not patched); and 6 plain concurrent trials with no instrumentation.
```
dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" \
  -o addopts='' -p no:cacheprovider -s -q --basetemp="$W/tmp" "$W/test_c1_probe.py"     # run review-20261214131504-50960
sequential: generated conflict/tool_request_conflict {'c': 1, 'n': 1}
gated concurrent: ['generated', 'generated'] {'c': 2, 'n': 2}
plain trial 0 ['generated', 'generated'] {'c': 2, 'n': 2}
... (trials 1-5 identical)
plain trials with both campaigns holding R: 6 of 6
1 passed
```
(c = distinct campaigns that hold `tool:campaign.recommend:R` on a shortlist revision; n = revisions.)

**Reasoning:** The sequential case is correct (E69). Two concurrent calls with the same request_id and different campaigns both return `generated`, and both campaigns save a shortlist revision (with its admission) under one tool identity. The window is not narrow: 6 of 6 uninstrumented trials raced. So this is a reachable input that G5 and the contract cover, with a wrong result: MAJOR. Severity mitigations do not change the class: there is no transport yet (S14-Q1), and the trigger is a caller that reuses a request ID. G5 exists to protect against exactly that caller.


---

## C2 — claude-1

### C2 vote (voter claude-1)

Vote: REAL. Severity: MAJOR.

Reason: the owner always stores `scope_version` as text (`src/smi_tasks/schema.sql:37` is `scope_version text NOT NULL`, and `src/smi_tasks/store.py:326` writes `'assistant-offline-v1'`). AR2 passes it through unchanged (`research_reads.py:170`). But `RESEARCH_DISPLAY.proposal.scope_version` is `COUNT` (`catalogs.mjs:3101`), so every real proposal shows the scope version as "This value cannot be read." The task schema shows the same column as `DATA` (`catalogs.mjs:2669`). Findings: `support_facts` (`smi_assistant/answers.py:35`) copies each observed assertion/interpretation `value` unchanged. `author_account` values are account-key objects (all ingestion adapters), and brand/product mention interpretation values are objects (`claim['value']['brand_id']`, `graph/store.py:239`). The scalar-only `VALUE` leaf labels these governed values unreadable. This breaks AC2/AC4 display intent and AC14 (the unreadable text is only for a damaged or wrong-type value). The client fixture hides the problem by using `scope_version: 1` (`tests/client/research.test.mjs:47`). The input is real owner output, not a SQL tamper. Nothing in S14-decided.md or S14-constraints.md covers it.

Evidence (own probes, in this directory):
```
$ dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest ... test_c2_probe.py   # run review-20261214131616-56471
C2 AR2 scope_version: "assistant-offline-v1" str
C2 AR5 finding value types: []          (this fixture's answer selected no findings)
1 passed
$ node probe.mjs   # researchDisplayAt on the production RESEARCH_DISPLAY leaves
AR2 scope_version "assistant-offline-v1" en -> This value cannot be read.
AR2 scope_version "assistant-offline-v1" ko -> 이 값을 읽을 수 없습니다.
AR2 scope_version 1 en -> 1
AR5 finding value {"platform":"tiktok","namespace":"public","kind":"account","native_id":"a1-creator"} en -> This value cannot be read.
AR5 finding value {"brand_id":"brand-aster"} en -> This value cannot be read.
AR5 finding value "Aster Velvet 12" en -> Aster Velvet 12
```
Instance 1 is confirmed end to end: a real AR2 value goes through the production display leaf. For instance 2, I confirmed the display path with my own probe and the producer path by reading the code. My database fixture did not produce an object finding, so the claim that AR5 returns an object value depends on the hunter's run (review-20261214112709-31797) and on the code path given above. Instance 1 alone is enough for MAJOR: it is a wrong result on every reachable proposal.


---

## C2 — claude-2

### C2 vote (voter claude-2)

Vote: REAL. Severity: MAJOR.

Why: the only proposal producer stores the text `assistant-offline-v1` (`src/smi_tasks/store.py:316,325-326`, column `scope_version text`). AR2 passes it unchanged (`proposals.py:232`, `research_reads.py:170`). `RESEARCH_DISPLAY.proposal` declares `scope_version: COUNT` (`catalogs.mjs:3101`), and `count` accepts only safe integers, so every real proposal shows "This value cannot be read" in the scope review (`research.mjs` renders each PROPOSAL field). The contract defines the A1 unreadable value only for a stored value of a wrong type (contract line 36); here the owner value is valid. The client fixture hides this with `scope_version: 1` (`tests/client/research.test.mjs:47`). Instance 2 also holds: `VALUE` accepts only string/number/boolean, while observed `author_account` assertions carry an account-key object (`html_fixture.py:71`, `json_fixture.py:51`, `tiktok_web.py:430`). `answers.py:35` offers every observed assertion as a selectable fact, so AR5 can return such a value (AC4: "the governed values that `KnowledgeAssistant.read` returns"). Instance 2 alone would be closer to MINOR or a product decision on how to show an object without raw JSON (AC14). Instance 1 hits every saved proposal on the normal path, so the finding is MAJOR: a wrong result on a reachable input that the contract covers. It is not in S14-decided.md or S14-constraints.md.

Own reproduction (real AR2 from the actual route, no SQL tamper):
```
$ tools/dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$W/tmp" "$W/test_c2_probe.py"
managed run review-20261214131702-61449
AR2 status: 200 scope_version: 'assistant-offline-v1' str
1 passed
$ node $W/probe.mjs     # researchDisplayAt(RESEARCH_DISPLAY.proposal, <that AR2 data>, [...]) and an object finding value
en AR2 scope_version "assistant-offline-v1" -> This value cannot be read.
en AR2 route_version "offline-fixture-v1" -> offline-fixture-v1
en object finding value -> (Support ID: x; Kind: Observed source statement; Value: This value cannot be read.)
ko AR2 scope_version "assistant-offline-v1" -> 이 값을 읽을 수 없습니다.
ko object finding value -> (근거 ID: x; 유형: 관측된 주장; 값: 이 값을 읽을 수 없습니다.)
```
($W = this work dir. The object value in the Node probe has the producer shape {kind, platform, namespace, native_id}. I did not run an end-to-end DB check that the model selects that support; I show that it is reachable from the code only.)


---

## C3 — claude-1

### Vote: C3 (voter claude-1)

**Vote:** REAL
**Severity:** MINOR

**Evidence**
- Contract AC14: "The open A1 views revalidate through the shared S04 freshness utility." docs/local-review.md:269 names the proposal list as part of the A1 screen. docs/local-review.md:646 says "The open views revalidate through the shared freshness utility." Neither text excludes the list.
- research.mjs:225-260 `openList` calls `api.read` once, and again only on a next-page click. It never calls `freshness.open`. The module docstring (line 17) names only "the scope review, the enrichment context and the follow-up", so the code leaves the list out on its own. No decided item or constraint covers this.
- My probe mounts the production `mountResearch` with the test DOM, the real `createFreshness` and the fixture clock. It changes the server to approved plus task, then sends focus and `smi:navigation` and advances 60 s. The proposal detail view is the control. Command: `cd SRC && node C3-claude-1/probe.mjs`
```
proposals initial: GETs 1 | Approval state: No approval yet
proposals after approve+submit, focus, navigation, 60s: GETs 1 | Approval state: No approval yet | task links: 0
proposal initial: GETs 1 | Approval state: No approval yet
proposal after approve+submit, focus, navigation, 60s: GETs 4 | Approval state: Approval recorded | task links: 1
```
**Why MINOR and not MAJOR**
- The stale values are source-free AR1 fields (approval flag, task_id). No governed or withdrawn value stays on screen.
- The spec's freshness obligation is "use the shared S04 freshness utility rather than a screen-specific revalidation scheme". Its acceptance (S14-spec:76) is about a source-dependent view and removal on revalidation. The list has no bespoke scheme and holds no source-dependent value, so the spec acceptance still passes.
- A reload or opening the detail view (which revalidates) shows the current state. The same load-once pattern exists in the T1 task list (tasks.mjs openList).
- So this is a contract and doc wording gap on a low-impact path, not a wrong governed result.


---

## C3 — claude-2

### Vote: C3 (voter claude-2)

**Vote: REAL. Severity: MAJOR.**

Requirement: the contract AC14 says "The open A1 views revalidate through the shared S04 freshness utility." The list is one of the four A1 views: `VIEWS` in research.mjs:36 has `proposals`, and docs/local-review.md:269 says the A1 screen is the "proposal list, scope review, approval, submission and the journey". Spec line 42 also says to "use the shared S04 freshness utility". Nothing in S14-decided.md or S14-constraints.md exempts the list.

Code: `openList` (research.mjs:225-261) calls `api.read` directly, on mount and on a next-page click only. It never calls `freshness.open`. The other three views use `openRead`, which does call `freshness.open`. The module docstring (lines 16-17) names only those three views, so the omission is visible but has no recorded basis. The AR1 client test (research.test.mjs:587) checks only the first rows and cursor paging.

Own reproduction: `$W/probe.mjs`, run from SRC with `node $W/probe.mjs`. It mounts the production `mountResearch` with the real `createFreshness`, `createApi` and the test DOM and clock. After the first read it switches the server to "approved", then dispatches `focus`, ticks 60 s and dispatches `smi:navigation`. The AR2 review is the control:
```
proposals initial: GETs 1 approval_state not_approved
proposals after server approval + focus + 60s + navigation: GETs 1 approval_state not_approved
proposal initial: GETs 1 approval_state not_approved
proposal after server approval + focus + 60s + navigation: GETs 5 approval_state approved
```
The open list never reads again. Its approval state and task link stay stale until the page reloads. The AR2 view refreshes under the same events.

Why MAJOR and not BLOCKER or MINOR:
- It is reachable on normal input. Keep /proposals open, then approve or submit in another tab, or let a task start.
- The contract covers this view, and the result is wrong: stale state.
- AR1 is source-free, so no governed or withdrawn source value stays on screen. The spec acceptance test (spec line 76, a source-dependent view) still passes. So this is not a BLOCKER.

Counter-reading I weighed: older source-free list pages (tasks.mjs:183, workspace.mjs:192, decision-briefs.mjs:456) also load once without freshness. But AC14 says "the open A1 views", and S14 applies freshness to the source-free AR2, AR3 and AR4 views. So that precedent does not exempt AR1.

---

## C4 — claude-1

### C4 vote (voter claude-1)

**Vote:** REAL. **Severity:** MINOR (reachable input, wrong reason code only; both responses are 409 `conflict`, retry `new-human-request`, and nothing is written. The order is the same at base, but S14 adds the AC5 promise and the docs/docstring text).

**Requirement:** contract AC5: "A changed body or target with the same request ID is 409 with the owner conflict reason (`approval_request_conflict`, `task_request_conflict`)". docs/tasks.md:689: "Then the owner looks for a saved row of the request ... Only then come the checks of the new request against the digest and the saved approval (`proposal_scope_conflict`, `proposal_approval_required`) ... a changed body keeps its conflict." The docstrings of `approve_proposal`/`submit_approved` (store.py:414-419, 458-463) give the same order. The code does not follow it: store.py:433 checks the digest before `prior`, and store.py:486-489 check approval existence and digest before `by_request`. AC7/AC12 `proposal_scope_conflict` cases use a new request ID, so they do not conflict with this reading.

**Own reproduction** (supplied proposal, public owner calls only, no SQL tampering):
`dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c $SRC/pyproject.toml -o pythonpath=$SRC/tests -o addopts='' -p no:cacheprovider -s -q --basetemp=$W/tmp $W/test_c4_probe.py` (run review-20261214131724-63543)
```
AC2 first approved
AC2 exact retry ('ok', {'status': 'duplicate', 'approval_id': '4fd9655e-...'})
AC2 same R, changed digest ('err', 'proposal_scope_conflict')
AC3 first accepted
AC3 exact retry ('ok', {'status': 'duplicate', 'task_id': '2e77fcbb-...'})
AC3 same R, changed digest ('err', 'proposal_scope_conflict')
AC3 same R, other approval_id ('err', 'proposal_approval_required')
tasks 1
1 passed
```
Expected per AC5 and the docs: `approval_request_conflict` (AC2) and `task_request_conflict` (AC3) for the three changed-body replays. The journey path and `enrichment.submit` go through the same owner methods, so they inherit this.


---

## C4 — claude-2

### C4 vote (voter claude-2)

Vote: REAL
Severity: MINOR

Evidence:
- Requirement: contract AC5 says "A changed body or target with the same request ID is 409 with the owner conflict reason (`assistant_enrichment_request_conflict`, `approval_request_conflict`, `task_request_conflict`)". docs/tasks.md:689 (added in S14) says the owner first looks for the saved row of the request, and "Only then come the checks of the new request against the digest and the saved approval (`proposal_scope_conflict`, `proposal_approval_required`) ... a changed body keeps its conflict". The head docstrings of store.py:413 and :460 state the same order.
- Code: src/smi_tasks/store.py:433 checks `proposal['scope_digest'] != scope_digest` before the `prior` request comparison at :435. In `submit_approved`, :483-:486 check approval existence and digest before the `by_request` digest comparison at :487-:489. So the code contradicts its own docstring and the docs.
- My own probe goes through the real A1 routes. It uses a journey saved by AC1, then an approval and a task saved under request IDs A and S. Probe: voters/C4-claude-2/test_c4_probe.py. Command: `tools/dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c $SRC/pyproject.toml -o pythonpath=$SRC/tests -o addopts='' -p no:cacheprovider -s -q --basetemp=$W/tmp $W/test_c4_probe.py` (managed run review-20261214131642-59499, exit 0). Output:
```
AC2 first 200 approved
AC2 same request, changed scope_digest -> 409 ('conflict', 'proposal_scope_conflict')
rows unchanged True
AC3 first 200 accepted
AC3 same request, changed scope_digest -> 409 ('conflict', 'proposal_scope_conflict')
AC3 same request, changed approval_id -> 409 ('conflict', 'proposal_approval_required')
AC3 exact retry -> 200 duplicate
rows unchanged True tasks 1
```
- The input is real: a client can retry a saved request ID with a changed body through public parsers and saved rows, and no SQL tampering is needed. A changed body under the same request gets the new-work reason, not `approval_request_conflict` / `task_request_conflict`.
- Severity is MINOR:
  - The HTTP status stays 409 `conflict` with retry `new-human-request`.
  - No row is written and the exact retry stays `duplicate`, so data and the user action are not affected.
  - Only the reason string is wrong, and the new S14 docs and docstrings misstate the order.
  - The ordering is the same at base, but S14 adds the AC5 promise and the order text.
  - The tool `enrichment.submit` calls the same `submit_approved`, so it shares this defect.


---

## C5 — claude-1

### C5 vote (voter claude-1)

Vote: PRODUCT DECISION
Severity (if real): BLOCKER (under reading B, the AC14 sentence "No element text holds a raw code or JSON" fails on every new journey)

Behaviour reproduces as claimed. The owner (`src/smi_tasks/assistant/__init__.py:134`, the same template at base line 104) stores the purpose `Investigate assistant knowledge gap: <gap>`. `RESEARCH_DISPLAY` declares `list.purpose`, `proposal.purpose` and `journey.pending_scope.purpose` as DATA (`catalogs.mjs:3097/3100/3118`), and DATA shows the stored string unchanged (`catalogs.mjs:2744-2745`). EN and KO both show the English sentence with the snake_case gap code. The input is real: `tests/test_research_reads.py:86` asserts this purpose for a journey created through AC1.

Why PRODUCT DECISION and not REAL: the contract does not settle whether the raw-code rule covers a stored free-text field.
- Reading A (NOT REAL): AC14's rule is about coded leaves. "Each code of each closed list ... has a catalog text ... No element text holds a raw code" means that no coded value shows as its code. `purpose` is a stored human-text scope field. AR2 says "cut at 1,000 code points", and E18/E19 fill it with 1,000 U+0001 characters. A supplied proposal's purpose is typed by a person. A substring rule cannot hold for free text: a typed purpose "fill the gap" contains the intent code `fill`. The `RESEARCH_DISPLAY` docstring classes DATA as "human text". At base, the legacy pages show the same string.
- Reading B (REAL): the owner puts a closed-list code (gap) into a text field on every journey, and AC14/E45 say "no code token in any element text". So the system leaks a raw code into both locales. The fix is in the owner template, or the screen shows the purpose through GAP. The contract does not say which.
The owner must decide whether an owner-generated purpose has to be localized/code-free (and whether changing the stored template, which is part of the approved scope digest, is in S14 scope).

Own reproduction (pure Node, catalogs + i18n at head; the template is read from the owner source):
cmd: cd SRC && node .../voters/C5-claude-1/probe.mjs   (full 25 lines in probe.log)
  producer template: "Investigate assistant knowledge gap: {gap}"
  en list.purpose codes=[] rawGap=true | Investigate assistant knowledge gap: missing_published_information
  en proposal.purpose codes=[] rawGap=true | Investigate assistant knowledge gap: missing_published_information
  en journey.pending_scope.purpose codes=[] rawGap=true | Investigate assistant knowledge gap: missing_published_information
  ko list.purpose codes=[] rawGap=true | Investigate assistant knowledge gap: stale_published_information
  ko proposal.purpose codes=[] rawGap=true | Investigate assistant knowledge gap: ambiguous_question_requires_explicit_scope
  ko journey.pending_scope.purpose codes=[] rawGap=true | Investigate assistant knowledge gap: published_support_unavailable
(Each of the 4 gap codes x 3 leaves x 2 locales: rawGap=true, codes=[] -> the display treats it as data, not as a code.)


---

## C5 — claude-2

### Vote: C5 (voter claude-2)

Vote: REAL. Severity: BLOCKER.

The AC14 sentence is absolute: "No element text holds a raw code or JSON." E45 also says "no code token in any element text", and gap is one of the closed lists that AC14 itself names. The journey owner (`src/smi_tasks/assistant/__init__.py:134`) stores the purpose `Investigate assistant knowledge gap: {gap}` for every journey proposal. AR2 passes it through unchanged: `tests/test_research_reads.py:86` asserts this exact value on a normal AC1 journey. `RESEARCH_DISPLAY` marks purpose as `DATA` in `list`, `proposal` and `journey.pending_scope` (`catalogs.mjs:3097`, `:3100`, `:3118`). `display()` returns `String(value)` with `codes: []` (`catalogs.mjs:2744-2745`). So the A1 list, the scope review and the pending scope all show the English template and the snake_case gap code in both EN and KO. The separate `gap` leaf on the same screen is localized, so the screen shows the same gap twice: once as catalog text and once as a raw code. This is real producer data on every saved journey, not synthetic input. It is not in S14-decided.md or S14-constraints.md. The screen is new in S14, so it is not pre-existing.

Counter-reading (why this is not PRODUCT DECISION): one could say purpose is open stored text ("human text" in the schema comment), which `DATA` shows verbatim. But for a journey, the purpose is not human text. The owner builds it from a closed-list code. The contract does not list purpose with the open-set `data` leaves (AC14 names only `references`, `profile_url` and `native_id`). And no reading of AC14 allows a gap code token in element text.

Evidence (own probe, which reads the template from the producer source and renders through the real `researchDisplayAt` and EN/KO catalogs):
Command: `cd SRC && node .../voters/C5-claude-2/probe.mjs` (log: `.../voters/C5-claude-2/probe.log`)
```
template: "Investigate assistant knowledge gap: {gap}" gaps: 4
en list="Investigate assistant knowledge gap: missing_published_information" proposal="Investigate assistant knowledge gap: missing_published_information" pending="Investigate assistant knowledge gap: missing_published_information" gapLeaf="Published information is missing"
ko list="Investigate assistant knowledge gap: missing_published_information" proposal="Investigate assistant knowledge gap: missing_published_information" pending="Investigate assistant knowledge gap: missing_published_information" gapLeaf="게시된 정보가 없습니다"
leaf renders holding a raw gap code: 24 of 24
```
All 4 gap codes × 3 purpose leaves × 2 locales show the raw code. On the same screen, the `gap` leaf shows localized catalog text.
Severity: BLOCKER by REVIEW.md ("an acceptance criterion fails"), because the explicit AC14 clause fails on the normal path. If the owner reads purpose as open `DATA`, the lowest fair severity is MAJOR (a wrong result on a reachable input that the contract covers).


---

## C6 — claude-1

### C6 vote (voter claude-1)

Vote: REAL
Severity: MINOR

Reasoning: AC1 (contract) requires `AssistantEnrichment.approve` to record approval only and create no task, and a new `submit` to create the task. The S14 diff changes `docs/tasks.md` and `docs/local-review.md` (AC15) but not `docs/user-guide.md`. docs/README.md:3 calls the user guide the "complete user and operator guide" with "the exact steps to run". CLAUDE.md says docs must match the current implementation. AC15's list does not name user-guide.md, but it does not exempt it. At base, the guide was correct: base `approve` (7cc96c9:src/smi_tasks/assistant/__init__.py:146-147) called both `approve_proposal` and `submit_approved`. So S14 caused this drift. It is not in S14-decided.md or S14-constraints.md. REVIEW.md: MINOR = "doc drift that misstates behaviour". The drift is not on the governed path: the A1 UI itself has a separate approve step and submit step. So MAJOR is not justified.

Evidence (my own static probe, stdlib only, no DB):
Command: `cd $W && PYTHONDONTWRITEBYTECODE=1 python3 -B $W/probe.py` (W = this vote directory; probe.log holds the output). The probe uses AST to find the owner calls in `approve`/`submit`, the dictionary keys of `ResearchReads.journey` (AR4), and the guide lines. It also does a `git diff --stat` of user-guide.md for base..head.
```
approve owner calls: ['approve_proposal']
submit owner calls : ['submit_approved']
AR4 scope/proposer keys present: ['completion', 'journey_id', 'pending_scope', 'proposal_id', 'task'] | proposer False | scope_digest False
guide:681: 5. ... Approve as the actual configured human. Record `approval_id` and the `task_id` that the system queues immediately. ...
guide:686: `AssistantEnrichment(assistant, tasks)` supplies `context`, `propose`, `read` and `approve`. ...
guide:679: 3. ... `/assistant-enrichments/JOURNEY_ID` shows the exact immutable scope and the actual automation proposer. ...
user-guide.md changed in S14 diff: False
```
- Line 681: after approval there is no task_id. The guide has no step that calls AC3/submit, so step 6 ("invoke the worker for that exact task") has no task to run.
- Line 686: the guide lists `approve` but not the new `submit`. It also says approve "uses the stored approval and submission owners", which is false at head.
- Line 679: AR4 (research_reads.py `journey`) returns no proposer and no scope fields after the proposal is saved (`pending_scope` is only for an unsaved proposal). research.mjs openJourney shows only a link to `/proposals/{id}`, where the scope and proposer appear in AR2.


---

## C6 — claude-2

### C6 vote (voter claude-2)

Vote: REAL. Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour").

Evidence:
- `docs/user-guide.md` is unchanged in the S14 diff (the diff touches only architecture, client-review-checklist, local-review, source-integrations and tasks). At base, `approve` called `approve_proposal` and then `submit_approved` (base `src/smi_tasks/assistant/__init__.py:146-148`), so the base guide was accurate. S14 split them (contract AC1: "`approve` ... records only the approval ... It creates no task"; a new `submit`). The guide now describes the retired combined journey.
- The guide is the primary operator manual (`docs/README.md:3`), and CLAUDE.md says to keep docs/ aligned with the implementation. AC15/E37 do not list user-guide.md, and the E37 grep pattern does not match "approval and submission". So the contract's own checks did not catch it. This does not make the text accurate.
- Own probe: it runs the real head `AssistantEnrichment.approve` and `ResearchReads.journey` (AR4) with fake owners and no DB. Command (venv in my work dir; SRC stayed clean):
  `cd SRC && UV_PROJECT_ENVIRONMENT=$W/venv PYTHONDONTWRITEBYTECODE=1 uv run --offline --locked --no-dev python -B $W/probe.py`
```
head approve -> task_id in result: None | task: None | status: approved
owner calls: ['approve_proposal']
AR4 keys: ['answer_href', 'answer_id', 'completion', 'gap', 'include_synthetic', 'journey_id', 'later_question_href', 'pending_scope', 'proposal_id', 'task']
AR4 has scope/proposer: False
guide:679: ... `/assistant-enrichments/JOURNEY_ID` shows the exact immutable scope and the actual automation proposer. ...
guide:681: 5. ... Approve as the actual configured human. Record `approval_id` and the `task_id` that the system queues immediately. ...
guide:686: `AssistantEnrichment(assistant, tasks)` supplies `context`, `propose`, `read` and `approve`. ... `approve(...)` uses the stored approval and submission owners ...
```
- Line 681 / step 6: an operator who follows the guide gets an approved, unsubmitted proposal and no task_id. The separate AC3 submit is the step that is missing. Line 686 omits `submit` and still says that `approve` uses the submission owner.
- Line 679: AR4 returns no scope or proposer after the save, and `research.mjs` `openJourney` renders only the AR4 fields plus a link to `/proposals/{id}`. Only that link shows the scope and proposer. This instance is weaker, but it is still inaccurate.
- Not decided: S14-decided.md and S14-constraints.md do not mention the user guide. The drift is reachable because it is the documented browser and Python workflow. No data is wrong, and the in-app UI shows the separate submit action, so the severity is MINOR.


---

## C7 — claude-1

### C7 vote (voter claude-1)

Vote: REAL. Severity: MINOR. The input is synthetic: only an SQL tamper can put a 5,000-digit integer in `proposal_body`.

Why: at e4df64e, `src/smi_tasks/assistant/__init__.py:85` (`context`) runs `SELECT *` on the connection's default JSON loader. `_row` (lines 155-162) avoids that loader: "stored JSON is decoded tolerantly", using `set_json_loads(tolerant_loads, cursor)`. Contract C3.7 rows E28/E72 need "no exception in the driver, loader or projection" for a 5,000-digit stored integer. Contract line 36 defines "a number out of range" as the A1 unreadable value. E29 makes `proposal_body` damage readable through the journey path. AR3 never shows `proposal_body`, but one such row still makes AR3 fail with 503. AR4 reads the same row with 200. At base, `read` also used the default loader, so the problem is PRE-EXISTING. The new `_row`/`context` split at head adds the AR3/AR4 inconsistency. Nothing in S14-decided.md or S14-constraints.md covers this.

My own probe: `voters/C7-claude-1/test_c7_probe.py`. It saves a linked journey through AC1, tampers `proposal_body` to `{"purpose": <N digits>}` and reads AR3 and AR4.
Command: `tools/dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$S/pyproject.toml" -o pythonpath="$S/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$W/tmp" "$W/test_c7_probe.py"` (run review-20261214131731-64478, exit 0)
```
BASE AR3 200 1
AR3 pos5000 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
AR4 pos5000 200 None linked proposal_id True
AR3 neg5000 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
AR4 neg5000 200 None linked proposal_id True
AR3 pos4300 200 None
AR4 pos4300 200 None linked proposal_id True
context direct ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use
```
Severity: no real caller or user path can write this value; only SQL can. REVIEW.md says synthetic-only findings are MINOR at most.


---

## C7 — claude-2

### C7 vote (voter claude-2)

**Vote:** REAL
**Severity:** MINOR (the input is synthetic: only an SQL tamper can store a 5,000-digit integer in `proposal_body`. Under REVIEW.md, synthetic input is MINOR at most.)

**Why:** This change adds `_row` (`src/smi_tasks/assistant/__init__.py:156-163`), which decodes `proposal_body` with `tolerant_loads`. AR4 (`read`) and `propose` use it. The rewritten `context` (line 85) runs `SELECT *` through a plain `connection.execute`, so the driver decodes `proposal_body` with the default `json.loads`. Python's 4,300-digit limit on int conversion then raises `ValueError`, and AR3 returns 503. Two rules say this read must still return: catalog C3.7 item 7 ("for each read that decodes stored JSON ... integers of 5000 digits ... nothing raises at the driver decode") and contract E28/E29 ("no exception in the driver, loader or projection"). AR3 does not even show `proposal_body` for a linked journey. It returns `pending_scope` only while `proposal` is None. The decided list and the constraints do not cover this. The "PRE-EXISTING" tag does not change the vote: this change rewrote `context`, and it fixed the same class only in `_row`.

**Own reproduction:** I wrote my own probe, `C7-claude-2/test_c7_probe.py`. It sets up a linked journey with `saved_journey` and `enrich`, then tampers `proposal_body` to `{"purpose": <N digits>}`. It then calls AR3 (`/answers/{id}/enrichments?synthetic=true`), AR4, and `journey.context(...)` directly.
Command:
`VO/tools/dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests $SRC/src" -o addopts='' -p no:cacheprovider -s -q --basetemp="$W/tmp" "$W/test_c7_probe.py"`
Managed run: review-20261214131649-60172, exit 0. Output:
```
setup enrich 200 linked proposal_id set: True
AR3 untampered 200 journeys 1
pos5000 AR3 503 unavailable | AR4 200 None
pos5000 context() ValueError Exceeds the limit (4300 digits) for integer string conversion: value h
neg5000 AR3 503 unavailable | AR4 200 None
neg5000 context() ValueError Exceeds the limit (4300 digits) for integer string conversion: value h
pos4300 AR3 200 None | AR4 200 None
pos4300 context() ok
restored AR3 200
```
The 4,300-digit control passes and AR4 on the same row returns 200. Only the loader that `context` uses fails. The fix is to read the rows through a cursor with `set_json_loads(tolerant_loads, cursor)`, as `_row` does.


---

## C8 — claude-1

### C8 vote (voter claude-1)

Vote: REAL. Severity: MINOR. The input is synthetic: only an SQL edit can store an out-of-range `created_at`.

Why: AR1 (contract l.17) says the `cursor` comes "from `next_cursor`". The module says a stored value never makes the read raise (proposals.py:1-8). Its time rule says an out-of-range time "reads as null" (proposals.py:39-47; E30 asks for the same on `approved_at`). On the first page, `page()` reads `created_at` through `readable_time` and returns null. It then gives that proposal's ID as `next_cursor`. The cursor lookup at proposals.py:254 is `SELECT created_at ...`, which loads the raw time into Python. When psycopg decodes year 10000 or infinity, it raises DataError, and the reply is 503. So a cursor that the server issued itself stops the paging. AR2 of the same row still returns 200. This path is new in S14: proposals.py does not exist at base. Nothing in S14-decided.md or S14-constraints.md covers it.

Own probe: /Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-vote/voters/C8-claude-1/test_c8_probe.py. It saves 3 proposals, tampers the middle one so it sorts newest, and calls AR1 with limit=1. It then follows that page's `next_cursor` and also calls AR2. A valid time is the control.
Command: `dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$W/tmp" "$W/test_c8_probe.py"` (managed run review-20261214131717-62718, 1 passed; the run only observes and asserts nothing)
```text
C8 10000-06-01 00:00:00+00 page1 200 [(True, None)] next_cursor==damaged True
C8 10000-06-01 00:00:00+00 page2 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
C8 10000-06-01 00:00:00+00 AR2 200
C8 infinity page1 200 [(True, None)] next_cursor==damaged True
C8 infinity page2 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
C8 infinity AR2 200
C8 2026-11-01 00:00:00+00 page1 200 [(False, '2026-12-14T04:17:21.210944+00:00')] next_cursor==damaged False
C8 2026-11-01 00:00:00+00 page2 200 None
C8 2026-11-01 00:00:00+00 AR2 200
```
Severity reason: REVIEW.md says a finding on synthetic input is MINOR at most. Also, the 503 asks the client to retry the same read ('same-read'), so the client can never reach the remaining pages.

---

## C8 — claude-2

### C8 vote (voter claude-2)

Vote: REAL. Severity: MINOR (synthetic input: only SQL can store a year-10000 or infinity `created_at`).

Requirement: `src/smi_tasks/proposals.py:1-7` says both reads (AR1 page and AR2) "never raise for a stored value", and `:37-45` says a stored time outside 0002-01-01..9999-12-30 "reads as null". `src/smi_tasks/AGENTS.md:28` repeats "never an exception". AR1 (contract l.17) pages with the `next_cursor` it returns. At `proposals.py:254` the cursor lookup runs `SELECT created_at ...` without `readable_time` and passes the decoded Python value into the keyset predicate. psycopg cannot load the out-of-range value, so the next request fails.

Own probe: `$WORK/test_c8_probe.py`. It saves 2 supplied proposals and tampers the newer one's `created_at`. It then follows the real `next_cursor` from `GET /proposals?limit=1`, not a hand-picked ID. It also calls the owner `proposal_page` directly.
Command: `dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c $SRC/pyproject.toml -o pythonpath=$SRC/tests -o addopts='' -p no:cacheprovider -s -q --basetemp=$WORK/tmp $WORK/test_c8_probe.py` (run review-20261214131655-60800, exit 0, 2 passed)
```text
STAMP 10000-01-01 00:00:00+00 PAGE1 200 [(True, None)] next_cursor==damaged True
STAMP 10000-01-01 00:00:00+00 PAGE2 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} older reachable False
STAMP 10000-01-01 00:00:00+00 AR2 200 None
STAMP 10000-01-01 00:00:00+00 OWNER DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
STAMP infinity PAGE1 200 [(True, None)] next_cursor==damaged True
STAMP infinity PAGE2 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} older reachable False
STAMP infinity AR2 200 None
STAMP infinity OWNER DataError timestamp too large (after year 10K): 'infinity'
```
Reading: on page 1, AR1 shows the damaged item with `created_at` null (tolerant) and returns its ID as `next_cursor`. Following that cursor gives a 503 `unavailable`, which asks the client to retry the same read. Every retry fails, so no older proposal can be reached by paging. AR2 of the same row is 200. The behaviour contradicts the module's own documented never-raise and time-as-null rule, and it is reachable through the documented AR1 flow.

Why only MINOR: no owner path writes such a time. The input is synthetic (SQL tamper, the E28/E30 class). The decided list does not cover it, and the code at the base has no `proposals.py` (new code).


---

## C9 — claude-1

### C9 vote (voter claude-1)

**Vote:** REAL
**Severity:** MINOR. The input is synthetic: an SQL tamper of `enrichment_proposals.scope`/`limits`. No documented caller path writes these values.

**Why.** At e4df64e, `_intact` (`src/smi_tasks/proposals.py:190-206`) checks only `SCOPE_FIELDS` (lines 208-209). That tuple has no `discovery` key. But `store.py:186/278/307` writes `scope['discovery']`, and `worker.py:340-342` runs it, so it is part of the executable scope. `_limit` (line 140) accepts any int from 0 to 2**53-1. `OfflineRoute.validate` (`contracts.py:74-80`) accepts only 1-100, or 1-10,485,760 for bytes. The project's own documents say more than the code does:
- `docs/tasks.md:67`: "`intact` is false when any value of the executable scope is unreadable".
- `src/smi_tasks/AGENTS.md:28`: "a number out of range ... sets `intact` false".
- The `_intact` docstring: "every executable scope, limit ... value is readable".
- Contract AC5: an unreadable stored scope or limits value gives 409 `proposal_input_changed` and no row.

Instead, AC2 writes an approval row. AC3 then admits a task (`discovery=[]`), or returns 503 `unavailable` or 400 `invalid_request` with reason null, not the 409.

**The other reading** (why I do not vote PRODUCT DECISION):
- AC5 says the gate reads "through the AR2 projection", and the AR2 field list has no `discovery`. On that strict reading, the discovery case is outside AC5.
- "Out of range" could mean the generic JSON count range, not the route range.
- But the owner docs and the docstring above say "executable scope". The code does not meet them, so this is at least MINOR doc drift.

**Own reproduction.** I wrote my own probe, `C9-claude-1/test_c9_probe.py`. It saves a journey proposal through AC1, tampers it with SQL, then calls AR2, AC2 and AC3. I ran it with `dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c $SRC/pyproject.toml -o pythonpath=$SRC/tests -o addopts='' -p no:cacheprovider -s -q --basetemp=$W/tmp $W/test_c9_probe.py` (run review-20261214131805-67405; 5 passed). Output:
```
discovery=[]: AR2 200 allowed_actions ['approve']
discovery=[]: AC2 200 approved error None
discovery=[]: AC3 200 accepted error None
discovery=[]: tasks 1
discovery=5001digits: AR2 200 allowed_actions ['approve']
discovery=5001digits: AC2 200 approved error None
discovery=5001digits: AC3 503 None error ('unavailable', None)
max_requests=0: AR2 200 allowed_actions ['approve']
max_requests=0: AC2 200 approved error None
max_requests=0: AC3 400 None error ('invalid_request', None)
max_bytes=10485761: AC2 200 approved error None
max_bytes=10485761: AC3 400 None error ('invalid_request', None)
control max_records=1e400: AR2 200 allowed_actions []
control max_records=1e400: AC2 409 None error proposal_input_changed
```
The control case shows the gate does refuse a number it cannot read. It does not refuse a damaged `discovery` or a limit outside the route range. The approval rows were written in each case. This is not in S14-decided.md or S14-constraints.md.

---

## C9 — claude-2

### C9 vote (voter claude-2)

**Vote:** REAL
**Severity:** MINOR (it reproduces only on SQL-tampered rows, so it is synthetic-only; the worker still stops the task before any run)

**Requirement:** Contract AC5 says: "A proposal with an unreadable or missing stored scope or limits value gives 409 `proposal_input_changed` and no row." The A1 unreadable value is defined as "a wrong type, a number out of range or nesting that the reader refuses". The `_intact` docstring (proposals.py:190) says "every executable scope, limit ... value is readable". `smi_tasks/AGENTS.md:28` says "a number out of range reads as unreadable and sets `intact` false".

**Code:** `SCOPE_FIELDS` (proposals.py:205) does not include `discovery`, which is the stored executable key that `save_proposal` writes (store.py:306) and the worker runs (worker.py:340). `_limit` (proposals.py:140) accepts 0..2^53-1, but `OfflineRoute.validate` (contracts.py:74-80) accepts only 1-100 and 1-10,485,760. As a result, AC2 writes an approval and only AC3 refuses (400 reason null, or 503).

**Own reproduction:** `dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c $SRC/pyproject.toml -o pythonpath="$SRC/src $SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp=$W/tmp $W/test_c9_probe.py` (run review-20261214131749-66161; 1 passed; the result is the printed observations below)
```
control intact True AR2 allowed_actions ['approve'] ... AC3 200 accepted None
discovery=[] intact True AR2 allowed_actions ['approve']
discovery=[] AC2 200 approved None
discovery=[] AC3 200 accepted None
discovery=[] worker failed failure None
discovery=null intact True ... AC2 200 approved None / AC3 200 accepted None
discovery=5000digits intact True ... AC2 200 approved None
discovery=5000digits AC3 503 None {'code': 'unavailable', ..., 'retry_kind': 'unknown-external-response', 'reason': None}
limits.max_requests=0 intact True AR2 allowed_actions ['approve'] ... AC2 200 approved None
limits.max_requests=0 AC3 400 None {'code': 'invalid_request', ..., 'reason': None}
limits.max_records=101 intact True ... AC2 200 approved / AC3 400 invalid_request reason None
limits.max_bytes=10485761 intact True ... AC2 200 approved / AC3 400 invalid_request reason None
tasks_created 3 approvals 7
```
In every damaged case, AR2 shows the approve action and AC2 writes an approval. AC5 expects 409 `proposal_input_changed` with no row. Two damaged `discovery` rows queued tasks; the worker then failed the `[]` task before any run. This confirms the impact is low.

**Note:** A defensible narrower reading is that the gate covers only the AR2 fields. But AC5 says "stored scope or limits value", and the implementation's own docstring and AGENTS.md promise more than the code does. The limits half falls inside the AR2 fields in either reading.

---

## C10 — claude-1

### C10 vote (voter claude-1)

**Vote:** REAL. **Severity:** MINOR (synthetic-only: it needs SQL tampering of `assistant_enrichment_requests.proposal_body`).

**Requirement:** Contract A1 says the unreadable value `{state:"unreadable",code:"a1_value_unreadable"}` is for "a stored value of a wrong type, a number out of range or nesting that the reader refuses". AR4 `pending_scope` is an A1 read. `_pending` (`src/smi_review/research_reads.py:182`) says that "a stored value of a wrong type reads as unreadable".
**Cause:** `AssistantEnrichment._row` (`src/smi_tasks/assistant/__init__.py:155-161`) decodes with `smi_ingestion.stored_json.tolerant_loads`. Its `_int_or_digits` returns a JSON integer of more than 4,300 digits as a plain digit `str`. After that, `_pending` sees a valid `str` (or a list of `str`) and shows the digits as human text. AR2 uses `smi_tasks.proposals.loads`, which maps the same input to the `DAMAGED` marker, so E28 reads as unreadable there. Only the AR4 path is affected.
**Own reproduction:** `voters/C10-claude-1/test_c10_probe.py`. It saves a real journey, makes the claim without a proposal (`proposal_id` null), and uses SQL to replace one field at a time.
Command: `dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$W/tmp" "$W/test_c10_probe.py"` (managed run review-20261214131814-67994, 1 passed)
```text
C10 key=purpose raw='999999999999' HTTP=200 pending_unreadable=False value=('str', "'99999999999999999999999", 2000)
C10 key=subject_ids raw='[99999999999' HTTP=200 pending_unreadable=False value=('list', "['9999999999999999999999", 1)
C10 key=published_from raw='999999999999' HTTP=200 pending_unreadable=False value=('str', "'99999999999999999999999", 2000)
C10 key=intent raw='1e400' HTTP=200 pending_unreadable=True value=None
```
The values in the first three rows are 5,000-digit integers. AR4 returns them as text that is cut to 2,000 code points, and not as unreadable. The control row is `1e400`, a 401-digit integer that Python can decode. It decodes to an `int`, and the response correctly marks it unreadable. This confirms that only the over-limit digit-string case is wrong.
**Severity reasons:** The response is HTTP 200 and nothing crashes. In the client, a numeric `intent` falls back to the unknown catalog text, but `purpose`, `subject_ids` and the time fields show tampered digits as data. No real write path can store this value: AC1 validates the body with `EnrichmentProposal.validate()`. So this is a hostile-input / synthetic case, and REVIEW.md gives it MINOR at most. It is not in S14-decided.md or S14-constraints.md.

---

## C10 — claude-2

### C10 vote (voter claude-2)

Vote: REAL
Severity: MINOR (synthetic input only: SQL tamper of `assistant_enrichment_requests.proposal_body`; AC1 validates the scope through `EnrichmentProposal.validate`, so no documented path stores a JSON number there)

Evidence:
- Contract A1: unreadable value is "for a stored value of a wrong type, a number out of range"; `_pending` (research_reads.py:182-196) says "a stored value of a wrong type reads as unreadable".
- AR4 decodes the row through `AssistantEnrichment._row` (assistant/__init__.py:155-160) with `stored_json.tolerant_loads`, whose `_int_or_digits` returns an oversized integer as a plain `str`. `_pending` then sees `type(value) is str` and shows the digits. AR2 avoids this: `smi_tasks/proposals.loads` maps the same input to the `DAMAGED` sentinel (E28 behaviour). So the gap is specific to the new AR4 projection.
- Not in S14-decided.md or S14-constraints.md.
- Own probe: voters/C10-claude-2/test_c10_probe.py (reuses `_claim_without_proposal` for a real journey with proposal_id NULL, then sets each field to a 5,000-digit JSON integer, or a one-element list of it).
  Command: tools/dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c $SRC/pyproject.toml -o pythonpath=$SRC/tests -o addopts='' -p no:cacheprovider -s -q --basetemp=$W/tmp $W/test_c10_probe.py
  Run review-20261214131821-68412, exit 0 (observation probe). Literal output:
```text
CONTROL 200 None {"purpose": "Investigate assistant knowledge gap: missing_published_information", "intent": "expansion", "subject_ids": ["product:sunscreen"], "search_queries":
C10 purpose: stored_jsonb_type=number HTTP 200 shown_type=str elem_type=str elem_len=2000 all_digits=True unreadable=False
C10 intent: stored_jsonb_type=number HTTP 200 shown_type=str elem_type=str elem_len=2000 all_digits=True unreadable=False
C10 subject_ids: stored_jsonb_type=array HTTP 200 shown_type=list elem_type=str elem_len=5000 all_digits=True unreadable=False
C10 search_queries: stored_jsonb_type=array HTTP 200 shown_type=list elem_type=str elem_len=2000 all_digits=True unreadable=False
C10 published_from: stored_jsonb_type=number HTTP 200 shown_type=str elem_type=str elem_len=2000 all_digits=True unreadable=False
C10 published_before: stored_jsonb_type=number HTTP 200 shown_type=str elem_type=str elem_len=2000 all_digits=True unreadable=False
```
- The stored JSONB type is `number` (or an array of numbers), but AR4 returns 200 with digit strings, not `{state: "unreadable", code: "a1_value_unreadable"}`. All six fields are affected, as the candidate says. There is no exception, so the "no exception" part of E29 holds. Only the wrong-type projection is wrong.

---

## C11 — claude-1

### C11 vote (voter claude-1)

Vote: REAL
Severity: MAJOR

Evidence:
- `proposals.py:172` projects `route_version` through the S13 identifier grammar `[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}` (`status.py:90`). A nonidentifier string becomes `a1_value_unreadable`, `intact` is false, and `_require_intact` (`store.py:432`, `store.py:482`) refuses new approval and submission with `proposal_input_changed`.
- The writer accepts any nonblank string up to 100 characters: `OfflineRoute.validate` (`contracts.py:69`, same at base), and `offline.version` through `settings.text` (nonblank, 1 to 200 characters, no control characters) or `--offline-route-version`. So the operator's own configuration saves a proposal that can never be approved. No row is tampered with.
- The contract (line 36, line 66) and the new docs (`src/smi_tasks/AGENTS.md`, docs) define unreadable as "a wrong type, a number out of range or nesting that the reader refuses". A valid string is none of these. S14-Q8 says "Keep every saved revision approvable". The decided list does not cover this.
- At base, `approve_proposal` had no intact gate, and `submit_approved` refused `proposal_input_changed` only on a changed manifest hash (base `store.py:437-439`). This is a regression.
- The S13 TR2 identifier rule (docs/tasks.md:834) only turns a display value to null. It does not gate a write, so it does not justify this refusal.

My own probe: `test_c11_probe.py` in this directory. It uses the public `OfflineRoute`, `save_proposal`, `proposal_view`, `approve_proposal` and `submit_approved` on a migrated schema.
Command: `dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$WORK/tmp" "$WORK/test_c11_probe.py"`
```
C11 V='offline-fixture-v1' save=saved route_version=offline-fixture-v1 intact=True approve=approved submit=accepted
.C11 V='offline fixture v1' save=saved route_version={'state': 'unreadable', 'code': 'a1_value_unreadable'} intact=False refused=proposal_input_changed
.C11 V='오프라인-v1' save=saved route_version={'state': 'unreadable', 'code': 'a1_value_unreadable'} intact=False refused=proposal_input_changed
.C11 V='_v1' save=saved route_version={'state': 'unreadable', 'code': 'a1_value_unreadable'} intact=False refused=proposal_input_changed
4 passed, 1 warning in 2.07s
```
Why MAJOR: the result is wrong on a reachable input that the contract covers (AC2, AC3 and AC5 with S14-Q8). The input is not rare for the deployment that sets it: one configured version blocks every proposal of that deployment.

---

## C11 — claude-2

### C11 vote (voter claude-2)

Vote: REAL
Severity: MAJOR

Reasoning: `OfflineRoute.validate` (contracts.py:69, the same at base) and `settings.text` (`offline.version`, settings.py:47) accept any nonblank route version string. `save_proposal` stores it as `scope.route_version`. The new AR2 projection (proposals.py:172) applies the S13 `_identifier` grammar `[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}` to it. A version with a space, a `/` or a leading `_` becomes `a1_value_unreadable`, so `intact` is false. The new `_require_intact` gate (store.py:432 and 482, through store.py:457) then refuses approval and submission with `proposal_input_changed`. The contract says "A known key of a wrong type is the A1 unreadable value" (AR2), and this value is a string of the right type. S14-Q8 says "Keep every saved revision approvable". Base has no `_require_intact` gate. Its only `proposal_input_changed` (base store.py:439) is the manifest-hash check. This is a regression on operator configuration that is reachable through public writers, with no SQL tampering. Every proposal saved under such a configuration is blocked. The spec and contract cover this input (AR2 shows the exact route version, AC2/AC3 work on an intact saved scope), so it is MAJOR, not MINOR. The documented examples use identifier-style versions (`offline-keyword-v1`), but no document limits the version to that grammar.

Evidence. My own probe, `test_c11_probe.py` in this directory, goes through owner methods only: `settings.text` and `OfflineRoute.validate` accept the version, then it runs `save_proposal`, `proposal_view`, `approve_proposal` and `submit_approved`.
Command: `$VO/tools/dbq.sh env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$WORK/tmp" "$WORK/test_c11_probe.py"` (run review-20261214131830-68934, source_sha e4df64e208c4157cf53d07d525dbba5fc588088b)
```
C11 V='offline-fixture-v1' save=saved ar2.route_version=offline-fixture-v1 intact=True approve=approved submit=accepted
C11 V='fixture v2' save=saved ar2.route_version={'state': 'unreadable', 'code': 'a1_value_unreadable'} intact=False REFUSED=proposal_input_changed
C11 V='_v1' save=saved ar2.route_version={'state': 'unreadable', 'code': 'a1_value_unreadable'} intact=False REFUSED=proposal_input_changed
C11 V='v1/2026' save=saved ar2.route_version={'state': 'unreadable', 'code': 'a1_value_unreadable'} intact=False REFUSED=proposal_input_changed
4 passed, 1 warning in 2.20s
```
Base check: `git show 7cc96c9:src/smi_tasks/store.py | grep -n "_require_intact\|proposal_input_changed\|_identifier"` gives only line 439, the manifest-hash refusal. There is no intact gate at base.

---

## Votes (jsonl)

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"PRODUCT DECISION","severity":"BLOCKER","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
```
