# Do the 45 tickets still comply with FR.md and POPOSAL.md? (2026-12-02)

Method: 7 read-only analyst agents, each with the same brief (BRIEF.md), each reading FR.md and POPOSAL.md in full, then the specs of its group; built tickets (S01-S04, S06, S07, S09, S10, S11, S19) were also checked against what was built and decided. Per-group reports: g1..g7 in this folder (865 lines, every claim cited with file:line). Coordinator check: about 20 of the cited lines were re-read against the files; all held except as noted in "Limits".

## Result
- CONFLICT (a ticket contradicts an FR or Proposal sentence): **0** in 45 tickets.
- DRIFT (unrecorded narrowing, or stale or inconsistent text): **37 distinct** (39 raw; 2 are counted twice).
- NOTE (worth knowing, no action): 127 raw.
- Verdicts: COMPLIES 2 (S01, S38); COMPLIES WITH NOTES 20; DRIFT 23.
- No ticket adds behaviour that FR.md and POPOSAL.md exclude (no publishing, creator contact, media buying, or campaign started by a signal). Every narrowing the analysts found in built tickets is recorded (Answerer decisions, ADRs, U/W items), except the ones listed below.
- Main pattern: the drift is not a wrong direction. The spec files were written before S02-S11 and S19 were built, and they still describe those tickets as larger or different than built.

## Findings that need an owner decision (ranked)
1. **S14 agent tools and the server-side approval rule (FR.md:49, POPOSAL.md:57).** The spec lists `enrichment.propose` as an agent tool, but ADR 0018 requires the human to supply the exact scope, and W01 is still open. `campaign.recommend` wraps `regenerate`, which FR.md:14 allows only after an explicit human action. No S14 acceptance item calls the tools directly. Recommended: human-supplied scope only until W01; `regenerate` stays human-only; add an acceptance item that calls the tools.
2. **Regeneration offer has no owner (FR.md:14, POPOSAL.md:49).** "Notify the user and offer to regenerate" is promised by the trace row FR-A07, but S12-A04 only says "regenerate explicitly". S13 and S29 do not cover the offer. Recommended: add the offer (inbox event and route) to S12 acceptance.
3. **W02 and live X alerts (FR.md:32).** S19 built the live-page methods, but both composition roots build version 1 only, and the drafted W02 text names only S19's two versions. S23 and S24 depend on W02 for their versions, and no spec owns the enabling change. Until W02 is answered, no live X anomaly alert can fire.
4. **U1 (live authorization and credentials) has been unanswered since 2026-11-07.** It blocks S05, S31-S34. The checkpoint pack did not ask. The installed live keyword route returns at most one post per task (docs/source-integrations.md:100), so the "few hundred posts" corpus that S05 and S08 promise, and N = 50 per day (FR.md:45), are not reachable on it. Docs record that no yield of fifty is claimed; S05, S08 and the U1 request text do not say so.
5. **Shared inspector (S13, S14, S15, S18, S20, S22, S29).** All assume S10 built a general evidence inspector. S10 built it for campaign candidates only (decision S10-Q1). No spec owns the new selection kinds (task, scope review, conversation turn, graph entity or edge, alert).
6. **S26 reverses a built rule without a record.** `docs/costs.md:90,173` and `docs/local-review.md:258` say no browser form can set a rate, assert a measurement or grant spending authority. S26 plans forms. Recommended: forms only select file-defined scopes.
7. **S09 follow-up ticket was promised and never filed** (S09-contract.md:273): reconcile task-built knowledge runs (dataset_id NULL) after source withdrawal. Live discovery and approved enrichment produce exactly those runs, so POPOSAL.md:164 (revocation propagates) is only partly met. S41 does not name it.
8. **Trend signals (FR.md:45, POPOSAL.md:55) have no owning spec.** S11 delivers recency and engagement; trend is always unknown (recorded S11-Q2). S27 lists the trend row but delivers nothing for it. Recommended: state that trend is deferred beyond the pilot.
9. **S23 and S24 runtime registration.** Both say the runtime registers their assessments. S09 built a closed component list and volume-only detection; semantic detection by the runtime was out of S09's scope. S24 has no stated authority for recurring metered model calls (FR.md:51, POPOSAL.md:105).
10. **Result statements (POPOSAL.md:89-99).** S30, S44, S45 cite the ten-item rule but do not list the items as acceptance checks; S12, S43 and the graph and spend tickets do not cite it. S36, S43, S44, S45 say nothing about spending.

## Smaller findings (no owner decision needed; fix in the spec text or docs)
- Stale docs: `docs/local-review.md:326` (says 100 publications and 20 members; built is a 5,000-inspection budget); `docs/roadmap.md:37,59`, `docs/functional-requirements.md:39-40`, `docs/user-guide.md:1490`, POPOSAL.md:22 and :172 (workers described as explicit-only, but S09's runtime is built).
- S09 spec promises "actual activation for S16" in health(); the built health() has no such key (S16 repeats the promise).
- S16 retires the legacy schedule form, whose default of 50 posts per day is the only place that default lives.
- S28 says oEmbed is "limited to identity and title"; built docs say reference-only, with no retained facts.
- S31-S34 carry copy-pasted rows (for example "validate email" in non-email rows); S40 says 85 tables (analyst: now 90, not verified by me); S35 acceptance is weaker than `docs/evaluation.md`; S25 and S35 ignore `docs/client-review-checklist.md`; S45 "activation outside the internal system" should be reworded so it cannot mean product-initiated activation (POPOSAL.md:7); S36 and S43 wording against POPOSAL.md:70-79 and :179; S04 ships no Japanese UI (UD-03).
- Planning snapshots (`traceability.md/.json`) are stale (known issue S11-R2-C5); the built-ticket spec files still say "planned, no implementation claimed".
- Inherited known issues that the next tickets will meet: S10 stored-JSON decode limits (no follow-up ticket exists), S11 R1-C12 and HG3.

## FR and Proposal clauses without a working owner
Found by the analysts, not by a full independent matrix: FR.md:45 trend signals (none); POPOSAL.md:164 for task-built runs (follow-up unfiled); FR.md:49 tool enforcement and FR.md:14 regeneration offer (owner on paper, no acceptance item). All other clauses the analysts looked at have an owning ticket.

## What this changes in the plan
- No ticket needs to be dropped or reordered for compliance reasons. S05 and S08 lose their "early" value as long as U1 stays open.
- New work that appeared: (a) one docs and spec-text cleanup ticket; (b) the S09 reconcile ticket; (c) the S10 stored-JSON follow-up; (d) an owner for W02 enablement and for the shared inspector kinds. Most of the rest can be fixed at each ticket's plan phase, because I can attach that ticket's findings to its plan ticket and Answerer cards.

## Limits of this analysis
- Analysts read and reasoned; nobody ran code, tests or the product for this check.
- Coordinator spot-check: about 20 citations re-read; all held. Partly checked: the claim that both composition roots build version 1 (`src/smi_review/app.py:124` only shows the threshold wiring); not checked: S40 "now 90 tables". S26 is now verified: spec line 28 plans "protected operator forms for scope/route/ceiling configuration, pause, final reconciliation and meter health recovery", against `docs/costs.md:90,173` ("No browser form can configure a rate ... There is no browser control form").
- "Clauses without an owner" is the analysts' union, not a separate full matrix. The traceability file itself is stale, so I did not rely on it.
