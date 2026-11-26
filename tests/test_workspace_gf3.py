"""S10 GF3: unhashable or wrong request values are bad requests with no row change."""

from __future__ import annotations

import json
import uuid

import pytest

from test_client_foundation import exchange
from test_review import running
from test_campaigns import campaigns as campaigns_fixture
from test_workspace_inspector import candidate_with_support, get, sql, workspace as workspace_fixture

campaigns = campaigns_fixture
workspace = workspace_fixture


def inspect(app, candidate_id):
    return get(app, f'/evidence/candidates/{candidate_id}')[1]


# --- GF3 unhashable request values ------------------------------------------------------------------------------

@pytest.fixture
def served(workspace):
    app, store, created, view = workspace
    with running(app) as url:
        yield app, url, store


def post(app, url, document):
    status, _, raw = exchange(url, 'POST', '/api/v1/preferences/locale', document, headers={'X-CSRF-Token': app.csrf})
    return status, json.loads(raw)


def rows(db):
    return sql(db, 'SELECT * FROM review_locale_preferences ORDER BY actor_id,version')


@pytest.mark.parametrize('document', [
    {'payload': {'locale': []}}, {'payload': {'locale': {}}}, {'payload': {'locale': ['ko']}}, {'payload': {'locale': {'ko': 1}}},
    {'payload': []}, {'payload': 'ko'}, {'payload': None}, {'payload': {'locale': None}},
    {'request_id': []}, {'request_id': {}}, {'request_id': [str(uuid.uuid4())]},
    {'expected_head': []}, {'expected_head': {}}, {'expected_head': '1'}, {'expected_head': 1.5}, {'expected_head': True},
    {'expected_head': 0}, {'expected_head': -1}])
def test_unhashable_and_wrong_command_fields_are_bad_requests(served, document):
    app, url, store = served
    body = {'request_id': str(uuid.uuid4()), 'expected_head': None, 'payload': {'locale': 'ko'}, **document}
    status, response = post(app, url, body)
    assert status == 400 and response['error']['code'] == 'invalid_request' and rows(store.db) == []


@pytest.mark.parametrize('query', ['limit=5&limit=5', 'cursor=a&cursor=b', 'synthetic=true&synthetic=true'])
def test_repeated_query_values_are_bad_requests(workspace, query):
    app, store, created, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    path = f'/evidence/candidates/{candidate_id}?{query}' if query.startswith('synthetic') else f'/campaigns?{query}'
    assert get(app, path)[0] == 400
