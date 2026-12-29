# Usage and spending control

The installed `smi_costs` owner records usage, forecasts, declared commitments and uncertainty. Usage is the measured quantity of resource units that an operation consumes, for example requests or tokens. The usage is synthetic or explicitly provider-reported. A forecast is an estimate of a cost. A declared commitment is an amount that the workspace can owe for a call before a final measurement of that call exists.

A real PostgreSQL database gives three controls: bounded admission for the full scope, final reconciliation and separate meter recovery. Admission is the decision to let a chargeable call start. Reconciliation records the final measured cost and settles the open cost portions that it names (that is, it records their final amount and closes them). A meter is the component that measures the usage of a call. Meter recovery records that a failed meter is healthy again.

The offline fixture measurements are synthetic. Opted-in Responses usage and deferred source commitments keep their provider provenance and their independent runtime gates. These controls do not give a default commercial rate (a real price for each unit from a provider). They also do not give an independently verified invoice (the bill that a provider sends) or live readiness. The [hybrid spending requirements](functional-requirements.md#hybrid-spending-control) define their target and limits.

## Configuration and attribution

The shipped operator controls use the configuration file. They are `configure-cost-scope --section NAME`, `bind-cost-route --adapter ID --scope-id ID --max-units N`, `set-cost-ceiling` and `read-allowance`. A ceiling is the maximum monetary amount that a scope can spend in its period. An allowance is the part of the ceiling that is still available. See the [complete command sequence and named TOML definition](user-guide.md#221-explicit-scope-rates-binding-and-allowance).

These commands need `--config`. They use the human identity in that configuration and the composed accounting owner. The loader validates the definitions and includes them canonically in the effective digest. But a definition applies only through the explicit command for its named section. Migration and the configuration of catalogs and topics stay separate. For these adapters, the accounting records that already exist stay authoritative.

Model admission uses its direct `ResponsesRoute.scope_id`. That scope must have a matching basis, the weighted-token unit, the matching rate version and an explicit active ceiling. A weighted token is a token count that the owner multiplies by a configured weight for its token type. The installed source adapters need their own real binding and units, for example ten declared posts for X.

If a retry has the same immutable scope and binding, it keeps the original attribution. If a call reuses the identity with changes, it conflicts. The conflict makes no partial writes and no new logical operation. A ceiling is mutable. A change to a ceiling needs an explicit amount, a currency, an exact period and exactly one pause flag. The allowance is a fresh read from the owner.

A ceiling update does not clear failed-meter health, does not settle a liability and does not restore an uncertain response. A liability is an amount that the workspace can owe and that is not settled. The source-free output contains selected monetary metadata and fixed status values and reasons. The full authoritative records stay in the public accounting reads.

`UsageAccounting(db, workspace_id='local', task_attribution=resolver)` owns nine tables. It has an independent idempotent `migrate()`. `smi-ingest migrate` installs it. `configure_scope(CostScope(...), human_actor)` needs a workspace human operator. It persists an immutable identity for the workspace and scope. A cost scope is the unit of cost control: see [Cost scope](../GLOSSARY.md). The configuration includes these items:

- the provider and the service
- the classification, `metered` or `forecast_only`
- an uppercase three-letter currency code
- an explicit timezone-aware accounting interval.

A metered scope has a meter that measures actual usage. A forecast-only scope has only estimates and no measured cost. The accounting interval is the billing period that the costs of the scope belong to. The interval includes its start and excludes its end, and the owner normalizes it to UTC. Currency codes are operator declarations. This module does no exchange conversion and no lookup in a currency registry.

A metered scope also needs a unit, a rate version and an exact nonnegative unit rate. A unit rate is the price of one unit. Metered configuration defaults to **synthetic**. Opted-in provider scopes explicitly declare `measurement_basis="provider_reported"` under the [provider contract](#responses-token-measurement-and-provider-provenance). Rates and unit weights from the operator keep their declared basis. They do not imply a commercial price that the system got from a provider.

Forecast-only scopes accept no meter fields and no rate fields. If configuration is missing, the operation fails. A meter failure cannot change the classification of the scope. If the rate, period, currency or classification changes under an identity that already exists, the owner raises `cost_scope_conflict`. Use a new scope identity for a new configuration. The original operator and the configuration time stay readable.

`begin_operation(scope_id, actor, request_id=..., method=..., task_id=None, attempt_id=None)` commits an operation before a meter result exists. The workspace and request identity pin the scope, the actual actor and its kind, the method version and an optional exact task and attempt. Identical concurrent retries keep one UUID. If a call reuses the identity with changes, the owner raises `cost_operation_conflict`. Method and service identify equivalent operations, also synthetic model operations that have no acquisition task. Attribution without a task still needs an actor, a method and a stable request identity.

The caller must supply the task and the attempt together. To create a task-linked operation, the owner needs an injected public resolver with `(task_id, attempt_id, actor) -> {'task_id': ..., 'attempt_id': ...}`. `AcquisitionTasks.resolve_cost_attribution` normalizes the IDs. It reopens the task through its public workspace boundary and verifies exact attempt membership. The resolver rejects foreign or nonexistent tasks. It also rejects foreign, unrelated or nonexistent attempts.

Accounting does not query task tables and does not import the task package. Task execution composes this public accounting owner and the task attribution resolver. Thus the dependency direction stays acyclic. The local application composes these owners.

The persisted task references are logical references that the public owner validates. There is no cross-owner SQL foreign key. Historical accounting reads stay independent of source payload permission, publication availability and task route configuration.

## Measurements and nonactual records

`record_usage(operation_id, actor, measurement_id=..., units=..., rate_version=..., measured_at=..., provenance=...)` derives `units × configured unit_rate` exactly. It rejects forecast-only scopes, wrong rate versions and measurements outside the accounting interval. Each entry keeps these values:

- the units and the unit
- the exact rate and its version
- the derived amount
- the timezone-aware measurement time
- the source-free measurement provenance
- the actual recorder and the time when the database recorded the entry.

These are synthetic measurements. They are explicitly **not commercial charges** (amounts that a provider bills).

Numeric inputs accept decimal strings, `Decimal` or integers. The values go from zero through `10^18`, with at most 12 fractional places and an exponent from −12 through 18. Floats, booleans, negative values, invalid or nonfinite values and unsupported precision fail before the owner records them. Products and totals use a separate 80-digit decimal context and canonical decimal strings. The owner adds no binary float and does not round to currency minor units (for example cents). An explicit measured zero is different from measurements that are missing.

These operations keep different entry kinds:

| Public operation | Meaning |
| --- | --- |
| `record_forecast(..., amount, currency, measured_at, provenance, assumptions)` | An additive estimate for this operation with explicit assumptions. It is available for the two classifications. |
| `record_commitment(..., amount, currency, measured_at, provenance)` | A declared outstanding (not settled) synthetic amount for a metered operation. It is only an observation: it makes no reservation and no admission. |
| `record_uncertainty(..., state='unknown' or 'meter_failure', measured_at, provenance, reason)` | Durable unknown coverage or a failure of an expected meter. The owner does not invent a monetary amount. |

All records need a stable `measurement_id`. It must be unique across the workspace, not only in an operation. If a retry has identical content, recorder, kind and operation, the owner reconciles it once. This is also true for concurrent calls and after a restart. If a call reuses the identity with changes, the owner raises a visible `cost_measurement_conflict` and keeps the original record. Normalized spellings of an operation UUID keep the same identity.

The owner never overwrites an entry silently. Forecast and commitment identities represent independent additive portions. They are not revisions that replace an earlier estimate. They never become actuals (measured costs) because a usage record arrives. Declared commitments stay outstanding until an explicit final reconciliation names them. The arrival of independent usage alone does not decrease their amount.

## Reads and local detail

`read(operation_id, actor)` returns the immutable configuration and attribution, the exact entries and separate totals for `actuals`, `forecasts` and `commitments`. An absent category has `amount: null`, which the page shows as **Unknown**, not as zero. Actuals explicitly report `synthetic: true`, `commercial_charge: false`. `enforced_monetary_control` reports if this exact metered scope has a configured synthetic ceiling. The separate admission state records if the dispatch of this operation actually went through the guard.

Entry totals combine only entries of the same operation, configured currency and period. `allowance` separately reports the full authoritative totals of the scope, without the limit of the list presentation. The owner does not invent a total across currencies or periods.

The coverage states are `unmeasured`, `synthetic_measured`, `forecast_only`, `unknown` and `meter_failure`. `unknown_cost` stays true in these cases:

- forecast-only measurements or missing measurements
- outstanding commitments
- dispatched reservations (amounts that admission holds for a call that started)
- unresolved uncertainty.

A measured amount is the known portion. Reconciliations and meter recoveries change the active coverage state. The original unknown entries and failure entries stay readable. Final usage alone does not restore a failed meter. The configuration classification does not change.

`list(actor, task_id=None)` returns the newest 100 operations of the workspace. Older operation identities stay directly readable. A task filter selects accounting metadata, but it does not assert that the task exists. If a caller needs a task that exists, the caller first reopens it through `AcquisitionTasks`. Every read and every write checks the workspace.

Accounting stores only source-free operational metadata. It never stores source payloads, captions, URLs, prompts, responses, credentials or unrestricted explanations. Callers supply sanitized identifiers for provenance, reasons and methods. Thus a revocation of source support does not erase the measured historical resource usage. It also does not show denied source values.

**Spending**, the S1 screen, uses these public interfaces through the reads SR1–SR4 (see [the S1 reads](#the-s1-reads-and-the-scope-selection)). `GET /costs`, `GET /costs/OPERATION_ID` and the task detail route `GET /tasks/TASK_ID/costs` serve the S1 shell. SR4 first reopens the owning task. The screen shows each value as text, never as markup. It shows the exact attribution and provenance, separate amounts, the synthetic basis and the exact configured state of the monetary control. If records are missing, the screen shows unknown coverage. The task view also shows the current cost-control summary of each operation, independently of its saved waiting progress.

Rates, ceilings, usage records, final reconciliation and meter recovery stay trusted Python operations. The one browser form is the S1 scope selection: SC1 selects one named definition of the trusted configuration file, with a request ID, for the configured spending operator. No browser form can configure a rate or a ceiling, assert a measurement or grant spending authority.

### The S1 reads and the scope selection

S26 adds five routes under `/api/v1`. `smi_review.spending_reads.SpendingReads` registers each route through `smi_review.decisions.reply`. It holds no SQL. It calls only the public reads of `UsageAccounting` and `AcquisitionTasks`.

| Route | Result |
|---|---|
| `GET /spending` (SR1) | Each named definition of the trusted `[cost_scopes]` file (at most 50) with its digest, its state (`not_configured`, `configured` or `differs`), `can_configure` and the allowance view of its stored scope; at most 50 other stored scopes; `spending_operator` |
| `GET /spending/operations` (SR2) | A page of operation summaries of all scopes, newest first. Query keys `scope`, `cursor` (at most 160 characters) and `limit` (1–100, default 25). `operation_count` is the count of all operations, so no operation is out of reach |
| `GET /spending/operations/{operation_id}` (SR3) | One operation with its entries (at most 200), reconciliations (at most 50), meter recoveries (at most 50), unresolved identities (at most 200 of each kind), each with its count and truncated flag; the allowance view, `result_statement`, `trusted_operations` and `task_wait` |
| `GET /spending/tasks/{task_id}` (SR4) | The newest 100 operation summaries of one existing task, `truncated`, the coverage and the allowance view of each scope that they name |
| `POST /spending/scopes` (SC1) | `{request_id, payload: {definition, definition_digest}}`. For the spending operator only. The receipt is `{status, request_id, definition, scope_id, definition_digest, recorded_at}` with the status `configured`, `unchanged` or `duplicate` |

The reads are tolerant. A stored value that its producer does not write reads as the marker `{"state": "unreadable", "code": "spending_value_unreadable"}`, and the rest of the record stays readable. [`src/smi_costs/ledger.py`](../src/smi_costs/ledger.py) holds the arithmetic of the strict and the tolerant reads, so both give the same figures for undamaged rows. A tolerant read never fetches a whole JSON column: SQL extracts each key, and Python decodes each value. Each read fits the reply budget of `reply`; a list that does not fit drops its oldest items and sets its truncated flag. The reasons of an S1 error are the 11 codes of `S1_REASONS`.

SC1 calls `smi_review.spending_scopes.apply_cost_definition`, the same function as `configure-cost-scope --section NAME`. After the shared router checks and the writer rule, the checks are in this order: (1) the spending operator (`[review].spending_operator` or `--spending-operator`, else 503 `spending_operator_required`); (2) the payload keys and types (400 `invalid_spending_payload`); (3) the saved claim of the request ID: the same body gives the saved receipt with `duplicate`, another body gives 409 `cost_scope_request_conflict`; (4) the definition name (404 `cost_definition_not_found`); (5) the definition digest (409 `cost_definition_changed`; the error envelope `data` holds `current_digest`). Thus an exact replay is `duplicate` also after the definition changed. `UsageAccounting.configure_scope_request` then writes one claim row in `cost_scope_requests` and the scope in one transaction. A stored scope with other values gives 409 `cost_scope_conflict`. The claim table has no row limit. SC1 never sets a rate, a ceiling, a route binding or a measurement.

The agent tool `cost.allowance` gives the allowance view and the decision of one scope to an in-process agent. It is a read; it records nothing.

## Extension boundary

The current source and model tools get no live monetary authority from accounting. Declared commitments and uncertain calls need the explicit final-evidence operations below. There is no automatic release after a timeout, no write-off (a decision to cancel an unpaid amount) and no fallback to a forecast. The bounded newest-100 list is only for presentation. Admission, below, reads the full scope. A pending synthetic declaration does not prove that a remote call was safely bounded or free.

The original synthetic adapter enables only the bounded fake-service contract. The provider Responses route below has a separate configuration. It extends this ledger (the stored record of cost entries) with finite model input and output bounds. The bounds are `verified`, or they are `operator_declared` and the product did not check them. It also adds provider-reported provenance that is explicitly different.


## Shared bounded synthetic admission

`configure_ceiling(scope_id, human_actor, amount=..., currency=..., period_start=..., period_end=..., paused=False)` configures trusted server control for a metered scope that already exists. The currency and the UTC interval, which includes its start and excludes its end, must exactly match that immutable scope. Amounts use the same finite exact decimal validation as measurements. Only a workspace human operator can set or pause a ceiling. Task approvals, assistant text and forms give no control authority.

The operator can change the ceiling or the pause state. The operator can also lower the ceiling below the current liabilities. In that case, the current obligations stay and the available allowance is zero. Forecast-only scopes reject ceilings.

`allowance(scope_id, actor)` reads every operation in that workspace and scope. This includes identities that are older than the newest-100 presentation list and the operations on later SR2 pages (1–100 summaries for each page). It shows these values:

- the currency and the period
- the classification and the ceiling
- the known measured actual amount
- all outstanding amounts
- the subtotal of unresolved declared commitments
- the available amount
- the actual amount above the ceiling
- the blocked reason.

The admission calculation is:

```text
available = max(0, ceiling - all measured usage - unresolved declared commitments - dispatched reservations)
```

Append-only `commitment` entries stay liabilities until an explicit reconciliation. Independent usage never retires them. Unresolved `unknown` coverage or a failed expected meter blocks new metered dispatch as `cost_coverage_unavailable`. This is also true after late known usage or after a ceiling increase. A failed meter needs final accounting and a separate recovery attestation from the operator. An attestation is a recorded statement from the operator that a fact is true.

The refusal reasons are:

<!-- registry: cost-refusal-reasons -->
- If a required control is missing: `cost_control_missing`.
- If the operator paused the scope: `cost_scope_paused`.
- If unknown coverage or a failed expected meter is not resolved: `cost_coverage_unavailable`.
- If the bound is not sufficient: `cost_allowance_exhausted`.
- If the accounting period is not active: `cost_accounting_period_inactive`.
<!-- /registry -->

Unknown monetary coverage never becomes a free allowance.

`SyntheticOperationAdapter(accounting, scope_id, max_units=...).execute(actor, request_id=..., method=..., call=..., task_id=None, attempt_id=None, transaction=None, dispatch_guard=None)` is the public port for simulated operations. `call(bound)` is a trusted **bounded fake service contract**. One invocation returns `SyntheticResult(value, measured_units)` in the finite declared unit bound. It never hides retries or more requests. The adapter derives the maximum charge from the immutable rate before dispatch. If the unit bound does not match an operation that already exists, the result is a conflict.

The adapter never calls the callback on `refused` or `paused` results. Only an `executed` result contains the transient value. Accounting stores no service response, prompt, payload or source value.

A trusted optional `dispatch_guard(connection)` runs after the allowance evaluation and the reservation decision, in the dispatch transaction. It returns a source-free refusal reason or `None`. It can keep domain policy locks until the commit. A refusal commits `refused` without dispatch liability, usage or meter failure, and no service callback runs. The knowledge assistant uses this guard to check every exact model input again after it waits for shared admission. No transaction spans external I/O.

One scope row serializes these changes across real connections and processes:

- ceiling decisions
- declared commitments
- uncertainty
- independent `record_usage` writes
- reservation changes
- usage settlement.

No transaction spans service I/O. Admission first commits one `cost_admissions` row in the `dispatched` state. The exact allowance is sufficient. Concurrent retries see this row and pause as `cost_operation_in_flight_or_uncertain`. They cannot share its permission to execute.

A successful bounded result atomically appends one synthetic usage entry and changes the reservation to `settled`. Thus the measured actuals replace the full reservation, and the owner does not count them two times. A settled identity pauses as `cost_operation_already_executed`. A new request identity represents a different operation, never a retry. After the operator corrects the control, a refused identity can retry. The retry keeps the attribution and the bound of the operation.

Exceptions, meter-contract violations, process death and lost acknowledgments keep a dispatched reservation. An invalid or out-of-bound meter result also records a meter failure. It blocks more metered dispatch for the scope, because the advertised bound is no longer established. A late result cannot settle through a lost task ownership session. A successfully settled result can also be unavailable to task ingestion after a later crash. Then recovery pauses that dispatch and does not invent a replay on the provider side or another paid call.

There is no automatic release after a timeout and no recovery of the remote response. The explicit final-evidence synthetic reconciliation below can settle supported liabilities. It cannot recover the transient response or authorize another call. Reported independent actuals stay recordable also when they are more than the ceiling. A truthful historical record is not a new grant to execute.

The owner records those writes under the scope lock. Thus later decisions do not read stale committed spending. The lock cannot undo spending outside the guarded fake service contract. See [the admission decision](adr/0006-bounded-synthetic-admission.md).

### Trusted worker binding

`configure_route('fixture-json', scope_id, human_actor, max_units='1')`, or the same call for the different `'offline-keyword-json'` adapter, persists an immutable binding of the workspace route to a scope. That scope must already exist and must be metered or forecast-only. This installed route contract limits each collector invocation to one synthetic request. This includes waits with no items and valid empty pages of keyword results. Keyword discovery (a search for source records with an explicit query, subject scope and time window) returns one source record for each simulated page. Thus the request units stay independent of the corpus size and of the number of matches.

If the scope or the bound changes, the result is a conflict. Configure this binding before you enable the controlled simulation. The task payload and the worker recovery argument cannot omit or replace the binding. `route_control(adapter_id, actor)` reopens it after a process restart. Task migration installs the accounting schema. CLI migration stays independently idempotent.

The worker always reopens this binding and wraps its actual collector dispatch. This is true for the schedule, campaign and exact approved-assistant origins. A campaign is an internal planning record for a creator marketing effort: see [Campaign](../GLOSSARY.md). The checkpoint digest and the task identity pin one operation across recovery. The operation attribution keeps the original attempt producer. The dispatch and the measurement keep the actual worker. The injected task resolver validates the exact real task and attempt.

Admission and settlement use `TaskExecution.transaction` on the ownership connection. The current fencing of evidence, canonical records, publication and completion stays intact. Refusals become nonterminal task `waiting` progress. This progress contains the reason, the operation identity, the allowance and the resumability. No completion event claims a finished task while the task waits. Schedule authority, approval and the save of a publication or a shortlist (a saved list of recommended creator accounts for a campaign) give no alternative dispatch route.

Forecast-only bindings execute with no monetary ceiling and no derivation of actual cost. Their one-use operation identity still prevents repeated calls under one dispatch. The runner independently enforces request, record and byte limits. Unbound offline routes stay purely local fixture reads, with no declared metered service. The installation of a binding enables the guarded simulation for all workers of that workspace. This does not enable a real paid route, model or provider.

A trusted local operator configures these values through the public Python boundary. The one browser form is the S1 scope selection of one named trusted definition; there is no rate, ceiling or measurement form:

```python
costs.configure_scope(CostScope('simulation-oct', 'synthetic-local', 'fixture-simulation',
    'metered', 'USD', '2026-10-01T00:00:00Z', '2026-11-01T00:00:00Z',
    unit='request', rate_version='simulation-v1', unit_rate='0.125'), operator)
costs.configure_ceiling('simulation-oct', operator, amount='1', currency='USD',
    period_start='2026-10-01T00:00:00Z', period_end='2026-11-01T00:00:00Z')
costs.configure_route('fixture-json', 'simulation-oct', operator, max_units='1')
```

These are explicitly supplied simulation figures, not a researched commercial rate. Cost detail shows **Enforced synthetic monetary ceiling** only with configured metered control. It also shows the exact scope allowance and the admission status of the operation. Forecast details and uncontrolled details keep **No enforced monetary ceiling**. Every synthetic detail keeps **No commercial charge**. A provider-reported detail shows **Provider-reported usage valued at explicit configured rates. Final commercial charge is not established by this report.**

## Final synthetic reconciliation and meter recovery

`reconcile_usage(operation_id, human_actor, reconciliation_id=..., measurement_id=..., units=..., rate_version=..., measured_at=..., provenance=..., reconciled_at=..., evidence_id=..., outcome='succeeded' or 'failed', settle_admission=False, commitment_ids=(), uncertainty_ids=())` records one exact final synthetic measurement. It resolves only the cost portions that the call names explicitly, in one transaction under the scope lock. The operator attests an identified final report, its sanitized provenance and the final service outcome. These trusted simulation inputs are not independently verified commercial billing.

A failed call can have nonzero usage. The release of the whole bound of a failed call needs an explicit final measured zero. An ambiguous, pending, timed-out or only retried call gives no final evidence. No bounded write-off policy is installed.

The call needs at least one target. `settle_admission=True` names the reservation of this operation that is still dispatched. `commitment_ids` names independent declaration entries. `uncertainty_ids` names unknown entries or failure entries whose cost portion this final report covers. Each target must belong to this exact operation, must match its required kind and must still be unresolved. Each list is a canonical set of at most 200 different identities.

A report that covers more than one named portion settles that group once. The owner cannot later allocate it to another portion. Unnamed declarations, reservations and uncertainties stay active. Resolved declarations add zero to the current outstanding totals, but their original entries keep the full amounts. Forecasts stay unchanged.

The final usage uses the original immutable currency, accounting interval, rate and version of the scope. This is also true after that period closes. `measured_at` is the attributable time of the usage measurement in that period. `reconciled_at` identifies the later attestation of the final report and can be outside the period. The attestation cannot be earlier than the measurement or than a target uncertainty or declaration.

The actual usage stays recordable above its reservation or ceiling. The available allowance has a minimum of zero, and `over_ceiling_amount` reports the excess. This excess is the overage, that is, the actual spending above the ceiling. A late report never rewrites a rate and never shows overage as a forecast.

If a final report is above its admitted unit bound, the report itself appends a stable expected-meter failure. This occurs also if the lost callback never reported a failure. The cost resolution of the report includes that derived failure. But its health state stays active until an explicit recovery. All original failure observations stay independent and readable.

The workspace-global `reconciliation_id` binds the operator, the exact targets, the final measurement, the evidence, the outcome and the times. An identical replay returns `duplicate`, also after a thread or process restart. If a call reuses the identity with changes, the owner raises `cost_reconciliation_conflict`. If the final measurement facts change, the owner raises `cost_measurement_conflict`. If another event already settled a target, the owner rejects the new report before it creates its usage.

The owner can allocate each final `measurement_id` to only one reconciliation in the workspace. The owner can link a usage entry that it already recorded with exactly equal facts. The link adds no amount and does not replace the original recorder. The reconciliation keeps its separate operator. Independent `record_usage` stays additive for independent portions and does not identify a final settlement. Send final bills through `reconcile_usage`.

A reconciled admission stays `settled` forever. Its original dispatch bound, its dispatcher and all its entries stay. A repeated execution of the adapter or worker pauses and does not call the transport. If the original callback still has ownership and returns concurrently, the owner does this:

- If the measured units are equal, it uses the final charge again and keeps the response.
- If the units conflict, it raises `cost_measurement_conflict` and adds no other charge.

The current task session fences the local effects of that callback after a disconnect. Reconciliation writes only accounting records. Missing evidence, task completion, source policy and the recovery of receipted publication stay with their current owners. Thus a task can stay waiting after its cost is reconciled.

`recover_meter(operation_id, human_actor, recovery_id=..., failure_ids=(...), recovered_at=..., provenance=..., evidence_id=...)` separately records an explicit synthetic check of meter health. Every named failure must belong to this operation, must already have a final cost reconciliation and must not be recovered. The recovery time cannot be earlier than that reconciliation or failure. The workspace-global identity makes an exact replay idempotent. If a call reuses the identity with changes, the owner raises `cost_meter_recovery_conflict`.

The recovery clears only those named health failures. It releases no liability and changes no classification, rate, ceiling or operation grant. Other failures and new failures still block the scope. Final accounting and health recovery both use the admission scope lock. Thus admissions that race with them see a complete committed state.

`read` shows the immutable `entries`, `reconciliations`, `meter_recoveries` and the exact active `unresolved` identities. Its `limits` value reports the original declared unit and charge bounds only for an actual adapter admission. It also reports the status of these bounds: `declared`, `unverified`, `within_bound`, `violated` or `not_recorded`. This status is independent of these values:

- the billing state: `awaiting_final_measurement`, `final_measurement_recorded`, `no_final_report_recorded` or `forecast_only`
- the unknown `billing_lag_bound` (billing lag is the delay between a call and the final bill for it)
- the meter health
- the enforcement basis.

There is no finite deadline for a final report and no automatic expiry of a liability. Final billing can be complete while meter health still blocks the scope. A violated historical bound stays visible after health recovery. A declaration is not a proven bound.

Cost detail and the related task detail show the known charge bounds, the current billing lag and state and the limit of strict enforcement: **No zero-overshoot guarantee for delayed or unbounded charges.** Overshoot is spending above the ceiling. Every synthetic detail keeps **No commercial charge**. A provider-reported detail shows **Provider-reported usage valued at explicit configured rates. Final commercial charge is not established by this report.**

## Responses token measurement and provider provenance

Campaign interpretation (the model reading of a campaign brief into criteria) and supported ranking (the model order of candidate creator accounts) use the installed ledger. This ledger is scope-locked and has one-use admission and settlement. It adds `ProviderOperationAdapter`/`ProviderResult` next to the unchanged synthetic port. A campaign brief is the input record that a marketer writes to start campaign planning: see [Campaign brief](../GLOSSARY.md).

`CostScope.measurement_basis` defaults to synthetic. Default stored documents omit it, so historical configuration and retry identities stay the same. Explicit `provider_reported` scopes are metered and keep `synthetic=false`. They cannot execute through the synthetic adapter. The campaign route also needs provider `openai`, service `responses`, `weighted_token` units and its exact rate version. No browser field gives configuration authority.

The campaign attempt owns a logical reference to a cost operation, without cross-owner SQL foreign keys. It keeps the exact configuration of model, weights and bounds. For criteria, it keeps the link to the human who requested them and to the brief. For ranking, it keeps the link to the actual automation and to the brief. Accounting stores these values:

- the model automation actor and the method
- the scope and the rates
- the finite reservation
- the source-free reported counts: input, output, total, cache-read, cache-write and reasoning.

Its provider entries identify `provider_reported` measurement and provider-usage provenance. `provider_reported` is the usage that the configured endpoint reports. With an endpoint that is not the default address, the report comes from the operator of that endpoint. Prompts, original prose, raw responses and credentials are absent. Provider-reported units at configured rates are **not** independently verified invoices. `commercial_charge` stays unknown. Reads and HTTP pages show these values separately from synthetic measured amounts.

Weights are explicit trusted server configuration. There are no default commercial rates. The model route uses a standard-tier policy (the normal price tier of the provider). Under this policy, cached reads and the other input use their configured weights. In the `verified` contract, cache writes stay an input detail at the price of uncached input. An `operator_declared` contract can have another weight for them. Cached reads are input tokens that the provider gets from its prompt cache, and cache writes are input tokens that it adds to that cache.

The owner counts all reported generated output, also nonvisible formatting and reasoning tokens. Reasoning is an included detail, not an additive charge. Before settlement, the owner validates the counts, the total equality, the cache partitions, the reasoning subset and the finite model bounds. Synthetic fixtures can explicitly declare a different weight policy for cache writes.

These conditions cannot establish final supported usage or rates:

- missing detail
- a model identity that does not match
- a nonfinal or unknown status
- an unsupported terminal status
- a returned tier that does not match.

In these conditions, the owner never settles a partial count as the whole call.

Admission reserves `max_input_tokens × max(input/cache-read/cache-write weights) + max_output_tokens × output_weight` weighted units. Accounting describes only the premise of its generic declared contract for a bounded provider. The exact model verification stays with the configuration of the shared campaign Responses route. For the mark `verified`, provider mode pins the maximum input of the official snapshot. For the mark `operator_declared`, the file gives the maximum input. A configured cap limits the generated output, and truncation is disabled. Simulated mode uses its fake-service declaration, which has a separate label.

One transport invocation occurs after admission commits. No database transaction spans the I/O. Valid final usage also settles interpretations, ranking assessments and knowledge answers that are unusable, refused, incomplete or stale. Invalid or unknown metering keeps the dispatched reservation and fails the expected meter. An HTTP error, redirect, timeout or loss keeps the uncertain consumption. There is no automatic zero, retry or liability expiry, and there is no guarantee about cancellation or billing lag.

The endpoint must report the model name of the request, `service_tier` with the value `default`, and the input, output, total, cached, `cache_write_tokens` and reasoning counts. A response without one of them, or with another model name, gives `meter_failure`, and the call can have a cost. Then each later call of the same cost scope stops with `cost_coverage_unavailable` before the request, until the operator reconciles the usage and recovers the meter.

The scope rule stays the same for each model and each endpoint: provider `openai`, service `responses`, `weighted_token` units and an equal `rate_version`. The product cannot know that a new model has other prices. A model with other rates needs a new cost scope with its own `rate_version` and unit rate.

The human-only `reconcile_usage` and `recover_meter` boundaries accept explicit `measurement_basis='provider_reported'` for a provider scope. Default synthetic attestations cannot settle or recover provider records. Final operator evidence keeps the exact original scope, rate, currency, period, outcome, named liabilities and attestation time. The entry identifies operator-final-report provenance and `synthetic=false`. This is a trusted attestation with `commercial_invoice_verified=false`. It is not an invoice API and not a fabricated independent proof.

Known actuals stay reportable above the admitted bound or ceiling. A bound violation creates a meter failure that has a separate recovery. Final cost settlement alone does not clear meter health. A separate explicit attestation of provider health clears only named failures that are already reconciled.

Replays, conflicts, source-free evidence and the one-use and no-reissue invariants stay the same as for synthetic reconciliation. Reconciliation does not restore a missing interpretation or ranking response, and it does not restore task authority.


## Deferred live source commitments

`DeferredProviderOperationAdapter` and `DeferredProviderResult` compose the installed scope-locked one-use admission without a final usage measurement. The [one live keyword route](source-integrations.md#bounded-live-tiktok-keyword-discovery) binds through `configure_route` with these values:

- provider `brightdata`
- service `tiktok-keyword`
- the provider-reported basis
- `declared-record-bound` units
- a maximum of one declared unit for each HTTP attempt.

The operator supplies the exact rate, version, currency, period and ceiling. The software has no built-in commercial rate. GET attempts for progress or download also get independent conservative commitments. The reason is that the response does not establish a final bill or a free retrieval contract. Thus a result that needed N requests holds N declared units, also if the provider charges for one record. Final evidence from the provider settles the difference.

Admission commits on `TaskExecution.transaction` before I/O. Every response keeps its original dispatched reservation and `awaiting_final_measurement`. The known output count is separate from the billed units. `declared_source_commitment_only` describes the enforcement: the bound status is declared, the billing lag is unknown and zero-overshoot is false. Unknown charges never become zero and never expire.

The installed explicit provider-basis final reconciliation settles exact named liabilities. It keeps the actual overage, the original rates and the operator attestation. It does not restore a lost source response. It does not give the dispatched or settled identity another transport call. Simulated tests establish only the software behavior of reservation and reconciliation. Actual prices, billing bounds and invoices stay external prerequisites.

## Shared declared allowance for one profile field

The optional nickname kind needs an explicit `brightdata-tiktok-profile` binding. The binding goes to the same provider-reported Bright Data `tiktok-keyword` / `declared-record-bound` scope that its primary query route uses. That scope must already exist. The operator selects this shared allowance, which coordinates the primary and secondary commitments. The historical service name does not verify profile billing. A different `brightdata-profile-nickname-http-v1` operation keeps the actual route and method attribution.

Each nickname HTTP attempt gets admission once through `DeferredProviderOperationAdapter`. It keeps its declared one-unit commitment after a response, a 202, a failure or a lost evidence commit. No response count creates billed usage, a verified charge cap or zero cost. A denied or mismatched admission makes no secondary call. Explicit final provider evidence can settle the liability. It cannot restore missing support or authorize a replay.

The independent original limits of the task and the run stay cumulative. See [the task contract](tasks.md#one-missing-profile-nickname).

The profile attempt is the detail step of an [acquisition plan](tasks.md#acquisition-plans). The plan stores the operation ID and the declared units, and no amount of money. A refused admission stops the step with the class `monetary_refusal`. An operation that has a dispatch record and no known response stops it with `response_unknown`. Two tasks with one target that run at the same time can each pay for one request. The ceiling of this scope bounds the spend.

The kinds `profile_metrics` and `post_history` (S28) need an explicit `brightdata-tiktok-detail` binding with `max_units=10`. The binding goes to the same scope as the binding of the primary query route, else the step stops with `shared_cost_configuration_required`. One request is one deferred operation with the method `brightdata-tiktok-detail-http-v1`. Its commitment is one unit for each requested record: 1 unit for `profile_metrics` and up to 10 units for `post_history`. The count of returned rows does not change the commitment, and the final charge is unknown until an explicit final reconciliation. Two tasks with one target can each make this commitment.

No rollback to a build before S28 is possible after the first binding of `brightdata-tiktok-detail`. The migration of such a build permits 10 units only for `x-recent-search`. It stops on the stored binding and changes no row.

The independent semantic-monitoring caller uses the same concrete Responses route and the same one-use admission and settlement. Semantic monitoring is a model-based check of the meaning of recent posts. Its cost operation records the human monitoring operator who started it, the selected method version (`bounded-quality-controversy-live-page-v1` in the product; `bounded-quality-controversy-v1` when the argument is omitted), the configured scope and rates, and the final token usage. The assessment labels the automated authorship of positions separately.

Its trusted full-input policy guard runs after the contention for shared accounting. The guard keeps the lock on the recent evidence until the dispatch commit. Invalid or incomplete output can settle real consumption. A lost response or a meter failure keeps the liability, without a usable alert (a retained notification about an anomaly) and without a silent reissue. [Semantic monitoring](monitoring.md#bounded-provisional-quality-controversy-assessments) owns the support of the assessment and the alert. Accounting has no cache of prompts or source values.

The semantic shift caller (S24) uses the same route, admission and settlement. Its operation request is `semantic-shift:` followed by the assessment ID. Its cost actor is the human monitoring operator who started the assessment; no automation starts it, and the runtime has no shift component. The operation records the selected method version (`coded-negative-share-shift-live-page-v1` in the product; `coded-negative-share-shift-v1` when the argument is omitted). One assessment makes at most one model call for a pair, a method and a model configuration, and no status gives a second call. A cost refusal gives `blocked` with the code of the cost owner and no liability.

The email channel (S29) starts no cost operation. The system records no charge of a mail server. A `scope_id` on `routes.email` blocks the channel with `channel_cost_accounting_uninstalled`, so no email leaves without the accounting that the file asks for.

The minimum route output bound for a pair of 40 captures is `max_output_tokens` 4,000 and `max_response_bytes` 200,000. The token value is an estimate of 100 tokens for each judgment with a short quote, not a measurement. Each valid answer in compact JSON fits in 200,000 bytes. An oversize answer is not a valid result: an answer larger than `max_response_bytes` ends `meter_failure`, and the liability stays and the cost owner stops metered dispatch of the scope. An answer cut by `max_output_tokens` ends `incomplete`, and the usage settles. [Semantic shift](monitoring.md#provisional-semantic-shift-with-a-baseline) owns the support of the assessment and the alert.

## Official X recent-search commitments

The immutable route binding `x-recent-search` needs `max_units=10`, provider `x`, service `recent-search`, the provider-reported basis and `declared-post-bound` units. The fixture binding and the bindings `brightdata-tiktok-keyword` and `brightdata-tiktok-profile` keep their one-unit contracts. The binding `brightdata-tiktok-detail` also has `max_units=10`, with the unit `declared-record-bound`. The exact rate, version, currency, period and shared ceiling are explicit operator inputs. The [periodic monitoring worker](monitoring.md#gated-periodic-live-recent-x) supplies an equivalent stable occurrence operation, not a KB task and attempt. Its original automation actor, request and method stay after a worker handoff. The owner keeps the actual dispatcher separately.

`DeferredProviderOperationAdapter` reserves the whole ten-post page on the actual polling ownership session before HTTPS. After scope contention, the route validates the current topic authority and the process and retention permission again in `dispatch_guard`. A monitoring topic is a configured subject that the monitoring worker polls: see [Monitoring topic](../GLOSSARY.md). A refusal creates no dispatch liability.

Returned resource counts are source usage evidence. They are not a verified final bill or rate. They also do not prove that the provider applied its soft daily deduplication (a provider practice, without a guarantee, that does not charge again for a resource returned on the same day). Every attempted response keeps its declared commitment, and unknown is not zero. Reads label the enforcement `declared_source_commitment_only`, with billing lag unknown and no zero-overshoot guarantee.

The installed explicit provider-basis `reconcile_usage` and the separate `recover_meter` settle named liabilities and recover meter health. They keep their original rate and audit invariants. Final zero evidence can settle a failure that has no charge. A timeout or an error cannot. Reconciliation never restores the response and never reopens a dispatched polling identity. This feature adds no billing API call, no automatic write-off and no source-use permission.

## Task lineage attribution read

`UsageAccounting.task_operations(task_id, actor)` returns the newest 100 operations that the workspace owns for one exact normalized task UUID. The result has `limit`, `truncated` and explicit `recorded_attribution_only`/`unknown` coverage. It uses the immutable accounting attribution that already exists. Reads need no task resolver and no task import. Operation details keep their original actual, forecast, commitment and uncertainty entries, provenance and accounting limits.

The [task lineage projection](tasks.md#read-only-task-pipeline-lineage) composes this public port with reads of tasks, sources and publications. Absent or truncated attribution does not establish zero cost or complete billing coverage. This read creates no second accounting store and no aggregate across different scopes.

## Configuration prerequisite reads

`UsageAccounting.scope(scope_id, actor)` returns one immutable configuration for a scope of the workspace, with its attribution. It creates no operation, control or entry. The shared [pilot readiness](development.md#validated-pilot-configuration) combines this public read with `route_control` and `allowance`. Then it emits fixed prerequisite reasons, not scope records or provider receipts. The model configuration must match the measurement basis, unit and rate version of the scope. Provider route bindings and the shared keyword/profile scope stay immutable accounting configuration that the operator owns. A file load cannot create or replace them.
