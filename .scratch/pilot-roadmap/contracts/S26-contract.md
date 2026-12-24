# S26 contract

Lane: full — DDL, public /api/v1 change, protected files, retired pages.

Status: plan. Checked against `c04585b2` (S03, S04 and S20 installed; S21 and S22 contracts read, not installed). Source spec: `implementation-roadmap/specs/26-spending-operations.md`, cited as "S26 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery"). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". The acceptance checks are S26-A01 to S26-A05. The marks S26-Q1 to S26-Q6 name the owner questions of `implementor/S26-plan-notes.md`; a row that cites a mark is binding only after its answer. Until then the recommended option of the notes is the contract text.

## Objective

An authorized operator sees actuals, commitments, forecasts and meter health and selects a scope that the trusted file defines. S1 shows the reconciliation and meter recovery that trusted operations record, without reissuing acquisition. Rates, usage records, final reconciliation and meter recovery stay trusted Python operations. No browser form configures a rate, asserts a measurement or grants spending authority (S26 §Scope).

## Definitions used by this contract

- **Owner**: `smi_costs.UsageAccounting` (the "cost owner"). **Operator command layer**: `smi_review.configuration.operator` (S03).
- **Trusted file**: the validated configuration file. A **definition** is one `[cost_scopes.NAME]` table; `NAME` is the **definition name**. `config.cost_scopes` holds each definition as `(NAME, CostScope)`.
- **Definition digest**: the lowercase hex SHA-256 of `json.dumps(CostScope.document(), sort_keys=True, separators=(',', ':'), ensure_ascii=False)` encoded in UTF-8.
- **S1 adapter**: new module `smi_review/spending_reads.py`, class `SpendingReads`. It calls only the cost owner and the shared function of AC7. It holds no SQL. It registers each route through `decisions.reply.read` or `decisions.reply.command` with one `ReplyShape` for each read (`SHAPES`).
- **S1 reads** (GET, `/api/v1`, `Route.reasons` set, source-free):
  - SR1 `GET /spending`: the definitions, their stored state and allowance, the stored scopes that no definition names, the operator flag. No query key.
  - SR2 `GET /spending/operations`: a page of operation summaries. Query keys `scope` (optional), `cursor`, `limit` (1–100, default 25).
  - SR3 `GET /spending/operations/{operation_id}`: one operation.
  - SR4 `GET /spending/tasks/{task_id}`: the newest 100 operations of one task.
  - A GET accepts only its listed query keys, each at most one time. Another key or a repeated key is 400 `invalid_request`, reason null. The check order of a GET is: query keys, path value, `scope`, `limit`, `cursor`. Only the first failure is returned.
  - Each path ID is a canonical lowercase UUID. A bad path value and an unknown record give the same 404: SR3 `cost_operation_not_found`, SR4 `cost_task_attribution_not_found`.
- **S1 command** SC1 `POST /api/v1/spending/scopes` (CSRF and Origin required). Body keys exactly `request_id` (canonical lowercase UUID) and `payload`. `payload` keys exactly `definition` (a string of 1–200 code points) and `definition_digest` (64 lowercase hex characters). No other key at either level.
- **Owner request ID**: `s1:configure-scope:<request_id>`. **Request digest**: lowercase hex SHA-256 of the canonical JSON of `{"method": "configure_cost_scope", "workspace_id", "actor_id", "definition", "definition_digest"}`.
- **Spending operator**: the server actor when the trusted setting `[review].spending_operator` is `true` and the actor kind is `human` (S26-Q2).
- **Unreadable marker**: `{"state": "unreadable", "code": "spending_value_unreadable"}`. A stored value that its producer does not write reads as this marker.
- **Trusted operation names** (fixed list `TRUSTED_OPERATIONS`): `reconcile_usage`, `recover_meter`, `record_usage`, `configure-cost-scope`, `bind-cost-route`, `set-cost-ceiling`.
- **Shell addresses**: `/costs` (view `overview`), `/costs/{operation_id}` (view `operation`), `/tasks/{task_id}/costs` (view `task`).
- **S1 reasons** `S1_REASONS` (closed tuple, this order): `spending_operator_required`, `cost_definition_not_found`, `cost_operation_not_found`, `cost_task_attribution_not_found`, `cost_scope_not_found`, `cost_scope_request_conflict`, `cost_definition_changed`, `cost_scope_conflict`, `invalid_spending_payload`, `invalid_spending_scope`, `invalid_spending_cursor`.

## Acceptance criteria

1. **AC1 — Shell addresses.** (S26 §UI; S26-A05)
   - Each shell address serves the shell `views.spending_shell` with HTTP 200 and `[data-spending]`. The mount has `data-spending-view` and, for `operation` and `task`, `data-operation-id` or `data-task-id` with the escaped path segment. An unknown or malformed ID also gets the shell; the client shows `spending.notFound` and sends no read for a value that is not a canonical lowercase UUID.
   - The shell holds no cost value. The page links of other screens (`/costs/<operation_id>`, `costs_href` `/tasks/<task_id>/costs`) stay valid without change.
   - The navigation destination `spending` (`/costs`, prefix `/costs`) does not change. `/tasks/{id}/costs` keeps the destination `pipeline` that `shell.mjs` gives by the prefix `/tasks`.
2. **AC2 — SR1 overview.** (S26 §Owners, §UI; OFR-S02, FR-S02)
   - `data`: `definitions` (at most 50, ordered by definition name in code point order; each `{definition, definition_digest, scope_id, provider, service, classification, measurement_basis, currency, period_start, period_end, unit, rate_version, unit_rate, state, can_configure, allowance}`), `definition_count`, `definitions_truncated`, `other_scopes` (stored scopes of this workspace that no definition names; at most 50, by `scope_id` ascending; each `{scope_id, configuration, allowance}`), `other_scope_count`, `other_scopes_truncated`, `spending_operator` (boolean), `trusted_operations` (`TRUSTED_OPERATIONS`).
   - `state` is `not_configured` (no stored scope), `configured` (the stored document equals the definition document), `differs` (another stored document) or the unreadable marker (a damaged stored document).
   - `can_configure` is true only for the spending operator and `state` `not_configured`. `allowed_actions` holds `configure_scope` only when one definition has `can_configure` true. One predicate (spending operator) gives the authority part of `can_configure` and `allowed_actions`, and the SC1 authority check (step 1 of AC7).
   - `allowance` is null for `not_configured`. Otherwise it is the allowance view of AC6: the keys of `UsageAccounting.allowance`, plus `operation_count`, `unresolved_commitment_count`, `unresolved_uncertainty_count`, `unrecovered_meter_failure_count` and `result_statement` (AC12).
   - Amounts are decimal strings, never JSON numbers. No field sums amounts of two scopes.
3. **AC3 — SR2 operation page.** (S26 §Owners, §UI; OFR-S01)
   - `data`: `scope` (the filter or null), `operations` (newest `created_at` first, then `operation_id` descending), `operation_count` (all rows that the filter keeps), `next_cursor`.
   - An operation summary is `{operation_id, scope_id, currency, method, actor_kind, task_id, attempt_id, created_at, coverage_status, unknown_cost, billing_state, meter_health, bound_status, admission_state, admission_reason, actual_amount, commitment_amount, forecast_amount}`. Each field comes from the operation view of AC6 for that ID, so a summary equals SR3 in each shared field.
   - `scope` is 1–200 code points; another value is 400 `invalid_spending_scope`. A scope ID with no stored scope in this workspace is 404 `cost_scope_not_found`.
   - `next_cursor` names the order key of the last row. It is opaque. A cursor that the server cannot read is 400 `invalid_spending_cursor`. Each operation is reachable by following `next_cursor` from the first page.
