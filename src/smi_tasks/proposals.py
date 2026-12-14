"""The S14 proposal reads of the task owner: the proposal page (S14 AR1) and the scope review projection (S14 AR2).

Both reads write no row and hold no source value: a proposal holds human-entered scope, route
configuration, limits and IDs. Each stored JSON value is decoded one top-level key at a time
with a loader that keeps an oversized number, a non-finite number or nesting that the decoder
refuses as a damaged marker. A known key of a wrong type therefore reads as the S14 unreadable
value ``{state: "unreadable", code: "a1_value_unreadable"}`` (a scalar limit as null when it
is missing) and the read never raises for a stored value (S14 AC2, E15, E28, E30, E72).
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from datetime import UTC
from typing import Any

from psycopg import sql
from psycopg.types.json import set_json_loads

from smi_ingestion.adapters.keyword_fixture import ROUTE as KEYWORD_ROUTE, validate_keyword_scope
from smi_ingestion.adapters.local import parse_time
from smi_ingestion.adapters.tiktok_keyword import ROUTE as LIVE_ROUTE
from smi_ingestion.evidence import EvidenceError

from .status import INTENTS, LIMIT_KEYS, MAX_COUNT, TASK_ROUTES, _identifier
from .progress import canonical_task_id

A1_VALUE_UNREADABLE = 'a1_value_unreadable'
INVALID_PROPOSAL_CURSOR = 'invalid_proposal_cursor'
PAGE_LIMIT = 100
REFERENCE_LIMIT = 100
SUPPLEMENTATION_KEYS = {'version': str, 'field': str, 'route': str, 'max_capture_age_seconds': int,
                        'expected_information_value': int, 'minimum_information_value': int}
SELECTION_KEYS = {'version': str, 'method': str, 'recency_rule': str, 'recency_bucket_days': int, 'engagement_rule': str,
                  'trend_baseline': str, 'unknown_disposition': str}
DISCOVERY_POLICY_KEYS = {'max_capture_age_seconds': int, 'processing_revision': str}
CAPABILITY_KEYS = {'registry_version': str, 'route': str, 'entry_digest': str}
PROFILE_KEYS = {'profile_url': str, 'native_id': str}
# The hard limits that ``OfflineRoute.validate`` accepts (S14 AC5: a stored limit outside them is unreadable).
LIMIT_BOUNDS = {'max_requests': 100, 'max_pages': 100, 'max_records': 100, 'max_bytes': 10_485_760}
# Python can hold a time from year 1 to 9999; the reads take a stored time only between 0002-01-01 and 9999-12-30
# (``readable_time`` in each query), so a time outside these bounds reads as null.


def readable_time(table: str, column: str) -> sql.Composed:
    """The select item for one stored time column that reads as null outside 0002-01-01 to 9999-12-30."""
    name = sql.Identifier(table, column)
    return sql.SQL("CASE WHEN {name} BETWEEN '0002-01-01 00:00+00' AND '9999-12-30 00:00+00' THEN {name} END AS {alias}").format(
        name=name, alias=sql.Identifier(column))


class _Damaged:
    """A stored JSON value that the reader refuses: an oversized or non-finite number or too deep nesting."""


DAMAGED = _Damaged()


def unreadable() -> dict[str, str]:
    """The S14 unreadable value."""
    return {'state': 'unreadable', 'code': A1_VALUE_UNREADABLE}


def _number(text: str) -> Any:
    try:
        return int(text)
    except ValueError:
        return DAMAGED


def _float(text: str) -> Any:
    value = float(text)
    return value if math.isfinite(value) else DAMAGED


def loads(data: Any) -> Any:
    """Decode stored JSON; a value that the decoder refuses becomes ``DAMAGED`` (the whole value or the number)."""
    try:
        return json.loads(data, parse_int=_number, parse_float=_float, parse_constant=lambda _: DAMAGED)
    except (RecursionError, ValueError):
        return DAMAGED


def _valid(value: Any) -> bool:
    """Whether a decoded value holds no damaged marker (an iterative walk, so deep values cannot raise)."""
    stack = [value]
    while stack:
        item = stack.pop()
        if item is DAMAGED:
            return False
        if isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return True


def _time(value: Any) -> str | None:
    """A timezone-aware ISO 8601 time as stored, or None (also for a time that UTC cannot hold)."""
    if not isinstance(value, str) or len(value) > 100:
        return None
    try:
        parsed = parse_time(value)
        return value if parsed is not None and parsed.astimezone(UTC) else None
    except (ValueError, OverflowError, EvidenceError):
        return None


def _policy(value: Any, keys: Mapping[str, type]) -> Any:
    """A stored policy object projected to its known keys; a known key of a wrong type makes the whole value unreadable."""
    if value is None:
        return None
    if not isinstance(value, dict) or not _valid(value):
        return unreadable()
    projected = {}
    for key, kind in keys.items():
        if key in value:
            item = value[key]
            if type(item) is not kind or isinstance(item, int) and not 0 <= item <= MAX_COUNT:
                return unreadable()
            projected[key] = item
    return projected


def _strings(value: Any) -> Any:
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return value
    return unreadable()


def _member(value: Any, allowed: frozenset[str]) -> Any:
    return value if isinstance(value, str) and value in allowed else unreadable()


def _route(value: Any) -> Any:
    """A stored route ID: an installed route, another identifier (an unknown route) or the unreadable value."""
    if isinstance(value, str) and value in TASK_ROUTES:
        return value
    return _identifier(value) or unreadable()


def _limit(key: str, value: Any) -> Any:
    """A stored hard limit, readable exactly when ``OfflineRoute.validate`` accepts it: an ``int`` from 1 to its bound."""
    return value if type(value) is int and 1 <= value <= LIMIT_BOUNDS[key] else unreadable()


def _route_version(value: Any) -> Any:
    """A stored route version, readable exactly when ``OfflineRoute.validate`` accepts it: non-blank text of at most 100 characters."""
    return value if isinstance(value, str) and value.strip() and len(value) <= 100 else unreadable()


def _discovery(kind: str | None, stored: dict[str, Any]) -> bool:
    """Whether the executable discovery scope of a keyword route passes ``validate_keyword_scope`` (else not intact).

    A supplied-reference route has no discovery scope. The value is not an AR2 field; it only decides ``intact``.
    """
    if kind != 'object' or stored.get('route') not in (KEYWORD_ROUTE, LIVE_ROUTE):
        return True
    value = stored.get('discovery')
    if not isinstance(value, dict) or not _valid(value):
        return False
    try:
        validate_keyword_scope(value)
    except EvidenceError:
        return False
    return True


def _stored(connection, column: str, proposal_id: str) -> tuple[str | None, dict[str, Any]]:
    """The JSON type of a stored object column and its top-level keys, each decoded on its own."""
    cursor = connection.cursor()
    set_json_loads(loads, cursor)
    name = sql.Identifier(column)
    kind = cursor.execute(sql.SQL('SELECT jsonb_typeof({}) AS t FROM enrichment_proposals WHERE id=%s').format(name),
                          (proposal_id,)).fetchone()['t']
    entries = cursor.execute(sql.SQL('SELECT key, value FROM enrichment_proposals, jsonb_each({}) WHERE id=%s').format(name),
                             (proposal_id,)).fetchall() if kind == 'object' else []
    cursor.close()
    return kind, {row['key']: row['value'] for row in entries}


def _scope(kind: str | None, stored: dict[str, Any]) -> dict[str, Any]:
    """The AR2 scope fields of one stored scope; an absent optional key reads as null."""
    if kind != 'object':
        return {'scope': unreadable()}
    queries = _strings(stored['search_queries']) if 'search_queries' in stored else unreadable()
    route = stored.get('route')
    references = stored.get('references', [])
    scope = {
        'purpose': stored['purpose'] if isinstance(stored.get('purpose'), str) else unreadable(),
        'intent': _member(stored.get('intent'), INTENTS),
        'subject_ids': _strings(stored['subject_ids']) if 'subject_ids' in stored else unreadable(),
        'search_queries': queries,
        'search_query': queries[0] if isinstance(queries, list) and len(queries) == 1 else None,
        'published_from': None, 'published_before': None,
        'route': _route(route),
        'route_version': _route_version(stored.get('route_version')),
        'profile_supplement': _policy(stored.get('profile_supplement'), PROFILE_KEYS),
        'supplementation_policy': _policy(stored.get('supplementation_policy'), SUPPLEMENTATION_KEYS),
        'selection_policy': _policy(stored.get('selection_policy'), SELECTION_KEYS),
        'discovery_policy': _policy(stored.get('discovery_policy'), DISCOVERY_POLICY_KEYS),
        'capability': _policy(stored.get('capability'), CAPABILITY_KEYS),
    }
    for key in ('published_from', 'published_before'):
        if stored.get(key) is not None:
            scope[key] = _time(stored[key]) or unreadable()
    if isinstance(references, list):
        scope['references'] = [item if isinstance(item, str) else unreadable() for item in references[:REFERENCE_LIMIT]]
        scope['reference_count'] = len(references)
    else:
        scope['references'], scope['reference_count'] = unreadable(), None
    return scope


def _intact(view: dict[str, Any]) -> bool:
    """Whether every executable scope, limit and approval value of the view is readable (AC5: else ``proposal_input_changed``).

    A value is readable exactly when the admission validation of the owner accepts it (``_route_version``, ``_limit``);
    ``view`` adds the discovery scope of a keyword route (``_discovery``).
    """
    def unreadable_value(value: Any) -> bool:
        return isinstance(value, dict) and value.get('state') == 'unreadable'
    if 'scope' in view or any(unreadable_value(view[key]) for key in SCOPE_FIELDS):
        return False
    if any(unreadable_value(item) for item in view['references']) if isinstance(view['references'], list) else True:
        return False
    limits = view['limits']
    if unreadable_value(limits) or any(type(limits[key]) is not int for key in LIMIT_KEYS):
        return False
    approval = view['approval']
    return approval is None or (approval['approved_at'] is not None and approval['approver']['kind'] == 'human')


SCOPE_FIELDS = ('purpose', 'intent', 'subject_ids', 'search_queries', 'published_from', 'published_before', 'route',
                'route_version', 'profile_supplement', 'supplementation_policy', 'selection_policy', 'discovery_policy', 'capability')


def view(db, workspace_id: str, proposal_id: Any) -> dict[str, Any]:
    """AR2: one proposal with its decoded scope, limits, approval and task ID, and ``intact``.

    Raises ``enrichment_proposal_not_found`` for an ID that is not canonical or not a proposal of the workspace.
    """
    proposal_id = canonical_task_id(proposal_id)
    if proposal_id is None:
        raise EvidenceError('enrichment_proposal_not_found')
    with db.connect() as connection:
        row = connection.execute(sql.SQL('SELECT p.id,p.workspace_id,p.scope_digest,p.scope_version,p.proposer_id,p.proposer_kind,{} '
                                         'FROM enrichment_proposals p WHERE p.id=%s AND p.workspace_id=%s').format(readable_time('p', 'created_at')),
                                 (proposal_id, workspace_id)).fetchone()
        if row is None:
            raise EvidenceError('enrichment_proposal_not_found')
        scope_kind, scope = _stored(connection, 'scope', proposal_id)
        limits_kind, limits = _stored(connection, 'limits', proposal_id)
        approval = connection.execute(sql.SQL('SELECT a.id,a.approver_id,a.approver_kind,{},t.id AS task_id FROM enrichment_approvals a '
                                              'LEFT JOIN acquisition_tasks t ON t.approval_id=a.id WHERE a.proposal_id=%s').format(
                                          readable_time('a', 'approved_at')), (proposal_id,)).fetchone()
    result: dict[str, Any] = {
        'proposal_id': str(row['id']), 'workspace_id': row['workspace_id'],
        'created_at': row['created_at'].astimezone(UTC).isoformat() if row['created_at'] else None,
        'proposer': {'actor_id': row['proposer_id'], 'kind': row['proposer_kind']},
        'scope_version': row['scope_version'], 'scope_digest': row['scope_digest'], **_scope(scope_kind, scope),
        'limits': {key: _limit(key, limits[key]) if key in limits else None for key in LIMIT_KEYS} if limits_kind == 'object' else unreadable(),
        'approval': {'approval_id': str(approval['id']),
                     'approver': {'actor_id': approval['approver_id'],
                                  'kind': approval['approver_kind'] if approval['approver_kind'] in ('human', 'automation') else None},
                     'approved_at': approval['approved_at'].astimezone(UTC).isoformat() if approval['approved_at'] else None,
                     'task_id': str(approval['task_id']) if approval['task_id'] else None} if approval else None,
    }
    result['intact'] = _intact(result) and _discovery(scope_kind, scope)
    return result


def page(db, workspace_id: str, *, after: Any = None, limit: Any = 25) -> dict[str, Any]:
    """AR1: the proposals of the workspace, newest first by ``(created_at, id)``, strictly after ``after``.

    Raises ``invalid_proposal_cursor`` for a limit outside 1-100 and for a cursor that is not a proposal of the workspace.
    The cursor time is compared in SQL and never read into Python, so a stored time that Python cannot hold (year
    10000, ``infinity``) pages by the same order as any other time.
    """
    if type(limit) is not int or not 1 <= limit <= PAGE_LIMIT or after is not None and canonical_task_id(after) is None:
        raise EvidenceError(INVALID_PROPOSAL_CURSOR)
    with db.connect() as connection:
        where, params = sql.SQL('p.workspace_id=%s'), [workspace_id]
        if after is not None:
            found = connection.execute('SELECT 1 FROM enrichment_proposals WHERE id=%s AND workspace_id=%s', (after, workspace_id)).fetchone()
            if found is None:
                raise EvidenceError(INVALID_PROPOSAL_CURSOR)
            where = sql.SQL('p.workspace_id=%s AND (p.created_at,p.id) < ((SELECT c.created_at FROM enrichment_proposals c WHERE c.id=%s),%s::uuid)')
            params += [after, after]
        cursor = connection.cursor()
        set_json_loads(loads, cursor)
        query = sql.SQL("SELECT p.id,{created_at},"
                        "CASE WHEN jsonb_typeof(p.scope)='object' THEN p.scope->'purpose' END AS purpose,"
                        "CASE WHEN jsonb_typeof(p.scope)='object' THEN p.scope->'intent' END AS intent,"
                        "CASE WHEN jsonb_typeof(p.scope)='object' THEN p.scope->'route' END AS route,"
                        "a.id AS approval_id,t.id AS task_id FROM enrichment_proposals p "
                        "LEFT JOIN enrichment_approvals a ON a.proposal_id=p.id LEFT JOIN acquisition_tasks t ON t.approval_id=a.id "
                        "WHERE {where} ORDER BY p.created_at DESC,p.id DESC LIMIT %s").format(
                            created_at=readable_time('p', 'created_at'), where=where)
        rows = cursor.execute(query, (*params, limit + 1)).fetchall()
        cursor.close()
    items = [{'proposal_id': str(r['id']), 'created_at': r['created_at'].astimezone(UTC).isoformat() if r['created_at'] else None,
              'purpose': r['purpose'] if isinstance(r['purpose'], str) else unreadable(),
              'intent': _member(r['intent'], INTENTS),
              'route': _route(r['route']),
              'approved': r['approval_id'] is not None, 'task_id': str(r['task_id']) if r['task_id'] else None}
             for r in rows[:limit]]
    return {'proposals': items, 'next_cursor': items[-1]['proposal_id'] if len(rows) > limit else None}
