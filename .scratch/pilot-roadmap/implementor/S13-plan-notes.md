# S13 plan notes

Written against `57bd3a6` (S12 still in review); the gap merge below is checked against `d01f5a2` (S12 closed). Contract: `.scratch/pilot-roadmap/contracts/S13-contract.md`.

## Goal

A marketer follows one admitted task through retrieval, publication and completion, and understands a safe wait or a partial failure. The smallest change that meets the spec:

- a task-owned event table, written in each phase transaction;
- four source-free or governed GET reads;
- one client screen (T1) that polls by cursor;
- the inspector kind `task_lineage`;
- the retirement of three legacy English pages.

## Findings from the code (inspected, not executed)

- `acquisition_attempts.phases` is a JSON array of plain strings (`schema.sql:52-63`). An entry has no time, code, attempt, execution or receipt ID.
- `worker._checkpoint` and `_finish` keep only the last 100 entries (`worker.py:179`, `:209`). After a trim, an array index names another entry. No total count is stored. So a cursor over `phases` cannot be stable. That is why the spec condition "adds a table only where cursor or timestamp requirements are unmet" applies (S13 §Owners).
- `publication_committed` is not stored. It is only an observer notification (`worker.py:461`), and `read()` derives it (`store.py:517`). The receipt row `acquisition_task_publications` has no time.
- Each attempt is number 1 (`worker.py:288`). Recovery reuses the attempt and appends to `resumed_by` (last 20 entries). So "same attempt" in S13-A02 is the installed behaviour.
- `AcquisitionTasks.list` is the newest 100 tasks with no filter or cursor (`store.py:415-420`). `CompletionInbox.list` is the same.
- No task JSON read exists under `/api/v1`. All task pages are legacy English HTML (`app.py:289-318`). No agent tool exists (`answers.py:47` uses `tools: []`).
- The inspector knows one kind (campaign candidate), hard-coded in `workspace.mjs:75-79,327-342`. Decision 003 C5 makes each ticket own its new kind.
- `freshness.mjs` shows a `source_free` response with no lease and removes a governed view on `withheld`, on expiry or on an error after expiry.
- The `client_catalog` stage of `tools/check.py` (`tools/check_client.mjs`) needs identical EN and KO key sets and no dynamic `t(` call.

## Design choices (each in the contract)

1. **Event table, not derivation.** Table `task_progress_events`: UNIQUE (task, sequence) and UNIQUE (task, effect identity). Each event is written on the `TaskExecution.transaction` connection in the transaction that commits the phase. A rolled-back phase therefore leaves no event. Session fencing gives one writer per task, so `sequence = head + 1` needs no other lock. `phases` stays as it is, so S13 changes no existing reader.
   - Rejected: a counter column beside `phases`. It still has no per-entry time and no receipt ID, and it is DDL all the same.
2. **Retention 1,000 events per task, trimmed in the writing transaction.** The spec asks for a reset marker for "a cursor behind retained history", so history is bounded. 1,000 is ten times the `phases` bound. `max_records` defaults to 100, which gives at most about 200 evidence and canonical events per attempt.
3. **Reset rule.** A cursor below oldest − 1, or above head, gives `reset: {oldest_sequence}` and events from the oldest retained one. A cursor above head cannot come from this history.
4. **`accepted` in the admission transaction** for each origin. The spec separates "accepted" and "queued". Only the admission transaction knows the acceptance time.
5. **Backfill: one `snapshot` marker per legacy task.** It has `recorded_at` null, and it records the stored status and outcome. No historical phase is invented (S13 §Data migration).
6. **The T1 state is one predicate** for list and detail (IMPLEM-023). Its precedence is in the contract Definitions.
7. **Historical and current are separate.** TR2 is source-free and holds stored historical counts. TR4 is governed: it holds current support usability and publication availability, behind the S10 owner validity ports. This makes S13-A03 ("historical counts remain separate from current usable publication") and S13-A05 (revoke, then removal on the next revalidation) observable on different reads.
8. **Byte bounds** (IMPLEM-020).
   - Fields that grow with stored data: TR2 `attempts` and `publication_ids` (cap 20 each, with count and flag), TR4 `support` (cap 100), `publications` and `attempts` (cap 20), TR3 `events` (limit ≤ 100) and TR1 `tasks` (limit ≤ 100).
   - No S13 read echoes a request value. No item holds free text: codes come from closed lists, and the rest is IDs and times.
   - The worst pages are E10, E11 and E12.