4. **AC4 — SR3 operation detail.** (S26 §Owners, §UI, §Invariants; OFR-S01, OFR-S04, FR-S03)
   - `data`: each key of `UsageAccounting.read` (`operation_id`, `workspace_id`, `request_id`, `scope`, `actor`, `method`, `task_id`, `attempt_id`, `created_at`, `entries`, `reconciliations`, `unresolved`, `meter_recoveries`, `limits`, `actuals`, `forecasts`, `commitments`, `coverage`, `admission`, `allowance`, `enforced_monetary_control`), plus `entry_count`, `entries_truncated`, `reconciliation_count`, `reconciliations_truncated`, `meter_recovery_count`, `meter_recoveries_truncated`, `trusted_operations`, `task_wait` and `result_statement`.
   - Capped lists: `entries` at most 200 (order of `read`), `reconciliations` at most 50, `meter_recoveries` at most 50, each list of `unresolved` at most 201 members with its count. A cut list keeps its order and sets its truncated flag after the reply budget.
   - Each entry shows its kind, measurement ID, units, unit, unit rate, rate version, amount, currency, `measured_at`, provenance, basis and reason when the producer writes them. Each reconciliation shows its named commitment and uncertainty IDs, `settle_admission`, outcome, evidence ID, `reconciled_at` and operator. Each recovery shows its failure IDs, `recovered_at`, evidence ID and operator.
   - `task_wait` is `{task_id}` when `task_id` is not null and `admission.state` is `refused` or `admission.reason` is a code of `REFUSAL_REASONS` or `PAUSED_REASONS`; else null. The client shows it as a link to `/tasks/<task_id>`.
   - `trusted_operations` names the operations that record final evidence and meter recovery. SR3 offers no action.
5. **AC5 — SR4 task operations.** (S26 §UI; OFR-S01)
   - `data`: `task_id`, `operations` (summaries of AC3, newest 100 in the order of `UsageAccounting.task_operations`), `truncated`, `limit` (100), `coverage` (`recorded_attribution_only` or `unknown`), and for each scope of the shown operations its allowance view in `allowances` (by `scope_id` ascending).
   - A task with no operation gives `operations` `[]` and `coverage` `unknown`, HTTP 200. A missing cost is unknown, never zero.
6. **AC6 — One ledger computation and damaged stored values.** (S26 §Failure; AT §Shared contract; catalog C3.7)
   - New module `smi_costs/ledger.py` holds one pure computation of the allowance figures and of the operation status figures (`status`, `bound_status`, `billing_state`, `meter_health`, `enforcement_basis`, totals, unresolved IDs) over decoded rows. `UsageAccounting.allowance`, `read`, `list`, `task_operations` and the admission path call it with the strict decoder; their results do not change for any value that a producer writes. The new owner reads `allowance_view`, `operation_view`, `operation_page`, `task_operation_views` and `stored_scopes` call it with the tolerant decoder.
   - The tolerant decoder reads each stored field with the reader of its kind. Amount: a JSON string that `Decimal` reads, finite, at least 0, at most 37 integer digits and at most 24 fractional digits. Units and unit rate: the rule of `contracts.decimal`. Time: `contracts.timestamp` with a UTC value. ID list: a list of at most 201 distinct strings of 1–200 code points. Closed code: a string of its owner set. Boolean: JSON `true` or `false`. Other text: a string of 1–200 code points.
   - A value that fails its reader is the unreadable marker. A total, status, health, bound or blocked reason that reads an unreadable value is the unreadable marker. No total omits an unreadable amount, and no status reads a damaged value as healthy.
   - Each S1 read returns HTTP 200 for each damaged value of C3.7. The strict path keeps its result for the same values: it raises before any adapter call, and the adapter call count is 0.
7. **AC7 — SC1 scope selection.** (S26 §Scope, §Owners, §Failure; S26-A04; AT §Shared contract; S26-Q1)
   - New shared function `apply_cost_definition(config, costs, actor, definition, request=None)` in `smi_review/configuration/operator.py`. `configure-cost-scope --section NAME` calls it with `request=None`, and its arguments, output and exit codes do not change. SC1 calls it with `request` `(owner request ID, request digest)`.
   - Check order of SC1 (after the shared router checks: envelope keys, CSRF token, body length, parse, `request_id`; then the writer rule of `reply.command` with the reason `invalid_spending_payload`): (1) spending operator, else 503 `configuration_required`, reason `spending_operator_required`; (2) payload keys and types, else 400 `invalid_spending_payload`; (3) saved request of the owner request ID: an equal request digest gives the saved receipt with status `duplicate`; another digest gives 409 `cost_scope_request_conflict`; (4) the definition exists in the trusted file, else 404 `cost_definition_not_found`; (5) `definition_digest` equals the current definition digest, else 409 `cost_definition_changed` with `current_digest`; (6) owner call. Step (3) comes before steps (4) to (6): an exact replay is `duplicate` also after the definition left the file or changed.
   - New owner method `UsageAccounting.configure_scope_request(scope, actor, *, request_id, request_digest)` runs in one transaction: it inserts the claim into the new table `cost_scope_requests` (columns `workspace_id`, `request_id`, `scope_id`, `definition`, `definition_digest`, `request_digest`, `outcome`, `operator_id`, `recorded_at`; primary key `(workspace_id, request_id)`; `outcome` is `configured` or `unchanged`), inserts the scope like `configure_scope`, and records the outcome `configured` (a new scope row) or `unchanged` (an equal stored document). A stored document that differs raises `cost_scope_conflict`, and the transaction keeps no claim and no scope row. New owner read `scope_request(request_id, actor)` gives the saved claim or null.
   - The primary key `(workspace_id, request_id)` of `cost_scope_requests` holds the check and the write. Two concurrent calls with one request ID give one `configured` or `unchanged` and one `duplicate` (equal digest) or `cost_scope_request_conflict` (other digest).
   - Receipt `data`: `{status, request_id, definition, scope_id, definition_digest, recorded_at}`. `status` is `configured`, `unchanged` or `duplicate`. A `duplicate` gives the saved `scope_id`, digest and `recorded_at`. The receipt holds no amount, rate or configuration value other than the scope ID.
   - The command sends no rate, amount, unit, measurement, provenance, ceiling, pause, route, actor or scope ID. It creates no operation, ceiling, route binding or admission.
8. **AC8 — Operator setting.** (S26 §Owners; S26-Q2)
   - `[review].spending_operator` is a boolean, default `false`; another type gives the configuration error of `boolean`. The flag `--spending-operator` of the review entry point overrides it like `--monitoring-operator`. `compose` passes it to `ReviewApp(spending_operator=...)`. The bootstrap `capabilities` holds `spending_operator` when it is true.
   - The CLI operator commands do not read the setting.
9. **AC9 — No browser authority over the ledger.** (S26 §Scope, §Invariants; S26-A03, S26-A04)
   - No HTTP route of `ReviewApp` calls `record_usage`, `record_forecast`, `record_commitment`, `record_uncertainty`, `reconcile_usage`, `recover_meter`, `configure_ceiling`, `configure_route` or `begin_operation` of the cost owner. A structural test reads each Python file of `src/smi_review` except `configuration/operator.py` and finds no such call.
   - SC1 refuses each payload with a key other than `definition` and `definition_digest` (for example `unit_rate`, `rate_version`, `amount`, `measured_at`, `provenance`, `measurement_basis`, `ceiling_amount`, `paused`, `operator_id`, `scope_id`) with 400 `invalid_spending_payload` and writes no row. A key `actor`, `actor_id`, `workspace`, `workspace_id`, `capabilities` or `correlation_id` at any depth is refused by the shared router parse with 400 `invalid_request`, reason null, before the parser.
   - `POST`, `PUT` and `DELETE` to each shell address answer as an unknown route and write no row.
10. **AC10 — Trusted reconciliation and recovery in S1.** (S26 §Owners, §Invariants, §Failure; S26-A02, S26-A03; OFR-S04)
    - After `reconcile_usage` of exact final portions of a failed expected meter, SR3 shows the reconciliation, `limits.meter_health` `failed` and `coverage.status` `meter_failure`, and SR1 shows `blocked_reason` `cost_coverage_unavailable`, until `recover_meter` names the failure. Then `meter_health` is `recovered` and the block ends.
    - A repeated equal reconciliation gives `duplicate`; a conflicting or overlapping one is refused. S1 then shows one settlement. No task, attempt, source request or adapter call is added (counted fake I/O).
    - The S1 views of a meter failure show the failure IDs, the unresolved liability IDs and the trusted operation names. They show no control that records evidence.
