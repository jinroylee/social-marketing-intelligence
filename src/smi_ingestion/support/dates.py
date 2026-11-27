"""The source publication date of one subject, from its field assertions."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def subject_published_at(assertions: Iterable[Mapping[str, Any]], subject_id: str) -> str | None:
    """Return the observed ``published_at`` of ``subject_id``, or ``None``.

    ``assertions`` are mappings with ``subject_id``, ``field``, ``state`` and
    ``value``. The date is the common value of the subject's ``published_at``
    assertions whose state is ``observed``. It is ``None`` when the subject has
    none, when they differ, or when any of them is not text: a date of another
    subject of the same observation is never used.
    """
    values = [a['value'] for a in assertions
              if a['subject_id'] == subject_id and a['field'] == 'published_at' and a['state'] == 'observed']
    if values and all(isinstance(value, str) for value in values) and len(set(values)) == 1:
        return values[0]
    return None
