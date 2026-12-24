"""Version-1 wire contract, bounded JSON and source-free error projection."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
import math
import uuid

from smi_ingestion.evidence_sets import ActorContext

from ..http import Response
from smi_review.api import codes as api_codes
from smi_review.api.codes import ERROR_CODES, NEXT_ACTION, RETRY_KINDS

MAX_BYTES = 1_048_576
MAX_DEPTH = 32
MAX_DISPLAY_AGE_SECONDS = 300



# The only extra error keys a fault can carry; a route's own parser or fault map supplies their values.
DETAIL_KEYS = frozenset({'reason', 'expected_head', 'current_head'})


class ApiFault(Exception):
    """A fixed boundary outcome; arbitrary exception text never enters the envelope.

    ``detail`` is ``None`` or a dict with keys from ``DETAIL_KEYS`` only: a closed
    reason code and, for a head conflict, the two integer heads.

    ``data`` is ``None`` or a source-free dict of string keys and string values that becomes the ``data`` of the
    error envelope (S26: the ``current_digest`` of an S1 ``cost_definition_changed`` refusal). The shared client
    reads the error ``data`` as it reads the ``data`` of any envelope, so the ``error`` object keeps its fixed keys.
    """

    def __init__(self, code=api_codes.INVALID_REQUEST, status=400, retry_kind=api_codes.RETRY_NEW_HUMAN_REQUEST, detail=None,
                 data=None):
        self.code = code if code in ERROR_CODES else api_codes.UNAVAILABLE
        self.status = status
        self.retry_kind = retry_kind if retry_kind in RETRY_KINDS else api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE
        if detail is not None and (not isinstance(detail, dict) or not detail.keys() <= DETAIL_KEYS):
            raise ValueError('invalid fault detail')
        if data is not None and (not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in data.items())):
            raise ValueError('invalid fault data')
        self.detail, self.data = detail, data
        super().__init__(self.code)


@dataclass(frozen=True)
class PresentationSettings:
    """Engineering display defaults, independent of source retention and capture age."""

    display_max_age_seconds: int = 30
    revalidation_interval_seconds: int = 15

    def __post_init__(self):
        if (type(self.display_max_age_seconds) is not int or type(self.revalidation_interval_seconds) is not int
                or not 1 <= self.revalidation_interval_seconds <= self.display_max_age_seconds <= MAX_DISPLAY_AGE_SECONDS):
            raise ValueError('invalid presentation bounds')


@dataclass(frozen=True)
class RequestContext:
    """Trusted per-request identity and capability hints; correlation is not idempotency."""

    actor: ActorContext
    capabilities: frozenset[str]
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass(frozen=True)
class ApiRead:
    """Explicit projection with public-owner freshness, never an inferred source lease.

    Governed adapters supply all actual-input dependencies and opaque owner frontier.
    Invalid metadata withholds data, retaining only explicitly permitted metadata.
    The S10 inspector route is the first production route that supplies governed source values.
    """

    data: dict
    allowed_actions: tuple[str, ...] = ()
    content_state: str = 'source_free'
    checked_at: datetime | None = None
    frontier: dict | None = None
    display_valid_until: datetime | None = None
    dependency_expiries: tuple[datetime, ...] = ()
    metadata: dict = field(default_factory=dict)
    receipt: dict | None = None
    # Owner transaction time; when set, the router checks freshness against it instead of the process clock.
    request_time: datetime | None = None


def owner_metadata_valid(owner) -> bool:
    """Check one owner result: aware ``checked_at``, non-empty string ``frontier``, a list of aware expiries after it.

    Every time must also convert to UTC, and ``checked_at`` plus the largest
    display age (300 seconds) must stay representable; otherwise the owner value
    is broken and the read is withheld.
    """
    if not isinstance(owner, dict):
        return False
    checked, frontier, expiries = owner.get('checked_at'), owner.get('frontier'), owner.get('expiries')
    if not isinstance(checked, datetime) or checked.utcoffset() is None:
        return False
    if not isinstance(frontier, str) or not frontier or not isinstance(expiries, (list, tuple)):
        return False
    if not all(isinstance(expiry, datetime) and expiry.utcoffset() is not None for expiry in expiries):
        return False
    try:
        checked = utc(checked)
        utc(checked + timedelta(seconds=MAX_DISPLAY_AGE_SECONDS))
        return all(utc(expiry) > checked for expiry in expiries)
    except OverflowError:
        return False


def compose_governed(data: dict, owners: dict, *, metadata: dict, request_time=None) -> ApiRead:
    """Compose one governed read from the metadata each owner returned, checking every owner first.

    Any broken owner value (missing, naive or not a time, an empty frontier, or an
    expiry at or before that owner's checked time) gives a withheld read that holds
    only ``metadata``. Otherwise the checked time is the earliest owner checked time,
    the frontier is keyed by owner and the expiries are all owners' expiries together;
    ``envelope`` then bounds the deadline by the maximum display age.
    """
    if not owners or not all(owner_metadata_valid(owner) for owner in owners.values()):
        return ApiRead({}, content_state='withheld', metadata=metadata, request_time=request_time)
    checked = min(utc(owner['checked_at']) for owner in owners.values())
    expiries = tuple(utc(expiry) for owner in owners.values() for expiry in owner['expiries'])
    return ApiRead(data, content_state='governed', checked_at=checked, frontier={name: owner['frontier'] for name, owner in owners.items()},
                   display_valid_until=min(expiries, default=checked + timedelta(seconds=MAX_DISPLAY_AGE_SECONDS)), dependency_expiries=expiries,
                   metadata=metadata, request_time=request_time)


def utc(value):
    """Accept aware datetime metadata and normalize to UTC."""
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError('invalid instant')
    return value.astimezone(timezone.utc)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ApiFault()
        result[key] = value
    return result


def parse_json(raw: bytes) -> dict:
    """Reject oversized, duplicate, nonfinite, deeply nested or non-object JSON."""
    if not 0 < len(raw) <= MAX_BYTES:
        raise ApiFault(status=413)
    try:
        def invalid_constant(value):
            raise ValueError('nonfinite')
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=invalid_constant)
        if not isinstance(value, dict):
            raise ApiFault()
        pending = [(value, 1)]
        while pending:
            item, depth = pending.pop()
            if isinstance(item, (dict, list)) and depth > MAX_DEPTH:
                raise ApiFault()
            if isinstance(item, dict):
                if {'actor', 'actor_id', 'workspace', 'workspace_id', 'capabilities', 'correlation_id'} & item.keys():
                    raise ApiFault()
                pending.extend((v, depth + 1) for v in item.values())
            elif isinstance(item, list):
                pending.extend((v, depth + 1) for v in item)
            elif isinstance(item, float) and not math.isfinite(item):
                raise ApiFault()
        return value
    except (ValueError, UnicodeError, RecursionError):
        raise ApiFault() from None


def request_identity(document: dict) -> str:
    """Validate the command UUID without accepting authority or extra envelope fields."""
    if set(document) - {'request_id', 'target', 'expected_head', 'payload'}:
        raise ApiFault()
    value = document.get('request_id')
    try:
        if not isinstance(value, str) or str(uuid.UUID(value)) != value:
            raise ValueError('invalid id')
    except (ValueError, AttributeError):
        raise ApiFault() from None
    return value


def envelope(result: ApiRead, context: RequestContext, *, now: datetime,
             settings: PresentationSettings, request_id=None) -> dict:
    """Bound a display lease by every supplied dependency; fail closed on invalid metadata."""
    checked, deadline, frontier = utc(now), None, None
    state, data, actions = result.content_state, result.data, result.allowed_actions
    if state == 'governed':
        try:
            checked = utc(result.checked_at)
            if checked > utc(now) or not isinstance(result.frontier, dict) or not result.frontier:
                raise ValueError('invalid frontier')
            deadline = min(utc(result.display_valid_until), checked + timedelta(seconds=settings.display_max_age_seconds),
                           *(utc(v) for v in result.dependency_expiries))
            if deadline <= utc(now) or deadline <= checked:
                raise ValueError('expired')
            frontier = result.frontier
        except (ValueError, TypeError):
            state, data, actions, checked, deadline = 'withheld', result.metadata, (), utc(now), None
    elif state == 'withheld':
        data, actions = result.metadata, ()
    elif state != 'source_free':
        raise ApiFault(api_codes.UNAVAILABLE, 500, api_codes.RETRY_CONFIGURATION_REQUIRED)
    body = {'api_version': 1, 'kind': 'command' if request_id else 'read',
        'correlation_id': context.correlation_id, 'data': data, 'allowed_actions': list(actions),
        'checked_at': checked.isoformat(), 'frontier': frontier,
        'display_valid_until': deadline.isoformat() if deadline else None, 'content_state': state}
    if request_id:
        body['request_id'] = request_id
        if result.receipt is not None and state != 'withheld':
            body['receipt'] = result.receipt
    return body


def error_envelope(fault: ApiFault, context: RequestContext, now: datetime, *, request_id=None, reasons=False) -> dict:
    """Return only fixed error vocabulary; no submitted text or raw owner exception.

    The fault ``detail`` keys join the ``error`` object, and the fault ``data`` (else ``{}``) is the envelope
    ``data``. With ``reasons`` the ``error`` object always has ``reason`` (null when the fault has none).
    """
    result = envelope(ApiRead(dict(fault.data or {})), context, now=now, settings=PresentationSettings(), request_id=request_id)
    result['kind'] = 'error'
    result['error'] = {'code': fault.code, 'phase': 'command' if request_id else 'request',
        'retry_kind': fault.retry_kind, 'next_action': NEXT_ACTION[fault.retry_kind]}
    if reasons:
        result['error']['reason'] = None
    if fault.detail is not None:
        result['error'].update(fault.detail)
    return result


def encoded(value) -> bytes:
    """The response serialization: UTF-8 JSON without object repr fallbacks or nonfinite numbers."""
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()


# The longest ``isoformat`` of a UTC time that ``envelope`` writes.
LONGEST_INSTANT = '0000-00-00T00:00:00.000000+00:00'


def read_data_budget(frontier: dict | None, actions: tuple[str, ...]) -> int:
    """The bytes that the ``data`` of one read envelope can use so that the response stays at or below ``MAX_BYTES``.

    The other envelope keys are given their longest values (a UUID correlation ID,
    the longest times and state names), so the real envelope is never larger. A
    source-free read has the frontier ``None``.
    """
    frame = {'api_version': 1, 'kind': 'command', 'correlation_id': str(uuid.UUID(int=0)), 'data': None, 'allowed_actions': list(actions),
             'checked_at': LONGEST_INSTANT, 'frontier': frontier, 'display_valid_until': LONGEST_INSTANT, 'content_state': 'source_free'}
    return MAX_BYTES - (len(encoded(frame)) - len(b'null'))


def json_response(body: dict, status=200) -> Response:
    """Serialize bounded JSON without object repr fallbacks or nonfinite numbers."""
    raw = encoded(body)
    if len(raw) > MAX_BYTES:
        raise ApiFault(api_codes.RESPONSE_TOO_LARGE, 500, api_codes.RETRY_CONFIGURATION_REQUIRED)
    return Response(status, raw, 'application/json; charset=utf-8')