11. **AC11 — Separate classifications.** (S26 §Scope, §Invariants; S26-A04; FR-S02, PROP-28)
    - Synthetic actuals, provider-reported actuals, forecasts and unknown portions show in separate fields and texts, each with the exact currency and period of its scope. No view adds amounts of different scopes, currencies or periods.
    - A forecast-only scope shows `spending.forecastOnly.unenforced`. An actual above the ceiling shows `over_ceiling_amount` with `spending.allowance.overCeiling`; it is not cut to the ceiling.
    - Each amount shows as its decimal string with the currency code, the accounting basis and `measured_at`. The client never converts an amount to a JavaScript number.
12. **AC12 — Result statement.** (S26 §Owners; AT §Shared contract, ten items; POPOSAL.md:89-99; PROP-15)
    - Each allowance view and SR3 carry `result_statement` with exactly the ten keys `decision`, `observed_population`, `market_coverage`, `source_coverage`, `time_window`, `versions`, `evidence`, `uncertainty`, `freshness`, `limits`.
    - `decision`: `blocked_reason`, or `admission_open` for an enforced scope with no block, or `not_enforced` for a scope with no enforced control. `observed_population`: `{operation_count}`. `market_coverage` and `source_coverage`: `not_applicable`. `time_window`: `{period_start, period_end}`. `versions`: `{rate_version, measurement_basis, enforcement_basis}`. `evidence`: `{entry_count, reconciliation_count, meter_recovery_count}`. `uncertainty`: `{unknown_cost, unresolved_commitment_count, unresolved_uncertainty_count, unrecovered_meter_failure_count}`. `freshness`: `{checked_at}`. `limits`: `{zero_overshoot_guaranteed: false, billing_lag_bound: null, commercial_charge_verified: false}`.
    - Each value comes from the other fields of the same body.
13. **AC13 — Admission under competing workers.** (S26-A01; OFR-S02)
    - Two real worker processes race one metered scope whose ceiling admits one reservation. Exactly one adapter call runs; the other worker gets `cost_allowance_exhausted` and no call. SR1 then shows `outstanding_amount` equal to the admitted reservation and `available_amount` `0`. SR3 of the refused operation shows `admission.state` `refused` and `task_wait`.
14. **AC14 — S1 screen.** (S26 §UI)
    - New client modules: `spending.mjs` (DOM, events and effects, mounted by `entry.mjs` on `[data-spending]`), `spending-form.mjs` (the pure reducer `reduceSpending` and `offers`), `spending-display.mjs` (the display schema `SPENDING_DISPLAY`, the code maps and one total render function `spendingDisplay`/`spendingDisplayAt`). `src/smi_review/http.py` serves the three modules.
    - The `overview` view shows the definitions with their state, allowance and result statement, the other stored scopes and the first SR2 page with Load more. The `operation` view shows SR3. The `task` view shows SR4 and a link that opens the `task_lineage` inspector (`?lineage=<task_id>`).
    - The scope form is in the `overview` view: a choice of one definition with `can_configure` true, the definition document as read-only text, and one submit control. It shows only for the spending operator. Without the role it shows `spending.operatorRequired`.
    - Each visible text comes from `catalogs.mjs` keys `spending.*` in EN and KO. The keys are one contiguous block in each locale, before the first `task.` key. `tools/check_client.mjs` passes. Screens build text nodes only.
    - S1 has no key handler of its own. Native controls keep the browser behavior.
15. **AC15 — Display schema and code texts.** (S26 §UI; catalog C5.6)
    - `SPENDING_DISPLAY` declares each leaf of SR1–SR4 and of the SC1 receipt and error, with one kind for each leaf (`code`, `id`, `time`, `amount`, `count`, `flag`, `text`, `record`, `list`). One total function renders each leaf: null, the unreadable marker, a wrong type and an unknown code each have a catalog text. No branch shows a raw code, a field name or JSON text.
    - Code maps with one EN and KO text for each value that a producer writes: `COST_CODES`; each code that an installed `dispatch_guard` returns; `S1_REASONS`; classification; measurement basis; entry kind; admission state; coverage status; bound status; billing state; meter health; enforcement basis; definition state; receipt status; result decision; `TRUSTED_OPERATIONS`; actor kind; the `report_basis` values. Each map equals its owner set; a test reads the sets from the owners.
    - The entry leaves cover each key that a producer writes in each entry kind (synthetic usage, provider usage with token counts, forecast, commitment, unknown, meter failure); a test runs each real producer and compares the key trees.
16. **AC16 — Command state model.** (S26 §Failure; AT §Shared contract "conflicts preserve the human's draft"; catalog C6.13)
    - State facts of `spending-form.mjs`, kept in screen memory only:

      | Fact | Start event | End events |
      |---|---|---|
      | F1 `stored` (definitions with digest and state, `allowed`, read number) | `loaded` with a read number not below F7 | the next applied `loaded` |
      | F2 `selected` `{definition, definition_digest}` | `select` | `select` of another definition; `clearSelection`; `acceptCurrent` replaces its digest |
      | F3 `in_flight` `{request_id, body}` | `submit`; `resend` | `accepted`, `unchanged`, `duplicate`, `refused`, `conflict` or `uncertain` for that `request_id` |
      | F4 `uncertain` `{request_id, body}` | `uncertain` | a result of the `resend` other than `uncertain`; `discardUncertain` |
      | F5 `conflict` `{reason, current_digest}` | `conflict` (`cost_definition_changed`, `cost_scope_conflict`, `cost_scope_request_conflict`); an applied `loaded` where the digest of the selected definition differs from F2 | `select`; `clearSelection`; `acceptCurrent` |
      | F6 `receipt` `{status, read_floor}` | `accepted`, `unchanged`, `duplicate` | the first applied `loaded` with a read number not below `read_floor` |
      | F7 `last_read` | the first `loaded` | never |

    - Rules:
      - R1 A `loaded` with a read number below F7 changes nothing.
      - R2 An applied `loaded` sets F1 and keeps F2. A selected definition that the read does not hold shows `spending.form.definitionGone` and offers no `submit`.
      - R3 While F3 or F4 is set, no command starts, except `resend` from F4.
      - R4 `resend` sends the retained `request_id` and body unchanged. A resend is never automatic.
      - R5 `refused` and `conflict` keep F2 and show the reason text. The next `submit` has a new `request_id`.
      - R6 Each `accepted`, `unchanged` or `duplicate` starts exactly one SR1 read and sets `read_floor` to its read number. `refused`, `conflict` and `uncertain` start no read.
      - R7 `localeChanged`, `readFailed`, focus and timer events change no F2 to F6 fact.
      - R8 A result for a `request_id` that is not in F3 changes nothing.
      - R9 No reachable state has zero controls, except while F3 is set; that state ends with the result of the request.
      - R10 `acceptCurrent` sets the F2 digest to the digest of the newest applied read and sends nothing.
    - Controls (`offers(state)`, one pure function; the screen and the checker read it):

      | State | Offered |
      |---|---|
      | no F2–F5 | `select` |
      | F2 set, the definition `can_configure`, no F3–F5 | `select`, `clearSelection`, `submit` |
      | F2 set, the definition not in F1 or not `can_configure`, no F3–F5 | `select`, `clearSelection` |
      | F3 set | none |
      | F4 set | `resend`, `discardUncertain` |
      | F5 set with `cost_definition_changed` or a changed read digest | `select`, `clearSelection`, `acceptCurrent` |
      | F5 set with another reason | `select`, `clearSelection` |

    - An event that the state does not offer changes nothing and has no effect.
