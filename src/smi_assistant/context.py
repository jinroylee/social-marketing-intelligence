"""Prior human questions as context references of one answer (S15 AC5).

A context item is a prior human question of the same conversation and the answer ID of
that question, if one exists. Items are human statements, not evidence: they never add a
support fact, a query term, a subject or a target, and they grant no scope or authority.
This module owns the one canonical encoding of items, so the conversation owner and the
answer owner measure and digest the same bytes.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any

from smi_ingestion.evidence import EvidenceError

CONTEXT_VERSION = 'prior-human-questions-v1'
MAX_CONTEXT_ITEMS = 10
MAX_CONTEXT_BYTES = 16_384
MAX_QUESTION_BYTES = 4_000
INVALID_QUESTION_CONTEXT = 'invalid_question_context'


def canonical(value: Any) -> bytes:
    """The canonical encoding: sorted keys, no spaces, characters kept (not escaped), as UTF-8."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


@dataclass(frozen=True)
class ContextItem:
    """One prior human question: its turn ordinal, its text and the ID of its answer (or None)."""

    ordinal: int
    question: str
    answer_id: str | None = None

    def document(self) -> dict[str, Any]:
        return {'answer_id': self.answer_id, 'ordinal': self.ordinal, 'question': self.question}

    def item_bytes(self) -> int:
        """The length of the canonical encoding of this item."""
        return len(canonical(self.document()))


@dataclass(frozen=True)
class QuestionContext:
    """0 to 10 context items in ascending ordinal, at most 16,384 item bytes in total."""

    items: tuple[ContextItem, ...]

    def __post_init__(self) -> None:
        try:
            valid = (isinstance(self.items, tuple) and len(self.items) <= MAX_CONTEXT_ITEMS
                     and all(_valid_item(item) for item in self.items)
                     and all(a.ordinal < b.ordinal for a, b in zip(self.items, self.items[1:], strict=False))
                     and sum(item.item_bytes() for item in self.items) <= MAX_CONTEXT_BYTES)
        except (TypeError, ValueError, UnicodeError):
            valid = False
        if not valid:
            raise EvidenceError(INVALID_QUESTION_CONTEXT)

    def documents(self) -> list[dict[str, Any]]:
        return [item.document() for item in self.items]

    def digest(self) -> str:
        """The lowercase hex SHA-256 of the canonical encoding of the item list."""
        return context_digest(self.documents())

    def item_bytes(self) -> int:
        return sum(item.item_bytes() for item in self.items)


def context_digest(documents: list[dict[str, Any]]) -> str:
    """The ``context_digest`` of a list of item documents in ascending ordinal (the empty list gives the digest of ``[]``)."""
    return hashlib.sha256(canonical(documents)).hexdigest()


def _valid_item(item: Any) -> bool:
    if not isinstance(item, ContextItem) or type(item.ordinal) is not int or not 1 <= item.ordinal <= 500:
        return False
    if not isinstance(item.question, str) or '\x00' in item.question or len(item.question.encode('utf-8')) > MAX_QUESTION_BYTES:
        return False
    return item.answer_id is None or isinstance(item.answer_id, str) and str(uuid.UUID(item.answer_id)) == item.answer_id
