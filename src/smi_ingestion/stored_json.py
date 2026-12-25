"""Tolerant decoding of stored JSON for owner reads that must return when a row was tampered with."""

import json
import math
import re
from typing import Any

from psycopg import DataError, sql
from psycopg.types.datetime import TimestamptzLoader
from psycopg.types.json import set_json_loads

UNREADABLE = '<unreadable stored json>'
# The deepest stored JSON value that a read returns; a deeper value reads as unreadable.
MAX_DEPTH = 32
# The deepest container that ``cut_deep`` leaves for the decoder. Each reader applies ``bounded`` to a stored value or to one
# field of it, so a container below this depth is already unreadable; the C decoder limit (about 9,938 on 3.12 and 3.13, about
# 57,745 on 3.14) is never reached.
DECODE_DEPTH = 2 * MAX_DEPTH
# A JSON string (with its escapes) or one bracket; text between them holds no bracket.
_TOKENS = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"|[\[\]{}]')


def _int_or_digits(digits: str) -> int | str:
    try:
        return int(digits)
    except ValueError:
        return digits


def _constant(name: str) -> str:
    return name


def tolerant_loads(data: Any) -> Any:
    """Decode like ``json.loads``, but keep oversized integers and non-finite constants as text.

    A value too deep for the decoder becomes the ``UNREADABLE`` marker string, so a row
    read never raises at the driver; owners then treat the value as unreadable.
    """
    try:
        return json.loads(data, parse_int=_int_or_digits, parse_constant=_constant)
    except (RecursionError, ValueError):
        return UNREADABLE


class _Damaged:
    """A stored JSON value that the reader refuses: an oversized or non-finite number or too deep nesting."""

    def __repr__(self) -> str:
        return 'DAMAGED'


DAMAGED = _Damaged()


def _marked_int(text: str) -> Any:
    try:
        return int(text)
    except ValueError:
        return DAMAGED


def _marked_float(text: str) -> Any:
    value = float(text)
    return value if math.isfinite(value) else DAMAGED


def marked_loads(data: Any) -> Any:
    """Decode stored JSON; a value that the decoder refuses becomes ``DAMAGED`` (the whole value or the number).

    Unlike ``tolerant_loads``, an oversized integer never becomes text, so a reader can tell a damaged number
    from a stored string. Readers that project typed fields use this loader and show ``DAMAGED`` as unreadable.
    """
    try:
        return json.loads(data, parse_int=_marked_int, parse_float=_marked_float, parse_constant=lambda _: DAMAGED)
    except (RecursionError, ValueError):
        return DAMAGED


def intact(value: Any) -> bool:
    """Whether a value from ``marked_loads`` holds no ``DAMAGED`` marker (an iterative walk, so deep values cannot raise)."""
    stack = [value]
    while stack:
        item = stack.pop()
        if item is DAMAGED:
            return False
        if isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return True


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


def cut_deep(data: Any) -> Any:
    """Replace each container that opens deeper than ``DECODE_DEPTH`` in one JSON text by ``NaN``.

    ``marked_loads`` decodes ``NaN`` as ``DAMAGED``, so a too deep container damages only the field that holds it, and the
    result does not depend on the recursion limit of the interpreter. The scan is iterative. Text that is not UTF-8 or not
    balanced returns unchanged, and ``marked_loads`` refuses it.
    """
    if isinstance(data, (bytes, bytearray, memoryview)):
        try:
            text = bytes(data).decode()
        except UnicodeDecodeError:
            return bytes(data)
    elif isinstance(data, str):
        text = data
    else:
        return data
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
        return text
    return ''.join(parts) + text[last:] if parts else text


def _shallow_loads(data: Any) -> Any:
    return marked_loads(cut_deep(data))


class _MarkedTimestamptzLoader(TimestamptzLoader):
    """A stored time that Python cannot hold (``infinity``, year 10000) loads as ``DAMAGED``, never as a driver error."""

    def load(self, data: Any) -> Any:
        try:
            return super().load(data)
        except DataError:
            return DAMAGED


def readable_time(*column: str) -> sql.Composed:
    """The SQL of a stored ``timestamptz`` column (its name, or its table alias and name) that is null when the driver cannot decode it.

    The driver decodes a finite time whose year in the session time zone is 1 to 9999 and raises for each other one.
    """
    return sql.SQL("CASE WHEN isfinite({c}) AND {c} AT TIME ZONE current_setting('TimeZone') >= '0001-01-01' "
                   "AND {c} AT TIME ZONE current_setting('TimeZone') < '10000-01-01' THEN {c} END").format(c=sql.Identifier(*column))


def marked_cursor(connection: Any) -> Any:
    """A cursor of ``connection`` whose reads never raise for one damaged stored value.

    JSON decodes with ``marked_loads`` after ``cut_deep``, and a time that Python cannot hold is ``DAMAGED``. The adapters of the
    connection and of its other cursors do not change.
    """
    cursor = connection.cursor()
    set_json_loads(_shallow_loads, cursor)
    cursor.adapters.register_loader('timestamptz', _MarkedTimestamptzLoader)
    return cursor


def _text_loads(data: Any) -> Any:
    try:
        return json.loads(cut_deep(data), parse_int=_int_or_digits, parse_constant=lambda _: UNREADABLE)
    except (RecursionError, ValueError):
        return UNREADABLE


class _TextTimestamptzLoader(TimestamptzLoader):
    """A stored time that Python cannot hold loads as its stored text."""

    def load(self, data: Any) -> Any:
        try:
            return super().load(data)
        except DataError:
            return bytes(data).decode()


def text_cursor(connection: Any) -> Any:
    """A cursor like ``marked_cursor`` for a reader that writes its values as text: it gives text in place of ``DAMAGED``.

    An oversized integer gives its digits, a time that Python cannot hold gives its stored text, and a container that is too
    deep gives ``UNREADABLE``. Do not use it for a decision: a damaged number is then not different from a stored string.
    """
    cursor = connection.cursor()
    set_json_loads(_text_loads, cursor)
    cursor.adapters.register_loader('timestamptz', _TextTimestamptzLoader)
    return cursor


def as_text(value: Any) -> Any:
    """Return a copy of a decoded value with ``UNREADABLE`` in place of each ``DAMAGED``."""
    if value is DAMAGED:
        return UNREADABLE
    if isinstance(value, dict):
        return {key: as_text(item) for key, item in value.items()}
    return [as_text(item) for item in value] if isinstance(value, list) else value