17. **AC17 — Model checker.** (S26 §UI; catalog C6.13; IMPLEM-011, IMPLEM-017)
    - `tests/client/spending-form-check.mjs` explores each order of events up to the profile depth against a model world with two definitions, a trusted file whose digest can change, a second tab that configures a definition, a lost response, a late result, an older read after a newer read and a language change. The world answers each producer status: `configured`, `unchanged`, `duplicate`, each SC1 reason and `uncertain`.
    - The model computes each expected fact from the events and the rule text of AC16, not from the reducer state. An exemption cites a rule ID of AC16.
    - The checker asserts R1–R10 with a positive oracle each, a no-stuck oracle (R9), a never-returns oracle (R8), the F1–F7 start and end events, and the control table in each reached state. Each event of the alphabet occurs in at least one path.
    - `tests/client/spending-form.test.mjs` runs the default profile and one mutation for each of R1–R10 and for each fact end of F2–F6; each mutation fails the checker.
    - Default profile: depth 8, at most 2,000,000 states, `exhausted` true. Deep profile: depth 12. The checker returns `{states, transitions, depth, exhausted, seconds}`; `implementor/S26-report.md` records both profiles.
18. **AC18 — Freshness.** (S26 §UI; S26-A05; S26-Q3)
    - Each S1 read goes through the S04 freshness utility with one key for each open read: `spending` (SR1), `spending-operations:<scope or *>:<cursor or first>` (one SR2 page), `spending-operation:<operation_id>` (SR3), `spending-task:<task_id>` (SR4). The reducer `read` effect of R6 is the only read outside a key. No other timer or poll exists.
    - A revalidation that returns a changed body renders the new state with no page load. An older response never replaces a newer one. A withhold clears the view content as a whole.
    - The source-dependent view of S1 is the `task_lineage` inspector that the `task` view opens. When support is revoked while it is open, the next successful revalidation of TR4 removes the support values (the S13 behaviour in the S1 shell).
19. **AC19 — Agent tool read.** (S26 §UI; S26-Q4)
    - `smi_review/tools` adds the read tool `cost.allowance` (`{request_id, scope_id}`), which calls `UsageAccounting.allowance_view` and returns the allowance view of AC6. `AgentTools` takes the cost owner as an optional keyword argument; without it the tool gives `unavailable`.
    - No tool name reaches `reconcile_usage`, `recover_meter` or any writer of AC9. The names `cost.reconcile` and `cost.recover_meter` give `tool_not_found`.
20. **AC20 — Legacy retirement and parity.** (S26 §UI; catalog C6.11)
    - Before the removal, the base renders of `cost_views.index`, `cost_views.detail` and `cost_views.task_operations` are committed as `tests/fixtures/s26/legacy-<page>-<state>.html`, made at `c04585b2` from real owner rows, for these states: index (two operations; empty); detail (synthetic measured with control; provider reported; forecast only; meter failure unresolved; reconciled and recovered; with task and attempt); task (two operations; truncated at 101; no operation).
    - One parity test for each of the three retired views reads its fixtures, finds each item of the parity map, and asserts the S1 place with a real S1 body and the real client module.
    - After the parity tests pass, `cost_views.py` is removed and the three addresses serve the shell.
21. **AC21 — Fixtures and stubs.** (catalog C8.1, C8.6; IMPLEM-022)
    - `tests/client/spending-values.mjs` holds one recorded real response of each S1 read and of SC1 (each status and each reason). A Python test makes the same responses from real PostgreSQL rows and compares each key, each list shape and each JSON type with the recording. The checker world, the parity tests and the screen tests read this one recording.
    - The rows come from the real producers: `SyntheticOperationAdapter`, `ProviderOperationAdapter`, `record_forecast`, `record_commitment`, `record_uncertainty`, the service-bound violation of the synthetic adapter, `reconcile_usage` and `recover_meter`. No test makes a provider or network request.
22. **AC22 — Documents.** (S26 §Data, §UI; catalog C4)
    - `docs/costs.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md` (ERD, dictionary and 98 installed tables), `docs/user-guide.md`, `docs/development.md`, `docs/evaluation.md` and the instruction files of Interfaces touched state the installed S26 behaviour. New ADR `docs/adr/0026-operator-scope-selection-and-tolerant-spending-reads.md`.
    - `docs/client-review-checklist.md` gets a short S1 checklist for S25 or S35. Its state is "not run". It is not a completion gate.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | C1.3 | Trusted file defines `Café` (NFC); SC1 `definition` `Café` in NFD | 404 `cost_definition_not_found`; no row | AC7 |
