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
- Capped header lists (``CappedList``, S12-gate8): a list with a count and a truncated
  flag (R9, R15, R18, R19) stays a list. The values of its items become unreadable first,
  except the identity keys; an oldest item leaves only when that is not sufficient; the
  truncated flag is set after the budget (fewer items than the count).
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
class CappedList:
    """One capped list in the header of an S12 read (S12-gate8).

    ``path`` names the list from the top of ``data``, for example ``('campaign',
    'interpretations')``. ``count`` and ``truncated`` are keys of the object that holds the
    list, or paths from the top of ``data`` when another object holds them (the SR3
    ``unresolved`` lists of S26 keep their counts in ``unresolved_counts``). The ``identity``
    keys of an item never become unreadable.
    """

    path: tuple[str, ...]
    identity: frozenset[str]
    count: str | tuple[str, ...]
    truncated: str | tuple[str, ...]

    @property
    def count_at(self) -> tuple[str, ...]:
        """The path of the count from the top of ``data``."""
        return self.count if isinstance(self.count, tuple) else self.path[:-1] + (self.count,)

    @property
    def truncated_at(self) -> tuple[str, ...]:
        """The path of the truncated flag from the top of ``data``."""
        return self.truncated if isinstance(self.truncated, tuple) else self.path[:-1] + (self.truncated,)


@dataclass(frozen=True)
class ReplyShape:
    """How one S12 read fits the budget.

    ``code`` marks a value of the read that cannot fit. A paged read names its list
    (``page``), the code of an item that cannot fit (``item_code``), ``cursor(query,
    items, held)`` (the ``next_cursor`` after the first ``held`` items) and the longest
    ``next_cursor`` of its domain, so that the header is measured at its largest.
    ``lists`` declares each capped list of the header.
    """

    code: str
    page: str | None = None
    item_code: str | None = None
    cursor: Callable[[Any, list, int], str] | None = None
    longest_cursor: str | None = None
    lists: tuple[CappedList, ...] = ()

    def __post_init__(self):
        if self.page is not None and (self.item_code is None or self.cursor is None or self.longest_cursor is None):
            raise ValueError('a paged reply shape needs an item code, a cursor and the longest cursor')


def _located(data: dict, capped: CappedList) -> tuple[dict, list] | None:
    """The object that holds the capped list and the list, or None when the read has no such list (an unreadable parent)."""
    holder: Any = data
    for key in capped.path[:-1]:
        holder = holder.get(key) if isinstance(holder, dict) else None
    items = holder.get(capped.path[-1]) if isinstance(holder, dict) else None
    return (holder, items) if isinstance(items, list) else None


def _owned(result: dict, parents: tuple[str, ...]) -> dict | None:
    """The object at ``parents`` below ``result``, each object on the way replaced by a copy; None when one is not an object."""
    holder = result
    for key in parents:
        if not isinstance(holder.get(key), dict):
            return None
        holder[key] = holder = dict(holder[key])
    return holder


def _copied(value: dict, lists: tuple[CappedList, ...]) -> dict:
    """A copy of ``value`` that ``_fit`` can change: the top object, each parent of a capped list or of its flag, the list and its items."""
    result = dict(value)
    for capped in lists:
        _owned(result, capped.truncated_at[:-1])
        holder = _owned(result, capped.path[:-1])
        if holder is not None and isinstance(holder.get(capped.path[-1]), list):
            holder[capped.path[-1]] = [dict(item) if isinstance(item, dict) else item for item in holder[capped.path[-1]]]
    return result


def _at(data: dict, path: tuple[str, ...]) -> tuple[dict, str] | None:
    """The object that holds the last key of ``path`` and that key, or None when a parent is not an object."""
    holder: Any = data
    for key in path[:-1]:
        holder = holder.get(key) if isinstance(holder, dict) else None
    return (holder, path[-1]) if isinstance(holder, dict) else None


def _flagged(value: dict, lists: tuple[CappedList, ...]) -> None:
    """Set each truncated flag from the list as it is now: true when it holds fewer items than its count."""
    for capped in lists:
        found, count, flag = _located(value, capped), _at(value, capped.count_at), _at(value, capped.truncated_at)
        if found is not None and count is not None and flag is not None and type(count[0].get(count[1])) is int:
            flag[0][flag[1]] = len(found[1]) < count[0][count[1]]


