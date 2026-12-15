"""Pure rules of the conversation owner: settings, blank text, turn states and context selection (S15 AC2, AC5, AC7).

No I/O. The store and the HTTP adapter both use these functions, so one rule gives each
fact (IMPLEM-021, IMPLEM-023).
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from smi_assistant.context import ContextItem, canonical

# Blank text (contract definition): the Unicode White_Space characters plus the information separators
# U+001C–U+001F, ZERO WIDTH SPACE and ZERO WIDTH NO-BREAK SPACE. The client (composer.mjs) holds the same list.
BLANK_RANGES: tuple[tuple[int, int], ...] = (
    (0x0009, 0x000D), (0x001C, 0x001F), (0x0020, 0x0020), (0x0085, 0x0085), (0x00A0, 0x00A0), (0x1680, 0x1680),
    (0x2000, 0x200B), (0x2028, 0x2029), (0x202F, 0x202F), (0x205F, 0x205F), (0x3000, 0x3000), (0xFEFF, 0xFEFF))
BLANK_CODE_POINTS: frozenset[int] = frozenset(point for start, end in BLANK_RANGES for point in range(start, end + 1))

MAX_TEXT_BYTES = 4_000
MAX_TITLE_CODE_POINTS = 120
MAX_TURNS = 500
MAX_VERSION = 2_147_483_647
MAX_CONTEXT_TURNS = 10
MAX_CONTEXT_BYTES = 16_384
#: The most bytes that an answer ID adds to an item whose answer ID is null: a quoted canonical UUID in place of ``null``
#: (S15-R1-C3). The send-time byte bound counts this reserve, so the item with its fixed answer ID still fits at preparation.
ANSWER_ID_RESERVE = len(canonical(str(uuid.UUID(int=0)))) - len(canonical(None))
INTERRUPTION_SECONDS = 120
FIRST_INPUT_CUT = 200

TURN_STATES = ('accepted', 'cancelled', 'preparing', 'interrupted', 'complete', 'partial', 'invalid', 'unavailable')
FINAL_STATES = frozenset({'cancelled', 'interrupted', 'complete', 'partial', 'invalid', 'unavailable'})
CONVERSATION_STATES = ('active', 'deleted', 'expired')
DRAFT_STATES = ('empty', 'saved', 'expired')
DISPOSITIONS = ('included', 'omitted', 'cancelled')
CONTEXT_BYTE_LIMIT = 'context_byte_limit'
QUESTION_STATES = ('kept', 'removed')
# The marker of an answer that exists but that the reader cannot read (not found, synthetic excluded, damaged).
UNREADABLE_ANSWER = 'unreadable_answer'


def is_blank(text: str) -> bool:
    """Whether every code point of ``text`` is in ``BLANK_CODE_POINTS`` (the empty text is blank)."""
    return all(ord(character) in BLANK_CODE_POINTS for character in text)


def storable(text: Any) -> bool:
    """Whether ``text`` is a string that PostgreSQL keeps: strict UTF-8 and no U+0000."""
    if not isinstance(text, str) or '\x00' in text:
        return False
    try:
        text.encode('utf-8')
    except UnicodeEncodeError:
        return False
    return True


def text_bytes(text: str) -> int:
    return len(text.encode('utf-8'))


def valid_input(text: Any) -> bool:
    """A turn input: storable, not blank, at most 4,000 UTF-8 bytes."""
    return storable(text) and not is_blank(text) and text_bytes(text) <= MAX_TEXT_BYTES


def valid_title(title: Any) -> bool:
    """A conversation title: null, or storable, not blank, 1 to 120 code points."""
    return title is None or storable(title) and not is_blank(title) and 1 <= len(title) <= MAX_TITLE_CODE_POINTS


def valid_draft(text: Any) -> bool:
    """A draft text: storable, at most 4,000 UTF-8 bytes; blank text is allowed."""
    return storable(text) and text_bytes(text) <= MAX_TEXT_BYTES


def version_value(value: Any) -> bool:
    """An integer from 0 to 2,147,483,647 (a boolean is never an integer)."""
    return type(value) is int and 0 <= value <= MAX_VERSION


@dataclass(frozen=True)
class ConversationSettings:
    """The validated ``[conversations]`` section. Storage is on only when ``enabled`` is true."""

    enabled: bool
    retention_days: int
    draft_retention_days: int
    max_context_turns: int
    max_context_bytes: int

    def __post_init__(self) -> None:
        if (type(self.enabled) is not bool or not all(type(value) is int for value in (
                self.retention_days, self.draft_retention_days, self.max_context_turns, self.max_context_bytes))
                or not 1 <= self.retention_days <= 3650 or not 1 <= self.draft_retention_days <= self.retention_days
                or not 0 <= self.max_context_turns <= MAX_CONTEXT_TURNS or not 0 <= self.max_context_bytes <= MAX_CONTEXT_BYTES):
            raise ValueError('invalid_conversation_settings')

    def document(self) -> dict[str, Any]:
        return {'enabled': self.enabled, 'retention_days': self.retention_days, 'draft_retention_days': self.draft_retention_days,
                'max_context_turns': self.max_context_turns, 'max_context_bytes': self.max_context_bytes}


def turn_state(turn: Mapping[str, Any], answer: Mapping[str, Any] | str | None, now: datetime) -> str:
    """The one turn state rule (AC7). ``turn`` has ``cancelled_at`` and ``preparation_started_at`` (aware times or None).

    ``answer`` is None when no answer row exists, ``UNREADABLE_ANSWER`` when the reader cannot read it,
    else the ``KnowledgeAssistant.read`` result with ``recorded_at`` as an aware time. ``now`` is database time.
    """
    bound = timedelta(seconds=INTERRUPTION_SECONDS)
    if turn.get('cancelled_at') is not None:
        return 'cancelled'
    if answer is None:
        started = turn.get('preparation_started_at')
        if started is None:
            return 'accepted'
        return 'preparing' if now <= started + bound else 'interrupted'
    if not isinstance(answer, Mapping):
        return 'unavailable'
    status = answer.get('status')
    if status == 'in_progress':
        recorded = answer.get('recorded_at')
        if not isinstance(recorded, datetime):
            return 'unavailable'
        return 'preparing' if now <= recorded + bound else 'interrupted'
    if status == 'transport_uncertain':
        return 'interrupted'
    if status == 'succeeded':
        if answer.get('usable') is not True:
            return 'unavailable'
        stated = answer.get('limits')
        limits = stated if isinstance(stated, list) else []
        complete = answer.get('limitation') == 'bounded_support' and 'model_input_fact_limit_reached' not in limits
        return 'complete' if complete else 'partial'
    if status == 'empty':
        return 'partial'
    if status in {'invalid', 'incomplete'}:
        return 'invalid'
    return 'unavailable'


@dataclass(frozen=True)
class Candidate:
    """A prior turn that the context window examines, with its current answer ID (or None)."""

    turn_id: str
    ordinal: int
    question: str
    cancelled: bool
    answer_id: str | None

    def item(self) -> ContextItem:
        return ContextItem(self.ordinal, self.question, self.answer_id)

    def counted_bytes(self) -> int:
        """The size that the send-time byte bound counts: the item bytes plus the answer-ID reserve when no answer exists yet."""
        return self.item().item_bytes() + (ANSWER_ID_RESERVE if self.answer_id is None else 0)


def select_context(candidates: Sequence[Candidate], max_bytes: int) -> list[tuple[Candidate, str, str | None, int]]:
    """Classify the examined prior turns, newest first (AC5).

    Return ``(candidate, disposition, reason, item_bytes)`` for each candidate in the given order. A cancelled
    turn is ``cancelled``; a turn whose counted bytes (``Candidate.counted_bytes``, S15-R1-C3) would make the
    counted total exceed ``max_bytes`` is ``omitted`` with ``context_byte_limit`` and the examination continues;
    each other turn is ``included``. ``item_bytes`` is the length of the item as it is now.
    """
    total = 0
    result: list[tuple[Candidate, str, str | None, int]] = []
    for candidate in candidates:
        size, counted = candidate.item().item_bytes(), candidate.counted_bytes()
        if candidate.cancelled:
            result.append((candidate, 'cancelled', None, size))
        elif total + counted > max_bytes:
            result.append((candidate, 'omitted', CONTEXT_BYTE_LIMIT, size))
        else:
            total += counted
            result.append((candidate, 'included', None, size))
    return result