9. **Capped owner reads that S13 calls** (IMPLEM-020):
   - `AcquisitionTasks.list` (LIMIT 100 today; paged by S13);
   - `CompletionInbox.list` (LIMIT 100, not used by S13 reads);
   - `UsageAccounting.task_operations` (newest 100; TR4 links to costs and does not copy them);
   - `TaskLineage` support and publications (S13 adds the caps);
   - `runnable()` (batches of 500; unchanged).

## Lessons and catalog rows applied

- **IMPLEM-015:** C3.11 rows for `after`, `limit` and `cursor`, with the value one above each bound, a 4,300-digit value and a negative value (E13–E16). Stored JSON tampers cover `progress`, `coverage` and the retry time (E19–E21).
- **IMPLEM-017:** each row names its AC. The test map is due before handoff.
- **IMPLEM-019:** AC5 bounds apply to each S13 read, not only TR3.
- **IMPLEM-020:** see choices 8 and 9.
- **IMPLEM-021:** the wait-code rule reuses `RETRYABLE_WAIT_CODES` (E27). The failure-code rule reuses `lineage.TASK_FAILURE_CODES` (E26).
- **IMPLEM-022:** the expected sequences and states are literals (E46).
- **IMPLEM-023:** one T1 state predicate for TR1 and TR2. One envelope per TR3 status path (E33).
- **IMPLEM-014:** each bound appears in the `git grep` row E55.
- **Catalog:**
  - C2.1–C2.4 and C2.7–C2.10 apply.
  - C3.5–C3.7 and C3.11 apply.
  - C4.1, C4.2 and C4.4–C4.6 apply.
  - C5.1, C5.2, C5.4 and C5.5 apply.
  - C6.1, C6.2 and C6.4–C6.6 apply.
  - C8.1–C8.4 apply.
  - C1 and C7 do not apply (the reasons are in the contract).

## Size

The spec says size S. The contract needs a table with a backfill, writes on four admission paths and eight worker points, four routes, a client screen, an inspector kind and a retirement. I estimate size M. The lane is full in any case (DDL and a public API).

## Questions for the product owner

1. **[S13-Q1] Event table (DDL).** The installed `phases` array cannot give a stable cursor or per-event times, because of the 100-entry trim, no stored count and no time per entry.
   - A: add `task_progress_events` (the contract). *Recommended.*
   - B: derive events from `phases` and add a total-count column. This is also DDL, it still has no per-event time, and it breaks S13-A01 after a trim.
   - C: derive with no DDL, and treat every trim as a reset. The timeline then has no event times, so T1 cannot show when a phase happened.
2. **[S13-Q2] Retention per task.**
   - A: 1,000 newest events, trimmed in the writing transaction. *Recommended.*
   - B: 100, the same as `phases`.
   - C: no trim. The reset marker is then needed only for a cursor above head.
3. **[S13-Q3] Retirement and existing tests.** Retire the legacy HTML views of `GET /tasks`, `GET /tasks/{id}` and `GET /tasks/{id}/lineage`. Keep `/tasks/{id}/costs`, the submit form, the inbox and the proposals. This edits tests that exist at the base (`tests/test_task_lineage.py:166-406`, `tests/test_tasks.py`, `tests/client/task-coverage.mjs` and others), only for the retired views, with one parity test per retired view.
   - A: approve this. *Recommended.*
   - B: keep the legacy views and defer retirement. This conflicts with the S13 §UI obligation.
4. **[S13-Q4] T1 URLs.**
   - A: the client shell serves T1 at the installed paths `/tasks` and `/tasks/{id}`. *Recommended.* The `pipeline` navigation prefix, the `/tasks/{id}` link of `CompletionInbox` and the 303 of `POST /campaigns/{id}/tasks` then do not change.
   - B: use the S12 pattern `/?view=tasks` and `/?view=task&task=<id>`. Then `navigation.json`, the inbox `task_href`, the redirects and their tests change, and the path-prefix navigation needs a view rule.
