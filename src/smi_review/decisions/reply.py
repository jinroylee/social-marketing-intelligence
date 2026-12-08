"""The S12 reply budget: one byte measure, the reader rule on every S12 read and the writer rule in every S12 command (S12-R3-B1).

Every S12 route registers through ``read`` or ``command``; no other registration path exists.

- One measure: ``contracts.encoded`` (the response serialization) against
  ``contracts.read_data_budget`` (the bytes that ``data`` can use in the envelope).
- Reader rule (``Bounded``): the ``data`` of each S12 read fits the budget. A paged read
  holds at most ``limit`` items and stops before the next item would not fit; it holds
  at least one item, and ``next_cursor`` then names its last item (S12-R2-C2). An item
  or a value of the read that cannot fit becomes ``{"state": "unreadable", "code": ...}``,
  the largest values first, so no S12 read answers HTTP 500 for size. Only a stored value
  that no command admits (old or hand-edited data) can need this.
- Writer rule (``Admitted`` and the command checks): every string of a command body is
  text that storage keeps (strict UTF-8 and no U+0000); R6 refuses a repeated support ID
  or unknown code; R1 and R2 refuse a brief whose exact read (R9) would not fit, with room
  for the 20 interpretation outcomes that R9 lists (S12-R3-C2).
- Cursor domain: R10, R11, R13 and R14 take a decimal cursor up to 2,147,483,647
  (S12-R3-B2).
"""

from __future__ import annotations

import dataclasses
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from smi_campaigns import reads as campaign_reads
from smi_campaigns.comparison import structured_profile
from smi_campaigns.reads import BRIEF_KEYS, MAX_READABLE_COUNT

from ..api.contracts import LONGEST_INSTANT, ApiRead, encoded, read_data_budget
from ..api.router import Route
from .faults import invalid
from .text import cut

MAX_CURSOR = campaign_reads.MAX_POSITION
R9_ACTIONS = ('revise_brief', 'interpret_criteria', 'prepare_comparison', 'recommend')
_DECIMAL = re.compile(r'0|[1-9][0-9]{0,9}')
_LONGEST_ID = str(uuid.UUID(int=0))
# R9 lists at most 20 outcomes; a status is a stored code and a reason an owner code (ASCII, short).
_WORST_OUTCOME = {'interpretation_id': _LONGEST_ID, 'status': 'transport_uncertain', 'reason': 'x' * 200}
# The R9 route state: a capability status, an execution mode and an owner code (ASCII, short).
_WORST_ROUTE = {'status': 'unavailable', 'execution_mode': 'simulated', 'reason': 'x' * 200}


def unreadable(code: str) -> dict[str, str]:
    """The shape of every unreadable S12 stored value (AC5, E24)."""
    return {'state': 'unreadable', 'code': code}


@dataclass(frozen=True)
class ReplyShape:
    """How one S12 read fits the budget.

    ``code`` marks a value of the read that cannot fit. A paged read names its list
    (``page``), the code of an item that cannot fit (``item_code``), ``cursor(query,
    items, held)`` (the ``next_cursor`` after the first ``held`` items) and the longest
    ``next_cursor`` of its domain, so that the header is measured at its largest.
    """

    code: str
    page: str | None = None
    item_code: str | None = None
    cursor: Callable[[Any, list, int], str] | None = None
    longest_cursor: str | None = None

    def __post_init__(self):
        if self.page is not None and (self.item_code is None or self.cursor is None or self.longest_cursor is None):
            raise ValueError('a paged reply shape needs an item code, a cursor and the longest cursor')


def _shrink(value: Any, limit: int, code: str, keep: frozenset[str] = frozenset()) -> Any:
    """Return ``value`` when it fits ``limit`` bytes; else replace its largest values (not ``keep``) by the unreadable value."""
    size = len(encoded(value))
    if size <= limit:
        return value
    marker = unreadable(code)
    if not isinstance(value, dict):
        return marker
    small, result = len(encoded(marker)), dict(value)
    for part, key in sorted(((len(encoded(v)), k) for k, v in result.items() if k not in keep), reverse=True):
        if size <= limit or part <= small:
            break
        result[key], size = marker, size - part + small
    return result


