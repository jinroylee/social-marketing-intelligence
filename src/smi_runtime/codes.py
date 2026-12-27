"""Runtime registry: component names, states, task dispositions, reasons and retryable waits.

Every runtime emitter and consumer imports these constants; a stored value outside
the registry reads as ``UNRECOGNIZED`` with ``RUNTIME_REASON_UNRECOGNIZED``.
Constants are plain ``str`` values; sets are ``frozenset``s or ordered tuples.
"""

from smi_costs import codes as cost_codes
from smi_ingestion import codes as wait_codes
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.engagement import codes as engagement_codes
from smi_monitoring.polling import codes as polling_codes
from smi_monitoring.recent import codes as recent_codes
from smi_notifications import codes as notification_codes
from smi_tasks import runnable as eligibility
from smi_tasks.lineage import TASK_FAILURE_CODES

# Components, in the fixed tick order.
SCHEDULE = 'schedule'
TASKS = 'tasks'
POLLING = 'polling'
VOLUME = 'volume'
ENGAGEMENT = 'engagement'
NOTIFICATIONS = 'notifications'
MAINTENANCE = 'maintenance'
COMPONENTS = (SCHEDULE, TASKS, POLLING, VOLUME, ENGAGEMENT, NOTIFICATIONS, MAINTENANCE)

# Restart policies of the documented service definitions.
RESTART_POLICIES = ('on-failure', 'always', 'never')

# Component states.
NEVER_RUN = 'never_run'
HEALTHY = 'healthy'
WAITING = 'waiting'
BUSY = 'busy'
FAILING = 'failing'
BLOCKED = 'blocked'
DISABLED = 'disabled'
UNRECOGNIZED = 'unrecognized'
COMPONENT_STATES = frozenset({NEVER_RUN, HEALTHY, WAITING, BUSY, FAILING, BLOCKED, DISABLED})

# Instance states.
RUNNING = 'running'
STALE = 'stale'
STOPPED = 'stopped'
INSTANCE_STATES = frozenset({RUNNING, STALE, STOPPED})

# Task dispositions returned by AcquisitionTasks.runnable (owned by smi_tasks.runnable).
START = eligibility.START
RESUME = eligibility.RESUME
RESUME_WAIT = eligibility.RESUME_WAIT
DISPOSITIONS = frozenset({START, RESUME, RESUME_WAIT})

# Task owner values that the runtime reads from AcquisitionTasks.read views.
TASK_EXECUTION_RUNNING = 'running'
TASK_STATUS_WAITING = 'waiting'
TASK_OUTCOME_FAILURE = 'failure'

# Readiness states of the runtime section.
READINESS_BLOCKED = 'blocked'
READINESS_CONFIGURED = 'configured'

# Command statuses.
STATUS_BLOCKED = 'blocked'
STATUS_FAILED = 'failed'

# Reasons and refusal codes.
RUNTIME_UNCONFIGURED = 'runtime_unconfigured'
RUNTIME_ACTOR_REQUIRED = eligibility.RUNTIME_ACTOR_REQUIRED
INVALID_RUNNABLE_LIMIT = eligibility.INVALID_RUNNABLE_LIMIT
INVALID_RUNNABLE_CURSOR = eligibility.INVALID_RUNNABLE_CURSOR
INVALID_TICK_BOUNDS = 'invalid_tick_bounds'
INVALID_RUNTIME_COMPONENTS = 'invalid_runtime_components'
RUNTIME_COMPONENT_UNINSTALLED = 'runtime_component_uninstalled'
INVALID_RUNTIME_ACTOR = 'invalid_runtime_actor'
RUNTIME_WAIT_UNREADABLE = eligibility.RUNTIME_WAIT_UNREADABLE
RUNTIME_WAIT_UNRECOGNIZED = eligibility.RUNTIME_WAIT_UNRECOGNIZED
RUNTIME_COMPONENT_FAILED = 'runtime_component_failed'
RUNTIME_ITEM_FAILED = 'runtime_item_failed'
RUNTIME_MAINTENANCE_BUSY = 'runtime_maintenance_busy'
RUNTIME_REASON_UNRECOGNIZED = 'runtime_reason_unrecognized'
RUNTIME_COMMAND_FAILED = 'runtime_command_failed'
INVALID_ARGUMENTS = 'invalid_arguments'
VOLUME_BASELINE_UNAVAILABLE = 'volume_baseline_unavailable'
# S23 AC8: a new collected window has no previous window one cadence earlier, so the engagement step has no pair.
ENGAGEMENT_BASELINE_UNAVAILABLE = 'engagement_baseline_unavailable'
RUNTIME_INSTANCE_NOT_STARTED = 'runtime_instance_not_started'

