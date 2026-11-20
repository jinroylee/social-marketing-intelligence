# S19 plan notes

Planning only. No product code, tests, tools, database or provider calls were changed or run. Entry HEAD `f8323afef14f0878572968c48439bf750d40a67a` on integration/pilot-roadmap. The [contract](../contracts/S19-contract.md) is proposed, not approved. It follows the recommendations below. A different answer changes the ACs/rows named in each question.

## Grounding

- `polling/route.py:153–158`: the live receipt already stores `pagination_remaining` (`next_token is not None`), `declared_coverage: 'partial'`, `elapsed_seconds`, `returned_records`, `synthetic: False` and sampling `literal-query-recent-page-v1`. Observations get `captured_at: None`, `metric_measured_at: None`.
- `polling/store.py:211–212`: `retrieved_at` is overwritten with the trusted clock read **after** `collect` returns. It is therefore after the response was fully read, so it is an upper bound on provider capture/measurement. `elapsed_seconds` is the monotonic request duration measured inside `collect`. The provider's snapshot lies in about `[retrieved_at − elapsed_seconds, retrieved_at]`. I propose `retrieval_bound_seconds = elapsed_seconds` verbatim (Q7).
- `recent/store.py:513–516`: `collection_status` stays `declared_coverage` (`partial` for live) and can only fall from `complete` to `partial`. Live windows are therefore always `partial`. Both installed methods reject non-`complete` windows (`alerts/store.py:54`, `semantic/method.py:58`). That is why no live alert can fire (gap analysis row).
- `alerts/store.py:146`: `_read` recomputes `_evaluate` on every read with only `configuration`, not the version. A version-dispatched evaluator is required in `_read`; otherwise a live-page row would be reread under v1 and show `collection_incomplete`. Same for `notifications` (fixed "Synthetic sample…" text, line 206).
- `semantic/method.py:250–261`: `context()` copies a fixed key list (`coverage`, `acquisition`, …). New top-level window keys do not enter the model input or `input_digest`. Existing semantic assessments therefore do not become `support_purged` after S19 (row R42). The live receipt time already reaches the model through `acquisition.retrieved_at`, so no context change is needed.
- `semantic/store.py:434–436`: any `eligible()` limitation is a no-call. Saturation must be a separate annotation, not an `eligible()` limitation, or the lower-bound crossing in S19-A02 could never be evaluated.
- `semantic/store.py:453`: the cost operation records `METHOD_VERSION`. The live-page owner must pass its own version (R34).
- Owner construction: `smi_review/app.py:121–122`, `context/store.py:34–35`, `quality/store.py:48`, `store.py:47–48`. None passes a method version. S19 keeps them all on v1.
- No `/api/v1` monitoring route exists yet. HTML `alert_views.py:35` renders `comparison` without a bound label. Product composition stays v1 in S19, so no live-page assessment reaches those views. S20 owns the rendering.
- No existing test asserts an exact window key set (searched `set(window)`, `window.keys()`, literal dict equality). Adding top-level keys should not need any existing-test edit. `tools/h1/git_inputs.py:159` makes every `tests/` path H1-monitored, so new test files still need the human guard approval.
- `tests/support/AGENTS.md` limits that directory to time inputs and says not to add "business-result stubs or unrelated fixture utilities". The builder location is Q6.
- `.scratch/pilot-roadmap/orchestration-state.md:67` and `answers/00-answerer-briefing.md:76`: W02 was asked 2026-11-07 and is unanswered. The direction is "build the method versions; live enablement waits for explicit human acceptance". U3 uses its default (c)+(d) (line 77).

## Design

