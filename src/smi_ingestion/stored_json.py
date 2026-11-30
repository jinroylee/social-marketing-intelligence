"""Tolerant decoding of stored JSON for owner reads that must return when a row was tampered with."""

import json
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
