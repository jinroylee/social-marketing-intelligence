# Compliance cleanup report (work order compliance-cleanup, 2026-12-02)

## Context

- Work order: `compliance-cleanup`. It applies the owner decisions C1 to C14 (`answers/OWNER-2026-12-02-compliance-decisions.md` in the control checkout) to the roadmap specs, the trace and the product docs. It is not a spec ticket.
- Start: HEAD `39f6def11137ace793269dc126650503af2c85d1`, clean.
- Commits:
  - `984b7b3` docs(roadmap): the plan source, the templates, the generated files, the W02 draft, decision record 003, the README and the verification output.
  - `c97e46e` docs(product): the C12 doc corrections.
  - The report commit (chore(scratch)): this report and `compliance-cleanup-evidence/apply_edits.py`.
- No product code, test, tool, AGENTS.md, CLAUDE.md, `FR.md` or `POPOSAL.md` changed. `git diff --stat 39f6def c97e46e -- src tests tools` is empty.
- No QUESTION item. No stop condition applied (see C6 for the safety-valve check).
- Lessons applied:
  - IMPLEM-007: the generators, the verifier, the static check and the recorder ran for real.
  - IMPLEM-014: the doc sentences that state the corrected behavior changed in the same work. The documented README commands ran, and regeneration at the start head gave a clean `git status`, so the generators are deterministic.
  - IMPLEM-016: in S26 and S31 to S34 I read every sentence of each field that states the old rule, not only the cited one.
  - IMPLEM-017: each decision maps to the changed fields and acceptance items in the table below.

## Method

- The specs, `traceability.md`, `traceability.json`, `plan.json`, `architecture-target.md`, `gap-analysis.md` and `implementation-sequence.md` are rendered. I did not edit them by hand.
- I edited `implementation-roadmap/source/plan_source.json` with the script `compliance-cleanup-evidence/apply_edits.py`. Each replacement must match exactly once, so the script fails on a drifted source. It ran once on the start source.
- I edited the template `source/architecture-target.md.tmpl` (C10).
- I edited the spec template in `source/build_plan.py` (C13). The status line and the trace foundation text are template text in that generator, so the decision needed this change. The change adds three things:
  - An optional `status` field of a spec. Without it, the line stays "planned, no implementation or validation claimed."
  - The assignee line "none. The spec is built." for a spec with a status.
  - An optional top-level `built_foundations` map that replaces the Task 1 installed-foundation text of a trace row. The trace header says so.
- Then `build_plan.py` and `write_sequence.py` regenerated the files, and `verify_plan.py --frontier` checked them.
- The product docs and `decisions/002-x-metric-measurement-time.md` are not generated. I edited them directly.

## Changes by decision

New acceptance items get the next number in their spec. For a UI spec, the appended shared UI check moves down by one: S12 to A08, S14 to A06, S16 to A06, S20 to A05. No other file refers to these anchors (`git grep`).

