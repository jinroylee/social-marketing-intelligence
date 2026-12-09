"""Source-free task progress events (S13): the closed code lists, the event write and the event read.

An event is one row of ``task_progress_events``. The admission transaction writes
``accepted``; the worker writes every other event on its ``TaskExecution.transaction``
connection, in the transaction that commits the effect. Each event has an effect
identity, unique for its task: a replay of the same commit writes no row. The
transaction that writes an event removes the events of the task that are older than
the newest 1,000. No event holds source text, a path, a provider handle or error text.
"""

from __future__ import annotations

import uuid
from datetime import UTC
from typing import Any

from smi_costs import codes as cost_codes
from smi_ingestion import codes as wait_codes
from smi_ingestion.evidence import EvidenceError

from .lineage import TASK_FAILURE_CODES
from .runnable import RETRYABLE_WAIT_CODES

INVALID_TASK_EVENT_CURSOR = 'invalid_task_event_cursor'
INVALID_TASK_EVENT_LIMIT = 'invalid_task_event_limit'
INVALID_TASK_LIST_QUERY = 'invalid_task_list_query'
UNCLASSIFIED_FAILURE = 'unclassified_failure'
UNCLASSIFIED_WAIT = 'unclassified_wait'

# The unreadable value codes of the S13 reads (owner codes of this package).
TASK_LIST_UNREADABLE = 'task_list_unreadable'
TASK_STATUS_UNREADABLE = 'task_status_unreadable'
TASK_EVENTS_UNREADABLE = 'task_events_unreadable'
TASK_LINEAGE_UNREADABLE = 'task_lineage_unreadable'
TASK_VALUE_UNREADABLE = 'task_value_unreadable'
UNREADABLE_CODES = frozenset({TASK_LIST_UNREADABLE, TASK_STATUS_UNREADABLE, TASK_EVENTS_UNREADABLE, TASK_LINEAGE_UNREADABLE,
                              TASK_VALUE_UNREADABLE})

PHASES = ('accepted', 'snapshot', 'collecting', 'resumed', 'evidence_committed', 'canonical_committed', 'waiting',
          'publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed')
# The T1 states in rule order (``state``).
STATES = ('failed', 'completed_usable', 'completed_partial', 'completed_no_update', 'waiting', 'queued', 'recoverable', 'published',
          'retrieved_not_usable', 'running')
EVENT_CODES = (TASK_FAILURE_CODES | RETRYABLE_WAIT_CODES
               | {wait_codes.PROVIDER_OPERATION_AMBIGUOUS, *cost_codes.PAUSED_REASONS, UNCLASSIFIED_FAILURE, UNCLASSIFIED_WAIT})
FAILURE_PHASES = frozenset({'collection', 'ingestion', 'interpretation', 'publication'})

RETAINED_EVENTS = 1000
MAX_SEQUENCE = 2_147_483_647
MAX_EVENT_PAGE = 100
_COMPLETED = {'usable_update': 'completed_usable', 'partial_update': 'completed_partial', 'no_usable_update': 'completed_no_update'}


def canonical_task_id(value: Any) -> str | None:
    """Return ``value`` when it is a canonical lowercase UUID string, else None."""
    try:
        return value if isinstance(value, str) and str(uuid.UUID(value)) == value else None
    except ValueError:
        return None


def event_code(phase: str, code: Any) -> str | None:
    """The read value of a stored event code: only ``waiting`` and ``completed`` carry one (S13-G4)."""
    if phase not in {'waiting', 'completed'} or code is None:
        return None
    if isinstance(code, str) and code in EVENT_CODES:
        return code
    return UNCLASSIFIED_WAIT if phase == 'waiting' else UNCLASSIFIED_FAILURE


def failure_code(code: Any) -> str:
    """The read value of a stored task failure code."""
    return code if isinstance(code, str) and code in EVENT_CODES else UNCLASSIFIED_FAILURE


