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

## Gap merge

Inputs: `reviews/S30-contract-gaps.md` (G1–G45, 14 questions of intent, the items that cannot be tested, 12 existing tests that the contract did not list), `reviews/S30-constraints.md` and `answers/S30-g1a-decisions.md`, `answers/S30-g1b-decisions.md`. I copied the 14 decisions into `reviews/S30-constraints.md` as `S30-G<n> (Answerer, decision <x>): <RULE>` lines. Base for the code check: `cb89eb7a`.

### Changes for each decision line

- S30-G4: definition "P1 field bounds" and E157: `""` and blank optional text give 400; only null means unknown; the form sends null.
- S30-G6: definition "Request rule": owner reads `request_holder` in the planning and the quality owner, a `guard` keyword on the owner writes, run inside the campaign lock (LC1, LC2) or the workspace advisory lock (LC3). I added a request lock (`learning-request:<workspace>:<request_id>`), because the campaign lock and the workspace lock do not serialize two commands on two targets (E159).
- S30-G16: AC3 `export_offered` (generated, current-KB, `selected_count` above 0); `add_note` stays coarse; E170.
- S30-G23: AC10: null leaves for lost permission; withheld only for broken metadata or an expired lease; the client shows `learning.withheld` and no attribution; AC23 docs; E177.
- S30-G24: AC5 synthetic owner entry; E178.
- S30-G27: AC14, R12, F8 `confirmed` and the `confirmExport` control; LR1 `packet_count`; E181.
- S30-G28: LR4 hides synthetic packets; cursor and count ignore them; E182.
- S30-G32: AC10 third bullet follows the owner `assessment`; E186.
- S30-G33: AC14, R8, AC23; E187.
- S30-G38: `checkSaved` removed from AC16 and AC18; E113 is now the resend row.
- S30-G39: the `learningEvent` table of AC16; E192.
- S30-G41: R4 drops the later pages; E194.
- S30-G43: AC16 keeps the state for each campaign across views and Back; E196.
- S30-G44: parity decision rows P63, P64, P65; E197.

### Changes for the other gaps (gap table output made binding, with the code facts)

- G1, G2: definition "Router-first refusals" from `api/contracts.py` (`parse_json`, `request_identity`). Code fact: the router admits the envelope key `target`, so `target` reaches the P1 parser and gives 400 `invalid_learning_payload` (the gap table said `invalid_request`). E154, E155; E55 and E56 no longer hold router cases.
- G3: definition "Admission check" (`reply.storable` with the route reason); E53 names reason `invalid_learning_payload`; E156 for GET values.
- G5: definitions "Length" and "Blank text" (the 29 code points of Python `str.isspace`; the S15 client list `BLANK_CODE_POINTS` of `composer.mjs` holds U+200B and U+FEFF, so S30 has its own list); E158.
- G7: definition "Check order of each command". Winners: actor before request holder (LC3: 503); request holder before head (LC1: `learning_request_conflict`); LC3 result existence before the request holder (404), because the holder read runs inside the workspace lock after `_view` (S30-G6 and the installed lock order). E160.
- G8: LC3 reads its own saved request before `_view`, so a changed-body replay is 409 `review_request_conflict` and a replay over an unreadable result is `duplicate`. `export` keeps its order for the CLI. E161.
- G9: E36 and E37 also pass at the base; E162 and E163 prove PO1 (base order gives `planning_reference_mismatch` or `shortlist_not_found`).
- G10, G11, G12: AC12 and AC7; E164, E165, E166.
- G13: new owner change PO2 and owner code `planning_state_unreadable` (brief document, catalog document, missing catalog); damaged shortlist rows read by campaign-owner reads stay 503 (out of scope). E167.
- G14: QO4 covers every packet and record fetch; `record` raises `operational_review_state_unreadable`. E168.
- G15, G17, G18: LR1 is one planning-owner read `context` over a new campaign read `learning_context` in one transaction; `packet_count` is a quality-owner read in a second transaction. E169, E171, E172.
- G19: definition "Document reader" and the tolerant fetch rule with `marked_loads` and `bounded`; E23 has one result for each input; E173.
- G20: AC4: stored values in full; the form shows `learning.form.tooLong`. E174.
- G21: E175 client parse rule (the base parse plus `\r\n`).
- G22: definition of LC1–LC3 value forms; E176.
- G25: risk flag "Lock order"; E179.
- G26: AC9 `sources` holds every query member; AC21 fixtures from the real producers with NFC and NFD forms; E180.
- G29: LR4 item keys, `packet_count` with the filter, the tie (`packet_id` descending), the damaged filter value; E183.
- G30, G31: AC9 capped lists and `truncated_fields`, cut of review text at 2,000; semantic text keys; E184, E185.
- G34: AC15 leaf kinds and seven more maps; E188.
- G35: help text kept with its reason (the `/learning` view lists campaigns); `/learningx` follows the installed prefix rule. E189.
- G36: AC1 other paths. Code facts: the page application does not percent-decode a path, and the 8,192-byte target bound applies only to `/api/v1` (the gap table said 400 for a shell path); a 7,000-character segment gets the shell. `HEAD` gives 501 (no `do_HEAD`), as at the base. E190; E06 has one result for each input.
- G37: index campaign list: key `learning-campaigns:<cursor>`, `limit=20`, "more"; E191.
- G40: R11; E193. G42: export form facts F2, F3, F4, F8; E195.
- G45: AC23 lists the four edited lines and the two kept lines; E198.

### Items that could not be tested as written

