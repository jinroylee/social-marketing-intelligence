# S26 contract

Lane: full — DDL, public /api/v1 change, protected files, retired pages.

Status: plan, gap merge done. Checked against `c30ef027`; its `src/`, `tests/`, `docs/` and `tools/` are equal to `c04585b2` (S03, S04 and S20 installed; S21 and S22 contracts read, not installed). Source spec: `implementation-roadmap/specs/26-spending-operations.md`, cited as "S26 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery"). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". The acceptance checks are S26-A01 to S26-A05. The marks S26-Q1 to S26-Q6 and S26-G<n> name the binding lines of `reviews/S26-constraints.md`. A row marked `(G<n>)` closes the gap G<n> of `reviews/S26-contract-gaps.md`.

## Objective

An authorized operator sees actuals, commitments, forecasts and meter health and selects a scope that the trusted file defines. S1 shows the reconciliation and meter recovery that trusted operations record, without reissuing acquisition. Rates, usage records, final reconciliation and meter recovery stay trusted Python operations. No browser form configures a rate, asserts a measurement or grants spending authority (S26 §Scope).

## Definitions used by this contract

- **Owner**: `smi_costs.UsageAccounting` (the "cost owner"). **Operator command layer**: `smi_review.configuration.operator` (S03). **Task owner read**: `TaskStore.read(task_id, actor)`, the read that the legacy task cost page calls.
- **Trusted file**: the validated configuration file. A **definition** is one `[cost_scopes.NAME]` table; `NAME` is the **definition name**. `config.cost_scopes` holds each definition as `(NAME, CostScope)`. `compose` passes `config.cost_scopes` to `ReviewApp(cost_scopes=...)`; the default is `()` (G1).
- **Canonical JSON** of a value: `json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)` encoded in UTF-8.
- **Definition digest**: the lowercase hex SHA-256 of the canonical JSON of `CostScope.document()`.
- **S1 adapter**: new module `smi_review/spending_reads.py`, class `SpendingReads`. It calls only the cost owner, the task owner read (SR4 existence) and the shared function of AC7. It holds no SQL. It registers each route through `decisions.reply.read` or `decisions.reply.command` with one `ReplyShape` for each read (`SHAPES`). It alone turns the ledger sentinel `UNREADABLE` into the unreadable marker.
- **S1 reads** (GET, `/api/v1`, `Route.reasons` set, source-free):
  - SR1 `GET /spending`: the definitions, their stored state and allowance, the stored scopes that no definition names, the operator flag. No query key.
  - SR2 `GET /spending/operations`: a page of operation summaries. Query keys `scope` (optional), `cursor` (optional), `limit` (optional, default 25).
  - SR3 `GET /spending/operations/{operation_id}`: one operation.
  - SR4 `GET /spending/tasks/{task_id}`: the newest 100 operations of one existing task.
  - A GET accepts only its listed query keys, each at most one time. Another key or a repeated key is 400 `invalid_request`, reason null. The check order of a GET is: query keys, path value, `scope`, `limit`, `cursor`. Only the first failure is returned.
  - A request target above 8,192 bytes is refused by the router before the route: 400 `invalid_request` with no `reason` key (G25).
  - Each path ID is a canonical lowercase UUID. A bad path value and an unknown record give the same 404: SR3 `cost_operation_not_found`, SR4 `cost_task_attribution_not_found`.
- **`scope` value**: a string of 1–200 code points with no U+0000 and no lone surrogate, matched exactly against stored `scope_id` (no case fold, no Unicode normalization). Another value is 400 `invalid_spending_scope` (G24, G27).
- **`limit` value**: matches `^[1-9][0-9]{0,2}$` and is at most 100. Another value (for example `0`, `101`, `+5`, `05`, `1.0`, `٣`, `1_0`, ` 5`, `５`, `0x10`, `%00`) is 400 `invalid_request`, reason null (G24).
- **Cursor**: base64url with no padding of the canonical JSON of `[t, id]`. `t` is the order time of the last row: the string `infinity` or `-infinity`, or the integer count of microseconds since `1970-01-01T00:00:00Z` as a decimal string (optional `-`, no leading zero, no `+`), at least `-211813488000000000` and below `9224318016000000000`. `id` is the canonical lowercase `operation_id`. A cursor is at most 160 characters. A cursor that fails this form, or whose `(t, id)` names no stored operation of this workspace that the `scope` filter keeps, is 400 `invalid_spending_cursor` (G8, G24).
- **S1 command** SC1 `POST /api/v1/spending/scopes` (CSRF and Origin required). Body keys exactly `request_id` (canonical lowercase UUID) and `payload`. `payload` keys exactly `definition` (a JSON string of 1–200 code points) and `definition_digest` (a JSON string of exactly 64 lowercase hex characters). No other key at either level.
- **Owner request ID**: `s1:configure-scope:<request_id>`. **Request digest**: lowercase hex SHA-256 of the canonical JSON of `{"method": "configure_cost_scope", "workspace_id", "actor_id", "definition", "definition_digest"}`.
- **Spending operator**: the server actor when the trusted setting `[review].spending_operator` is `true` and the actor kind is `human` (S26-Q2).
- **Unreadable marker**: `{"state": "unreadable", "code": "spending_value_unreadable"}`. A stored value that its producer does not write reads as this marker. `smi_costs` holds no S1 code: `smi_costs/ledger.py` gives the sentinel `UNREADABLE`, and `spending_reads.py` writes the marker.
- **Trusted operation names** (fixed list `TRUSTED_OPERATIONS`): `reconcile_usage`, `recover_meter`, `record_usage`, `configure-cost-scope`, `bind-cost-route`, `set-cost-ceiling`.
- **Shell addresses**: `/costs` (view `overview`), `/costs/{operation_id}` (view `operation`), `/tasks/{task_id}/costs` (view `task`).
- **S1 reasons** `S1_REASONS` (closed tuple in `spending_reads.py`, this order). `cost_scope_request_conflict`, `spending_operator_required`, `cost_definition_not_found`, `cost_definition_changed` and the three `invalid_spending_*` codes are S1 codes; they are not in `COST_CODES`. `cost_operation_not_found`, `cost_task_attribution_not_found`, `cost_scope_not_found` and `cost_scope_conflict` are the `COST_CODES` constants, imported by name. Each reason has one status, error code and retry kind (S26-G19). `next_action` is `api_codes.NEXT_ACTION[retry_kind]`:

  | Reason | HTTP | `code` | `retry_kind` |
  |---|---|---|---|
  | `spending_operator_required` | 503 | `configuration_required` | `configuration-required` |
  | `cost_definition_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `cost_operation_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `cost_task_attribution_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `cost_scope_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `cost_scope_request_conflict` | 409 | `conflict` | `new-human-request` |
  | `cost_definition_changed` | 409 | `conflict` | `new-human-request` |
  | `cost_scope_conflict` | 409 | `conflict` | `operator-reconciliation` |
  | `invalid_spending_payload` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `invalid_spending_scope` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `invalid_spending_cursor` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |

  Another owner failure (a `psycopg.Error`, a missing table) is 503 `unavailable`, retry `unknown-external-response`, reason null.

## Acceptance criteria

1. **AC1 — Shell addresses.** (S26 §UI; S26-A05; catalog C6.11)
   - Each shell address serves the shell `views.spending_shell` with HTTP 200 and `[data-spending]`. The mount has `data-spending-view` and, for `operation` and `task`, `data-operation-id` or `data-task-id`.
   - The shell reads the path segment with `uuid.UUID(segment)`, as the legacy `identifier()` did. A segment that it reads (lowercase, uppercase, braced, 32 hex digits, `urn:uuid:`) gives the canonical lowercase UUID in the data attribute, and the client reads with it. A segment that it does not read gives the escaped segment; the client shows `spending.notFound` and sends no read (G37).
   - An unknown operation, or an operation of another workspace, gets the shell; SR3 gives 404 `cost_operation_not_found` and the client shows `spending.notFound`. An unknown task, or a task of another workspace, gets the shell; SR4 gives 404 `cost_task_attribution_not_found` and the client shows `spending.task.notFound`.
   - `/costs/`, `/costs/<id>/`, `/tasks/<id>/costs/`, `HEAD` on each shell address and each address with a query keep the status that they have at the base. The parity test records each base status and asserts it.
   - The shell holds no cost value. The page links of other screens (`/costs/<operation_id>`, `costs_href` `/tasks/<task_id>/costs`) stay valid without change. The page `<title>` texts stay "Usage and costs", "Cost detail" and "Task costs".
   - The navigation destination `spending` (`/costs`, prefix `/costs`) does not change. `/tasks/{id}/costs` keeps the destination `pipeline` that `shell.mjs` gives by the prefix `/tasks`.
2. **AC2 — SR1 overview.** (S26 §Owners, §UI; OFR-S02, FR-S02)
   - `data`: `definitions` (at most 50, ordered by definition name in code point order; each `{definition, definition_digest, scope_id, provider, service, classification, measurement_basis, currency, period_start, period_end, unit, rate_version, unit_rate, state, can_configure, allowance}`), `definition_count`, `definitions_truncated`, `other_scopes` (stored scopes of this workspace that no definition names; at most 50, by `scope_id` in code point order, SQL `ORDER BY scope_id COLLATE "C"`; each `{scope_id, configuration, allowance}`), `other_scope_count`, `other_scopes_truncated`, `spending_operator` (boolean), `trusted_operations` (`TRUSTED_OPERATIONS`). `measurement_basis` is `synthetic` when the document omits it (G28).
   - The definition fields come from the trusted file. `state` is `configured` when the stored `cost_scopes.configuration` equals the definition document by the SQL jsonb `=`; otherwise `not_configured` when no stored scope exists; otherwise the unreadable marker when the stored configuration is not an object or a known field fails its reader (AC6); otherwise `differs`. Two definitions with one `scope_id` each get their own `state` (G22).
   - For `differs` the client shows the trusted-file fields under `spending.side.trustedFile` and the stored allowance under `spending.side.stored`, with the stored `currency`, `period_start` and `period_end` beside the stored amounts. The stored configuration of a named scope is never in `other_scopes` (S26-G35).
   - `can_configure` is true only for the spending operator and `state` `not_configured`. `allowed_actions` holds `configure_scope` only when one definition has `can_configure` true. One predicate (spending operator) gives the authority part of `can_configure` and `allowed_actions`, and the SC1 authority check (step 1 of AC7).
   - `allowance` is null for `not_configured`. Otherwise it is the allowance view of AC6.
   - Amounts are decimal strings, never JSON numbers. No field sums amounts of two scopes.
3. **AC3 — SR2 operation page.** (S26 §Owners, §UI; OFR-S01)
   - `data`: `scope` (the filter or null), `operations` (newest `created_at` first, then `operation_id` descending; `infinity` sorts first and `-infinity` last), `operation_count` (all rows that the filter keeps), `next_cursor` (null on the last page).
   - An operation summary is `{operation_id, scope_id, provider, service, currency, method, actor_kind, task_id, attempt_id, created_at, coverage_status, unknown_cost, billing_state, meter_health, bound_status, enforcement_basis, known_charge_bound, admission_state, admission_reason, actual_amount, commitment_amount, forecast_amount}` (G36). Each field comes from the operation view of AC6 for that ID, so a summary equals SR3 in each shared field.
   - A `scope` that has no stored scope in this workspace is 404 `cost_scope_not_found`.
   - The reply shape of SR2 is paged: `page` `operations`, `item_code` `spending_value_unreadable`, `cursor(query, items, held)` the cursor of row `held`, `longest_cursor` a cursor of 160 characters (G29).
   - Each operation is reachable by following `next_cursor` from the first page of one unchanged ledger. Across a revalidation the client rule of AC18 applies.
