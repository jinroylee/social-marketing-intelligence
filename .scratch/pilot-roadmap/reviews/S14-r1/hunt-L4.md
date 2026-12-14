# S14 L4 findings — review head e4df64e208c4157cf53d07d525dbba5fc588088b

## S14-R1-L4-1 — Owner-generated purpose bypasses gap-code localization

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

## S14-R1-L4-2 — Active user guide still describes the retired combined journey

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

## Checks and limits

- Read all supplied neutral inputs, REVIEW.md and edge-case catalog; reviewed the specified diff and current owner/API/client/docs paths. Did not open implementor reports, answers, other hunters' files or secret files.
- Ran literal `git grep` searches for every A1 reason (25), all four gaps, route/approval retirement and installed/future tool wording, and inspected emitter/consumer mappings. The named A1 reason, tools, spending, uncertainty, action and kind registries otherwise agree; the existing Node registry assertions passed.
- Checked all six changed/new AGENTS.md pairs: each CLAUDE.md is a relative symlink to `AGENTS.md`.
- `node --test tests/client/research.test.mjs`: 17 passed, 0 failed; literal log `l4-fresh/research-node.log`.
- The two pure probes above completed with exit 0 and expose the differences in their printed output (not automated failing tests).
- `python3 -B -c 'import psycopg; print("psycopg import OK")'` failed with `ModuleNotFoundError: No module named 'psycopg'`. No dependency installation or source environment mutation was attempted.
- No PostgreSQL-touching command, full-suite run, live provider call or human browser checklist was run. No exclusive DB slot requested. No claim that the staged full-suite evidence applies to this head.
- `git status --porcelain --untracked-files=no` returned no output after the probes; all artifacts are outside the source tree.
