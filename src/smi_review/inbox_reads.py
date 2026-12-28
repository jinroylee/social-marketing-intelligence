"""The N1 inbox and email channel reads NR1-NR3 and commands NC1-NC3 under ``/api/v1`` (S29 AC13, AC14).

Every route registers through ``decisions.reply``. Executors call only the event ports of the five owners (``event_refs``
and ``event_item``) and the notification owner (``Notifications``); this module holds no SQL. One projection makes the item
of NR1 and NR2.

NR1 merges the newest events of the five owners, so it lists each event, registered or not. A failure of one owner keeps
the items of the others. NR1 and NR2 are governed by the owner metadata of their item reads. NR3 and each receipt are
source-free, and NR3 is the one reply that holds the two email addresses. No command opens a connection to a mail server.
"""

from __future__ import annotations

import base64
import binascii
import dataclasses
import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import unquote

import psycopg

from smi_ingestion.event_pages import INVALID_EVENT_PAGE, canonical_uuid, parse_position, position_order, unreadable
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import DAMAGED
from smi_notifications import Notifications, codes

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed, encoded, owner_metadata_valid, utc
from .api.router import Route
from .decisions import reply
from .decisions.faults import invalid

AVAILABLE, UNAVAILABLE = 'available', 'unavailable'
OWNER_STATES = (AVAILABLE, UNAVAILABLE)
START, END = 'start', 'end'
PAGE_ITEMS = 25
MAX_CURSOR = 1_024
LIST_PUBLICATIONS, DETAIL_PUBLICATIONS = 20, 100
MAX_DELIVERIES = 11
NOT_REGISTERED = {'disposition': codes.NOT_REGISTERED,
                  **dict.fromkeys(('state', 'reason', 'delivery_id', 'attempt_count', 'next_attempt_at', 'finished_at', 'simulated'))}
LIMITS = {'market_coverage_unknown': True, 'email_accepted_is_not_received': True, 'evidence_in_email': False}
NOT_FOUND_REASONS = (codes.EVENT_NOT_FOUND, codes.DELIVERY_NOT_FOUND)


# Faults.

def n1_fault(code: str, *, post: bool) -> ApiFault:
    """The error of one owner code by the refusal table of AC14; a code outside it is 503 ``unavailable`` with a null reason."""
    detail = {'reason': code}
    if code in NOT_FOUND_REASONS:
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail=detail)
    if code == codes.INVALID_PAYLOAD:
        return invalid(code)
    if code == codes.OPERATOR_REQUIRED:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail=detail)
    if code in codes.REFUSAL_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail=detail)
    retry = api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE if post else api_codes.RETRY_SAME_READ
    return ApiFault(api_codes.UNAVAILABLE, 503, retry, detail={'reason': None})


def owner_call(operation: Callable[..., Any], *args: Any, post: bool = False, **options: Any) -> Any:
    """Run one call of the notification owner; a refusal maps by ``n1_fault`` and a database failure is 503."""
    try:
        return operation(*args, **options)
    except EvidenceError as error:
        raise n1_fault(error.code, post=post) from None
    except psycopg.Error:
        raise n1_fault('', post=post) from None


# Cursor and parsers.

def cursor_text(texts: list[str]) -> str:
    """The unpadded base64url text of the canonical JSON of the five texts."""
    return base64.urlsafe_b64encode(json.dumps(texts, separators=(',', ':')).encode()).rstrip(b'=').decode()


def cursor_texts(raw: str) -> list[str]:
    """The five texts of a cursor (one for each owner kind: ``start``, ``end`` or a position); 400 for each other text."""
    try:
        if len(raw) > MAX_CURSOR:
            raise ValueError('too long')
        texts = json.loads(base64.b64decode(raw + '=' * (-len(raw) % 4), altchars=b'-_', validate=True))
        if (not isinstance(texts, list) or len(texts) != len(codes.OWNER_KINDS) or texts in ([START] * len(texts), [END] * len(texts))
                or not all(text in (START, END) or parse_position(text) for text in texts) or cursor_text(texts) != raw):
            raise ValueError('not a cursor')
    except (ValueError, binascii.Error, RecursionError):
        raise invalid() from None
    return texts