4. **AC4 — SR3 operation detail.** (S26 §Owners, §UI, §Invariants; OFR-S01, OFR-S04, FR-S03)
   - `data`: each key of `UsageAccounting.read` (`operation_id`, `workspace_id`, `request_id`, `scope`, `actor`, `method`, `task_id`, `attempt_id`, `created_at`, `entries`, `reconciliations`, `unresolved`, `meter_recoveries`, `limits`, `actuals`, `forecasts`, `commitments`, `coverage`, `admission`, `allowance`, `enforced_monetary_control`), plus `entry_count`, `entries_truncated`, `reconciliation_count`, `reconciliations_truncated`, `meter_recovery_count`, `meter_recoveries_truncated`, `unresolved_counts` and `unresolved_truncated` (each `{commitment_ids, uncertainty_ids, meter_failure_ids}`), `trusted_operations`, `task_wait` and `result_statement`.
   - Capped lists: `entries` at most 200 (order of `read`), `reconciliations` at most 50, `meter_recoveries` at most 50, each list of `unresolved` at most 200 IDs in ascending order. A cut list keeps its order and sets its truncated flag after the reply budget. When the reply budget cannot hold the page, each `unresolved` list is a capped list of its own: IDs leave from its end, `unresolved_counts` keeps the count and `unresolved_truncated` is set after the cut; the `unresolved` object never becomes the unreadable marker (S26-GF3). The ID lists inside one reconciliation or recovery are shown whole (the producer writes at most 201 IDs) or as the marker.
   - Each entry shows its kind, measurement ID, units, unit, unit rate, rate version, amount, currency, `measured_at`, provenance, basis, reason, token counts, recorder and report basis when the producer writes them. Each reconciliation shows its named commitment and uncertainty IDs, `settle_admission`, outcome, evidence ID, `reconciled_at` and operator. Each recovery shows its failure IDs, `recovered_at`, evidence ID and operator.
   - `task_wait` is `{task_id}` when `task_id` is not null and `admission.state` is `refused` or `admission.reason` is a code of `REFUSAL_REASONS` or `PAUSED_REASONS`; else null. The client shows it as a link to `/tasks/<task_id>`.
   - `trusted_operations` names the operations that record final evidence and meter recovery. SR3 offers no action.
5. **AC5 — SR4 task operations.** (S26 §UI; OFR-S01)
   - SR4 first calls the task owner read. An unknown task, or a task of another workspace, is 404 `cost_task_attribution_not_found` with no cost owner call (G37; `docs/costs.md:88` stays true).
   - `data`: `task_id`, `operations` (summaries of AC3, newest 100 in the order of `UsageAccounting.task_operations`), `truncated`, `limit` (100), `coverage` (`recorded_attribution_only` or `unknown`), and for each scope of the shown operations its allowance view in `allowances` (by `scope_id` in code point order).
   - The reply shape of SR4 caps `operations` at 100 and `allowances` at 100, each with its count and flag (G29).
   - An existing task with no operation gives `operations` `[]` and `coverage` `unknown`, HTTP 200. A missing cost is unknown, never zero.
6. **AC6 — One ledger computation and damaged stored values.** (S26 §Failure; AT §Shared contract; catalog C3.7)
   - New module `smi_costs/ledger.py` holds one pure computation of the allowance figures (function `allowance_figures`, which holds the `reason = ... cost_codes.<NAME> ...` assignment of the blocked reason) and of the operation status figures (`status`, `bound_status`, `billing_state`, `meter_health`, `enforcement_basis`, totals, unresolved IDs) over decoded rows. `UsageAccounting.allowance`, `read`, `list`, `task_operations` and the admission path call it with the strict decoder; their results do not change for any value that a producer writes. The new owner reads `allowance_view`, `operation_view`, `operation_page`, `task_operation_views` and `stored_scopes` call it with the tolerant decoder.
   - **Fetch rule of the tolerant reads** (G5–G9). No tolerant read selects a whole JSON column as `jsonb`, and Python never decodes a stored JSON document. For each known field the SQL selects `jsonb_typeof(col #> path)` and `col #>> path` (text). An ID list selects its `jsonb_typeof`, its `jsonb_array_length` and, for the first 202 elements, each element type and text. A body that is not an object makes each of its fields the marker. A numeric column is selected as `col::text`. A time column is selected as `col::text` and passes the Time reader; an infinite time, and a finite time that a Python `datetime` cannot hold, is the marker. The SR2 order and the cursor read the raw column.
   - **Readers** (each a function of `ledger.py`; a value that fails is `UNREADABLE`):
     - Stored decimal (`amount`, `units`, `unit_rate`, `ceiling`, `reserved_amount`, `max_units`): a string that matches `^(0|[1-9][0-9]*(\.[0-9]*[1-9])?|0\.[0-9]*[1-9])$`, the exact spelling that `amount()` writes, with at most 37 integer digits and 24 fractional digits (S26-G13). `units`, `unit_rate` and `max_units` also pass `contracts.decimal`. A JSON number is not a stored decimal.
     - Null by classification: for a `forecast_only` scope, `unit`, `rate_version` and `unit_rate` are null and show `spending.value.unknown`; a null where the producer always writes a value (for example `unit_rate` of a `metered` scope) is the marker (G12).
     - Time: a string that `contracts.timestamp` reads, with an offset, finite.
     - Count (`token_usage.*`): a JSON integer of at most 4,300 digits, at least 0, shown as its digit string (G10).
     - ID list: a JSON list of at most 201 distinct strings, each 1–200 code points.
     - Closed code: a string of its owner set (classification, measurement basis, entry kind, admission state, `outcome` `succeeded`/`failed`, `report_basis`, actor kind).
     - Actor record (`actor`, `recorder`, `operator`, `dispatched_by`): an object with exactly `actor_id` (text) and `kind` (closed code) (G10).
     - Boolean: JSON `true` or `false`.
     - Text (`provider`, `service`, `unit`, `rate_version`, `provenance`, `method`, `evidence_id`, `scope_id`, `measurement_id`, `reconciliation_id`, `recovery_id`, `reason`): the rule of `contracts.text` (a string, not blank, at most 200 code points) (S26-G11).
     - Currency: a string that matches `^[A-Z]{3}$`. An entry currency that differs from its scope currency makes that entry the marker (S26-G11).
     - Code-or-text (`entries[].reason`, `admission.reason`): the text rule. The client shows the catalog text when the value is a registered code and the stored text otherwise (S26-G16, G17).
   - A total, status, health, bound, decision or blocked reason that reads an `UNREADABLE` value is `UNREADABLE`. No total omits an unreadable amount, and no status reads a damaged value as healthy. A total is the exact `Decimal` sum (precision 80) shown by `amount()`; the 37-digit bound applies to stored fields only (G14).
   - **Isolation** (G23): each S1 read runs in one `REPEATABLE READ, READ ONLY` transaction and takes no row lock. SR1, SR2 and SR4 read each scope inside that one snapshot. A reservation and its final usage are never both counted and never both missing. The strict `read` keeps its scope row lock.
   - Each S1 read returns HTTP 200 for each damaged value of C3.7. The strict path keeps its result for the same values: it raises before any adapter call, and the adapter call count is 0.
   - TR4 keeps its strict `task_operations` read. A damaged cost value makes the `task_lineage` inspector show its error text while SR4 shows the marker and still renders (S26-G15). This limit is stated in `docs/costs.md`.
7. **AC7 — SC1 scope selection.** (S26 §Scope, §Owners, §Failure; S26-A04; AT §Shared contract; S26-Q1, S26-G4, S26-G19, S26-G45)
   - New shared function `apply_cost_definition(config, costs, actor, definition, request=None)` in `smi_review/spending_scopes.py`; `configuration/operator.py` imports it for the CLI. The function and `CostDefinitionRefusal` stay outside the `configuration` package, so `ReviewApp` reaches them without the configuration parser (import contract I10) (S26-GF6). `configure-cost-scope --section NAME` calls it with `request=None`; it then calls `configure_scope` as at the base, and its arguments, output and exit codes do not change. SC1 calls it with `request` `(owner request ID, request digest, definition_digest)`. A refusal of the SC1 path raises `CostDefinitionRefusal(reason, current_digest=None)` of `spending_scopes.py`.
   - Check order of SC1 (after the shared server and router checks: target length, Origin, content type, CSRF token, body length, parse with depth 32, duplicate keys and forbidden keys, `request_id`; then the writer rule of `reply.command` with the reason `invalid_spending_payload`): (1) spending operator, else `spending_operator_required`; (2) payload keys and types, else `invalid_spending_payload`; (3) saved claim of the owner request ID: an equal request digest gives the saved receipt with status `duplicate`; another digest, or a claim that `scope_request` cannot read, gives `cost_scope_request_conflict` and writes nothing (S26-G4); (4) the definition exists in the trusted file, else `cost_definition_not_found`; (5) `definition_digest` equals the current definition digest, else `cost_definition_changed` with `current_digest`; (6) owner call. Step (3) comes before steps (4) to (6): an exact replay is `duplicate` also after the definition left the file or changed.
   - New owner method `UsageAccounting.configure_scope_request(scope, actor, *, request_id, request_digest, definition, definition_digest)` runs in one transaction. It inserts the claim into the new table `cost_scope_requests` (columns `workspace_id`, `request_id`, `scope_id`, `definition`, `definition_digest`, `request_digest`, `outcome`, `operator_id`, `recorded_at`; primary key `(workspace_id, request_id)`; `outcome` is `configured` or `unchanged`) with `ON CONFLICT DO NOTHING`. When the key is held it returns `{outcome: 'held', claim}` with the saved claim (or `UNREADABLE`) and writes nothing. Otherwise it inserts the scope like `configure_scope` and returns `{outcome: 'configured' | 'unchanged', claim}`. It compares the stored document with the SQL jsonb `=`, so a damaged stored document is a difference and is not decoded (G5). A stored document that differs raises `EvidenceError(cost_codes.COST_SCOPE_CONFLICT)`, and the transaction keeps no claim and no scope row. `apply_cost_definition` handles `held` as step (3).
   - New owner read `scope_request(request_id, actor)` gives the saved claim, `UNREADABLE` when a column fails its reader (`request_digest` and `definition_digest` 64 lowercase hex, `definition` and `scope_id` and `operator_id` text, `outcome` closed code, `recorded_at` finite), or null.
   - The primary key `(workspace_id, request_id)` holds the check and the write. Two concurrent calls with one request ID give one `configured` or `unchanged` and one `duplicate` (equal digest) or `cost_scope_request_conflict` (other digest).
   - `cost_scope_requests` has no row limit: one trusted local operator writes rows of under 1 KB, and a limit adds a code and a text with no user value. `docs/costs.md` and ADR 0026 state this choice (S26-G45).
   - Receipt `data`: `{status, request_id, definition, scope_id, definition_digest, recorded_at}`. `status` is `configured`, `unchanged` or `duplicate`. A `duplicate` gives the saved `scope_id`, digest and `recorded_at`. The receipt holds no amount, rate or configuration value other than the scope ID.
   - The command sends no rate, amount, unit, measurement, provenance, ceiling, pause, route, actor or scope ID. It creates no operation, ceiling, route binding or admission.
   - On a database without `cost_scope_requests` (not migrated), SC1 gives 503 `unavailable`, retry `unknown-external-response`, and writes no row; SR1–SR4 still give 200 (G21). `docs/costs.md` and `docs/local-review.md` say "migrate first" for the new table.
8. **AC8 — Operator setting.** (S26 §Owners; S26-Q2)
   - `[review].spending_operator` is a boolean, default `false`; another type gives the configuration error of `boolean`. The flag `--spending-operator` of the review entry point overrides it like `--monitoring-operator`; the file value applies when the flag is not passed. `compose` passes it to `ReviewApp(spending_operator=...)`. The bootstrap `capabilities` holds `spending_operator` when it is true.
   - The key `spending_operator` joins the `effective` document of `PilotConfig` only when its value is true. A file that does not set it, or sets it `false`, keeps its configuration digest (G2).
   - `spending_operator` and `monitoring_operator` are independent: each command checks only its own flag (G3).
   - The CLI operator commands do not read the setting.
9. **AC9 — No browser authority over the ledger.** (S26 §Scope, §Invariants; S26-A03, S26-A04)
   - Forbidden names: `record_usage`, `record_forecast`, `record_commitment`, `record_uncertainty`, `reconcile_usage`, `recover_meter`, `configure_ceiling`, `configure_route`, `begin_operation`, `configure_scope`, `configure_scope_request`. A structural test parses each Python file of `src/smi_review` except the two trusted files `configuration/operator.py` and `spending_scopes.py` (S26-GF6) with `ast` and fails on an `ast.Attribute` with a forbidden `attr` (a call or an alias) and on a `getattr` call whose second argument is a forbidden string constant. Text in a comment or a docstring does not fail (G41).
   - SC1 refuses each payload with a key other than `definition` and `definition_digest` (for example `unit_rate`, `rate_version`, `amount`, `measured_at`, `provenance`, `measurement_basis`, `ceiling_amount`, `paused`, `operator_id`, `scope_id`) with 400 `invalid_spending_payload` and writes no row. A key `actor`, `actor_id`, `workspace`, `workspace_id`, `capabilities` or `correlation_id` at any depth is refused by the shared router parse with 400 `invalid_request`, reason null, before the parser.
   - `POST`, `PUT` and `DELETE` to each shell address answer as an unknown route and write no row.