RUNTIME_CODES = frozenset({
    RUNTIME_UNCONFIGURED, RUNTIME_ACTOR_REQUIRED, INVALID_RUNNABLE_LIMIT, INVALID_RUNNABLE_CURSOR, INVALID_TICK_BOUNDS,
    INVALID_RUNTIME_COMPONENTS, RUNTIME_COMPONENT_UNINSTALLED, INVALID_RUNTIME_ACTOR, RUNTIME_WAIT_UNREADABLE,
    RUNTIME_WAIT_UNRECOGNIZED, RUNTIME_COMPONENT_FAILED, RUNTIME_ITEM_FAILED, RUNTIME_MAINTENANCE_BUSY, RUNTIME_REASON_UNRECOGNIZED,
    RUNTIME_COMMAND_FAILED, INVALID_ARGUMENTS, VOLUME_BASELINE_UNAVAILABLE, RUNTIME_INSTANCE_NOT_STARTED,
    ENGAGEMENT_BASELINE_UNAVAILABLE,
})

# W, the closed retryable waiting set, is owned by the task owner (smi_tasks.runnable).
KEYWORD_WAIT_CODES = eligibility.KEYWORD_WAIT_CODES
RETRYABLE_WAIT_CODES = eligibility.RETRYABLE_WAIT_CODES
NEVER_RETRIED_WAIT_CODES = frozenset({wait_codes.PROVIDER_OPERATION_AMBIGUOUS}) | cost_codes.PAUSED_REASONS

# Owner refusal codes that a runtime component call can raise and record as its reason.
# These owners have no registry module; the strings are their installed EvidenceError codes.
WORKSPACE_ACCESS_DENIED = 'workspace_access_denied'
KEYWORD_SCHEDULE_UNCONFIGURED = 'keyword_schedule_unconfigured'
SCHEDULE_TICK_AUTHORITY_REQUIRED = 'schedule_tick_authority_required'
SCHEDULE_CLOCK_REGRESSED = 'schedule_clock_regressed'
SCHEDULE_STATE_UNREADABLE = 'schedule_state_unreadable'  # S16: the tick refuses a current state that it cannot read.
OWNER_REFUSAL_CODES = frozenset({
    WORKSPACE_ACCESS_DENIED, KEYWORD_SCHEDULE_UNCONFIGURED, SCHEDULE_TICK_AUTHORITY_REQUIRED, SCHEDULE_CLOCK_REGRESSED,
    SCHEDULE_STATE_UNREADABLE, volume_codes.VOLUME_THRESHOLD_UNCONFIGURED,
})
# S16 AC14: the value of a runtime record field that the health read cannot decode (a time Python cannot hold).
RUNTIME_VALUE_UNREADABLE = 'runtime_value_unreadable'

# QuantitativeAlerts.detect refusal codes, from the registry of the alert owner.
ALERT_DETECT_REFUSAL_CODES = frozenset({
    volume_codes.DETECTION_REQUEST_CONFLICT, volume_codes.MONITORING_ASSESSMENT_LIMIT, volume_codes.MONITORING_DETECTION_REQUEST_LIMIT,
    volume_codes.INVALID_DETECTION_REQUEST, volume_codes.INVALID_MONITORING_WINDOW_ID, volume_codes.MONITORING_ASSESSMENT_NOT_FOUND,
    volume_codes.VOLUME_THRESHOLD_UNCONFIGURED,
})
# EngagementAlerts.assess refusal codes, from the registry of the engagement owner (S23 AC8, G24).
ENGAGEMENT_ASSESS_REFUSAL_CODES = engagement_codes.ENGAGEMENT_ASSESS_REFUSAL_CODES
# Channel states, block reasons and results of the notification owner, from its registry (S29 AC12).
NOTIFICATION_REASONS = frozenset(notification_codes.RUNTIME_REASONS)

# Every string a stored component reason may hold; anything else reads as UNRECOGNIZED.
STORED_REASONS = (RUNTIME_CODES | RETRYABLE_WAIT_CODES | NEVER_RETRIED_WAIT_CODES | OWNER_REFUSAL_CODES
                  | ALERT_DETECT_REFUSAL_CODES | ENGAGEMENT_ASSESS_REFUSAL_CODES | NOTIFICATION_REASONS | TASK_FAILURE_CODES
                  | cost_codes.COST_CODES | polling_codes.POLLING_CODES | recent_codes.RECENT_X_CODES)
