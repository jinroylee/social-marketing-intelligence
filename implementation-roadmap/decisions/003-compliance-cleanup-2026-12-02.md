# Apply the owner decisions of the 2026-12-02 compliance analysis

Issue: CC-2026-12-02 (work order compliance-cleanup, not a spec ticket)
Labels: wayfinder:task
Parent: [Route from the installed system to the approved intelligence workspace](000-product-map.md)
Assignee: Implementor
Status: applied on 2026-12-02 to `source/plan_source.json`, the templates, the W02 draft and the product docs. This record decides nothing more. The items under "Not decided" stay open.
Blockers: none.
Blocks: none.

## Question

Which changes to the specs, the trace and the product docs make them agree with `FR.md`, `POPOSAL.md` and the built tickets?

Source: the owner said, "Instead of creating clean up ticket, clean the up and apply your recommendations." The recommendations are in the compliance analysis summary, `.scratch/pilot-roadmap/analysis/fr-proposal-compliance/SUMMARY.md`. The decisions are in `.scratch/pilot-roadmap/answers/OWNER-2026-12-02-compliance-decisions.md`. The owner also set one rule for all text: use ASD-STE100.

## Decisions

| ID | Decision | Where applied |
| --- | --- | --- |
| C1 | `enrichment.propose` accepts only a scope that a human supplies until the owner answers W01. `campaign.recommend` does not call `regenerate`. A new acceptance item calls each tool directly. | S14 |
| C2 | S12 owns the regeneration offer: the completion event, the offer and the route that regenerates after the offer. S13 and S29 only show it. The offer never changes the saved shortlist. | S12, S13, S29 |
| C3 | S20 owns the product change that selects the live-page method versions after a W02 acceptance. The default stays version 1. The W02 draft also names the S23 and S24 live-page versions and stays a draft. | S20, [W02 draft](002-x-metric-measurement-time.md) |
| C4 | U1 stays not granted. The installed live keyword route returns at most one post for each task. The probe records the count that the verified route returns, instead of a corpus of a few hundred posts. | S05, S08, S31, U1 text |
| C5 | S10 built the inspector for campaign candidates only. Each ticket that needs a new selection kind names the kind and owns it. | S13, S14, S15, S18, S20, S22, S29, S10 status |
| C6 | S26 forms only choose among scopes that the trusted file defines. Rates, usage records, final reconciliation and meter recovery stay trusted Python operations. | S26 |
| C7 | S27 owns the reconciliation of task-built knowledge runs (`dataset_id` NULL). S41 depends on S27. | S27, S41 |
| C8 | Trend is deferred beyond the pilot. Decision S11-Q2 stands: trend stays unknown. | S16, S27, FR-P03 trace row |
| C9 | S23 and S24 depend on S09 and S02 and own their runtime and monitoring configuration extensions, with owner sign-off at close. In the pilot, only a human operator starts a semantic assessment. | S23, S24 |
| C10 | The shared contract lists the ten items of a consequential result. S12, S17, S18, S26 to S29 and S43 cite the rule and join the PROP-15 trace row. S36, S43, S44 and S45 use the shared monetary admission. | [Architecture](../architecture-target.md#shared-contract), those specs |
| C11 | S16 reads activation from the S11 activation facet and `components[].enabled`. The S09 promise of "actual activation" is removed. S16 shows the default of 50 posts for each day. | S09, S16 |
| C12 | Docs that describe installed behavior are corrected. `FR.md` and `POPOSAL.md` do not change. | `docs/local-review.md`, `docs/roadmap.md`, `docs/functional-requirements.md`, `docs/user-guide.md` |
| C13 | The ten built specs carry a "built" status line that names where the built truth is. Trace rows of built tickets carry the built foundation (`built_foundations` in the source). This closes known issue S11-R2-C5. | S01, S02, S03, S04, S06, S07, S09, S10, S11, S19, trace |
| C14 | Other text fixes: S28 oEmbed is reference-only; S31 to S34 lose copied rows; S40 counts 90 physical tables; S35 and S25 cite `docs/evaluation.md` and `docs/client-review-checklist.md`; S45 says that the product never activates an experiment; S36 and S43 follow `POPOSAL.md`. | S25, S28, S31 to S36, S40, S43, S45 |

## Not decided

- UD-03: is an EN and KO interface enough for the Japanese market in the pilot?
- S07: is a comparison that stops at 100 accounts "coverage not sufficient" (`FR.md`, coverage check)?
- W02: acceptance. W01: direction.
- U1: grant or narrow.
- The stale sentences in `POPOSAL.md` (explicit bounded workers, in the installed-runtime list and in the technology table) stay for the owner.
