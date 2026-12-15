"""Tolerant decoding of stored JSON for owner reads that must return when a row was tampered with."""

import json
import math
from typing import Any

UNREADABLE = '<unreadable stored json>'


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
