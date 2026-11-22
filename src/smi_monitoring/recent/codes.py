"""Recent X reason-code registry: every code that `smi_monitoring.recent` emits, defined once.

The polling owner emits four of these codes too and imports them from here.
Constants are plain `str` values; the set is a `frozenset` built from them.
"""

INVALID_EVIDENCE_PURPOSE = 'invalid_evidence_purpose'
INVALID_MONITORING_TOPIC = 'invalid_monitoring_topic'
INVALID_MONITORING_TOPIC_CADENCE_MINUTES = 'invalid_monitoring_topic_cadence_minutes'
INVALID_MONITORING_TOPIC_KEY = 'invalid_monitoring_topic_key'
INVALID_MONITORING_TOPIC_MAX_RECORDS = 'invalid_monitoring_topic_max_records'
INVALID_MONITORING_TOPIC_QUERY = 'invalid_monitoring_topic_query'
INVALID_MONITORING_TOPIC_RETENTION_HOURS = 'invalid_monitoring_topic_retention_hours'
INVALID_MONITORING_TOPIC_WINDOW_MINUTES = 'invalid_monitoring_topic_window_minutes'
INVALID_RECENT_X_CAPACITY = 'invalid_recent_x_capacity'
INVALID_RECENT_X_CAPTURE_ID = 'invalid_recent_x_capture_id'
INVALID_RECENT_X_COVERAGE = 'invalid_recent_x_coverage'
INVALID_RECENT_X_FIXTURE = 'invalid_recent_x_fixture'
INVALID_RECENT_X_METRICS = 'invalid_recent_x_metrics'
INVALID_RECENT_X_NATIVE_ID = 'invalid_recent_x_native_id'
INVALID_RECENT_X_PAGE = 'invalid_recent_x_page'
INVALID_RECENT_X_POLICY = 'invalid_recent_x_policy'
INVALID_RECENT_X_RECORD = 'invalid_recent_x_record'
INVALID_RECENT_X_REQUEST = 'invalid_recent_x_request'
INVALID_RECENT_X_SOURCE_TIME = 'invalid_recent_x_source_time'
INVALID_RECENT_X_TEXT = 'invalid_recent_x_text'
INVALID_RECENT_X_TIME = 'invalid_recent_x_time'
INVALID_RECENT_X_VERSION = 'invalid_recent_x_version'
INVALID_RECENT_X_WINDOW = 'invalid_recent_x_window'
MONITORING_OPERATOR_REQUIRED = 'monitoring_operator_required'
MONITORING_SOURCE_POLICY_NOT_FOUND = 'monitoring_source_policy_not_found'
MONITORING_TOPIC_LIMIT = 'monitoring_topic_limit'
MONITORING_TOPIC_NOT_FOUND = 'monitoring_topic_not_found'
MONITORING_TOPIC_REQUEST_CONFLICT = 'monitoring_topic_request_conflict'
MONITORING_TOPIC_REVISION_LIMIT = 'monitoring_topic_revision_limit'
MONITORING_TOPIC_VERSION_CONFLICT = 'monitoring_topic_version_conflict'
MONITORING_WINDOW_NOT_FOUND = 'monitoring_window_not_found'
RECENT_X_CAPTURE_CONFLICT = 'recent_x_capture_conflict'
RECENT_X_COLLECTION_NOT_PERMITTED = 'recent_x_collection_not_permitted'
RECENT_X_FILE_LIMIT = 'recent_x_file_limit'
RECENT_X_FILE_RECORD_LIMIT = 'recent_x_file_record_limit'
RECENT_X_FIXTURE_UNAVAILABLE = 'recent_x_fixture_unavailable'
RECENT_X_OBSERVATION_LIMIT = 'recent_x_observation_limit'
RECENT_X_OBSERVATION_NOT_FOUND = 'recent_x_observation_not_found'
RECENT_X_POLICY_LIMIT = 'recent_x_policy_limit'
RECENT_X_POLICY_VERSION_CONFLICT = 'recent_x_policy_version_conflict'
RECENT_X_ROUTE_UNAVAILABLE = 'recent_x_route_unavailable'
RECENT_X_TIMEZONE_REQUIRED = 'recent_x_timezone_required'
RECENT_X_WINDOW_LIMIT = 'recent_x_window_limit'
RECENT_X_WITHDRAWAL_LIMIT = 'recent_x_withdrawal_limit'

RECENT_X_CODES = frozenset({
    INVALID_EVIDENCE_PURPOSE, INVALID_MONITORING_TOPIC, INVALID_MONITORING_TOPIC_CADENCE_MINUTES,
    INVALID_MONITORING_TOPIC_KEY, INVALID_MONITORING_TOPIC_MAX_RECORDS, INVALID_MONITORING_TOPIC_QUERY,
    INVALID_MONITORING_TOPIC_RETENTION_HOURS, INVALID_MONITORING_TOPIC_WINDOW_MINUTES,
    INVALID_RECENT_X_CAPACITY, INVALID_RECENT_X_CAPTURE_ID, INVALID_RECENT_X_COVERAGE,
    INVALID_RECENT_X_FIXTURE, INVALID_RECENT_X_METRICS, INVALID_RECENT_X_NATIVE_ID, INVALID_RECENT_X_PAGE,
    INVALID_RECENT_X_POLICY, INVALID_RECENT_X_RECORD, INVALID_RECENT_X_REQUEST, INVALID_RECENT_X_SOURCE_TIME,
    INVALID_RECENT_X_TEXT, INVALID_RECENT_X_TIME, INVALID_RECENT_X_VERSION, INVALID_RECENT_X_WINDOW,
    MONITORING_OPERATOR_REQUIRED, MONITORING_SOURCE_POLICY_NOT_FOUND, MONITORING_TOPIC_LIMIT,
    MONITORING_TOPIC_NOT_FOUND, MONITORING_TOPIC_REQUEST_CONFLICT, MONITORING_TOPIC_REVISION_LIMIT,
    MONITORING_TOPIC_VERSION_CONFLICT, MONITORING_WINDOW_NOT_FOUND, RECENT_X_CAPTURE_CONFLICT,
    RECENT_X_COLLECTION_NOT_PERMITTED, RECENT_X_FILE_LIMIT, RECENT_X_FILE_RECORD_LIMIT,
    RECENT_X_FIXTURE_UNAVAILABLE, RECENT_X_OBSERVATION_LIMIT, RECENT_X_OBSERVATION_NOT_FOUND,
    RECENT_X_POLICY_LIMIT, RECENT_X_POLICY_VERSION_CONFLICT, RECENT_X_ROUTE_UNAVAILABLE,
    RECENT_X_TIMEZONE_REQUIRED, RECENT_X_WINDOW_LIMIT, RECENT_X_WITHDRAWAL_LIMIT
})