@dataclass
class PageQuery:
    """One NR1 request. The executor sets ``merged``; the reply budget then asks it for the cursor of a shorter page."""

    texts: list[str]
    merged: Merge | None = None


def page_query(document: dict, captures: dict) -> PageQuery:
    """NR1: the one optional query key ``cursor``."""
    if not set(document) <= {'cursor'} or any(len(values) != 1 for values in document.values()):
        raise invalid()
    return PageQuery(cursor_texts(document['cursor'][0]) if 'cursor' in document else [START] * len(codes.OWNER_KINDS))


def _path_id(value: str, reason: str) -> str:
    """The canonical form of a path ID; each form that ``uuid.UUID`` accepts is one."""
    identity = canonical_uuid(unquote(value))
    if identity is None:
        raise n1_fault(reason, post=False)
    return identity


def event_query(document: dict, captures: dict) -> str:
    """NR2: no query key and an event ID."""
    if document:
        raise invalid()
    return _path_id(captures['event_id'], codes.EVENT_NOT_FOUND)


def channel_query(document: dict, captures: dict) -> None:
    """NR3: no query key."""
    if document:
        raise invalid()


def _payload(document: dict, *names: str) -> dict:
    """The payload of a command body with exactly ``request_id`` and ``payload``, and exactly ``names`` in the payload."""
    payload = document.get('payload')
    if set(document) != {'request_id', 'payload'} or not isinstance(payload, dict) or set(payload) != set(names):
        raise invalid(codes.INVALID_PAYLOAD)
    return payload


def attention_command(document: dict, captures: dict) -> dict:
    """NC1 body: ``{state}``."""
    payload = _payload(document, 'state')
    if payload['state'] not in codes.ATTENTION_STATES:
        raise invalid(codes.INVALID_PAYLOAD)
    return {'request_id': document['request_id'], 'state': payload['state'], 'event_id': _path_id(captures['event_id'], codes.EVENT_NOT_FOUND)}


def channel_command(document: dict, captures: dict) -> dict:
    """NC2 body: ``{action, configuration_digest, expected_version}``; the owner checks the form of the values before any SQL."""
    return {'request_id': document['request_id'], **_payload(document, 'action', 'configuration_digest', 'expected_version')}


def reissue_command(document: dict, captures: dict) -> dict:
    """NC3 body: an empty payload."""
    _payload(document)
    return {'request_id': document['request_id'], 'delivery_id': _path_id(captures['delivery_id'], codes.DELIVERY_NOT_FOUND)}


# Projections.

