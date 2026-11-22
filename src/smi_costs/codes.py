"""Cost reason-code registry: every code that `smi_costs` emits, defined once.

Constants are plain `str` values; sets are `frozenset`s built from them. Consumers
import the constants or the named subsets. This module imports nothing.
"""

AWAITING_FINAL_MEASUREMENT = 'awaiting_final_measurement'
COST_ACCOUNTING_PERIOD_INACTIVE = 'cost_accounting_period_inactive'
COST_ADMISSION_CONFLICT = 'cost_admission_conflict'
COST_ALLOWANCE_EXHAUSTED = 'cost_allowance_exhausted'
COST_CEILING_SCOPE_MISMATCH = 'cost_ceiling_scope_mismatch'
COST_CONTROL_MISSING = 'cost_control_missing'
COST_COVERAGE_UNAVAILABLE = 'cost_coverage_unavailable'
COST_CURRENCY_MISMATCH = 'cost_currency_mismatch'
COST_MEASUREMENT_BASIS_MISMATCH = 'cost_measurement_basis_mismatch'
COST_MEASUREMENT_CONFLICT = 'cost_measurement_conflict'
COST_MEASUREMENT_OUTSIDE_PERIOD = 'cost_measurement_outside_period'
COST_METER_FAILURE_ALREADY_RECOVERED = 'cost_meter_failure_already_recovered'
COST_METER_FAILURE_UNRECONCILED = 'cost_meter_failure_unreconciled'
COST_METER_RECOVERY_CONFLICT = 'cost_meter_recovery_conflict'
COST_OPERATION_ALREADY_EXECUTED = 'cost_operation_already_executed'
COST_OPERATION_CONFLICT = 'cost_operation_conflict'
COST_OPERATION_IN_FLIGHT_OR_UNCERTAIN = 'cost_operation_in_flight_or_uncertain'
COST_OPERATION_NOT_FOUND = 'cost_operation_not_found'
COST_RATE_VERSION_MISMATCH = 'cost_rate_version_mismatch'
COST_RECONCILIATION_CONFLICT = 'cost_reconciliation_conflict'
COST_RECONCILIATION_TARGET_NOT_OUTSTANDING = 'cost_reconciliation_target_not_outstanding'
COST_ROUTE_CONFLICT = 'cost_route_conflict'
COST_SCOPE_CONFLICT = 'cost_scope_conflict'
COST_SCOPE_NOT_FOUND = 'cost_scope_not_found'
COST_SCOPE_NOT_METERED = 'cost_scope_not_metered'
COST_SCOPE_PAUSED = 'cost_scope_paused'
COST_TASK_ATTEMPT_REQUIRED = 'cost_task_attempt_required'
COST_TASK_ATTRIBUTION_NOT_FOUND = 'cost_task_attribution_not_found'
COST_TASK_RESOLVER_UNCONFIGURED = 'cost_task_resolver_unconfigured'
FORECAST_SCOPE_HAS_METER = 'forecast_scope_has_meter'
INVALID_COST_ASSUMPTIONS = 'invalid_cost_assumptions'
INVALID_COST_CLASSIFICATION = 'invalid_cost_classification'
INVALID_COST_CURRENCY = 'invalid_cost_currency'
INVALID_COST_DECIMAL = 'invalid_cost_decimal'
INVALID_COST_EVIDENCE_ID = 'invalid_cost_evidence_id'
INVALID_COST_FINAL_OUTCOME = 'invalid_cost_final_outcome'
INVALID_COST_MEASUREMENT_BASIS = 'invalid_cost_measurement_basis'
INVALID_COST_MEASUREMENT_ID = 'invalid_cost_measurement_id'
INVALID_COST_METHOD = 'invalid_cost_method'
INVALID_COST_PAUSE = 'invalid_cost_pause'
INVALID_COST_PERIOD = 'invalid_cost_period'
INVALID_COST_PROVENANCE = 'invalid_cost_provenance'
INVALID_COST_PROVIDER = 'invalid_cost_provider'
INVALID_COST_RATE_VERSION = 'invalid_cost_rate_version'
INVALID_COST_REASON = 'invalid_cost_reason'
INVALID_COST_RECONCILIATION_ID = 'invalid_cost_reconciliation_id'
INVALID_COST_RECONCILIATION_TARGETS = 'invalid_cost_reconciliation_targets'
INVALID_COST_RECONCILIATION_TIME = 'invalid_cost_reconciliation_time'
INVALID_COST_RECOVERY_ID = 'invalid_cost_recovery_id'
INVALID_COST_RECOVERY_TARGETS = 'invalid_cost_recovery_targets'
INVALID_COST_RECOVERY_TIME = 'invalid_cost_recovery_time'
INVALID_COST_REQUEST_ID = 'invalid_cost_request_id'
INVALID_COST_SCOPE_ID = 'invalid_cost_scope_id'
INVALID_COST_SERVICE = 'invalid_cost_service'
INVALID_COST_TIME = 'invalid_cost_time'
INVALID_COST_UNCERTAINTY = 'invalid_cost_uncertainty'
INVALID_COST_UNIT = 'invalid_cost_unit'
INVALID_DISPATCH_GUARD_REASON = 'invalid_dispatch_guard_reason'
PROVIDER_REPORT_REQUIRED = 'provider_report_required'
PROVIDER_SERVICE_BOUND_OR_METER_VIOLATED = 'provider_service_bound_or_meter_violated'
SYNTHETIC_SERVICE_BOUND_VIOLATED = 'synthetic_service_bound_violated'
UNSUPPORTED_COST_ROUTE_CONTRACT = 'unsupported_cost_route_contract'

