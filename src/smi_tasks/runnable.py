"""Read-only eligibility of admitted tasks for a configured continuous runtime.

The task owner classifies its own durable state. A task is eligible only when its
saved state says that resuming it is explicitly safe; anything unknown, ambiguous,
held by a live session or unreadable is excluded. Nothing here writes a row.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import uuid

from smi_costs import codes as cost_codes
from smi_ingestion import codes as wait_codes
from smi_ingestion.evidence import EvidenceError

# Dispositions.
START = 'start'
RESUME = 'resume'
RESUME_WAIT = 'resume_wait'

# Refusals and exclusion reasons.
RUNTIME_ACTOR_REQUIRED = 'runtime_actor_required'
INVALID_RUNNABLE_LIMIT = 'invalid_runnable_limit'
INVALID_RUNNABLE_CURSOR = 'invalid_runnable_cursor'
RUNTIME_WAIT_UNREADABLE = 'runtime_wait_unreadable'
RUNTIME_WAIT_UNRECOGNIZED = 'runtime_wait_unrecognized'

# Waits that the keyword adapter (smi_ingestion.adapters.tiktok_keyword) and the task
# worker record with `resumable: true`. The adapter has no registry module, so its
# emitted strings are named here once; a registry test compares them with its output.
LIVE_DISCOVERY_DISABLED = 'live_discovery_disabled'
LIVE_OPERATION_AUTHORIZATION_REQUIRED = 'live_operation_authorization_required'
LIVE_SOURCE_USE_AUTHORIZATION_REQUIRED = 'live_source_use_authorization_required'
LIVE_DISCOVERY_CREDENTIALS_REQUIRED = 'live_discovery_credentials_required'
SOURCE_POLICY_DISALLOWS_DISCOVERY = 'source_policy_disallows_discovery'
LIVE_DISCOVERY_COST_CONFIGURATION_REQUIRED = 'live_discovery_cost_configuration_required'
PROVIDER_RETRY_NOT_DUE = 'provider_retry_not_due'
SCHEDULED_DAILY_NEW_POST_ALLOWANCE_EXHAUSTED = 'scheduled_daily_new_post_allowance_exhausted'
KEYWORD_WAIT_CODES = frozenset({
    LIVE_DISCOVERY_DISABLED, LIVE_OPERATION_AUTHORIZATION_REQUIRED, LIVE_SOURCE_USE_AUTHORIZATION_REQUIRED,
    LIVE_DISCOVERY_CREDENTIALS_REQUIRED, SOURCE_POLICY_DISALLOWS_DISCOVERY, LIVE_DISCOVERY_COST_CONFIGURATION_REQUIRED,
    PROVIDER_RETRY_NOT_DUE, SCHEDULED_DAILY_NEW_POST_ALLOWANCE_EXHAUSTED,
})

# W: the closed set of retryable waiting codes. provider_operation_ambiguous is not in W.
RETRYABLE_WAIT_CODES = frozenset({wait_codes.PROVIDER_PENDING}) | KEYWORD_WAIT_CODES | cost_codes.REFUSAL_REASONS

_SCAN_BATCH = 500
_LOCK_RUNNING = ("EXISTS(SELECT 1 FROM pg_locks WHERE locktype='advisory' AND granted AND t.execution_backend_pid IS NOT NULL "
                 "AND pid=t.execution_backend_pid AND objsubid=1 "
                 "AND classid=((hashtextextended('acquisition-execution:'||t.workspace_id||':'||t.id::text,0) >> 32) & 4294967295)::oid "
                 "AND objid=(hashtextextended('acquisition-execution:'||t.workspace_id||':'||t.id::text,0) & 4294967295)::oid)")
# Top-level progress facts are read as PostgreSQL text and JSON types, so no stored value
# is decoded into Python numbers or nested structures.
_COLUMNS = ("t.id,t.status,t.submitted_at,jsonb_typeof(t.progress) AS progress_type,"
            "jsonb_typeof(t.progress->'resumable') AS resumable_type,t.progress->>'resumable' AS resumable,"
            "(t.progress ? 'code') AS has_code,jsonb_typeof(t.progress->'code') AS code_type,t.progress->>'code' AS code,"
            "(t.progress ? 'reason') AS has_reason,jsonb_typeof(t.progress->'reason') AS reason_type,t.progress->>'reason' AS reason,"
            "(t.progress ? 'retry_not_before') AS has_not_before,jsonb_typeof(t.progress->'retry_not_before') AS not_before_type,"
            "t.progress->>'retry_not_before' AS not_before," + _LOCK_RUNNING + " AS running")
# The public names of the live-lock SQL and the waiting columns, for the S13 status reads (one rule, S13-G12).
RUNNING = _LOCK_RUNNING
COLUMNS = _COLUMNS


@dataclass(frozen=True)
class _Decision:
    disposition: str | None
    reason: str | None = None
    not_before: datetime | None = None


def _instant(text):
    if not isinstance(text, str) or not 1 <= len(text) <= 64:
        return None
    try:
        value = datetime.fromisoformat(text.replace('Z', '+00:00'))
        if value.tzinfo is None or value.utcoffset() is None:
            return None
        return value.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def instant(text):
    """A stored ``retry_not_before`` text as a UTC instant, or None when it is not an offset ISO time in range."""
    return _instant(text)


def waiting_code(row):
    """Return (code, None) or (None, exclusion reason) for one waiting row.

    The code is `progress.code` when present, otherwise `progress.reason`; it must
    be a JSON string, and both keys present with different values is unrecognized.
    """
    if row['progress_type'] != 'object':
        return None, RUNTIME_WAIT_UNREADABLE
    if row['has_code']:
        if row['code_type'] != 'string':
            return None, RUNTIME_WAIT_UNRECOGNIZED
        if row['has_reason'] and (row['reason_type'] != 'string' or row['reason'] != row['code']):
            return None, RUNTIME_WAIT_UNRECOGNIZED
        return row['code'], None
    if row['has_reason'] and row['reason_type'] == 'string':
        return row['reason'], None
    return None, RUNTIME_WAIT_UNRECOGNIZED


def classify(row, now):
    """Decide one nonterminal row's disposition; ``disposition`` is None when excluded."""
    if row['running']:
        return _Decision(None)
    if row['status'] == 'queued':
        return _Decision(START)
    if row['status'] != 'waiting':
        return _Decision(RESUME)
    code, excluded = waiting_code(row)
    if excluded:
        return _Decision(None, excluded)
    if code not in RETRYABLE_WAIT_CODES:
        return _Decision(None, None if code == wait_codes.PROVIDER_OPERATION_AMBIGUOUS or code in cost_codes.PAUSED_REASONS else RUNTIME_WAIT_UNRECOGNIZED)
    if not (row['resumable_type'] == 'boolean' and row['resumable'] == 'true'):
        return _Decision(None)
    if row['has_not_before']:
        due = _instant(row['not_before']) if row['not_before_type'] == 'string' else None
        if due is None:
            return _Decision(None, RUNTIME_WAIT_UNREADABLE)
        if due > now:
            return _Decision(None, not_before=due)
    return _Decision(RESUME_WAIT)


