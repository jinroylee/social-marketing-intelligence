DONE
S27-r1corr. C1 to C6 are fixed, each with a failing test commit first.

Writer: implementor, branch integration/pilot-roadmap. Nothing merged, nothing pushed.
Head: 05cb30e9dad8f0c89e92f4fe8d38a50834cd1546 (git status clean). Code head: 5e247acb8df44552f84a45cead7dee205fdf4fc1. Recorder base: 4e1fd3027f19a5752535dc59ecb6999ec661068b.
Report: .scratch/pilot-roadmap/implementor/S27-r1corr-report.md. Neutral summary: .scratch/pilot-roadmap/reviews/S27-r1corr-summary.md.

## Findings

- C1 (2cd07dba, 8dad85f1): `check_steps` accepts each time that the admission accepts, at most 100 characters.
- C2 (same commits): a stored scope is readable only when the admission validators accept it. Else `acquisition_plan_not_available`.
- C3 (a3e8a602, aadbc464): a saved assertion or metric ID that its derivation does not have makes the support and its two counts unreadable. New public method `IngestedEvidence.require_exact`.
- C4 (c83da37b, d04f08cd): a version text outside 1 to 200 characters hides only that version in TR2.
- C5 (256ee581, 5e247acb): docs/knowledge.md separates a bounded purge call.
- C6 (same commits): ADR 0028, docs/data-model.md and docs/tasks.md name the tasks that get no plan.

## Instances that the Validator's instructions do not name

- C2: `selection_policy`, `discovery_policy`, `route_version` and the stored limits had the same gap. The same validator call now checks them.
- C3: a reference with a repeated ID, no ID or more than 1,000 IDs is also unreadable, because `SupportReference` refuses it.
- C6: in docs/tasks.md, the first sentence of the plan section and the row `not_recorded` had the same drift.

## Files

Product: src/smi_tasks/plans/__init__.py, src/smi_tasks/status.py, src/smi_ingestion/support/reader.py. Instructions: src/smi_tasks/plans/AGENTS.md, src/smi_ingestion/AGENTS.md. Documents: docs/tasks.md, docs/knowledge.md, docs/data-model.md, docs/adr/0028-finite-acquisition-plans.md. Tests: tests/test_s27_reads.py, tests/test_s27_docs.py (both new in S27; no other test file changed).

## Checks

- All tests/test_s27_*.py: 521 passed.
- tests/test_task_status.py: 119 passed, 4 failed. The 4 are the known Python 3.14.9 cases depth-10000.
- Other focused files (supplementation, tasks, runtime docs, discovery docs, h3 docs freshness, h3 registries): 790 passed.
- Client task tests (Node): 39 passed. No client file or catalog changed.
- ruff, mypy (4 changed files), import-linter, tools/check_docs.py, tools/check_client.mjs: passed.
- Recorder (label S27-r1corr): exit code 1 at the approval guard, as expected; valid record 5e247acb8df4-1798308935134236000-ca86a16bfd524884a02fc731d60516d5.json; 115 diagnostics, the same counts as before (56 ASSERTION_CHANGE, 47 TEST_CHANGE, 1 PARAMETER_CHANGE, 11 PROTECTED_CHANGE).
- No full pytest run, as the ticket says.

Note: the version bound of C4 is not in the contract text. This ticket did not ask for a contract edit, so the contract did not change.
