# S27-r1 summary

Base `4e1fd3027f19a5752535dc59ecb6999ec661068b`. Code head `f8e53694689cc064245795434788d5342b76d6a4`.

- New package `src/smi_tasks/plans/` with three tables: `acquisition_plans`, `acquisition_plan_steps`, `acquisition_plan_decisions`.
- `AcquisitionPlan` has the public methods `prepare`, `execute_next`, `complete`, `evidence_not_saved`, `fail`, `read` and `check_steps`.
- The class `ProfileSupplementation` is removed. The column `acquisition_tasks.supplementation` has no writer.
- `AcquisitionTasks.read` and TR2 have the member `plan` in place of `supplementation`.
- The task screen T1 has the section "Acquisition plan" in place of "Selective supplementation". New catalog keys start with `task.plan`.
- `KnowledgeStore.reconcile_support_runs` is new. `smi-ingest reconcile-knowledge` has the options `--task-runs` and `--limit`. The runtime maintenance has a fourth stage.
- `IngestedEvidence.known_pairs` is new.
- `IngestionRunner.resume` commits the frontier when a payload save raises an `OSError`.
- `TikTokKeywordCollector.check_checkpoint` refuses a checkpoint that has a `selection`. `invalid_discovery_checkpoint` is a task failure code.
- New ADR 0028. Changed documents: ADR 0016, architecture, costs, data model, development, functional requirements, knowledge, local review, README, roadmap, source integrations, tasks, user guide.
- Changed instruction files: nine `AGENTS.md` files and one new pair in `src/smi_tasks/plans/`.
- New tests: eight `tests/test_s27_*.py` files, `tests/s27_support.py`, `tests/s27_legacy.py`, `tests/client/task-plan.test.mjs`, `tests/client/task-plan-values.mjs` and the fixtures in `tests/fixtures/s27/`.
- Changed existing tests: 19 files, by the contract entries T1 to T16.
- `CODE_WORDS` in `tests/client/tasks.test.mjs` has two more entries, `recorded` and `registered` (S27-D4).
- The step of a legacy plan takes its `decision` from its state (`src/smi_tasks/plans/store.py`). The import of a legacy document checks the saved `decision` (`src/smi_tasks/plans/__init__.py`).
- `docs/tasks.md` names the command `smi-ingest reconcile-knowledge --task-runs [--limit N]`.
- `tests/test_s27_legacy.py` has two more tests, and one phrase in `tests/test_s27_docs.py` changed.
