# S12 plan notes (Implementor)

Ticket: S12, plan gate. Contract: `.scratch/pilot-roadmap/contracts/S12-contract.md` (17 ACs, 60 rows). Baseline: `4585742`. Spec: `implementation-roadmap/specs/12-campaign-decisions.md` (identical to the control checkout copy).

## Goal

A marketer creates a campaign, gets an automatically saved supported shortlist, optionally curates it and deliberately regenerates after new knowledge, all through the C1 client and public `/api/v1`. The smallest change that meets it: most owner operations already exist. S12 is mainly a public HTTP command surface, governed read models, a client screen set and the retirement of the legacy English-only forms. Owner semantics change in two places only: the save-first admission result, and paged history reads.

## Lessons applied

- IMPLEM-010: every S12 command validates the whole body (envelope, heads, payload bounds) before the first owner call (AC1, AC8 bounds, E16–E28). E41 checks that each refusal leaves the tables byte-identical.
- IMPLEM-011: the admission failure after the shortlist commit is one total boundary over every exception kind (`EvidenceError`, database error, `OSError`, other `Exception`): E42.
- IMPLEM-014: AC17 lists each doc and AGENTS.md sentence; E31–E33 grep for absence phrases and numbers.
- IMPLEM-015: each untrusted boundary has literal rows. JSON body (E16, E18, E21, E22), path and query (E04, E28), stored JSONB (E23, E24).
- IMPLEM-017: at the handoff, each AC clause and row maps to an assertion. The test plan below lists the planned file for each.
- IMPLEM-019: the A04 withdrawal clause has a selected sibling and an unselected sibling (AC11). The A03 failure clause has each exception kind (E42).
- IMPLEM-020: the capped owner reads are listed below. E08 and E09 put more items than the cap in front of the wanted item.
- IMPLEM-021: the support-state rule stays in `read_comparison`. R13, R14 and the S10 inspector reuse it (E38). S12 adds no second copy.
- IMPLEM-022: expected IDs are fixture literals (E47). Every-item assertions also assert a non-empty set (E48).
- IMPLEM-023: R13, R14 and the S10 inspector report one support state for one candidate (E38).
- Catalog classes: C2 (E01–E15), C3 (E16–E28), C4 (E29–E33), C5 (E34–E38), C6 (E39–E44, E50), C8 (E46–E49). C1 and C7 are not applicable. C1 does not apply because S12 adds no text matching: S07 and S06 own matching, and S12 does not change it.

## Facts from the code

- Owner operations exist and are tested. They are `start`, `revise_brief`, `interpret_criteria`, `prepare_current_comparison`, `recommend`, `recommend_ranked`, `save_shortlist`, `read_*`, `CampaignRecommendations.recommend`, `regeneration_offer`, `regenerate` and `read_regeneration`. The codes are `EvidenceError` strings. The heads are integer versions (`store.py:76-880`, `smi_tasks/campaigns/__init__.py:18-126`).
- `prepare_current_comparison` already selects through the S07 port. It uses `derive_scope` with the human brief, then `queries.search` (`store.py:385-393`), and pins the S07 coverage in `coverage['retrieval']` (`store.py:401`). The S07 defaults are `scan_bound` 5,000, at most 100 accounts and 3 members per account. `build_comparison` caps candidates at 100 (`comparison.py:62-64, 129`). So S12-A06 needs only the public read and a test with more than 100 publications (E08). It needs no new selection code.
- Brand and product judgments already come from supported, published interpretations: the `comparison.py:81-95` `VALUE_FIELDS` match. So S12-A05 needs the S06 task-published interpretations in the fixture (E57). It needs no new judgment code.
- `CampaignRecommendations.recommend` saves first and then calls `submit_campaign_discovery`. An admission exception propagates to the caller, and the shortlist stays committed. A retry re-admits, with one disposition per shortlist (`tasks/schema.sql:120-130`). No state records an "interrupted admission". The absence of a disposition row on a generated shortlist is that state (`not_recorded` in the contract).
- No paged brief or shortlist history read exists. `read_campaign` and `read_campaign_overview` return all versions with no limit (`store.py:126-131`, `reads.py:150-156`). `UNIQUE (campaign_id, version)` exists on both tables, so keyset paging by version needs no DDL.
- Fee and audience are listed unknowns. `BASE_UNKNOWNS` (`comparison.py:13`) is in every candidate's `unknowns`. The `fee` and `audience_geography` criteria always give `unknown`/`not_assessable`.
- `save_shortlist` accepts an empty `selections` tuple, so an empty human revision is already possible.
- A ranked attempt that is not configured records status `blocked` with the capability reason (`store.py:565-580`), and it has no fallback. A command that gets this outcome returns 200 with that status, not an error.
- The API error registry is closed and protected (`codes.py`, `generate_client_registry.py`). `_owner_fault` maps everything except `*not_found` and one conflict to 503 (`workspace.py:153-158`). The campaign commands need a 400/409 mapping (AC3).
- The only production POST route is the locale command. `parse_json` gives 413 above 1 MiB and refuses depth above 32 and forged identity keys (`api/contracts.py:133-158`).
- The legacy routes, their tests and their link sources are mapped in the contract (AC15) and below.
- Brief text has no length bound in `Brief.validate`. An API body is at most 1 MiB, so a saved brief can be almost 1 MiB, and an exact read of it would then exceed the response cap. Hence the API bounds in AC8 [Q3].