def encode_cursor(submitted_at, task_id):
    return f'{submitted_at.astimezone(timezone.utc).isoformat()}|{task_id}'


def decode_cursor(cursor):
    if cursor is None:
        return None
    try:
        when, task_id = cursor.split('|')
        at = _instant(when)
        if at is None:
            raise ValueError
        return at, str(uuid.UUID(task_id))
    except (AttributeError, ValueError, TypeError):
        raise EvidenceError(INVALID_RUNNABLE_CURSOR) from None


def scan(connection, workspace_id, after, limit, now):
    """Return (eligible [(id, disposition)], cursor, next_not_before, exclusion counts).

    `limit` counts eligible tasks only; excluded rows never fill the page.
    """
    eligible, excluded, next_due, position = [], {}, None, after
    full = False
    while not full:
        if position is None:
            rows = connection.execute(f'SELECT {_COLUMNS} FROM acquisition_tasks t WHERE t.workspace_id=%s AND t.outcome IS NULL '
                                      'ORDER BY t.submitted_at,t.id LIMIT %s', (workspace_id, _SCAN_BATCH)).fetchall()
        else:
            rows = connection.execute(f'SELECT {_COLUMNS} FROM acquisition_tasks t WHERE t.workspace_id=%s AND t.outcome IS NULL '
                                      'AND (t.submitted_at,t.id) > (%s,%s::uuid) ORDER BY t.submitted_at,t.id LIMIT %s',
                                      (workspace_id, position[0], position[1], _SCAN_BATCH)).fetchall()
        for row in rows:
            position = (row['submitted_at'], str(row['id']))
            decision = classify(row, now)
            if decision.reason:
                excluded[decision.reason] = excluded.get(decision.reason, 0) + 1
            if decision.disposition:
                eligible.append((str(row['id']), decision.disposition))
                if len(eligible) == limit:
                    full = True
                    break
        if len(rows) < _SCAN_BATCH:
            break
    rows = connection.execute(f'SELECT {_COLUMNS} FROM acquisition_tasks t WHERE t.workspace_id=%s AND t.outcome IS NULL '
                              "AND t.status='waiting' AND jsonb_typeof(t.progress)='object' AND (t.progress ? 'retry_not_before')",
                              (workspace_id,)).fetchall()
    for row in rows:
        decision = classify(row, now)
        if decision.not_before and (next_due is None or decision.not_before < next_due):
            next_due = decision.not_before
    cursor = encode_cursor(*position) if full else None
    return eligible, cursor, next_due, excluded