10. **AC10 — Trusted reconciliation and recovery in S1.** (S26 §Owners, §Invariants, §Failure; S26-A02, S26-A03; OFR-S04)
    - After `reconcile_usage` of exact final portions of a failed expected meter, SR3 shows the reconciliation, `limits.meter_health` `failed` and `coverage.status` `meter_failure`, and SR1 shows `blocked_reason` `cost_coverage_unavailable`, until `recover_meter` names the failure. Then `meter_health` is `recovered` and the block ends.
    - A repeated equal reconciliation gives `duplicate`; a conflicting or overlapping one is refused. S1 then shows one settlement. No task, attempt, source request or adapter call is added (counted fake I/O).
    - The S1 views of a meter failure show the failure IDs, the unresolved liability IDs and the trusted operation names. They show no control that records evidence.
11. **AC11 — Separate classifications.** (S26 §Scope, §Invariants; S26-A04; FR-S02, PROP-28)
    - Synthetic actuals, provider-reported actuals, forecasts and unknown portions show in separate fields and texts, each with the exact currency and period of its scope. No view adds amounts of different scopes, currencies or periods.
    - A forecast-only scope shows `spending.forecastOnly.unenforced`. An actual above the ceiling shows `over_ceiling_amount` with `spending.allowance.overCeiling`; it is not cut to the ceiling.
    - A measured zero shows `"0"`; a missing measurement shows null as `spending.value.unknown` with `coverage.status` `unmeasured` (G34).
    - Each amount shows as its decimal string with the currency code, the accounting basis and `measured_at`. The client never converts an amount or a count to a JavaScript number.
12. **AC12 — Allowance view and result statement.** (S26 §Owners; AT §Shared contract, ten items; POPOSAL.md:89-99; PROP-15; S26-G32, S26-G33)
    - The allowance view (`allowance_view`) has the keys of `UsageAccounting.allowance`, plus the scope-wide `operation_count`, `entry_count`, `reconciliation_count`, `meter_recovery_count`, `unresolved_commitment_count`, `unresolved_uncertainty_count`, `unrecovered_meter_failure_count`, `unknown_cost` (true when the scope has an unresolved uncertainty or commitment), `checked_at` (the owner read time: `transaction_timestamp()` of the read, ISO 8601 UTC) and `result_statement`.
    - Each allowance view and SR3 carry `result_statement` with exactly the ten keys `decision`, `observed_population`, `market_coverage`, `source_coverage`, `time_window`, `versions`, `evidence`, `uncertainty`, `freshness`, `limits`.
    - `decision` (first matching line): a `forecast_only` scope gives `not_enforced`; `blocked_reason` `cost_scope_paused` gives it; a period that is not open at `checked_at` (`period_start <= checked_at < period_end`) gives `period_inactive`; another non-null `blocked_reason` gives it; `available_amount` above 0, or `unit_rate` `0`, gives `admission_open`; else `allowance_exhausted`.
    - Allowance view statement: `observed_population` `{scope_operation_count}`; `market_coverage` and `source_coverage` `not_applicable`; `time_window` `{period_start, period_end}`; `versions` `{rate_version, measurement_basis, enforcement_basis}`, which names the scope configuration (`rate_version` and `measurement_basis` of the stored scope, `synthetic` when the document has no `measurement_basis`; `enforcement_basis` of that scope and `enforced_monetary_control`), not keys of the allowance view (S26-GF7); `evidence` `{scope_entry_count, scope_reconciliation_count, scope_meter_recovery_count}`; `uncertainty` `{unknown_cost, scope_unresolved_commitment_count, scope_unresolved_uncertainty_count, scope_unrecovered_meter_failure_count}`; `freshness` `{checked_at}`; `limits` `{zero_overshoot_guaranteed: false, billing_lag_bound: null, commercial_charge_verified: false}`.
    - SR3 statement: the same keys from `allowance`, plus `observed_population.operation_entry_count`, `evidence.operation_entry_count`, `evidence.operation_reconciliation_count`, `evidence.operation_meter_recovery_count`, `uncertainty.operation_unknown_cost` and the three `uncertainty.operation_unresolved_*_count` keys.
    - A test asserts each statement value equal to the field of the same body that the key names.
13. **AC13 — Admission under competing workers.** (S26-A01; OFR-S02)
    - Two real worker processes run task attempts of two tasks on one metered scope whose ceiling admits one reservation. A barrier holds both after the operation insert and before admission. Exactly one adapter call runs; the other worker gets `cost_allowance_exhausted` and no call. The test asserts the call count and the two outcomes, not the order. SR1 then shows `outstanding_amount` equal to the admitted reservation, `available_amount` `0` and `result_statement.decision` `allowance_exhausted`. SR3 of the refused operation shows `admission.state` `refused` and `task_wait`.
14. **AC14 — S1 screen.** (S26 §UI)
    - New client modules: `spending.mjs` (DOM, events and effects, mounted by `entry.mjs` on `[data-spending]`), `spending-form.mjs` (the pure reducer `reduceSpending` and `offers`), `spending-display.mjs` (the display schema `SPENDING_DISPLAY`, the code maps and one total render function `spendingDisplay`/`spendingDisplayAt`). `src/smi_review/http.py` serves the three modules. The modules take each API code, retry kind and next action from `registry.mjs`.
    - The `overview` view shows the definitions with their state, allowance and result statement, the other stored scopes and the first SR2 page with Load more. The `operation` view shows SR3. The `task` view shows SR4 and a link that opens the `task_lineage` inspector (`?lineage=<task_id>`).
    - The scope form is in the `overview` view: a choice of one definition with `can_configure` true, the definition document as read-only text, and one submit control. It shows only for the spending operator. Without the role it shows `spending.operatorRequired`.
    - Each visible text comes from `catalogs.mjs` keys `spending.*` in EN and KO. The keys are one contiguous block in each locale, before the first `task.` key. No other catalog key changes. `tools/check_client.mjs` passes. Screens build text nodes only.
    - Focus (G40): after a rebuild, focus goes to the control with the same `data-spending-control` value when it still exists. When that control is gone, focus goes to the status element `[data-spending-status]` (`tabindex="-1"`), which shows the receipt or the reason. S1 has no key handler of its own.
15. **AC15 — Display schema and code texts.** (S26 §UI; catalog C5.6)
    - `SPENDING_DISPLAY` declares each leaf of SR1–SR4 and of the SC1 receipt and error, with one kind for each leaf (`code`, `codeOrText`, `id`, `time`, `amount`, `count`, `flag`, `text`, `record`, `list`). One total function renders each leaf: null, the unreadable marker, a wrong type and an unknown code each have a catalog text. No branch shows a raw code of a `code` leaf, a field name or JSON text.
    - A `codeOrText` leaf (`entries[].reason`, `admission.reason`, operation summary `admission_reason`) shows the catalog text of a registered code, and else the stored text as a text node (S26-G16).
    - Code maps with one EN and KO text for each value that a producer writes: `COST_CODES`; `S1_REASONS`; classification; measurement basis; entry kind; admission state; coverage status; bound status; billing state; meter health; enforcement basis; definition state; receipt status; result decision (`not_enforced`, `admission_open`, `allowance_exhausted`, `period_inactive` and each blocked reason); `TRUSTED_OPERATIONS`; actor kind; outcome; the `report_basis` values. Each map equals its owner set; a test reads the sets from the owners.
    - Guard reasons (G17): the map `GUARD_REASONS` holds `semantic_support_changed_before_dispatch`, `ranking_support_changed_before_dispatch`, `answer_support_changed_before_dispatch` and the polling guard codes (`POLLING_CODES` and `RECENT_X_CODES` members that its guard sets). A drift test reads each `dispatch_guard` callable of `src/` with `ast` and collects its string constants and registry attributes; the collected set equals `GUARD_REASONS`. A guard value outside the map shows as stored text.
    - The entry leaves cover each key that a producer writes in each entry kind (synthetic usage, provider usage with token counts, forecast, commitment, unknown, meter failure); a test runs each real producer and compares the key trees.
    - `COST_CODES`, `smi_runtime.codes.STORED_REASONS`, `CONTROVERSY_REASONS` and the maps `discovery.runtimeReason.*` and `monitoring.storedReason.*` do not change (G18).
16. **AC16 — Command state model.** (S26 §Failure; AT §Shared contract "conflicts preserve the human's draft"; catalog C6.13)
    - State facts of `spending-form.mjs`, kept in screen memory only:

      | Fact | Start event | End events |
      |---|---|---|
      | F1 `stored` (definitions with digest and state, `allowed`, read number) | `loaded` with a read number not below F7 | the next applied `loaded` |
      | F2 `selected` `{definition, definition_digest}` | `select` | (e1) `select` of another definition; (e2) `clearSelection`; (e3) `acceptCurrent` replaces its digest |
      | F3 `in_flight` `{request_id, body}` | `submit`; `resend` | (e4) `accepted`, (e5) `unchanged`, (e6) `duplicate`, (e7) `refused`, (e8) `conflict`, (e9) `uncertain`, each for that `request_id` |
      | F4 `uncertain` `{request_id, body}` | `uncertain` | (e10) a result of the `resend` other than `uncertain`; (e11) `discardUncertain` |
      | F5 `conflict` `{reason, current_digest}` | `conflict` (`cost_definition_changed`, `cost_scope_conflict`, `cost_scope_request_conflict`); an applied `loaded` where the digest of the selected definition differs from F2 (no F5 before) | (e12) `select`; (e13) `clearSelection`; (e14) `acceptCurrent`; (e16) an applied `loaded` that changes the stored digest of the selected definition while F5 has the reason `cost_scope_conflict` or `cost_scope_request_conflict`: F5 becomes the changed-read F5 (reason `CHANGED_READ`, the new digest), and F2 stays (S26-GF1) |
      | F6 `receipt` `{status, read_floor}` | `accepted`, `unchanged`, `duplicate` | (e15) the first applied `loaded` with a read number not below `read_floor` |
      | F7 `last_read` | the first `loaded` | never |

    - SC1 outcome to event (S26-G20): a 2xx receipt gives `accepted` (`configured`), `unchanged` or `duplicate`; a 409 with a reason of F5 gives `conflict`; a 400, 403, 404, 413, 415 or a 503 with a reason gives `refused`; a 5xx with reason null, a network failure or a timeout gives `uncertain`. A 403 `csrf_required` shows `spending.form.reloadRequired`; another router error (reason null) shows `spending.form.requestRefused`.
    - Rules:
      - R1 A `loaded` with a read number below F7 changes nothing.
      - R2 An applied `loaded` sets F1 and keeps F2. A selected definition that the read does not hold shows `spending.form.definitionGone` and offers no `submit`.
      - R3 While F3 or F4 is set, no command starts, except `resend` from F4.
      - R4 `resend` sends the retained `request_id` and body unchanged. A resend is never automatic.
      - R5 `refused` and `conflict` keep F2 and show the reason text. The next `submit` has a new `request_id`.
      - R6 Each `accepted`, `unchanged` or `duplicate` starts exactly one SR1 read and sets `read_floor` to its read number. `refused`, `conflict` and `uncertain` start no read.
      - R7 `localeChanged`, `readFailed`, `focus` and `timer` change no F2 to F6 fact.
      - R8 A result for a `request_id` that is not in F3 changes nothing.
      - R9 Each reachable state offers at least one control, except rows C1, C3, C4 and C9 of the control table. C1 ends with the result of the request. C3, C4 and C9 show their named text.
      - R10 `acceptCurrent` sets the F2 digest to the digest of the newest applied read and sends nothing.
    - Controls (`offers(state)`, one pure function; the screen and the checker read it; the first matching row applies):

      | Row | State | Offered |
      |---|---|---|
      | C1 | F3 set | none |
      | C2 | F4 set (F5 set or not) | `resend`, `discardUncertain`; a changed digest shows as text (S26-G38) |
      | C3 | no F1 (before the first `loaded`, or `readFailed` with no F1) | none; the screen shows `spending.loading` or `spending.readFailed` |
      | C4 | F1 `allowed` false (not the spending operator) | none; the screen shows `spending.operatorRequired` |
      | C5 | F5 set with `cost_definition_changed` or a changed read digest (also after e16 replaced an F5 of row C6, S26-GF1); the screen shows the "digest changed" notice | `select`, `clearSelection`, `acceptCurrent` |
      | C6 | F5 set with another reason (`cost_scope_conflict`, `cost_scope_request_conflict`), until e16 | `select`, `clearSelection` |
      | C7 | F2 set, the definition `can_configure` | `select`, `clearSelection`, `submit` |
      | C8 | F2 set, the definition not in F1 or not `can_configure` | `select`, `clearSelection` |
      | C9 | no definition of F1 has `can_configure` | none; the screen shows `spending.form.nothingToConfigure` |
      | C10 | otherwise | `select` |

    - An event that the state does not offer changes nothing and has no effect.
