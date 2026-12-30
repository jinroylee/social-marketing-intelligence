"""Campaign workspace read facade and its finite /api/v1 routes (campaign index, detail, inspector, locale)."""

from __future__ import annotations

import base64
import binascii
import json
import re
import uuid
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

from smi_campaigns import CampaignStore
from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.capabilities import SourceCapabilities
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import EvidenceSetReader
from smi_knowledge import KnowledgeStore

from .api import ApiRead, RequestContext
from .api import codes as api_codes
from .api.contracts import ApiFault, compose_governed
from .api.router import Route
from .preferences import PREFERENCE_CONFLICT, LocalePreferences

INDEX_EXCERPT = 500
DETAIL_EXCERPT = 2_000
_LIMIT = re.compile(r'[1-9][0-9]{0,2}')
_ROUTE_ID = re.compile(r'[a-z0-9-]{1,64}')
# Keys whose string values are identities, codes, enum values or dates, never cut by the excerpt bound.
_EXEMPT = frozenset({'id', 'kind', 'state', 'status', 'origin', 'availability', 'operator', 'unknown_handling',
                     'review_status', 'field', 'method', 'provider', 'unreadable', 'body_state', 'exclusion', 'source_mode',
                     'actor_kind', 'method_version', 'platform', 'namespace', 'predicate', 'importance', 'basis',
                     'recorded_by', 'prepared_by', 'next_cursor', 'truncated_fields',
                     'publication_from', 'publication_to', 'requested_publication_from', 'requested_publication_to'})
# Lists whose string entries are identities or codes (``*_ids`` lists too).
_CODE_LISTS = frozenset({'unknowns', 'truncated_fields', 'product_ids', 'known_accounts'})
# Lists of judgments, whose ``reason`` is human text; every other ``reason`` is a member or envelope code.
_JUDGMENT_LISTS = frozenset({'judgments', 'conflicts'})


def _text_key(key: str, context: str | None) -> bool:
    if key == 'reason':
        return context in _JUDGMENT_LISTS
    return key not in _EXEMPT and not key.endswith(('_id', '_at'))


def excerpt(value: Any, limit: int) -> Any:
    """Cut every source/human text value of an object to ``limit`` code points.

    A string is cut by its path: under a key, unless the key is an identity, code,
    enum or date key (``*_id``, ``*_at`` and the ``_EXEMPT`` names); as an entry
    of a list under a key, unless the list holds identities or codes (``*_ids``
    and the ``_CODE_LISTS`` names). ``reason`` is human text only inside a
    ``judgments`` or ``conflicts`` list. Each object whose own value or list
    entry was cut gets ``truncated_fields``: the cut keys, sorted. The walk is
    iterative, so any nesting depth returns without raising.
    """
    root: dict[str, Any] = {'value': value}
    cuts: list[tuple[dict, set[str]]] = []
    # (input item, output container, slot, key of the nearest enclosing object entry, output object holding that entry)
    pending: list[tuple[Any, Any, Any, str | None, dict | None]] = [(value, root, 'value', None, None)]
    marks: dict[int, set[str]] = {}

    def mark(holder: dict, key: str) -> None:
        if id(holder) not in marks:
            marks[id(holder)] = set()
            cuts.append((holder, marks[id(holder)]))
        marks[id(holder)].add(key)

    while pending:
        item, container, slot, context, holder = pending.pop()
        if isinstance(item, dict):
            result: dict[str, Any] = {}
            container[slot] = result
            for key, child in item.items():
                if isinstance(child, str) and len(child) > limit and _text_key(key, context):
                    result[key] = child[:limit]
                    mark(result, key)
                else:
                    result[key] = child
                    if isinstance(child, (dict, list)):
                        pending.append((child, result, key, key, result))
        elif isinstance(item, list):
            entries = list(item)
            container[slot] = entries
            text = holder is not None and context is not None and context not in _CODE_LISTS and not context.endswith('_ids')
            for index, child in enumerate(item):
                if isinstance(child, str) and len(child) > limit and text:
                    entries[index] = child[:limit]
                    mark(holder, context)  # type: ignore[arg-type]
                elif isinstance(child, (dict, list)):
                    pending.append((child, entries, index, context, holder))
    for holder, keys in cuts:
        holder['truncated_fields'] = sorted(keys)
    return root['value']


