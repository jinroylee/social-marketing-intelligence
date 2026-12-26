"""Engagement registry: the outcomes, limitations and error codes that `smi_monitoring.engagement` writes or raises (S23).

The owner reuses the three volume outcomes, the inherited volume limitations and the generic volume
refusals. This module defines only the new strings and takes each reused string from the volume
registry. Constants are plain `str` values; sets are `frozenset`s. A stored value never changes.
"""

from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.recent import codes as recent_codes

SIGNIFICANT_CHANGE = volume_codes.SIGNIFICANT_CHANGE
NO_CHANGE = volume_codes.NO_CHANGE
NOT_ASSESSABLE = volume_codes.NOT_ASSESSABLE

# Window limitations of AC3 that are new in S23.
AGE_TOLERANCE_EXCEEDS_CADENCE = 'age_tolerance_exceeds_cadence'
ENGAGEMENT_SAMPLE_BELOW_MINIMUM = 'engagement_sample_below_minimum'
MEASUREMENT_TIME_UNKNOWN = 'measurement_time_unknown'
METRIC_CAPABILITY_ABSENT = 'metric_capability_absent'
METRIC_VALUE_MISSING = 'metric_value_missing'
# The read limitation of AC6: the current input digest is not the stored one.
ASSESSMENT_INPUT_CHANGED = 'assessment_input_changed'

# Inherited limitations that this owner writes with their installed meaning.
BASELINE_MISSING = volume_codes.BASELINE_MISSING
COLLECTION_INCOMPLETE = volume_codes.COLLECTION_INCOMPLETE
COLLECTION_SATURATED = volume_codes.COLLECTION_SATURATED
METHOD_VERSION_UNSUPPORTED = volume_codes.METHOD_VERSION_UNSUPPORTED
SOURCE_SUPPORT_UNAVAILABLE = volume_codes.SOURCE_SUPPORT_UNAVAILABLE

# The window-level codes of AC3; a history point is null with `assessment_not_usable` when one applies (AC10).
WINDOW_LIMITATIONS = frozenset({
    SOURCE_SUPPORT_UNAVAILABLE, COLLECTION_INCOMPLETE, COLLECTION_SATURATED, MEASUREMENT_TIME_UNKNOWN, METRIC_CAPABILITY_ABSENT,
    AGE_TOLERANCE_EXCEEDS_CADENCE, METRIC_VALUE_MISSING, ENGAGEMENT_SAMPLE_BELOW_MINIMUM})
# Every limitation code that this owner writes or reads out. The pair codes come from the shared comparability rule.
ENGAGEMENT_LIMITATIONS = frozenset({
    *WINDOW_LIMITATIONS, ASSESSMENT_INPUT_CHANGED, BASELINE_MISSING, METHOD_VERSION_UNSUPPORTED,
    volume_codes.NATIVE_PUBLICATION_INCOMPARABLE, volume_codes.TOPIC_INCOMPARABLE, volume_codes.WINDOWS_INCOMPARABLE,
    *volume_codes.CONFIGURATION_INCOMPARABLE.values(), *volume_codes.ACQUISITION_INCOMPARABLE.values(),
    *volume_codes.ACQUISITION_UNRECORDED.values()})

ENGAGEMENT_DEFINITION_UNCONFIGURED = 'engagement_definition_unconfigured'
INVALID_ENGAGEMENT_DEFINITION = 'invalid_engagement_definition'
UNSUPPORTED_ENGAGEMENT_METHOD_VERSION = 'unsupported_engagement_method_version'

# The `EvidenceError` codes that `EngagementAlerts.assess` can raise; the runtime stores each as an item reason (AC8, G24).
ENGAGEMENT_ASSESS_REFUSAL_CODES = frozenset({
    ENGAGEMENT_DEFINITION_UNCONFIGURED, recent_codes.MONITORING_OPERATOR_REQUIRED, recent_codes.MONITORING_WINDOW_NOT_FOUND,
    volume_codes.DETECTION_REQUEST_CONFLICT, volume_codes.INVALID_DETECTION_REQUEST, volume_codes.INVALID_MONITORING_WINDOW_ID,
    volume_codes.MONITORING_ASSESSMENT_LIMIT, volume_codes.MONITORING_ASSESSMENT_NOT_FOUND, volume_codes.MONITORING_DETECTION_REQUEST_LIMIT})
# Every error code of this owner: the assess refusals, the read refusals and the construction refusals.
ENGAGEMENT_CODES = frozenset({
    *ENGAGEMENT_ASSESS_REFUSAL_CODES, volume_codes.MONITORING_ALERT_NOT_FOUND, INVALID_ENGAGEMENT_DEFINITION,
    UNSUPPORTED_ENGAGEMENT_METHOD_VERSION})
