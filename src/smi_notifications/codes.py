"""The closed sets of the notification owner (S29). Each value is written here one time; ``schema.sql`` checks the stored sets."""

from smi_ingestion.event_pages import ALERT_CREATED as ALERT_CREATED
from smi_ingestion.event_pages import VALUE_UNREADABLE as VALUE_UNREADABLE

# Event owners, in the order that decides between two kinds with one event ID.
TASK_COMPLETION, VOLUME, CONTROVERSY, ENGAGEMENT, SEMANTIC_SHIFT = 'task_completion', 'volume', 'controversy', 'engagement', 'semantic_shift'
OWNER_KINDS = (TASK_COMPLETION, VOLUME, CONTROVERSY, ENGAGEMENT, SEMANTIC_SHIFT)
USABLE_UPDATE, PARTIAL_UPDATE, NO_USABLE_UPDATE, FAILURE = 'usable_update', 'partial_update', 'no_usable_update', 'failure'
OUTCOMES = (USABLE_UPDATE, PARTIAL_UPDATE, NO_USABLE_UPDATE, FAILURE, ALERT_CREATED)

# Attention.
READ, UNREAD = 'read', 'unread'
ATTENTION_STATES = (READ, UNREAD)

# The email decision of an event. An event with no row reads as not registered.
PLANNED, BEFORE_FRONTIER, CHANNEL_INACTIVE, EVENT_TIME_UNREADABLE = 'planned', 'before_frontier', 'channel_inactive', 'event_time_unreadable'
DISPOSITIONS = (PLANNED, BEFORE_FRONTIER, CHANNEL_INACTIVE, EVENT_TIME_UNREADABLE)
NOT_REGISTERED = 'not_registered'

# Deliveries and attempts.
EMAIL = 'email'
ORIGINAL, REISSUE = 'original', 'reissue'
DELIVERY_KINDS = (ORIGINAL, REISSUE)
WAITING, SENDING, ACCEPTED, FAILED, UNCERTAIN, CANCELLED = 'waiting', 'sending', 'accepted', 'failed', 'uncertain', 'cancelled'
DELIVERY_STATES = (WAITING, SENDING, ACCEPTED, FAILED, UNCERTAIN, CANCELLED)
TERMINAL_STATES = (ACCEPTED, FAILED, UNCERTAIN, CANCELLED)
PREPARED, DISPATCHED, FINISHED = 'prepared', 'dispatched', 'finished'
ATTEMPT_STATES = (PREPARED, DISPATCHED, FINISHED)
CONNECTION_FAILED = 'connection_failed'
TLS_FAILED = 'tls_failed'
AUTHENTICATION_REFUSED = 'authentication_refused'
PROTOCOL_UNSUPPORTED = 'protocol_unsupported'
SERVER_DEFERRED = 'server_deferred'
SENDER_REFUSED = 'sender_refused'
RECIPIENT_REFUSED = 'recipient_refused'
MESSAGE_REFUSED = 'message_refused'
INTERRUPTED_BEFORE_DISPATCH = 'interrupted_before_dispatch'
ACCEPTANCE_UNKNOWN = 'acceptance_unknown'
INTERRUPTED_AFTER_DISPATCH = 'interrupted_after_dispatch'
ATTEMPT_CODES = (CONNECTION_FAILED, TLS_FAILED, AUTHENTICATION_REFUSED, PROTOCOL_UNSUPPORTED, SERVER_DEFERRED, SENDER_REFUSED, RECIPIENT_REFUSED,
                 MESSAGE_REFUSED, INTERRUPTED_BEFORE_DISPATCH, ACCEPTANCE_UNKNOWN, INTERRUPTED_AFTER_DISPATCH, ACCEPTED)
ATTEMPT_LIMIT_REACHED, RECIPIENT_DISABLED, RECIPIENT_REPLACED = 'attempt_limit_reached', 'recipient_disabled', 'recipient_replaced'
DELIVERY_REASONS = (*ATTEMPT_CODES, ATTEMPT_LIMIT_REACHED, RECIPIENT_DISABLED, RECIPIENT_REPLACED)
# The four classes of a submission result.
CLASS_ACCEPTED, CLASS_RETRY, CLASS_FINAL, CLASS_UNCERTAIN = 'accepted', 'retry', 'final', 'uncertain'