def source_link(reference: Any) -> str | None:
    """Return an HTTP(S) link with a non-empty host name and no user information, else ``None``; never fetched.

    A port without a host (``http://:80/p``) and an empty user name (``http://@host``) are refused.
    """
    if not isinstance(reference, str):
        return None
    try:
        parsed = urlsplit(reference)
        valid = parsed.scheme in {'http', 'https'} and bool(parsed.hostname) and parsed.username is None and parsed.password is None
    except ValueError:
        return None
    return reference if valid else None


def encode_cursor(after: tuple[datetime, str]) -> str:
    raw = json.dumps([after[0].astimezone(UTC).isoformat(), after[1]], separators=(',', ':')).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip('=')


def decode_cursor(cursor: str) -> tuple[datetime, str]:
    """Decode an opaque keyset cursor; every malformed value is ``invalid_request``."""
    try:
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,1024}', cursor):
            raise ValueError('cursor alphabet')
        value = json.loads(base64.urlsafe_b64decode(cursor + '=' * (-len(cursor) % 4)).decode())
        if not (isinstance(value, list) and len(value) == 2 and all(isinstance(v, str) for v in value)):
            raise ValueError('cursor shape')
        created = datetime.fromisoformat(value[0])
        if created.utcoffset() is None or str(uuid.UUID(value[1])) != value[1]:
            raise ValueError('cursor value')
        return created.astimezone(UTC), value[1]
    except (ValueError, UnicodeError, binascii.Error, OverflowError, RecursionError):
        raise ApiFault() from None


def _one(document: dict, key: str) -> str | None:
    values = document.get(key)
    if values is None:
        return None
    if len(values) != 1:
        raise ApiFault()
    return values[0]


def _uuid(value: str) -> str:
    try:
        if str(uuid.UUID(value)) == value:
            return value
    except ValueError:
        pass
    raise ApiFault()


def _owner_fault(error: EvidenceError) -> ApiFault:
    if error.code.endswith('not_found'):
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ)
    if error.code == PREFERENCE_CONFLICT:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST)
    return ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_SAME_READ)