1. **Projection (recent owner).** One private helper maps a stored `acquisition` to the three fields. It accepts only the exact types in AC1/AC2 and returns `null` otherwise, without raising. This keeps window reads total when JSON is legacy or tampered (R16–R22). `read_window_in_transaction` merges the three keys at top level. Stored JSON is unchanged. No write, no backfill.
2. **Shared sample rule (recent owner).** A public `live_page_sample(window)` returns `not_live | incomplete | complete_sample | saturated_sample` (AC4). It lives beside the window shape because S23/S24 must reuse it "rather than a second definition". The conditions are the existing coverage counters. Any withdrawal, unassessable record, truncation or provider-withheld record makes the page not a complete sample of the provider's results (Q3).
3. **Volume live-page version.** Same comparability checks as v1. The per-window `collection_status != 'complete'` check is replaced by: offline → v1 check; live → sample rule. Saturation of either window adds `collection_saturated`. A saturated baseline is a blocking limitation. A saturated detection is evaluated with the same thresholds, as a lower bound. A crossing is `significant_change`; otherwise `not_assessable`. The comparison carries `detection_count_bound`. For complete samples the counts are exact, and the logic equals v1 on offline windows (R7). The method document is a separate dict with its own `version` and an `uncertainty` text without "Synthetic". The pair digest therefore differs, so v1 history is never reused for the other version.
4. **Controversy live-page version.** `eligible()` becomes version-aware. For live windows it uses the sample rule. Saturation is recorded in stored `limitations` but does not block the call. At finalization, a saturated non-crossing becomes `not_assessable` / reason `collection_saturated` with status `succeeded`. Judgments stay retained and usable (Q4). Distinct-native counts on a saturated page are lower bounds, so a crossing remains valid.
5. **Selection.** Each owner has a keyword `method_version` with exactly two accepted values and v1 default. There is no registry module, configuration key or CLI flag (Q1, Q2). Reads dispatch by the stored version. An unknown stored version is surfaced as `method_version_unsupported` rather than raising, so that one bad row cannot break `history()` (R39–R40).
6. **Builder.** It drives the real `XRecentRoute.collect` with a patched `open_no_redirect` and a fixed monotonic clock. It then saves through `prepare_collection_in_transaction` / `save_collection_in_transaction` with `{**receipt, 'retrieved_at': …, 'operation_id': <uuid>}`, the same way `polling/store.py:211–231` does. The receipt is produced by the installed route, not copied, so it cannot drift from the route. A parity test against `RecentPolling.run_due` (R61) pins this. No cost accounting rows are created by the builder.
7. **Docs.** Implemented behavior (projections, sample function, both versions, v1 default) goes in `docs/monitoring.md` and the three AGENTS.md files. The W02 amendment text is drafted, not applied (Q2). ADRs stay unchanged until a recorded human acceptance.

Implementation order: projection + tests → sample rule + tests → builder + parity test → volume version → controversy version → docs → shared check through `tools/check.py` (playbook IMPLEM-003) → guard approval request for new `tests/` files.

Rejected: storing `collection_saturated` inside `coverage` (rewrites stored coverage, changes the semantic `input_digest`). Treating `imported_at` as a receipt fallback (the spec forbids assigning a time to a legacy window). Making saturation an `eligible()` limitation (makes the controversy lower-bound path unreachable).

## Questions for the product owner

### Q1. W02 itself: do you accept all three parts?

(a) receipt time bounds capture and metric-measurement time from above; (b) an unsaturated single page is a complete sample of the provider's recent-search results for the literal query, market coverage unknown; (c) a saturated window supports only lower-bound crossings, and a saturated baseline or non-crossing is not assessable.

- Option A: accept all three (roadmap default). S19 then also needs a follow-up to apply the drafted ADR amendments and to enable the versions in product composition (S20 or a small follow-up).
- Option B: reject. The live-page versions are not built. AC4, AC5, AC7, AC8 and rows R2–R13, R23, R25, R33–R37, R52–R60 drop. Projections, builder, docs and AC6/AC12 remain.
- Option C: still pending (the current state). Build per the contract with no product enablement.
- Recommendation: A. While unanswered, the contract follows C, and the result does not depend on the later answer except for enablement and ADR text.

### Q2. What does "registered only when W02 is accepted" mean for S19?