def known_actor(value: Any) -> dict[str, str] | None:
    """An actor object with exactly ``actor_id`` (1-200 code points) and ``kind`` (human or automation), else None (S13-G22)."""
    if (isinstance(value, dict) and set(value) == {'actor_id', 'kind'} and isinstance(value['actor_id'], str)
            and 1 <= len(value['actor_id']) <= 200 and isinstance(value['kind'], str) and value['kind'] in {'human', 'automation'}):
        return {'actor_id': value['actor_id'], 'kind': value['kind']}
    return None


def state(status: str, outcome: str | None, running: bool, published: bool, evidence: bool) -> str:
    """The one T1 state predicate of TR1 and TR2: the first rule that applies (S13 Definitions, S13-G1, S13-G26)."""
    if status == 'failed':
        return 'failed'
    if status == 'completed':
        return 'completed_no_update' if outcome is None else _COMPLETED.get(outcome, 'completed_no_update')
    if status in {'waiting', 'queued'}:
        return status
    if not running:
        return 'recoverable'
    if published:
        return 'published'
    return 'retrieved_not_usable' if evidence else 'running'


# The inputs of ``state`` for task rows aliased ``t``; ``running`` observes the execution lock as ``runnable`` does.
TASK_COLUMNS = 't.id,t.workspace_id,t.origin,t.campaign_id,t.status,t.outcome,t.submitted_at,t.finished_at'
STATE_FACTS = ('EXISTS(SELECT 1 FROM acquisition_task_publications p WHERE p.task_id=t.id) AS published,'
                 "(EXISTS(SELECT 1 FROM acquisition_attempts a WHERE a.task_id=t.id AND jsonb_typeof(a.phases)='array' "
                 """AND a.phases @> '["evidence_committed"]') """
                 "OR EXISTS(SELECT 1 FROM task_progress_events e WHERE e.task_id=t.id AND e.phase='evidence_committed')) AS evidence")
STATE_COLUMNS = f'{TASK_COLUMNS},{STATE_FACTS}'


def utc(value) -> str | None:
    return value.astimezone(UTC).isoformat() if value is not None else None


def list_item(row) -> dict[str, Any]:
    """The TR1 item of one ``STATE_COLUMNS`` row (with ``running``)."""
    return {'task_id': str(row['id']), 'origin': row['origin'], 'campaign_id': str(row['campaign_id']) if row['campaign_id'] else None,
            'state': state(row['status'], row['outcome'], row['running'], row['published'], row['evidence']),
            'status': row['status'], 'outcome': row['outcome'], 'submitted_at': utc(row['submitted_at']), 'finished_at': utc(row['finished_at'])}


def installed(connection) -> bool:
    """Whether the event table exists: an admission on a database that is not yet migrated writes no event."""
    return connection.execute("SELECT to_regclass('task_progress_events') IS NOT NULL AS found").fetchone()['found']


def record(connection, task_id: str, phase: str, effect: str, *, attempt_id: str | None = None, execution_id: str | None = None,
           code: str | None = None, publication_id: str | None = None) -> None:
    """Write one event in the caller's transaction, after the task row change of that transaction.

    ``status`` and ``outcome`` are read from the task row as this transaction has it. An
    existing ``effect`` for the task writes no row and raises nothing. The same statement
    set removes the events older than the newest 1,000 of the task.
    """
    connection.execute(
        'WITH admitted AS (SELECT status,outcome FROM acquisition_tasks WHERE id=%(task)s), '
        'head AS (SELECT coalesce(max(sequence),0) AS s FROM task_progress_events WHERE task_id=%(task)s) '
        'INSERT INTO task_progress_events(task_id,sequence,effect,phase,status,outcome,attempt_id,attempt_number,execution_id,code,'
        'publication_id,recorded_at) '
        "SELECT %(task)s,head.s+1,%(effect)s,%(phase)s,admitted.status,CASE WHEN %(phase)s='completed' THEN admitted.outcome END,"
        '%(attempt)s,(SELECT number FROM acquisition_attempts WHERE id=%(attempt)s),%(execution)s,%(code)s,%(publication)s,now() '
        'FROM admitted,head ON CONFLICT (task_id,effect) DO NOTHING',
        {'task': task_id, 'effect': effect, 'phase': phase, 'attempt': attempt_id, 'execution': execution_id, 'code': event_code(phase, code),
         'publication': publication_id})
    connection.execute('DELETE FROM task_progress_events WHERE task_id=%(task)s AND sequence <= '
                       '(SELECT max(sequence) FROM task_progress_events WHERE task_id=%(task)s) - %(kept)s',
                       {'task': task_id, 'kept': RETAINED_EVENTS})