## Capped owner reads (IMPLEM-020)

| Read | Cap | Row |
|---|---|---|
| S07 `select_page` (account mode) | 100 accounts, 3 members/account, `scan_bound` 5,000 | E08 |
| `build_comparison` | 100 candidates | E14 |
| `read_candidate_evidence` (S10) | 100 members | unchanged, E38 |
| `CompletionInbox.list` | newest 100 events | not used by S12 routes; R15 reads one event by ID |
| New R10/R11 | 1–50 per page | E04, E07, E09 |

## Design choices (reasoning, not contract text)

- **Commands on owner IDs.** Each command path names the owner record that the shared contract calls "exact target". `target` carries the brief ID where the owner call needs the brief, and `expected_head` carries the heads the owner fences on. I chose this so that the server can reject a stale head with the current head in the error, as the shared contract asks.
- **Method in the payload (R5).** The legacy UI has two buttons (deterministic and ranked). The shared contract forbids payload control of model identity, provider or cost, but not of the method. I kept the method as a human choice for each request [Q8].
- **R7 admission retry route.** The `createApi` handle keeps a request only in memory. After a restart, the browser cannot resend the R5 command. The disposition is one per shortlist and idempotent, so a route keyed on the shortlist ID is safe to repeat [Q5].
- **Text cut of 500 code points in governed reads.** 100 candidates, each with a reason and 3 evidence entries, at 2,000 code points × 4 bytes per value, can exceed 1 MiB. At 500, the estimate is about 100 × (2 KB reason + 6 KB evidence + about 1 KB IDs) ≈ 900 KB. E13 measures it through the route. If the measure fails, the fallback is to list the evidence entries with a count and a truncated flag (catalog C2.10) [Q9].
- **`reason` in the error envelope.** It lets the UI explain "unknowns not acknowledged", and the closed registry stays unchanged. It is a new envelope key. The S04 D2 text allows "safe record and head metadata", and an owner code is safe [Q2].
- **Unreadable stored JSON (E23, E24).** S10 decoded stored JSON as text for its reads (`reads.py`). The S12 reads decode more columns. They get the same treatment, with named codes, so that tampered rows give 200 with a code and never 500.
- **Facade.** S12 extends `ReviewWorkspace`, or adds a sibling `DecisionWorkspace` if `workspace.py` gets too long. It holds no SQL in either case.

## Test plan (IMPLEM-017 map, planned files)

- `tests/test_decisions_http.py` (new): AC1–AC12 and AC16, rows E01–E28 and E34–E58 through public loopback HTTP with real PostgreSQL and simulated provider I/O.
- `tests/client/decisions.test.mjs` (new): AC13 and AC14, rows E36, E59 and E60. Freshness uses the S04 controller with fake clocks.
- `tests/test_decisions_parity.py` (new): AC15 and E50, one parity test for each removed route. Removal happens in a later commit.
- Docs rows E29–E33: `tests/test_decisions_docs.py` (new). The greps and commands are recorded in the report.
- Migrated existing tests [Q11]: `tests/test_review.py`, `test_recommendations.py`, `test_ranked_recommendations.py`, `test_campaign_coverage.py`, `test_criteria_interpretation.py`, `test_current_comparisons.py`, `test_shortlist_curation.py`, `test_campaign_regeneration.py`, `test_operator_commands.py`, `test_pilot_configuration.py`, `test_monitoring_planning.py`, `test_workspace_http.py`, `tests/client/workspace.test.mjs`, `tests/client/http-integration.mjs` and `test_completion_inbox.py`. Only the route calls change. The owner assertions stay.

