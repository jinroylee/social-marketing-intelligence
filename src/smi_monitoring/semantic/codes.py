"""Controversy registry: the statuses, outcomes, reasons, limitations and error codes of `smi_monitoring.semantic`.

A stored reason can also be a cost code, because the metered call stores the refusal of the
cost owner; those codes stay in `smi_costs.codes`. Constants are plain `str` values; sets are
`frozenset`s. A stored value never changes.
"""

from smi_costs import codes as cost_codes

BLOCKED = 'blocked'
IN_PROGRESS = 'in_progress'
INCOMPLETE = 'incomplete'
INVALID = 'invalid'
METER_FAILURE = 'meter_failure'
NOT_ASSESSABLE = 'not_assessable'
STALE = 'stale'
SUCCEEDED = 'succeeded'
TRANSPORT_UNCERTAIN = 'transport_uncertain'

POSSIBLE_CONTROVERSY = 'possible_controversy'
NO_SIGNAL = 'no_signal'

COLLECTION_INCOMPLETE = 'collection_incomplete'
COLLECTION_SATURATED = 'collection_saturated'
METHOD_VERSION_UNSUPPORTED = 'method_version_unsupported'
MODEL_INPUT_CAPTURE_LIMIT_EXCEEDED = 'model_input_capture_limit_exceeded'
NO_RECENT_TEXT = 'no_recent_text'
SEMANTIC_INPUT_SUPPORT_UNAVAILABLE = 'semantic_input_support_unavailable'
SOURCE_SUPPORT_UNAVAILABLE = 'source_support_unavailable'

MODEL_CREDENTIAL_UNAVAILABLE = 'model_credential_unavailable'
MODEL_LIVE_DISABLED = 'model_live_disabled'
MODEL_OUTPUT_INVALID_OR_UNSUPPORTED = 'model_output_invalid_or_unsupported'
MODEL_RESPONSE_INCOMPLETE = 'model_response_incomplete'
MODEL_ROUTE_UNAVAILABLE = 'model_route_unavailable'
MODEL_TRANSPORT_CLASSIFICATION_MISMATCH = 'model_transport_classification_mismatch'
MODEL_TRANSPORT_OUTCOME_UNKNOWN = 'model_transport_outcome_unknown'
SEMANTIC_CONTEXT_BOUND_EXCEEDED = 'semantic_context_bound_exceeded'
SEMANTIC_INPUT_SUPPORT_CHANGED = 'semantic_input_support_changed'
SEMANTIC_SUPPORT_CHANGED_BEFORE_DISPATCH = 'semantic_support_changed_before_dispatch'

CONTROVERSY_THRESHOLD_UNCONFIGURED = 'controversy_threshold_unconfigured'
INVALID_CONTROVERSY_THRESHOLD = 'invalid_controversy_threshold'
INVALID_MONITORING_WINDOW_ID = 'invalid_monitoring_window_id'
INVALID_SEMANTIC_REQUEST = 'invalid_semantic_request'
MONITORING_SEMANTIC_ALERT_NOT_FOUND = 'monitoring_semantic_alert_not_found'
MONITORING_SEMANTIC_ASSESSMENT_LIMIT = 'monitoring_semantic_assessment_limit'
MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND = 'monitoring_semantic_assessment_not_found'
MONITORING_SEMANTIC_REQUEST_LIMIT = 'monitoring_semantic_request_limit'
SEMANTIC_REQUEST_CONFLICT = 'semantic_request_conflict'
UNSUPPORTED_CONTROVERSY_METHOD_VERSION = 'unsupported_controversy_method_version'

# The two versions of the coded negative share shift method of `shift/` (S24). The literals live
# here so that no other source file holds them; `shift/codes.py` re-exports them.
SHIFT_METHOD_VERSION = 'coded-negative-share-shift-v1'
SHIFT_LIVE_PAGE_VERSION = 'coded-negative-share-shift-live-page-v1'

# The limits of the method itself, on every assessment.
METHOD_LIMITATIONS = (
    'provisional_automated_interpretation', 'semantic_entailment_not_verified', 'no_baseline_no_change_claim',
    'not_complete_market_coverage', 'source_claims_not_independent_verification',
    'no_external_search_or_scope_authority', 'positions_need_not_address_same_proposition',
    'language_and_usefulness_not_human_validated')
# Refusals of the shared Responses transport (`smi_campaigns.responses`) that the claim stores.
TRANSPORT_REASONS = frozenset({
    'model_bounds_invalid', 'model_configuration_invalid', 'model_execution_mode_invalid',
    'model_measurement_policy_unavailable', 'model_rate_classification_unavailable', 'model_rates_invalid',
    'model_request_bound_exceeded', 'model_response_bound_exceeded', 'model_usage_invalid',
    'model_verified_bounds_unavailable'})

CONTROVERSY_STATUSES = frozenset({
    BLOCKED, IN_PROGRESS, INCOMPLETE, INVALID, METER_FAILURE, NOT_ASSESSABLE, STALE, SUCCEEDED, TRANSPORT_UNCERTAIN})
CONTROVERSY_OUTCOMES = frozenset({POSSIBLE_CONTROVERSY, NO_SIGNAL, NOT_ASSESSABLE})
CONTROVERSY_LIMITATIONS = frozenset({
    *METHOD_LIMITATIONS, COLLECTION_INCOMPLETE, COLLECTION_SATURATED, METHOD_VERSION_UNSUPPORTED,
    MODEL_INPUT_CAPTURE_LIMIT_EXCEEDED, NO_RECENT_TEXT, SEMANTIC_INPUT_SUPPORT_UNAVAILABLE, SOURCE_SUPPORT_UNAVAILABLE})
CONTROVERSY_REASONS = TRANSPORT_REASONS | cost_codes.COST_CODES | {
    COLLECTION_INCOMPLETE, COLLECTION_SATURATED, MODEL_CREDENTIAL_UNAVAILABLE, MODEL_INPUT_CAPTURE_LIMIT_EXCEEDED,
    MODEL_LIVE_DISABLED, MODEL_OUTPUT_INVALID_OR_UNSUPPORTED, MODEL_RESPONSE_INCOMPLETE, MODEL_ROUTE_UNAVAILABLE,
    MODEL_TRANSPORT_CLASSIFICATION_MISMATCH, MODEL_TRANSPORT_OUTCOME_UNKNOWN, NO_RECENT_TEXT,
    SEMANTIC_CONTEXT_BOUND_EXCEEDED, SEMANTIC_INPUT_SUPPORT_CHANGED, SEMANTIC_SUPPORT_CHANGED_BEFORE_DISPATCH,
    SOURCE_SUPPORT_UNAVAILABLE}
CONTROVERSY_CODES = frozenset({
    CONTROVERSY_THRESHOLD_UNCONFIGURED, INVALID_CONTROVERSY_THRESHOLD, INVALID_MONITORING_WINDOW_ID,
    INVALID_SEMANTIC_REQUEST, MODEL_CREDENTIAL_UNAVAILABLE, MODEL_LIVE_DISABLED, MODEL_ROUTE_UNAVAILABLE,
    MODEL_TRANSPORT_CLASSIFICATION_MISMATCH, MONITORING_SEMANTIC_ALERT_NOT_FOUND, MONITORING_SEMANTIC_ASSESSMENT_LIMIT,
    MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND, MONITORING_SEMANTIC_REQUEST_LIMIT, SEMANTIC_REQUEST_CONFLICT,
    UNSUPPORTED_CONTROVERSY_METHOD_VERSION})
