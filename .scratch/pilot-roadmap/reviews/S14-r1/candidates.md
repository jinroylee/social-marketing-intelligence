# S14 R1 candidates

Head `e4df64e208c4157cf53d07d525dbba5fc588088b`; base `7cc96c9efbeb1ce9b158e8fead289be231c24490`.

11 distinct candidates; no votes in this file. No candidate repeats the decided list: expected guard diagnostics, approved test edits, deferred browser checks, in-process-only tool composition and documented AR3 limit handling are excluded. Plan-gate ambiguities are recorded separately and are not automatically findings. Baseline checks use read-only `git show`; evidence is in baseline-checks.md.

Hunters L2/L3 initially silent for >15 minutes were interrupted and replaced; only fresh replacements’ final reports enter this merge. Coordinator authorized waves of at most three.

## C1 — Concurrent tool requests bind one identity to two campaigns

- Lens: L1.
- Tag: NEW; class spec-intent.
- Proposed severity: MAJOR.
- PRE-EXISTING: no.
- Baseline assessment: The agent adapter does not exist at base (`git show base:src/smi_review/tools/__init__.py` exits 128). The cross-campaign adapter preflight and its request-identity promise are new.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L1-1.

Below, `OUT=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review` and `SRC=/Users/makinarocks/smi-h2/sources/review/4bb8efe87d0d44febe58b954c749ae5c/tree`.

The focused database command was:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$OUT/l1/tmp2" "$OUT/l1/test_l1_probes.py"
```


- **Class:** spec-intent; C6 behaviour-change / C8 test-gap.
- **Severity:** MAJOR.
- **Location:** `src/smi_review/tools/__init__.py:256` and `:259`.
- **Expected:** S14-G5, AC11 and the tool-request-identity definition bind a request ID to exact command inputs, target included. A changed target conflicts and creates no second shortlist/admission. E69 checks sequential reuse.
- **Actual:** `request_records` is a preflight outside the owner mutation. The owner locks and deduplicates per campaign. Two calls for different campaigns can both observe no record, then both generate a revision using the same `tool:campaign.recommend:<request_id>`.
- **Input classification:** Real. Both campaigns, briefs, comparisons and shortlist revisions come from installed public producers. A barrier only chooses a possible scheduling order after both real preflight reads; it does not forge an owner result or install records with SQL.
- **Reproduction:** `l1/test_l1_probes.py::test_concurrent_campaign_request_target`, through the command above under the lead's exclusive DB grant. Managed run `review-20261214112512-29613` printed:

```text
campaign 0 isError: False status: generated error: None
campaign 1 isError: False status: generated error: None
shortlists with same tool request: 2
```

- **All instances found:** The cross-campaign binding of `campaign.recommend`. The enrichment proposal/submission owners have workspace/request locks; this specific race is in the campaign adapter preflight. New evidence beyond E69 is simultaneous valid target reuse, rather than sequential reuse.


## C2 — The display schema rejects valid owner values

- Lens: L1.
- Tag: NEW; class spec-intent / test-gap.
- Proposed severity: MAJOR.
- PRE-EXISTING: no.
- Baseline assessment: The A1 display schema and research client are absent at base. The base owner already emits the string scope version; the old proposal view renders it as text/JSON instead of treating it as a count. The rejection is in the new consumer.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L1-2.

Below, `OUT=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review` and `SRC=/Users/makinarocks/smi-h2/sources/review/4bb8efe87d0d44febe58b954c749ae5c/tree`.

The focused database command was:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$OUT/l1/tmp2" "$OUT/l1/test_l1_probes.py"
```