## Questions for the product owner

1. **Q1 — Legacy retirement scope and the frozen-dataset path.** The legacy `GET /campaigns/{id}` page also hosts the frozen-dataset comparison form (`POST /campaigns/{id}/comparisons`, which also runs `knowledge.prepare`). The spec composes only `prepare_current_comparison`.
   - (a) Retire the current-KB journey routes and keep the frozen-dataset form on a small legacy page (`GET /campaigns/{id}/dataset-comparison`). Its result opens the new comparison screen. This is the contract default.
   - (b) Add the frozen-dataset comparison to R4 (`payload.source: "dataset"`, `dataset_id`) and retire every listed route, including the frozen form. This needs more scope and tests.
   - (c) Retire nothing until a later ticket.
   - Recommendation: (a). The spec does not name the frozen path, and (a) removes every English-only form that the C1 journey replaces.
2. **Q2 — Error detail for refused commands.**
   - (a) Add a `reason` key (closed campaign code list) to the error envelope, with the registry unchanged. This is the default.
   - (b) Add new API error codes to `codes.py` (a protected file, needs approval).
   - (c) Generic codes only, and the UI cannot say why a curation failed.
   - Recommendation: (a).
3. **Q3 — Brief text bounds at the API.** The default values are: `objective`, `target_market` and each `context` value at most 2,000 code points; `original_input` at most 20,000; a criterion label or value at most 500; at most 50 criteria, 50 products, 10 platforms and 100 known accounts. Today there is no bound.
   - (a) These values. This is the default.
   - (b) Other values.
   - (c) No bound, and an exact brief read can then exceed 1 MiB (`response_too_large`).
   - Recommendation: (a). Legacy forms are not changed by this (they are removed).
4. **Q4 — History reads.**
   - (a) New paged reads R10 and R11 (1–50, default 20), with the S10 overview unchanged. This is the default.
   - (b) Also cap the S10 overview lists.
   - (c) No paged reads; the screen uses the S10 overview.
   - Recommendation: (a). The spec says "public paginated history only where needed", and long campaigns make the unbounded overview the size risk. (b) changes an S10 route.
5. **Q5 — Interrupted admission link.**
   - (a) A dedicated R7 route on the shortlist ID. This is the default.
   - (b) Resend the same R5 command only, which is not possible after a restart.
   - Recommendation: (a).
6. **Q6 — Meaning of "withdrawal of an unselected model input" (S12-A04).** The contract reads it as a comparison candidate that is an actual input of the result (coverage or ranking) but is not in the selection. Its withdrawal makes the coverage and the ranking assessment unavailable, or `review_required`, and leaves the selected items unchanged (AC11).
   - (a) This reading.
   - (b) Another meaning (please state it).
   - Recommendation: (a). It follows AT §Shared contract: "All actual inputs influence a model result, including unselected findings."
7. **Q7 — Agent tools.** The spec says that tools may request a recommendation under configured automation authority but cannot confirm human review.
   - (a) S12 adds no tool. The owner rule (confirmation is human only) is asserted, and the tool surface stays with S14 and S15. This is the default.
   - (b) S12 adds a recommend tool to the existing tool registry.
   - Recommendation: (a).
8. **Q8 — Method choice.**
   - (a) The human chooses `deterministic` or `ranked` per R5 request, as the two legacy buttons do. This is the default.
   - (b) A server configuration selects the method.
   - Recommendation: (a).
9. **Q9 — Text cut in governed reads.**
   - (a) 500 code points, with 2,000 in source-free reads. This is the default.
   - (b) The S10 values (2,000 in detail reads) with evidence-list truncation.
   - Recommendation: (a). E13 tests the worst case either way.
10. **Q10 — Confirmation.**
    - (a) `payload.confirmed` on R6, as the legacy draft and confirm actions do. This is the default.
    - (b) A separate confirm route.
    - Recommendation: (a). The owner already treats confirmation as a separate save.