| E02 | C1.4 | Trusted file defines `MODEL`; SC1 `definition` `ＭＯＤＥＬ` | 404 `cost_definition_not_found`; no row | AC7 |
| E03 | C1.5 | Trusted file defines `straße`; SC1 `definition` `STRASSE`, then `strasse` | each 404 `cost_definition_not_found` | AC7 |
| E04 | C1.7 | SC1 `definition` `""`, then `"   "` | `""` 400 `invalid_spending_payload`; `"   "` 404 `cost_definition_not_found`; no row | AC7 |
| E05 | C1.6 | Trusted file defines `비용` and `비`; SR1 | both definitions, order `비` then `비용`; each name shown unchanged in EN and KO | AC2, AC14 |
| E06 | C2.1 | SR2 `scope=alpha` with 3 operations of `alpha` and 2 of `beta` | 3 rows, all `alpha`; `operation_count` 3 | AC3 |
| E07 | C2.2 | SR2 `scope=alpha&limit=2` with the 3 newest rows of `beta` and 3 older rows of `alpha` | 2 `alpha` rows and a `next_cursor`; the next page 1 row and `next_cursor` null | AC3 |
| E08 | C2.3 | SR2 for all scopes, then with `scope=alpha` | each ID of the filtered pages is in the full pages | AC3 |
| E09 | C2.4 | SR2 `limit` `0`, `101`, `+5`, `05`, `1.0` | each 400 `invalid_request`, reason null; no owner call | AC3 |
| E10 | C2.4 | SR2 `limit` `1`, then `100` | 1 row; then up to 100 rows | AC3 |
| E11 | C2.4 | Trusted file with 51 definitions | SR1 `definitions` 50, `definition_count` 51, `definitions_truncated` true | AC2 |
| E12 | C2.8 | 51 stored scopes that no definition names, the wanted one 51st by `scope_id` | SR1 `other_scopes` 50, `other_scope_count` 51, truncated true; SR2 `scope=<51st>` reaches it | AC2, AC3 |
| E13 | C2.8 | One task with 101 operations, the oldest has `meter_failure` | SR4 100 operations, `truncated` true; the oldest operation's scope allowance in `allowances` shows `cost_coverage_unavailable` | AC5 |
| E14 | C2.8 | One operation with 201 entries | SR3 `entries` 200, `entry_count` 201, `entries_truncated` true; totals count all 201 | AC4 |
| E15 | C2.10 | SR3 worst page: 201 entries each with a 200-code-point provenance of U+0001, 50 reconciliations and 50 recoveries each with 201 IDs of 200 code points | HTTP 200; reply at most 1,048,576 bytes; each cut list has its count and flag | AC4 |
| E16 | C2.10 | SR1 worst page: 50 definitions and 50 other scopes, each text field 200 code points of U+0001 | HTTP 200; reply at most 1,048,576 bytes | AC2 |
| E17 | C2.11 | Follow `next_cursor` of SR2 from the first page with `limit=1` over 30 operations | 30 distinct IDs; the last page `next_cursor` null | AC3 |
| E18 | C2.11 | SR2 `cursor` `abc`, a cursor with a changed time, a cursor of 5,000 characters, an empty `cursor` | each 400 `invalid_spending_cursor`; no owner call | AC3 |
| E19 | C2.9 | SC1 for a definition while `set-cost-ceiling` later sets a ceiling on that scope | SC1 `configured`; the ceiling is set only by the CLI; SR1 shows it after the next read | AC7, AC8 |
| E20 | C2.9 | Stored scope with a route binding (`bind-cost-route`); SR1 | allowance view and SR3 `limits` unchanged from the strict read | AC2, AC6 |
| E21 | C2.5 | Trusted file with no `[cost_scopes]` table | SR1 `definitions` `[]`, `definition_count` 0; no `configure_scope` action | AC2 |
| E22 | C3.1 | SC1 body nested 33 levels deep, then 10,000 levels; control: 32 levels with `definition` an object | 33 and 10,000: 400 `invalid_request`, reason null (router depth 32); control: 400 `invalid_spending_payload`; no row; no 503 | AC7 |
| E23 | C3.3 | SC1 `definition_digest` of 5,000 digits | 400 `invalid_spending_payload` | AC7 |
| E24 | C3.5 | SC1 with `payload` missing `definition_digest`; with `definition` `5`; with a duplicate key `definition` in the JSON text | missing key and wrong type: 400 `invalid_spending_payload`; duplicate key: 400 `invalid_request`, reason null (router parse); no row | AC7 |
| E25 | C3.5 | `[review].spending_operator = "yes"`; `= 1`; missing | configuration error for the first two; `false` when missing | AC8 |
| E26 | C3.10 | SC1 `definition` of 200 code points, then 201 | 200: the existence check runs; 201: 400 `invalid_spending_payload`; the receipt echoes at most 200 code points | AC7 |
| E27 | C3.12 | SC1 `definition` with U+0000; with a lone surrogate | 400 `invalid_spending_payload` from the writer rule of `reply.command` (it runs before the operator check); no row | AC7 |
| E28 | C3.7 | SQL sets `cost_entries.body.amount` to a 5,000-digit integer string, both signs; control: 37 integer digits | damaged: SR1, SR2, SR3 HTTP 200, the amount and `actual_amount` the unreadable marker; control: shown exactly | AC6 |
| E29 | C3.7 | `body.amount` `"1e400"`, `"NaN"`, `"Infinity"`, JSON number `1e400`, boolean `true`, `[]`, `{}` | each the unreadable marker; HTTP 200; the strict `allowance` raises before any adapter call | AC6 |
| E30 | C3.7 | `body.amount` with 25 fractional digits; control: a real product of units and rate with 24 fractional digits | damaged: unreadable; control: shown exactly | AC6 |
| E31 | C3.7 | `body.units` `10**400` as a string; `body.unit_rate` `-1` | each the unreadable marker | AC6 |
| E32 | C3.7 | `body.measured_at` `9999-12-31T23:59:59-05:00`, `0001-01-01T00:00:00+05:00`, `"x"`, `5` | each the unreadable marker; HTTP 200 | AC6 |
| E33 | C3.7 | `cost_reconciliations.body.commitment_ids` `{}`, `[[]]`, a list of 202 IDs, `"a"` | each: `unresolved`, `coverage.status`, `blocked_reason` and the commitment totals the unreadable marker; HTTP 200 | AC6 |
| E34 | C3.7 | `cost_reconciliations.body.settle_admission` `"true"`; `body.outcome` `[]` | each the unreadable marker; `billing_state` unreadable | AC6 |
| E35 | C3.7 | `cost_meter_recoveries.body.failure_ids` `{}` and a list of 202 IDs | `meter_health` and `blocked_reason` the unreadable marker, never `recovered` | AC6 |
| E36 | C3.7 | `cost_scopes.configuration.classification` `[]`; `.currency` `{}`; `.unit_rate` `"1e400"`; `.period_start` out of range | SR1 `state` the unreadable marker for that definition, `can_configure` false; the allowance fields that read it unreadable; HTTP 200 | AC2, AC6 |
| E37 | C3.7 | `cost_scopes.configuration` nesting depth 10,000 in an unknown key; control depth 5,000 | HTTP 200 for both; the read decodes no unknown key | AC6 |
| E38 | C3.7 | `cost_admissions.reason` `"<b>x</b>"` (text no producer writes) | SR3 `admission.reason` the unreadable marker; client `spending.value.unreadable`; no markup | AC6, AC15 |
| E39 | C3.7 | `cost_entries.body.reason` `{}`; `body.provenance` of 201 code points | each the unreadable marker | AC6 |
| E40 | C3.11 | SR2 cursor whose decoded time is 1 above its bound, 4,300 digits, negative | each 400 `invalid_spending_cursor` | AC3 |
| E41 | C3.2 | `configure-cost-scope --sec MODEL` | unchanged from `c04585b2`: applies `MODEL` | AC7 |
| E42 | C4.1 | docs/costs.md §Reads and local detail, line "No browser form can configure a rate..." | new text: the S1 screen, SC1 selects one named definition with a request ID; rates, usage, reconciliation and recovery stay trusted Python operations | AC22 |
| E43 | C4.4 | `git grep` "There is no browser control form" (docs/costs.md:173) and "These pages have no browser forms" (docs/local-review.md:363) | each sentence names the S1 scope selection as the one browser form and keeps "no rate, ceiling or measurement form" | AC22 |
| E44 | C4.4 | docs/local-review.md:270, :957, :969, :979 (`/tasks/{id}/costs` "stays a legacy HTML page") | each states that the address serves the S1 shell | AC22 |
| E45 | C4.6 | `git grep` "97 installed tables", "all 97" in docs and planning files | docs/data-model.md:27 says 98; each other hit names its bound or shows 98 | AC22 |
| E46 | C4.2 | `configuration/AGENTS.md` "69 codes" | unchanged (69); S1 reasons are a separate set | AC22 |
| E47 | C4.1 | `src/smi_review/AGENTS.md` line 15 (cost pages) and the S13 line "`GET /tasks/{id}/costs` stays HTML" | new text for S1; the S13 line names the S1 shell | AC22 |
| E48 | C4.1 | `src/smi_costs/AGENTS.md` | names `ledger.py`, the strict and tolerant decoders, `configure_scope_request`, `scope_request` and `cost_scope_requests` | AC22 |
| E49 | C4.5 | docs/client-review-checklist.md S1 steps, not run | each expected outcome proved with the real client module (which view holds the field, whether the control is disabled) | AC22 |
| E50 | C4.8 | docs/costs.md "Calculate allowance over all operations" and "newest-100" sentences | each still true; the S1 page cap 100 and the SR4 cap 100 named with their counts | AC22 |
| E51 | C4.4 | implementation-roadmap/traceability.md rows FR-P05, FR-S01–S03, OFR-S01–S04 | one S26 planning-snapshot note above the table; rows unchanged | AC22 |
| E52 | C4.6 | `tests/test_s20_enablement.py:89` pinned sentence of docs/costs.md | sentence unchanged | AC22 |
| E53 | C5.1 | New code `cost_scope_request_conflict` | in `smi_costs/codes.py`, `COST_CODES`, the golden set, `S1_REASONS`, the client map in EN and KO, the H3 appendix | AC7, AC15 |
| E54 | C5.1 | Each code of `S1_REASONS` | one `spending.reason.*` key in EN and KO; HTTP status and retry kind per AC7 | AC15 |
| E55 | C5.2 | SC1 error with reason `future_code` (stub); SR3 admission reason that no producer writes | client shows `spending.reason.unknown` and `spending.value.unreadable`; no code text | AC15 |
| E56 | C5.4 | Each code of `COST_CODES` stored as `cost_admissions.reason` and `cost_entries.body.reason` by SQL | SR3 returns the code; the client shows its `spending.code.*` text in EN and KO | AC6, AC15 |
| E57 | C5.5 | Undamaged ledger with every entry kind, a reconciliation and a recovery | `allowance_view` equals `allowance` in each shared key; `operation_view` equals `read` in each shared key | AC6 |
| E58 | C5.5 | `can_configure` and SC1 authority for operator on/off × state `not_configured`/`configured`/`differs`/unreadable | `can_configure` true only for on × `not_configured`; SC1 refuses off with `spending_operator_required`; SC1 on × `configured` gives `unchanged` | AC2, AC7 |
| E59 | C5.6 | Render every code of every code leaf, nested ones included, in EN and KO from the real producer key sets | each shows its catalog text; no code token in element text; no catalog text equals its code; visited leaves equal schema leaves | AC15 |
| E60 | C5.1 | Each code that an installed `dispatch_guard` returns, stored as admission reason | SR3 returns it; the client shows its text | AC15 |
| E61 | C6.1 | `configure-cost-scope --section MODEL` twice, then with a changed `MODEL` | unchanged from `c04585b2`: `configured`, `configured`, `cost_scope_conflict` exit 1 | AC7 |
| E62 | C6.1 | `UsageAccounting.allowance`, `read`, `list`, `task_operations`, `scope` on producer rows | results equal the results at `c04585b2` (recorded) | AC6 |
| E63 | C6.1 | `readiness` allowance diagnostics | unchanged | AC6 |
| E64 | C6.2 | SR1–SR4 on a database with no cost row | HTTP 200; no row written; no scope, operation or claim created | AC2–AC5 |
| E65 | C6.3 | SC1 refused at each step (1)–(5) and at the owner conflict | `cost_scope_requests` and `cost_scopes` byte-identical | AC7 |
| E66 | C6.4 | Owner `configure_scope_request` with a database error after the claim insert | transaction rolled back; no claim; 503 `retry unknown-external-response`; an exact resend then gives `configured` | AC7 |
| E67 | C6.9 | SC1 request A `configured`; same `request_id` with another `definition` | 409 `cost_scope_request_conflict`; no row | AC7 |
| E68 | C6.9 | Same `request_id` with another `definition_digest` | 409 `cost_scope_request_conflict` | AC7 |
| E69 | C6.9 | Same `request_id` and body after the trusted file removes the definition | `duplicate` with the saved `scope_id` | AC7 |
| E70 | C6.9 | Same `request_id` and body after the trusted file changes the definition | `duplicate` | AC7 |
| E71 | C6.9 | Same `request_id` and body while the stored scope document is damaged | `duplicate` | AC7 |
| E72 | C6.9 | Same `request_id` with a changed body while the server actor is not the spending operator | 503 `spending_operator_required` (step 1 wins) | AC7 |
| E73 | C6.9 | Same `request_id` used before by MC1 of S20 | SC1 runs normally (the owner request ID prefix `s1:configure-scope:` is separate) | AC7 |
| E74 | C6.9 | Same `request_id` replayed by another human actor (server restarted with another `local.actor_id`) | 409 `cost_scope_request_conflict` | AC7 |
| E75 | C6.9 | SC1 with an empty CSRF header and a forged `unit_rate` key | 403 `csrf_required` (router check wins); no row | AC7, AC9 |
| E76 | C6.9 | `definition_digest` of the old file after a restart with a changed definition | 409 `cost_definition_changed`, `current_digest` the new digest; no claim | AC7 |
| E77 | C6.10 | Two concurrent SC1 calls, one `request_id`, equal bodies, barrier after the claim insert | one `configured`, one `duplicate`; one claim row; one scope row | AC7 |
| E78 | C6.10 | Two concurrent SC1 calls, one `request_id`, different definitions | one success, one 409 `cost_scope_request_conflict` | AC7 |
| E79 | C6.10 | Two concurrent SC1 calls, two `request_id`s, one new definition | one `configured`, one `unchanged`; one scope row; two claims | AC7 |
| E80 | C6.10 | SC1 concurrent with `configure-cost-scope` for the same definition | one scope row; SC1 status `configured` or `unchanged`; the CLI prints `{"status": "configured"}` and exits 0 | AC7 |
| E81 | C6.11 | Each parity item P01–P31 | the S1 place or the decision of the parity map | AC20 |
| E82 | C6.12 | `overview` open; another process records a commitment on scope `alpha`; focus, then the timer | the SR1 view shows the new `outstanding_amount`; one extra read for each change; no other poll | AC18 |
| E83 | C6.12 | `operation` open; `reconcile_usage` settles it; timer | SR3 view shows the reconciliation; `billing_state` `final_measurement_recorded` with no page load | AC10, AC18 |
| E84 | C6.12 | SR1 read 1 sent, SR1 read 2 sent and answered, then read 1 answered | view keeps read 2 | AC18 |
| E85 | C6.12 | `task` view with the lineage inspector open; source policy revoked; timer | next successful TR4 revalidation removes the support values; the S1 task view stays | AC18 |
| E86 | C6.13 | Each pair of events of the alphabet in both orders (checker) | R1–R10 hold; each fact ends at an end event of AC16 | AC16, AC17 |
| E87 | C6.13 | Tab A and tab B select the same definition; B `configured`; A `submit` | A gets `unchanged` with its own request ID; A F2 kept; one SR1 read | AC16 |
| E88 | C6.13 | Tab A selects `alpha`, tab B selects `beta`; both submit | each its own receipt; each F6 ends at its own read floor | AC16 |
| E89 | C6.13 | `submit`, response lost (`uncertain`), the file changes, `resend` | resend sends the same `request_id` and body; result `duplicate` or 409 `cost_definition_changed`; never a second scope write | AC16 |
| E90 | C6.13 | SR1 read sent before a `configured` receipt and answered after it | read number below `read_floor`: F6 stays; the next read ends it | AC16 |
| E91 | C6.13 | A late `accepted` for a discarded `request_id` | changes nothing (R8) | AC16 |
| E92 | C6.13 | Each control that `offers` does not hold, fired in each reached state | no state change, no effect | AC16, AC17 |
| E93 | C6.13 | Key rule focus places | none: S1 has no key handler; Enter and Space on the native select and button keep browser behaviour | AC14 |
| E94 | C6.5 | Legacy `cost_scopes` row from `configure-cost-scope` before S26, no claim; SC1 for it | `unchanged`; SR1 `state` `configured` | AC7 |
| E95 | C8.1 | Recorded SR1–SR4 and SC1 responses | the Python test rebuilds each from real rows with equal keys, list shapes and JSON types | AC21 |
| E96 | C8.2 | Expected amounts in E28–E31 and AC13 | literals (`0.125`, `0.375`, `0`), not a value read by the owner query | AC13, AC21 |
| E97 | C8.3 | Each assertion over all definitions, entries or codes | also asserts the set is not empty | AC15, AC21 |
| E98 | C8.6 | Each stub key of `spending-values.mjs` | names the owner line that writes it; the real producer row gives a non-null value of the same type | AC21 |
| E99 | — (S26-A01) | Two real worker processes, ceiling `0.125`, reservation `0.125` each | one adapter call; the other `cost_allowance_exhausted`; SR1 `outstanding_amount` `0.125`, `available_amount` `0` | AC13 |
| E100 | — (S26-A02) | Synthetic service-bound violation; `reconcile_usage` of the exact final units; SR1, SR3; then `recover_meter` | before recovery `meter_health` `failed` and `blocked_reason` `cost_coverage_unavailable`; after it `recovered` and the block ends | AC10 |
| E101 | — (S26-A03) | Equal reconciliation twice; then a conflicting one; then an overlapping one | `recorded`, `duplicate`, refused, refused; SR3 one reconciliation; no task, attempt or adapter call added | AC10 |
| E102 | — (S26-A04) | Scopes: synthetic USD, provider-reported USD, forecast-only KRW, a scope with an unknown entry | SR1 four allowance views, each with its currency and period; no field with a sum across scopes; forecast-only shows `spending.forecastOnly.unenforced` | AC11 |
| E103 | — (S26-A04) | Actual above the ceiling after a late usage | `over_ceiling_amount` above 0 with `spending.allowance.overCeiling`; `actual_amount` not cut | AC11 |
| E104 | — (S26-A04) | Payload with `provenance`, `measured_at`, `measurement_basis`; then a payload with `actor_id` | first: 400 `invalid_spending_payload`; second: 400 `invalid_request`, reason null; no row | AC9 |
| E105 | — (S26-A04) | SR2 `scope=<scope_id of workspace other>`; SR3 of an operation of workspace `other` | 404 `cost_scope_not_found`; 404 `cost_operation_not_found` | AC3, AC4 |
| E106 | — (S26-A05) | `tools/check_client.mjs` with the S1 keys; a key missing in KO | passes; with the missing key it fails | AC14 |
| E107 | — (AC19) | `cost.allowance` for a stored scope; `cost.reconcile`; `cost.recover_meter` | the allowance view; `tool_not_found`; `tool_not_found` | AC19 |
| E108 | — (AC4) | Operation refused with `cost_allowance_exhausted` and a task | SR3 `task_wait` `{task_id}`; client link `/tasks/<task_id>` | AC4 |
| E109 | — (AC1) | `/costs/not-a-uuid`, `/costs/<UPPERCASE UUID>`, `/tasks/<unknown uuid>/costs` | shell 200; `spending.notFound` with no read for the first two; SR4 for the third gives `coverage` `unknown` | AC1, AC5 |
| E110 | — (AC9) | `POST /costs`, `POST /costs/<id>`, `POST /tasks/<id>/costs` | unknown route; no row | AC9 |

