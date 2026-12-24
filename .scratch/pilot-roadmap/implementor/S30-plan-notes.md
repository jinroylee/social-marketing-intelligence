# S30 plan notes (implementor2)

Ticket: S30-plan. Spec: `implementation-roadmap/specs/30-plans-and-quality.md`. Contract: `contracts/S30-contract.md`. Base: `a23a75a6` (coord, S26 merged as `f42583b7`).

## What I read

- The spec, the trace rows FR-A01, OFR-E01, OFR-X01, PROP-01–04, PROP-15, PROP-16, and the accepted UI design `.scratch/product-design-2026-11/task3/r2/review-guide.md` §M11 ("Separate plans, outcomes and real review").
- The planning owner (`smi_campaigns/planning/`, 251 lines) and the quality owner (`smi_review/quality/`, 423 lines) in full; `docs/evaluation.md`, `docs/planning.md`.
- The legacy page `planning_views.py` and the planning branches of `app.py` (GET `/campaigns/{id}/planning`, POST `/plans` and `/notes`, the 422 error branch).
- The validity ports (`IngestedEvidence.validity`, `KnowledgeQueries.validity`, `RecentSnapshot.validity`, `campaign_reads._support_owners`), `compose_governed`, the shared freshness controller and the S20 and S26 client patterns.
- The interface lists of the S20, S21 and S22 contracts, the S26 contract (template), the edge-case catalog and my lessons file.

## Findings that shape the contract

1. **The legacy page is a form page.** P1 replaces it. The page address `/campaigns/{id}/planning` stays as a shell, so the two C1 links (`workspace.mjs:366`, `decision-briefs.mjs:386`) need no change. The two form POST routes are retired. I listed 46 parity items from the base render.
2. **"Independently reachable".** The navigation entry `learning` points at `/` today with the help text "Open a campaign to review measurement and learning." I move it to a new address `/learning`. That view lists the workspace packets and the campaigns (from the installed `GET /api/v1/campaigns`), each with its planning link. The help text stays true, so no catalog text changes.
3. **Notes are source-dependent; plans are not.** A plan holds human text and catalog IDs only, so LR2 is source-free. A note inherits every support row of its shortlist, so LR3 is governed. The planning owner has no validity port; the campaign owner already composes the support and knowledge ports in `_support_owners` for comparisons. I add one public campaign read, `shortlist_owners`, and the planning owner calls it. That keeps the dependency direction (planning → campaigns).
4. **Packets are source-dependent.** The packet read shows original captions. The quality owner `_view` already reads the right owners (`statuses`), but it returns no validity metadata. QO2 `preview` adds it in the same transaction: support plus knowledge for answer and recommendation, `recent_x` for a semantic alert.
5. **Stored JSON goes through the driver.** Both owners select whole JSONB columns (`document`, `manifest`, `attribution`, `body`) and timestamptz columns. A tampered row raises inside psycopg, so the P1 reads would answer 503. Ticket rule 3 forbids that. I reuse the S26 fetch rule: text plus `tolerant_loads`, and `isfinite` for times. For the quality owner this also changes the CLI `read` (a marker in place of an exception). I record that as an intended change (E90).
6. **Replay order.** `save_plan` and `add_note` read the shortlist support and check the reference before they look up the saved request. An exact replay after a withdrawal therefore gives a refusal, not `duplicate`. C6.9 and IMPLEM-019 require the saved request first. PO1 moves the lookup. Python callers see the change only on a replay (E142).
7. **Export has no disposition.** `export` returns the packet read for a new request and for a replay alike. A receipt needs `exported` or `duplicate`, so QO1 adds `export_with_disposition`, the S20/S22 pattern.
8. **No length bounds.** `smi_campaigns.contracts.text` checks only that a string is not blank. A plan field or a note can be any length, so a page can pass the 1 MiB reply. I put bounds in the P1 parser (S30-Q3) and let `reply.bounded` handle older long rows.
9. **"Original language" has no producer.** No source owner records a language for a caption. The spec asks for it in the packet envelope. I show `not_recorded` (S30-Q2) and keep the text unchanged.
10. **"Packet preview", not review entry.** The spec scope is plan/note forms and the packet preview. The quality AGENTS says the HTTP application does not manufacture review receipts. A03 says no record exists until a real reviewer submits one. So P1 has no review form; the screen names the CLI step (S30-Q1).
11. **No DDL.** All needed fields exist. The installed-table count stays 98, so the count rows of S21 and S22 are not affected by S30.

## Design options I compared