11. **Q11 — Edits of existing tests.** AC15 removes legacy routes that 15 existing test files call (listed in the test plan). The guard rule needs the product owner's exact approval to edit tests that exist at the ticket base.
    - (a) Approve the migration of these files, with only the route calls changing and the owner assertions kept.
    - (b) Keep the legacy routes, and S12 does not retire them. This contradicts S12-A08.
    - Recommendation: (a).

## Plan-gate decisions applied (S12-merge)

Source: `reviews/S12-constraints.md` (copied into this tree) and the DECISION and RULE lines of `answers/S12-ans-gate-decisions.md`. The `[S12-Qn]` markers for Q1–Q10 are removed. `[S12-Q11]` stays open. Rows went from 60 to 66.

- S12-L: the lane line and the risk flags state the full lane.
- S12-Q1 (a): AC15 is unchanged in scope. Row E61 adds the frozen-dataset page `GET /campaigns/{id}/dataset-comparison`, the redirect to the new comparison screen and 404 for the removed campaign page. The risk flags name the added legacy page.
- S12-Q2 (a): AC3 and the interfaces state the `reason` key with the closed list. Rows E34 and E35 already cover it.
- S12-Q3 (a, stricter): AC8 states that the API refuses a value or list above its bound and never cuts brief input. I added bounds for the other brief lists and strings, so that the exact brief read stays at or below 1 MiB: criterion `id` ≤ 100; `catalog_id`, `brand_id`, each product ID and each known-account field ≤ 100; each platform ≤ 50; `context` keys only the four installed keys. Worst-case estimate with 4-byte characters: about 540 KB of document plus about 230 KB of executable profile, about 800 KB in total. R9 lists the 20 newest interpretations plus `interpretation_count`, so that list is bounded too. Row E62 is new. E15 shows the worst brief.
- S12-Q4 (a): AC8 states paged R10/R11 (1–50, default 20) and that the S10 overview does not change. Rows E04, E07 and E09 already cover it.
- S12-Q5 (a, stricter): AC9 states that R7 records only in `not_recorded`, returns the current disposition unchanged in every other state, and never admits twice. A human revision now gives 200 `not_applicable` instead of the earlier 400. Row E63 is new.
- S12-Q6 (a): AC11 is unchanged. Row E56 already covers it.
- S12-Q7 (a): AC1 states that S12 adds no agent tool. Row E64 checks the route list and the refusal for a non-human reviewer actor.
- S12-Q8 (a, stricter): AC1 states that `method` is required, with no server default, and the refusal reason `invalid_recommendation_method`. Row E21 adds `method: null`. R8 (regeneration) has no method field. It keeps the saved method of the original, as `docs/campaigns.md` already states. I read the decision as applying to the R5 recommend request that the question named.
- S12-Q9 (a): the text-cut definition marks each cut value with `truncated_fields`. Row E66 adds a source-free cut case, and E13 is the governed case.
- S12-Q10 (a, stricter): AC1, AC4, AC12, AC13 and AC15 state that R6 saves only with `confirmed: true` from a human reviewer. A missing, false or non-boolean flag gives 400 `human_review_acknowledgement_required` with no row. The legacy draft save is dropped on purpose (AC15). The owner allows a confirmed save with an empty selection, because the confirmation checks run per selection (`store.py:768-779`), so S12-A02 still holds. Row E65 is new. E53 now sends `confirmed: true`.

### Open item S12-X1

Q3 allows `original_input` up to 20,000 code points and requires an exact brief read at or below 1 MiB. Q9 cuts source-free reads at 2,000 code points. R9 is a source-free read. So an `original_input` between 2,001 and 20,000 code points comes back cut, and S12-A01 ("reopen the exact saved inputs") cannot hold for that field. The contract applies Q9 literally and marks the clause `[S12-X1]` (AC8, AC16, E15). The options are in the result file.

- S12-X1 (Answerer decision, constraint line S12-X1): AC8, AC16 and E15 now state that R9 returns `original_input` in full (up to 20,000 code points), with no cut and no mark. The Q9 cut applies to all other text. The `[S12-X1]` marker is removed. The new row E67 checks a 2,001-code-point `original_input` across a restart. The contract has 67 rows.

## Round-0 gap decisions applied (S12-r0-merge)

Sources: `reviews/S12-constraints.md` (lines S12-G1, S12-G2, S12-G3 and S12-G5, copied into this tree) and `reviews/S12-contract-gaps.md` (G1–G6). Rows went from 67 to 73 (E68–E73). The AC numbering is kept. `[S12-Q11]` stays open and unchanged.