17. **AC17 — Model checker.** (S26 §UI; catalog C6.13; IMPLEM-011, IMPLEM-017)
    - `tests/client/spending-form-check.mjs` explores each order of events up to the profile depth against a model world with two definitions (`alpha`, `beta`), a trusted file with three versions (two changes, so that a read can change the digest after a `cost_scope_conflict`), a second tab that configures a definition, a lost response, a late result, an older read after a newer read and a language change.
    - Event alphabet (fixed, 21 labels): `loaded(newer)`, `loaded(older)`, `readFailed`, `select(alpha)`, `select(beta)`, `clearSelection`, `acceptCurrent`, `submit`, `resend`, `discardUncertain`, `accepted`, `unchanged`, `duplicate`, `refused`, `conflict(cost_definition_changed)`, `conflict(cost_scope_conflict)`, `uncertain`, `lateResult`, `fileChanged`, `otherTabConfigures`, `localeChanged`. `focus` and `timer` map to `loaded` reads of the world.
    - The model computes each expected fact from the events and the rule text of AC16, not from the reducer state. An exemption cites a rule ID of AC16.
    - The checker asserts R1–R10 and S26-GF1 (e16) with a positive oracle each, a no-stuck oracle (R9 with its exempt rows), a never-returns oracle (R8), the F1–F7 start and end events, and the control row in each reached state. Each event of the alphabet occurs in at least one path.
    - `tests/client/spending-form.test.mjs` runs the default profile and 25 mutations: one for each of R1–R10 (M01–M10) and one for each fact end e1–e15 (M11–M25). `tests/client/spending-form-gf1.test.mjs` adds the mutation M26 for e16 (S26-GF1) and asserts that a transition of the default profile exercises the S26-GF1 oracle. Each mutation fails the checker.
    - Default profile: depth 8, at most 2,000,000 states. `exhausted` is true when each state below depth 8 had each event of the alphabet applied. Deep profile: depth 12. The checker returns `{states, transitions, depth, exhausted, seconds, rules}` (`rules`: the oracle rules that a transition exercised); the test asserts `states`, `depth` and `exhausted`. `seconds` is recorded in `implementor/S26-report.md` for both profiles and is not asserted.
18. **AC18 — Freshness.** (S26 §UI; S26-A05; S26-Q3)
    - Each S1 read goes through the S04 freshness utility with one key for each open read: `spending` (SR1), `spending-operations:` followed by the JSON text of `[scope, cursor]` (one SR2 page; `scope` and `cursor` are null for all scopes and the first page), `spending-operation:<operation_id>` (SR3), `spending-task:<task_id>` (SR4). Two different `(scope, cursor)` pairs give two different keys (G31). The reducer `read` effect of R6 is the only read outside a key.
    - SR2 pages (S26-G30): when a revalidation of the first page gives another `next_cursor`, the client drops the later pages and loads them again in order, up to the count of pages that were open.
    - A revalidation that returns a changed body renders the new state with no page load. An older response never replaces a newer one. A withhold clears the view content as a whole.
    - Probe: the client test counts each `fetch` by key over a fake clock. Over N timer intervals with one open view, each key has N reads, plus one for each focus event and each R6 read; no other `fetch` happens.
    - The source-dependent view of S1 is the `task_lineage` inspector that the `task` view opens. When support is revoked while it is open, the next successful revalidation of TR4 removes the support values (the S13 behaviour in the S1 shell).
19. **AC19 — Agent tool read.** (S26 §UI; S26-Q4)
    - `smi_review/tools` adds the read tool `cost.allowance` with the closed schema `{scope_id}` (no `request_id`, as the other read tools `task.status` and `knowledge.read`) (G44). It calls `UsageAccounting.allowance_view` and returns the allowance view of AC6 with the marker for an unreadable value; a marker is a success result. A `scope_id` that is not 1–200 code points gives `invalid_tool_arguments`; an unknown scope, or a scope of another workspace, gives `not_found` with reason `cost_scope_not_found`. `AgentTools` takes the cost owner as an optional keyword argument; without it the tool gives `unavailable`.
    - No tool name reaches `reconcile_usage`, `recover_meter` or any writer of AC9. The names `cost.reconcile` and `cost.recover_meter` give `tool_not_found`.
20. **AC20 — Legacy retirement and parity.** (S26 §UI; catalog C6.11)
    - Before the removal, the script `tests/fixtures/s26/make_legacy.py` renders `cost_views.index`, `cost_views.detail` and `cost_views.task_operations` from real owner rows to `tests/fixtures/s26/legacy-<page>-<state>.html` for these states: index (two operations; empty); detail (synthetic measured with control; provider reported; forecast only; meter failure unresolved; reconciled and recovered; with task and attempt); task (two operations; truncated at 101; no operation; unknown task status). `tests/fixtures/s26/MANIFEST.sha256` holds the SHA-256 of each fixture; a test checks each hash. The script and the fixtures are committed before the commit that removes `cost_views.py`.
    - One parity test for each of the three retired views reads its fixtures, finds each item of the parity map, and asserts the S1 place with a real S1 body and the real client module.
    - After the parity tests pass, `cost_views.py` is removed and the three addresses serve the shell.
21. **AC21 — Fixtures and stubs.** (catalog C8.1, C8.6; IMPLEM-022)
    - `tests/client/spending-values.mjs` holds one recorded real response of each S1 read and of SC1 (each status and each reason). A Python test makes the same responses from real PostgreSQL rows and compares the key sets, the list shapes (empty or not) and the JSON type of each value with the recording. Values that change by run (UUIDs, times, correlation IDs, digests) are compared by type only.
    - The rows come from the real producers: `SyntheticOperationAdapter`, `ProviderOperationAdapter`, `record_forecast`, `record_commitment`, `record_uncertainty`, the service-bound violation of the synthetic adapter, `reconcile_usage` and `recover_meter`. No test makes a provider or network request.