- **One read for the campaign view vs. separate reads.** One read would mix source-free plans and governed notes; a withdrawal would withhold the plans too. Separate reads (LR1 context, LR2 plans, LR3 notes) keep the plans visible. Chosen: separate.
- **Packet list per campaign vs. workspace.** The C1 link opens a campaign, so the campaign view shows its recommendation packets. Answer and alert packets have no campaign, so `/learning` lists all. One read LR4 with an optional `campaign` filter serves both. The filter reads `manifest #>> '{result_context,campaign_id}'` in SQL, so a damaged manifest cannot raise.
- **Packet cursor.** S26 used an encoded `(time, id)` cursor. Here the packet ID alone is enough: the owner finds `(exported_at, id)` of that row in SQL and pages with a row comparison. PostgreSQL orders `infinity` without a Python conversion. It is simpler, and C2.11 rows cover it.
- **Reducer shape.** One reducer for three form kinds with separate facts for each form (R6), the S20 pattern (one state for each topic key). The fact list follows S16/S20: draft, in flight, uncertain, conflict, edited since send, receipt floor, base head.
- **Note text on a support refusal.** The legacy page cleared the submitted text when the support was unavailable (`test_note_error_page_does_not_echo_withdrawn_source_text`). The spec says lost support withholds copied note text. So F1 ends for that one reason and the text leaves the state. Other 409s keep the draft.

## Shared-file overlap with the first writer (S21, S22)

Additive edits only: `app.py` (a route tuple entry and three shell branches; I also remove the planning branches, which S21/S22 do not touch), `views.py` (one function), `http.py` (three assets), `entry.mjs` (one import, one branch), `catalogs.mjs` (one `learning.*` block per locale), the three smi_review `AGENTS.md` files, the shared docs, and the tests `test_decisions_commands.py` and `test_graph_screen.py`. S30 touches no file under `src/smi_monitoring/` and no monitoring or investigation client module. `navigation.json` is not in the S20–S22 lists.

## Questions for the product owner

**S30-Q1 — Review records from the browser.**
- (a) No browser form. A reviewer submits through `tools/operational_quality.py record`; P1 shows the packet, the pending verdict and the fixed instruction text. **Recommended**: the spec scope says "packet preview", A03 needs a real reviewer action, and the quality owner rules keep the HTTP application from making receipts.
- (b) A P1 review form for the server human actor, with every field the owner `validate` needs. This is a larger form and a second reducer, and it moves human attestation into the browser.

**S30-Q2 — "Original language" in the packet envelope.**
- (a) Show `not_recorded` for each text and keep the text unchanged. **Recommended**: no producer records a language; a guess would be a fabricated fact.
- (b) Show the brief `target_market` (KR, JP) as the language. A market is not a language, and answer and alert packets have no brief.
- (c) Add a reviewer-supplied language to the record body. This changes `records.validate` and the template, so old records and the CLI change.

**S30-Q3 — Field bounds for plans and notes.**
- (a) Bounds in the P1 parser only (plan text 2,000, gaps 20 × 500, products 50 × 200, note 4,000, support IDs 100). The owner keeps its rules for Python callers; old long rows show through the reply rule. **Recommended**: smallest change, no effect on other callers.
- (b) The same bounds in `MeasurementPlan.document` and `DecisionNote.document`. One rule for all callers, but Python callers and the examples could start to fail.

**S30-Q4 — Who may export a packet from the browser (LC3).**
- (a) The server human actor, as for LC1 and LC2; no new setting. **Recommended**: export writes no judgment, and the owner already pins the exact membership.
- (b) A new trusted setting such as `[review].quality_reviewer`, as S26 did for the spending operator. This needs configuration, flag and digest rows.
- (c) No browser export; the CLI only. Then P1 is a pure preview, and the campaign view cannot start a packet.

**S30-Q5 — Note citations.**
- (a) LC2 accepts `support_ids` (the owner field); the P1 form sends `[]` and has no picker. **Recommended**: keeps the form small; the owner rule for cited support is tested through the API.
- (b) A citation picker from the R14 selected evidence. This adds a governed read to the note form and more checker state.

**S30-Q6 — Existing test edits.** Approve the 5 entries of the contract table "Existing tests that S30 changes" (two planning HTTP tests, one retirement test, the route union and `STATIC_FILES`). Each keeps its owner facts; no assertion becomes weaker.

**S30-Q7 — LC3 result kinds.**
- (a) LC3 accepts all three kinds that the owner supports; the P1 screen offers the export only for a generated shortlist of the campaign. **Recommended**: the API follows the owner; answer and alert packets are reachable through the API and the CLI.
- (b) LC3 accepts `recommendation` only. Smaller test surface, but a second rule beside the owner kind list.

## Known limits of this plan

- The full-lane row count is 153 E rows and 46 parity items. The ticket gives no row limit for a product ticket (the 40-row limit applies to harness tickets).
- The size is M in the spec. The owner changes (PO1, QO1–QO4, `shortlist_owners`) and the reducer make it a large M.
- The S20 and S26 parity tests use recorded fixtures with the base navigation. I expect them to pass after the navigation change, but I did not run them for this plan.