- G1: AC8 already bounded the criterion `id` at 100 code points with refusal and no cut, since S12-merge. New row E68 sends a 600,000-character ID, which gives 400 `invalid_brief.criterion_id` and no row.
- G2: AC6 is rewritten. The comparison read sends `criteria` once at the top. Each candidate judgment holds only `{criterion_id, state, review_status, support_ids}`. Candidates come in pages in `position` order. The page holds no copy of the executable profile, the knowledge query body or the discovery seeds (only `discovery_seed_count`). Candidate `unknowns` drop the `criterion:<id>` entries, because the judgment states them. Each `account_key` field is cut to 100 code points with a mark. R13 `result_statement.evidence` becomes counts over the whole comparison; the IDs are in the page items. The AC1 table names the R13 query keys.
  - Computation: `.scratch/pilot-roadmap/implementor/S12-r0-merge-page-bound.py` builds the compact JSON (`ensure_ascii=False`) of the worst envelope. The fixed part is 245,245 bytes (50 criteria at the top, coverage, the result statement and the envelope). One worst candidate is 34,207 bytes (50 judgments with 100-emoji IDs and 3 support IDs, 15 unknown codes, account-key fields of 100 emoji, 3 observations and 3 source dates).
  - 20 candidates give 929,415 bytes, 23 give 1,032,042 bytes and 24 give 1,066,251 bytes. So the maximum page size is 23 (stated in AC6), and the default of 20 fits.
  - Account keys have no length bound in ingestion. Without the 100-code-point display cut, no fixed page size is safe. The S10 inspector keeps the full key. This cut is my addition for G2, and the reviewers should check it.
  - E14 now checks the page structure (45 candidates, pages of 20/20/5, `limit` 24 and 0 refused). New row E69 is the largest valid input through the route.
- G3: AC8 states that R9 lists at most the 20 newest outcomes, newest first, with `interpretation_count` and `interpretations_truncated`. The new route R17 (`GET /briefs/{brief_id}/interpretations`, 1–50, default 20, newest first, cursor = last interpretation ID) returns the full history. New row E70 uses 30,000 blocked outcomes. The risk flags count 9 reads.
- G4: decided by S12-X1 (AC8, E15, E67). New row E73 covers 20,000 ASCII characters through a restart, because E15 uses emoji and has no restart.
- G5: AC1 (400 `human_review_acknowledgement_required`, no row) and AC4 (no `draft` receipt) already held this since S12-merge. New row E71 uses the exact gap input (empty selection, current head, `confirmed: false`).
- G6: AC10 has a new bullet. An event has at most one successor, and a later acceptance with a new request ID and the current heads returns `duplicate` with the same successor and saves nothing. R15 then shows the successor and no accept action. New row E72. This needs an owner change: today a fresh request with current heads passes the regeneration owner's checks.
- Lessons: IMPLEM-020 (the R9 interpretation list and R13 candidates are capped reads with more items than the cap in E70 and E69), IMPLEM-022 (the expected page sizes are literals; the byte bound comes from an independent script, not the implementation), IMPLEM-017 (each new clause has a row).

## Holdout-author fixes applied (S12-r0b-merge)

Source: `reviews/S12-constraints.md` line S12-E57 (copied into this tree) and ticket S12-r0b-merge items 1–7. Rows went from 73 to 74 (E74). The AC numbering is kept. `[S12-Q11]` stays open and unchanged.