- Option A: both versions exist in the owners and are selectable only by a trusted `method_version` constructor argument. No product composition, configuration, CLI or HTTP path selects them. Enablement is a later change after W02 acceptance. The amendment text is drafted in the W02 decision file.
- Option B: add an explicit gate (for example `[monitoring] live_page_methods = true` in the pilot configuration). It is refused unless W02 is recorded accepted. This touches S02 configuration and its digest, and the spec says there is no configuration edge.
- Option C: do not merge the live-page code until W02 is accepted.
- Recommendation: A. It matches the briefing ("draft/test disabled versions"), keeps installed v1 behavior, and keeps the acceptance tests executable. Affects AC9, AC13, R11, R30–R31.

### Q3. Which live pages count as a complete or saturated sample?

A live window can also lose records to native withdrawal, records without `created_at`/text (unassessable), the topic `max_records` cap (`record_limit_reached`), or provider `withheld` records (`returned_records > scanned_records`).

- Option A: any of these makes the window `incomplete` (`collection_incomplete`), the same as v1 treats them.
- Option B: treat `record_limit_reached` as saturation (lower bound) and the others as incomplete.
- Option C: ignore withheld records (they are not shown anyway).
- Recommendation: A. Each one breaks "complete sample of the provider's results", and B would add a second saturation meaning beyond `pagination_remaining`. Operators can avoid truncation by setting `max_records ≥ 10`. Affects AC4, R3, R49–R51.

### Q4. Saturated controversy without a crossing: call or no call, and what stays?

- Option A: make the one model call. A crossing gives `possible_controversy` + `collection_saturated`. A non-crossing gives status `succeeded`, outcome `not_assessable`, reason `collection_saturated`. Judgments stay retained under the normal policy lifecycle.
- Option B: same, but clear judgments for the non-crossing case.
- Option C: no call for saturated windows. Then no lower-bound crossing is possible, which contradicts S19-A02's "same rule holds for the controversy method".
- Recommendation: A. The call can produce the only valid saturated claim, and retained positions are still honest exact-input judgments. Affects AC8, R57–R58.

### Q5. Should v1 assessment reads also list `collection_saturated`?

The spec says "project … as a typed collection_saturated limitation on window, volume and semantic reads" and also "installed v1 behavior is unchanged".

- Option A: v1 `limitations` unchanged. Saturation is visible on the nested window field (`collection_saturated: true`) of every assessment read.
- Option B: v1 reads add `collection_saturated` to their recomputed limitations (outcome unchanged).
- Recommendation: A. v1 already reports `collection_incomplete` for every live window, and B changes installed v1 read output. Affects AC1, AC6.

### Q6. Where does the shared live-shaped builder live?

- Option A: new top-level `tests/live_x_support.py`, like `tests/h1_support.py` and `tests/role_worktrees_support.py`. Python tests of S20/S21/S23/S24 import it.
- Option B: `tests/support/live_x.py`, widening `tests/support/AGENTS.md` beyond time inputs.
- Option C: a product module (`smi_monitoring.recent.fixtures`) so non-test code (demo data, Node fixtures) can use it.
- Recommendation: A. It keeps `tests/support` focused and ships no test helper in product code. Affects AC10.

### Q7. Exact meaning of `retrieval_bound_seconds`.

- Option A: the stored `elapsed_seconds` verbatim (float, 0–20). Documented as "the provider snapshot occurred no later than `metrics_retrieved_at` and no earlier than about `metrics_retrieved_at − retrieval_bound_seconds`".
- Option B: `elapsed_seconds` rounded up to whole seconds.
- Option C: a fixed bound (the 20-second route deadline plus the 20-second save deadline) for all live windows.
- Recommendation: A. It uses the receipt as stored, with no invented precision. S23 can apply its own tolerance. Affects AC2, R16–R17, R46.

### Q8. Exact live-page notification wording.

The contract proposes `X recent-search sample volume threshold crossed: B → D distinct X posts. Market coverage is unknown.` and, when saturated, `… B → at least D distinct X posts (lower bound; more results remained). Market coverage is unknown.` For semantic, the saturated crossing appends ` Counts are lower bounds; more results remained.` to the installed provisional message.

- Option A: accept these strings.
- Option B: provide other wording (EN only now; S20 adds EN/KO catalog keys).
- Recommendation: A. Affects R36–R37 and the semantic notification row (AC8).

## Plan-gate merge (2026-11-20)