- AC10 withheld attribution: now a client rule (no attribution) and E177.
- AC10 incomplete review: follows the owner (S30-G32).
- AC15, E130–E132: four reasons are safety codes (`campaign_brief_not_found`, `measurement_plan_requires_gaps`, `invalid_measurement_plan`, `invalid_decision_note`), each with an adapter unit test (E199); the P1 reason table has a "Reached by" column.
- AC11 `learning_state_unreadable`: producers PO2 and QO4.
- AC14, E139: the number probe with its allowed places.
- AC15 leaves: the leaf-kind list.
- AC16 F5 and F6: ends listed one by one (e1–e20); "read number" defined as send order; R5 compares read numbers.
- AC17: alphabet of 30 labels, 32 mutations (R1–R12, e1–e20).
- AC18: focus rows listed, with the rule for a removed control.
- AC19: the fetch-count probe with a fake clock.
- AC22, E133: the compare ignores values.
- E23, E60: one result for each input. E84: owner `checked_at` is database time.

### Existing tests

All 12 tests of the gap file are in the new table "Existing tests that S30 reaches, with no edit", each with the fact that stays. `test_planning_concurrency_conflicts_invalid_refs_and_human_only_writes` keeps each asserted code under PO1 (call-by-call trace in the table). `graph.test.mjs:1137` keeps its fact because `entry.mjs` line 45 stays byte-equal. No new edit of an existing test is needed, so the S30-Q6 set stays at 5.

### Counts after the merge

23 ACs; 199 edge rows (E01–E199); 74 parity items (P01–P74); 45 of 45 gaps mapped to rows (table "Gap coverage"); 0 open questions.

## Decisions Q9 and Q10

The full pytest run of round 1 found two existing tests that S30 fails and that the contract did not list. The coordinator decided both (S30-constraints.md lines S30-Q9 and S30-Q10, option 1 each).

- S30-Q9: `tests/test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time` pins the `compose_governed` call sites. S21 made the count 8 with `smi_review/history_reads.py`. LR3 and LR5 add the call in `smi_review/learning_reads.py`, so the count becomes 9 and that path joins the set (:485, :489). The `request_time` assertion stays. This is the 6th entry of the S30-Q6 set.
- S30-Q10: the client registry scan counts the object key `unavailable` of the LR5 `denominators` record in `learning-display.mjs` as the API code `unavailable`. `tools/registry_literal_exceptions.toml` gets a second entry for that file and literal. The display schema keeps the owner wire keys.

## Gate fix 1

An independent acceptance check found eight differences between the product and the contract. The lines S30-GF1 to S30-GF4 of reviews/S30-constraints.md decide them. Each product change has a failing test first (commit d4949dc0, new files `tests/client/learning-gate.test.mjs` and `tests/test_s30_gate.py`).

- E128 (AC15): the `error.reason` leaf used the general unknown text. The reason leaf now has a second map with only an `unknown` entry (`learning.reason.unknown`), and the learning display uses `unknownEntry`. No other learning map has an `unknown` entry, so each other code leaf keeps `learning.code.unknown`. `reasonText` uses the same text. The class check found no other reason leaf.
- E172 (AC3, AC14): with a brief, `objective` or `product_ids` that is the marker, the plan panel shows `learning.plan.briefUnreadable` in place of the empty state P26.
- E174 (AC4, AC18): before the first edit, the plan form shows each bound problem (`tooLong`, `tooMany`) of the prefilled stored plan. A field that is still empty shows no problem until the first edit. `submit` stays not offered (no draft).
- E135 (AC20, AC22): the parity history test asserts `plans.length` 2 and `notes.length` 2. The class check found one more walk with the same gap: the E129 schema walk of `learning-display.test.mjs` now asserts the exact length of each recorded list and of each `sources[].texts`. Other walks assert their length already or only collect values.
- E179 (G25): LC2 inserted its `decision_note_support` rows in the order of `shortlist_support`, which has no ORDER BY. The key check of each row locks its `knowledge_assertions` row with FOR KEY SHARE, and LR3 (`shortlist_owners`, then the knowledge read) locks the same rows FOR UPDATE sorted by ID. `add_note` now inserts the rows sorted by `interpretation_id`. The knowledge owner reads already lock in ID order. `shortlist_support` does not change.
- S30-GF1 (E85): `manifest` decodes the stored text once and applies `bounded` to the value of each key. A deep or damaged value is the marker at that key only.
- S30-GF2 (E159, E160, G25): the guard is split. `CampaignPlanning.request_lock` takes only the request lock. `export_with_disposition` has a new keyword `lock`, which runs first in its transaction. LC3 passes `LearningReads._lock`. The guard keeps the decision after the workspace lock, so the check order of E160 does not change. LC1 and LC2 do not change: they take the campaign lock, then the request lock, then the source locks, and LC3 never takes the campaign lock.
- S30-GF3: contract AC15 lists the `receipt` map, 18 maps in total. No doc, AGENTS.md file or S30 test stated 17 maps. `tests/test_s30_client_display.py` already compares `receipt` with `RECEIPT_STATUSES`.

The two barrier tests need support with knowledge interpretations. The default S30 build has none, so the tests publish the frozen dataset of the `campaigns` fixture with its supported caption interpretations and recommend over it. Each barrier stops one command at a known point, and `pg_locks` shows that the other command waits, so the order is the same in each of the 20 runs. Before the fixes, both tests gave a 503 (deadlock) in the first run.

The contract, docs/evaluation.md, docs/planning.md and the AGENTS.md files of `quality`, `planning` and `smi_review` state the new lock order and the manifest rule.
