"""Version-1 wire contract, bounded JSON and source-free error projection."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
import math
import uuid

from smi_ingestion.evidence_sets import ActorContext

from ..http import Response

MAX_BYTES = 1_048_576
MAX_DEPTH = 32
RETRY_KINDS = frozenset({'same-read', 'exact-local-resume', 'new-human-request',
    'operator-reconciliation', 'configuration-required', 'unknown-external-response'})
ERROR_CODES = frozenset({'invalid_request', 'not_found', 'csrf_required', 'unavailable',
    'conflict', 'configuration_required', 'response_too_large'})
NEXT_ACTION = {'same-read': 'retry-read', 'exact-local-resume': 'resume-local',
    'new-human-request': 'new-request', 'operator-reconciliation': 'reconcile',
    'configuration-required': 'configure', 'unknown-external-response': 'inspect'}


class ApiFault(Exception):
    """A fixed boundary outcome; arbitrary exception text never enters the envelope."""

    def __init__(self, code='invalid_request', status=400, retry_kind='new-human-request'):
        self.code = code if code in ERROR_CODES else 'unavailable'
        self.status = status
        self.retry_kind = retry_kind if retry_kind in RETRY_KINDS else 'unknown-external-response'
        super().__init__(self.code)


@dataclass(frozen=True)
class PresentationSettings:
    """Engineering display defaults, independent of source retention and capture age."""

    display_max_age_seconds: int = 30
    revalidation_interval_seconds: int = 15

    def __post_init__(self):
        if (type(self.display_max_age_seconds) is not int or type(self.revalidation_interval_seconds) is not int
                or not 1 <= self.revalidation_interval_seconds <= self.display_max_age_seconds <= 300):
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
    No S04 production route supplies governed source values.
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
        raise ApiFault('unavailable', 500, 'configuration-required')
    body = {'api_version': 1, 'kind': 'command' if request_id else 'read',
        'correlation_id': context.correlation_id, 'data': data, 'allowed_actions': list(actions),
        'checked_at': checked.isoformat(), 'frontier': frontier,
        'display_valid_until': deadline.isoformat() if deadline else None, 'content_state': state}
    if request_id:
        body['request_id'] = request_id
        if result.receipt is not None and state != 'withheld':
            body['receipt'] = result.receipt
    return body


def error_envelope(fault: ApiFault, context: RequestContext, now: datetime, *, request_id=None) -> dict:
    """Return only fixed error vocabulary; no submitted text or raw owner exception."""
    result = envelope(ApiRead({}), context, now=now, settings=PresentationSettings(), request_id=request_id)
    result['kind'] = 'error'
    result['error'] = {'code': fault.code, 'phase': 'command' if request_id else 'request',
        'retry_kind': fault.retry_kind, 'next_action': NEXT_ACTION[fault.retry_kind]}
    return result


def json_response(body: dict, status=200) -> Response:
    """Serialize bounded JSON without object repr fallbacks or nonfinite numbers."""
    raw = json.dumps(body, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
    if len(raw) > MAX_BYTES:
        raise ApiFault('response_too_large', 500, 'configuration-required')
    return Response(status, raw, 'application/json; charset=utf-8')
