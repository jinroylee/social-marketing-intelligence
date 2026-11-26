"""S10 GF5 (S10-GATE-C2, C3): a damaged stored locale keeps its version; expected head 0 is refused."""

from __future__ import annotations

import json
import uuid

import pytest

from smi_review.preferences import LocalePreferences
from test_client_foundation import exchange
from test_review import running
from test_campaigns import campaigns as campaigns_fixture
from test_workspace_inspector import get, sql, workspace as workspace_fixture

campaigns = campaigns_fixture
workspace = workspace_fixture


def inspect(app, candidate_id):
    return get(app, f'/evidence/candidates/{candidate_id}')[1]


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


# --- GF5 damaged locale preference rows --------------------------------------------------------------------------

@pytest.mark.parametrize('damaged', ['fr', '', 'EN', 'ko-KR', None])
def test_damaged_stored_locale_keeps_its_version_and_accepts_a_save_over_it(served, damaged):
    app, url, store = served
    assert post(app, url, {'request_id': str(uuid.uuid4()), 'expected_head': None, 'payload': {'locale': 'ko'}})[0] == 200
    sql(store.db, 'UPDATE review_locale_preferences SET locale=%s', (damaged,))
    data = json.loads(exchange(url)[2])['data']
    assert data['locale'] == 'en' and data['locale_preference'] == {'locale': None, 'version': 1}
    assert LocalePreferences(store.db).read(app.actor) == {'locale': None, 'version': 1}
    status, response = post(app, url, {'request_id': str(uuid.uuid4()), 'expected_head': 1, 'payload': {'locale': 'ko'}})
    assert status == 200 and response['receipt'] == {'status': 'saved', 'locale': 'ko', 'version': 2}
    assert json.loads(exchange(url)[2])['data']['locale_preference'] == {'locale': 'ko', 'version': 2}
    assert post(app, url, {'request_id': str(uuid.uuid4()), 'expected_head': 0, 'payload': {'locale': 'en'}})[0] == 400


def test_no_row_gives_both_null(served):
    app, url, store = served
    assert json.loads(exchange(url)[2])['data']['locale_preference'] == {'locale': None, 'version': None}
