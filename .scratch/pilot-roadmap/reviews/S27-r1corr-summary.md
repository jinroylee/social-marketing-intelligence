# S27 correction round 1 summary

Base `4e1fd3027f19a5752535dc59ecb6999ec661068b`. Code head `5e247acb8df44552f84a45cead7dee205fdf4fc1`. Previous reviewed head `b489f0002e9ddbf234e640c61ca57ae3597516d7`.

- `AcquisitionPlan.check_steps` accepts a publication time of at most 100 characters, in a proposed step and in a stored scope.
- `check_steps` checks a stored scope and the stored limits with `validate_keyword_scope`, `ProfileSupplement.validate` and `OfflineRoute.validate`. A refused value gives `acquisition_plan_not_available`. A `capability` that is present must be an object.
- `IngestedEvidence.require_exact` is new. It raises `invalid_support_reference` when an assertion or metric ID does not belong to its named derivation in the workspace.
- The plan read shows a support value as unreadable when `require_exact` or `SupportReference` refuses one of its references.
- TR2 shows a plan version text only when it has 1 to 200 characters. Else that member is unreadable.
- `docs/knowledge.md` separates a purge call without a limit from a bounded call.
- ADR 0028, `docs/data-model.md` and `docs/tasks.md` name the tasks that get no plan.
- `docs/tasks.md`, `src/smi_tasks/plans/AGENTS.md` and `src/smi_ingestion/AGENTS.md` state the new read rules.
- Changed tests: `tests/test_s27_reads.py` and `tests/test_s27_docs.py`.
- No change of the schema, the client files, the catalogs or the contract.