# The channel.
ACTIVE, DISABLED = 'active', 'disabled'
PREFERENCE_STATES = (ACTIVE, DISABLED)
NOT_CONFIGURED, NOT_ACTIVATED, CONFIGURATION_CHANGED, BLOCKED = 'not_configured', 'not_activated', 'configuration_changed', 'blocked'
CHANNEL_STATES = (NOT_CONFIGURED, NOT_ACTIVATED, DISABLED, CONFIGURATION_CHANGED, BLOCKED, ACTIVE)
ROUTE_DISABLED = 'channel_route_disabled'
OPERATION_UNAUTHORIZED = 'channel_operation_unauthorized'
CREDENTIAL_MISSING = 'channel_credential_missing'
COST_ACCOUNTING_UNINSTALLED = 'channel_cost_accounting_uninstalled'
BLOCK_REASONS = (ROUTE_DISABLED, OPERATION_UNAUTHORIZED, CREDENTIAL_MISSING, COST_ACCOUNTING_UNINSTALLED)
SIMULATED, PROVIDER = 'simulated', 'provider'
MODES = (SIMULATED, PROVIDER)
ACTIVATE, DISABLE = 'activate', 'disable'
ACTIONS = (ACTIVATE, DISABLE)

# Reconciliation with the owners, first reason first.
OWNER_UNAVAILABLE = 'owner_unavailable'
EVENT_CONFLICT = 'notification_event_conflict'
REFERENCE_INVALID = 'notification_reference_invalid'
SYNC_REASONS = (OWNER_UNAVAILABLE, EVENT_CONFLICT, REFERENCE_INVALID)

DELIVERY_BUSY = 'delivery_busy'
STORAGE_UNINSTALLED = 'notification_storage_uninstalled'
# Every reason that a runtime component of this owner can store.
RUNTIME_REASONS = (NOT_CONFIGURED, NOT_ACTIVATED, DISABLED, CONFIGURATION_CHANGED, *BLOCK_REASONS, DELIVERY_BUSY, AUTHENTICATION_REFUSED,
                   PROTOCOL_UNSUPPORTED, *SYNC_REASONS, STORAGE_UNINSTALLED)

# Commands, their receipt statuses and their refusals.
MARK_READ, CONFIGURE_CHANNEL, SEND_AGAIN = 'mark_read', 'configure_channel', 'reissue'
COMMANDS = (MARK_READ, CONFIGURE_CHANNEL, SEND_AGAIN)
RECORDED, UNCHANGED, DUPLICATE = 'recorded', 'unchanged', 'duplicate'
RECEIPT_STATUSES = (RECORDED, UNCHANGED, DUPLICATE)
OPERATOR_REQUIRED = 'notification_operator_required'
INVALID_PAYLOAD = 'invalid_notification_payload'
EVENT_NOT_FOUND = 'inbox_event_not_found'
DELIVERY_NOT_FOUND = 'delivery_not_found'
REQUEST_CONFLICT = 'notification_request_conflict'
CHANNEL_VERSION_CHANGED = 'channel_version_changed'
CHANNEL_CONFIGURATION_CHANGED = 'channel_configuration_changed'
CHANNEL_NOT_CONFIGURED = 'channel_not_configured'
CHANNEL_NOT_ACTIVE = 'channel_not_active'
NOT_REISSUABLE = 'delivery_not_reissuable'
REISSUE_LIMIT_REACHED = 'reissue_limit_reached'
REFUSAL_REASONS = (OPERATOR_REQUIRED, INVALID_PAYLOAD, EVENT_NOT_FOUND, DELIVERY_NOT_FOUND, REQUEST_CONFLICT, CHANNEL_VERSION_CHANGED,
                   CHANNEL_CONFIGURATION_CHANGED, CHANNEL_NOT_CONFIGURED, CHANNEL_NOT_ACTIVE, *BLOCK_REASONS, NOT_REISSUABLE, REISSUE_LIMIT_REACHED)