def bounded(result: ApiRead, shape: ReplyShape, query: Any = None) -> ApiRead:
    """Fit the ``data`` of one S12 read to its byte budget by the reader rule; a withheld read stays unchanged."""
    if result.content_state == 'withheld':
        return result
    budget, data = read_data_budget(result.frontier, result.allowed_actions), result.data
    if shape.page is None:
        return dataclasses.replace(result, data=_shrink(data, budget, shape.code))
    key, items, item_code = shape.page, data[shape.page], shape.item_code or shape.code
    header = _shrink({**data, key: [], 'next_cursor': shape.longest_cursor}, budget - len(encoded(unreadable(item_code))), shape.code,
                     frozenset({key, 'next_cursor'}))
    used, held = len(encoded(header)), list[Any]()
    for item in items:
        size = len(encoded(item)) + (1 if held else 0)
        if used + size > budget:
            if held:
                break
            item = _shrink(item, budget - used, item_code)
            size = len(encoded(item))
        held.append(item)
        used += size
    cursor = data['next_cursor'] if len(held) == len(items) or shape.cursor is None else shape.cursor(query, items, len(held))
    return dataclasses.replace(result, data={**header, key: held, 'next_cursor': cursor})


class Bounded:
    """A read executor with its reply shape: the result passes ``bounded`` before the envelope."""

    def __init__(self, execute: Callable[[Any, Any], ApiRead], shape: ReplyShape):
        self.execute, self.shape = execute, shape

    def __call__(self, context, query) -> ApiRead:
        return bounded(self.execute(context, query), self.shape, query)


def storable(value: Any, reason: str | None) -> None:
    """Raise 400 ``invalid_request`` with ``reason`` when a string of ``value`` is not strict UTF-8 or holds U+0000."""
    if isinstance(value, str):
        try:
            value.encode()
        except UnicodeEncodeError:
            raise invalid(reason) from None
        if '\x00' in value:
            raise invalid(reason)
    elif isinstance(value, dict):
        for key, item in value.items():
            storable(key, reason)
            storable(item, reason)
    elif isinstance(value, list):
        for item in value:
            storable(item, reason)


class Admitted:
    """A command parser behind the writer rule: the whole body is storable text before the parser and any owner call."""

    def __init__(self, parse: Callable[[dict, dict], Any], reason: str | None):
        self.parse, self.reason = parse, reason

    def __call__(self, document: dict, captures: dict) -> Any:
        storable(document, self.reason)
        return self.parse(document, captures)


def read(pattern: str, parse: Callable[[dict, dict], Any], execute: Callable[[Any, Any], ApiRead], shape: ReplyShape) -> Route:
    """The one registration of an S12 read."""
    return Route('GET', pattern, parse, Bounded(execute, shape), reasons=True)


def command(pattern: str, parse: Callable[[dict, dict], Any], execute: Callable[[Any, Any], ApiRead], reason: str | None = None) -> Route:
    """The one registration of an S12 command; ``reason`` is the refusal reason of text that storage cannot keep."""
    return Route('POST', pattern, Admitted(parse, reason), execute, reasons=True)


def decimal_cursor(raw: str, minimum: int) -> int:
    """Parse a decimal cursor from ``minimum`` to 2,147,483,647 (no sign, no leading zero), else 400 with reason null."""
    if not _DECIMAL.fullmatch(raw) or not minimum <= int(raw) <= MAX_CURSOR:
        raise invalid()
    return int(raw)


def repeats(values: Any) -> bool:
    """Whether a list holds one JSON value two or more times."""
    return isinstance(values, list) and len({encoded(value) for value in values}) != len(values)


def brief_data(found: dict) -> dict:
    """The R9 ``data`` of one ``read_brief`` result without ``checked_at``: the text cut, except ``document.original_input``."""
    document = found['document']
    original = document.get('original_input') if isinstance(document, dict) and 'objective' in document else None
    if original is None:
        return cut(found)
    data = cut({**found, 'document': {k: v for k, v in document.items() if k != 'original_input'}})
    data['document']['original_input'] = original
    return data


def brief_fits(document: dict, recorded_by: str) -> bool:
    """Whether the exact read (R9) of ``document`` saved by ``recorded_by`` fits the budget with its other values at their longest.

    ``document`` is the owner's normalized brief document (``Brief.document()``); the
    profile is the one that the owner saves with it. The versions and the count are the
    largest readable integers, and R9 lists 20 outcomes of the longest status.
    """
    found = {'brief_id': _LONGEST_ID, 'campaign_id': _LONGEST_ID, 'version': MAX_READABLE_COUNT,
             'document': {key: document[key] for key in BRIEF_KEYS if key in document},
             'executable_profile': structured_profile(document, _LONGEST_ID, MAX_READABLE_COUNT), 'recorded_by': recorded_by,
             'recorded_at': LONGEST_INSTANT, 'current_brief_version': MAX_READABLE_COUNT, 'interpretations': [_WORST_OUTCOME] * 20,
             'interpretation_count': MAX_READABLE_COUNT, 'interpretations_truncated': False, 'interpretation_route': _WORST_ROUTE}
    return len(encoded(brief_data(found))) <= read_data_budget(None, R9_ACTIONS)