| ID | Files and spec sections changed |
| --- | --- |
| C1 | S14: outcome (an agent proposes only a human-supplied scope); interface (`enrichment.propose` accepts only a scope that the original human requester supplies until W01; `campaign.recommend` wraps only `CampaignStore.recommend` and does not call `regenerate`, FR.md:14); new **S14-A05** (call each tool directly; the server refuses an unapproved or changed digest, `proposal.approve`, an agent-drafted scope, a regenerate request and actor/origin/role fields). |
| C2 | S12: interface (S12 owns the completion event, the offer and the route that regenerates after the offer; the offer never changes the saved shortlist); integration (S13 and S29 only show the offer); new **S12-A07** (one completion event, one offer, unchanged shortlist, one successor after acceptance). S13 and S29: integration says that they only show the offer. |
| C3 | S20: scope (S20 owns the change that selects the live-page method versions in the review application and the local runtime after a W02 acceptance; the default stays version 1); new **S20-A04** (version 1 without acceptance; live-page versions after it; existing assessments keep their pinned version). `decisions/002-x-metric-measurement-time.md`: the Blocks line names S20; the drafted scope also names the live-page versions that S23 and S24 define; a new "Enablement" paragraph; the drafted docs/monitoring.md text names the review application and the local runtime; a comment records C3. The text stays a draft. |
| C4 | S05: config (U1 is not granted, the spec stays queued); scope (up to 10 keywords; the installed route returns at most one post for each task; the probe records the count that the verified route returns). S08: config and scope (same bound; the corpus size is the count that the S05 keyword row records). S31: scope (same bound; the row records the count). The U1 text in `user_decisions` (rendered in `implementation-sequence.md`) replaces "a few hundred posts". |
| C5 | Scope of S13 (task-lineage kind), S14 (scope-review kind), S15 (conversation-turn kind), S18 (graph entity and graph edge kinds), S20 (monitoring window and alert kinds), S29 (task and alert link kind): "S10 built the shared inspector for campaign candidates only. This spec adds and owns the … selection kind." S22: it uses the S20 window and alert kinds and owns each change that investigation and promotion need. S10 status line: "S10 built the shared inspector for campaign candidates only (decision S10-Q1)." |
| C6 | S26: rationale for S03 (forms select a scope that the trusted file defines); outcome; scope (forms only choose among file-defined scopes; rates, usage records, final reconciliation and meter recovery stay trusted Python operations; no browser form configures a rate, asserts a measurement or grants spending authority); interface (reads use `allowance/list/read`; the scope form uses the S03 `configure-cost-scope` path; `reconcile_usage` and `recover_meter` stay trusted operations that S1 reads); A02, A03 (no HTTP route sets a rate, records usage, reconciles or recovers a meter) and A04 (refuse a scope that the file does not define). |
| C7 | S27: scope (S27 owns the reconciliation of task-built knowledge runs, `dataset_id` NULL, after withdrawal or expiry, POPOSAL.md:164); new **S27-A05**. S41: new direct blocker S27 with its rationale, and a scope sentence. |
| C8 | S16 scope and S27 authority: "Trend is deferred beyond the pilot. Decision S11-Q2 stands: trend stays unknown." FR-P03 trace row: the same text in its built foundation (C13). |
| C9 | S23 and S24: new direct blockers S09 and S02 with rationales. S23 integration: the runtime can run the engagement assessment; S23 owns the runtime component list and monitoring configuration extensions, which need owner sign-off at close. S24 integration: only a human operator starts a semantic (model) assessment in the pilot; the cost actor is that operator (docs/monitoring.md); no recurring automatic model spend; the same ownership and sign-off sentence. |
| C10 | `source/architecture-target.md.tmpl`, "Shared contract": the ten items of a consequential result. S12, S17, S18, S26, S27, S28, S29 and S43 cite the rule. PROP-15 assignments add S12, S17, S18, S27, S28, S29 and S43 (S26 was there). S36, S43, S44 and S45 authority: "Every chargeable call (model, embedding or source) uses the shared monetary admission (FR.md:51, POPOSAL.md:166)." |
| C11 | S09 integration: "actual activation for S16" is removed. S16: rationale for S11 (the activation facet comes from the registry read); scope (activation from the S11 activation facet and `components[].enabled`; the schedule screen shows the default of 50 posts for each day, FR.md:45); new **S16-A05**. |
| C12 | `docs/local-review.md` (the answer default scope: a budget of 5,000 inspections and at most 20 members, as `docs/knowledge.md` states); `docs/roadmap.md` (installed-state paragraph: the optional `smi-runtime run` process; monitoring row: the runtime polls and registers volume detection, live X windows stay not assessable until W02); `docs/functional-requirements.md` (acquisition and monitoring rows: the optional runtime; "continuous deployment of workers and the scheduler" becomes "operation beyond the one local runtime process"); `docs/user-guide.md` (queued task row: without `smi-runtime run`, and a link to section 2.4). `FR.md` and `POPOSAL.md` are unchanged; POPOSAL.md:22 and :172 stay listed for the owner. |
| C13 | Status line "built" with the records that give the built truth, for S01, S02, S03, S04, S06, S07 (plan-gate decisions and clarifications, ADR 0024 for S07, docs) and S09, S10, S11, S19 (owner contract and the ADRs that it cites, docs; S19 also the W02 draft). `built_foundations` for 16 trace rows: FR-B08, FR-C01, FR-C02, FR-C03, FR-L01, FR-P01, FR-P03, FR-P04, FR-P09, OFR-C01, OFR-P01, OFR-E02, UD-01, UD-02, UD-03, PROP-23. FR-P03 closes known issue S11-R2-C5. `implementation-roadmap/README.md` explains the status line and lists decision record 003. |
| C14 | S28 scope: oEmbed stays reference-only, with no retained facts. S31 to S34: the copied interface, integration, recovery and config sentences are scoped to each row (S31 keyword activation; S32 metric capture age and topic activation; S33 detail field semantics; S34 email and local link only; the metric-readiness recovery sentence stays only in S32; recipient/sender configuration leaves S31). S40 migration: 90 physical tables (see below). S35: evidence adds `docs/client-review-checklist.md`; A01 adds the checklist cases; new **S35-A05** (docs/evaluation.md procedure: prior exposure, task order, manual answer before assistance, task times, inspected-post counts). S25: evidence and scope add the shared and S10 cases of the checklist. S45 interface: "The product never activates an experiment. The marketer or the data owner runs any design outside the product (POPOSAL.md:7)." S36-A04: a specialized store only when a relevance, recall or traversal benchmark fails (POPOSAL.md:179) or a measurable user relevance need is shown. S43 scope: the eight factors of POPOSAL.md:70-79; brand and product fit and content use the provisional S12 caption criteria until a factor contract replaces them. |

Decision record: `implementation-roadmap/decisions/003-compliance-cleanup-2026-12-02.md` lists C1 to C14 in one table, with the owner instruction as its source and the "Not decided" list. It uses the wayfinder headers that `verify_plan.py` requires for every file in `decisions/`. Its status is "applied", not resolved or closed.

## Judgments that the decisions left open