22. **AC22 — Documents.** (S26 §Data, §UI; catalog C4)
    - `docs/costs.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md` (ERD, dictionary and 98 installed tables), `docs/user-guide.md`, `docs/development.md`, `docs/evaluation.md` and the instruction files of Interfaces touched state the installed S26 behaviour. New ADR `docs/adr/0026-operator-scope-selection-and-tolerant-spending-reads.md` states the claim table, the absence of a row limit, the tolerant fetch rule and the TR4 limit.
    - The sentences of E42–E52 and E152 get the new text that the row names.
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
| E12 | C2.8 | 51 stored scopes that no definition names, the wanted one 51st by `scope_id` in code point order | SR1 `other_scopes` 50, `other_scope_count` 51, truncated true; SR2 `scope=<51st>` reaches it | AC2, AC3 |
| E13 | C2.8 | One task with 101 operations, the oldest has `meter_failure` | SR4 100 operations, `truncated` true; the oldest operation's scope allowance in `allowances` shows `cost_coverage_unavailable` | AC5 |
| E14 | C2.8 | One operation with 201 entries | SR3 `entries` 200, `entry_count` 201, `entries_truncated` true; totals count all 201 | AC4 |
| E15 | C2.10 | SR3 worst page: 201 entries each with a 200-code-point provenance of U+0001, 50 reconciliations and 50 recoveries each with 201 IDs of 200 code points, 201 unresolved IDs of each kind | HTTP 200; reply at most 1,048,576 bytes; each cut list has its count and flag | AC4 |
| E16 | C2.10 | SR1 worst page: 50 definitions and 50 other scopes, each text field 200 code points of U+0001 | HTTP 200; reply at most 1,048,576 bytes | AC2 |
| E17 | C2.11 | Follow `next_cursor` of SR2 from the first page with `limit=1` over 30 operations | 30 distinct IDs; the last page `next_cursor` null | AC3 |
| E18 | C2.11 | SR2 `cursor` `abc`; a well-formed cursor whose time differs from the stored `created_at` of its ID by 1 µs; a cursor of 5,000 characters; an empty `cursor`; a cursor of an operation of another scope with `scope=alpha` | each 400 `invalid_spending_cursor`; no page | AC3 |
| E19 | C2.9 | SC1 for a definition while `set-cost-ceiling` later sets a ceiling on that scope | SC1 `configured`; the ceiling is set only by the CLI; SR1 shows it after the next read | AC7, AC8 |
| E20 | C2.9 | Stored scope with a route binding (`bind-cost-route`); SR1 | allowance view and SR3 `limits` unchanged from the strict read | AC2, AC6 |
| E21 | C2.5 | Trusted file with no `[cost_scopes]` table | SR1 `definitions` `[]`, `definition_count` 0; no `configure_scope` action; control row C9 | AC2, AC16 |
| E22 | C3.1 | SC1 body nested 33 levels deep, then 10,000 levels; control: 32 levels with `definition` an object | 33 and 10,000: 400 `invalid_request`, reason null (router depth 32); control: 400 `invalid_spending_payload`; no row; no 503 | AC7 |
| E23 | C3.3 | SC1 `definition_digest` as a JSON string of 5,000 digits | 400 `invalid_spending_payload` | AC7 |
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
| E34 | C3.7 | `cost_reconciliations.body.settle_admission` `"true"`; `body.outcome` `[]` and `"other"` | each the unreadable marker; `billing_state` unreadable | AC6 |
| E35 | C3.7 | `cost_meter_recoveries.body.failure_ids` `{}` and a list of 202 IDs | `meter_health` and `blocked_reason` the unreadable marker, never `recovered` | AC6 |
| E36 | C3.7 | `cost_scopes.configuration.classification` `[]`; `.currency` `{}`; `.unit_rate` `"1e400"`; `.period_start` out of range | SR1 `state` the unreadable marker for that definition, `can_configure` false; the allowance fields that read it unreadable; HTTP 200 | AC2, AC6 |
| E37 | C3.7 | `cost_scopes.configuration` nesting depth 10,000 in an unknown key; control depth 5,000 | HTTP 200 for both; the read decodes no unknown key; `state` `differs` | AC2, AC6 |
| E38 | C3.7 | `cost_admissions.reason` `"<b>x</b>"`, `"future_code"`; then a string of 201 code points; then `""` | first two: SR3 `admission.reason` the stored text; the client shows it as a text node with no markup; 201 code points and `""`: the unreadable marker | AC6, AC15 |
| E39 | C3.7 | `cost_entries.body.reason` `{}`; `body.provenance` of 201 code points | each the unreadable marker | AC6 |
| E40 | C3.11 | SR2 cursor whose time is `9224318016000000000` (1 above the last allowed value); 4,300 digits; `+5`; `05`; `inf` | each 400 `invalid_spending_cursor` | AC3 |
| E41 | C3.2 | `configure-cost-scope --sec MODEL` | unchanged from the base: applies `MODEL` | AC7 |
| E42 | C4.1 | docs/costs.md §Reads and local detail, line "No browser form can configure a rate..." | new text: the S1 screen, SC1 selects one named definition with a request ID; rates, usage, reconciliation and recovery stay trusted Python operations | AC22 |
| E43 | C4.4 | `git grep` "There is no browser control form" (docs/costs.md:173) and "These pages have no browser forms" (docs/local-review.md:363) | each sentence names the S1 scope selection as the one browser form and keeps "no rate, ceiling or measurement form" | AC22 |
| E44 | C4.4 | docs/local-review.md:270, :957, :969, :979 (`/tasks/{id}/costs` "stays a legacy HTML page") | each states that the address serves the S1 shell | AC22 |
| E45 | C4.6 | `git grep` "97 installed tables", "all 97" in docs and planning files; the docs check of `tools/check.py` (`tests/test_repository_checks.py`) | docs/data-model.md:27 says 98; `cost_scope_requests` is in the ERD and the dictionary; each other hit names its bound or shows 98 | AC22 |
| E46 | C4.2 | `configuration/AGENTS.md` "69 codes" | unchanged (69); S1 reasons are a separate set | AC22 |
| E47 | C4.1 | `src/smi_review/AGENTS.md` line 15 (cost pages) and the S13 line "`GET /tasks/{id}/costs` stays HTML" | new text for S1; the S13 line names the S1 shell | AC22 |
| E48 | C4.1 | `src/smi_costs/AGENTS.md` | names `ledger.py`, the strict and tolerant decoders, the tolerant fetch rule, the sentinel `UNREADABLE`, `configure_scope_request`, `scope_request` and `cost_scope_requests` | AC22 |
| E49 | C4.5 | docs/client-review-checklist.md S1 steps, not run | each expected outcome proved with the real client module (which view holds the field, whether the control is disabled) | AC22 |
| E50 | C4.8 | docs/costs.md "Calculate allowance over all operations" and "newest-100" sentences | each still true; the S1 page cap 100 and the SR4 cap 100 named with their counts | AC22 |
| E51 | C4.4 | implementation-roadmap/traceability.md rows FR-P05, FR-S01–S03, OFR-S01–S04 | one S26 planning-snapshot note above the table; rows unchanged | AC22 |
| E52 | C4.6 | `tests/test_s20_enablement.py:89` pinned sentence of docs/costs.md | sentence unchanged | AC22 |
| E53 | C5.1 | New S1 code `cost_scope_request_conflict` | in `S1_REASONS` and the client map `spending.reason.*` in EN and KO; not in `COST_CODES` (see E128) | AC7, AC15 |
| E54 | C5.1 | Each code of `S1_REASONS` | one `spending.reason.*` key in EN and KO; HTTP status, code and retry kind of the S1 reason table | AC15 |
| E55 | C5.2 | SC1 error with reason `future_code` (stub); SR3 admission reason JSON `5` | client shows `spending.reason.unknown`; `spending.value.unreadable`; no code text | AC15 |
| E56 | C5.4 | Each code of `COST_CODES` stored as `cost_admissions.reason` and `cost_entries.body.reason` by SQL | SR3 returns the code; the client shows its `spending.code.*` text in EN and KO | AC6, AC15 |
| E57 | C5.5 | Undamaged ledger with every entry kind, a reconciliation and a recovery | `allowance_view` equals `allowance` in each shared key; `operation_view` equals `read` in each shared key | AC6 |
| E58 | C5.5 | `can_configure` and SC1 authority for operator on/off × state `not_configured`/`configured`/`differs`/unreadable | `can_configure` true only for on × `not_configured`; SC1 refuses off with `spending_operator_required`; SC1 on × `configured` gives `unchanged`; on × `differs` gives 409 `cost_scope_conflict` | AC2, AC7 |
| E59 | C5.6 | Render every code of every code leaf, nested ones included, in EN and KO from the real producer key sets | each shows its catalog text; no code token in element text; no catalog text equals its code; visited leaves equal schema leaves. The check "no code token in element text" applies to the codes of the overview and not to the command names of `TRUSTED_OPERATIONS`: the text of a trusted operation may contain its operator CLI command name (for example `configure-cost-scope (operator CLI)`), differs from the code and is shown (S26-GF4) | AC15 |
| E60 | C5.1 | Each code of `GUARD_REASONS`, stored as admission reason | SR3 returns it; the client shows its text | AC15 |
| E61 | C6.1 | `configure-cost-scope --section MODEL` twice, then with a changed `MODEL` | unchanged from the base: `configured`, `configured`, `cost_scope_conflict` exit 1 | AC7 |
| E62 | C6.1 | `UsageAccounting.allowance`, `read`, `list`, `task_operations`, `scope` on producer rows | results equal the results at the base (recorded) | AC6 |
| E63 | C6.1 | `readiness` allowance diagnostics | unchanged | AC6 |
| E64 | C6.2 | SR1–SR4 on a database with no cost row | HTTP 200 (SR4 for an existing task); no row written; no scope, operation or claim created | AC2–AC5 |
| E65 | C6.3 | SC1 refused at each step (1)–(5) and at the owner conflict | `cost_scope_requests` and `cost_scopes` byte-identical | AC7 |
| E66 | C6.4 | Owner `configure_scope_request` with a database error after the claim insert | transaction rolled back; no claim; 503 `unavailable`, retry `unknown-external-response`; an exact resend then gives `configured` | AC7 |
| E67 | C6.9 | SC1 request A `configured`; same `request_id` with another `definition` | 409 `cost_scope_request_conflict`; no row | AC7 |
| E68 | C6.9 | Same `request_id` with another `definition_digest` | 409 `cost_scope_request_conflict` | AC7 |
| E69 | C6.9 | Same `request_id` and body after the trusted file removes the definition | `duplicate` with the saved `scope_id` | AC7 |
| E70 | C6.9 | Same `request_id` and body after the trusted file changes the definition | `duplicate` | AC7 |
| E71 | C6.9 | Same `request_id` and body while the stored scope document is damaged (claim intact) | `duplicate` | AC7 |
| E72 | C6.9 | Same `request_id` with a changed body while the server actor is not the spending operator | 503 `spending_operator_required` (step 1 wins) | AC7 |
| E73 | C6.9 | Same `request_id` used before by MC1 of S20 | SC1 runs normally (the owner request ID prefix `s1:configure-scope:` is separate) | AC7 |
| E74 | C6.9 | Same `request_id` replayed by another human actor (server restarted with another `local.actor_id`) | 409 `cost_scope_request_conflict` | AC7 |
| E75 | C6.9 | SC1 with an empty CSRF header and a forged `unit_rate` key | 403 `csrf_required` (router check wins); no row | AC7, AC9 |
| E76 | C6.9 | `definition_digest` of the old file after a restart with a changed definition | 409 `cost_definition_changed`, `current_digest` the new digest; no claim | AC7 |
| E77 | C6.10 | Two concurrent SC1 calls, one `request_id`, equal bodies, barrier after the claim insert | one `configured`, one `duplicate`; one claim row; one scope row | AC7 |
| E78 | C6.10 | Two concurrent SC1 calls, one `request_id`, different definitions | one success, one 409 `cost_scope_request_conflict` | AC7 |
| E79 | C6.10 | Two concurrent SC1 calls, two `request_id`s, one new definition | one `configured`, one `unchanged`; one scope row; two claims | AC7 |
| E80 | C6.10 | SC1 concurrent with `configure-cost-scope` for the same definition | one scope row; SC1 status `configured` or `unchanged`; the CLI prints `{"status": "configured"}` and exits 0 | AC7 |
| E81 | C6.11 | Each parity item P01–P60 | the S1 place or the decision of the parity map | AC20 |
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
| E93 | C6.13 | Key rule focus places | none: S1 has no key handler; focus rule of AC14 (see E150) | AC14 |
| E94 | C6.5 | Legacy `cost_scopes` row from `configure-cost-scope` before S26, no claim; SC1 for it | `unchanged`; SR1 `state` `configured` | AC7 |
| E95 | C8.1 | Recorded SR1–SR4 and SC1 responses | the Python test rebuilds each from real rows with equal key sets, list shapes and JSON types | AC21 |
| E96 | C8.2 | Expected amounts in E28–E31, E124 and AC13 | literals (`0.125`, `0.375`, `0`, `10000000000000000000000000000000000000`), not a value read by the owner query | AC13, AC21 |
| E97 | C8.3 | Each assertion over all definitions, entries or codes | also asserts the set is not empty | AC15, AC21 |
| E98 | C8.6 | Each stub key of `spending-values.mjs` | names the owner line that writes it; the real producer row gives a non-null value of the same type | AC21 |
| E99 | — (S26-A01) | Two real worker processes, ceiling `0.125`, reservation `0.125` each | one adapter call; the other `cost_allowance_exhausted`; SR1 `outstanding_amount` `0.125`, `available_amount` `0`, `decision` `allowance_exhausted` | AC13 |
| E100 | — (S26-A02) | Synthetic service-bound violation; `reconcile_usage` of the exact final units; SR1, SR3; then `recover_meter` | before recovery `meter_health` `failed` and `blocked_reason` `cost_coverage_unavailable`; after it `recovered` and the block ends | AC10 |
| E101 | — (S26-A03) | Equal reconciliation twice; then a conflicting one; then an overlapping one | `recorded`, `duplicate`, refused, refused; SR3 one reconciliation; no task, attempt or adapter call added | AC10 |
| E102 | — (S26-A04) | Scopes: synthetic USD, provider-reported USD, forecast-only KRW, a scope with an unknown entry | SR1 four allowance views, each with its currency and period; no field with a sum across scopes; forecast-only shows `spending.forecastOnly.unenforced` | AC11 |
| E103 | — (S26-A04) | Actual above the ceiling after a late usage | `over_ceiling_amount` above 0 with `spending.allowance.overCeiling`; `actual_amount` not cut | AC11 |
| E104 | — (S26-A04) | Payload with `provenance`, `measured_at`, `measurement_basis`; then a payload with `actor_id` | first: 400 `invalid_spending_payload`; second: 400 `invalid_request`, reason null; no row | AC9 |
| E105 | — (S26-A04) | SR2 `scope=<scope_id of workspace other>`; SR3 of an operation of workspace `other`; SR4 of a task of workspace `other` | 404 `cost_scope_not_found`; 404 `cost_operation_not_found`; 404 `cost_task_attribution_not_found` | AC3, AC4, AC5 |
| E106 | — (S26-A05) | `tools/check_client.mjs` with the S1 keys; a key missing in KO | passes; with the missing key it fails | AC14 |
| E107 | — (AC19) | `cost.allowance` for a stored scope; `cost.reconcile`; `cost.recover_meter` | the allowance view; `tool_not_found`; `tool_not_found` | AC19 |
| E108 | — (AC4) | Operation refused with `cost_allowance_exhausted` and a task | SR3 `task_wait` `{task_id}`; client link `/tasks/<task_id>` | AC4 |
| E109 | — (AC1) | `/costs/not-a-uuid`; `/costs/<UPPERCASE UUID>` of a stored operation; `/tasks/<unknown uuid>/costs` | shell 200 each; first: `spending.notFound` with no read; second: `data-operation-id` canonical, SR3 200, the detail shows; third: SR4 404 `cost_task_attribution_not_found`, `spending.task.notFound` | AC1, AC5 |
| E110 | — (AC9) | `POST /costs`, `POST /costs/<id>`, `POST /tasks/<id>/costs` | unknown route; no row | AC9 |
| E111 | C6.1 (G1) | `ReviewApp(db, spending_operator=True)` with no `cost_scopes`; then `compose` of a file with `[cost_scopes.MODEL]` | first: SR1 `definitions` `[]`, SC1 `MODEL` 404 `cost_definition_not_found`; second: SR1 lists `MODEL` | AC2, AC7 |
| E112 | C6.1 (G2) | `PilotConfig.from_document({'version': 1}).digest`, and a full example file, before and after S26; then the same files with `spending_operator = true` | without the key or with `false`: digest equal to the base digest (recorded literal); with `true`: another digest | AC8 |
| E113 | C2.9 (G3) | (`spending_operator`, `monitoring_operator`) = (true, false), then (false, true); SC1 and MC1 each time; flag `--no-spending-operator` over a file value `true`; no flag over a file value `true` | (true, false): SC1 runs, MC1 refused as at the base; (false, true): SC1 503 `spending_operator_required`, MC1 runs; the passed flag wins; with no flag the file value applies | AC8 |
| E114 | C6.9, C3.7 (G4) | Claim row with `request_digest` `zz`; with `outcome` `x`; with `recorded_at` `infinity`; with `definition` of 5,000 characters; exact replay of its request ID each time | 409 `cost_scope_request_conflict`; no write; the claim row unchanged; `scope_request` gives `UNREADABLE` | AC7 |
| E115 | C3.7 (G5) | New request ID; definition `MODEL`; stored `cost_scopes.configuration` for its scope is a JSON integer of 5,000 digits, nesting depth 10,000, or `[]` | 409 `cost_scope_conflict`, retry `operator-reconciliation`; no claim, no scope row; no 503 | AC7 |
| E116 | C3.7 (G6) | `cost_entries.body.amount` as a JSON integer of 5,000 digits, `10**400`, `-10**400`; nesting depth 10,000 (control 5,000) in `body.amount` and in an unknown key of `cost_entries.body`, `cost_reconciliations.body`, `cost_meter_recoveries.body` | SR1, SR2, SR3 HTTP 200; only that field (or, for an unknown key, nothing) is the marker; the other fields read | AC6 |
| E117 | C3.7 (G7) | SQL: `cost_ceilings.amount` `'NaN'`, `'Infinity'`, `10**1000`; `cost_admissions.max_units` and `reserved_amount` `'NaN'` | SR1 `ceiling_amount`, `available_amount`, `over_ceiling_amount`, `blocked_reason`, `decision` and SR3 `admission`, `limits.known_charge_bound` the marker; HTTP 200; the strict `allowance` raises before any adapter call | AC6, AC12 |
| E118 | C3.7, C2.11 (G8) | SQL: `cost_operations.created_at` `'infinity'`; `cost_entries.recorded_at`, `cost_reconciliations.recorded_at`, `cost_ceilings.updated_at`, `cost_scopes.created_at` `'-infinity'`; SR2 page that holds the row, then its `next_cursor` | HTTP 200; that time is the marker; the `infinity` row is first in the order; `next_cursor` has `t` `infinity` and reads the next page; no 503 | AC3, AC6 |
| E119 | C3.7 (G9) | `cost_entries.body`, `cost_reconciliations.body`, `cost_meter_recoveries.body` set to `[]`, `"x"`, JSON `null`, `{}`; `cost_scopes.configuration` set to `[]` and `null` | each field of that entry, reconciliation or recovery is the marker; the totals and statuses that read it are the marker; scope `state` the marker; HTTP 200 | AC2, AC6 |
| E120 | C3.7 (G10) | `body.token_usage.input_tokens` 5,000 digits, `-1`, `true`; `body.recorder` `{"actor_id": [], "kind": {}}`; `body.report_basis` `"x"`; `body.commercial_invoice_verified` `"yes"`; `body.synthetic` `"true"`; `evidence_id` of 201 code points; `outcome` `"other"`; control: `input_tokens` `1234567890123456789012` | each damaged value the marker; HTTP 200; control shows `1234567890123456789012` as text | AC6, AC15 |
| E121 | C3.7, C5.5 (G11) | `reason` and `provenance` `"   "`; scope `currency` `usd`, `US`, `USDX`; entry `currency` `EUR` in a `USD` scope; `method` of 201 code points | each the marker; the `EUR` entry is the marker and the `USD` totals that read it are the marker; no pooled total | AC6, AC11 |
| E122 | C3.7 (G12) | `forecast_only` scope with `unit`, `rate_version`, `unit_rate` null; `metered` scope with `unit_rate` null; forecast `admission.reserved_amount` null | forecast nulls show `spending.value.unknown`; metered `unit_rate` null the marker; reserved null `spending.value.unknown` | AC6 |
| E123 | C3.7, C1.4 (G13) | `amount` `"1_000"`, `" 5 "`, `"５"`, `"٣"`, `"+5"`, `".5"`, `"5."`, `"0.50"`, `"-0"`, `"0.1000000000000000000000000"`; control `"0.5"`, `"0"`, `"10"` | each damaged spelling the marker; each control shown exactly | AC6 |
| E124 | C3.7, C8.2 (G14) | Ten `record_usage` calls, each `units` `1000000000000000000` and rate `1000000000000000000` | SR1 and SR3 `actual_amount` `10000000000000000000000000000000000000`, HTTP 200, not the marker | AC6 |
| E125 | C3.7 (G15) | A task with one operation whose `cost_entries.body.amount` is `"1e400"`; S1 task view: SR4, then the `task_lineage` inspector | SR4 HTTP 200 with the marker; the task view renders; the inspector shows its error text (TR4 strict) | AC6, AC18 |
| E126 | C5.6 (G16) | `record_uncertainty(..., reason='counter_unavailable')`; `reason='<b>x</b>'`; adapter failure entry `reason` `synthetic_service_bound_violated` | first two shown as stored text in a text node; the third shows its `spending.code.*` text | AC6, AC15 |
| E127 | C5.4, C8.6 (G17) | Admission reason `ranking_support_changed_before_dispatch`, `answer_support_changed_before_dispatch`, `semantic_support_changed_before_dispatch`; a new guard literal added to a test copy of a store | first three show their catalog text; the drift test fails on the copy with the new literal | AC15 |
| E128 | C5.1 (G18) | `COST_CODES`, `STORED_REASONS`, `CONTROVERSY_REASONS`, `discovery.runtimeReason.*`, `monitoring.storedReason.*` after S26 | each equal to the base | AC15 |
| E129 | C6.1, C5.1 (G19) | Each of the 11 S1 reasons and an owner `psycopg.Error` | the status, `code`, `retry_kind` and `next_action` of the S1 reason table; the error: 503 `unavailable`, `unknown-external-response`, reason null | AC7 |
| E130 | C6.9, C6.13 (G20) | SC1 with Origin missing or `http://evil`; `Content-Type: text/plain`; body of 1,048,577 bytes; a CSRF token from before a restart; `Sec-Fetch-Site: cross-site`; then a 502 and a timeout | no row; `error.reason` null; client event `refused` for each router error (F2 kept, next `submit` has a new `request_id`; `spending.form.reloadRequired` for the stale token); `uncertain` for the 502 and the timeout | AC16 |
| E131 | C6.4 (G21) | Server on a database without `cost_scope_requests`; SC1 with a new request ID; then SR1–SR4 | SC1 503 `unavailable`, `unknown-external-response`; no row anywhere; SR1–SR4 HTTP 200 | AC7 |
| E132 | C6.10, C2.9 (G22) | Trusted file `A` and `B` both with `scope_id` `x` and different documents; two concurrent SC1 calls, two request IDs, one for each | one `configured`, one 409 `cost_scope_conflict`; the second claim rolls back; SR1 shows `A` `configured` and `B` `differs` | AC2, AC7 |
| E133 | C6.10, C6.1 (G23) | 20 pairs of SR1 and SR4 over scopes `alpha` and `beta` in opposite order; SR1 and SR3 while `reconcile_usage(settle_admission=True)` commits; SR2 `limit=100` over 100 scopes during admission | no deadlock, no 503; each body counts the reservation or its final usage, never both and never neither | AC6 |
| E134 | C3.12, C1.4, C3.3 (G24) | SR2 `scope=%00`, `cursor=%00`, `limit=%00`; `limit=٣`, `1_0`, `%205`, `５`, `0x10` | `scope`: 400 `invalid_spending_scope`; `cursor`: 400 `invalid_spending_cursor`; each `limit`: 400 `invalid_request`, reason null; no owner call | AC3 |
| E135 | C3.10, C3.6 (G25) | SR2 with `scope` of 9,000 characters; with `cursor` of 9,000 characters; control `scope` of 201 code points | first two: 400 `invalid_request` with no `reason` key; control: 400 `invalid_spending_scope` | AC3 |
| E136 | C3.3, C3.5 (G26) | `definition_digest` as a JSON integer of 5,000 digits; uppercase hex; 63 and 65 characters; with a trailing newline; full-width digits; `definition` as a JSON integer of 5,000 digits | JSON integers of 5,000 digits: 400 `invalid_request`, reason null (router parse); the string forms: 400 `invalid_spending_payload` | AC7 |
| E137 | C1.3, C1.4, C1.5, C1.7 (G27) | Stored scope `Café` (NFC), `straße`, `MODEL`; SR2 `scope=Café` in NFD, `scope=ＭＯＤＥＬ`, `scope=STRASSE`, `scope=%20%20`, `scope=🙂`, `scope=!!!` | each 404 `cost_scope_not_found` | AC3 |
| E138 | C1.6, C2.8 (G28) | Stored scopes named by no definition: `Z`, `a`, `_x`, `é`, `비` and 46 more | `other_scopes` in code point order (`Z`, `_x`, `a`, `é`, `비`, ...) on a database with `en_US` collation and with `C` collation; the 51st is the same on both | AC2 |
| E139 | C2.10 (G29) | SR2 `limit` 1, 25, 100 with every text of 200 code points of U+0001; SR4 with 100 operations in 100 scopes, each with an allowance view and `result_statement` | HTTP 200, at most 1,048,576 bytes, each cut list with count and flag, through the real route | AC3, AC5 |
| E140 | C6.12, C2.11 (G30) | Page 1 (25 rows) and page 2 loaded; a worker adds 1 operation; the timer revalidates page 1 | page 1 has a new `next_cursor`; the client drops page 2 and reads it again from the new cursor; old row 25 shows once | AC18 |
| E141 | C6.12 (G31) | Stored scopes `*`, `a:b`, `a`; cursors `first` and `b:c` | keys for (`*`, null), (null, null), (`a:b`, `c`) and (`a`, `b:c`) are four different keys; an older response of one never replaces another | AC18 |
| E142 | C6.7, C5.5 (G32) | Allowance view and SR3 of a scope with 3 operations, one unresolved commitment and one recovery | each `result_statement` value equals the field that its key names (`unknown_cost` true; `checked_at` equal; scope counts 3; operation counts of that operation) | AC12 |
| E143 | C5.5 (G33) | (a) `available_amount` `0` after E99; (b) `period_end` in the past; `period_start` in the future; (c) `unit_rate` `0` and ceiling `0`; (d) paused scope with period in the past | (a) `allowance_exhausted`; (b) `period_inactive` each; (c) `admission_open`; (d) `cost_scope_paused`; each with EN and KO text | AC12, AC15 |
| E144 | C8.2, C2.4 (G34) | `unit_rate` `0`; `record_usage(units='0')`; `reconcile_usage` of a confirmed uncharged failure; the same kind of operation with no usage entry | measured: SR3 `actuals.amount` `"0"`, `coverage.status` `synthetic_measured`, SR2 `actual_amount` `"0"`; no entry: null, `unmeasured`, `spending.value.unknown` | AC11 |
| E145 | C6.1 (G35) | Definition `MODEL` currency `KRW`; stored scope for its `scope_id` is `USD` | `state` `differs`; row `currency` `KRW` under `spending.side.trustedFile`; `allowance.currency` `USD` with the stored period under `spending.side.stored`; no amount shown with `KRW` | AC2 |
| E146 | C6.11 (G36) | Operation with provider `p`, service `s`, `known_charge_bound` `0.125`, enforcement `bounded_synthetic_service_contract_only`; SR2 and SR4 | each summary has `provider` `p`, `service` `s`, `known_charge_bound` `0.125`, `enforcement_basis`; the row link text is the service | AC3, AC5, AC20 |
| E147 | C6.11, C6.3 (G37) | `/costs/{ID}` with the ID in upper case, braced, 32 hex digits, `urn:uuid:`; unknown `/costs/<uuid>`; foreign `/costs/<uuid>`; `/costs/`; `/costs?x=1`; `/costs/<id>/`; `/tasks/<id>/costs/`; `HEAD /costs` | four spellings: shell 200, canonical `data-operation-id`, SR3 200; unknown and foreign: shell 200, SR3 404, `spending.notFound`; the other variants: the base status | AC1 |
| E148 | C6.13 (G38) | F4 set; a `loaded` read applies where the digest of the selected definition differs | row C2: `resend`, `discardUncertain` only; `spending.form.digestChanged` text | AC16 |
| E149 | C6.13 (G39) | Non-operator; trusted file with no definition; before the first `loaded`; after `readFailed` with no F1 | rows C4, C9, C3, C3: no control and the named text; R9 exempt | AC16 |
| E150 | C6.12 (G40) | Focus on `select`; a revalidation rebuilds the form; then focus on `submit` and `accepted` removes `submit` | first: focus on the rebuilt `select`; second: focus on `[data-spending-status]` with the receipt text | AC14 |
| E151 | C3.9 (G41) | `spending_reads.py` with `record_usage` in a comment and a docstring; `rec = costs.record_usage`; `getattr(costs, 'reconcile_usage')`; `costs.configure_scope(...)`; control: no forbidden name | comment and docstring: pass; alias, `getattr` and `configure_scope`: fail; control: pass | AC9 |
| E152 | C4.4, C4.8, C4.6 (G42) | `docs/user-guide.md:1147`; `docs/costs.md:88`, `:184`, `:226`; `docs/local-review.md:361`, `:812`; route count "5 new routes"; `S1_REASONS` count 11 | `:1147` names the S1 screen and the one scope selection form; `:88` stays (SR4 reopens the task) and names the S1 shell; `:184` and `:226` say "every synthetic detail" and name the provider-reported basis text; `:361` names the S1 operation and task views; `:812` adds `cost.allowance`; counts 5 and 11 | AC22 |
| E153 | C4.6, C8.5 (G43) | S21 E105 and S22 rows that state 97 installed tables; S26 states 98; merge in any order | each docs test reads the count from the SQL files; the ticket that merges second updates the count text and re-runs `test_conversation_docs`, `test_graph_pages`, `test_s20_docs` and the repository docs check | AC22 |
| E154 | — (G44) | `cost.allowance` with `{scope_id}`; with `{request_id, scope_id}`; `scope_id` of 201 code points; scope of another workspace; scope with a damaged ceiling | the view; `invalid_tool_arguments`; `invalid_tool_arguments`; `not_found` with `cost_scope_not_found`; success with the marker | AC19 |
| E155 | C2.4 (G45) | 1,000 SC1 calls with new request IDs on one definition | 1,000 claim rows; each `unchanged` after the first; no limit refusal | AC7 |
| E156 | C3.7 | One damaged and two good `usage` entries of one scope; near-miss: a ledger copy that skips the damaged entry | `actual_amount` the marker; the near-miss makes the test fail | AC6 |
| E157 | C8.1 | Recorded SR3 against a new real response with other UUIDs and times | the comparison passes; a key removed or a list type changed fails | AC21 |
| E158 | C8.6 | A legacy fixture with one changed byte | the manifest test fails | AC20 |
| E159 | C6.12 | One open `overview` view, fake clock, 5 intervals, 1 focus | `spending` key 6 reads; no other `fetch` | AC18 |
| E160 | C6.10 | AC13 barrier: both workers wait after the operation insert | 1 adapter call; outcomes {`dispatched`, `cost_allowance_exhausted`} in either order | AC13 |
| E161 | C6.3 | SR4 for a task of this workspace with no operation, and for an unknown task | 200 `operations` `[]`, `coverage` `unknown`; 404 `cost_task_attribution_not_found` with 0 cost owner calls | AC5 |
| E162 | C6.13 | Operator; select `alpha` (digest `aaa…`), `submit`, 409 `cost_scope_conflict` (then the same with `cost_scope_request_conflict`); then an applied SR1 read with `alpha` digest `ccc…`, state `differs`. Controls: the read with the same digest `aaa…`; an F5 of `cost_definition_changed` and a read with another digest | before the read: row C6, `acceptCurrent` not offered; after: F5 `{reason: CHANGED_READ, current_digest: ccc…}`, row C5, offers `select`, `clearSelection`, `acceptCurrent`, F2 stays `{alpha, aaa…}`; `acceptCurrent` sets F2 to `ccc…` and sends nothing. Controls: F5 and row C6 stay; the `cost_definition_changed` F5 stays in row C5 | AC16, AC17 |
| E163 | C2.10 (S26-GF3) | The E15 worst SR3 page (201 entries of each unresolved kind with 200-code-point IDs of U+0001, 50 reconciliations and 50 recoveries with 201 such IDs) | HTTP 200 within 1,048,576 bytes; `unresolved` is an object of three lists, never the marker; each list is an ascending prefix of the owner list, at most 200 IDs; `unresolved_counts` equals the owner counts; each `unresolved_truncated` flag is true exactly when its list holds fewer IDs than its count | AC4 |
| E164 | C5.6 (S26-GF4) | Render each `TRUSTED_OPERATIONS` value in EN and KO | its catalog text, which may contain the operator CLI command name; the text differs from the code | AC15 |

