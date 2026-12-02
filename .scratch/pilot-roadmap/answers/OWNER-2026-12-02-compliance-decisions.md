# Owner decisions from the compliance analysis (2026-12-02)

Source: the owner said, "Instead of creating clean up ticket, clean the up and apply your recommendations." The recommendations are the ones in `analysis/fr-proposal-compliance/SUMMARY.md`. The owner also set one rule for all text: use ASD-STE100.

This file records each decision. The Implementor applies them in the work order `compliance-cleanup`. This work order is not a spec ticket and does not change the completed-ticket counter.

## Decisions to apply

C1. S14 agent tools.
- The tool `enrichment.propose` accepts only a scope that a human supplies. This stays so until the owner answers W01.
- The tool `campaign.recommend` does not call `regenerate`. Only a human action regenerates a shortlist (FR.md:14).
- S14 gets an acceptance item that calls each tool directly and shows that the server enforces the approval rule (FR.md:49, POPOSAL.md:57).

C2. Regeneration offer.
- S12 owns the offer: the completion event, the offer, and the route that regenerates after the offer.
- S12 gets an acceptance item for it. S13 and S29 only show the offer.
- The offer never changes the saved shortlist (FR.md:14, POPOSAL.md:49).

C3. W02 enablement.
- S20 owns the product change that selects the live-page method versions when the owner accepts W02. The default stays version 1.
- The draft text in `decisions/002-x-metric-measurement-time.md` also names the live-page method versions that S23 and S24 define. The text stays a draft. The owner accepts W02 separately.

C4. U1 stays not granted (parked).
- S05, S08, and S31 to S34 stay queued and need U1.
- Their text states the bound of the installed live keyword route: it returns at most one post for each task (docs/source-integrations.md:100).
- The promise of a corpus of a few hundred posts changes to: the probe records the count that the verified route returns.

C5. Shared inspector.
- S10 built the inspector for campaign candidates only.
- Each ticket that needs a new selection kind names the kind and owns it: S13 task lineage; S14 scope review; S15 conversation turn; S18 entity and edge; S20 and S22 monitoring window and alert; S29 task and alert link.

C6. S26 forms.
- Forms only choose among scopes that the trusted file defines.
- Rates, usage records, final reconciliation, and meter recovery stay trusted Python operations (docs/costs.md:90 and :173).
- Safety valve: if the approved UI mapping needs more than this, the Implementor stops and returns a QUESTION.

C7. Reconciliation of task-built knowledge runs (dataset_id NULL).
- S27 owns it. It reconciles these runs after a source is withdrawn or expires (POPOSAL.md:164).
- S41 states that it depends on this work.

C8. Trend signals.
- Trend is deferred beyond the pilot. Decision S11-Q2 stands: trend stays unknown.
- S16, S27, and the FR-P03 row of the trace say so.

C9. S23 and S24.
- Both add S09 and S02 as direct dependencies.
- Both own the extension of the runtime component list and of the monitoring configuration. This touches protected files, so each needs the owner sign-off at its close.
- S23: the runtime can run the engagement assessment.
- S24: only a human operator starts a semantic (model) assessment in the pilot. The cost actor is the human operator (docs/monitoring.md:330). The pilot has no recurring automatic model spend.

C10. Result statement (POPOSAL.md:89-99).
- `architecture-target.md`, section "Shared contract", lists the ten items.
- S12, S43, S17, S18, and S26 to S29 cite the rule.
- S36, S43, S44, and S45 get one invariant line: every chargeable call uses the shared monetary admission (FR.md:51, POPOSAL.md:166).

C11. S16 and S09.
- S16 reads the activation from the S11 activation facet and from `components[].enabled`.
- The S09 sentence "actual activation for S16" is removed.
- S16 shows the default of 50 posts for each day (FR.md:45) in the schedule screen.

C12. Documents that describe installed behavior.
- Correct `docs/local-review.md:326`, `docs/roadmap.md:37` and `:59`, `docs/functional-requirements.md:39-40`, and `docs/user-guide.md:1490`.
- Do NOT edit FR.md or POPOSAL.md. They are the authority texts. The stale sentences at POPOSAL.md:22 and :172 stay listed for the owner.

C13. Built specs and the trace.
- The ten built specs (S01, S02, S03, S04, S06, S07, S09, S10, S11, S19) get a status line that says "built" and names where the built truth lives.
- `traceability.md` and `traceability.json` are regenerated from `implementation-roadmap/source/plan_source.json`, after the rows for built tickets are updated there. This closes the known issue S11-R2-C5.

C14. Other text fixes.
- S28: oEmbed is reference-only.
- S31 to S34: remove the copied rows that do not belong.
- S40: the count of physical tables (count it from the data model; do not guess).
- S35: cite `docs/evaluation.md` (baseline before assistance, prior exposure, task order and times) and `docs/client-review-checklist.md`. S25 cites the checklist.
- S45: reword "activation outside the internal system" so it cannot mean activation that the product starts (POPOSAL.md:7).
- S36 and S43: align the wording with POPOSAL.md:70-79 and :179.

## Not decided (stay open for the owner)
- UD-03: is an EN and KO interface enough for the Japanese market in the pilot?
- S07: is a comparison that stops at 100 accounts "coverage not sufficient" (FR.md:13)?
- W02: acceptance. W01: direction.
- U1: grant or narrow.