5. **[S13-Q5] Agent tools `task.status` and `task.events`.** No tool framework exists. S14 lists these tools in its own tool set.
   - A: S13 delivers the owner reads only, and S14 registers the read-only tools over them. *Recommended.*
   - B: S13 adds a minimal tool registry with the two tools. This creates a registry before S14 decides its shape.
6. **[S13-Q6] Event granularity.**
   - A: one event for each committed phase, the same as `phases` (one `evidence_committed` and one `canonical_committed` per observation). *Recommended:* this needs no new aggregation rule, and retention bounds it.
   - B: one event per stage change, with counts. This is fewer events, but it adds an aggregation rule and its edge cases.
7. **[S13-Q7] `accepted` event.**
   - A: write it in each admission transaction (campaign, approved assistant proposal, schedule tick, campaign discovery). *Recommended.*
   - B: no `accepted` event. T1 then shows acceptance from `submitted_at` only, and the timeline starts at `collecting`.
8. **[S13-Q8] Revoked support in TR4.**
   - A: leave out each revoked or restricted support item, count it in `support_restricted`, and keep the read `governed`. *Recommended:* the other stages and counts stay visible.
   - B: make the whole TR4 envelope `withheld` when any item is restricted. This is the S10 candidate rule, but one revoked item then hides the whole pipeline view.

## Spec check

I found no conflict. The spec allows a table "only where cursor or timestamp requirements are unmet", and the findings above show that they are unmet. S13-Q1 asks the owner to confirm this.

## S13-Q3: existing tests that the retirement would change (first list, at `afca6a6`)

The owner approved S13-Q3 on 2026-12-09. The current list, from `git grep` at `d01f5a2`, is in the contract Risk flags.

Source: `git grep` at `afca6a6` for the retired views `GET /tasks`, `GET /tasks/{id}` (legacy HTML body) and `GET /tasks/{id}/lineage`. Under S13-Q4, `GET /tasks` and `GET /tasks/{id}` stay and serve the client shell (200). A test changes only when it reads the legacy HTML body or the lineage page. Each line says what changes.

Files that change (12, plus 1 that changes only if `task_views.py` is deleted):

1. `tests/test_tasks.py`
   - `test_local_form_establishes_authority_and_reopens_task_publication_after_restart`: it reads the `/tasks/{id}` HTML (`queued`, initiator, origin, the escaped purpose, run ID, publication ID and link). These assertions move to TR2 and the T1 render; the 303 `Location` and the `/tasks` 200 stay.
   - `test_pending_collection_resumes_saved_operation_and_ambiguous_operation_never_reissues`: it reads `provider_pending` and `resumable` from the HTML. This moves to TR2 `waiting`.
2. `tests/test_task_lineage.py`. Each lineage-page read moves to TR4:
   - `test_http_lineage_reopens_real_cost_attribution_and_governed_support_without_files`: the lineage link in the task page, then the lineage page.
   - `test_partial_ingestion_and_publication_failure_have_distinct_historical_paths`: the lineage page.
   - `test_restart_preserves_committed_publication_original_attempt_and_recovery_actor`: the lineage page.
   - `test_fake_source_error_and_pending_handle_never_escape_into_lineage`: the lineage page.
   - `test_source_provenance_distinguishes_partial_collection_from_ingestion`: the lineage page.
   - `test_workspace_and_explicit_visibility_are_checked_at_public_lineage_ports`: the lineage page 404 becomes TR4 404 `not_found`.
   - `test_process_display_and_retention_jointly_govern_current_lineage_support`: the lineage page.
