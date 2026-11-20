# Route from the installed system to the approved intelligence workspace

Issue: W00
Labels: wayfinder:map
Parent: none
Assignee: coordinator / local product-design effort
Status: charted, implementation specifications planned
Blockers: none for charting. The Task 4 UI gate is satisfied by actual r2 approval.

## Destination

Deliver a shared decision map and an ordered set of specifications that a team can implement one at a time. Together, the specifications close the gap between the actual code and the full approved UI and product. Keep every FR. Keep the first local pilot, the actual readiness and the later proposal depth separate.

## Notes

The destination that the user stated explicitly includes implementation specifications. It overrides the usual wayfinder deliverable, which contains only decisions. The main deliverable is [the implementation sequence](../implementation-sequence.md). These documents support it: [gap analysis](../gap-analysis.md), [target architecture](../architecture-target.md), [traceability](../traceability.md) and the individual files under `task4/specs/`. These specs are build and validation contracts. They are not decision tickets.

Use [the local Markdown tracker of the repository](../../docs/agents/issue-tracker.md). It has no native parent or dependency relationship, and it has no Wayfinding operations section. This directory is the explicit fallback for this effort. The rules for the issues are:

- One issue file is one identity.
- Each issue has the Parent, Assignee, Status and named Blockers fields.
- The map uses only `wayfinder:map`. Each child uses only its `wayfinder:<type>` label.
- The decision frontier is the set of issues that are open, unassigned and have no open decision blocker.
- External prerequisites for implementation and evidence are listed separately. They must also be satisfied before a final resolution.
- Specs link their direct decision blockers and other specs by real relative paths.

To query the children and the frontier, run `python implementation-roadmap/source/verify_plan.py --frontier` from the repository root. The map intentionally does not list open issues. Find them with the query or in the directory. Before you work on a decision, claim it: assign its actual driver. Charting closes no tickets. This session will not resolve more than one decision issue. It will not simulate an exchange with a human.

Apply wayfinder, grilling and domain-modeling. Keep the distinctions that the root glossary makes between evidence, observation, interpretation, task, approval, publication and human decision. Before you change an interface, read the accepted ADRs and the owner contracts. This planning run wrote only `task4/` and `wayfinder/`. These are now `implementation-roadmap/` and its `decisions/`. The proposed glossary and ADR work is specified for implementation. It is not silently accepted now.

The accepted upstream evidence is in one location only: [the actual Task 1 decisions](../../.scratch/product-design-2026-11/task1-recovery/decisions.md) and [actual r2 approval](../../.scratch/product-design-2026-11/ui-review-status.md#actual-r2-approval). The authoritative current UI is the [r2 design](../../.scratch/product-design-2026-11/task3/r2/design-spec.md). Upstream decisions are not child tickets that this effort resolves again. Browser access stays declined. This effort has no authorization for code, providers, spending, email, commits or external publication.

## Decisions so far

This charting session resolved no child decision. This section will index the actual future resolution comments by named links. It does not copy their content.

## Not yet specified

The evaluation of candidates can show specific classes of unsupported claims, or an ambiguity of scope that cannot be reduced. Examine those again after there is actual candidate evidence. The known question about the successor contract is already a ticket, so this section does not repeat it. This map does not invent uncertainty about provider selection where a validated operator configuration is sufficient.

## Out of scope

These items are outside this planning effort: feature implementation, changes to the production schema and documentation, real provider and model execution, actual email, browser automation, deployment and commits. These items stay outside the product boundary:

- Creator contact. A creator is a person, group or organization that makes posts on social media and can promote a product. Contact means that the brand sends an offer to the creator.
- Content publishing (the release of posts on social platforms).
- Media buying (the purchase of paid advertising space).
- External campaign activation. A campaign is a planned, paid marketing activity for a brand. Activation is the start of that activity outside this workspace.

See [the glossary](../../GLOSSARY.md) for these terms. Specialized stores, or multiple agents only for UI appearance, are not requirements.