- C7 not applicable: S26 adds no program launcher and no tool entry point.
- C1.1, C1.2 and C1.8 not applicable: S26 matches no text inside text.

### Parity map

Pages: I = `cost_views.index` (`/costs`), D = `cost_views.detail` (`/costs/{id}`), T = `/tasks/{id}/costs` (`cost_views.index` of the task operations, then `cost_views.task_operations`). "Value" means the client display of AC15 for the named field. Each legacy page has no form, control or recovery step; the only legacy link targets are `/costs/{id}` and `/tasks/{id}`.

| Item | Legacy render at the base | S1 place or decision | AC |
|---|---|---|---|
| P01 | I, T: `<title>` "Usage and costs" / "Cost detail" / "Task costs" | unchanged page titles | AC1 |
| P02 | I, T: heading "Usage and costs" | `nav.spending` heading of the shell (overview); `spending.task.title` (task) | AC20 |
| P03 | I, T: note "Newest 100 operations. Coverage beyond configured records is unknown. Open an operation for its authoritative scope allowance." | `spending.operations.note`; decision: SR2 pages all operations with `operation_count`; the unknown-coverage sentence stays | AC20 |
| P04 | I, T: row link to `/costs/{id}` with the service name as link text | SR2 and SR4 row link `/costs/{operation_id}` with the `service` value (E146) | AC20 |
| P05 | I, T: row method | `method` value | AC20 |
| P06 | I, T: row coverage status | `coverage_status` value | AC20 |
| P07 | I, T: empty "No recorded operations. Cost is unknown." | `spending.operations.empty` (overview); `spending.task.empty` (task) | AC20 |
| P08 | I: newest 100 cap | decision: SR2 pages of 1–100 with `next_cursor`; no row is out of reach | AC3 |
| P09 | D: heading "Cost detail"; T: heading "Cost detail" (h3) per operation | `spending.operation.title`; task view: decision: SR4 rows link to the operation view, no per-operation detail block | AC20 |
| P10 | D: provider | SR3 `scope.provider` value | AC20 |
| P11 | D: service | SR3 `scope.service` value | AC20 |
| P12 | D: classification | SR3 `scope.classification` value | AC20 |
| P13 | D: "No commercial charge. Measured units and rates are synthetic development inputs." | `spending.basis.synthetic` when `actuals.synthetic` | AC20 |
| P14 | D: "Provider-reported usage valued at explicit configured rates. Final commercial charge is not established by this report." | `spending.basis.providerReported` | AC20 |
| P15 | D: "Enforced synthetic monetary ceiling." | `spending.enforcement.syntheticCeiling` | AC20 |
| P16 | D: "Configured provider monetary admission ceiling." | `spending.enforcement.providerCeiling` | AC20 |
| P17 | D: "No enforced monetary ceiling." | `spending.enforcement.none` | AC20 |
| P18 | D: "Scope ceiling: X CUR" (only with a control) | allowance `ceiling_amount` with currency; null as `spending.allowance.noCeiling` | AC20 |
| P19 | D: "Admission:" JSON, key `max_units` | `admission.max_units` value | AC20 |
| P20 | D: admission `reserved_amount` | `admission.reserved_amount` value | AC20 |
| P21 | D: admission `state` | `admission.state` value | AC20 |
| P22 | D: admission `reason` | `admission.reason` value (`codeOrText`) | AC20 |
| P23 | D: admission null (JSON `null`) | `spending.admission.none` | AC20 |
| P24 | D: "Authoritative scope allowance:" JSON keys `scope_id`, `currency`, `period_start`, `period_end`, `classification` | allowance view values with labels; decision: no JSON text | AC20 |
| P25 | D: allowance `ceiling_amount`, `paused`, `operator_id`, `updated_at` | allowance view values | AC20 |
| P26 | D: allowance `actual_amount`, `outstanding_amount`, `declared_commitment_amount`, `available_amount`, `over_ceiling_amount` | allowance view values with currency | AC20 |
| P27 | D: allowance `enforced_monetary_control`, `blocked_reason` | allowance view values; `result_statement.decision` beside them | AC20 |
| P28 | D, T: "Known charge bound: X CUR" or "Unknown" | `limits.known_charge_bound` with currency; null as `spending.value.unknown`; SR2 and SR4 summary `known_charge_bound` | AC20 |
| P29 | D, T: "Bound status" | `limits.bound_status` value; summary `bound_status` | AC20 |
| P30 | D, T: "Billing state" | `limits.billing_state` value; summary `billing_state` | AC20 |
| P31 | D, T: "Meter health" | `limits.meter_health` value; summary `meter_health` | AC20 |
| P32 | D, T: "Enforcement basis" | `limits.enforcement_basis` value; summary `enforcement_basis` | AC20 |
| P33 | D, T: "Billing lag bound: Unknown. Unresolved charges have no automatic expiry." | `spending.limits.billingLag` | AC20 |
| P34 | D, T: "No zero-overshoot guarantee for delayed or unbounded charges." | `spending.limits.noZeroOvershoot` | AC20 |
| P35 | D: "Synthetic measured amount: X CUR" or "Unknown" | `spending.actual.synthetic` with `actuals.amount` and currency; null as unknown | AC20 |
| P36 | D: "Configured-rate provider-reported amount: X CUR" or "Unknown" | `spending.actual.providerReported` with the amount | AC20 |
| P37 | D: "Forecasts: X CUR" or "Unknown" | `forecasts.amount` with currency; null as unknown | AC20 |
| P38 | D: "Outstanding commitments: X CUR" or "Unknown" | `commitments.amount` with currency; null as unknown | AC20 |
| P39 | D: "Coverage: …" | `coverage.status` value | AC20 |
| P40 | D: "Unknown cost: True/False" | `coverage.unknown_cost` value | AC20 |
| P41 | D: "Declared commitments do not authorize work or reserve a ceiling. Missing amounts are unknown; amounts from different currencies or periods are not combined." | `spending.caveat.commitments` | AC20 |
| P42 | D: link "Exact task" `/tasks/{id}` (only with a task) | task link `/tasks/{task_id}` with `spending.operation.task` | AC20 |
| P43 | D: "Attempt {id}" | `attempt_id` value | AC20 |
| P44 | D: "Operation:" JSON | `operation_id` value | AC20 |
| P45 | D: "Workspace:" JSON | `workspace_id` value | AC20 |
| P46 | D: "Actor:" JSON | `actor.actor_id` and `actor.kind` values | AC20 |
| P47 | D: "Method:" JSON | `method` value | AC20 |
| P48 | D: "Configuration:" JSON of the scope | labelled `scope` values (each document key) | AC20 |
| P49 | D: "Entries and provenance:" JSON | the entry list of AC4 with each leaf, count and flag | AC20 |
| P50 | D: "Final reconciliations:" JSON | the reconciliation list of AC4 | AC20 |
| P51 | D: "Meter recoveries:" JSON | the recovery list of AC4 | AC20 |
| P52 | D: "Unresolved identities:" JSON | `unresolved` lists with `unresolved_counts` and flags | AC20 |
| P53 | D: `request_id` and `created_at` (not shown) | `request_id` and `created_at` values (added) | AC20 |
| P54 | T: heading "Current cost control" and per operation link "Exact cost operation" · coverage status, then the control lines P28–P34 | SR4 rows (P04, P06, P28–P32) and the allowance views of `allowances`; texts P33 and P34 once in the task view | AC20 |
| P55 | T: heading "Attributable usage and costs" and note "Newest 100 exact task operations. Recorded attribution does not establish complete billing coverage. Missing costs are unknown; currencies and accounting periods are not combined." | `spending.task.attributable`, `spending.task.note` | AC20 |
| P56 | T: "Cost operation history truncated; older attribution remains outside this view." | `spending.task.truncated` when `truncated` | AC20 |
| P57 | T: "No recorded attributable operation. Cost is unknown." | `spending.task.empty` | AC20 |
| P58 | T: per operation link "Cost operation {id}" | SR4 row link `/costs/{operation_id}` with the `operation_id` value | AC20 |
| P59 | Statuses: unknown, foreign or malformed ID 404 (`identifier()`); unknown task 404 | operation: shell 200 and SR3 404 with `spending.notFound`; task: shell 200 and SR4 404 with `spending.task.notFound`; malformed: shell 200 with `spending.notFound` | AC1, AC5 |
| P60 | Identifier spellings accepted by `identifier()`: upper case, braced, 32 hex digits, `urn:uuid:` | the shell canonicalizes each and the client reads it (E147) | AC1 |