3. `tests/test_task_concurrency.py` — `test_local_task_detail_displays_recoverable_execution_state`: it reads `Execution`, `recoverable` and `offline-task-worker` from the HTML. This moves to TR2 `execution`.
4. `tests/test_automated_interpretation.py` — `test_task_http_coverage_contains_labels_and_counts_without_recovery_ids`: it reads the `task.interpretation.*` marks from the HTML and runs `tests/client/task-coverage.mjs`. This moves to TR2 coverage and the T1 render.
5. `tests/client/task-coverage.mjs` (the helper of item 4): it fetches the `/tasks/{id}` HTML and checks 8 `task.interpretation.*` labels in EN and KO. This changes to the T1 screen over TR2.
6. `tests/test_campaign_coverage.py`
   - `test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_restart`: it reads `queued` and `Hero Cushion` from the HTML. This moves to TR2.
   - `test_worker_cost_refusal_remains_waiting_beside_the_original_shortlist`: it reads `cost_allowance_exhausted` from the HTML. This moves to TR2 `waiting.code`.
7. `tests/test_cost_admission.py` — `test_campaign_and_approved_assistant_workers_share_guard_and_http_reason`: it reads `cost_allowance_exhausted` from the HTML. This moves to TR2 `waiting.code`; the `/costs/{id}` read stays.
8. `tests/test_cost_reconciliation.py` — `test_confirmed_uncharged_failure_releases_exact_bound_but_cannot_restart_same_task_call`: it reads the cost text from `/tasks/{id}`. `/tasks/{id}` leaves the loop; `/costs/{id}` stays.
9. `tests/test_discovery_history.py` — `test_http_shows_zero_request_avoidance_and_separate_prior_publication_after_restart`: it reads the discovery-history section, the prior task link and the prior publication link from the HTML. This moves to TR2 and the T1 render.
10. `tests/test_live_discovery.py`
    - `test_http_reviews_live_contract_without_synthetic_or_readiness_claims_and_protects_server_config`: it reads the live route label from the HTML. This moves to TR2 and the T1 render.
    - `test_review_restart_reopens_existing_offline_receipt_after_manifest_disappears`: it reads the publication ID from the HTML. This moves to TR2 `publication_ids`.
11. `tests/test_schedule_allowance.py` — `test_http_schedule_and_task_expose_current_allowance_and_legitimate_fewer_records`: `/tasks/{id}` leaves the loop and its allowance facts move to TR2; `/schedules` stays.
12. `tests/test_schedules.py` — `test_http_operator_configures_offline_schedule_then_acknowledges_tasks_without_origin_fields`: it reads `schedule-offline-v1` from the task HTML. This moves to TR2. The task link on the schedules page stays.
13. `tests/test_source_capabilities.py` — `test_ac12_capability_consumers_import_no_adapter_module`: its parameter names `src/smi_review/task_views.py`. It changes only if the retirement deletes that file.

No change (link or status only): `tests/test_costs.py` (link on the costs page; `/tasks/{id}` status 200), `tests/test_tasks.py::test_campaign_task_errors_preserve_edits_and_identity_with_server_owned_basis` (status 200 at `Location`), `tests/test_completion_inbox.py` (`task_href`), `tests/test_decisions_parity.py` and `tests/client/decisions.test.mjs` (`/tasks/{id}` links).

**Finding for the parity tests.** The legacy detail page shows facts that TR2 in this contract does not hold:

- the scope and its text (`Hero Cushion`, the escaped purpose);
- `scope_version` (`schedule-offline-v1`);
- the initiator;
- the live route label;
- the discovery-history decision and its links;
- the daily allowance;
- the interpretation coverage labels;
- the cost summary.

If S13-Q3 is approved, AC12 parity ("each fact of the old page in TR1, TR2 or TR4") needs TR2 or TR4 to add these facts. The other option is for the contract to name the facts that leave with the old page. This is not merged, because S13-Q3 is open.

## Gap merge (S13-gapmerge, at `d01f5a2`)

Inputs: `reviews/S13-contract-gaps.md`, `reviews/S13-constraints.md` (copied to this tree), the DECISION and RULE lines of `answers/S13-g1-ans-decisions.md` and `answers/S13-g2-ans-decisions.md`, and the owner decision of S13-Q3 (`answers/OWNER-2026-12-09-s12-signoff.md`).

### Decisions merged into the contract

