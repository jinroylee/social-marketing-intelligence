"""Recent X polling registry: reason codes and result statuses that `smi_monitoring.polling` emits.

Codes that the recent owner also emits live in `smi_monitoring.recent.codes` only.
`POLLING_STATUSES` is the separate set of polling result statuses; it is not part
of `POLLING_CODES`. Constants are plain `str` values; sets are `frozenset`s.
"""

INVALID_LIVE_X_CREDENTIAL = 'invalid_live_x_credential'
INVALID_LIVE_X_GATE = 'invalid_live_x_gate'
LIVE_X_COST_CONFIGURATION_REQUIRED = 'live_x_cost_configuration_required'
LIVE_X_CREDENTIALS_REQUIRED = 'live_x_credentials_required'
LIVE_X_DISABLED = 'live_x_disabled'
LIVE_X_ELAPSED_LIMIT = 'live_x_elapsed_limit'
LIVE_X_INDEXING_DELAY = 'live_x_indexing_delay'
LIVE_X_INVALID_BODY = 'live_x_invalid_body'
LIVE_X_INVALID_IDENTITY = 'live_x_invalid_identity'
LIVE_X_INVALID_JSON = 'live_x_invalid_json'
LIVE_X_INVALID_METRICS = 'live_x_invalid_metrics'
LIVE_X_INVALID_PAGINATION = 'live_x_invalid_pagination'
LIVE_X_LITERAL_QUERY_REQUIRED = 'live_x_literal_query_required'
LIVE_X_OPERATION_AUTHORIZATION_REQUIRED = 'live_x_operation_authorization_required'
LIVE_X_PARTIAL_ERROR = 'live_x_partial_error'
LIVE_X_PENDING_OR_HTTP_UNCERTAIN = 'live_x_pending_or_http_uncertain'
LIVE_X_RECENT_TIME_LIMIT = 'live_x_recent_time_limit'
LIVE_X_REQUEST_BYTE_LIMIT = 'live_x_request_byte_limit'
LIVE_X_RESPONSE_BYTE_LIMIT = 'live_x_response_byte_limit'
LIVE_X_RESPONSE_RECORD_LIMIT = 'live_x_response_record_limit'
LIVE_X_RESPONSE_UNAVAILABLE = 'live_x_response_unavailable'
LIVE_X_SAVE_DEADLINE = 'live_x_save_deadline'
LIVE_X_SOURCE_COOLDOWN = 'live_x_source_cooldown'
LIVE_X_SOURCE_USE_AUTHORIZATION_REQUIRED = 'live_x_source_use_authorization_required'
LIVE_X_TRANSPORT_UNCERTAIN = 'live_x_transport_uncertain'
LIVE_X_UNAVAILABLE = 'live_x_unavailable'
MONITORING_POLL_ACTIVATION_CONFLICT = 'monitoring_poll_activation_conflict'
MONITORING_POLL_ACTIVATION_LIMIT = 'monitoring_poll_activation_limit'
MONITORING_POLL_ALREADY_ACTIVE = 'monitoring_poll_already_active'
MONITORING_POLL_AUTHORITY_CHANGED = 'monitoring_poll_authority_changed'
MONITORING_POLL_OCCURRENCE_LIMIT = 'monitoring_poll_occurrence_limit'
MONITORING_POLL_REACTIVATION_REQUIRED = 'monitoring_poll_reactivation_required'
MONITORING_POLL_SESSION_LOST = 'monitoring_poll_session_lost'
MONITORING_POLL_WORKER_REQUIRED = 'monitoring_poll_worker_required'

ACTIVATED = 'activated'
BUSY = 'busy'
COLLECTED = 'collected'
DEACTIVATED = 'deactivated'
DISCARDED = 'discarded'
DUPLICATE = 'duplicate'
NOT_DUE = 'not_due'
OWNERSHIP_LOST = 'ownership_lost'
UNCERTAIN = 'uncertain'
WAITING = 'waiting'

POLLING_CODES = frozenset({
    INVALID_LIVE_X_CREDENTIAL, INVALID_LIVE_X_GATE, LIVE_X_COST_CONFIGURATION_REQUIRED,
    LIVE_X_CREDENTIALS_REQUIRED, LIVE_X_DISABLED, LIVE_X_ELAPSED_LIMIT, LIVE_X_INDEXING_DELAY,
    LIVE_X_INVALID_BODY, LIVE_X_INVALID_IDENTITY, LIVE_X_INVALID_JSON, LIVE_X_INVALID_METRICS,
    LIVE_X_INVALID_PAGINATION, LIVE_X_LITERAL_QUERY_REQUIRED, LIVE_X_OPERATION_AUTHORIZATION_REQUIRED,
    LIVE_X_PARTIAL_ERROR, LIVE_X_PENDING_OR_HTTP_UNCERTAIN, LIVE_X_RECENT_TIME_LIMIT,
    LIVE_X_REQUEST_BYTE_LIMIT, LIVE_X_RESPONSE_BYTE_LIMIT, LIVE_X_RESPONSE_RECORD_LIMIT,
    LIVE_X_RESPONSE_UNAVAILABLE, LIVE_X_SAVE_DEADLINE, LIVE_X_SOURCE_COOLDOWN,
    LIVE_X_SOURCE_USE_AUTHORIZATION_REQUIRED, LIVE_X_TRANSPORT_UNCERTAIN, LIVE_X_UNAVAILABLE,
    MONITORING_POLL_ACTIVATION_CONFLICT, MONITORING_POLL_ACTIVATION_LIMIT, MONITORING_POLL_ALREADY_ACTIVE,
    MONITORING_POLL_AUTHORITY_CHANGED, MONITORING_POLL_OCCURRENCE_LIMIT,
    MONITORING_POLL_REACTIVATION_REQUIRED, MONITORING_POLL_SESSION_LOST, MONITORING_POLL_WORKER_REQUIRED
})

POLLING_STATUSES = frozenset({
    ACTIVATED, DUPLICATE, DEACTIVATED, NOT_DUE, BUSY, WAITING, COLLECTED, UNCERTAIN, DISCARDED, OWNERSHIP_LOST,
})
