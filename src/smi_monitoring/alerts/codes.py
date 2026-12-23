"""Volume registry: the outcomes, limitations and error codes that `smi_monitoring.alerts` writes or raises.

Constants are plain `str` values; sets are `frozenset`s. A stored value never changes.
"""

SIGNIFICANT_CHANGE = 'significant_change'
NO_CHANGE = 'no_change'
NOT_ASSESSABLE = 'not_assessable'

BASELINE_BELOW_MINIMUM = 'baseline_below_minimum'
BASELINE_MISSING = 'baseline_missing'
COLLECTION_INCOMPLETE = 'collection_incomplete'
COLLECTION_SATURATED = 'collection_saturated'
METHOD_VERSION_UNSUPPORTED = 'method_version_unsupported'
NATIVE_PUBLICATION_INCOMPARABLE = 'native_publication_incomparable'
SOURCE_SUPPORT_UNAVAILABLE = 'source_support_unavailable'
TOPIC_INCOMPARABLE = 'topic_incomparable'
WINDOWS_INCOMPARABLE = 'windows_incomparable'
# One code for each compared setting and each compared acquisition field.
CONFIGURATION_INCOMPARABLE = {
    'query': 'query_incomparable', 'cadence_minutes': 'cadence_minutes_incomparable',
    'max_records': 'max_records_incomparable', 'source_policy_id': 'source_policy_id_incomparable'}
ACQUISITION_INCOMPARABLE = {
    'route': 'route_incomparable', 'version': 'version_incomparable', 'synthetic': 'synthetic_incomparable',
    'sampling': 'sampling_incomparable', 'max_records': 'max_records_incomparable'}
ACQUISITION_UNRECORDED = {
    'route': 'route_unrecorded', 'version': 'version_unrecorded', 'synthetic': 'synthetic_unrecorded',
    'sampling': 'sampling_unrecorded', 'max_records': 'max_records_unrecorded'}

DETECTION_REQUEST_CONFLICT = 'detection_request_conflict'
INVALID_DETECTION_REQUEST = 'invalid_detection_request'
INVALID_MONITORING_WINDOW_ID = 'invalid_monitoring_window_id'
INVALID_VOLUME_THRESHOLD = 'invalid_volume_threshold'
MONITORING_ALERT_NOT_FOUND = 'monitoring_alert_not_found'
MONITORING_ASSESSMENT_LIMIT = 'monitoring_assessment_limit'
MONITORING_ASSESSMENT_NOT_FOUND = 'monitoring_assessment_not_found'
MONITORING_DETECTION_REQUEST_LIMIT = 'monitoring_detection_request_limit'
UNSUPPORTED_VOLUME_METHOD_VERSION = 'unsupported_volume_method_version'
VOLUME_THRESHOLD_UNCONFIGURED = 'volume_threshold_unconfigured'

VOLUME_OUTCOMES = frozenset({SIGNIFICANT_CHANGE, NO_CHANGE, NOT_ASSESSABLE})
VOLUME_LIMITATIONS = frozenset({
    BASELINE_BELOW_MINIMUM, BASELINE_MISSING, COLLECTION_INCOMPLETE, COLLECTION_SATURATED, METHOD_VERSION_UNSUPPORTED,
    NATIVE_PUBLICATION_INCOMPARABLE, SOURCE_SUPPORT_UNAVAILABLE, TOPIC_INCOMPARABLE, WINDOWS_INCOMPARABLE,
    *CONFIGURATION_INCOMPARABLE.values(), *ACQUISITION_INCOMPARABLE.values(), *ACQUISITION_UNRECORDED.values()})
VOLUME_CODES = frozenset({
    DETECTION_REQUEST_CONFLICT, INVALID_DETECTION_REQUEST, INVALID_MONITORING_WINDOW_ID, INVALID_VOLUME_THRESHOLD,
    MONITORING_ALERT_NOT_FOUND, MONITORING_ASSESSMENT_LIMIT, MONITORING_ASSESSMENT_NOT_FOUND,
    MONITORING_DETECTION_REQUEST_LIMIT, UNSUPPORTED_VOLUME_METHOD_VERSION, VOLUME_THRESHOLD_UNCONFIGURED})