| Gap | Rule | Contract change |
|---|---|---|
| G1 | `recoverable` after a fault between the publication commit and completion; the publication stays visible | State rule 5 note; AC10 last item; E36 and E44 oracles |
| G2 | (Q6) a discovery skip has `collecting` | AC1; E09 oracle |
| G3 | `resumed` and `publication_committed` carry the stored status at that moment | `status` definition; new E68 |
| G4 | only `waiting` and `completed` carry the code | `code` definition; E26, E39; new E69 |
| G5 | one event per committed entry; repeats are separate; a replay is not written | Effect identity definition; AC1; new E70 |
| G6 | the transaction that records the phase writes the evidence and canonical events | AC1 writer list; E31 |
| G7 | (AC2) one snapshot | AC2 snapshot item; new E63 |
| G8 | exactly full last page: `next_cursor` null | AC3 (`limit` + 1 rows); new E64 |
| G9 | another UUID spelling is malformed, as the other reads do | AC3; AC5 (400 for a malformed path ID, 404 for an unknown one); E17; new E65 |
| G10 | 200 shell, "not found" | AC11; new E66 |
| G11 | owner null when the worker is gone or the task is finished | Live session definition; AC4; new E67 |
| G13 | two different codes: installed rule, not resumable | `code` definition; AC4; E19 |
| G14 | synthetic off: leave out, count, keep the read | AC6 `support`; new E73 |
| G15 | no support: HTTP 200, empty list | AC6 (`source_free`, ports only with IDs); new E74 |
| G16 | above 10,000: check and show only the displayed items | AC6 `support`; new E75 |
| G17 | a read may purge expired source data; no task or event change | AC8 (named tables as the oracle); E30; new E76 |
| G18 | filter before the cap; truncated only when more visible items exist | AC6 `support`; new E77 |
| G19 | one time | AC6 support identity; E41; new E78 |
| G20 | wrong type: unreadable or empty; the shared reader changes only for this case | AC4, AC6, AC13; new E71 |
| G21 | covered by the G20 rule (an undecodable JSON column is a stored value of a wrong type) | AC6; E71 |
| G22 | known values only, else null | Known values definition; AC4; new E72 |
| G23 | (E27) `resumable` needs the JSON boolean true | AC4; E19 |
| G24 | one refresh pages to the newest event | AC11; new E79 |
| G25 | submit time as acceptance, with a note | AC11 element contract; new E80 |
| G26 | stored phases and events both count | State rule 7; new E81 |
| G27 | add the facts to the reads and the screen | Wire locations; AC4; AC6; AC11 `[data-task-facts]`; AC12 fact lists; E53; new E82 |
| Q3 | owner approved: only the route calls change; the assertions stay; one parity test per retired page | Status; AC12; Risk flags (list from `git grep` at `d01f5a2`) |

### Acceptance criteria that were not testable

- AC1: effect identity is defined (G5). The order oracle names the case above 100 entries. The evidence and canonical transaction is named (G6).
- AC2: `recorded_at` is `now()` of the writing transaction; the `accepted` event equals `submitted_at`.
- AC3: `list(actor)` stays as installed. The new owner method `page(...)` returns `{tasks, next_cursor}`. The cursor check reads one task row before the page query (the old text said "before any task row is read").
- AC4: the TR2 `attempts` item shape and order are given. `publication_ids` use the installed receipt order (ascending ID), because the receipt has no time column.
- AC5: the reply budget replaces the fixed 1 MiB statement (S12 rule).
- AC6: withheld metadata has the closed `reason`; `frontier` owners are named (G15).
- AC8: the oracle names the tables; source rows are out of it (G17).
- AC10: the cost commitment is `UsageAccounting.task_operations` operation IDs, `limits.known_charge_bound` and `limits.billing_state`, equal before and after.
- AC11: the element text contract for the Node tests is given.
- AC12: each old-page fact is listed.
- Each "unchanged" statement has an oracle: AC8 (rows of named tables), AC10 (coverage and cost values before and after), AC13 (literal expected values of the same fixture).

### Statements changed to match the S12 final code (`git grep` at `d01f5a2`)

