"""The S13 task reads TR1-TR4 under ``/api/v1`` (AC5, AC6).

Each route registers through ``decisions.reply.read`` with its ``ReplyShape``, so the S12
reply budget fits every reply. Parsers check each path ID and query key before an owner
call: an unknown or repeated key, a task ID that is not a canonical lowercase UUID, or a
value outside the closed sets and bounds is 400 ``invalid_request``. An unknown task, or a
task of another workspace, is 404 ``not_found``. The reads write no task row.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from typing import Any

from smi_ingestion.evidence_sets import ActorContext
from smi_tasks import AcquisitionTasks, TaskLineage, progress
from smi_tasks import status as task_status

from .api.contracts import ApiRead, compose_governed, owner_metadata_valid, utc
from .api.router import Route
from .decisions import reply
from .decisions.commands import canonical_uuid, owner_call
from .decisions.faults import invalid

LIST_DEFAULT, EVENT_DEFAULT = 25, 50
_LIMIT = re.compile(r'[1-9][0-9]{0,2}')
_BOOLEAN = {'true': True, 'false': False}
_LONGEST_ID = str(uuid.UUID(int=0))
_CLOSED = {'status': task_status.STATUSES, 'outcome': task_status.OUTCOMES, 'origin': task_status.ORIGINS}

ATTEMPTS = reply.CappedList(('attempts',), frozenset({'attempt_id'}), 'attempt_count', 'attempts_truncated')
TR1_SHAPE = reply.ReplyShape(progress.TASK_LIST_UNREADABLE, 'tasks', progress.TASK_LIST_UNREADABLE,
                             lambda query, items, held: items[held - 1]['task_id'], _LONGEST_ID)
TR2_SHAPE = reply.ReplyShape(progress.TASK_STATUS_UNREADABLE, lists=(
    ATTEMPTS, reply.CappedList(('publication_ids',), frozenset(), 'publication_count', 'publications_truncated')))
TR3_SHAPE = reply.ReplyShape(progress.TASK_EVENTS_UNREADABLE)
TR4_SHAPE = reply.ReplyShape(progress.TASK_LINEAGE_UNREADABLE, lists=(
    reply.CappedList(('support',), frozenset({'observation_id', 'derivation_id'}), 'support_visible', 'support_truncated'),
    reply.CappedList(('publications',), frozenset({'publication_id'}), 'publication_count', 'publications_truncated'),
    ATTEMPTS))
SHAPES = {'tasks': TR1_SHAPE, 'status': TR2_SHAPE, 'events': TR3_SHAPE, 'lineage': TR4_SHAPE}


def _query(document: dict, keys: set[str]) -> dict[str, str]:
    """Each query key at most once and only from ``keys``."""
    if set(document) - keys or any(len(values) != 1 for values in document.values()):
        raise invalid()
    return {key: values[0] for key, values in document.items()}


def _limit(raw: str | None, default: int) -> int:
    if raw is None:
        return default
    if not _LIMIT.fullmatch(raw) or int(raw) > 100:
        raise invalid()
    return int(raw)


def list_query(document: dict, captures: dict) -> dict[str, Any]:
    """TR1: ``status``, ``outcome``, ``origin``, ``campaign_id``, ``cursor`` and ``limit`` (1-100, default 25)."""
    query = _query(document, {'status', 'outcome', 'origin', 'campaign_id', 'cursor', 'limit'})
    for key, allowed in _CLOSED.items():
        if key in query and query[key] not in allowed:
            raise invalid()
    for key in ('campaign_id', 'cursor'):
        if key in query:
            canonical_uuid(query[key])
    return {**{key: query.get(key) for key in ('status', 'outcome', 'origin', 'campaign_id', 'cursor')},
            'limit': _limit(query.get('limit'), LIST_DEFAULT)}


def status_query(document: dict, captures: dict) -> str:
    _query(document, set())
    return canonical_uuid(captures['task_id'])


def events_query(document: dict, captures: dict) -> tuple[str, int, int]:
    """TR3: ``after`` (0 to 2,147,483,647, default 0) and ``limit`` (1-100, default 50)."""
    task_id = canonical_uuid(captures['task_id'])
    query = _query(document, {'after', 'limit'})
    after = reply.decimal_cursor(query['after'], 0) if 'after' in query else 0
    return task_id, after, _limit(query.get('limit'), EVENT_DEFAULT)


def lineage_query(document: dict, captures: dict) -> tuple[str, bool]:
    """TR4: ``synthetic`` ``true`` or ``false`` (default ``false``)."""
    task_id = canonical_uuid(captures['task_id'])
    query = _query(document, {'synthetic'})
    if query.get('synthetic', 'false') not in _BOOLEAN:
        raise invalid()
    return task_id, _BOOLEAN[query.get('synthetic', 'false')]


class TaskReads:
    """The TR1-TR4 executors over the public task owners, for the actor that ``reviewer`` gives at request time."""

    def __init__(self, tasks: AcquisitionTasks, lineage: TaskLineage, reviewer: Callable[[], ActorContext]):
        self.tasks, self.lineage, self.reviewer = tasks, lineage, reviewer

    def page(self, context, query: dict) -> ApiRead:
        return ApiRead(owner_call(self.tasks.page, self.reviewer(), **query))

    def status(self, context, task_id: str) -> ApiRead:
        return ApiRead(owner_call(self.tasks.status, task_id, self.reviewer()))

    def events(self, context, query: tuple) -> ApiRead:
        task_id, after, limit = query
        return ApiRead(owner_call(self.tasks.events, task_id, self.reviewer(), after_sequence=after, limit=limit))

    def lineage_read(self, context, query: tuple) -> ApiRead:
        task_id, synthetic = query
        view = owner_call(self.lineage.current, task_id, self.reviewer(), include_synthetic=synthetic)
        metadata = {'selection': {'kind': 'task_lineage', 'task_id': task_id}, 'reason': view.get('reason', 'unavailable')}
        if view['outcome'] == 'withheld':
            return ApiRead({}, content_state='withheld', metadata=metadata)
        owners = view['owners']
        if not owners:
            return ApiRead(view['data'])
        # The request time is the owner transaction time (the S10 rule), the same instant that compose_governed uses as
        # checked_at, so a database clock ahead of the process clock does not withhold the read.
        request_time = (min(utc(owner['checked_at']) for owner in owners.values())
                        if all(owner_metadata_valid(owner) for owner in owners.values()) else None)
        return compose_governed(view['data'], owners, metadata=metadata, request_time=request_time)

    def routes(self) -> tuple[Route, ...]:
        task = '/tasks/(?P<task_id>[^/]+)'
        return (reply.read('/tasks', list_query, self.page, TR1_SHAPE),
                reply.read(task, status_query, self.status, TR2_SHAPE),
                reply.read(f'{task}/events', events_query, self.events, TR3_SHAPE),
                reply.read(f'{task}/lineage', lineage_query, self.lineage_read, TR4_SHAPE))
