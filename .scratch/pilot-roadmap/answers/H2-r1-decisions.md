# H2 round 1 — intent decisions

These decisions preserve H2's spec, plan gate and round-0 constraints. They decide intent only; correctness votes remain separate. Counts: five items decided; four in scope for explicit correction/evidence (C5, C8, C9, C12), one intended refusal with a required documented workflow (C7); zero out of scope, zero escalations.

## C5 — DECISION: in scope

Correct the durable ADR's dependency on the private implementor artifact; do not change the reader exclusion or docs checker. Keep the existing benchmark summary and qualifications in the ADR, and replace the scratch hyperlink with plain historical provenance identifying the artifact as private implementation evidence unavailable in reader projections; do not copy that private report into the public profile. A refusal for any remaining missing/excluded document target must identify the source document and normalized repository-relative target without reading or printing target contents.

Contract row (add):
| R126 | C5 | Real candidate contains ADR 0024 and a durable document with a missing/fixed-excluded local target. | ADR 0024 retains its benchmark facts and limitations without a link requiring private implementation material; otherwise publication exits 1 before ready and reports source document plus repository-relative target, without target contents. Fixed exclusions and docs checks remain unchanged. | AC3, AC5–6, R87, R89 |

CONSTRAINT: The implementor may make this narrow ADR link/provenance correction in H2; the private artifact remains excluded.

Rationale: The pre-existing link now prevents the required real repository workflow. Removing the durable document's dependency fixes the composition problem without weakening reader boundaries or misrepresenting benchmark evidence.

## C7 — DECISION: configuration drift refusal is intended

Keep status/run/accept/refresh/remove refusals after the declared role configuration changes. The supported reconfiguration sequence is: retain the old non-secret configuration, wait for the role to become idle, remove under that old configuration, edit inputs/label/credential reference, then create a new generation; if edited prematurely, restore the old configuration first. Document and demonstrate this sequence for each listed configuration class, preserving outputs and refusing active/stale leases; no automatic repair or new reconfiguration command is required.

Contract row (add):
| R127 | C7 | Change inputs, label or credential reference for a managed role; then perform documented retirement/recreation. | Changed configuration refuses existing generation with exit 1 drift. Restoring its old configuration permits idle validated removal; applying new configuration and creating yields a new generation. Outputs remain retained and active/stale leases still block retirement. Documentation instructs removal before editing and restoration after a premature edit. | AC3, AC6, AC12, AC14, R108 |

CONSTRAINT: Reconfiguration uses validated removal with the old configuration followed by creation with the new configuration; changed configuration never authorizes use or deletion of an existing generation.

Rationale: Round-0 Q5 already permits restoring declared state and retiring/recreating. This finite workflow satisfies that obligation without a second authority for lifecycle validation; ordinary content-at-SHA refreshes with unchanged input declarations remain supported.

## C8 — DECISION: in scope; absent operations have no layout initialization side effects

With valid configuration and an absent role, run exits 1 with absent status and remove succeeds idempotently with exit 0. Neither creates tool directories/state/output nor changes existing permissions or resources; apply this to an uninitialized layout and an initialized layout without that role.

Contract row (add):
| R128 | C8 | Valid configuration names an absent role, in initialized or uninitialized layout; invoke run or remove. | Run exits 1 absent without launching; remove exits 0 absent. Neither initializes layout directories, changes permissions, nor creates/removes state or output artifacts; existing resources remain unchanged. | AC1, AC14, R63–64 |

CONSTRAINT: Absent-role run and remove do not initialize or mutate the layout.

Rationale: An unsuccessful run and an idempotent absent removal should not unexpectedly make an operator's layout directory unwritable. This clarifies lifecycle side effects rather than changing lease or readiness policy.

## C9 — DECISION: in scope; dispatch and execution identifiers occupy separate namespaces

Use `outputs/<role>/<generation>/dispatches/<dispatch_id>/` for request.txt/result.md and `outputs/<role>/<generation>/runs/<run_id>/` for execution logs/result.json/events. Equal identifier strings are permitted across those namespaces; run IDs remain exclusive within their run namespace, and dispatch completion still matches role/generation/dispatch identity. Document that result.json records command execution, while result.md is coordinator-routed worker completion; a dispatch can cite multiple run results and command success alone never completes it.

Contract row (add):
| R129 | C9 | Write a dispatch request, then execute a command using the same identifier string; retry that run ID and inspect old generations. | First execution proceeds in the separate runs namespace, leaving the dispatch request intact; duplicate run ID refuses. Handoff/wait use dispatches namespace and explicit identity; execution result.json is not worker result.md, and old generations cannot complete new dispatches. Coordinator integration and acceptance paths use the same documented layout. | AC7, AC13, AC16, R108 |

CONSTRAINT: Dispatch artifacts and execution artifacts use the distinct namespaces above; all repository callers, acceptance evidence paths and coordinator handoff consumers agree on them.

Rationale: Separate namespaces remove the collision for every identifier without reserving undocumented magic prefixes or building a new orchestration engine. This refines Q14/R108 without changing completion authority or transport ownership.

## C12 — DECISION: in scope; retain actual lock-separation results

Acceptance evidence must contain, or immutably reference with a content hash, the actual same-key probe receipt for that acceptance attempt: three named role acquisitions true while held concurrently, fourth review acquisition false, and release/cleanup outcome. Record only non-secret role labels/binding identities and observation identity/time; never DSNs or credential values. Missing, failed or mismatched probe evidence makes acceptance incomplete/nonzero; an existing production probe may supply the receipt without an extra duplicate probe.

Contract row (add):
| R130 | C12 | Provisioned acceptance runs the real same-key lock-separation probe; receipt is present, absent, failed or belongs to another binding/attempt. | Acceptance retains the actual three-true/fourth-review-false observations and cleanup outcome tied to its role bindings/attempt, directly or by hashed immutable reference. Missing/failed/mismatched evidence is incomplete with nonzero exit; child success is not substituted for the receipt. No credentials are recorded. | AC10–11, AC19, R69, R116 |

CONSTRAINT: Successful acceptance retains verifiable actual lock-probe outcomes for its own bindings and attempt, in addition to paired-suite and overlap evidence.

Rationale: Enforcing a prerequisite is useful but does not supply the retained evidence already required by AC10/R69. A small receipt closes that evidentiary gap without new database behavior.

## CONSTRAINTS (neutral; additions ready to paste)

26. Correct ADR 0024's private artifact link as in R126; preserve benchmark facts/limitations, fixed exclusions and docs checks. Missing/excluded document targets report the source document and repository-relative target without target contents.
27. Reconfiguration uses idle validated removal under the old configuration, then new configuration and a new generation. Premature edits require restoring the old configuration; outputs are retained, and active/stale leases block retirement.
28. Absent-role run exits 1 absent and remove exits 0 absent; neither initializes nor mutates layout directories, permissions, state or outputs.
29. Dispatch artifacts use `outputs/<role>/<generation>/dispatches/<dispatch_id>/`; execution artifacts use `outputs/<role>/<generation>/runs/<run_id>/`. Equal IDs across namespaces are valid; duplicate run IDs remain refused. Execution results do not constitute worker completion. All callers and coordinator handoff consumers use these paths.
30. Successful acceptance retains actual same-key lock acquisition and cleanup results tied to its bindings/attempt: three simultaneous role acquisitions true and fourth review acquisition false. Missing, failed or mismatched receipt makes acceptance incomplete/nonzero; no credentials are recorded.

## ESCALATE

None. No spec requirement or prior binding constraint is weakened; no protected-file approval is granted by this report.
