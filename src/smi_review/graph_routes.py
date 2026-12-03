"""The read-only ``GET /api/v1/graph/searches/{search_id}/pages`` route over ``KnowledgeGraph.page``.

The parser validates every query key before the owner call. Owner refusal codes map to fixed API errors;
page statuses (``restart_required`` included) are normal ``data.status`` values with HTTP 200.
"""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any
import uuid

from smi_ingestion.evidence import EvidenceError
from smi_knowledge.graph import GraphPageBounds, GraphTraversal, KnowledgeGraph

from .api import codes as api_codes
from .api.contracts import ApiFault, ApiRead, compose_governed
from .api.router import Route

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