def marked(value: Any) -> Any:
    """``value`` with each stored value that cannot be read as the unreadable marker."""
    if value is DAMAGED:
        return unreadable()
    if isinstance(value, dict):
        return {key: marked(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [marked(item) for item in value]
    return value


def item_data(item: Mapping[str, Any], state: Mapping[str, Any] | None, publications: int) -> dict[str, Any]:
    """The item of NR1 and NR2: the owner part with at most ``publications`` publications, the attention and the email part.

    ``state`` is the stored entry of the notification owner. An entry of another kind with the same ID is not of this event.
    """
    availability = item['availability']
    if 'publications' in availability:
        found = availability['publications']
        availability = {**availability, 'publications': found[:publications], 'publication_count': len(found), 'publications_truncated': len(found) > publications}
    own = state if state is not None and state['kind'] == item['owner_kind'] else None
    return marked({**{key: item[key] for key in ('event_id', 'owner_kind', 'created_at', 'outcome', 'subject_id', 'href', 'history')},
                   'availability': availability, 'campaign': item['campaign'],
                   'attention': own['attention'] if own else {'state': codes.UNREAD, 'changed_at': None}, 'email': own['email'] if own else NOT_REGISTERED})


def lost_item(kind: str, reference: Mapping[str, Any]) -> dict[str, Any]:
    """The item of an event whose owner read failed: its identity, and the marker in each part that needs the owner."""
    return {**{key: reference[key] for key in ('event_id', 'created_at', 'outcome', 'subject_id')}, 'owner_kind': kind, 'href': unreadable(),
            'history': unreadable(), 'availability': unreadable(), 'campaign': unreadable()}


def result_statement(item: Mapping[str, Any], deliveries: list[dict[str, Any]]) -> dict[str, Any]:
    """The ten installed keys of a result. Each value is a code, a stored value of the item or the marker."""
    task = item['owner_kind'] == codes.TASK_COMPLETION
    availability, history = item['availability'], item['history']
    evidence: Any
    if 'state' in availability:
        evidence = unreadable()
    elif task:
        evidence = AVAILABLE if availability['available_members'] else UNAVAILABLE
    else:
        evidence = availability['current_support']
    return {'decision': item['outcome'],
            'population': (history['requested_inputs'] if 'requested_inputs' in history else unreadable()) if task else None,
            'market_coverage': 'unknown', 'source_coverage': 'requested_inputs' if task else 'saved_window', 'time_window': item['created_at'],
            'method_versions': {'owner_kind': item['owner_kind'], 'template_version': deliveries[-1]['template_version'] if deliveries else None},
            'evidence': evidence, 'uncertainty': 'email_result_unknown' if item['email']['state'] == codes.UNCERTAIN else 'support_can_change',
            'freshness': 'checked_at_read', 'limits': LIMITS}


@dataclass
class Merge:
    """The merged references of one NR1 page and the position that each owner kind reaches with it."""

    texts: list[str]
    pages: dict[str, dict[str, Any]] = field(default_factory=dict)
    entries: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def close(self) -> None:
        """Order the references: newest first, then ID descending, then the kind order; keep one page."""
        found = [(kind, ref) for kind in codes.OWNER_KINDS if kind in self.pages for ref in self.pages[kind]['refs']]
        found.sort(key=lambda entry: position_order(entry[1]['position']), reverse=True)  # a stable sort keeps the kind order of equal keys
        self.entries = found[:PAGE_ITEMS]

    def cursor(self, held: int) -> str | None:
        """The cursor after the first ``held`` items; null when each owner ended and when each one is at its start."""
        texts = []
        for kind, text in zip(codes.OWNER_KINDS, self.texts, strict=True):
            page = self.pages.get(kind)
            if page is None:  # the owner ended before this page, or failed on it and keeps its text
                texts.append(text)
                continue
            shown = [ref for owner, ref in self.entries[:held] if owner == kind]
            ended = len(shown) == len(page['refs']) and page['next_before'] is None
            texts.append(END if ended else shown[-1]['position'] if shown else text)
        return None if len(set(texts)) == 1 and texts[0] in (START, END) else cursor_text(texts)


def _shorter_cursor(query: PageQuery, items: list, held: int) -> str:
    return (query.merged.cursor(held) if query.merged else None) or cursor_text(query.texts)


SHAPES = {
    'page': reply.ReplyShape(codes.VALUE_UNREADABLE, 'items', codes.VALUE_UNREADABLE, _shorter_cursor, 'x' * MAX_CURSOR),
    'event': reply.ReplyShape(codes.VALUE_UNREADABLE, lists=(
        reply.CappedList(('item', 'availability', 'publications'), frozenset({'publication_id'}), 'publication_count', 'publications_truncated'),
        reply.CappedList(('deliveries',), frozenset({'delivery_id', 'kind', 'number', 'state', 'can_reissue'}), 'delivery_count', 'deliveries_truncated'))),
    'channel': reply.ReplyShape(codes.VALUE_UNREADABLE)}


class _Owners:
    """The freshness metadata of one reply, one entry for each owner name over each item of that owner."""

    def __init__(self, checked_at: datetime):
        self.found: dict[str, list[dict[str, Any]]] = {}
        self.checked_at = checked_at

    def add(self, owners: Mapping[str, dict[str, Any]]) -> None:
        for name, owner in owners.items():
            self.found.setdefault(name, []).append(owner)

    def governed(self, data: dict[str, Any], metadata: dict[str, Any]) -> ApiRead:
        """The governed reply. Its own entry ``inbox`` changes with each shown value; the request time is the earliest owner time."""
        owners = {'inbox': {'checked_at': self.checked_at, 'frontier': _digest(data), 'expiries': []}}
        for name, found in self.found.items():
            owners[name] = {'checked_at': min(utc(owner['checked_at']) for owner in found), 'frontier': _digest([owner['frontier'] for owner in found]),
                            'expiries': [expiry for owner in found for expiry in owner['expiries']]}
        return compose_governed(data, owners, metadata=metadata, request_time=min(utc(owner['checked_at']) for owner in owners.values()))


def _digest(value: Any) -> str:
    return hashlib.sha256(encoded(value)).hexdigest()


class InboxReads:
    """The N1 adapter over the event owners and the notification owner.

    ``sender_configured`` tells whether the runtime table of the configuration of this process holds the component that sends.
    """

    def __init__(self, notifications: Notifications, actor: Callable[[], ActorContext], *, sender_configured: bool = False):
        self.notifications, self.actor, self.sender_configured = notifications, actor, sender_configured

    # Owner reads.

    def _owner_item(self, kind: str, event_id: str) -> dict[str, Any] | None:
        """The item of one owner, or None for an unknown ID. An item without valid freshness metadata raises ``ValueError``."""
        item = self.notifications.owners[kind].event_item(event_id, self.actor())
        if item is not None and not (item.get('owners') and all(owner_metadata_valid(owner) for owner in item['owners'].values())):
            raise ValueError('owner metadata')
        return item

    def _merge(self, texts: list[str]) -> tuple[Merge, dict[str, dict[str, str]]]:
        """Read one page of each owner that has more items. A position that its owner refuses is a forged cursor."""
        merge, states = Merge(texts), {}
        for kind, text in zip(codes.OWNER_KINDS, texts, strict=True):
            states[kind] = {'state': AVAILABLE}
            if text == END:
                continue
            before = None if text == START else text
            try:
                page = self.notifications.owners[kind].event_refs(self.actor(), before=before, limit=PAGE_ITEMS)
                if not all(parse_position(ref['position']) for ref in page['refs']):
                    raise ValueError('position')
                merge.pages[kind] = page
            except EvidenceError as error:
                if error.code == INVALID_EVENT_PAGE and before is not None:
                    raise invalid() from None
                states[kind] = {'state': UNAVAILABLE}
            except Exception:  # each other failure of an owner port keeps the items of the other owners
                states[kind] = {'state': UNAVAILABLE}
        merge.close()
        return merge, states

    def _states(self, event_ids: list[str]) -> dict[str, dict[str, Any]]:
        return self._stored(self.notifications.states, event_ids) or {}

    @staticmethod
    def _stored(read: Callable[[Any], Any], argument: Any) -> Any:
        """One read of the notification owner; a database without its tables has no registered event."""
        try:
            return read(argument)
        except EvidenceError as error:
            if error.code != codes.STORAGE_UNINSTALLED:
                raise n1_fault(error.code, post=False) from None
            return None
        except psycopg.Error:
            raise n1_fault('', post=False) from None

    # Reads.

    def page(self, context, query: PageQuery) -> ApiRead:
        """NR1: at most 25 events of the five owners, newest first."""
        owners = _Owners(owner_call(self.notifications.checked_at))
        query.merged, states = self._merge(query.texts)
        found = []
        for kind, reference in query.merged.entries:
            try:
                item = self._owner_item(kind, reference['event_id'])
            except Exception:  # one item that its owner cannot read shows the marker
                item = None
            if item is not None:
                owners.add(item['owners'])
            found.append(item or lost_item(kind, reference))
        stored = self._states([item['event_id'] for item in found])
        data = {'items': [item_data(item, stored.get(item['event_id']), LIST_PUBLICATIONS) for item in found],
                'next_cursor': query.merged.cursor(len(found)), 'owners': states}
        return owners.governed(data, {'selection': {'kind': 'inbox'}, 'reason': UNAVAILABLE})

    def _event_item(self, event_id: str, stored: dict[str, Any] | None) -> dict[str, Any]:
        """The item of the registered event, else of the first owner in the kind order that has the ID."""
        failed = False
        for kind in (stored['kind'],) if stored else self.notifications.owners:
            try:
                item = self._owner_item(kind, event_id)
            except Exception:  # another owner can have the ID; without one, the reply says that a read failed
                failed, item = True, None
            if item is not None:
                return item
        if stored:
            return {**lost_item(stored['kind'], stored['reference']), 'owners': {}}
        raise n1_fault('' if failed else codes.EVENT_NOT_FOUND, post=False)

    def event(self, context, event_id: str) -> ApiRead:
        """NR2: one event with its deliveries and its result statement."""
        owners = _Owners(owner_call(self.notifications.checked_at))
        stored = self._stored(self.notifications.detail, event_id)
        found = self._event_item(event_id, stored)
        owners.add(found['owners'])
        item = item_data(found, stored, DETAIL_PUBLICATIONS)
        deliveries = marked(stored['deliveries']) if stored else []
        data = {'item': item, 'deliveries': deliveries[-MAX_DELIVERIES:], 'delivery_count': len(deliveries),
                'deliveries_truncated': len(deliveries) > MAX_DELIVERIES, 'result_statement': result_statement(item, deliveries)}
        return owners.governed(data, {'selection': {'kind': 'outcome_link', 'event_id': event_id}, 'reason': UNAVAILABLE})

    def channel(self, context, query: None) -> ApiRead:
        """NR3: the channel state with the two addresses, the counts and the deliveries that need a person."""
        return ApiRead(marked({**owner_call(self.notifications.channel_status), 'sender_configured': self.sender_configured}))

    # Commands. The server actor writes; a payload names no actor, address, host or bound.

    def _operator(self) -> None:
        """The authority check of NC2 and NC3, before the payload."""
        if not self.notifications.operator:
            raise n1_fault(codes.OPERATOR_REQUIRED, post=True)

    def mark(self, context, command: dict) -> ApiRead:
        """NC1: set one event to ``read`` or ``unread``."""
        receipt = marked(owner_call(self.notifications.mark_read, command['event_id'], self.actor(), state=command['state'],
                                    request_id=command['request_id'], post=True))
        return ApiRead(receipt, receipt=receipt)

    def configure(self, context, command: dict) -> ApiRead:
        """NC2: activate the running channel configuration, or disable the current version."""
        receipt = marked(owner_call(self.notifications.configure_channel, self.actor(), post=True, **command))
        return ApiRead(receipt, receipt=receipt)

    def reissue(self, context, command: dict) -> ApiRead:
        """NC3: plan one new delivery; the runtime sends it later."""
        receipt = marked(owner_call(self.notifications.reissue, command['delivery_id'], self.actor(), request_id=command['request_id'], post=True))
        return ApiRead(receipt, receipt=receipt)

    def routes(self) -> tuple[Route, ...]:
        """NR1-NR3 and NC1-NC3, each through the S12 reply path."""
        event = '/inbox/(?P<event_id>[^/]+)'
        return (reply.read('/inbox', page_query, self.page, SHAPES['page']), reply.read(event, event_query, self.event, SHAPES['event']),
                reply.read('/notifications/channel', channel_query, self.channel, SHAPES['channel']),
                _post_only(reply.command(event + '/attention', attention_command, self.mark, codes.INVALID_PAYLOAD)),
                reply.command('/notifications/channel', channel_command, self.configure, codes.INVALID_PAYLOAD, first=self._operator),
                _post_only(reply.command('/notifications/deliveries/(?P<delivery_id>[^/]+)/reissue', reissue_command, self.reissue, codes.INVALID_PAYLOAD,
                                         first=self._operator)))


def _post_only(route: Route) -> Route:
    """The route with 405 for a GET of its path."""
    return dataclasses.replace(route, post_only=True)
