## H5-A7-Q1 — Ingestion and monitoring (docs/monitoring.md, architecture.md, ADR 0022)
Situation: Docs say "Lower-level ingestion imports no monitoring schema, callback or private SQL". No ingestion module imports monitoring directly. The entry point reaches monitoring only indirectly: smi_ingestion.cli -> smi_runtime -> smi_runtime.runtime -> smi_monitoring.polling.codes. The approved rule allows only two import exceptions, and neither covers this edge.
Requirement: "Write a forbidden-import contract for each stated dependency rule with only the two named exceptions."
Options:
  (a) leave the entry-point modules (smi_ingestion.cli, smi_ingestion.__main__) out of this contract's source; this widens the entry-point exception;
  (b) this one contract checks direct imports only (indirect chains are not checked for it); all other contracts stay indirect-aware;
  (c) add a third ignored edge, smi_ingestion.cli -> smi_runtime;
  (d) no contract; record the statement as not enforced.
Proposal: orchestrator: (b), the docs sentence is about direct imports and no exception list grows.
Checked facts:
  - No direct ingestion -> monitoring import exists at the head.

## H5-A7-Q2 — ReviewApp clause (smi_review/configuration/AGENTS.md)
Situation: The text says "domain stores and `ReviewApp` must not import its parser or CLI adapters". The parser is configuration.settings and the CLI adapters are configuration.entrypoints. Domain stores are already covered by another contract.
Requirement: same as Q1.
Options:
  (a) smi_review.app must not import any smi_review.configuration module;
  (b) smi_review.app must not import smi_review.configuration.settings or smi_review.configuration.entrypoints only;
  (c) every smi_review module except smi_review.server, smi_review.__main__ and the package root must not import smi_review.configuration;
  (d) no separate contract.
Proposal: orchestrator: (b), it matches the sentence and nothing more.
Checked facts: every option holds at the head.

## H5-A7-Q3 — Task schedules (smi_tasks/schedules/AGENTS.md)
Situation: "Keep runtime imports acyclic through injection/type-only task references". Today smi_tasks.schedules imports smi_tasks only under TYPE_CHECKING.
Requirement: same as Q1.
Options:
  (a) contract: smi_tasks.schedules must not import the other smi_tasks modules, type-checking imports excluded;
  (b) no contract; it is an injection rule, not a forbidden import.
Proposal: orchestrator: (a), it keeps the real property checked and holds today.
Checked facts: the tool supports excluding type-checking imports.

## H5-A7-Q4 — Tasks public seam (smi_tasks/AGENTS.md)
Situation: "keep this public seam free of accounting imports" names one method (resolve_cost_attribution) of smi_tasks.store. The module smi_tasks.store imports smi_costs, so a module-level contract fails unless the product code is split. A split is outside this ticket (AC13).
Requirement: same as Q1.
Options:
  (a) no contract; it stays a review rule because the check cannot see method-level imports;
  (b) a contract, which needs a product module split (out of scope).
Proposal: orchestrator: (a).
Checked facts: smi_tasks.store imports smi_costs today.