- Registration: S13 reads register through `smi_review.decisions.reply.read` with a `ReplyShape` (`src/smi_review/decisions/reply.py:243`); capped lists are `reply.CappedList` (`reply.py:59`); unreadable values are `reply.unreadable` (`reply.py:53`); `reply.read` sets `reasons=True`, so S13 errors have `error.reason` (null). Before: "at most 1,048,576 bytes" with no registration path.
- Cursor domain: `after` uses the S12 decimal rule and 0 to 2,147,483,647 (`reply.decimal_cursor`, `campaign_reads.MAX_POSITION`).
- Malformed path IDs: S10 (`workspace.py:145`), S12 (`decisions/commands.py:47`, `history.py:221`) and S17 (`graph_routes.py:35`) refuse a non-canonical UUID with 400 `invalid_request` (`ApiFault()` default). Before: "malformed gives 404". Now 400 for malformed and 404 for unknown (G9).
- S12 reads that compose task reads: only R14 (`decisions/governed.py:145-160`: `read_campaign_discovery`, `read`, `CompletionInbox.read_task`). Before: "R14 and R15".
- Docs lines for E54 and E56: `docs/tasks.md:145` and `:729`; the lineage page section is now `docs/local-review.md:605` (before: `:314`).
- Unchanged and checked: `navigation.json` `pipeline` (`/tasks`); `freshness.open`; the 303 `Location` of `POST /campaigns/{id}/tasks` (`app.py:476`) and `POST /proposals/{id}/approve` (`app.py:469`); the offer URL `/?view=offer&offer=<event_id>`; the inspector kinds in `workspace.mjs:80` (campaign, candidate).

### G12 (decided after the gap merge)

- S13-G12: `resumable` is false while a live worker holds the task, and true for a retryable code only when no live worker holds it. AC4 states the rule; E27, E42 and AC10 name the no-live-session case; the new row E84 covers the live-worker case. The [S13-G12] markers are removed.

### Note on the G1 decision line

The Answerer DECISION line of G1 is "(a)", and option (a) of the gap table is `published`. The RULE line and the constraint S13-G1 say `recoverable`. The contract follows the RULE and the constraint, which bind.

## Correction round 1 (S13-r1fix)

- C1: TR2 `progress` reads as unreadable when the stored value is not a JSON object.
- C2: contract AC1 now says that an event identity is kept only while its event is retained (S13-R1-C2). The same line is in `docs/tasks.md` and `src/smi_tasks/AGENTS.md`. There is no code or schema change.
- C3 and C4: each closed-set test on a stored value first requires a string (`progress.known_actor`, `status._interpretation`, `store.read_committed_publication`).
- C5 (S13-R1-C56): `AcquisitionTasks.read` and `TaskLineage.read` read a wrong-type scope, schedule, accounting day, progress phase, supplementation or support entry as empty, so TR2 and TR4 answer 200.
- C6 (S13-R1-C56): `status.closed_scope` is the one projection of TR2 `scope` and of the scope keys of TR4 `authority`. A value that does not have the closed shape of its key reads as null. TR4 `authority.initiator` is a known actor or null.
- C7: TR4 sends two derivations of one observation in separate validity calls and combines the calls into one ingestion owner entry.
- Report: `implementor/S13-r1fix-report.md`.

## Correction round 2 (S13-r2fix)

- C7: TR2 `supplementation` is `{state, decision, reason, current_support_count, available_count}`. `state` and `decision` use the closed owner sets `status.SUPPLEMENTATION_STATES` and `status.SUPPLEMENTATION_DECISIONS`; another value reads as null. T1 shows the three codes through the `task.supplementationState.*`, `task.supplementationDecision.*` and `task.supplementationReason.*` keys. The code stays in `data-value`.
- C10: when the stored coverage is a JSON object, TR2 `historical_coverage` and `interpretation` use the coverage of `AcquisitionTasks.read`. After G1 adoption they show the committed publication. `AcquisitionTasks.read` and TR4 do not change.
- C12: T1 shows the filter options, the list-row status, outcome and origin, the facts status, outcome, origin, execution and progress, and the inspector stage values through the `task.lifecycle.*` (status), `task.outcome.*`, `task.origin.*`, `task.execution.*` and `task.stage.*` keys. `taskCodeText` shows `task.value.unknown` for an unknown code. The status keys are `task.lifecycle.*`, not `task.status.*`, because the E62 guard keeps `task.status` free for the S14 agent tool (follow-up commit `ab2c07e`).
- S13-Q3c (owner approval, 2026-12-10): `tests/test_task_lineage.py:177-178, 232, 255, 256, 297, 384` and `tests/test_tasks.py:207` read the EN catalog text in place of the code.
- Report: `implementor/S13-r2fix-report.md`. Summary: `reviews/S13-r2fix-summary.md`.

