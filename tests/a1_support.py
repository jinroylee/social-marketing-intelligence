"""Shared helpers of the S14 tests: a loopback client and the scope review catalog text."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

from decisions_support import HttpApi


def loopback(url: str) -> HttpApi:
    """An ``/api/v1`` client over the loopback server; the CSRF token comes from the bootstrap read."""
    return HttpApi(SimpleNamespace(csrf=HttpApi(None, url).get('/bootstrap')[1]['data']['csrf_token']), url)


def approve_and_submit(client: HttpApi, proposal_id: str, *, request_id: str | None = None) -> dict:
    """AC2 then AC3 for one proposal with one request ID; returns the AC3 receipt."""
    request_id = request_id or str(uuid.uuid4())
    digest = client.get(f'/proposals/{proposal_id}')[1]['data']['scope_digest']
    approval = client.post(f'/proposals/{proposal_id}/approval', {'request_id': request_id, 'payload': {'scope_digest': digest, 'confirmed': True}})
    assert approval[0] == 200, approval
    submitted = client.post(f'/proposals/{proposal_id}/submission', {'request_id': request_id, 'payload': {
        'scope_digest': digest, 'approval_id': approval[1]['receipt']['approval_id']}})
    assert submitted[0] == 200, submitted
    return submitted[1]['receipt']


def route_description(locale: str, key: str) -> str:
    """The scope review route description text ``research.routeDescription.<key>`` of the client catalog."""
    from test_task_parity import node_json
    return node_json(f"c.catalogs[{locale!r}]['research.routeDescription.{key}']")


def selected_route_description(locale: str, review: dict) -> str:
    """The route description text that the client product selection ``routeDescriptionKey`` picks for the AR2 data ``review``."""
    import json
    from test_task_parity import node_json
    return route_description(locale, node_json(f'c.routeDescriptionKey({json.dumps(review)})'))