- C7 not applicable: S26 adds no program launcher and no tool entry point.
- C1.1, C1.2 and C1.8 not applicable: S26 matches no text inside text.

### Parity map

Pages: I = `cost_views.index` (`/costs`), D = `cost_views.detail` (`/costs/{id}`), T = `cost_views.task_operations` (`/tasks/{id}/costs`).

| Item | Legacy render at `c04585b2` | S1 place or decision | AC |
|---|---|---|---|
| P01 | I: heading "Usage and costs" | `nav.spending` heading of the shell | AC20 |
| P02 | I: note "Newest 100 operations. Coverage beyond configured records is unknown. Open an operation for its authoritative scope allowance." | `spending.operations.note`; decision: SR2 pages all operations with `operation_count`; the unknown-coverage sentence stays | AC20 |
| P03 | I: row link to `/costs/{id}` with the service name | SR2 row link `/costs/{operation_id}` with `spending.field.service` | AC20 |
| P04 | I: method and coverage status of each row | SR2 `method`, `coverage_status` text | AC20 |
| P05 | I: empty "No recorded operations. Cost is unknown." | `spending.operations.empty` | AC20 |
| P06 | D: heading "Cost detail" | `spending.operation.title` | AC20 |
| P07 | D: provider / service · classification | SR3 `scope.provider`, `scope.service`, `scope.classification` text | AC20 |
| P08 | D: "No commercial charge. Measured units and rates are synthetic development inputs." | `spending.basis.synthetic` | AC20 |
| P09 | D: "Provider-reported usage valued at explicit configured rates. Final commercial charge is not established by this report." | `spending.basis.providerReported` | AC20 |
| P10 | D: "Enforced synthetic monetary ceiling." / "Configured provider monetary admission ceiling." / "No enforced monetary ceiling." | `spending.enforcement.*` from `limits.enforcement_basis` and `enforced_monetary_control` | AC20 |
| P11 | D: "Scope ceiling: X CUR" | allowance `ceiling_amount` with currency | AC20 |
| P12 | D: "Admission:" raw JSON | labelled leaves of `admission` (state, reason, max units, reserved amount); decision: no JSON text | AC20 |
| P13 | D: "Authoritative scope allowance:" raw JSON | the allowance view leaves and `result_statement`; decision: no JSON text | AC20 |
| P14 | D: "Known charge bound" (value or Unknown) | `limits.known_charge_bound`, null as `spending.value.unknown` | AC20 |
| P15 | D: "Bound status" | `limits.bound_status` text | AC20 |
| P16 | D: "Billing state" · "Meter health" | `limits.billing_state`, `limits.meter_health` texts | AC20 |
| P17 | D: "Enforcement basis" | `limits.enforcement_basis` text | AC20 |
| P18 | D: "Billing lag bound: Unknown. Unresolved charges have no automatic expiry." | `spending.limits.billingLag` | AC20 |
| P19 | D: "No zero-overshoot guarantee for delayed or unbounded charges." | `spending.limits.noZeroOvershoot` | AC20 |
| P20 | D: "Synthetic measured amount" / "Configured-rate provider-reported amount" | `spending.actual.synthetic` / `spending.actual.providerReported` with the amount | AC20 |
| P21 | D: "Forecasts" and "Outstanding commitments" (value or Unknown) | `forecasts.amount`, `commitments.amount`, null as unknown | AC20 |
| P22 | D: "Coverage: … · Unknown cost: …" | `coverage.status` and `coverage.unknown_cost` texts | AC20 |
| P23 | D: "Declared commitments do not authorize work or reserve a ceiling. Missing amounts are unknown; amounts from different currencies or periods are not combined." | `spending.caveat.commitments` | AC20 |
| P24 | D: link "Exact task" `/tasks/{id}` and "Attempt {id}" | task link `/tasks/{task_id}` and `attempt_id` | AC20 |
| P25 | D: raw JSON "Operation", "Workspace", "Actor", "Method" | labelled leaves `operation_id`, `workspace_id`, `actor`, `method`, `request_id`, `created_at` | AC20 |
| P26 | D: raw JSON "Configuration" | labelled leaves of `scope` | AC20 |
| P27 | D: raw JSON "Entries and provenance", "Final reconciliations", "Meter recoveries", "Unresolved identities" | the entry, reconciliation, recovery and unresolved lists of AC4, with counts and truncation | AC20 |
| P28 | T: heading "Current cost control" and per operation "Exact cost operation" · coverage and the control summary | SR4 rows and the allowance views of `allowances` | AC20 |
| P29 | T: heading "Attributable usage and costs" and note "Newest 100 exact task operations. Recorded attribution does not establish complete billing coverage. Missing costs are unknown; currencies and accounting periods are not combined." | `spending.task.title`, `spending.task.note` | AC20 |
| P30 | T: "Cost operation history truncated; older attribution remains outside this view." | `spending.task.truncated` when `truncated` | AC20 |
| P31 | T: empty "No recorded attributable operation. Cost is unknown."; unknown task 404 | `spending.task.empty`; decision: an unknown task shows the shell and the empty text, HTTP 200 | AC20 |