Source: `.scratch/pilot-roadmap/answers/S19-plan-gate.md` in the control checkout (verdict APPROVED WITH CHANGES). I read only its Contract changes, Decisions and CONSTRAINTS sections. The constraints are copied verbatim to [S19-constraints.md](../reviews/S19-constraints.md); the numbered lines are identical to the gate file.

The "Contract changes" section was applied verbatim with a script: the AC2, AC8, AC9 and AC13 appends, the AC5 last-sentence replacement, changed rows R7, R37 and R66, and added rows R67–R74 (inserted after R65). Final count: 13 ACs, 74 rows. No AC or row was removed. The Status line now names the gate and the constraints file.

How each decision was applied:

1. **Q1 → C (W02 open).** The Status line and premise say W02 is open and the gate does not accept it. AC12 now requires the completion report to state that W02 is open, that no live provider call was made, and that no live alert, readiness or enablement is claimed (constraint 16). ADRs stay unchanged (AC13, R31).
2. **Q2 → A (constructor argument only).** AC9 append: no environment variable, configuration key, CLI flag, HTTP parameter, form field or stored value supplies `method_version`; every `src/` construction omits it. R69 tests the call sites, the configured application and an extra form field. AC9 also states that request-ID reuse across versions conflicts (constraint 10; already row R44).
3. **Q3 → A (all four losses give `incomplete`).** AC4 now names the four losses, states that only `pagination_remaining: true` gives saturation, and states that non-member records do not change the class, with "no second definition" (constraint 6). R67 covers the non-member case.
4. **Q4 → A (one call, retained judgments).** AC8 append: `no_signal` is never recorded for a saturated window, judgments stay retained, and a repeated request does not make a second call. R71 covers retention and retry. AC8 also restates the `incomplete` no-call rule (constraint 8).
5. **Q5 → A (v1 limitations unchanged).** Already in AC6; no edit needed.
6. **Q6 → A (`tests/live_x_support.py`).** AC10 and Interfaces name the file. AC10 now adds "creates no cost rows". It also requires that at least one acceptance path for each live sample class (`complete_sample`, `saturated_sample`, `incomplete`) runs through the real `RecentPolling.run_due` (constraint 12; R68 covers the first two). `not_live` cannot come from `run_due` (offline windows come from `poll`), so the AC lists the three live classes.
7. **Q7 → A value, changed meaning.** AC2 append: upper bound only; `retrieval_bound_seconds` is the request duration and not a lower bound; no earliest-time or freshness claim. R72 checks the docs. The Grounding and Q7 text above, which suggested a "no earlier than about" reading, is superseded. The implementation and docs must not use it.
8. **Q8 → A with two changes.** R37 and R66 now say "more provider results were not collected". R7 fixes the "Synthetic sample" message for offline pairs under the live-page version. AC7 and AC8 now point to the exact strings (constraint 13).
9. **Offline windows under live-page versions.** AC5 replacement: offline pairs equal v1 with `detection_count_bound: 'exact'`; sample-kind wording follows stored `acquisition.synthetic`; the exact `uncertainty` string. AC8 append: offline windows use the installed v1 eligibility. R70 covers controversy. The design in item 3 above ("an `uncertainty` text without 'Synthetic'") is superseded by that exact string.

Other constraint alignment: AC11 adds "or returns it in read output" (constraint 11). AC12 adds no skip/xfail/deselection and real PostgreSQL with simulated I/O only (constraints 14, 16). Interfaces already list no CLI, `/api/v1` or HTML view change (constraint 14).

Not applied as written: the guard-approval sentence of Decision 6 and constraint 14 ("New `tests/` files need the exact human guard approval before the green record"). The coordinator's merge request says the guard does not flag a newly added test file, and that only edits to base test files need approval. The three AGENTS.md changes are protected-path changes signed off at close. The contract's risk flag follows the coordinator note. The constraints copy keeps the original wording verbatim. The coordinator should reconcile constraint 14 if needed.

## Round-0 gap-decision merge (2026-11-20)