COST_CODES = frozenset({
    AWAITING_FINAL_MEASUREMENT, COST_ACCOUNTING_PERIOD_INACTIVE, COST_ADMISSION_CONFLICT,
    COST_ALLOWANCE_EXHAUSTED, COST_CEILING_SCOPE_MISMATCH, COST_CONTROL_MISSING, COST_COVERAGE_UNAVAILABLE,
    COST_CURRENCY_MISMATCH, COST_MEASUREMENT_BASIS_MISMATCH, COST_MEASUREMENT_CONFLICT,
    COST_MEASUREMENT_OUTSIDE_PERIOD, COST_METER_FAILURE_ALREADY_RECOVERED, COST_METER_FAILURE_UNRECONCILED,
    COST_METER_RECOVERY_CONFLICT, COST_OPERATION_ALREADY_EXECUTED, COST_OPERATION_CONFLICT,
    COST_OPERATION_IN_FLIGHT_OR_UNCERTAIN, COST_OPERATION_NOT_FOUND, COST_RATE_VERSION_MISMATCH,
    COST_RECONCILIATION_CONFLICT, COST_RECONCILIATION_TARGET_NOT_OUTSTANDING, COST_ROUTE_CONFLICT,
    COST_SCOPE_CONFLICT, COST_SCOPE_NOT_FOUND, COST_SCOPE_NOT_METERED, COST_SCOPE_PAUSED,
    COST_TASK_ATTEMPT_REQUIRED, COST_TASK_ATTRIBUTION_NOT_FOUND, COST_TASK_RESOLVER_UNCONFIGURED,
    FORECAST_SCOPE_HAS_METER, INVALID_COST_ASSUMPTIONS, INVALID_COST_CLASSIFICATION, INVALID_COST_CURRENCY,
    INVALID_COST_DECIMAL, INVALID_COST_EVIDENCE_ID, INVALID_COST_FINAL_OUTCOME,
    INVALID_COST_MEASUREMENT_BASIS, INVALID_COST_MEASUREMENT_ID, INVALID_COST_METHOD, INVALID_COST_PAUSE,
    INVALID_COST_PERIOD, INVALID_COST_PROVENANCE, INVALID_COST_PROVIDER, INVALID_COST_RATE_VERSION,
    INVALID_COST_REASON, INVALID_COST_RECONCILIATION_ID, INVALID_COST_RECONCILIATION_TARGETS,
    INVALID_COST_RECONCILIATION_TIME, INVALID_COST_RECOVERY_ID, INVALID_COST_RECOVERY_TARGETS,
    INVALID_COST_RECOVERY_TIME, INVALID_COST_REQUEST_ID, INVALID_COST_SCOPE_ID, INVALID_COST_SERVICE,
    INVALID_COST_TIME, INVALID_COST_UNCERTAINTY, INVALID_COST_UNIT, INVALID_DISPATCH_GUARD_REASON,
    PROVIDER_REPORT_REQUIRED, PROVIDER_SERVICE_BOUND_OR_METER_VIOLATED, SYNTHETIC_SERVICE_BOUND_VIOLATED,
    UNSUPPORTED_COST_ROUTE_CONTRACT
})

# Admission refusals that a caller can see before any dispatch.
REFUSAL_REASONS = frozenset({
    COST_CONTROL_MISSING, COST_SCOPE_PAUSED, COST_COVERAGE_UNAVAILABLE, COST_ALLOWANCE_EXHAUSTED,
    COST_ACCOUNTING_PERIOD_INACTIVE,
})
# Refusals for an identity that already has a dispatch decision.
PAUSED_REASONS = frozenset({COST_OPERATION_ALREADY_EXECUTED, COST_OPERATION_IN_FLIGHT_OR_UNCERTAIN})
# Service-bound or meter violations that record a meter failure.
METER_FAILURE_REASONS = frozenset({SYNTHETIC_SERVICE_BOUND_VIOLATED, PROVIDER_SERVICE_BOUND_OR_METER_VIOLATED})

# Field of the `contracts.text(value, field)` helper -> its `invalid_cost_<field>` code.
INVALID_COST_FIELDS = {
    'scope_id': INVALID_COST_SCOPE_ID,
    'provider': INVALID_COST_PROVIDER,
    'service': INVALID_COST_SERVICE,
    'unit': INVALID_COST_UNIT,
    'rate_version': INVALID_COST_RATE_VERSION,
    'measurement_id': INVALID_COST_MEASUREMENT_ID,
    'recovery_id': INVALID_COST_RECOVERY_ID,
    'provenance': INVALID_COST_PROVENANCE,
    'evidence_id': INVALID_COST_EVIDENCE_ID,
    'reconciliation_id': INVALID_COST_RECONCILIATION_ID,
    'request_id': INVALID_COST_REQUEST_ID,
    'method': INVALID_COST_METHOD,
    'assumptions': INVALID_COST_ASSUMPTIONS,
    'reason': INVALID_COST_REASON,
}