- **Class:** spec-intent; C8 fixture-realism / test-gap.
- **Severity:** MAJOR.
- **Locations:** `src/smi_review/static/client/catalogs.mjs:3101` (`scope_version: COUNT`), `:3086` and `:3125` (scalar-only finding `VALUE`). Consumers: `research.mjs:279`, `workspace.mjs:497`.
- **Expected:** AC2/AC14 require the saved scope version to show in the scope review. AC4 requires the inspector to expose the governed findings/values returned by `KnowledgeAssistant.read`. The spec's UI section requires exact scope/version and evidence before approval. Correct owner values should not be labelled damaged.
- **Actual, instance 1:** `save_proposal` stores string scope version `assistant-offline-v1` (`src/smi_tasks/store.py:324`), which AR2 returns unchanged. The client declares it a count and displays the unreadable text for every real saved proposal. The existing client fixture (`tests/client/research.test.mjs:47`) instead uses integer `1`.
- **Actual, instance 2:** A valid observed `author_account` assertion has an object value (the external account key). A normal assistant relevance selection can select that exact support. AR5 returns the governed object, but `VALUE` accepts only string/number/boolean, so the inspector hides its contents behind the unreadable text. The client fixture uses a string value.
- **Input classification:** Real. The first Node probe consumes a complete AR2 envelope captured from the actual route. The object comes from F12's real ingestion/canonical/publication producers and a saved assistant answer, with simulated model I/O and valid trusted bounds. No SQL tamper.
- **Reproduction, scope version:** The first DB probe above prints:

```text
real AR2 scope_version: assistant-offline-v1
```

It saves that complete envelope in `l1/actual-ar2.json`. Then `node "$OUT/l1/scope-version.mjs"` mounts the production screen with that envelope and prints:

```text
en: Scope version: This value cannot be read.
ko: 범위 버전: 이 값을 읽을 수 없습니다.
```

- **Reproduction, governed object:** Run `l1/test_l1_probes.py::test_object_evidence_value` with the same managed command, `--basetemp="$OUT/l1/tmp4"` and the isolated test selector. Managed run `review-20261214112709-31797` passed and printed:

```text
object answer: succeeded None findings: 1 gap: stale_published_information
object AC1: 200 None
AR5: 200 governed value: {'kind': 'account', 'platform': 'tiktok', 'namespace': 'public', 'native_id': 'a1-creator'}
```

`node "$OUT/l1/structured-value.mjs"` calls the identical finding display function/path used by the inspector, with that value:

```text
en: This value cannot be read.
ko: 이 값을 읽을 수 없습니다.
```

- **All instances found:** AR2 `scope_version`, and AR5 `findings[].value` for object-valued public-owner assertions. Both are producer/schema type mismatches in the one A1 schema. Other inspected scalar/count leaves matched their producer types.


## C3 — The proposal list never revalidates

- Lens: L1.
- Tag: NEW; class spec-intent / behaviour-change.
- Proposed severity: MAJOR.
- PRE-EXISTING: no.
- Baseline assessment: The research client and its openList are absent at base. The new AC14 shared-freshness obligation applies to this new client view.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L1-3.

Below, `OUT=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review` and `SRC=/Users/makinarocks/smi-h2/sources/review/4bb8efe87d0d44febe58b954c749ae5c/tree`.

The focused database command was:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$OUT/l1/tmp2" "$OUT/l1/test_l1_probes.py"
```


- **Class:** spec-intent; C6 behaviour-change / test-gap.
- **Severity:** MAJOR.
- **Location:** `src/smi_review/static/client/research.mjs:234` (`openList`, lines 225–260).
- **Expected:** AC14 says open A1 views revalidate through the shared S04 freshness utility. `docs/local-review.md`, “A1 screen”, repeats that rule. An open list must pick up later approvals/submissions/new revisions.
- **Actual:** `openList` calls `api.read` only on entry or a next-page click and never registers `freshness.open`. Focus, navigation and periodic freshness events cannot refresh it. Its approval state and task links remain stale until reload. The other A1 views use `openRead`; the list is omitted. The AR1 client test only checks initial rows and cursor paging.
- **Input classification:** Real. Open `/proposals`, approve in another view/tab, then focus the list. The probe mounts the production module with the installed DOM fixture and real freshness controller; its AR1 fields are normal public-producer values.
- **Reproduction:** `node "$OUT/l1/list-freshness.mjs"`. Literal output after changing the server's approval state, dispatching focus and advancing the shared clock 60 seconds:

```text
initial: 1 Approval state: No approval yet
after server approval + focus + 60s: 1 Approval state: No approval yet
```

- **All instances found:** Every displayed AR1 list page. Proposal detail, enrichment context, journey detail and scope-review inspector register shared freshness views.


## C4 — Changed bodies lose the saved-request conflict

- Lens: L1.
- Tag: PRE-EXISTING; class behaviour-change.
- Proposed severity: MINOR.
- PRE-EXISTING: yes.
- Baseline assessment: Base store.py approve_proposal compares proposal scope_digest before looking up the saved approval request. Base submit_approved checks approval existence/digest before its saved task request digest. The same wrong-reason ordering is present at base; S14 adds the API promise and docs but retains this owner behavior.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L1-4.

Below, `OUT=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review` and `SRC=/Users/makinarocks/smi-h2/sources/review/4bb8efe87d0d44febe58b954c749ae5c/tree`.

The focused database command was:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -s -q --basetemp="$OUT/l1/tmp2" "$OUT/l1/test_l1_probes.py"
```