## Interfaces touched

- **`/api/v1`**: 5 new routes SR1–SR4 and SC1. No existing route changes its request, reply or error. No new API error code; `error.reason` uses `S1_REASONS`.
- **Pages**: `/costs`, `/costs/{id}` and `/tasks/{id}/costs` serve the S1 shell (AC1). `cost_views.py` is removed.
- **`src/smi_costs`**: new `ledger.py` (`allowance_figures`, the operation figures, the readers, the sentinel `UNREADABLE`); `store.py` (the strict read and allowance bodies call `ledger.py`; new methods `allowance_view`, `operation_view`, `operation_page`, `task_operation_views`, `stored_scopes`, `configure_scope_request`, `scope_request`); `schema.sql` (table `cost_scope_requests`). `codes.py`, `admission.py`, `reconciliation.py` and `contracts.py` do not change. Owner behaviour for other callers: unchanged; E57, E61, E62 and E63 assert it.
- **`src/smi_review`**: new `spending_reads.py`; `app.py` (the `ReviewApp` arguments `spending_operator` and `cost_scopes`, the route tuple entry `SpendingReads(...).routes()`, the capability, the three shell branches in place of the cost page branches); `views.py` (`spending_shell`); `http.py` (`BUNDLED_ASSETS`: three modules); `spending_scopes.py` (`apply_cost_definition`, `CostDefinitionRefusal`); `configuration/operator.py` (imports them for the CLI); `configuration/settings.py` (the key, in `effective` only when true), `configuration/entrypoints.py`, `configuration/composition.py` (AC8, `cost_scopes`); `tools/__init__.py` (AC19).
- **`src/smi_review/static/client`**: new `spending.mjs`, `spending-form.mjs`, `spending-display.mjs`; `entry.mjs` (one import and one mount branch); `catalogs.mjs` (the `spending.*` block of AC14 in each locale; no other key changes). `navigation.json`, `workspace.mjs`, `shell.mjs`, `tasks.mjs`, `monitoring*.mjs`, `api.mjs`, `registry.mjs`, `freshness.mjs`, `review.css` do not change. No new inspector kind.
- **Tables**: one new table `cost_scope_requests` (installed tables 97 → 98), no row limit. **CLI**: no new command; `configure-cost-scope` unchanged. **Configuration**: `[review].spending_operator`, flag `--spending-operator`.
- **Docs**: `docs/costs.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md`, `docs/user-guide.md`, `docs/development.md`, `docs/evaluation.md`, `docs/client-review-checklist.md`, new `docs/adr/0026-operator-scope-selection-and-tolerant-spending-reads.md`, the S26 note in `implementation-roadmap/traceability.md`.
- **Instruction files** (protected): `AGENTS.md` in `src/smi_costs/`, `src/smi_review/`, `src/smi_review/api/` (the list of production command routes gets SC1), `src/smi_review/configuration/`, `src/smi_review/static/client/` and `src/smi_review/tools/`. Each `CLAUDE.md` link stays.
- **New test files** (no approval needed): `tests/test_s26_*.py`, `tests/client/spending*.test.mjs`, `tests/client/spending-form-check.mjs`, `tests/client/spending-values.mjs`, `tests/fixtures/s26/` (fixtures, `make_legacy.py`, `MANIFEST.sha256`).