1. S12-E57: AC1 is unchanged. AC12 now says that synthetic support never counts in an S12 comparison or successor. A criterion whose only support is synthetic is `unknown` with `support_ids` `[]`, and `result_statement.limits` holds `"synthetic_support_excluded"` (added to the AC7 limit list). E57 now uses a non-synthetic post of A4 that the normal ingestion and publication owners publish. New row E74 covers the synthetic post that the offline route (`offline-keyword-json`, `synthetic: true`) discovers.
2. E01: ADR 0008 makes generated criteria additive, so a profile cannot drop `c-product`. E01 now uses an interpretation that adds `c-topic` (`topic_mention`=T1). F12 adds topic T1 to catalog K, because a catalog document requires `topics` (`smi_knowledge/catalog.py:29`). `scope_digest` is now in the AC6 retrieval field list, and E01 compares it between the two comparisons.
3. `brief_brand_not_found`: the owner raises it through `require` (`smi_campaigns/store.py:64`). The installed S10 mapping (`smi_review/workspace.py` `_owner_fault`) and the legacy mapping (`smi_review/app.py:243`) give 404 for every code that ends in `not_found`. The contract follows the installed behaviour: AC3 lists `brief_brand_not_found` under 404 and removes it from the 400 list. The rule now says "ends in `not_found`" to match the code.
4. Wire locations: a new table in the fixture section.
   - The installed error envelope is `error {code, phase, retry_kind, next_action}` (`smi_review/api/contracts.py:206-212`). S12 adds `error.reason`, `error.expected_head` and `error.current_head` in the same object.
   - The S10 index puts the list under a plural key and `next_cursor` beside it in `data` (`workspace.py` `campaigns`). R10, R11, R13 and R17 follow this. The R13 `page` object from S12-r0-merge is replaced by `data.next_cursor`, and the total stays in `coverage.candidate_count`. The page-bound script is updated: the fixed part is 245,219 bytes, and 23 is still the maximum page size (23 candidates give 1,032,015 bytes; 24 give 1,066,224 bytes).
   - R15 keys, the R14 `ranking_assessment` keys (from `smi_campaigns/ranking.configuration` and the model route document), the disposition keys (from `read_campaign_discovery`), the `allowed_actions` names and the R6 `acknowledged_unknowns` derivation are stated there.
5. Admission needs `tiktok` in the brief platforms and a configured route whose adapter is `offline-keyword-json` with `can_process` and `can_retain` true (`smi_tasks/store.py:127-137`). New fixture variants: F12-tiktok and F12-sufficient. Rows E10, E11, E39, E42, E54, E57, E58, E63, E72 and E74 use them. E63 keeps F12 (`instagram`) for the `refused` state.
6. Reviewer actor: `ReviewApp` always builds a `human` reviewer (`app.py:112`), and the installed tests build `ActorContext` values directly. The contract names the seam: set `app.actor` to an automation `ActorContext` after construction. The admission fault seam is an `offline_route` whose `snapshot()` raises once. E42 also covers `campaign_task_authority_required`. The installed admission raises it before it writes a row (`smi_tasks/store.py:103`), so R5 gives `not_recorded` and R7 gives 503 with no disposition row. The AC3 503 list now names that code.
7. E70: 29,994 outcomes through `CampaignStore.interpret_criteria` (each `blocked` with no model route), then 6 R3 calls, 30,000 in total.
- Lessons: IMPLEM-022 (expected values come from the installed code and an independent script, with file and line), IMPLEM-017 (each changed clause has a row), IMPLEM-020 (E70 creates more outcomes than the R9 cap through the owner).

## Last contract ambiguities applied (S12-r0c-merge)

Source: ticket S12-r0c-merge items 1–6, the installed S10/S17 code and `reviews/S12-constraints.md` (copied). Rows stay at 74. No new product rule; each choice follows installed code.

