"""The graph routes of ``/api/v1``: the page read PR (S17), the search command GC1 and the search header read GR1 (S18).

PR (``GET /graph/searches/{search_id}/pages``) is read-only over ``KnowledgeGraph.page``. Its parser validates every query
key before the owner call. Owner refusal codes map to fixed API errors; page statuses (``restart_required`` included) are
normal ``data.status`` values with HTTP 200.

GC1 (``POST /graph/searches``) saves one search through ``KnowledgeGraph.save``; GR1 (``GET /graph/searches/{search_id}``)
gives the source-free header of ``KnowledgeGraph.header``. Both register through ``decisions.reply``, so every error has
``error.reason``: a code of ``GC1_REASONS`` or null.
"""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any
import uuid

from smi_ingestion.evidence import EvidenceError
from smi_knowledge.graph import GraphPageBounds, GraphScope, GraphTraversal, KnowledgeGraph

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed
from .api.router import Route
from .decisions import reply
from .decisions.faults import invalid, unavailable

SCALAR_KEYS = frozenset({'root', 'cursor', 'generation', 'synthetic', 'direction', 'max_hops', 'node_limit', 'relationship_limit',
                         'work_limit', 'scan_bound', 'projection_member_limit', 'byte_limit'})
# Query list keys and the GraphTraversal field each one fills.
LIST_KEYS = {'predicate': 'predicates', 'basis': 'bases', 'kind': 'kinds', 'platform': 'platforms', 'namespace': 'namespaces',
             'observation': 'observation_ids'}
TRAVERSAL_KEYS = {'direction': 'direction', 'max_hops': 'max_hops', 'node_limit': 'node_limit',
                  'relationship_limit': 'relationship_limit', 'work_limit': 'work_limit'}
BOUND_KEYS = {'scan_bound': 'scan_bound', 'projection_member_limit': 'projection_member_limit', 'byte_limit': 'byte_limit'}
REQUEST_CODES = frozenset({'invalid_graph_page', 'invalid_graph_cursor', 'invalid_graph_branch', 'invalid_graph_entity',
                           'invalid_graph_selection', 'invalid_graph_traversal'})
_NUMBER = re.compile('0|[1-9][0-9]{0,9}')
_ENTITY = re.compile('[a-f0-9]{64}')


def _canonical_uuid(value: str) -> str:
    try:
        if str(uuid.UUID(value)) == value:
            return value
    except ValueError:
        pass
    raise ApiFault()


def parse_page_query(document: dict, captures: dict) -> dict:
    """Parse the page query; any unknown, repeated or malformed key is ``invalid_request`` (no owner call)."""
    if set(document) - SCALAR_KEYS - set(LIST_KEYS):
        raise ApiFault()
    if any(len(document[key]) != 1 for key in SCALAR_KEYS & set(document)):
        raise ApiFault()
    if any(len(document[key]) > 10 for key in set(LIST_KEYS) & set(document)):
        raise ApiFault()
    value = {key: document[key][0] for key in SCALAR_KEYS & set(document)}
    numbers = {}
    for key in ('generation', *TRAVERSAL_KEYS, *BOUND_KEYS):
        if key in value and key != 'direction':
            if not _NUMBER.fullmatch(value[key]):
                raise ApiFault()
            numbers[key] = int(value[key])
    root = value.get('root')
    if root is not None and not _ENTITY.fullmatch(root):
        raise ApiFault()
    if value.get('synthetic') not in {None, 'true', 'false'}:
        raise ApiFault()
    traversal_fields: dict[str, Any] = {field: numbers.get(key, value.get(key)) for key, field in TRAVERSAL_KEYS.items() if key in value}
    traversal_fields.update({field: tuple(document[key]) for key, field in LIST_KEYS.items() if key in document})
    try:
        traversal = GraphTraversal(**traversal_fields) if traversal_fields else None
        bounds = GraphPageBounds(**{field: numbers[key] for key, field in BOUND_KEYS.items() if key in numbers})
    except EvidenceError:
        raise ApiFault() from None
    return {'search_id': _canonical_uuid(captures['search_id']), 'root_id': root,
            'cursor': _canonical_uuid(value['cursor']) if 'cursor' in value else None,
            'generation': numbers.get('generation', 0), 'traversal': traversal, 'bounds': bounds,
            'include_synthetic': value.get('synthetic') == 'true'}


def _instant(text: str) -> datetime:
    return datetime.fromisoformat(text)


def graph_page_routes(graph: KnowledgeGraph) -> tuple[Route, ...]:
    """Return the one graph page route; the handler calls ``graph.page`` with the server actor."""

    def execute(context, request):
        try:
            result = graph.page(request['search_id'], context.actor, root_id=request['root_id'], traversal=request['traversal'],
                                cursor=request['cursor'], generation=request['generation'], bounds=request['bounds'],
                                include_synthetic=request['include_synthetic'])
        except EvidenceError as error:
            if error.code in REQUEST_CODES:
                raise ApiFault() from None
            if error.code == 'graph_search_not_found':
                raise ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ) from None
            raise ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_SAME_READ) from None
        checked_at = _instant(result['checked_at'])
        if result['status'] == 'stored_state_unreadable':
            return ApiRead(result, request_time=checked_at)
        owner = {'checked_at': checked_at, 'frontier': result['policy_frontier'],
                 'expiries': [_instant(expiry) for expiry in result['expiries']]}
        return compose_governed(result, {'knowledge': owner}, request_time=checked_at,
                                metadata={'search_id': result['search_id'], 'status': result['status']})

    return (Route('GET', '/graph/searches/(?P<search_id>[^/]+)/pages', parse_page_query, execute),)