def _slots(value: dict, lists: tuple[CappedList, ...], keep: frozenset[str]) -> list[tuple[int, dict, str]]:
    """Each value that may become unreadable, with its size: the item values of a capped list except identity keys, and each other value."""
    lists_at = {capped.path: capped for capped in lists}
    fixed = {path for capped in lists for path in (capped.count_at, capped.truncated_at)}
    parents = {path[:index] for capped in lists for path in (capped.path, *fixed) for index in range(1, len(path))}
    slots: list[tuple[int, dict, str]] = []

    def walk(holder: dict, prefix: tuple[str, ...]) -> None:
        for key, child in holder.items():
            path = prefix + (key,)
            if path in lists_at and isinstance(child, list):
                identity = lists_at[path].identity
                slots.extend((len(encoded(v)), item, k) for item in child if isinstance(item, dict) for k, v in item.items() if k not in identity)
            elif path in parents and isinstance(child, dict):
                walk(child, path)
            elif path not in fixed and not (prefix == () and key in keep):
                slots.append((len(encoded(child)), holder, key))
    walk(value, ())
    return slots


def _fit(value: Any, limit: int, code: str, lists: tuple[CappedList, ...] = (), keep: frozenset[str] = frozenset()) -> Any:
    """Return ``value`` fitted to ``limit`` bytes by the reader rule, with the truncated flag of each capped list set after the budget.

    First the largest values (not ``keep``, not an identity key of a capped item) become
    the unreadable value of ``code``; then the oldest (last) item leaves, one at a time,
    from the capped list with the most items (then the largest last item). A value that still cannot fit becomes the
    unreadable value.
    """
    marker = unreadable(code)
    if not isinstance(value, dict):
        return value if len(encoded(value)) <= limit else marker
    result = _copied(value, lists)
    _flagged(result, lists)
    size = len(encoded(result))
    if size <= limit:
        return result
    small = len(encoded(marker))
    for part, holder, key in sorted(_slots(result, lists, keep), key=lambda slot: slot[0], reverse=True):
        if size <= limit or part <= small:
            break
        holder[key], size = marker, size - part + small
    while size > limit:
        found = [items for items in (_located(result, capped) for capped in lists) if items is not None and items[1]]
        if not found:
            break
        max(found, key=lambda pair: (len(pair[1]), len(encoded(pair[1][-1]))))[1].pop()
        _flagged(result, lists)
        size = len(encoded(result))
    return result if size <= limit else marker


def bounded(result: ApiRead, shape: ReplyShape, query: Any = None) -> ApiRead:
    """Fit the ``data`` of one S12 read to its byte budget by the reader rule; a withheld read stays unchanged."""
    if result.content_state == 'withheld':
        return result
    budget, data = read_data_budget(result.frontier, result.allowed_actions), result.data
    if shape.page is None:
        return dataclasses.replace(result, data=_fit(data, budget, shape.code, shape.lists))
    key, items, item_code = shape.page, data[shape.page], shape.item_code or shape.code
    header = _fit({**data, key: [], 'next_cursor': shape.longest_cursor}, budget - len(encoded(unreadable(item_code))), shape.code,
                  shape.lists, frozenset({key, 'next_cursor'}))
    used, held = len(encoded(header)), list[Any]()
    for item in items:
        size = len(encoded(item)) + (1 if held else 0)
        if used + size > budget:
            if held:
                break
            item = _fit(item, budget - used, item_code)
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
    """A command parser behind the writer rule: the whole body is storable text before the parser and any owner call.

    ``first``, when given, runs before the writer rule and the parser (S15: the owner's storage, authority and expiry step).
    """

    def __init__(self, parse: Callable[[dict, dict], Any], reason: str | None, first: Callable[[], None] | None = None):
        self.parse, self.reason, self.first = parse, reason, first

    def __call__(self, document: dict, captures: dict) -> Any:
        if self.first is not None:
            self.first()
        storable(document, self.reason)
        return self.parse(document, captures)


def read(pattern: str, parse: Callable[[dict, dict], Any], execute: Callable[[Any, Any], ApiRead], shape: ReplyShape) -> Route:
    """The one registration of an S12 read."""
    return Route('GET', pattern, parse, Bounded(execute, shape), reasons=True)


def command(pattern: str, parse: Callable[[dict, dict], Any], execute: Callable[[Any, Any], ApiRead], reason: str | None = None, *,
            first: Callable[[], None] | None = None) -> Route:
    """The one registration of an S12 command; ``reason`` is the refusal reason of text that storage cannot keep.

    ``first`` runs before the writer rule and the parser, so its effect stays when the body is refused.
    """
    return Route('POST', pattern, Admitted(parse, reason, first), execute, reasons=True)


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
