"""Tolerant reads of stored schedule values (S16 AC14).

A stored value that the reader cannot use (a wrong type, a time that Python cannot hold,
a zone that ``ZoneInfo`` refuses, too deep nesting) reads as the unreadable value
``{"state": "unreadable", "code": "schedule_value_unreadable"}``. A read never raises for it.
Times are selected as text (``column::text``), so the database driver never decodes them.
"""

import re
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from smi_ingestion.stored_json import intact, marked_loads

VALUE_UNREADABLE = 'schedule_value_unreadable'
# The deepest stored JSON value that a read returns; a deeper value reads as unreadable.
MAX_DEPTH = 32
# The deepest container that ``bounded_loads`` gives to the decoder. Each reader applies ``bounded`` to a stored value or to one
# field of it, so a container below this depth is already unreadable; the C decoder limit (about 9,938 on 3.12 and 3.13, about
# 57,745 on 3.14) is never reached.
DECODE_DEPTH = 2 * MAX_DEPTH
# A JSON string (with its escapes) or one bracket; text between them holds no bracket.
_TOKENS = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"|[\[\]{}]')
_ZONE_NAME_LIMIT = 200


class _Unparsed:
    """A stored time or date that is present but that Python cannot hold."""

    def __repr__(self) -> str:
        return 'UNPARSED'


UNPARSED = _Unparsed()


def unreadable() -> dict[str, str]:
    """The unreadable value of the schedule owner (a new object each time)."""
    return {'state': 'unreadable', 'code': VALUE_UNREADABLE}


def allowance_valid(value: Any) -> bool:
    """The owner rule of a configured daily allowance: an integer from 1 to 100,000 (S16-R1-C6).

    The document rule (``field_valid``) and the allowance fallback of a day without a day row share it.
    """
    return type(value) is int and 1 <= value <= 100_000


def is_unreadable(value: Any) -> bool:
    """Whether ``value`` is the unreadable value."""
    return value == unreadable()


def parse_instant(text: str | None) -> datetime | None | _Unparsed:
    """A stored time from its text form: the aware time, None for null, else ``UNPARSED`` (``infinity``, year 10000)."""
    if text is None:
        return None
    try:
        value = datetime.fromisoformat(text)
    except (ValueError, OverflowError):
        return UNPARSED
    return value if value.tzinfo is not None else UNPARSED


def instant(text: str | None) -> Any:
    """A stored time as ISO 8601 text with its stored offset, None for null, else the unreadable value."""
    value = parse_instant(text)
    if value is UNPARSED:
        return unreadable()
    return value.isoformat() if isinstance(value, datetime) else None


def utc_instant(text: str | None) -> Any:
    """A stored time as ISO 8601 text in UTC, None for null, else the unreadable value."""
    value = parse_instant(text)
    if value is UNPARSED:
        return unreadable()
    try:
        return value.astimezone(UTC).isoformat() if isinstance(value, datetime) else None
    except OverflowError:
        return unreadable()


def parse_day(text: str | None) -> date | None | _Unparsed:
    """A stored date from its text form, None for null, else ``UNPARSED``."""
    if text is None:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return UNPARSED


def day(text: str | None) -> Any:
    """A stored date as ISO 8601 text, None for null, else the unreadable value."""
    value = parse_day(text)
    if value is UNPARSED:
        return unreadable()
    return value.isoformat() if isinstance(value, date) else None


def readable_zone(name: Any) -> ZoneInfo | None:
    """The zone of a stored or sent name, or None when the name is not text or ``ZoneInfo`` refuses it."""
    if not isinstance(name, str) or not 0 < len(name) <= _ZONE_NAME_LIMIT:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return None


def bounded(value: Any) -> bool:
    """Whether a decoded stored JSON value is intact and at most ``MAX_DEPTH`` deep (an iterative walk)."""
    if not intact(value):
        return False
    stack = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        if isinstance(item, (dict, list)):
            if depth > MAX_DEPTH:
                return False
            stack.extend((child, depth + 1) for child in (item.values() if isinstance(item, dict) else item))
    return True


def bounded_loads(data: Any) -> Any:
    """Decode one stored schedule jsonb value with ``marked_loads``, after each container that opens deeper than
    ``DECODE_DEPTH`` becomes ``NaN`` (S16-R2-C1).

    ``marked_loads`` decodes ``NaN`` as ``DAMAGED``, so a too deep container damages only the field that holds it, and the
    result does not depend on the recursion limit of the interpreter. The scan is iterative. Text that is not UTF-8 or not
    balanced goes to ``marked_loads`` unchanged (a refused decode is ``DAMAGED``).
    """
    if isinstance(data, (bytes, bytearray, memoryview)):
        try:
            text = bytes(data).decode()
        except UnicodeDecodeError:
            return marked_loads(bytes(data))
    elif isinstance(data, str):
        text = data
    else:
        return marked_loads(data)
    parts, depth, start, last = [], 0, None, 0
    for match in _TOKENS.finditer(text):
        mark = match.group()
        if mark in ('[', '{'):
            depth += 1
            if depth == DECODE_DEPTH + 1 and start is None:
                start = match.start()
        elif mark in (']', '}'):
            if start is not None and depth == DECODE_DEPTH + 1:
                parts += [text[last:start], 'NaN']
                start, last = None, match.end()
            depth -= 1
    if start is not None or depth != 0:
        return marked_loads(text)
    return marked_loads(''.join(parts) + text[last:] if parts else text)
