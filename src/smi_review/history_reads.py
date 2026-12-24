"""The S21 monitoring history read MR10 under ``/api/v1`` (S21 AC1-AC4).

``HistoryReads`` checks the request in the order of the contract, calls ``MonitoringHistory.read``
and composes the governed envelope. It holds no SQL and no rule of an interval or a point. Its
faults are those of the M1 reads: ``M1_REASONS`` has no new code.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED
from smi_monitoring.history import MonitoringHistory
from smi_monitoring.history.store import DEFAULT_LIMIT, MAX_LIMIT, parse_cursor
from smi_monitoring.recent.route import instant

from .api.contracts import ApiRead, compose_governed
from .api.router import Route
from .decisions import reply
from .decisions.faults import invalid, unavailable
from .monitoring_reads import OWNER_REFUSALS, VALUE_UNREADABLE, m1_fault, page_limit, query_keys, topic_path, unreadable

MAX_TIME_TEXT = 64
# The bounds of a page (50 rows of at most 200 support IDs) keep each answer below the reply budget, so this shape cuts nothing.
SHAPE = reply.ReplyShape(VALUE_UNREADABLE)


@dataclass(frozen=True)
class HistoryQuery:
    """One parsed MR10 request."""

    topic_key: str
    limit: int
    from_time: datetime | None
    to_time: datetime | None
    metric: str
    cursor: str | None


def _time(query: dict[str, str], name: str) -> datetime | None:
    if name not in query:
        return None
    if len(query[name]) > MAX_TIME_TEXT:
        raise invalid()
    try:
        return instant(query[name])
    except EvidenceError:
        raise invalid() from None


class HistoryReads:
    """The MR10 executor for the actor that ``reviewer`` gives at request time."""

    def __init__(self, history: MonitoringHistory, reviewer: Callable[[], ActorContext]):
        self.history, self.reviewer = history, reviewer

    def query(self, document: dict, captures: dict) -> HistoryQuery:
        """Parse MR10. The order is: keys, topic key, ``limit``, ``from``, ``to``, their order, ``metric``, form of ``cursor``."""
        query = query_keys(document, ('metric', 'from', 'to', 'cursor', 'limit'))
        key, limit = topic_path(captures), page_limit(query, MAX_LIMIT, DEFAULT_LIMIT)
        start, end = _time(query, 'from'), _time(query, 'to')
        if start is not None and end is not None and start >= end:
            raise invalid()
        metric, cursor = query.get('metric', 'posts'), query.get('cursor')
        if metric not in {item['metric_key'] for item in self.history.metrics()}:
            raise invalid()
        if cursor is not None:
            try:
                parse_cursor(cursor)
            except EvidenceError as error:
                raise m1_fault(error) from None
        return HistoryQuery(key, limit, start, end, metric, cursor)

    def read(self, context: Any, query: HistoryQuery) -> ApiRead:
        """MR10: one governed page of the interval history of a topic."""
        try:
            data, validity = self.history.read(query.topic_key, self.reviewer(), metric_key=query.metric, from_time=query.from_time,
                                               to_time=query.to_time, cursor=query.cursor, limit=query.limit)
        except OWNER_REFUSALS as error:
            raise m1_fault(error) from None
        except (psycopg.Error, OSError):
            raise unavailable() from None
        for item in data['intervals']:
            if item['sample_kind'] is DAMAGED:
                item['sample_kind'] = unreadable()
        return compose_governed(data, {'recent_x': validity}, request_time=validity['checked_at'],
                                metadata={'selection': {'kind': 'monitoring_history', 'topic_key': query.topic_key}, 'reason': 'unavailable'})

    def routes(self) -> tuple[Route, ...]:
        """The one route of S21."""
        return (reply.read('/monitoring/topics/(?P<topic_key>[^/]+)/history', self.query, self.read, SHAPE),)