# GC1 and GR1 (S18 AC3, AC4) -------------------------------------------------------------------------------------------

INVALID_GRAPH_SCOPE = 'invalid_graph_scope'
INVALID_GRAPH_REQUEST = 'invalid_graph_request'
GRAPH_REQUEST_CONFLICT = 'graph_request_conflict'
# The finite reasons of GC1 errors; the client map `GRAPH_REASON_TEXT` has one entry for each.
GC1_REASONS = (INVALID_GRAPH_SCOPE, INVALID_GRAPH_REQUEST, GRAPH_REQUEST_CONFLICT)
# Owner codes of a refused scope: `GraphScope` and the `QueryScope` that it builds.
SCOPE_CODES = frozenset({INVALID_GRAPH_SCOPE, 'invalid_knowledge_query_scope'})
GRAPH_VALUE_UNREADABLE = 'graph_value_unreadable'
GR1_SHAPE = reply.ReplyShape(GRAPH_VALUE_UNREADABLE)
# Each GC1 payload key and its default; an omitted key takes its default.
PAYLOAD_DEFAULTS: dict[str, Any] = {'text': '', 'platforms': [], 'namespaces': [], 'kinds': [], 'captured_from': None, 'captured_to': None,
                                    'member_limit': 100, 'entity_limit': 50, 'neighbor_limit': 20, 'include_synthetic': False}
LIMIT_RANGES = {'member_limit': 100, 'entity_limit': 100, 'neighbor_limit': 50}
KINDS = frozenset({'account', 'content', 'brand', 'product'})
MAX_TIME_LENGTH = 40


def _strings(value: Any) -> bool:
    return (isinstance(value, list) and len(value) <= 10
            and all(isinstance(item, str) and 1 <= len(item) <= 100 for item in value))


def search_command(document: dict, captures: dict) -> dict:
    """GC1 body checks after the writer rule, in the AC3 order; the first failure is the answer.

    Keys and types give reason null, the 40-character rule gives reason null, and a ``GraphScope`` refusal gives
    ``invalid_graph_scope``. Every check runs before the owner call, so a bad body gets 400 also for a saved request ID.
    """
    payload = document.get('payload')
    if set(document) != {'request_id', 'payload'} or not isinstance(payload, dict) or set(payload) - set(PAYLOAD_DEFAULTS):
        raise invalid()
    value = {**PAYLOAD_DEFAULTS, **payload}
    if (not isinstance(value['text'], str) or len(value['text']) > 500
            or not all(_strings(value[key]) for key in ('platforms', 'namespaces', 'kinds'))
            or any(kind not in KINDS for kind in value['kinds'])
            or any(value[key] is not None and not isinstance(value[key], str) for key in ('captured_from', 'captured_to'))
            or any(type(value[key]) is not int or not 1 <= value[key] <= maximum for key, maximum in LIMIT_RANGES.items())
            or type(value['include_synthetic']) is not bool):
        raise invalid()
    if any(value[key] is not None and len(value[key]) > MAX_TIME_LENGTH for key in ('captured_from', 'captured_to')):
        raise invalid()
    try:
        scope = GraphScope(text=value['text'], platforms=tuple(value['platforms']), namespaces=tuple(value['namespaces']),
                           kinds=tuple(value['kinds']), captured_from=value['captured_from'], captured_to=value['captured_to'],
                           member_limit=value['member_limit'], entity_limit=value['entity_limit'], neighbor_limit=value['neighbor_limit'])
    except EvidenceError as error:
        raise invalid(INVALID_GRAPH_SCOPE if error.code in SCOPE_CODES else None) from None
    return {'request_id': document['request_id'], 'scope': scope, 'include_synthetic': value['include_synthetic']}


def header_query(document: dict, captures: dict) -> str:
    """GR1: no query key and a canonical lower-case UUID path, else 400 with reason null before the owner call."""
    if document:
        raise invalid()
    try:
        return _canonical_uuid(captures['search_id'])
    except ApiFault:
        raise invalid() from None


def gc1_fault(error: EvidenceError) -> ApiFault:
    """The AC3 owner code map; any other owner code is 503 ``unavailable`` with reason null."""
    if error.code in SCOPE_CODES:
        return invalid(INVALID_GRAPH_SCOPE)
    if error.code == INVALID_GRAPH_REQUEST:
        return invalid(INVALID_GRAPH_REQUEST)
    if error.code == GRAPH_REQUEST_CONFLICT:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': GRAPH_REQUEST_CONFLICT})
    return unavailable()


def graph_search_routes(graph: KnowledgeGraph) -> tuple[Route, ...]:
    """Return GC1 and GR1; both call the owner with the server actor and are source-free."""

    def search(context, command: dict) -> ApiRead:
        try:
            saved = graph.save(command['scope'], context.actor, request_id=command['request_id'],
                               include_synthetic=command['include_synthetic'])
        except EvidenceError as error:
            raise gc1_fault(error) from None
        data = {'status': 'duplicate' if saved['replayed'] else 'saved', 'search_id': saved['search_id']}
        return ApiRead(data, receipt=data)

    def header(context, search_id: str) -> ApiRead:
        try:
            return ApiRead(graph.header(search_id, context.actor))
        except EvidenceError as error:
            if error.code == 'graph_search_not_found':
                raise ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': None}) from None
            raise unavailable() from None

    return (reply.command('/graph/searches', search_command, search, INVALID_GRAPH_SCOPE),
            reply.read('/graph/searches/(?P<search_id>[^/]+)', header_query, header, GR1_SHAPE))