- **Class:** spec-intent; C6 behaviour-change / test-gap.
- **Severity:** MINOR.
- **Locations:** `src/smi_tasks/store.py:433`, `:483`–`:489`.
- **Expected:** AC5 requires a changed body under an existing request ID to return the command's request-conflict reason (`approval_request_conflict` / `task_request_conflict`). The added check-order text in `docs/tasks.md` and `docs/local-review.md` says saved-request comparison precedes new-work digest/approval checks. AC11 binds every tool-command input to the request identity.
- **Actual:** AC2 checks the proposal digest before comparing the saved approval request. AC3 loads `by_request` but checks approval existence/digest before comparing its request digest. A changed-digest replay gets `proposal_scope_conflict`; another approval UUID gets `proposal_approval_required`. Thus the response describes a new-work refusal instead of the saved request's body conflict. No extra rows were written.
- **Input classification:** Real. Public parsers admit these strings/UUIDs; changed-body retries are explicit contract inputs. All saved records come from public operations.
- **Reproduction:** `l1/test_l1_probes.py::test_changed_body_replays`, managed run `review-20261214112512-29613`, command above:

```text
AC2 changed digest 409 ('conflict', 'proposal_scope_conflict')
AC3 changed digest 409 ('conflict', 'proposal_scope_conflict')
AC3 changed approval 409 ('conflict', 'proposal_approval_required')
rows unchanged: True
tool changed scope_digest {'code': 'conflict', 'reason': 'proposal_scope_conflict'}
tool changed approval_id {'code': 'conflict', 'reason': 'proposal_approval_required'}
```

- **All instances found:** AC2/AC3 for supplied and journey proposals (shared task-owner branches), plus tool `enrichment.submit` (same submission owner). The reproduction exercises journey AC2/AC3 and the tool on a non-synthetic journey. AC1 compares its saved digest before current-state checks.


## C5 — Owner-generated purpose bypasses gap-code localization

- Lens: L4.
- Tag: NEW; class registry-drift.
- Proposed severity: BLOCKER.
- PRE-EXISTING: no.
- Baseline assessment: Base emits the same purpose template but serves legacy English-only forms. The new A1 schema/catalog consumers are absent at base; the reported AC14 localization bypass is in those new consumers.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L4-1.