## Correction round 3 (S13-r3fix)

- C1 (step-back method): `catalogs.mjs` has the display schema `TASK_DISPLAY` and one total display function `taskDisplay` (`taskDisplayAt`, `taskDisplayAttributes`). Every T1 site and every `task_lineage` inspector site shows its value through it; `taskValue`, `taskText` and `taskCodeText` are deleted. A code shows as catalog text and stays in `data-value`; an object shows labelled `task.field.*` fields.
- Coordinator product decision applied: the ingestion run status (`task.runStatus.*`), the run count names (`task.observationStatus.*`), the allowance enforcement (`task.enforcement.*`), the allowance count names (`task.disposition.*`), the discovery decision and reason (`task.discoveryDecision.*`, `task.discoveryReason.*`) and the supplementation reasons (`task.supplementationReason.*`, a shared code through `task.code.*`) show through catalog keys with EN and KO text. The route, intent, failure phase, coverage statements, actor kind and publication availability also have maps. The kind `data` is used only for open value sets (free text, IDs, times).
- The schema is in `catalogs.mjs`, not in a new module: the existing `tests/client/decisions-http.mjs` loads a fixed module list.
- `tests/test_task_parity.py` keeps the literal `NOT_SHOWN`: the wire keys that the screen uses only as an attribute, a link, a cursor or a condition.
- S13-Q3d (owner approval, 2026-12-10): `tests/test_tasks.py:917` reads `'Resumable: Yes'`.
- The one full run at `0f46f25` found two regressions of this round. Fixes: `TASK_AVAILABILITY_TEXT` keys `unavailable` by `UNAVAILABLE` from `freshness.mjs` (H3 registry scan), and `tests/test_task_parity.py` has a size check before the actor-kind `assert all(` (E46).
- S13-Q3e (owner approval, 2026-12-10, option A): `tests/client/task-coverage.mjs:12` copies `['api', 'catalogs', 'i18n', 'freshness', 'registry']`, because `catalogs.mjs` now imports `UNAVAILABLE`. Option B (an exception entry in the protected `tools/registry_literal_exceptions.toml`) was not approved.
- Report: `implementor/S13-r3fix-report.md`. Summary: `reviews/S13-r3fix-summary.md`.

## Correction round 4 (S13-r4fix)

- C1: `TaskReads.lineage_read` passes the earliest owner `checked_at` to `compose_governed` as `request_time` (the S10 rule), so a database clock ahead of the process clock keeps TR4 governed. A static test checks that every `compose_governed` call in `src` passes `request_time` (4 calls). `TaskLineage.current` docstring and `docs/tasks.md` TR4 changed. The S13 tests that read TR4 `data` check the content state first.
- C3: `docs/local-review.md:650` states the `task.lifecycle.*` progress fallback and the `unknown` entry of the first map.
- C7: the E35 test polls until the worker exits and asserts the events read while the worker is alive.
- C8: a new E70 test replays one committed observation through the worker (fault at the first canonical commit, successor run). No public fault point makes the run commit return the existing observation; the direct `progress.record` check stays as a unit check.
- C9: a strict Node walk finds no code as a word in any element text of T1 and the inspector, in EN and KO, and no catalog text equals or holds its code; 16 ordinary-word codes are listed with their catalog texts.
- C10: `_writer_sets` reads the run status, observation status, enforcement, discovery decision and reason, stage and execution sets from the writers in `src` with `ast`; the S13 owner tests use them. The publication availability set stays a literal.
- C2 and C4: known issues, not changed. No existing-test edit.
- Report: `implementor/S13-r4fix-report.md`. Summary: `reviews/S13-r4fix-summary.md`.