1. E74 and E57. The offline route writes the account key (`tiktok`, `offline-keyword:public`, `account`, `creator-1`) (`keyword_fixture.py:47`, `json_fixture.py:36-37`). With synthetic support excluded, `eligibility_window` drops synthetic publications (`publications/store.py:185-186`), so a synthetic-only account is not a candidate. E74 therefore gives `creator-1` one non-synthetic post P7 through the normal owners first; the synthetic B1 claim I6 then cannot count, and `c-brand` is `unknown`. A B2 claim never gives `not_satisfied_on_evidence` for a B1 criterion: that state needs a matched claim of an `exclude` criterion (`comparison.py:85-90`), so A4 stays `unknown`. E57 keeps A4 (namespace `public`) and now also asserts that no successor candidate is in `offline-keyword:public`.
2. `synthetic_support_excluded` is always in `limits`. AC7 already called `limits` a fixed list; AC12 now says the same. Reason: the read cannot know about support it never selected, and the other fixed entries are method limits too.
3. Fault seam: a call-number set `fail_calls` over the server life, so E39 makes the R8 admission (call 2) fail after R5 admitted (call 1). Authority seam: replace `app.tasks.authority` with `campaign_automations` empty (`TaskAuthority` is a frozen dataclass); admission raises before any row (`smi_tasks/store.py:103`).
4. Wire keys: `interpretation_id` everywhere (R3 and R15 already used it); `allowed_actions` is a list of strings (`ApiRead.allowed_actions: tuple[str, ...]`); R8 success status is the saved recommendation status, `generated` or `succeeded` (`smi_tasks/campaigns/__init__.py:120`); R13 does not echo `limit` or `cursor` (S10 `campaigns` read). Also changed: the installed client error parser (`static/client/api.mjs:41-46`) accepts `expected_head` and `current_head` only as safe integers and does not accept `reason`. So the conflict heads are now the integer of the head that the reason names, not the two-head object, and the client parser must add `reason` (the client changes in S12 anyway).
5. Tamper: the installed S10 tests use a leaf `jsonb_set` and a whole-value replacement (`tests/test_workspace_gf2.py`, `tests/test_workspace_inspector.py`), and the loader rule is `_decode` with `STORED_DEPTH` 32 (`smi_campaigns/reads.py`). The old E23 depth control (5,000) contradicted that rule. E23/E24 now name each leaf, both shapes, the bad values and the controls. A count is readable only from 0 to 9,007,199,254,740,991, which is the client's safe-integer bound, following catalog C3.7 ("make the server's readable bound equal the client's bound"). PostgreSQL stores `1e400` as `10^400` (`tests/test_edge_cases_database.py:48`), so it is a bad count. The depth control is the brief key `extra` at whole-document depth 32 (readable) and 33 (unreadable). AC5 states the rule for all S12 reads, and AC8 says R9 `document` holds the brief keys only.
6. E15: brief validation checks only `brand_id` and the product IDs against the catalog (`smi_campaigns/store.py:64-66`); criterion values need only be non-blank text (`contracts.py:53`), and the catalog code has no ID length bound. E15 now registers catalog K15 with a 100-code-point brand ID and 50 product IDs of 100 code points first, so the worst brief is admitted. AC8 states the membership rule.
- Lessons: IMPLEM-015 (each stored-JSON boundary has literal tamper values and named leaves), IMPLEM-021 (reuse the installed loader rule and the client bound; no second rule), IMPLEM-022 (expected values from literals and cited code), IMPLEM-019 (sibling clauses: AC2 conflict text, the wire table and AC7/AC12 changed together).

## Gate fix 1 (S12-gatefix1) contract changes

- AC2: two new bullets. (1) S12-GC1: each head is an integer from 1 (brief) or 0 (shortlist) to 9,007,199,254,740,991; a larger value is 400 `invalid_request` with no write; a head at the bound stays a stale head (409, integer heads). (2) GF1: one request ID names one command in the workspace; a record of another command, the other R5 method or another campaign gives 409 with the request-conflict reason of the command sent, before any head check, with no model call and no write.
- AC4 (S12-GC3): the R8 receipt has five keys; the fifth is `disposition`, in the same shape as in R5 and R7.
- AC7 (S12-GC2): `result_statement.source_coverage` equals `data.coverage` (retrieval bound fields under `retrieval`).
- AC9 (S12-GC4): the action name `retry_discovery_admission` is in `allowed_actions` and the R7 path is in `data.links.retry_discovery_admission` (R5, R7 and R8 results). The R14 read has the name in `allowed_actions` only (AC1 table); the R7 path of a shortlist is fixed (`/api/v1/shortlists/{id}/discovery-admission`).
- E18: adds 9,007,199,254,740,992 and 10^20 (400) and the control 9,007,199,254,740,991 (409 with integer heads).
- E66: rewritten. A generated label above 500 code points cannot exist (the owner records `invalid`), so the row tests the 2,000 cut of R12 on a stored value changed by a SQL tamper, with a legal 500-code-point generated label as the control.
- E13, E69: the S07 query has `member_limit` 100 in total, so 100 real candidates have 1 member each. The 3-member case uses 33 accounts. The E69 worst case keeps its SQL tamper for 3 members on 100 candidates (byte bound only).
- New rows E75 (R5 changed method, both orders, stale and current heads) and E76 (one request ID across commands and campaigns). E49 covers E01–E76. 76 rows in total.
- Lessons applied: IMPLEM-011 (one total boundary: `_own_request` in every executor over one workspace read), IMPLEM-019 (sibling commands R1–R8 and the second campaign), IMPLEM-014 (docs and AGENTS.md sentences in the same change), IMPLEM-021 (the head bound reuses `MAX_READABLE_COUNT`).

## Review fix 1 (S12-r1fix) contract changes