The legacy pages have no form, control or recovery step.

## Interfaces touched

- **`/api/v1`**: 5 new routes SR1–SR4 and SC1. No existing route changes its request, reply or error. No new API error code; `error.reason` uses `S1_REASONS`.
- **Pages**: `/costs`, `/costs/{id}` and `/tasks/{id}/costs` serve the S1 shell (AC1). `cost_views.py` is removed.
- **`src/smi_costs`**: new `ledger.py`; `store.py` (the read and allowance bodies call `ledger.py`; new methods `allowance_view`, `operation_view`, `operation_page`, `task_operation_views`, `stored_scopes`, `configure_scope_request`, `scope_request`); `codes.py` (`COST_SCOPE_REQUEST_CONFLICT`); `schema.sql` (table `cost_scope_requests`). `admission.py`, `reconciliation.py` and `contracts.py` keep their results.
- **`src/smi_review`**: new `spending_reads.py`; `app.py` (the `ReviewApp` argument `spending_operator`, the route tuple entry `SpendingReads(...).routes()`, the capability, the three shell branches in place of the cost page branches); `views.py` (`spending_shell`); `http.py` (`BUNDLED_ASSETS`: three modules); `configuration/operator.py` (`apply_cost_definition`); `configuration/settings.py`, `configuration/entrypoints.py`, `configuration/composition.py` (the setting of AC8); `tools/__init__.py` (AC19, S26-Q4).
- **`src/smi_review/static/client`**: new `spending.mjs`, `spending-form.mjs`, `spending-display.mjs`; `entry.mjs` (one import and one mount branch); `catalogs.mjs` (the `spending.*` block of AC14 in each locale; no other key changes). `navigation.json`, `workspace.mjs`, `shell.mjs`, `tasks.mjs`, `monitoring.mjs`, `api.mjs`, `freshness.mjs`, `review.css` do not change. No new inspector kind.
- **Tables**: one new table `cost_scope_requests` (installed tables 97 → 98). **CLI**: no new command; `configure-cost-scope` unchanged. **Configuration**: `[review].spending_operator`, flag `--spending-operator`.
- **Docs**: `docs/costs.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md`, `docs/user-guide.md`, `docs/development.md`, `docs/evaluation.md`, `docs/client-review-checklist.md`, new `docs/adr/0026-operator-scope-selection-and-tolerant-spending-reads.md`, the S26 note in `implementation-roadmap/traceability.md`.
- **Instruction files** (protected): `AGENTS.md` in `src/smi_costs/`, `src/smi_review/`, `src/smi_review/api/` (the list of production command routes gets SC1), `src/smi_review/configuration/`, `src/smi_review/static/client/` and, with S26-Q4, `src/smi_review/tools/`. Each `CLAUDE.md` link stays.
- **New test files** (no approval needed): `tests/test_s26_*.py`, `tests/client/spending*.test.mjs`, `tests/client/spending-form-check.mjs`, `tests/client/spending-values.mjs`, `tests/fixtures/s26/`.