Source: `.scratch/pilot-roadmap/answers/S19-r0-decisions.md` in the control checkout (19 gaps and 10 not-testable items decided, 0 escalations). Applied with a script in which every replacement had to match exactly once. Final contract: 13 ACs, 91 rows (R1–R91). Constraints file: 31 constraints.

Contract changes applied verbatim:
- AC wording: AC7 and AC8 replacements, AC9 replacement (exact strings only; `None` and variants raise in the constructor; no database connection opened), AC10 replacement (key-set equality excludes `operation_id`; the builder does not write it), AC4 append (class computed from stored `coverage`/`acquisition` only).
- Changed rows R42, R43, R49, R61, R62 and R69, replaced in place.
- Added rows R75–R91, inserted after R74.

How each decision was applied:
- **G1 / constraint 17:** AC7 replacement; R75. Older rows R16, R20 and R21 already give `incomplete` / `collection_incomplete` and stay consistent.
- **G7, G8, G9 / constraint 19:** AC8 replacement; R81, R82 and R83.
- **G12 / constraint 18:** AC7 replacement (reject a saturated baseline before the minimum check); R87. R10 is unchanged because its baseline is unsaturated.
- **G14 / constraint 20:** AC4 append; R49 changed; R89.
- **G15 / constraint 21:** added to AC9 (fallback message, `current_support: 'unavailable'`, `usable: false`, no write); R90. R39 and R40 stay consistent.
- **G16 / constraint 22:** AC9 replacement; R91.
- **G18 / constraint 23:** AC10 replacement; R61 changed. This supersedes the earlier design note that the builder adds a generated `operation_id`.
- **G19 / constraint 24:** Interfaces now say no `src/smi_review/*_views.py` file changes and that the existing views render live-page rows (R86). HTML lower-bound labels are listed under Out of scope (S20). The AC5 sample-kind sentence is narrowed to owner notification messages and method-document text.
- **Part B, the ten not-testable items:**
  - AC10/C12 key sets: AC10 replacement and R61.
  - C12 "each sample class": AC10 now requires `run_due` only for `complete_sample` and `saturated_sample`; `incomplete` and `not_live` use the builder, the save port or an offline fixture. This replaces my plan-gate wording, which also listed `incomplete`.
  - AC2/C5 negatives: AC2 now states the scope and the three-part verification (constraint 26).
  - AC13 writing rule: AC13 now names the automated checks and review reading (constraint 28).
  - C9: closed list in AC5 (constraint 24).
  - AC9 "before any read or write": AC9 replacement and R91.
  - AC4 versus C6: R49 and R89.
  - AC11: closed scan list added to AC11; R62 changed (constraint 25).
  - R69: `invalid_form`, added to AC9 and R69 (constraint 29).
  - AC6: verification list added to AC6 (constraint 27); R42 and R43 changed; R84.
- **Part C:** G2 R76, G3 R77, G4 R78, G5 R79, G6 R80, G10 R84, G11 R85, G13 R88. The out-of-scope parts of G6 and G17 (empty-token rejection, absent `data`, repeated window end) are added to Out of scope and to Interfaces ("route parsing and topic/window-end identity unchanged"), per constraint 30.
- **Revision of constraint 14 and plan-gate decision 6 / constraint 31:** the contract Risk flags sentence I wrote at the gate merge is replaced by the three sentences that constraint 31 supplies. New test files need no approval. Edits to files that exist at the base under `tests/` need exact human approval. The three AGENTS.md changes need the product owner's exact approval. The "Not applied as written" item in the plan-gate merge section above is now resolved by this revision.

Constraints file: the header now names both sources. Words were replaced exactly as decided in constraints 6 (C20), 7 (C17), 8 (C19), 9 (C24), 10 (C22), 12 (C23, two replacements) and 14 (C31). Constraints 17–31 were appended verbatim. Constraints 3, 5 and 11 keep their text; their verification is stated by 25–27.

Remark, not a deviation: in constraint 8, the replacement sentence from constraint 19 is "A `saturated_sample` window with none of them makes exactly one model call." Taken alone in constraint 8, "them" has no referent. Constraint 19 and contract AC8 name the three no-call limitations. I kept the decided wording verbatim.