- **C4, S32 to S34.** The decision says that the text of S05, S08 and S31 to S34 states the keyword route bound. S32 (X), S33 (detail route) and S34 (email) do not use the keyword route. In them the sentence would be a copied row that C14 removes. I put the bound in S05, S08, S31 and the U1 text. S32 to S34 already depend on U1 through its `affects` list.
- **C5, S20 and S22.** The decision names both for the monitoring window and alert kinds. S20 lands first, so S20 owns the kinds; S22 uses them and owns each change that investigation and promotion need.
- **C3, the runtime.** S09 hard-wires volume v1 in the runtime. So "selects the live-page method versions" covers the review application and the local runtime. I wrote that in S20 and in the W02 draft.
- **C10, the count.** POPOSAL.md:91-99 has nine bullets. "The ten items" counts market coverage and source coverage separately. The template lists them as ten numbered items with the POPOSAL wording.
- **C10, the trace.** "Cite the rule" plus "change the trace rows" made me add the citing specs to the PROP-15 row, so that the row and the specs agree.
- **C6, safety valve: not triggered.** The approved OFR-S04 row names a "recovery dialog" and "S1 recover_meter and reconcile_usage". The approved design spec (`.scratch/product-design-2026-11/task3/r2/design-spec.md:170`) says "The prototype opens a recovery explanation and keeps live operator actions disabled. Current accounting configuration/reconciliation operations have no installed browser forms". Its S1 row (`:215`) says "trusted configuration/reconciliation/recovery; operator UI and commercial proof remain separate". M08 asks the reviewer to inspect and read, not to submit. So the approved UI needs no form that C6 forbids. S1 shows the recovery explanation and the trusted-operation evidence.
- **C13, built specs.** The status line says "built" without a close date, because I did not verify the S01 to S07 close dates. S01 to S07 have no owner contract file, so their line names the plan-gate decisions.
- **S40 count.** `CREATE TABLE IF NOT EXISTS` occurs 90 times in 21 `src/**/schema.sql` files, with 90 unique names. `docs/data-model.md` has exactly these 90 ERD entities, and `tools/check_docs.py` checks this coverage. No Python migration creates a table outside `schema.sql` (`git grep`).

## Cites checked

All cites that the decisions use held against the files at `39f6def`:

- FR.md:13, :14, :45, :49, :51.
- POPOSAL.md:7, :22, :49, :55, :57, :70-79, :89-99, :164, :166, :172, :179.
- `docs/costs.md:90` and `:173` (no browser form; no browser control form).
- `docs/monitoring.md:330` (the cost actor is the human operator who starts the operation).
- `docs/source-integrations.md:100` (at most one returned post).
- `docs/local-review.md:326`, `docs/roadmap.md:37` and `:59`, `docs/functional-requirements.md:39-40`, `docs/user-guide.md:1490` (stale as the summary says).
- `docs/tasks.md:771` (the known gap of task-built knowledge runs).
- `.scratch/pilot-roadmap/contracts/S11-contract.md` AC4 (the `activation` facet).
- The S40 analyst figure "now 90" is correct.

Wrong cites: none found. One wording nuance only: POPOSAL.md:89-99 has nine bullets, not ten (see C10).

## Findings that I did not apply (outside C1 to C14)

These analysis findings are not in the decisions, so I left them:

- S23-A04 names S31 (`{{provider-readiness}}`) for X metric readiness; the X row is S32.
- S05 still says that its evidence settles the S19 premises "before those specs finish" and feeds "the cadence and saturation configuration" of S19. S19 is built with W02 open.
- S29 does not say that it adds the email recipient, sender, link and transport keys to the S02 configuration.
- S12 does not list the S11 refusal codes; S20-A03 does not ask for the lower-bound and sample-kind labels; S14 does not mirror the S15 research-status check.
- Generator limits:
  - The trace "capability gap" cell is the outcome of the first assigned spec, also when that spec is built.
  - `verify_plan.py` prints "DEPENDENCY-READY FRONTIER: S01" (S01 is built) and counts record 003 as an "open child decision issue".
  - `implementation-sequence.md` has no built marker.
- POPOSAL.md:22 and :172 ("explicit bounded workers") stay for the owner (C12).

## Verification

- `python implementation-roadmap/source/verify_plan.py --frontier`: PASS. 45 specs, 94 direct edges (89 + 5 new blockers), 99 + 3 trace IDs complete, 1671 local links in 54 Markdown files resolve, r2 hashes and approval match. Output: `implementation-roadmap/verification/verification-results.txt`.
- `uv run --locked python tools/check.py --static`: exit 0. Guard with no diagnostic, ruff passed, mypy 0 changed Python files, import-linter 11 kept, documentation links, ERD coverage, symlinks and freshness passed, client catalogs 117 keys, Node 68 pass. Output: `implementation-roadmap/verification/static-check-results.txt` (the full output of the README command).
- Recorder: exit 0 through `dbtest_lock.sh --managed implementor`, on the clean head `c97e46e53347d20612c0a4c58de9a12e463b675b`, base `39f6def`, label `compliance-cleanup`. 5502 passed in 1:05:33. Diff coverage has no Python lines. No guard diagnostic. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/c97e46e53347-1796195563860551000-952fac541daf487fbb40d5be376655d7.json`.