## Out of scope

- A browser form or tool that sets a rate, a ceiling, a pause, a route binding or a measurement, records usage, reconciles or recovers a meter.
- A change of admission, settlement, reconciliation or recovery rules. A provider evidence verification or a write-off policy.
- A cross-currency or cross-period total. A live provider request.
- The monitoring screens of S20–S22 and their links.

## Risk flags

- **Migration/DDL**: yes. New table `cost_scope_requests` (S26-Q1). The installed-table count changes 97 → 98.
- **Auth, secrets, credentials, live provider**: yes for authority. SC1 records a scope configuration from the browser for the configured spending operator (S26-Q2). No credential, rate or provider call.
- **Public `/api/v1` change**: yes. 5 new routes.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/check.py`, `tools/h1/` and CI no. `tools/registry_literal_exceptions.toml`: an entry only if a new client module holds `conflict` or `unavailable` as a state; each entry is listed at sign-off. Protected: the `AGENTS.md` files above and the existing tests below.
- **Owner behavior for other callers**: the strict reads and the admission path move their arithmetic into `ledger.py`; E57, E62 and E63 assert unchanged results. `configure_scope` and `configure-cost-scope` are unchanged (E61).
- **Shared files with S20, S21 and S22** (first writer): `src/smi_review/app.py`, `http.py`, `static/client/catalogs.mjs`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md`, `docs/user-guide.md`, `docs/development.md`, `docs/client-review-checklist.md`, `implementation-roadmap/traceability.md`, `configuration/composition.py` (S20), and the tests `test_decisions_commands.py`, `test_graph_screen.py`, `test_semantic_alerts.py`, `h3_registry_scan.py`. S26 does not edit `entry.mjs` lines other than its import and branch, `monitoring*.mjs`, `views.py` functions other than the new one, or `review.css`. The ADR number 0026 is free at `c04585b2`; the S21 and S22 contracts add no ADR.
- **Expected product diff size**: about 1,900 added and 120 removed lines in `src/`; about 3,200 lines of tests and fixtures; about 300 lines of docs. These numbers are estimates.

### Existing tests that S26 changes

| Test | Exact change |
|---|---|
| `tests/test_costs.py::test_cost_detail_http_reopens_separate_synthetic_amounts_and_escapes_metadata` | read SR3; the same amounts in separate fields; the stored metadata comes back as JSON text, never markup |
| `tests/test_costs.py::test_http_exposes_forecast_only_and_meter_failure_without_zero_or_control_claim` | read SR3: `coverage.unknown_cost` true, `enforced_monetary_control` false, `limits.enforcement_basis` `no_enforced_monetary_ceiling` |
| `tests/test_cost_reconciliation.py::test_confirmed_uncharged_failure_releases_exact_bound_but_cannot_restart_same_task_call` (:226-235) | read SR3 and SR4: `billing_state` `final_measurement_recorded`, `known_charge_bound` `0.125`, the billing lag and overshoot leaves, provenance `simulated-confirmed-not-billed`, actual `0` |
| `tests/test_task_retirement.py::test_ac12_the_task_cost_page_shows_the_cost_control_and_each_operation_detail` | read SR4: each operation and each allowance view once |
| `tests/test_task_retirement.py::test_ac12_the_task_cost_page_of_a_task_without_operations_states_unknown_cost` | read SR4: `operations` `[]`, `coverage` `unknown` |
| `tests/test_task_lineage.py::test_http_lineage_reopens_real_cost_attribution_and_governed_support_without_files` (:175-182) | read SR4 and SR3 for the same values (`oid`, `0.125`, `2.5`, `1000`, the two report IDs, the enforcement and limit leaves) |
| `tests/test_criteria_interpretation.py::test_concrete_responses_http_adapter_is_guarded_and_accounts_provider_usage_without_live_io` (:502-504) | read SR3: `scope.measurement_basis` `provider_reported`, `actuals.synthetic` false |
| `tests/test_cost_admission.py::test_campaign_and_approved_assistant_workers_share_guard_and_http_reason` (:174-175) | read SR3: `limits.enforcement_basis` `bounded_synthetic_service_contract_only`, `actuals.amount` `0.125` |
| `tests/test_semantic_alerts.py::test_http_semantic_journey_inbox_restart_and_current_policy_are_distinct_from_volume` (:321-322) | read SR3: `actuals.amount` `0.175` (S22 also edits this test; the ticket that merges second adds both changes) |
| `tests/test_h3_registries_db.py::test_tampered_admission_reason_is_shown_as_stored_text_escaped` | read SR3: the tampered reason is the unreadable marker; the client shows `spending.value.unreadable` with no markup |
| `tests/h3_registry_scan.py:76` | `cost` consumer `src/smi_review/cost_views.py` → `src/smi_review/spending_reads.py` |
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` (:424-425) | add `S26_ROUTES` (SR1–SR4, SC1) to the union and the count |
| `tests/test_graph_screen.py`, `STATIC_FILES` (:468-476) | add `spending.mjs`, `spending-form.mjs`, `spending-display.mjs` |
| `tests/test_h3_registry_golden.py`, `COST_CODES` (:36-52) | add `cost_scope_request_conflict` |
| `tests/test_conversation_docs.py:41` | 97 → 98 |
| `tests/test_graph_pages.py:1268`, `:1836` | `all 98 installed tables`; count 98 |
| `tests/test_s20_docs.py:140` | 97 → 98 |

These 17 entries need the product owner's approval (S26-Q5). No assertion becomes weaker.

Expected without change (read at `c04585b2`, not run for this plan):

| Test | Reach of S26 |
|---|---|
| `tests/test_conversation_http.py:88-89` | `/costs/<id>` answers 200 and the page holds the ID in `data-operation-id` |
| `tests/test_task_parity.py`, `tests/test_task_reads_http.py` | `costs_href` stays `/tasks/<id>/costs` |
| `tests/client/tasks.test.mjs`, `decisions.test.mjs`, `conversations.test.mjs`, `monitoring.test.mjs`, `monitoring-parity.test.mjs`, `discovery.test.mjs` | the link addresses stay |
| `tests/test_task_reads_http.py:485-488` | S1 reads are source-free; no new `compose_governed` call |
| `tests/test_client_foundation.py:96` | the fixture enables only `monitoring_operator` |
| `tests/test_operator_commands.py` | `configure-cost-scope` keeps its arguments, output and exit codes |
| `tests/test_h3_registries.py` (REASONS 69, documented lists, consumer files exist) | operator `REASONS` keep 69 codes; `cost-refusal-reasons` keeps 5 |
| `tests/test_cost_admission.py`, `tests/test_cost_reconciliation.py` other than the entries above, `tests/test_costs.py` other than the entries above | the strict owner results |
| `tests/test_agent_tools.py` | `describe()` lists `TOOLS`; the six-argument constructor stays valid |
| `tests/test_s20_enablement.py:89` | the pinned sentence of `docs/costs.md` stays |
| `tests/client/i18n.test.mjs`, `tests/client/decisions-catalog.test.mjs` | the catalog checker passes with the `spending.*` keys |

A needed edit of an existing test that is not in these tables is a new owner question.