- Route table: R12 owner is `smi_campaigns.reads.read_interpretation_view`; R14 takes `cursor` and `limit`; R15 owner is `CampaignRecommendations.offer_view` over `smi_campaigns.reads.offer_context` (S12-R1-C6, S12-R1-C8).
- AC2: two new bullets. (1) S12-R1-C2: R7 records no request ID, so a reused request ID is refused only against the commands that save a request record (R1–R6, R8). (2) S12-R1-C1: an R4 replay with another `expected_head` is a changed body (409 `comparison_request_conflict`).
- AC5: (1) S12-R1-C8: selected-item pages of 1–23 (default 20) in rank order, `cursor` = rank index 0–99, `next_cursor`, `selected_count`, `criteria` once at the top, rationale references `{criterion_id, state, review_status, acknowledged}`, no `criterion:<id>` in `gaps` or `acknowledged_unknowns`; a bad bound is 400 with reason null before an owner call (as R13). (2) S12-R1-C5: the `source_dates` shape rule of a current-knowledge candidate body. (3) S12-R1-C3: "writes nothing" means no new row and no assessment; the installed retention removal during a read stays.
- New rows E77 (C1, C9), E78 (C8), E79 (C5, C6), E80 (C7, C4). E49 covers E01–E80. 80 rows in total.
- Measured: with criterion references and `support_ids` in each R14 judgment, the worst page of 23 was above 1 MiB; without `support_ids` (R13 keeps them) and without `criterion:` codes, the worst page is 1,000,469 bytes.
- Lessons applied: IMPLEM-011 (one owner read per S12 path, text-decoded), IMPLEM-019 (class checks: R2–R8 replay heads; all 373 owner codes for C9; R9, R10, R13, R14 dates; all eight client searches), IMPLEM-014 (docs and AGENTS.md in the same fix commit).

## Gate fix 2 (S12-gatefix2) contract changes

- AC5 (GF1): `data.criteria` comes one time at the top of each R14 page in the R13 item shape `{criterion_id, label, kind, value, required, operator, unknown_handling, importance}`; an unreadable profile gives the unreadable value and a legacy null profile gives null; `data.executable_profile` has no `criteria` key. Both reads use the one `_criteria` projection (IMPLEM-023).
- E78: the page check now names `data.criteria` (50 items in the R13 shape) and no `criteria` key in `data.executable_profile` or any other key. Measured worst page of 23 with 50 criteria: 999,329 bytes (pages 999,322, 999,329, 999,329, 999,323 and 514,472).
- E79 (GF2): rewritten so each tampered column names the read that returns a value from it: brief `document` with R9 `data.document` and R12 `data.human_criteria`; brief `executable_profile` with R9 `data.executable_profile` (R12 returns nothing from it and stays unchanged); interpretation `executable_profile` with R12 `data.generated_criteria`; all with `campaign_brief_unreadable`. Interpretation `configuration` and `usage` have no S12 read that returns a value from them, so the row states that R12 stays equal to the untampered read. R15 and the R14 `successor_shortlist_ids` stay unchanged for every tamper.
- Row count unchanged: 80 rows.

## Correction round 2 (S12-r2fix) contract changes

- Binding rule S12-R2-C2 (also C3): a comparison or shortlist page holds at most `limit` items and stops before the next item would take the response above 1,048,576 bytes; it holds at least one item, and `next_cursor` names its last held item. `limit` 1–23, the default 20, the cursor domain 0–99 and the response keys stay.
- AC5 and AC6: the fixed bound "each page is at most 1,048,576 bytes for the largest valid input" is replaced by the page rule. The largest valid input is now the worst admitted profile: 50 human criteria at the AC8 bounds and 20 generated criteria of a selected interpretation at the owner bounds, all in 6-byte JSON characters (`\u0001`). The superseded date bound (round 2 C1) is not part of this change; C1 is a known issue.
- E69 and E78: the counts (23, 23, 23, 23, 8) stay, because 23 items of that input fit in one page; the rows now say that the page rule gives these counts.
- E81 (new): the three inputs of C2, C3 and both together through the public routes. Measured at the worst profile, `limit=1`: R13 618,729 bytes (header 521,032, one item 97,152), R14 628,915 bytes (header 526,615, of which the 70 criteria are 518,108; one item 101,762). Margin to 1,048,576: about 420,000 bytes, so one item and the header always fit.
- E49 covers E01–E81. 81 rows.