def accept(connection, task_id: str) -> None:
    """Write ``accepted`` (sequence 1) in the admission transaction of a new task."""
    if installed(connection):
        record(connection, task_id, 'accepted', 'accepted')


def read_events(db, workspace_id: str, task_id: Any, after_sequence: Any, limit: Any) -> dict[str, Any]:
    """The owner event read: head, oldest retained event and the page come from one SQL statement (one snapshot, S13-G7)."""
    if type(after_sequence) is not int or not 0 <= after_sequence <= MAX_SEQUENCE:
        raise EvidenceError(INVALID_TASK_EVENT_CURSOR)
    if type(limit) is not int or not 1 <= limit <= MAX_EVENT_PAGE:
        raise EvidenceError(INVALID_TASK_EVENT_LIMIT)
    task_id = canonical_task_id(task_id)
    if task_id is None:
        raise EvidenceError('acquisition_task_not_found')
    with db.connect() as connection:
        rows = connection.execute(
            'WITH task AS (SELECT id FROM acquisition_tasks WHERE id=%(task)s AND workspace_id=%(workspace)s), '
            'bounds AS (SELECT coalesce(max(e.sequence),0) AS head,min(e.sequence) AS low '
            '           FROM task LEFT JOIN task_progress_events e ON e.task_id=task.id), '
            'kept AS (SELECT head,greatest(coalesce(low,head+1),head-%(kept)s+1) AS oldest FROM bounds), '
            'choice AS (SELECT head,oldest,(%(after)s < oldest-1 OR %(after)s > head) AS reset FROM kept) '
            'SELECT (SELECT count(*) FROM task) AS found,choice.head,choice.oldest,choice.reset,e.* FROM choice '
            'LEFT JOIN LATERAL (SELECT sequence,phase,status,outcome,attempt_id,attempt_number,execution_id,code,publication_id,'
            '                   recorded_at FROM task_progress_events '
            '                   WHERE task_id=%(task)s AND sequence > CASE WHEN choice.reset THEN choice.oldest-1 ELSE %(after)s END '
            '                   ORDER BY sequence LIMIT %(limit)s) e ON true ORDER BY e.sequence',
            {'task': task_id, 'workspace': workspace_id, 'after': after_sequence, 'limit': limit, 'kept': RETAINED_EVENTS}).fetchall()
    first = rows[0]
    if not first['found']:
        raise EvidenceError('acquisition_task_not_found')
    events = [{'sequence': r['sequence'], 'phase': r['phase'], 'status': r['status'], 'outcome': r['outcome'],
               'attempt_id': str(r['attempt_id']) if r['attempt_id'] else None, 'attempt_number': r['attempt_number'],
               'execution_id': str(r['execution_id']) if r['execution_id'] else None, 'code': event_code(r['phase'], r['code']),
               'publication_id': str(r['publication_id']) if r['publication_id'] else None, 'recorded_at': utc(r['recorded_at'])}
              for r in rows if r['sequence'] is not None]
    return {'events': events, 'cursor': events[-1]['sequence'] if events else after_sequence, 'head': first['head'],
            'removed_through': first['oldest'] - 1, 'reset': {'oldest_sequence': first['oldest']} if first['reset'] else None}