## Out of scope

- A browser form or tool that sets a rate, a ceiling, a pause, a route binding or a measurement, records usage, reconciles or recovers a meter.
- A change of admission, settlement, reconciliation or recovery rules. A provider evidence verification or a write-off policy.
- A change of TR4 or of the `task_lineage` inspector output (S13).
- A cross-currency or cross-period total. A live provider request.
- The monitoring screens of S20–S22, their links and their code maps.

## Risk flags

- **Migration/DDL**: yes. New table `cost_scope_requests` (S26-Q1), no row limit (S26-G45). The installed-table count changes 97 → 98. SC1 before the migration gives 503 and writes nothing (E131).
- **Auth, secrets, credentials, live provider**: yes for authority. SC1 records a scope configuration from the browser for the configured spending operator (S26-Q2). No credential, rate or provider call. The configuration digest stays for files without the key (E112).
- **Public `/api/v1` change**: yes. 5 new routes.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/check.py`, `tools/h1/` and CI no. `tools/registry_literal_exceptions.toml`: an entry only if a new client module holds an API code as a state name; each entry is listed at sign-off. Protected: the `AGENTS.md` files above and the existing tests below.
- **Owner behavior for other callers**: the strict reads and the admission path move their arithmetic into `ledger.py`; E57, E62 and E63 assert unchanged results. `configure_scope` and `configure-cost-scope` are unchanged (E61). `COST_CODES` and every consumer map of it are unchanged (E128).
- **Driver-level damage**: the tolerant reads never fetch a whole JSON column (AC6 fetch rule). A tolerant read that selects a whole column fails E116 and E119.
- **TR4 limit**: a damaged cost value makes the `task_lineage` inspector show its error text; SR4 still renders (S26-G15, E125).
- **Registry scan**: `smi_costs/ledger.py` falls under the owner slot scan of `tests/h3_registry_scan.py`; its code slots hold only `COST_CODES` constants, and the marker code is not in `smi_costs`. `spending_reads.py` replaces `cost_views.py` as a `cost` consumer; it holds no literal of a `COST_CODES` value. The client modules hold no literal of an API code, retry kind or next action.
- **Shared files with S20, S21 and S22** (first writer): `src/smi_review/app.py`, `http.py`, `static/client/catalogs.mjs`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md`, `docs/user-guide.md`, `docs/development.md`, `docs/client-review-checklist.md`, `implementation-roadmap/traceability.md`, `configuration/composition.py` (S20), and the tests `test_decisions_commands.py`, `test_graph_screen.py`, `test_semantic_alerts.py`, `h3_registry_scan.py`. Each S26 edit is additive; the ticket that merges second adds both changes and re-runs the touched tests (S26-Q6). S26 does not edit `entry.mjs` lines other than its import and branch, `monitoring*.mjs`, `views.py` functions other than the new one, or `review.css`. ADR number 0026 belongs to S26.
- **Table count rows of other contracts** (G43): S21 E105 and the S22 row state 97 installed tables. The count is not additive. The ticket that merges second updates the count text and re-runs the docs tests of E153.
- **Expected product diff size**: about 2,100 added and 120 removed lines in `src/`; about 3,600 lines of tests and fixtures; about 350 lines of docs. These numbers are estimates.

### Existing tests that S26 changes

| Test | Exact change | Fact kept |
|---|---|---|
| `tests/test_costs.py::test_cost_detail_http_reopens_separate_synthetic_amounts_and_escapes_metadata` | read SR3 for the amounts in separate fields; stored metadata comes back as JSON text, never markup. Lines 239-242: SR2 and SR4 hold `operation_id` `oid`, and the client row renders the link `/costs/{oid}`. Lines 249-252: SR3 of the foreign operation gives 404 `cost_operation_not_found`; SR4 of the foreign task gives 404 `cost_task_attribution_not_found`; SR2 of this workspace holds no foreign ID; the shell pages hold no amount | foreign records stay unreadable; links stay |
| `tests/test_costs.py::test_http_exposes_forecast_only_and_meter_failure_without_zero_or_control_claim` | read SR3: `coverage.unknown_cost` true, `enforced_monetary_control` false, `limits.enforcement_basis` `no_enforced_monetary_ceiling` | same |
| `tests/test_cost_reconciliation.py::test_confirmed_uncharged_failure_releases_exact_bound_but_cannot_restart_same_task_call` (:226-235) | read SR3 and SR4: `billing_state` `final_measurement_recorded`, `known_charge_bound` `0.125`, the billing lag and overshoot leaves, provenance `simulated-confirmed-not-billed`, actual `0` | same |
| `tests/test_task_retirement.py::test_ac12_the_task_cost_page_shows_the_cost_control_and_each_operation_detail` (:108-113) | read SR4: one summary per operation with `known_charge_bound` `0.125`, `currency` `USD`, `provider` and `service`; one allowance view; the client renders `0.125 USD` once per operation | bound, provider and service per operation |
| `tests/test_task_retirement.py::test_ac12_the_task_cost_page_of_a_task_without_operations_states_unknown_cost` (:125 and the rest) | read SR4: an existing task gives `operations` `[]`, `coverage` `unknown`; an unknown task gives 404 `cost_task_attribution_not_found` | the unknown task is a 404 |
| `tests/test_task_lineage.py::test_http_lineage_reopens_real_cost_attribution_and_governed_support_without_files` (:175-182) | read SR4 and SR3 for the same values (`oid`, `0.125`, `2.5`, `1000`, the two report IDs, the enforcement and limit leaves) | same |
| `tests/test_criteria_interpretation.py::test_concrete_responses_http_adapter_is_guarded_and_accounts_provider_usage_without_live_io` (:502-504) | read SR3: `scope.measurement_basis` `provider_reported`, `actuals.synthetic` false | same |
| `tests/test_cost_admission.py::test_campaign_and_approved_assistant_workers_share_guard_and_http_reason` (:174-175) | read SR3: `limits.enforcement_basis` `bounded_synthetic_service_contract_only`, `actuals.amount` `0.125` | same |
| `tests/test_semantic_alerts.py::test_http_semantic_journey_inbox_restart_and_current_policy_are_distinct_from_volume` (:321-322) | read SR3: `actuals.amount` `0.175` (S22 also edits this test; the ticket that merges second adds both changes) | same |
| `tests/test_h3_registries_db.py::test_tampered_admission_reason_is_shown_as_stored_text_escaped` (import at :67) | remove the `cost_views` import; read SR3: `future_code` and `<b>cost_scope_paused</b>` come back as the stored text and the client shows each as a text node with no markup; `'y' * 5000` (above the producer bound of 200) is the unreadable marker | a tampered reason is never markup |
| `tests/test_discovery_display.py::missing_prerequisites` (:190) | read the AST of `allowance_figures` in `smi_costs/ledger.py` in place of `UsageAccounting._allowance` in `smi_costs/store.py` | the same blocked codes |
| `tests/h3_registry_scan.py:76` | `cost` consumer `src/smi_review/cost_views.py` → `src/smi_review/spending_reads.py` | consumer files exist and are scanned |
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` (:424-425) | add `S26_ROUTES` (SR1–SR4, SC1) to the union and the count | same |
| `tests/test_graph_screen.py`, `STATIC_FILES` (:468-476) | add `spending.mjs`, `spending-form.mjs`, `spending-display.mjs` | same |
| `tests/test_conversation_docs.py:41` | 97 → 98 | same |
| `tests/test_graph_pages.py:1268`, `:1836` | `all 98 installed tables`; count 98 | same |
| `tests/test_s20_docs.py:140` | 97 → 98 | same |

These 17 entries need the product owner's approval (S26-Q5). No assertion becomes weaker. Compared with the plan list, `tests/test_h3_registry_golden.py` left the list (no new `COST_CODES` value) and `tests/test_discovery_display.py::missing_prerequisites` joined it.

Expected without change (read at `c30ef027`, not run for this plan):

| Test | Reach of S26 |
|---|---|
| `tests/test_conversation_http.py:88-89` | `/costs/<id>` answers 200 and the page holds the ID in `data-operation-id` |
| `tests/test_task_parity.py`, `tests/test_task_reads_http.py` | `costs_href` stays `/tasks/<id>/costs` |
| `tests/client/tasks.test.mjs`, `decisions.test.mjs`, `conversations.test.mjs`, `monitoring.test.mjs`, `monitoring-parity.test.mjs`, `discovery.test.mjs` | the link addresses stay |
| `tests/test_task_reads_http.py:485-488` | S1 reads are source-free; no new `compose_governed` call |
| `tests/test_client_foundation.py:96` | the fixture enables only `monitoring_operator` |
| `tests/test_operator_commands.py` | `configure-cost-scope` keeps its arguments, output and exit codes |
| `tests/test_h3_registries.py` (REASONS 69, documented lists, consumer files exist, `scope()`) | operator `REASONS` keep 69 codes; `cost-refusal-reasons` keeps 5; `spending_reads.py` exists |
| `tests/test_h3_registry_golden.py` | `COST_CODES` unchanged |
| `tests/test_discovery_display.py` `discovery.runtimeReason.` map | `STORED_REASONS` unchanged |
| `tests/test_s20_client_display.py::test_e58_each_reason_that_an_attempt_can_store_has_a_text` (:123) | `COST_CODES` and `CONTROVERSY_REASONS` unchanged |
| `tests/test_cost_admission.py`, `tests/test_cost_reconciliation.py` other than the entries above, `tests/test_costs.py` other than the entries above | the strict owner results |
| `tests/test_agent_tools.py` | `describe()` lists `TOOLS` with `cost.allowance`; the six-argument constructor stays valid |
| `tests/test_s20_enablement.py:89` | the pinned sentence of `docs/costs.md` stays |
| `tests/test_repository_checks.py` | passes with `cost_scope_requests` in the ERD and the dictionary |
| `tests/client/i18n.test.mjs`, `tests/client/decisions-catalog.test.mjs` | the catalog checker passes with the `spending.*` keys |
| `tests/test_conversation_configuration.py:22`, `tests/test_pilot_configuration.py:303`, `:414`, `:462`, `:587`, `:602`, `:614`, `tests/test_operator_commands.py:82` | each digest comparison holds; the key is not in `effective` unless true (E112) |

`git grep cost_views tests` finds `tests/test_h3_registries_db.py` (import) and `tests/h3_registry_scan.py` (path), both in the first table, and a docstring at `tests/test_task_retirement.py:94` that names the old views; the docstring stays. A needed edit of an existing test that is not in these tables is a new owner question.
