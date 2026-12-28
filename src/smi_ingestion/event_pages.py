"""Source-free pages of committed owner events, newest first (S29).

An event owner names its tables with an ``EventSource``. ``event_refs`` then reads identity, time, outcome and workspace
only: no support, no source value, no message and no JSON column. An event reference is ``{event_id, created_at, outcome,
subject_id, position}``. ``created_at`` is a UTC text, or the unreadable marker for a time that Python cannot hold in UTC.

A position is the text ``<time>|<event_id>``. ``<time>`` is the number of microseconds after 1970-01-01T00:00:00Z,
``infinity`` or ``-infinity``, so each stored time has an exact position. An owner refuses a position that names no event of
its workspace at that time, so a position from a request needs no signature.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from psycopg import sql

from .db import Database
from .evidence import EvidenceError
from .evidence_sets import ActorContext
from .stored_json import readable_time

INVALID_EVENT_PAGE = 'invalid_event_page'
VALUE_UNREADABLE = 'inbox_value_unreadable'
ALERT_CREATED = 'alert_created'
MAX_PAGE = 100
_INFINITE = {'infinity': 1, '-infinity': -1}
_POSITION = re.compile(r'(0|-?[1-9][0-9]{0,18}|-?infinity)\|([0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})')


def unreadable() -> dict[str, str]:
    """The marker of a stored value that a reader cannot show."""
    return {'state': 'unreadable', 'code': VALUE_UNREADABLE}


def canonical_uuid(value: Any) -> str | None:
    """The lowercase form with hyphens of a text that ``uuid.UUID`` accepts, else None."""
    try:
        return str(uuid.UUID(value)) if isinstance(value, str) else None
    except ValueError:
        return None


def utc_text(value: datetime | None) -> Any:
    """The UTC text of an aware time; the unreadable marker for None and for a time outside the years 1 to 9999 in UTC."""
    if value is None:
        return unreadable()
    try:
        return value.astimezone(UTC).isoformat()
    except OverflowError:
        return unreadable()


def parse_position(value: Any) -> tuple[str, str] | None:
    """The time text and the event ID of a position, or None for each other value."""
    match = _POSITION.fullmatch(value) if isinstance(value, str) else None
    return (match[1], match[2]) if match else None


def position_order(position: str) -> tuple[int, int, str]:
    """The ascending sort key of a position; the newest event has the greatest key."""
    instant, event_id = position.split('|')
    infinite = _INFINITE.get(instant, 0)
    return infinite, 0 if infinite else int(instant), event_id


@dataclass(frozen=True)
class EventSource:
    """The tables of one event owner: ``events`` joins ``owner`` (workspace and outcome) through its column ``link``.

    ``event`` and ``subject`` are columns of ``events``. ``outcome`` is a column of ``owner``; with None each outcome is
    ``alert_created``. With ``optional`` a database without the event table has no event; the reads create no table.
    """

    events: str
    owner: str
    link: str
    event: str
    subject: str
    outcome: str | None = None
    optional: bool = False


def _select(source: EventSource) -> sql.Composed:
    outcome = sql.SQL('o.{}').format(sql.Identifier(source.outcome)) if source.outcome else sql.Literal(ALERT_CREATED)
    return sql.SQL(
        'SELECT e.{event}::text AS event_id,e.{subject}::text AS subject_id,e.{link}::text AS link_id,{outcome} AS outcome,{readable} AS created_at,'
        # The whole second and its microseconds are two values: PostgreSQL rounds the epoch of a time near the end of its range.
        "CASE WHEN e.created_at='infinity' THEN 'infinity' WHEN e.created_at='-infinity' THEN '-infinity' "
        "ELSE trunc(extract(epoch FROM date_trunc('second',e.created_at)))::text END AS instant,"
        'CASE WHEN isfinite(e.created_at) THEN extract(microseconds FROM e.created_at)::integer END AS microseconds '
        'FROM {events} e JOIN {owner} o ON o.id=e.{link} WHERE o.workspace_id=%(workspace)s ').format(
            event=sql.Identifier(source.event), subject=sql.Identifier(source.subject), link=sql.Identifier(source.link), outcome=outcome,
            readable=readable_time('e', 'created_at'), events=sql.Identifier(source.events), owner=sql.Identifier(source.owner))


def _reference(row: dict) -> dict[str, Any]:
    instant = row['instant'] if row['instant'] in _INFINITE else str(int(row['instant']) * 1_000_000 + row['microseconds'] % 1_000_000)
    return {'event_id': row['event_id'], 'created_at': utc_text(row['created_at']), 'outcome': row['outcome'], 'subject_id': row['subject_id'],
            'position': f"{instant}|{row['event_id']}"}


def _installed(connection: Any, source: EventSource) -> bool:
    return not source.optional or connection.execute('SELECT to_regclass(%s) AS relation', (source.events,)).fetchone()['relation'] is not None


def _row(connection: Any, workspace_id: str, source: EventSource, event_id: str) -> dict | None:
    return connection.execute(_select(source) + sql.SQL('AND e.{}=%(event)s').format(sql.Identifier(source.event)),
                              {'workspace': workspace_id, 'event': event_id}).fetchone()


def event_ref(connection: Any, workspace_id: str, source: EventSource, event_id: Any) -> tuple[dict[str, Any], str] | None:
    """One reference and the ID of its owner row, or None for an unknown ID, an ID of another workspace or no event table."""
    identity = canonical_uuid(event_id)
    if identity is None or not _installed(connection, source):
        return None
    row = _row(connection, workspace_id, source, identity)
    return (_reference(row), row['link_id']) if row else None


def event_refs(db: Database, workspace_id: str, source: EventSource, actor: ActorContext, *, before: str | None, limit: int) -> dict[str, Any]:
    """Return ``{refs, next_before}``: at most ``limit`` references (1 to 100), newest time first, then ID descending.

    ``next_before`` is the position of the last reference, or null on the last page. A ``limit`` or a ``before`` of
    another form is ``invalid_event_page`` before any SQL; so is a position that names no event of the workspace.
    """
    actor.require_workspace(workspace_id)
    position = parse_position(before)
    if type(limit) is not int or not 1 <= limit <= MAX_PAGE or (before is not None and position is None):
        raise EvidenceError(INVALID_EVENT_PAGE)
    with db.connect() as connection:
        if not _installed(connection, source):
            if position is not None:
                raise EvidenceError(INVALID_EVENT_PAGE)
            return {'refs': [], 'next_before': None}
        after: sql.Composable = sql.SQL('')
        if position is not None:
            named = _row(connection, workspace_id, source, position[1])
            if named is None or _reference(named)['position'] != before:
                raise EvidenceError(INVALID_EVENT_PAGE)
            after = sql.SQL('AND (e.created_at,e.{event})<(SELECT b.created_at,b.{event} FROM {events} b WHERE b.{event}=%(before)s) ').format(
                event=sql.Identifier(source.event), events=sql.Identifier(source.events))
        query = _select(source) + after + sql.SQL('ORDER BY e.created_at DESC,e.{} DESC LIMIT %(limit)s').format(sql.Identifier(source.event))
        rows = connection.execute(query, {'workspace': workspace_id, 'before': position and position[1], 'limit': limit + 1}).fetchall()
    refs = [_reference(row) for row in rows[:limit]]
    return {'refs': refs, 'next_before': refs[-1]['position'] if len(rows) > limit else None}