class ReviewWorkspace:
    """Compose public owner reads into versioned envelopes; holds no SQL and infers no lease.

    ``campaigns(context, cursor, limit)``, ``campaign(context, campaign_id)`` and
    ``evidence(context, selection_id, include_synthetic=False)`` return ``ApiRead``
    values whose request time is the owner transaction's database time.
    """

    def __init__(self, campaigns: CampaignStore, evidence: EvidenceSetReader, knowledge: KnowledgeStore,
                 preferences: LocalePreferences):
        self.campaign_store, self.evidence_sets, self.knowledge, self.preferences = campaigns, evidence, knowledge, preferences
        # Trusted composition sets these; without them the capability reads report configuration_required.
        self.source_capabilities: SourceCapabilities | None = None
        self.configuration_digest: str | None = None

    def _capabilities(self) -> SourceCapabilities:
        if self.source_capabilities is None:
            raise ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED)
        return self.source_capabilities

    def source_routes(self, context: RequestContext, _query=None) -> ApiRead:
        """Every installed route with its readiness facets; source-free, with no allowed action."""
        try:
            routes = self._capabilities().read_all(context.actor)
        except EvidenceError as error:
            raise _owner_fault(error) from None
        return ApiRead({'registry_version': capabilities.REGISTRY_VERSION, 'configuration_digest': self.configuration_digest,
                        'routes': routes})

    def source_route(self, context: RequestContext, route_id: str) -> ApiRead:
        """One installed route; a well-formed unknown ID is not found."""
        try:
            return ApiRead(self._capabilities().read(route_id, context.actor))
        except EvidenceError as error:
            if error.code == capabilities.UNKNOWN_SOURCE_ROUTE:
                raise ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ) from None
            raise _owner_fault(error) from None

    def campaigns(self, context: RequestContext, cursor: str | None, limit: int) -> ApiRead:
        after = decode_cursor(cursor) if cursor is not None else None
        try:
            page = self.campaign_store.campaign_page(context.actor, after=after, limit=limit)
        except EvidenceError as error:
            raise _owner_fault(error) from None
        inputs = {'dataset_count': len(self.evidence_sets.list_sets(context.actor)),
                  'catalog_count': len(self.knowledge.list_catalogs(context.actor))}
        data = {'campaigns': page['campaigns'], 'next_cursor': encode_cursor(page['next_after']) if page['next_after'] else None,
                'inputs': inputs}
        return ApiRead(excerpt(data, INDEX_EXCERPT), ('create_campaign',), request_time=page['checked_at'])

    def campaign(self, context: RequestContext, campaign_id: str) -> ApiRead:
        try:
            overview = self.campaign_store.read_campaign_overview(campaign_id, context.actor)
        except EvidenceError as error:
            raise _owner_fault(error) from None
        checked_at = overview.pop('checked_at')
        actions = (*(('revise_brief',) if context.actor.kind == 'human' else ()), 'open_planning',
                   *(('inspect_comparison',) if any(c['candidates'] for c in overview['comparisons']) else ()))
        return ApiRead(excerpt(overview, DETAIL_EXCERPT), actions, request_time=checked_at)

    def evidence(self, context: RequestContext, selection_id: str, include_synthetic: bool = False) -> ApiRead:
        try:
            result = self.campaign_store.read_candidate_evidence(selection_id, context.actor, include_synthetic=include_synthetic)
        except EvidenceError as error:
            raise _owner_fault(error) from None
        checked_at, data = result['checked_at'], result['data']
        selection = {'kind': 'comparison_candidate', 'candidate_id': selection_id}
        if result['outcome'] == 'withheld':
            return ApiRead({}, content_state='withheld', metadata=data, request_time=checked_at)
        for item in data['observed']:
            item['source_reference'] = source_link(item['source_reference'])
        data = excerpt(data, DETAIL_EXCERPT)
        if result['outcome'] == 'empty':
            return ApiRead(data, request_time=checked_at)
        return compose_governed(data, result['owners'], metadata={'selection': selection, 'reason': 'unavailable'},
                                request_time=checked_at)

    def save_locale(self, context: RequestContext, command: dict) -> ApiRead:
        try:
            receipt = self.preferences.save(context.actor, request_id=command['request_id'],
                                            expected_head=command['expected_head'], locale=command['locale'])
        except EvidenceError as error:
            raise _owner_fault(error) from None
        checked_at = receipt.pop('checked_at')
        return ApiRead({'locale': receipt['locale'], 'version': receipt['version']}, receipt=receipt, request_time=checked_at)

    def routes(self) -> tuple[Route, ...]:
        """The finite workspace registrations; parsers validate every query, path and body field first."""
        def index(document, captures):
            if set(document) - {'cursor', 'limit'}:
                raise ApiFault()
            limit = _one(document, 'limit')
            if limit is not None and not _LIMIT.fullmatch(limit) or limit is not None and int(limit) > 100:
                raise ApiFault()
            return _one(document, 'cursor'), int(limit) if limit is not None else 25

        def detail(document, captures):
            if document:
                raise ApiFault()
            return _uuid(captures['campaign_id'])

        def inspector(document, captures):
            if set(document) - {'synthetic'}:
                raise ApiFault()
            synthetic = _one(document, 'synthetic')
            if synthetic not in {None, 'true', 'false'}:
                raise ApiFault()
            return _uuid(captures['candidate_id']), synthetic == 'true'

        def locale(document, captures):
            payload = document.get('payload')
            head = document.get('expected_head', 0)
            if (set(document) != {'request_id', 'expected_head', 'payload'} or not isinstance(payload, dict) or set(payload) != {'locale'}
                    or not isinstance(payload['locale'], str) or payload['locale'] not in {'en', 'ko'}
                    or not (head is None or type(head) is int and head >= 1)):
                raise ApiFault()
            return {'request_id': document['request_id'], 'expected_head': head, 'locale': payload['locale']}

        def sources(document, captures):
            if document:
                raise ApiFault()
            return None

        def source(document, captures):
            if document or not _ROUTE_ID.fullmatch(captures['route_id']):
                raise ApiFault()
            return captures['route_id']

        return (Route('GET', '/campaigns', index, lambda context, query: self.campaigns(context, *query)),
                Route('GET', '/source-capabilities', sources, self.source_routes, no_query=True),
                Route('GET', '/source-capabilities/(?P<route_id>.+)', source, self.source_route, no_query=True),
                Route('GET', '/campaigns/(?P<campaign_id>[^/]+)', detail, self.campaign),
                Route('GET', '/evidence/candidates/(?P<candidate_id>[^/]+)', inspector,
                      lambda context, query: self.evidence(context, *query)),
                Route('POST', '/preferences/locale', locale, self.save_locale))
