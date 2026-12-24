"""History registry: the closed sets that `smi_monitoring.history` gives for intervals, points and metrics.

Constants are plain `str` values; sets are `frozenset`s. Nothing here is stored.
"""

from smi_monitoring.semantic.codes import METHOD_VERSION_UNSUPPORTED

COLLECTED = 'collected'
PARTIAL = 'partial'
MISSING = 'missing'
NOT_SCHEDULED = 'not_scheduled'
UNAVAILABLE = 'unavailable'

PARTIAL_COLLECTION = 'partial_collection'
COLLECTION_MISSING = 'collection_missing'
ATTEMPT_WAITING = 'attempt_waiting'
ATTEMPT_DISPATCHED = 'attempt_dispatched'
ATTEMPT_UNCERTAIN = 'attempt_uncertain'
ATTEMPT_DISCARDED = 'attempt_discarded'
ATTEMPT_STATE_UNREADABLE = 'attempt_state_unreadable'
DUE_NOT_ATTEMPTED = 'due_not_attempted'
STOP_TIME_NOT_RECORDED = 'stop_time_not_recorded'
NO_ACTIVE_SCHEDULE = 'no_active_schedule'
SUPPORT_UNAVAILABLE = 'support_unavailable'
WINDOW_UNREADABLE = 'window_unreadable'

NOT_ASSESSED = 'not_assessed'
ASSESSMENT_NOT_USABLE = 'assessment_not_usable'
POINT_UNREADABLE = 'point_unreadable'

AVAILABLE = 'available'
WITHHELD = 'withheld'
COMPARISON_NOT_ASSESSABLE = 'not_assessable'
METHOD_NOT_INSTALLED = 'method_not_installed'

EXACT = 'exact'
LOWER_BOUND = 'lower_bound'
SYNTHETIC_SAMPLE = 'synthetic_sample'
LIVE_PAGE_SAMPLE = 'live_page_sample'

INVALID_MONITORING_CURSOR = 'invalid_monitoring_cursor'
INVALID_MONITORING_METRIC = 'invalid_monitoring_metric'

HISTORY_STATUSES = frozenset({COLLECTED, PARTIAL, MISSING, NOT_SCHEDULED, UNAVAILABLE})
HISTORY_REASONS = frozenset({
    PARTIAL_COLLECTION, COLLECTION_MISSING, ATTEMPT_WAITING, ATTEMPT_DISPATCHED, ATTEMPT_UNCERTAIN, ATTEMPT_DISCARDED,
    ATTEMPT_STATE_UNREADABLE, DUE_NOT_ATTEMPTED, STOP_TIME_NOT_RECORDED, NO_ACTIVE_SCHEDULE, SUPPORT_UNAVAILABLE, WINDOW_UNREADABLE})
POINT_REASONS = frozenset({
    SUPPORT_UNAVAILABLE, WINDOW_UNREADABLE, COLLECTION_MISSING, NOT_ASSESSED, ASSESSMENT_NOT_USABLE, METHOD_VERSION_UNSUPPORTED,
    POINT_UNREADABLE})
COMPARISON_STATES = frozenset({NOT_ASSESSED, AVAILABLE, COMPARISON_NOT_ASSESSABLE, WITHHELD})
METRIC_STATES = frozenset({AVAILABLE, UNAVAILABLE})
BOUNDS = frozenset({EXACT, LOWER_BOUND})
UNITS = frozenset({'posts', 'likes', 'percent'})
SAMPLE_KINDS = frozenset({SYNTHETIC_SAMPLE, LIVE_PAGE_SAMPLE})
HISTORY_CODES = frozenset({INVALID_MONITORING_CURSOR, INVALID_MONITORING_METRIC})