- Class: registry-drift (C5.6); severity: BLOCKER (AC14's explicit no-raw-code condition fails on a normal saved journey).
- Location: `src/smi_review/static/client/catalogs.mjs:3097`, `:3100`, `:3118`; producer `src/smi_tasks/assistant/__init__.py:134`.
- Expected: contract AC14 and E45 require EN/KO catalog text for gap codes and state “No element text holds a raw code or JSON.” This includes the A1 list, scope review and pending-scope view. C5.6 requires the schema to cover every visible leaf with the real producer values.
- Actual: the journey owner produces `Investigate assistant knowledge gap: <gap_code>` as purpose. All three purpose leaves are DATA, whose display at `catalogs.mjs:2744-2745` returns the stored string unchanged. The UI therefore renders a raw gap code and the English template in both locales. This affects every new journey, not just hostile stored values.
- All instances: AR1 list purpose (`research.mjs:246`); AR2 proposal purpose (`research.mjs:277`); AR4 pending-scope purpose after an interrupted save (`research.mjs:422`). Each exposes all four owner gap values: `missing_published_information`, `published_support_unavailable`, `stale_published_information`, `ambiguous_question_requires_explicit_scope`. No source-free tool result needs localization; this finding concerns the rendered A1 values.
- Input classification: real producer values. The pure rendering probe uses the exact purpose template read from the owner source and a fake API boundary to avoid database work; it runs the actual `mountResearch`, display schema and locale catalogs. The normal owner-produced value is independently asserted by existing `tests/test_research_reads.py:86` (purpose of an AC1-created journey). Pending scope is the documented interrupted-save path.
- Reproduction: `node /Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l4-fresh/purpose_probe.mjs`.
- Literal output (all 24 lines retained in `l4-fresh/purpose-probe.log`; representative lines):

```text
en proposals missing_published_information: Purpose: Investigate assistant knowledge gap: missing_published_information
en proposal missing_published_information: Purpose: Investigate assistant knowledge gap: missing_published_information
en journey missing_published_information: Unsaved scope: Purpose: Investigate assistant knowledge gap: missing_published_information
ko proposals missing_published_information: 목적: Investigate assistant knowledge gap: missing_published_information
ko proposal missing_published_information: 목적: Investigate assistant knowledge gap: missing_published_information
ko journey missing_published_information: 저장되지 않은 범위: 목적: Investigate assistant knowledge gap: missing_published_information
```

The existing E45 Node tests pass because their baseline purpose is invented human prose (`tests/client/research.test.mjs:45` and `:62`) rather than this owner template; changing coded leaves never changes that purpose. This is not on the decided list.


## C6 — Active user guide still describes the retired combined journey

- Lens: L4.
- Tag: NEW; class doc-drift.
- Proposed severity: MINOR.
- PRE-EXISTING: no.
- Baseline assessment: Base docs/user-guide.md has these exact sentences, but its approve method calls both approve_proposal and submit_approved, and the old journey detail includes proposal_views.detail. Thus the guide is accurate at base; S14 split/retirement creates the drift.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L4-2.


- Class: doc-drift (C4.1); severity: MINOR.
- Locations: `docs/user-guide.md:679`, `:681`, `:686`.
- Expected: contract AC1/AC5 and the S14 scope require separate approval and submission. Under C4.1 the active guide must describe installed behavior. The guide is the primary operator manual linked from `docs/README.md:3`, not a planning snapshot.
- Actual and all instances found in this class:
  - Line 681 tells the human to approve, record the task queued immediately, then run that task in step 6. Approval now creates no task; a separate AC3 click/`submit` call is required. Following the guide stops with an approved, unsubmitted proposal and no task ID.
  - Line 686 says `approve` uses both approval and submission owners and lists the old journey operations. The implementation calls only `approve_proposal` at `src/smi_tasks/assistant/__init__.py:222`; the separate submission is at `:225-235`.
  - Line 679 says `/assistant-enrichments/JOURNEY_ID` shows the exact immutable scope and actual automation proposer. The new ordinary journey view has neither: AR4 at `src/smi_review/research_reads.py:298-306` returns `proposal_id` and `pending_scope` only when no proposal has been saved, and no proposer. The exact scope/proposer are now on the linked `/proposals/{id}` review.
- Input classification: real documented browser/operator workflow. The probe executes the exact parsed current `approve` method with fake owner/read collaborators and inspects the current AR4 return keys; no database run is claimed.
- Reproduction: `python3 -B /Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l4-fresh/doc_probe.py`.
- Literal relevant output:

```text
Exact approve body result: {'task': None, 'proposal': {'proposal_id': 'proposal-1'}, 'status': 'approved', 'approval_id': 'approval-1'}
Owner calls: ['approve_proposal']
AR4 data keys: ['journey_id', 'answer_id', 'gap', 'include_synthetic', 'proposal_id', 'pending_scope', 'task', 'completion', 'later_question_href', 'answer_href']
```

Full output, including the three literal guide lines, is in `l4-fresh/doc-probe.log`. This is new drift caused by the S14 split and retirement; not a decided finding.


## C7 — AR3 bypasses tolerant journey JSON decoding

- Lens: L2.
- Tag: PRE-EXISTING; class hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: yes.
- Baseline assessment: Base context selects IDs then calls base read for every journey; base read SELECT * decodes the same proposal_body using the default JSON loader. The same SQL 5000-digit integer prevents the context read at base, although the failure now occurs earlier in context itself.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L2-1.

## Reproduction command

After obtaining the lead's exclusive DB slot, use this command. Add `-k <selection>` as specified below. All probe source is in `l2-fresh/test_l2_probe.py`; the pytest config supplies explicit source/test paths. These are observation probes: their printed mismatches are the evidence; pytest's exit 0 does not mean the contract held.

```sh
L2=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l2-fresh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$L2/pytest.ini" -p no:cacheprovider --basetemp="$L2/repro-temp" -s -q "$L2/test_l2_probe.py"
```

Actual serial managed runs: `review-20261214112741-32401` (3 probes, 5.63s), `review-20261214112926-33484` (2 probes, 3.52s), `review-20261214130511-36381` (1 probe, 3.54s). All exit 0. Each reports one pytest warning, `Unknown config option: cache_dir`, because cacheprovider is disabled. Each slot was released after completion.


- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Location:** `src/smi_tasks/assistant/__init__.py:85`.
- **Expected:** Contract AC3 requires AR3 to reopen the answer's saved journeys; its untrusted-value rules and harness C3.7 require an oversized stored number not to fail at the driver. Contract E29 establishes damaged `proposal_body` as readable through the real journey path. AR3 needs no proposal-body contents for its summary.
- **Actual:** The new `context` implementation selects `*` with the connection's default JSON decoder, bypassing `_row`'s tolerant cursor loader. Setting `proposal_body` to `{"purpose": <5000-digit integer>}` makes AR3 return 503. This happens even for a linked journey whose pending body is not displayed. Direct `context` raises `ValueError`. AR4 on the same linked row returns 200.
- **All instances found:** The one JSONB column selected by this loader is `assistant_enrichment_requests.proposal_body`; both positive and negative 5,000-digit integers fail. Both signs at 4,300 digits, both signs of 10**400, 1e400, nesting 5,000/10,000, boolean and wrong-type-string controls returned 200. The failure affects every caller of `context` including AR3 and the retained answer follow-up composition.
- **Reproduction:** Command above with `-k 'journey_json_and_times or followup_owner_and_pending_failures'`. Probe changes the field with `UPDATE assistant_enrichment_requests SET proposal_body=%s::jsonb`, then reads `/answers/{answer_id}/enrichments?synthetic=true` and `/assistant-enrichments/{journey_id}`. Literal output (`l2-fresh/observations-1.log`, `observations-2.log`):

```text
AR3 proposal_body positive5000 HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
AR4 proposal_body positive5000 HTTP 200 error None
AR3 proposal_body negative5000 HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
AR3 proposal_body positive4300 HTTP 200 error None
AR3 proposal_body negative4300 HTTP 200 error None
context oversized integer ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
```


## C8 — AR1 cursor lookup decodes an otherwise-readable damaged timestamp

- Lens: L2.
- Tag: NEW; class hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: no.
- Baseline assessment: The proposal paging/projection module is absent at base (`git show base:src/smi_tasks/proposals.py` exits 128). The cursor path is new. Raw-time failures in old read/context are PRE-EXISTING siblings, not separately counted candidates.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L2-2.

## Reproduction command

After obtaining the lead's exclusive DB slot, use this command. Add `-k <selection>` as specified below. All probe source is in `l2-fresh/test_l2_probe.py`; the pytest config supplies explicit source/test paths. These are observation probes: their printed mismatches are the evidence; pytest's exit 0 does not mean the contract held.

```sh
L2=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l2-fresh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$L2/pytest.ini" -p no:cacheprovider --basetemp="$L2/repro-temp" -s -q "$L2/test_l2_probe.py"
```

Actual serial managed runs: `review-20261214112741-32401` (3 probes, 5.63s), `review-20261214112926-33484` (2 probes, 3.52s), `review-20261214130511-36381` (1 probe, 3.54s). All exit 0. Each reports one pytest warning, `Unknown config option: cache_dir`, because cacheprovider is disabled. Each slot was released after completion.


- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Location:** `src/smi_tasks/proposals.py:254`.
- **Expected:** Contract AR1 and AC2 define paging through proposal IDs. The new module's documented readable-time rule (`proposals.py:1–7,37–45`) turns an out-of-Python-range stored time into null and says stored values never raise. Reading the next page of an item already returned by AR1 must retain that tolerance.
- **Actual:** The first page safely projects `created_at` with `readable_time`, but the cursor lookup selects the raw timestamptz into Python. A PostgreSQL-storable year 10000 or infinity therefore turns a valid returned-ID cursor into 503 (`psycopg.DataError`), stopping pagination.
- **All instances found:** The new AR1 cursor lookup is the new instance. On the same proposal rows, AR2 and AR1 without a cursor return 200. Existing raw `created_at` reads in `AcquisitionTasks.read_proposal` (`store.py:366,375`) and `AssistantEnrichment._row/context` (`assistant/__init__.py:85,159,205`) also cause AR3/AR4 to return 503 for out-of-range proposal/journey times. Those raw-time mechanisms predate S14; they are recorded as sibling coverage, not asserted as independent new regressions.
- **Reproduction:** Command above with `-k 'journey_json_and_times or followup_owner_and_pending_failures'`. SQL sets `enrichment_proposals.created_at` to `10000-01-01 00:00:00+00`, then to `infinity`; real AR1 is called first without a cursor, then with the proposal ID. Literal output (`observations-1.log`, `observations-2.log`):

```text
enrichment_proposals AR1 10000-01-01 00:00:00+00 HTTP 200 error None
enrichment_proposals AR1 cursor 10000-01-01 00:00:00+00 HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
enrichment_proposals AR2 10000-01-01 00:00:00+00 HTTP 200 error None
enrichment_proposals AR1 infinity HTTP 200 error None
enrichment_proposals AR1 cursor infinity HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
enrichment_proposals owner DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
```


## C9 — The new intact gate accepts damaged executable discovery and invalid route limits

- Lens: L2.
- Tag: PRE-EXISTING; class hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: yes.
- Baseline assessment: Base approve_proposal validates only the saved digest and authority, with no scope/discovery/limits integrity gate. Base submit_approved copies the stored scope and only instantiates RunLimits during manifest snapshot. Thus corrupted discovery can be approved/admitted and invalid limits can be approved at base too; S14 adds a partial gate but leaves these behaviors.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L2-3.

## Reproduction command

After obtaining the lead's exclusive DB slot, use this command. Add `-k <selection>` as specified below. All probe source is in `l2-fresh/test_l2_probe.py`; the pytest config supplies explicit source/test paths. These are observation probes: their printed mismatches are the evidence; pytest's exit 0 does not mean the contract held.

```sh
L2=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l2-fresh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$L2/pytest.ini" -p no:cacheprovider --basetemp="$L2/repro-temp" -s -q "$L2/test_l2_probe.py"
```

Actual serial managed runs: `review-20261214112741-32401` (3 probes, 5.63s), `review-20261214112926-33484` (2 probes, 3.52s), `review-20261214130511-36381` (1 probe, 3.54s). All exit 0. Each reports one pytest warning, `Unknown config option: cache_dir`, because cacheprovider is disabled. Each slot was released after completion.


- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Locations:** `src/smi_tasks/proposals.py:190–206` (gate), `src/smi_tasks/proposals.py:140` (limit predicate).
- **Expected:** Contract AC5: unreadable/missing stored scope or limits gives 409 `proposal_input_changed` and no row. The gate's own docstring promises every executable scope/limit value is readable. `OfflineRoute.validate` (`contracts.py:74–80`) limits requests/pages/records to 1–100 and bytes to 1–10,485,760. `src/smi_tasks/AGENTS.md` states an out-of-range stored value is unreadable and sets `intact` false.
- **Actual:** `SCOPE_FIELDS` omits the executable `scope.discovery` object, while `_limit` permits zero and values up to the generic JSON-safe count maximum. AR2 therefore advertises approval and AC2 commits an approval for these damaged values. A `discovery: []` row even admits a queued task; a 5,001-digit discovery integer approves and then makes AC3 return 503. Invalid route limits approve and only AC3 reports 400 with no reason, rather than refusing before the approval write with the prescribed 409.
- **All instances found:** `discovery` values `[]`, null, 10,000 nesting and a 5,001-digit integer all passed AR2/AC2 (the last two submission outcomes were tested for `[]` and the integer). Invalid limits tested: `max_requests=0,101`, `max_pages=0`, `max_records=0`, `max_bytes=0,10485761`; all advertise approval and commit AC2, then return AC3 400. The same bound predicate applies to all four limits. The AC2 and AC3 owner gate both use this predicate.
- **Reproduction:** Command above with `-k 'followup_tampered_discovery_submit or final_pending_fields_and_limits'`. SQL uses `jsonb_set(scope, '{discovery}', ...)` or `jsonb_set(limits, '{max_requests}', ...)` on proposals saved through AC1, then calls AR2, AC2 and AC3 with the saved digest and returned approval ID. Literal output (`observations-2.log`, `observations-3.log`):

```text
discovery wrong-object AR2 allowed_actions ['approve']
discovery wrong-object AC2 HTTP 200 status approved error None
discovery wrong-object AC3 HTTP 200 status accepted error None
discovery huge-integer AR2 allowed_actions ['approve']
discovery huge-integer AC2 HTTP 200 status approved error None
discovery huge-integer AC3 HTTP 503 status None error {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
discovery tamper tasks_created 1
limit tamper max_requests 0 AR2 200 allowed_actions ['approve']
limit tamper max_requests 0 AC2 200 error None
limit tamper max_requests 0 AC3 400 error {'code': 'invalid_request', 'phase': 'command', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None}
limit tamper max_bytes 10485761 AR2 200 allowed_actions ['approve']
limit tamper max_bytes 10485761 AC2 200 error None
limit tamper max_bytes 10485761 AC3 400 error {'code': 'invalid_request', 'phase': 'command', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None}
```


## C10 — AR4 pending-scope projection treats oversized JSON numbers as human text

- Lens: L2.
- Tag: NEW; class hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: no.
- Baseline assessment: The AR4 pending projection is absent at base; base read uses the default driver loader, which errors for these numbers. Silent conversion to displayed digit strings is a new tolerant-loader/projection composition.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L2-4.

## Reproduction command

After obtaining the lead's exclusive DB slot, use this command. Add `-k <selection>` as specified below. All probe source is in `l2-fresh/test_l2_probe.py`; the pytest config supplies explicit source/test paths. These are observation probes: their printed mismatches are the evidence; pytest's exit 0 does not mean the contract held.

```sh
L2=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l2-fresh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$L2/pytest.ini" -p no:cacheprovider --basetemp="$L2/repro-temp" -s -q "$L2/test_l2_probe.py"
```

Actual serial managed runs: `review-20261214112741-32401` (3 probes, 5.63s), `review-20261214112926-33484` (2 probes, 3.52s), `review-20261214130511-36381` (1 probe, 3.54s). All exit 0. Each reports one pytest warning, `Unknown config option: cache_dir`, because cacheprovider is disabled. Each slot was released after completion.


- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Location:** `src/smi_review/research_reads.py:182–196`, reached through `src/smi_tasks/assistant/__init__.py:157–160`.
- **Expected:** Contract's A1 unreadable-value definition and AC3/E29's damaged pending-scope behavior require wrong-type stored scope values to be unreadable. `_pending` explicitly documents that rule. A numeric purpose/subject/time must not become string data.
- **Actual:** `_row` uses existing `tolerant_loads`, which converts an integer over 4,300 digits into a plain string. The new `_pending` cannot distinguish this marker from legitimate text, so all six declared fields display digit strings rather than the unreadable marker. List elements have the same problem. AR3's crash in finding 1 is a separate path; this finding is the wrong AR4 projection when decoding succeeds.
- **All instances found:** scalar fields `purpose`, `intent`, `published_from`, `published_before`; elements of `subject_ids` and `search_queries`. Each was separately tampered through SQL and read through AR4 with `proposal_id` null.
- **Reproduction:** Command above with `-k final_pending_fields_and_limits`. Save a real journey, SQL sets `proposal_id=NULL`, and replaces each field with a 5,000-digit JSON integer (a one-element numeric list for the list fields). Literal output (`observations-3.log`):

```text
pending number field purpose HTTP 200 result_type str element_type str length 2000 unreadable False
pending number field intent HTTP 200 result_type str element_type str length 2000 unreadable False
pending number field subject_ids HTTP 200 result_type list element_type str length 5000 unreadable False
pending number field search_queries HTTP 200 result_type list element_type str length 2000 unreadable False
pending number field published_from HTTP 200 result_type str element_type str length 2000 unreadable False
pending number field published_before HTTP 200 result_type str element_type str length 2000 unreadable False
```


## C11 — Valid configured route versions become unapprovable and unsubmitable

- Lens: L3.
- Tag: NEW; class behaviour-change.
- Proposed severity: MAJOR.
- PRE-EXISTING: no.
- Baseline assessment: The projection module and intact gate are absent at base. Base owner approve/submit methods admit the exact saved public-producer rows in the hunter reproduction. Base unchanged OfflineRoute accepts nonblank version strings, so the new narrowing is a regression.
- Decided-list disposition: retained; not a decided finding.
- Source finding: S14-R1-L3-1.


- Class: `behaviour-change` (producer/consumer validation mismatch).
- Severity: **MAJOR**.
- Location: `src/smi_tasks/proposals.py:172`.
- Input classification: **real, reachable**. A trusted operator can supply `OfflineRoute(..., version='offline fixture v1')` or `version='오프라인-v1'`, including through the documented `--offline-route-version` flag or `offline.version` configuration. Both values pass the unchanged public `OfflineRoute.validate` and are saved by `AcquisitionTasks.save_proposal`. The probe uses those public writers on real PostgreSQL; no row is tampered with. Fixture collection is simulated and no provider is called.
- Expected: S14-Q8 says to keep every saved revision approvable. Contract AC1 preserves existing `save_proposal`, `approve_proposal`, and `submit_approved` signatures/results, and AC2 shows the exact saved route version. The installed validation at `src/smi_tasks/contracts.py:69` permits any nonblank string of at most 100 characters; it imposes no ASCII identifier grammar. A valid unchanged saved revision must remain approvable and its valid approval must remain submitable.
- Actual: the new projection applies the S13 task-status `_identifier` grammar to `route_version`. A space, a Korean character, or another character outside `[A-Za-z0-9._:@+-]` (or a non-alphanumeric first character) makes the valid version `a1_value_unreadable`. AR2 removes both actions. The new `_require_intact` gate turns this display restriction into 409 `proposal_input_changed` for approval and submission, even though the scope, digest, manifest, and configuration have not changed. The base commit's actual owner methods approve and submit these same saved rows.
- All instances found: the shared projection at `proposals.py:172` affects AR2 and tool `proposal.read` through `research_reads.scope_review`; `store.py:432` blocks new approvals; `store.py:482` blocks submission of an existing valid approval; both use `store.py:457`. The A1 commands and the journey/tool write wrappers all reach these two owner gates. The pre-existing S13 task-status projection also uses `_identifier`, but only the new S14 proposal projection and write gates are the regression reported here.
- This is not on the decided list.

### Reproduction

Probe: `l3-fresh/test_l3_versions.py::test_valid_route_version_stays_approvable`. It saves through the current public owner, reads AR2 and calls AC2 through `ApiRouter`. After a refusal it loads the actual base method with `git show 7cc96c9:src/smi_tasks/store.py`, calls that base approval method, then calls current AC3 and the actual base submission method. The normal ASCII version is the passing control.

Run from the pinned source directory:

```sh
L3_SRC=/Users/makinarocks/smi-h2/sources/review/4bb8efe87d0d44febe58b954c749ae5c/tree
L3_OUT=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l3-fresh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$L3_SRC/src:$L3_SRC/tests" python -B -m pytest -c "$L3_SRC/pyproject.toml" -p no:cacheprovider --basetemp="$L3_OUT/pytest-tmp2" -s -q "$L3_OUT/test_l3_versions.py"
```

Literal output (run `review-20261214130744-38198`, source SHA confirmed by the managed record):

```text
VERSION 'offline-fixture-v1' SAVE saved AR2 200 route_version offline-fixture-v1 actions ['approve'] AC2 200 None
.VERSION 'offline fixture v1' SAVE saved AR2 200 route_version {'state': 'unreadable', 'code': 'a1_value_unreadable'} actions [] AC2 409 proposal_input_changed
BASE_APPROVE approved
AC3 409 proposal_input_changed
BASE_SUBMIT accepted
FVERSION '오프라인-v1' SAVE saved AR2 200 route_version {'state': 'unreadable', 'code': 'a1_value_unreadable'} actions [] AC2 409 proposal_input_changed
BASE_APPROVE approved
AC3 409 proposal_input_changed
BASE_SUBMIT accepted
```

```text
2 failed, 1 passed, 1 warning in 2.08s
```

The warning is pytest's `Unknown config option: cache_dir`, produced with the cache plugin disabled. The two failures are the intended `assert status == 200` assertions at probe line 43, receiving 409. The initial approval-only run (`review-20261214130619-37246`) likewise gave 2 failed, 1 passed in 1.86s.

